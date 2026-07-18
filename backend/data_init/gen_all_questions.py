#!/usr/bin/env python
"""逐个 KP 生成题目的顺序脚本，输出带 flush 保证可见。"""
import sys, json, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')

from llm.spark_client import SparkClient
from data_init.extract_questions import generate_questions

LESSON_DIR = Path('data_init/lessons')
QUESTION_DIR = Path('data_init/questions')
QUESTION_DIR.mkdir(parents=True, exist_ok=True)

client = SparkClient()
kps = sorted(
    f.stem for f in LESSON_DIR.glob('*.json')
    if f.stem != 'python_intro'  # duplicate of Python入门
)

total = len(kps)
for i, kp in enumerate(kps):
    out_path = QUESTION_DIR / f'{kp}.json'
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding='utf-8'))
            if isinstance(existing, list) and len(existing) >= 20:
                print(f'[{i+1}/{total}] SKIP {kp} (has {len(existing)} questions)', flush=True)
                continue
        except:
            pass

    lesson_path = LESSON_DIR / f'{kp}.json'
    lesson = json.loads(lesson_path.read_text(encoding='utf-8'))

    all_qs = []
    for batch in range(3):
        try:
            print(f'[{i+1}/{total}] {kp} batch {batch+1}/3 ...', end=' ', flush=True)
            qs = generate_questions(kp, lesson, 8, client)
            all_qs.extend(qs)
            print(f'{len(qs)} questions', flush=True)
        except Exception as e:
            print(f'FAIL: {e}', flush=True)

    if all_qs:
        out_path.write_text(json.dumps(all_qs, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'  -> SAVED {len(all_qs)} questions to {out_path.name}', flush=True)
    else:
        print(f'  -> FAILED: no questions', flush=True)

print(f'\nDONE', flush=True)
