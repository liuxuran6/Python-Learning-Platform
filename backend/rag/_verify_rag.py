# -*- coding: utf-8 -*-
"""
RAG 端到端验证脚本。
用法：cd backend && venv/Scripts/python.exe rag/_verify_rag.py
验证：缓存加载速度、语义检索、完整问答（需配置 LLM_API_KEY 才测问答）。
"""
import warnings
warnings.filterwarnings("ignore")

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
load_dotenv(str(Path(__file__).resolve().parent.parent / ".env"))

from rag.retriever import initialize_textbook, retrieve, rag_answer


def main():
    t0 = time.time()
    n = initialize_textbook()
    print(f"[1] 索引加载：{n} chunks，用时 {time.time() - t0:.1f}s（缓存命中应 < 2s）")

    print("\n[2] 语义检索测试：")
    queries = [
        "Python 列表和元组的区别",
        "怎么定义一个函数",
        "for 循环怎么用",
        "如何处理异常",
    ]
    for q in queries:
        res = retrieve(q, top_k=2)
        score = res[0]["score"] if res else "N/A"
        preview = res[0]["content"][:60].replace("\n", " ") if res else "无结果"
        print(f"  [{q}] -> {len(res)} 段, top={score}")
        print(f"      {preview}")

    # 需要 LLM key 才测完整问答
    from config import settings
    if settings.LLM_API_KEY:
        print("\n[3] 完整 RAG 问答测试：")
        from llm.spark_client import client
        ans = rag_answer(client, "Python 中列表和元组有什么区别？")
        print(f"  回答：{ans[:200]}...")
    else:
        print("\n[3] 跳过问答测试（未配置 LLM_API_KEY）")

    print("\n✅ RAG 验证完成")


if __name__ == "__main__":
    main()
