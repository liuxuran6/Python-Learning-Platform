"""
extract_lessons.py
从一个 KP 的原始材料（PDF 或纯文本）抽取并生成结构化 lesson。

用法：
  # 从 PDF 指定页码范围
  python -m data_init.extract_lessons --kp "Python入门" \\
      --pdf "C:\\Users\\PC\\Desktop\\A3（new)\\资料\\Python编程：从入门到实践（第3版）.pdf" \\
      --pages 39-51

  # 从纯文本
  python -m data_init.extract_lessons --kp "Python入门" --text "raw text here..."

  # 保存到文件
  python -m data_init.extract_lessons --kp "Python入门" --pages 39-51 \\
      --pdf ... --output lesson_python_intro.json

输出 JSON：
{
  "kp": "Python入门",
  "title": "...",
  "content": "300-500 字精炼讲解",
  "code_example": "可运行示例",
  "sections": [
    {"title": "...", "content": "...", "code_example": "..."},
    ...
  ]
}
"""
import argparse
import json
import sys
from pathlib import Path

from llm.spark_client import SparkClient


SYSTEM_PROMPT = """你是一位经验丰富的 Python 教学设计师，擅长把教材原文改写成适合初学者的结构化讲解。

要求：
1. 总讲解文字（content 字段）控制在 300-500 字之间
2. 拆成 3-5 个小节（sections 数组），每节 50-150 字 + 可选代码示例
3. 每节有清晰的 title（用动词开头，例"理解变量"），不能是抽象名词
4. 代码示例必须能直接运行，包含注释
5. 语言风格：亲切、具体、举生活化例子，避免堆术语
6. 用中文输出
"""


def read_pdf_pages(pdf_path: str, start: int, end: int) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        print("需要 pypdf 库：pip install pypdf", file=sys.stderr)
        sys.exit(1)

    reader = PdfReader(pdf_path)
    total = len(reader.pages)
    if start < 1 or end > total:
        print(f"⚠ 警告: 范围 {start}-{end} 超出 PDF 总页数 {total}", file=sys.stderr)
    chunks = []
    for i in range(max(0, start - 1), min(total, end)):
        try:
            text = reader.pages[i].extract_text() or ""
        except Exception as e:
            print(f"  · 跳过页 {i+1}: {e}", file=sys.stderr)
            text = ""
        chunks.append(text)
    return "\n\n".join(chunks)


def read_pdf_full(pdf_path: str, max_chars: int = 8000) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        print("需要 pypdf 库：pip install pypdf", file=sys.stderr)
        sys.exit(1)
    reader = PdfReader(pdf_path)
    chunks = []
    total = 0
    for page in reader.pages:
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        chunks.append(text)
        total += len(text)
        if total > max_chars:
            break
    return "\n\n".join(chunks)[:max_chars]


def build_prompt(kp: str, source_text: str) -> str:
    return f"""知识点名称：{kp}

下面是关于这个知识点的原始教材内容（可能含目录页、章节介绍、示例代码等，已截取相关章节）：

---
{source_text}
---

请把上面的内容整理成结构化教学材料，按以下 JSON 格式返回（必须是合法 JSON，不要加任何额外说明文字）：

{{
  "kp": "{kp}",
  "title": "本节标题（10-20 字）",
  "content": "本节总讲解（300-500 字精炼文字，不含代码块）",
  "code_example": "一个最小可运行的完整代码示例（10-25 行，含注释）",
  "sections": [
    {{
      "title": "第 1 节标题（动词开头，4-10 字）",
      "content": "第 1 节讲解（50-150 字）",
      "code_example": "第 1 节代码示例（可空 null）"
    }},
    ... 3-5 个小节
  ]
}}
"""


def extract_with_llm(kp: str, source_text: str, client: SparkClient) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_prompt(kp, source_text)},
    ]
    raw = client.chat(messages, temperature=0.3, max_tokens=4000)

    text = raw.strip()
    if text.startswith("```"):
        parts = text.split("```")
        if len(parts) >= 3:
            text = parts[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
    text = text.strip().rstrip("`").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        print(f"⚠ LLM 返回的不是合法 JSON: {e}", file=sys.stderr)
        print(f"原始返回（前 500 字）: {raw[:500]}", file=sys.stderr)
        raise


def parse_pages(pages_str: str):
    if not pages_str:
        return None
    parts = [p.strip() for p in pages_str.replace(",", " ").split() if p.strip()]
    ranges = []
    for p in parts:
        if "-" in p:
            a, b = p.split("-", 1)
            ranges.append((int(a), int(b)))
        else:
            n = int(p)
            ranges.append((n, n))
    return ranges


def main():
    parser = argparse.ArgumentParser(description="从原始材料抽取结构化 lesson")
    parser.add_argument("--kp", required=True, help="知识点名称")
    parser.add_argument("--pdf", help="PDF 教材路径")
    parser.add_argument("--text", help="直接传入纯文本")
    parser.add_argument("--pages", help="PDF 页码范围，如 '39-51' 或 '50-65,200-210'")
    parser.add_argument("--output", help="输出 JSON 路径（默认打印到 stdout）")
    args = parser.parse_args()

    if not args.pdf and not args.text:
        parser.error("必须提供 --pdf 或 --text 之一")

    if args.pdf:
        if args.pages:
            page_ranges = parse_pages(args.pages)
            print(f"📖 读取 PDF: {args.pdf}")
            print(f"📄 页码范围: {args.pages}")
            chunks = []
            for start, end in page_ranges:
                chunks.append(read_pdf_pages(args.pdf, start, end))
            source_text = "\n\n".join(chunks)
        else:
            print(f"📖 读取 PDF 全文: {args.pdf}")
            source_text = read_pdf_full(args.pdf)
    else:
        source_text = args.text
    print(f"📝 源文本长度: {len(source_text)} 字符")

    print("🤖 调用 LLM 生成结构化 lesson...")
    client = SparkClient()
    result = extract_with_llm(args.kp, source_text, client)

    if "kp" not in result:
        result["kp"] = args.kp

    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"✅ 已保存到 {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
