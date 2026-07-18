"""
extract_questions.py
基于一个 KP + lesson 内容，生成 20-30 道结构化 question。

用法：
  python -m data_init.extract_questions --kp "Python入门" --lesson lesson_python_intro.json --count 25
  python -m data_init.extract_questions --kp "Python入门" --lesson lesson.json --count 25 --output questions_python_intro.json
  python -m data_init.extract_questions --kp "Python入门" --lesson lesson.json --count 25 --auto-confirm

输出 JSON 是数组，元素形如：
{
  "kp": "Python入门",
  "difficulty": "入门" | "基础" | "进阶",
  "question_type": "choice" | "code" | "judge",
  "question": "题干",
  "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
  "answer": 0-3 (正确答案索引),
  "explanation": "详细解析（包含为什么对、为什么其他错）",
  "hints": ["提示1", "提示2"]
}
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from llm.spark_client import SparkClient


SYSTEM_PROMPT = """你是一位严谨的 Python 考试命题老师，熟悉 Bloom 分类法和难度递进。

命题要求：
1. 题干清晰、不超纲，考点明确指向本知识点
2. 选项 4 个，长度相近、无暗示性词汇（不出现"以上都不对"）
3. 正确答案索引 answer 是 0-3 的整数
4. explanation 必须包含：为什么这个答案对、为什么其他选项错、考察什么知识点
5. hints 给出 2 个递进提示，第一眼看不出答案时给方向，仍看不出时给关键线索
6. 难度按"入门:基础:进阶 ≈ 8:5:2"分布（count=25 时即 20:18:7；count=30 时即 24:21:9）
7. 题型以 choice 为主，可少量 code 概念判断题（用代码片段做选项让用户选输出/选错误行）
8. 题与题之间考点不重复（不连续出两道几乎一样的题）

只返回 JSON 数组，不要其他文字。
"""


def build_prompt(kp: str, lesson: dict, count: int) -> str:
    lesson_summary = json.dumps({
        "title": lesson.get("title", ""),
        "content": lesson.get("content", ""),
        "code_example": lesson.get("code_example", ""),
        "sections": [
            {"title": s.get("title"), "content": s.get("content")}
            for s in lesson.get("sections", [])
        ],
    }, ensure_ascii=False)

    return f"""知识点：{kp}
本节讲解内容（已结构化）：
{lesson_summary}

请基于以上讲解内容，生成 {count} 道题目，严格按以下 JSON 数组格式返回：

[
  {{
    "kp": "{kp}",
    "difficulty": "入门" | "基础" | "进阶",
    "question_type": "choice",
    "question": "题干（中文，一句话）",
    "options": ["A. 选项1", "B. 选项2", "C. 选项3", "D. 选项4"],
    "answer": 0,
    "explanation": "解析（80-150 字）",
    "hints": ["提示1（不直接给答案）", "提示2（更具体的线索）"]
  }},
  ...共 {count} 道
]
"""


def generate_questions(kp: str, lesson: dict, count: int, client: SparkClient) -> list:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_prompt(kp, lesson, count)},
    ]
    raw = client.chat(messages, temperature=0.6, max_tokens=10000)

    text = raw.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1] if text.count("```") >= 2 else text
        if text.startswith("json"):
            text = text[4:]
        text = text.strip().rstrip("`").strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"⚠ LLM 返回的不是合法 JSON: {e}", file=sys.stderr)
        print(f"原始返回（前 800 字）: {raw[:800]}", file=sys.stderr)
        raise

    if not isinstance(result, list):
        raise ValueError(f"LLM 返回的不是数组，而是 {type(result).__name__}")

    for i, q in enumerate(result):
        if "kp" not in q:
            q["kp"] = kp
        if not isinstance(q.get("answer"), int) or not (0 <= q["answer"] <= 3):
            print(f"⚠ 第 {i+1} 题 answer 字段异常: {q.get('answer')}", file=sys.stderr)
        if not isinstance(q.get("options"), list) or len(q["options"]) != 4:
            print(f"⚠ 第 {i+1} 题 options 数量不是 4: {len(q.get('options', []))}", file=sys.stderr)

    return result


def main():
    parser = argparse.ArgumentParser(description="为一个 KP 生成 20-30 道题")
    parser.add_argument("--kp", required=True)
    parser.add_argument("--lesson", required=True, help="lesson JSON 路径（extract_lessons.py 的输出）")
    parser.add_argument("--count", type=int, default=25, help="题目数量（默认 25，建议 20-30）")
    parser.add_argument("--output", help="输出 JSON 路径（默认打印到 stdout）")
    parser.add_argument("--auto-confirm", action="store_true", help="不询问直接输出")
    args = parser.parse_args()

    lesson_path = Path(args.lesson)
    if not lesson_path.exists():
        print(f"❌ lesson 文件不存在: {args.lesson}", file=sys.stderr)
        sys.exit(1)
    lesson = json.loads(lesson_path.read_text(encoding="utf-8"))

    print(f"📖 读取 lesson: {lesson_path}")
    print(f"🤖 调用 LLM 生成 {args.count} 道题...")
    client = SparkClient()
    questions = generate_questions(args.kp, lesson, args.count, client)

    if not args.auto_confirm and not args.output:
        print(f"\n已生成 {len(questions)} 道题（前 3 题预览）：")
        for q in questions[:3]:
            print(f"  - [{q.get('difficulty')}] {q.get('question')[:60]}...")
        print()

    output = json.dumps(questions, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"✅ 已保存到 {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
