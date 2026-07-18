"""
rag/loader.py
PDF 加载与文本切分 — 用 PyPDF2（零额外依赖）加载教材 PDF，
分块后写入本地文件供 vector_store 建索引。
"""
from pathlib import Path
from typing import List, Dict, Any


CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def load_pdf_text(pdf_path: str) -> str:
    """提取 PDF 全文（纯文本）。优先用 pypdf，回退 PyPDF2。"""
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            raise ImportError(
                "未安装 PDF 解析库。请运行: pip install pypdf\n"
                "或直接使用纯文本文件作为教材源。"
            )

    text_parts = []
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    except Exception as e:
        raise RuntimeError(f"PDF 读取失败: {e}")
    return "\n\n".join(text_parts)


def load_txt_text(txt_path: str) -> str:
    """读取纯文本教材文件。"""
    return Path(txt_path).read_text(encoding="utf-8")


def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[Dict[str, Any]]:
    """
    将长文本切分为重叠的块。
    返回 [{"index": 0, "content": "...", "char_start": 0, "char_end": 800}, ...]
    """
    chunks = []
    start = 0
    index = 0
    text_len = len(text)
    overlap = min(overlap, max(chunk_size - 1, 1))

    while start < text_len:
        end = min(start + chunk_size, text_len)
        # 尽量在句号或换行处断开
        if end < text_len:
            for sep in ["\n\n", "。", "\n", ". "]:
                pos = text.rfind(sep, start + chunk_size // 2, end)
                if pos != -1:
                    end = pos + len(sep)
                    break

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append({
                "index": index,
                "content": chunk_text,
                "char_start": start,
                "char_end": end,
            })
            index += 1

        # 推进 start：至少前进 1 个字符，防止死循环
        # 同时确保 next_start 严格大于 start
        next_start = max(end - overlap, start + chunk_size) if chunk_size > 0 else start + 1
        if next_start <= start or next_start >= text_len:
            break
        start = next_start

    return chunks


def load_and_chunk(source_path: str) -> List[Dict[str, Any]]:
    """
    自动判断文件类型（PDF / TXT），加载并分块。
    """
    path = Path(source_path)
    if not path.exists():
        raise FileNotFoundError(f"教材文件不存在: {source_path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = load_pdf_text(str(path))
    elif suffix in (".txt", ".md", ""):
        text = load_txt_text(str(path))
    else:
        raise ValueError(f"不支持的文件类型: {suffix}")

    return split_text(text)
