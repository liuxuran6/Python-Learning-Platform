"""
rag/retriever.py
检索接口：组合 loader + vector_store，提供高层 API。
"""
from typing import List, Dict, Any, Optional
from pathlib import Path

from config import settings
from rag.loader import load_and_chunk
from rag.vector_store import build_index, search


# 全局缓存：已构建索引的 chunk 列表
_indexed_chunks: Optional[List[Dict[str, Any]]] = None
_index_source: Optional[str] = None


def initialize_textbook(source_path: Optional[str] = None) -> int:
    """
    加载教材并构建检索索引。只需在启动时调用一次。
    source_path: PDF/TXT 文件路径。留空则跳过。
    返回索引的 chunk 数量。
    """
    global _indexed_chunks, _index_source

    if not source_path:
        # 尝试默认路径
        from config import BASE_DIR as CFG_BASE_DIR
        candidates = [
            CFG_BASE_DIR / "data_init" / "textbook.pdf",
            CFG_BASE_DIR / "data_init" / "textbook.txt",
            CFG_BASE_DIR.parent / "资料" / "textbook.pdf",
        ]
        source_path = next((str(p) for p in candidates if p.exists()), None)

        # 未找到固定名，则自动发现 资料/ 下的 PDF，优先“从入门到实践”（贴合初学者定位）
        if not source_path:
            ziliao = CFG_BASE_DIR.parent / "资料"
            if ziliao.exists():
                pdfs = sorted(ziliao.glob("*.pdf"))
                preferred = [p for p in pdfs if "入门" in p.name or "实践" in p.name]
                pick = preferred[0] if preferred else (pdfs[0] if pdfs else None)
                if pick:
                    source_path = str(pick)

    if not source_path:
        print("[retriever] 未找到教材文件，RAG 模块以空索引启动。放一个 textbook.pdf 到 data_init/ 即可启用。")
        return 0

    chunks = load_and_chunk(source_path)
    persist = settings.VECTOR_DB_PATH if settings.VECTOR_DB_PATH else None
    count = build_index(chunks, persist_path=persist, source_name="textbook")

    _indexed_chunks = chunks
    _index_source = source_path
    print(f"[retriever] 教材索引就绪：{count} chunks from {Path(source_path).name}")
    return count


def retrieve(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """
    检索与查询最相关的教材段落。
    返回 [{"content": "...", "score": 0.95}, ...]
    """
    if _indexed_chunks is None:
        # 懒加载
        initialize_textbook()
    if not _indexed_chunks:
        return []

    persist = settings.VECTOR_DB_PATH if settings.VECTOR_DB_PATH else None
    return search(query, top_k=top_k, persist_path=persist, chunks=_indexed_chunks)


def rag_answer(client, query: str) -> str:
    """
    完整的 RAG 问答：
    1. 检索相关段落
    2. 拼接 prompt
    3. 调用 LLM 生成回答

    client: SparkClient 实例
    query: 学生问题
    """
    results = retrieve(query, top_k=3)

    if not results:
        # 无相关教材内容，直接用 LLM 回答
        messages = [
            {"role": "system", "content": "你是一位Python编程辅导员。学生的这个问题在教材中找不到相关内容，请根据你的知识给出清晰易懂的回答。"},
            {"role": "user", "content": query}
        ]
        return client.chat(messages, temperature=0.7)

    # 拼接上下文
    context = "\n\n---\n\n".join(r["content"] for r in results)

    system_prompt = """你是一位Python编程辅导员。请根据以下教材内容回答学生的问题。
如果教材内容不包含答案，可以结合你的知识补充，但要说明哪些是教材内容、哪些是延伸知识。
回答要清晰易懂，适合初学者。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"教材参考内容：\n\n{context}\n\n---\n\n学生问题：{query}"}
    ]
    return client.chat(messages, temperature=0.5)
