"""
rag/vector_store.py
向量库管理 — 基于 ChromaDB（内存/持久化均可），提供建索引和检索接口。

零外部 embedding API 依赖：使用 Sentence-Transformers 本地模型生成 embedding。
如果没有安装 sentence-transformers，回退到基于关键词的 TF-IDF 检索。
"""

import os
from typing import List, Dict, Any, Optional
from pathlib import Path


# ── Embedding 函数 ──────────────────────────────────────────────

_embed_fn = None
_embed_is_semantic = False  # True 表示用了真正的语义 embedding（远程 API / ST）


def _make_remote_embed_fn():
    """构造远程 OpenAI 兼容 embedding 函数（如火山方舟）。未配置则返回 None。"""
    from config import settings
    if not (settings.EMBEDDING_BASE_URL and settings.EMBEDDING_API_KEY and settings.EMBEDDING_MODEL):
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None

    client = OpenAI(
        base_url=settings.EMBEDDING_BASE_URL,
        api_key=settings.EMBEDDING_API_KEY,
        timeout=60.0,
    )
    model = settings.EMBEDDING_MODEL

    def _embed(texts: List[str]) -> List[List[float]]:
        # 分批请求，火山方舟 embedding 单次上限 10 条；加节流+429退避避免限流
        import time
        out: List[List[float]] = []
        batch_size = 10
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            for attempt in range(6):
                try:
                    resp = client.embeddings.create(model=model, input=batch)
                    out.extend(d.embedding for d in resp.data)
                    break
                except Exception as e:
                    # 429 或其它瞬时错误：指数退避后重试
                    is_rate = "429" in str(e) or "TooManyRequests" in str(e) or "RateLimit" in str(e)
                    if attempt == 5 or not is_rate:
                        raise
                    time.sleep(2 ** attempt)  # 1,2,4,8,16s
            # 批次间节流，控制在 ~1 QPS 以内
            # 批次间节流，保守设为 3 秒避免高频触发限流
            time.sleep(3.0)
        return out

    return _embed


def _get_embed_fn():
    """延迟加载 embedding 函数。优先级：远程 API > Sentence-Transformers > TF-IDF。"""
    global _embed_fn, _embed_is_semantic
    if _embed_fn is not None:
        return _embed_fn

    # 1) 远程 OpenAI 兼容 embedding（推荐）
    remote = _make_remote_embed_fn()
    if remote is not None:
        _embed_fn = remote
        _embed_is_semantic = True
        print("[vector_store] 使用远程 OpenAI 兼容 embedding")
        return _embed_fn

    # 2) Sentence-Transformers 本地模型
    try:
        from sentence_transformers import SentenceTransformer
        # 用轻量中文模型（约 100MB，首次自动下载）
        model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

        def _embed(texts: List[str]) -> List[List[float]]:
            embeddings = model.encode(texts, normalize_embeddings=True)
            return embeddings.tolist()

        _embed_fn = _embed
        _embed_is_semantic = True
        print("[vector_store] 使用 Sentence-Transformers embedding")
        return _embed_fn
    except ImportError:
        pass

    # 3) Fallback: TF-IDF + 余弦相似度（无需任何外部模型）
    print("[vector_store] 未配置语义 embedding，回退到 TF-IDF 检索")
    _embed_fn = _tfidf_embed
    _embed_is_semantic = False
    return _embed_fn


def clear_embed_cache():
    """清除 embedding 函数缓存，下次调用 _get_embed_fn 时会重新读取 .env 配置。
    前端保存 Embedding 设置后调用此函数，使新配置立即生效。"""
    global _embed_fn, _embed_is_semantic, _mem_vectors, _mem_chunks
    _embed_fn = None
    _embed_is_semantic = False
    _mem_vectors = []
    _mem_chunks = []


# ── 简易 TF-IDF（纯 Python，零依赖）──────────────────────────────

import re
import math

_tfidf_vocab: Dict[str, int] = {}
_tfidf_idf: Dict[str, float] = {}
_tfidf_docs: List[List[float]] = []


def _tokenize(text: str) -> List[str]:
    """简单中文+英文分词"""
    # 按空格、标点分词，同时保留中文字符单独切分
    text = re.sub(r"[^\w一-鿿]", " ", text.lower())
    tokens = []
    for word in text.split():
        if any('一' <= c <= '鿿' for c in word):
            # 中文词逐字 + 整个词
            tokens.append(word)
            tokens.extend(c for c in word if '一' <= c <= '鿿')
        else:
            tokens.append(word)
    return tokens


def _build_tfidf_index(chunks: List[Dict[str, Any]]):
    """构建 TF-IDF 索引（最大 5000 个 chunk 限制）"""
    global _tfidf_vocab, _tfidf_idf, _tfidf_docs

    # 安全上限：最多索引 5000 个块
    if len(chunks) > 5000:
        chunks = chunks[:5000]

    # 构建词表
    _tfidf_vocab = {}
    all_tokens = []
    for chunk in chunks:
        tokens = _tokenize(chunk["content"])
        all_tokens.append(tokens)
        for t in set(tokens):
            _tfidf_vocab[t] = _tfidf_vocab.get(t, 0) + 1

    vocab_size = len(_tfidf_vocab)
    doc_count = len(chunks)

    # 计算 IDF
    _tfidf_idf = {
        token: math.log((doc_count + 1) / (df + 1)) + 1
        for token, df in _tfidf_vocab.items()
    }

    # 构建文档向量
    _tfidf_docs = []
    for tokens in all_tokens:
        tf = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        vec = [tf.get(token, 0) * _tfidf_idf.get(token, 0) for token in _tfidf_vocab]
        _tfidf_docs.append(vec)


def _tfidf_embed(texts: List[str]) -> List[List[float]]:
    """用 TF-IDF 向量表示文本"""
    if not _tfidf_vocab:
        # 索引为空时返回零向量标记
        return [[0.0] for _ in texts]
    results = []
    for text in texts:
        tokens = _tokenize(text)
        tf = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        vec = [tf.get(token, 0) * _tfidf_idf.get(token, 0) for token in _tfidf_vocab]
        results.append(vec)
    return results


def _cosine_sim(a: List[float], b: List[float]) -> float:
    """余弦相似度"""
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


# ── ChromaDB 封装 ────────────────────────────────────────────────

_chroma_client = None
_chroma_collection = None


def _get_chroma_collection(persist_path: str):
    """延迟初始化 ChromaDB"""
    global _chroma_client, _chroma_collection
    if _chroma_collection is not None:
        return _chroma_collection

    try:
        import chromadb
        from chromadb.config import Settings as _ChromaSettings
        # 禁用 ChromaDB 匿名 telemetry：避免后台 posthog 上报线程阻塞进程退出，
        # 也去掉每次操作时的 "Failed to send telemetry event" 噪声
        _chroma_client = chromadb.PersistentClient(
            path=persist_path,
            settings=_ChromaSettings(anonymized_telemetry=False),
        )
        _chroma_collection = _chroma_client.get_or_create_collection(
            name="textbook_chunks",
            metadata={"hnsw:space": "cosine"}
        )
        print(f"[vector_store] ChromaDB 就绪 ({persist_path})")
        return _chroma_collection
    except ImportError:
        print("[vector_store] ChromaDB 未安装，使用内存检索")
        return None


# ── 内存向量索引（有语义 embedding 但无 ChromaDB 时用）──────────────

import json as _json

_mem_vectors: List[List[float]] = []   # 每个 chunk 的归一化向量
_mem_chunks: List[Dict[str, Any]] = []  # 对应 chunk 内容


def _normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return vec
    return [x / norm for x in vec]


def _mem_cache_path(persist_path: Optional[str]) -> Optional[Path]:
    if not persist_path:
        return None
    return Path(persist_path) / "mem_vectors.json"


def _build_memory_vector_index(chunks, embed_fn, persist_path: Optional[str] = None):
    """用 embed_fn 把所有 chunk 编码成向量存内存，并可持久化到磁盘避免重复编码。"""
    global _mem_vectors, _mem_chunks

    cache = _mem_cache_path(persist_path)
    # 尝试从磁盘加载缓存（chunk 数一致才复用）
    if cache and cache.exists():
        try:
            data = _json.loads(cache.read_text(encoding="utf-8"))
            if data.get("count") == len(chunks):
                _mem_vectors = data["vectors"]
                _mem_chunks = chunks
                print(f"[vector_store] 从缓存加载 {len(_mem_vectors)} 个向量")
                return
        except Exception:
            pass

    embeddings = embed_fn([c["content"] for c in chunks])
    _mem_vectors = [_normalize(e) for e in embeddings]
    _mem_chunks = chunks

    if cache:
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(
                _json.dumps({"count": len(chunks), "vectors": _mem_vectors}),
                encoding="utf-8",
            )
        except Exception as e:
            print(f"[vector_store] 向量缓存写入失败（非致命）: {e}")


def _search_memory_vector(query: str, top_k: int, embed_fn) -> List[Dict[str, Any]]:
    if not _mem_vectors:
        return []
    q_vec = _normalize(embed_fn([query])[0])
    scores = [(_cosine_sim(q_vec, v), i) for i, v in enumerate(_mem_vectors)]
    scores.sort(reverse=True)
    results = []
    for score, idx in scores[:top_k]:
        if idx < len(_mem_chunks):
            results.append({"content": _mem_chunks[idx]["content"], "score": round(score, 3)})
    return results


# ── 公共接口 ─────────────────────────────────────────────────────

def build_index(
    chunks: List[Dict[str, Any]],
    persist_path: Optional[str] = None,
    source_name: str = "textbook"
) -> int:
    """
    从分块列表构建检索索引。
    - 如果 ChromaDB 可用，写入持久化存储
    - 否则回退到 TF-IDF 内存索引
    返回索引的 chunk 数量。
    """
    if not chunks:
        return 0

    collection = _get_chroma_collection(persist_path) if persist_path else None

    if collection is not None:
        # 已有 collection 记录且 chunk 数一致 → 认为索引已就绪，跳过重建避免重复调 API
        try:
            existing_ids = collection.get()["ids"]
        except Exception:
            existing_ids = []
        if existing_ids and len(existing_ids) == len(chunks):
            print(f"[vector_store] ChromaDB 索引已存在（{len(existing_ids)} 个块），跳过重建")
            return len(chunks)

        # 需要重建：调 embedding API 编码所有 chunk
        embed_fn = _get_embed_fn()
        embeddings = embed_fn([c["content"] for c in chunks])
        ids = [f"{source_name}_{i}" for i in range(len(chunks))]
        metadatas = [{"char_start": c["char_start"], "char_end": c["char_end"]} for c in chunks]

        # 清除旧数据（若数量不匹配才走到这里）
        if existing_ids:
            collection.delete(ids=existing_ids)

        collection.add(
            ids=ids,
            documents=[c["content"] for c in chunks],
            embeddings=embeddings,
            metadatas=metadatas,
        )
        print(f"[vector_store] ChromaDB 索引 {len(chunks)} 个块")
    else:
        # 无 ChromaDB：若有语义 embedding（远程 API / ST）则建内存向量索引，否则 TF-IDF
        embed_fn = _get_embed_fn()
        if _embed_is_semantic:
            _build_memory_vector_index(chunks, embed_fn, persist_path)
            print(f"[vector_store] 内存向量索引 {len(chunks)} 个块（语义 embedding）")
        else:
            _build_tfidf_index(chunks)
            print(f"[vector_store] TF-IDF 索引 {len(chunks)} 个块")

    return len(chunks)


def search(
    query: str,
    top_k: int = 3,
    persist_path: Optional[str] = None,
    chunks: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    语义检索（或 TF-IDF 关键词检索），返回 top_k 个最相关的块。
    """
    # 安全上限
    top_k = min(top_k, 20)

    collection = _get_chroma_collection(persist_path) if persist_path else None

    if collection is not None:
        embed_fn = _get_embed_fn()
        query_embedding = embed_fn([query])[0]
        results = collection.query(query_embeddings=[query_embedding], n_results=top_k)
        docs = results.get("documents", [[]])[0]
        return [{"content": doc, "score": 1.0 - i * 0.1} for i, doc in enumerate(docs) if doc]
    elif _mem_vectors:
        # 内存语义向量检索
        return _search_memory_vector(query, top_k, _get_embed_fn())
    elif _tfidf_docs and chunks:
        # TF-IDF 检索
        query_vec = _tfidf_embed([query])[0]
        if not query_vec:
            return []
        scores = [(_cosine_sim(query_vec, doc_vec), i) for i, doc_vec in enumerate(_tfidf_docs)]
        scores.sort(reverse=True)
        results = []
        for score, idx in scores[:top_k]:
            if score > 0 and idx < len(chunks):
                results.append({"content": chunks[idx]["content"], "score": round(score, 3)})
        return results

    return []
