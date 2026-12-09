"""有金鑰才向外送。沒有金鑰就維持本機結果。"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

_KEY = re.compile(r"^[A-Za-z0-9_\-]{20,256}$")


def _env_path() -> Path:
    override = os.environ.get("STUDIO_KEY_FILE", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[1] / "data" / "openai.env"


def _read_file() -> str:
    path = _env_path()
    if not path.is_file():
        return ""
    try:
        text = path.read_text(encoding="ascii")
    except (OSError, UnicodeError):
        return ""
    for line in text.splitlines():
        if not line.startswith("OPENAI_API_KEY="):
            continue
        value = line.split("=", 1)[1].strip()
        return value if _KEY.fullmatch(value) else ""
    return ""


def api_key() -> str:
    stored = _read_file()
    if stored:
        return stored
    return os.environ.get("OPENAI_API_KEY", "").strip()


def key_from_json(data: bytes) -> str:
    if len(data) > 4000:
        raise ValueError("file")
    try:
        body = json.loads(data.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("json") from exc
    if not isinstance(body, dict):
        raise ValueError("json")
    for name in ("OPENAI_API_KEY", "api_key", "key"):
        value = body.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    raise ValueError("missing")


def save_key(value: str) -> bool:
    value = value.strip()
    if not _KEY.fullmatch(value):
        return False
    path = _env_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text("OPENAI_API_KEY=" + value + "\n", encoding="ascii")
    temp.replace(path)
    return True


def clear_key() -> None:
    _env_path().unlink(missing_ok=True)


def polish(text: str, tone_notes: str) -> str:
    key = api_key()
    notes = (tone_notes or "").strip()
    if not key:
        return text
    try:
        from openai import OpenAI
    except ImportError:
        return text
    try:
        client = OpenAI(api_key=key)
        reply = client.responses.create(
            model=os.environ.get("MEDIEDU_TEXT_MODEL", "gpt-4.1-mini"),
            input=(
                "把下面的衛教改得更口語，但不要新增療效、劑量或保證。"
                "不要使用保證、根治、永久、最有效。只回改寫後的正文。\n"
                f"語氣樣本：{notes[:800]}\n正文：{text[:1200]}"
            ),
        )
        output = getattr(reply, "output_text", "") or text
        return output.strip() or text
    except Exception:
        return text
