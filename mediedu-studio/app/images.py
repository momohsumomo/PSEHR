"""生圖接口。預設不連外，失敗就回到無字插畫。"""

from __future__ import annotations

import base64
import os


def _for_model(prompt: str) -> str:
    return " ".join("".join(ch if ord(ch) < 128 else " " for ch in (prompt or "")).split())


def remote_png(prompt: str) -> bytes | None:
    api = os.environ.get("MEDIEDU_IMAGE_API", "mock").strip().lower()
    if api in ("", "mock"):
        return None
    prompt = _for_model(prompt) + ", NO TEXT, NO WORDS, NO LETTERS, NO SPEECH BUBBLES, NO LOGOS, NO WATERMARK"
    try:
        if api == "openai":
            from openai import OpenAI

            result = OpenAI().images.generate(
                model=os.environ.get("MEDIEDU_IMAGE_MODEL", "gpt-image-1"),
                prompt=prompt[:2000],
                size="1024x1024",
            )
            encoded = result.data[0].b64_json
            return base64.b64decode(encoded) if encoded else None
        if api == "gemini":
            from google import genai

            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            reply = client.models.generate_images(
                model=os.environ.get("MEDIEDU_IMAGE_MODEL", "imagen-3.0-generate-002"),
                prompt=prompt[:2000],
            )
            image = reply.generated_images[0].image
            return getattr(image, "image_bytes", None)
    except Exception:
        return None
    return None
