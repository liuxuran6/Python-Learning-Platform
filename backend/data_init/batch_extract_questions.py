"""
batch_extract_questions.py
批量从 lesson JSON 为全部 13 个知识点生成题目。
采用小批次策略：每次 LLM 调用生成 8 道题，分 3 批 → 每个 KP 24 道题。

用法：
  cd backend
  python -m data_init.batch_extract_questions --all
  python -m data_init.batch_extract_questions --kp "变量"
"""
import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from data_init.extract_questions import generate_questions
from llm.spark_client import SparkClient


LESSON_DIR = BACKEND_DIR / "data_init" / "lessons"
OUTPUT_DIR = BACKEND_DIR / "data_init" / "questions"
QUESTIONS_PER_BATCH = 8
BATCHES_PER_KP = 3  # 3 batches × 8 = 24 questions per KP


def generate_one_kp(kp: str, lesson: dict, client: SparkClient) -> list:
    """分 3 批生成，累积 24 道题"""
    all_questions = []
    for batch_idx in range(BATCHES_PER_KP):
        batch_count = QUESTIONS_PER_BATCH
        print(f"    第 {batch_idx+1}/{BATCHES_PER_KP} 批 ({batch_count} 道)...", end=" ")
        try:
            questions = generate_questions(kp, lesson, batch_count, client)
            all_questions.extend(questions)
            print(f"✓ 生成 {len(questions)} 道")
        except Exception as e:
            print(f"✗ 失败: {e}")
            # 继续下一批，不中断
    return all_questions


def main():
    parser = argparse.ArgumentParser(description="批量生成 13 个 KP 的题目（小批次）")
    parser.add_argument("--all", action="store_true", help="处理全部 KP")
    parser.add_argument("--kp", help="只处理一个 KP")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 确定要处理哪些 KP
    all_kps = sorted(f.stem for f in LESSON_DIR.glob("*.json"))
    # 处理重复: python_intro 和 Python入门 是同一个
    all_kps = sorted(set(k for k in all_kps if k != "python_intro"))
    if not all_kps:
        print("❌ 没有找到 lesson 文件！请先运行 batch_extract_lessons.py")
        sys.exit(1)

    if args.kp:
        if args.kp not in all_kps:
            print(f"❌ 未知 KP: {args.kp}")
            print(f"   可用 KP: {', '.join(all_kps)}")
            sys.exit(1)
        targets = [args.kp]
    elif args.all:
        targets = all_kps
    else:
        print("请指定 --all 或 --kp <知识点名>")
        sys.exit(1)

    print(f"📚 找到 {len(all_kps)} 个 lesson 文件")
    print(f"🎯 目标 KP: {len(targets)} 个")
    print(f"📊 每个 KP: {BATCHES_PER_KP} 批 × {QUESTIONS_PER_BATCH} 题/批 ≈ {BATCHES_PER_KP * QUESTIONS_PER_BATCH} 题")
    print(f"📂 输出目录: {OUTPUT_DIR}")
    print()

    client = SparkClient()
    success = 0
    skipped = 0
    failed = []

    for i, kp in enumerate(targets):
        output_path = OUTPUT_DIR / f"{kp}.json"

        if output_path.exists():
            existing = json.loads(output_path.read_text(encoding="utf-8"))
            if isinstance(existing, list) and len(existing) >= 20:
                print(f"⏭  跳过 {kp}（已存在 {len(existing)} 道题: {output_path}）")
                skipped += 1
                continue

        lesson_path = LESSON_DIR / f"{kp}.json"
        if not lesson_path.exists():
            # fallback: try python_intro for Python入门
            if kp == "Python入门":
                lesson_path = LESSON_DIR / "python_intro.json"
            if not lesson_path.exists():
                print(f"❌ {kp}: lesson 文件不存在（{lesson_path}）")
                failed.append(kp)
                continue

        try:
            lesson = json.loads(lesson_path.read_text(encoding="utf-8"))
            print(f"🤖 [{i+1}/{len(targets)}] {kp}")
            questions = generate_one_kp(kp, lesson, client)

            if not questions:
                print(f"  ❌ 没有生成任何题目")
                failed.append(kp)
                continue

            # 质量检查
            issue_count = 0
            for j, q in enumerate(questions):
                if not isinstance(q.get("answer"), int) or not (0 <= q.get("answer", -1) <= 3):
                    issue_count += 1
                opts = q.get("options")
                if not isinstance(opts, list) or len(opts) != 4:
                    issue_count += 1

            output = json.dumps(questions, ensure_ascii=False, indent=2)
            output_path.write_text(output, encoding="utf-8")
            print(f"  ✅ 已保存 {len(questions)} 道题 -> {output_path.name}", end="")
            if issue_count > 0:
                print(f"（{issue_count} 道有质量问题，需审核）")
            else:
                print()
            success += 1

        except Exception as e:
            print(f"  ❌ 失败: {e}")
            import traceback
            traceback.print_exc()
            failed.append(kp)

    print(f"\n{'='*60}")
    print(f"✅ 成功: {success}, ⏭ 跳过: {skipped}, ❌ 失败: {len(failed)}")
    if failed:
        print(f"   失败列表: {failed}")


if __name__ == "__main__":
    main()
