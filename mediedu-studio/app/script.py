"""Turn a reviewed draft into a comic or a two-question quiz. Chinese stays out of the picture."""

from __future__ import annotations

import re

_SPLIT = re.compile("[。！？\n]+")


def _sentences(text: str) -> list[str]:
    parts = [part.strip(" ，,；;、") for part in _SPLIT.split(text or "")]
    return [part for part in parts if part]


def _clip(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _bubbles(text: str) -> list[str]:
    lines = [_clip(part, 25) for part in _sentences(text)]
    lines = [line for line in lines if len(line) >= 4][:3]
    while len(lines) < 3:
        lines.append("先照這個方向做")
    lines.append("變重就儘快就醫")
    return lines[:4]


def _right_line(text: str) -> str:
    for part in _sentences(text):
        if any(word in part for word in ("不要", "不必", "先", "停", "少", "薄")):
            return _clip(part, 18)
    parts = _sentences(text)
    return _clip(parts[0], 18) if parts else "改用比較溫和的做法"


def _wrong_line(text: str) -> str:
    if "消毒" in text:
        return "要，每天消毒才安心"
    if "類固醇" in text:
        return "聽到就完全不要用"
    if "保養" in text or "刺" in text:
        return "刺了還要多擦"
    if "停" in text:
        return "照舊繼續做"
    return "維持原來的習慣"


def _who(character: str) -> str:
    letters = " ".join("".join(ch if ord(ch) < 128 else " " for ch in (character or "")).split())
    if len(letters) >= 12:
        return letters
    return "a kind doctor with round glasses and a white coat, flat warm illustration"


def _scenes(character: str) -> list[str]:
    who = _who(character)
    base = (
        f"flat warm illustration, {who}, soft daylight, no text, no words, "
        "no letters, no speech bubbles, no logos, no watermark"
    )
    beats = (
        "scene:look-scrape, looking at a small scrape",
        "scene:iodine-aside, a brown bottle set aside from clean skin",
        "scene:wet-cloth, a pale cloth on a shallow scrape",
        "scene:clinic-door, a calm clinic doorway",
    )
    return [f"{base}, {beat}" for beat in beats]


def build_script(title: str, revised: str, kind: str, character: str) -> dict:
    bubbles = _bubbles(revised)
    scenes = _scenes(character)
    places = ("tl", "tr", "bl", "br")
    panels = [
        {
            "scene": scenes[index],
            "bubble": bubbles[index],
            "place": places[index],
            "hint": "",
        }
        for index in range(4)
    ]
    right = _right_line(revised)
    wrong = _wrong_line(revised)
    if wrong == right:
        wrong = "維持原來的習慣"
    questions = [
        {
            "prompt": _clip(f"{title}，這樣做對嗎？" if "？" not in title else title, 40),
            "wrong": wrong,
            "right": right,
            "explain": _clip(revised, 160),
        },
        {
            "prompt": "紅腫擴大、發燒或流膿，可以再等嗎？",
            "wrong": "再觀察幾天就好",
            "right": "不要等，儘快就醫",
            "explain": "圖卡只說明常見照護。情況明顯變重時，要儘快給醫師看。",
        },
    ]
    return {"kind": "quiz" if kind == "quiz" else "comic", "panels": panels, "questions": questions}
