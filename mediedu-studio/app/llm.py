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


def parse_lesson(raw: str) -> dict | None:
    text = (raw or "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        body = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(body, dict):
        return None
    limits = {"title": 42, "prompt": 80, "wrong": 42, "right": 42, "explain": 600}
    fields: dict[str, str] = {}
    for name, limit in limits.items():
        value = body.get(name)
        if not isinstance(value, str):
            return None
        fields[name] = " ".join(value.split())[:limit].strip()
    if len(fields["title"]) < 2 or len(fields["prompt"]) < 2 or not fields["wrong"] or not fields["right"]:
        return None
    return fields


def compose(material: str, tone_notes: str = "") -> dict | None:
    key = api_key()
    source = (material or "").strip()
    if not key or len(source) < 8:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None
    notes = (tone_notes or "").strip()
    try:
        client = OpenAI(api_key=key)
        reply = client.responses.create(
            model=os.environ.get("MEDIEDU_TEXT_MODEL", "gpt-4.1-mini"),
            input=(
                "你是皮膚科候診衛教編輯。只根據醫師給的材料整理成一題，不要新增材料裡沒有的療效、劑量、藥名或保證。"
                "不要使用保證、根治、永久、最有效。不要寫人名、年齡、診所、品牌。"
                "wrong 寫一個病人常會做、但比較不合適的做法。right 寫比較合適的做法。兩個都寫做法本身，不要寫「比較不合適」這種標題。"
                "explain 是答完才出現的說明，用通則，口語。"
                "只回一個 JSON，欄位是 title、prompt、wrong、right、explain。\n"
                f"語氣樣本：{notes[:800]}\n材料：{source[:12000]}"
            ),
        )
    except Exception:
        return None
    return parse_lesson(getattr(reply, "output_text", "") or "")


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
