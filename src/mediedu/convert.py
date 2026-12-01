"""把指定的 FB 貼文核對後，寫入已審過的關卡。

不呼叫外部模型。三則句子已固定，避免同一篇貼文每次跑出不同醫療內容。
未列入的貼文不會自動變成關卡。
"""

from __future__ import annotations

from pathlib import Path

from src.mediedu.schema import audit_lesson
from src.mediedu.seed_lessons import SOURCES, build_lessons


def verify_sources(root: Path) -> list[str]:
    """確認素材還在、主題沒對錯篇。不回傳貼文內文。"""
    problems: list[str] = []
    root = Path(root)
    if not root.is_dir():
        return [f"找不到素材資料夾：{root}"]
    for item in SOURCES:
        post = root / item["folder"] / "post.md"
        if not post.is_file():
            problems.append(f"缺少 {item['folder']}")
            continue
        text = post.read_text(encoding="utf-8", errors="replace")
        if item["keyword"] not in text:
            problems.append(f"{item['folder']} 裡沒有預期的主題")
    return problems


def lessons_ready() -> list[dict]:
    lessons = build_lessons()
    problems: list[str] = []
    for lesson in lessons:
        problems.extend(f"{lesson['id']}：{err}" for err in audit_lesson(lesson))
    if problems:
        raise RuntimeError("；".join(problems))
    return lessons
