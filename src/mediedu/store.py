"""Mediedu ?s?b?v?l?w?P?@?? sqlite?A?W??????A???I?f???C"""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

from src.infrastructure.sqlite_shadow_store import DEFAULT_DB_PATH
from src.mediedu.schema import DISCLAIMER, assert_lesson, to_admin, to_public

_SCHEMA = """
CREATE TABLE IF NOT EXISTS mediedu_lesson (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    subtitle        TEXT NOT NULL DEFAULT '',
    source_folder   TEXT NOT NULL DEFAULT '',
    source_title    TEXT NOT NULL DEFAULT '',
    icd10           TEXT NOT NULL DEFAULT '',
    is_published    INTEGER NOT NULL DEFAULT 0,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    payload_json    TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_mediedu_lesson_pub
    ON mediedu_lesson(is_published, sort_order);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _split_codes(text: str) -> list[str]:
    return [part.strip().upper() for part in (text or "").replace("?A", ",").split(",") if part.strip()]


class MedieduStore:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = Path(db_path) if db_path else DEFAULT_DB_PATH

    def initialize(self) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), timeout=5)
        conn.row_factory = sqlite3.Row
        return conn

    def upsert(self, lesson: dict[str, Any], *, overwrite: bool) -> str:
        assert_lesson(lesson)
        lesson_id = str(lesson["id"])
        with closing(self._connect()) as conn:
            existing = conn.execute(
                "SELECT id FROM mediedu_lesson WHERE id = ?",
                (lesson_id,),
            ).fetchone()
            if existing and not overwrite:
                return "kept"
            payload = json.dumps(lesson, ensure_ascii=False)
            codes = ",".join(lesson.get("icd10") or [])
            now = _now()
            if existing:
                conn.execute(
                    """
                    UPDATE mediedu_lesson
                    SET title = ?, subtitle = ?, source_folder = ?, source_title = ?,
                        icd10 = ?, is_published = ?, sort_order = ?, payload_json = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        lesson["title"],
                        lesson.get("subtitle") or "",
                        lesson.get("sourceFolder") or "",
                        lesson.get("sourceTitle") or "",
                        codes,
                        1 if lesson.get("isPublished") else 0,
                        int(lesson.get("sortOrder") or 0),
                        payload,
                        now,
                        lesson_id,
                    ),
                )
                conn.commit()
                return "updated"
            conn.execute(
                """
                INSERT INTO mediedu_lesson (
                    id, title, subtitle, source_folder, source_title, icd10,
                    is_published, sort_order, payload_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson_id,
                    lesson["title"],
                    lesson.get("subtitle") or "",
                    lesson.get("sourceFolder") or "",
                    lesson.get("sourceTitle") or "",
                    codes,
                    1 if lesson.get("isPublished") else 0,
                    int(lesson.get("sortOrder") or 0),
                    payload,
                    now,
                    now,
                ),
            )
            conn.commit()
            return "inserted"

    def seed_missing(self, lessons: list[dict[str, Any]]) -> int:
        added = 0
        for lesson in lessons:
            if self.upsert(lesson, overwrite=False) == "inserted":
                added += 1
        return added

    def get(self, lesson_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT payload_json FROM mediedu_lesson WHERE id = ?",
                (lesson_id,),
            ).fetchone()
        if not row:
            return None
        return json.loads(row["payload_json"])

    def list_admin(self) -> list[dict[str, Any]]:
        return [to_admin(lesson) for lesson in self._list(published_only=False)]

    def list_public(self) -> list[dict[str, Any]]:
        items = []
        for lesson in self._list(published_only=True):
            view = to_public(lesson)
            items.append(
                {
                    "id": view["id"],
                    "title": view["title"],
                    "subtitle": view["subtitle"],
                    "questionCount": view["questionCount"],
                    "lamp": view["lamp"],
                }
            )
        return items

    def get_public(self, lesson_id: str) -> dict[str, Any] | None:
        lesson = self.get(lesson_id)
        if not lesson or not lesson.get("isPublished"):
            return None
        return to_public(lesson)

    def update_editable(self, lesson_id: str, incoming: dict[str, Any]) -> dict[str, Any]:
        current = self.get(lesson_id)
        if not current:
            raise KeyError(lesson_id)
        merged = dict(current)
        merged["title"] = str(incoming.get("title") or "").strip()
        merged["subtitle"] = str(incoming.get("subtitle") or "").strip()
        merged["summary"] = str(incoming.get("summary") or "").strip()
        merged["isPublished"] = bool(incoming.get("isPublished"))
        merged["disclaimer"] = DISCLAIMER
        codes = incoming.get("icd10") or []
        if isinstance(codes, str):
            codes = _split_codes(codes)
        merged["icd10"] = [str(code).strip().upper() for code in codes if str(code).strip()]
        merged["questions"] = incoming.get("questions") or []
        merged["comic"] = incoming.get("comic") or {"panels": []}
        assert_lesson(merged)
        self.upsert(merged, overwrite=True)
        saved = self.get(lesson_id)
        assert saved is not None
        return to_admin(saved)

    def _list(self, *, published_only: bool) -> list[dict[str, Any]]:
        sql = "SELECT payload_json FROM mediedu_lesson"
        if published_only:
            sql += " WHERE is_published = 1"
        sql += " ORDER BY sort_order, id"
        with closing(self._connect()) as conn:
            rows = conn.execute(sql).fetchall()
        return [json.loads(row["payload_json"]) for row in rows]
