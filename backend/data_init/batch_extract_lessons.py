"""
batch_extract_lessons.py
批量从 PDF 教材抽取 13 个知识点的结构化 lesson JSON。
读取 book_chapter_map.json，遍历全部 KP，调用 extract_lessons 的逻辑。

用法：
  cd backend
  python -m data_init.batch_extract_lessons --all          # 全部 KP
  python -m data_init.batch_extract_lessons --kp "变量"    # 单个 KP
"""
import argparse
import json
import os
import sys
from pathlib import Path

# 确保 backend 在 sys.path 中
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from data_init.extract_lessons import read_pdf_pages, extract_with_llm
from llm.spark_client import SparkClient


OUTPUT_DIR = BACKEND_DIR / "data_init" / "lessons"
MAP_FILE = BACKEND_DIR / "data_init" / "book_chapter_map.json"


def load_map():
    """加载 book_chapter_map.json，返回 { kp: {pdf_path, pages} }"""
    with open(MAP_FILE, encoding="utf-8") as f:
        data = json.load(f)

    books = data["books"]
    kp_map = {}

    for kp, info in data["kp_to_pages"].items():
        book_key = info["book"]
        book = books[book_key]
        # book_chapter_map 中的路径相对于 PROJECT_DIR
        pdf_rel = book["path"]
        pdf_path = PROJECT_DIR / pdf_rel
        if not pdf_path.exists():
            # fallback: 尝试 资料/ 下匹配
            materials_dir = PROJECT_DIR / "资料"
            for f in materials_dir.iterdir():
                if f.suffix.lower() == ".pdf":
                    pdf_path = f
                    print(f"  ⚠ 路径映射失败，使用 fallback: {pdf_path}")
                    break
            else:
                print(f"  ❌ 找不到 PDF: {pdf_rel}")
                continue

        pages_str = info["pages"]
        # 解析页码范围 "39-51" 或 "200-210,258-280"
        ranges = []
        for part in pages_str.replace(",", " ").split():
            part = part.strip()
            if "-" in part:
                a, b = part.split("-", 1)
                ranges.append((int(a), int(b)))
            else:
                n = int(part)
                ranges.append((n, n))

        note = info.get("note", "")
        kp_map[kp] = {
            "pdf_path": str(pdf_path),
            "ranges": ranges,
            "note": note,
        }

    return kp_map


def generate_one(kp: str, info: dict, client: SparkClient) -> dict:
    """为一个 KP 读取 PDF → LLM 抽取 → 返回 lesson dict"""
    pdf_path = info["pdf_path"]
    ranges = info["ranges"]
    note = info.get("note", "")

    print(f"\n{'='*60}")
    print(f"📖 KP: {kp}")
    if note:
        print(f"   📝 {note}")
    print(f"   📄 PDF: {os.path.basename(pdf_path)}")
    page_desc = ", ".join(f"{a}-{b}" for a, b in ranges)
    print(f"   📄 页码: {page_desc}")

    # 读取 PDF 指定页面
    chunks = []
    for start, end in ranges:
        text = read_pdf_pages(pdf_path, start, end)
        chunks.append(text)
    source_text = "\n\n".join(chunks)

    print(f"   📝 源文本: {len(source_text)} 字符")

    # LLM 抽取
    print(f"   🤖 调用 LLM 生成 lesson...")
    result = extract_with_llm(kp, source_text, client)

    if "kp" not in result:
        result["kp"] = kp

    return result


def main():
    parser = argparse.ArgumentParser(description="批量从教材抽取 lesson JSON")
    parser.add_argument("--all", action="store_true", help="处理全部 13 个 KP")
    parser.add_argument("--kp", help="只处理指定一个 KP")
    args = parser.parse_args()

    kp_map = load_map()
    print(f"📚 加载了 {len(kp_map)} 个知识点的页码映射")
    print(f"📂 输出目录: {OUTPUT_DIR}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.kp:
        if args.kp not in kp_map:
            print(f"❌ 未知 KP: {args.kp}")
            print(f"   可用 KP: {', '.join(sorted(kp_map.keys()))}")
            sys.exit(1)
        targets = {args.kp: kp_map[args.kp]}
    elif args.all:
        targets = kp_map
    else:
        print("请指定 --all 或 --kp <知识点名>")
        sys.exit(1)

    client = SparkClient()

    success = 0
    failed = []

    for kp, info in targets.items():
        output_path = OUTPUT_DIR / f"{kp}.json"

        # 检查是否已存在
        if output_path.exists():
            print(f"\n⏭  跳过 {kp}（已存在: {output_path}）")
            continue

        try:
            result = generate_one(kp, info, client)
            output = json.dumps(result, ensure_ascii=False, indent=2)
            output_path.write_text(output, encoding="utf-8")
            print(f"   ✅ 已保存: {output_path}")
            print(f"      标题: {result.get('title', 'N/A')}")
            print(f"      sections 数: {len(result.get('sections', []))}")
            success += 1
        except Exception as e:
            print(f"   ❌ 失败: {e}")
            import traceback
            traceback.print_exc()
            failed.append(kp)

    print(f"\n{'='*60}")
    print(f"✅ 成功: {success}, ❌ 失败: {len(failed)}")
    if failed:
        print(f"   失败列表: {failed}")


if __name__ == "__main__":
    main()
