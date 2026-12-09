"""工作室自己的資料庫。不開啟北極星的病歷庫。"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ["STUDIO_DB"]) if os.environ.get("STUDIO_DB") else ROOT / "data" / "studio.db"

TEMPLATES = (
    {
        "title": "乾淨的淺擦傷",
        "audience": "候診病人",
        "kind": "comic",
        "body": "乾淨的淺擦傷，不必每天消毒換藥。天天擦消毒藥水會刺激傷口，比較慢好。旁邊沒有紅腫發熱時，可以先濕敷，乾了就少去翻它。",
    },
    {
        "title": "類固醇不是碰到就會月亮臉",
        "audience": "候診病人",
        "kind": "quiz",
        "body": "短時間、薄薄使用醫師開的類固醇，不是月亮臉的原因。月亮臉來自用量太多、時間太久、藥性太強。該用的時候不要因為害怕就完全拒絕。",
    },
    {
        "title": "臉刺的時候先停保養品",
        "audience": "候診病人",
        "kind": "quiz",
        "body": "臉紅又刺的時候，先把保養品停掉，讓皮膚休息。不是再多擦一層。油要洗乾淨。以前用得沒問題的產品，等穩定再考慮恢復。",
    },
)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    from app import persist
    persist.pull()
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clinic (
              id INTEGER PRIMARY KEY,
              slug TEXT NOT NULL UNIQUE,
              name TEXT NOT NULL,
              plan TEXT NOT NULL,
              address TEXT NOT NULL DEFAULT '',
              phone TEXT NOT NULL DEFAULT '',
              line_id TEXT NOT NULL DEFAULT '',
              logo_path TEXT NOT NULL DEFAULT '',
              character_prompt TEXT NOT NULL DEFAULT '',
              tone_notes TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS master_template (
              id INTEGER PRIMARY KEY,
              title TEXT NOT NULL,
              audience TEXT NOT NULL,
              kind TEXT NOT NULL,
              body TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS content (
              id INTEGER PRIMARY KEY,
              clinic_id INTEGER NOT NULL,
              master_template_id INTEGER,
              title TEXT NOT NULL,
              audience TEXT NOT NULL,
              kind TEXT NOT NULL,
              source_text TEXT NOT NULL,
              revised_text TEXT NOT NULL DEFAULT '',
              gate_json TEXT NOT NULL DEFAULT '{}',
              script_json TEXT NOT NULL DEFAULT '{}',
              status TEXT NOT NULL,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_content_clinic ON content(clinic_id, status);
            CREATE TABLE IF NOT EXISTS account (
              id INTEGER PRIMARY KEY,
              login TEXT NOT NULL UNIQUE,
              password_hash TEXT NOT NULL,
              clinic_id INTEGER NOT NULL,
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS session (
              token TEXT PRIMARY KEY,
              account_id INTEGER NOT NULL,
              created_at TEXT NOT NULL
            );
            """
        )
        if conn.execute("SELECT COUNT(*) AS n FROM clinic").fetchone()["n"] == 0:
            conn.execute(
                """
                INSERT INTO clinic (slug, name, plan, address, phone, line_id, character_prompt, tone_notes, created_at)
                VALUES (?, ?, 'trial', ?, ?, ?, ?, ?, ?)
                """,
                (
                    "demo",
                    "示範診所",
                    "地址填在診所設定",
                    "",
                    "",
                    "戴圓框眼鏡、穿白袍的親切醫師，日系溫暖扁平插畫",
                    "",
                    now(),
                ),
            )
        if conn.execute("SELECT COUNT(*) AS n FROM master_template").fetchone()["n"] == 0:
            conn.executemany(
                "INSERT INTO master_template (title, audience, kind, body) VALUES (?, ?, ?, ?)",
                [(item["title"], item["audience"], item["kind"], item["body"]) for item in TEMPLATES],
            )
        conn.commit()
    ensure_owner()
    seed_lessons()


def _clinic(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row else None


def _content(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    item = dict(row)
    item["gate"] = json.loads(item.pop("gate_json") or "{}")
    item["script"] = json.loads(item.pop("script_json") or "{}")
    return item


def clinic_by_slug(slug: str) -> dict | None:
    with connect() as conn:
        return _clinic(conn.execute("SELECT * FROM clinic WHERE slug = ?", (slug,)).fetchone())


def clinic_by_id(clinic_id: int) -> dict | None:
    with connect() as conn:
        return _clinic(conn.execute("SELECT * FROM clinic WHERE id = ?", (clinic_id,)).fetchone())


def create_clinic(slug: str, name: str) -> dict:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO clinic (slug, name, plan, character_prompt, created_at)
            VALUES (?, ?, 'trial', ?, ?)
            """,
            (slug, name, "戴圓框眼鏡、穿白袍的親切醫師，日系溫暖扁平插畫", now()),
        )
        conn.commit()
    found = clinic_by_slug(slug)
    assert found is not None
    return found


def update_clinic(clinic_id: int, fields: dict) -> None:
    allowed = ("name", "plan", "address", "phone", "line_id", "logo_path", "character_prompt", "tone_notes")
    sets = []
    values: list[object] = []
    for key in allowed:
        if key in fields:
            sets.append(f"{key} = ?")
            values.append(fields[key])
    if not sets:
        return
    values.append(clinic_id)
    with connect() as conn:
        conn.execute(f"UPDATE clinic SET {', '.join(sets)} WHERE id = ?", values)
        conn.commit()


def list_templates() -> list[dict]:
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM master_template ORDER BY id")]


def get_template(template_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM master_template WHERE id = ?", (template_id,)).fetchone()
        return dict(row) if row else None


def find_by_template(clinic_id: int, template_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT * FROM content
            WHERE clinic_id = ? AND master_template_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (clinic_id, template_id),
        ).fetchone()
        return _content(row)


def create_content(clinic_id: int, fields: dict) -> dict:
    stamp = now()
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO content (
              clinic_id, master_template_id, title, audience, kind, source_text,
              revised_text, gate_json, script_json, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '{}', 'draft', ?, ?)
            """,
            (
                clinic_id,
                fields.get("master_template_id"),
                fields["title"],
                fields.get("audience") or "候診病人",
                fields.get("kind") or "comic",
                fields["source_text"],
                fields.get("revised_text") or "",
                json.dumps(fields.get("gate") or {}, ensure_ascii=False),
                stamp,
                stamp,
            ),
        )
        conn.commit()
        content_id = int(cursor.lastrowid)
    found = get_content(content_id)
    assert found is not None
    return found


def get_content(content_id: int, clinic_id: int | None = None) -> dict | None:
    sql = "SELECT * FROM content WHERE id = ?"
    args: list[object] = [content_id]
    if clinic_id is not None:
        sql += " AND clinic_id = ?"
        args.append(clinic_id)
    with connect() as conn:
        return _content(conn.execute(sql, args).fetchone())


def save_content(content_id: int, fields: dict) -> None:
    mapping = {
        "title": "title",
        "audience": "audience",
        "kind": "kind",
        "revised_text": "revised_text",
        "status": "status",
    }
    sets = ["updated_at = ?"]
    values: list[object] = [now()]
    for key, column in mapping.items():
        if key in fields:
            sets.append(f"{column} = ?")
            values.append(fields[key])
    if "gate" in fields:
        sets.append("gate_json = ?")
        values.append(json.dumps(fields["gate"], ensure_ascii=False))
    if "script" in fields:
        sets.append("script_json = ?")
        values.append(json.dumps(fields["script"], ensure_ascii=False))
    values.append(content_id)
    with connect() as conn:
        conn.execute(f"UPDATE content SET {', '.join(sets)} WHERE id = ?", values)
        conn.commit()
    from app import persist
    persist.push()


def list_contents(clinic_id: int) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM content WHERE clinic_id = ? ORDER BY updated_at DESC, id DESC",
            (clinic_id,),
        ).fetchall()
        return [item for row in rows if (item := _content(row))]


def list_published(clinic_id: int) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM content
            WHERE clinic_id = ? AND status = 'published'
            ORDER BY updated_at DESC, id DESC
            """,
            (clinic_id,),
        ).fetchall()
        return [item for row in rows if (item := _content(row))]


def count_published(clinic_id: int) -> int:
    with connect() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) AS n FROM content WHERE clinic_id = ? AND status = 'published'",
                (clinic_id,),
            ).fetchone()["n"]
        )


OWNER_LOGIN = "michael"
OWNER_PASSWORD = "wdd-5088"


def password_hash(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
    return salt + "$" + digest


def password_ok(password: str, stored: str) -> bool:
    salt, _, digest = stored.partition("$")
    if not salt or not digest:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
    return secrets.compare_digest(check, digest)


def _profile() -> dict[str, str]:
    path = ROOT.parent / "frontend" / "src" / "lib" / "clinicSettings.ts"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""

    def grab(key: str) -> str:
        marker = key + ': "'
        found = ""
        start = 0
        while True:
            index = text.find(marker, start)
            if index < 0:
                return found
            end = text.find('"', index + len(marker))
            found = text[index + len(marker) : end]
            start = end + 1

    return {"name": grab("clinicName"), "phone": grab("phone"), "address": grab("address")}


def ensure_owner() -> None:
    profile = _profile()
    with connect() as conn:
        row = conn.execute("SELECT * FROM clinic ORDER BY id LIMIT 1").fetchone()
        if row is not None and row["slug"] == "demo":
            conn.execute(
                """
                UPDATE clinic
                SET slug = ?, name = ?, plan = 'clinic', address = ?, phone = ?, character_prompt = ?
                WHERE id = ?
                """,
                (
                    "wdd",
                    profile["name"] or row["name"],
                    profile["address"] or row["address"],
                    profile["phone"] or row["phone"],
                    row["character_prompt"] or "",
                    row["id"],
                ),
            )
        clinic_id = int(row["id"]) if row is not None else None
        if clinic_id is None:
            conn.commit()
            return
        if conn.execute("SELECT COUNT(*) AS n FROM account").fetchone()["n"] == 0:
            conn.execute(
                "INSERT INTO account (login, password_hash, clinic_id, created_at) VALUES (?, ?, ?, ?)",
                (OWNER_LOGIN, password_hash(OWNER_PASSWORD), clinic_id, now()),
            )
        conn.commit()


def seed_lessons() -> None:
    clinic = clinic_by_slug("wdd")
    if clinic is None:
        return
    with connect() as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM content WHERE clinic_id = ?", (clinic["id"],)).fetchone()["n"]
    if count:
        return
    path = ROOT.parent / "src" / "mediedu" / "lessons.json"
    if not path.is_file():
        return
    lessons = json.loads(path.read_text(encoding="utf-8"))
    for lesson in lessons:
        question = (lesson.get("questions") or [{}])[0]
        options = question.get("options") or []
        wrong = next((str(item.get("text") or "") for item in options if not item.get("correct")), "")
        right = next((str(item.get("text") or "") for item in options if item.get("correct")), "")
        explain = str((question.get("explain") or {}).get("body") or "")
        panels = []
        for panel in ((lesson.get("comic") or {}).get("panels") or [])[:4]:
            bubble = (panel.get("bubbles") or [{}])[0]
            panels.append({"bubble": str(bubble.get("text") or "")[:25], "place": bubble.get("place") or "tl", "scene": ""})
        script = {
            "questions": [{
                "prompt": str(question.get("prompt") or "")[:80],
                "wrong": wrong[:42],
                "right": right[:42],
                "explain": explain[:600],
            }],
            "panels": panels,
            "photos": [],
            "font": "m",
        }
        created = create_content(clinic["id"], {
            "title": str(lesson.get("subtitle") or lesson.get("title") or "")[:42],
            "source_text": explain[:600],
            "kind": "quiz",
            "gate": {"disclaimer": str(lesson.get("disclaimer") or "")},
        })
        save_content(created["id"], {"revised_text": explain[:600], "script": script, "status": "published"})


def open_session(login: str, password: str) -> str | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM account WHERE login = ?", (login.strip(),)).fetchone()
        if row is None or not password_ok(password, row["password_hash"]):
            return None
        token = secrets.token_urlsafe(24)
        conn.execute(
            "INSERT INTO session (token, account_id, created_at) VALUES (?, ?, ?)",
            (token, row["id"], now()),
        )
        conn.commit()
        return token


def open_owner_session() -> str | None:
    with connect() as conn:
        row = conn.execute("SELECT id FROM account ORDER BY id LIMIT 1").fetchone()
        if row is None:
            return None
        token = secrets.token_urlsafe(24)
        conn.execute(
            "INSERT INTO session (token, account_id, created_at) VALUES (?, ?, ?)",
            (token, row["id"], now()),
        )
        conn.commit()
        return token


def clinic_id_for_session(token: str) -> int | None:
    if not token:
        return None
    with connect() as conn:
        row = conn.execute(
            """
            SELECT account.clinic_id AS clinic_id
            FROM session JOIN account ON account.id = session.account_id
            WHERE session.token = ?
            """,
            (token,),
        ).fetchone()
        return int(row["clinic_id"]) if row else None


def drop_session(token: str) -> None:
    if not token:
        return
    with connect() as conn:
        conn.execute("DELETE FROM session WHERE token = ?", (token,))
        conn.commit()


def set_password(clinic_id: int, password: str) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE account SET password_hash = ? WHERE clinic_id = ?",
            (password_hash(password), clinic_id),
        )
        conn.commit()
