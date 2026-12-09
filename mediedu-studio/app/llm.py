"""有金鑰才向外送。沒有金鑰就維持本機結果。"""

from __future__ import annotations

import os


def polish(text: str, tone_notes: str) -> str:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    notes = (tone_notes or "").strip()
    if not key or not notes:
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
