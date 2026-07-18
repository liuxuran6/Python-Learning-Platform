"""
import_lessons.py
批量从 data_init/lessons/ 目录读取 JSON 文件，导入到数据库 lessons 表。

用法:
  cd backend
  python -m data_init.import_lessons
  python -m data_init.import_lessons --dry-run
"""
import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from models.database import SessionLocal, init_db
from models.lesson import Lesson


LESSON_DIR = BACKEND_DIR / "data_init" / "lessons"


def _normalize_sections(sections):
    """确保 sections 是 JSON 字符串"""
    if isinstance(sections, str):
        return sections
    if isinstance(sections, list):
        return json.dumps(sections, ensure_ascii=False)
    return "[]"


def import_lessons(dry_run: bool = False):
    init_db()
    db = SessionLocal()

    json_files = sorted(LESSON_DIR.glob("*.json"))
    if not json_files:
        print("[import] 没有找到 lesson 文件！")
        return

    all_lessons = []

    for f in json_files:
        kp = f.stem
        if kp == "python_intro":
            continue  # 旧文件，Python入门已生成

        data = json.loads(f.read_text(encoding="utf-8"))

        knowledge_point = data.get("kp", kp)
        title = data.get("title", kp)
        content = data.get("content", "")
        code_example = data.get("code_example", data.get("codeExample", ""))
        sections = _normalize_sections(data.get("sections", []))

        all_lessons.append({
            "knowledge_point": knowledge_point,
            "title": title,
            "content": content,
            "code_example": code_example,
            "sections": sections,
        })

    print(f"[import] 准备导入 {len(all_lessons)} 条知识点讲解:")
    for l_data in all_lessons:
        n_sections = len(json.loads(l_data["sections"])) if isinstance(l_data["sections"], str) and l_data["sections"] else 0
        print(f"    {l_data['knowledge_point']}: \"{l_data['title']}\" ({n_sections} sections)")

    if dry_run:
        print("\n[import] 这是 dry run，未实际写入数据库")
        return

    # 清空旧数据
    existing = db.query(Lesson).count()
    if existing > 0:
        print(f"\n[import] 数据库中已有 {existing} 条讲解，将清空后重新导入")
        db.query(Lesson).delete()

    for l_data in all_lessons:
        lesson = Lesson(**l_data)
        db.add(lesson)

    db.commit()
    print(f"[import] 成功导入 {len(all_lessons)} 条知识点讲解")


def main():
    parser = argparse.ArgumentParser(description="从 JSON 文件批量导入知识点讲解")
    parser.add_argument("--dry-run", action="store_true", help="只看不动数据库")
    args = parser.parse_args()
    import_lessons(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
