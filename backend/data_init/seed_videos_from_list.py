"""
seed_videos_from_list.py
把用户提供的 B 站视频清单批量写入 videos 表。

输入 JSON 格式（数组）：
[
  {
    "kp": "变量",
    "bv_id": "BV1xx411c7mD",
    "title": "Python 变量入门 10 分钟讲清楚",
    "duration": "10:23",
    "author": "黑马程序员",
    "difficulty": "入门",        // 入门 / 基础 / 进阶
    "video_type": "讲解"          // 讲解 / 实战 / 习题解析
  },
  ...
]

用法：
  python -m data_init.seed_videos_from_list --input videos.json
  python -m data_init.seed_videos_from_list --input videos.json --dry-run
"""
import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

from sqlalchemy.orm import Session
from models.database import SessionLocal, init_db
from models.video import Video


def _url_from_bvid(bv_id: str) -> str:
    bv = bv_id.strip()
    if bv.lower().startswith("bv"):
        return f"https://www.bilibili.com/video/{bv}"
    return f"https://www.bilibili.com/video/BV{bv}"


def _existing_keys(db: Session) -> set:
    """返回已存在的 (BV号, 标题) 集合，用于去重"""
    rows = db.query(Video.url, Video.title).all()
    result = set()
    for url, title in rows:
        if not url:
            continue
        bv = ""
        for prefix in ("https://www.bilibili.com/video/BV", "https://www.bilibili.com/video/bv"):
            if url.startswith(prefix):
                bv = url[len(prefix):].upper()
                break
        if bv:
            result.add((bv, (title or "").strip()))
    return result


def seed_from_json(json_path: str, dry_run: bool = False) -> Dict[str, int]:
    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("JSON 顶层必须是数组")

    init_db()
    db = SessionLocal()
    stats = {"inserted": 0, "skipped": 0, "invalid": 0}

    existing = set() if dry_run else _existing_keys(db)

    try:
        for i, item in enumerate(raw, 1):
            kp = (item.get("kp") or "").strip()
            bv = (item.get("bv_id") or "").strip()
            title = (item.get("title") or "").strip()
            difficulty = (item.get("difficulty") or "入门").strip()
            video_type = (item.get("video_type") or "讲解").strip()
            duration = (item.get("duration") or "").strip()
            author = (item.get("author") or "").strip()

            if not kp or not bv or not title:
                print(f"  ⚠ 第 {i} 条缺字段（kp/bv_id/title 必填），跳过")
                stats["invalid"] += 1
                continue

            url = _url_from_bvid(bv)
            bv_key = bv.upper().lstrip("BV")
            title_key = title.strip()

            if (bv_key, title_key) in existing:
                print(f"  · 跳过重复: {bv} - {title[:30]}")
                stats["skipped"] += 1
                continue

            if not dry_run:
                video = Video(
                    knowledge_point=kp,
                    title=title,
                    url=url,
                    duration=duration,
                    author=author,
                    difficulty=difficulty,
                    video_type=video_type,
                )
                db.add(video)
            existing.add((bv_key, title_key))
            stats["inserted"] += 1
            print(f"  + {kp:8s} | {difficulty:4s} | {video_type:6s} | {bv} | {title[:30]}")

        if not dry_run:
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"❌ 出错: {e}", file=sys.stderr)
        raise
    finally:
        db.close()

    return stats


def main():
    parser = argparse.ArgumentParser(description="从 JSON 批量导入 B 站视频到 videos 表")
    parser.add_argument("--input", required=True, help="视频清单 JSON 路径")
    parser.add_argument("--dry-run", action="store_true", help="只看不动数据库")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"❌ 文件不存在: {args.input}", file=sys.stderr)
        sys.exit(1)

    print(f"📺 开始导入（dry_run={args.dry_run}）...")
    stats = seed_from_json(args.input, dry_run=args.dry_run)
    print(f"\n✅ 完成：新增 {stats['inserted']} 条，跳过重复 {stats['skipped']} 条，无效 {stats['invalid']} 条")


if __name__ == "__main__":
    main()
