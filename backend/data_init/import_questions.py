"""
import_questions.py
批量从 data_init/questions/ 目录读取 JSON 文件，导入到数据库 questions 表。
跳过 seed_data.py 中的旧数据，改为从文件读取。

用法:
  cd backend
  python -m data_init.import_questions
  python -m data_init.import_questions --dry-run
"""
import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from models.database import SessionLocal, init_db
from models.question import Question


QUESTION_DIR = BACKEND_DIR / "data_init" / "questions"


def _normalize_options(opts):
    """确保选项是 JSON 字符串"""
    if isinstance(opts, str):
        return opts
    if isinstance(opts, list):
        return json.dumps(opts, ensure_ascii=False)
    return json.dumps([str(opts)], ensure_ascii=False)


def _normalize_hints(hints):
    """确保提示是 JSON 字符串"""
    if isinstance(hints, str):
        return hints
    if isinstance(hints, list):
        return json.dumps(hints, ensure_ascii=False)
    return json.dumps([str(hints)], ensure_ascii=False)


def import_questions(dry_run: bool = False):
    init_db()
    db = SessionLocal()

    json_files = sorted(QUESTION_DIR.glob("*.json"))
    if not json_files:
        print("[import] 没有找到题目文件！请先运行 batch_extract_questions.py")
        return

    all_questions = []

    for f in json_files:
        kp = f.stem
        if kp == "python_intro":
            continue  # 跳过旧文件

        data = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            print(f"[import] {kp}: 文件不是数组，跳过")
            continue

        for q in data:
            # 兼容不同字段名
            knowledge_point = q.get("kp", q.get("knowledge_point", kp))
            difficulty = q.get("difficulty", "基础")
            # 映射中文难度到英文
            diff_map = {"入门": "beginner", "基础": "intermediate", "进阶": "advanced"}
            difficulty = diff_map.get(difficulty, difficulty)

            question_type = q.get("question_type", "practice")
            # 兼容中文题型和难度标记
            type_map = {"choice": "practice", "boss": "boss"}
            question_type = type_map.get(question_type, question_type)
            # 进阶难度的选择题打上 boss 标签，确保 Boss 战有题可用
            # (code 类型题保留原样，不参与该推断)
            if difficulty == "advanced" and question_type == "practice":
                question_type = "boss"

            question_text = q.get("question", q.get("question_text", ""))
            options = _normalize_options(q.get("options", []))
            answer = str(q.get("answer", 0))
            explanation = q.get("explanation", "")
            hints = _normalize_hints(q.get("hints", []))

            # code 类型题的元数据（起始代码、判定方式、测试用例、参考解等）
            code_meta = None
            if q.get("code_meta") is not None:
                cm = q["code_meta"]
                code_meta = cm if isinstance(cm, str) else json.dumps(cm, ensure_ascii=False)

            all_questions.append({
                "knowledge_point": knowledge_point,
                "difficulty": difficulty,
                "question_type": question_type,
                "question_text": question_text,
                "options": options,
                "answer": answer,
                "explanation": explanation,
                "hints": hints,
                "code_meta": code_meta,
            })

    # 按 KP 分组显示统计
    from collections import Counter
    kp_counts = Counter(q["knowledge_point"] for q in all_questions)
    print(f"[import] 准备导入 {len(all_questions)} 道题目:")
    for kp, count in sorted(kp_counts.items()):
        print(f"    {kp}: {count} 题")

    if dry_run:
        print("\n[import] 这是 dry run，未实际写入数据库")
        return

    # 清空旧数据
    existing = db.query(Question).count()
    if existing > 0:
        print(f"\n[import] 数据库中已有 {existing} 道题目，将清空后重新导入")
        db.query(Question).delete()

    for q_data in all_questions:
        question = Question(**q_data)
        db.add(question)

    db.commit()
    print(f"[import] 成功导入 {len(all_questions)} 道题目")


def main():
    parser = argparse.ArgumentParser(description="从 JSON 文件批量导入题目")
    parser.add_argument("--dry-run", action="store_true", help="只看不动数据库")
    args = parser.parse_args()
    import_questions(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
