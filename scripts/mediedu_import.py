# -*- coding: utf-8 -*-
"""把三則已審過的 FB 衛教寫進影子庫的 mediedu_lesson。

不覆寫醫師改過的句子，除非加上 --force。
不讀、不寫病歷表。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.mediedu.convert import lessons_ready, verify_sources
from src.mediedu.store import MedieduStore
from src.infrastructure.sqlite_shadow_store import DEFAULT_DB_PATH


def main() -> int:
    parser = argparse.ArgumentParser(description="匯入三則 Mediedu 測試關卡")
    parser.add_argument("--source", default="", help="許明隆 FB 衛教資料夾，用來核對主題")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    parser.add_argument("--force", action="store_true", help="覆蓋這三則已存在的關卡")
    args = parser.parse_args()

    if args.source:
        problems = verify_sources(Path(args.source))
        if problems:
            for item in problems:
                print(item)
            return 1
        print("素材主題核對通過")

    lessons = lessons_ready()
    store = MedieduStore(Path(args.db))
    store.initialize()
    for lesson in lessons:
        state = store.upsert(lesson, overwrite=args.force)
        print(f"{state}\t{lesson['id']}\t{lesson['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
