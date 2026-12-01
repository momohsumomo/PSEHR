"""Mediedu 關卡形狀。候診頁只拿得到已發布、且不含生圖提示的投影。"""

from __future__ import annotations

import re
from typing import Any

DISCLAIMER = (
    "本內容是門診衛教通則，用來說明常見照護方式，不是對個人的診斷或處方。"
    "藥物種類、濃度與天數由醫師當次看診決定。"
    "若紅腫快速擴大、發燒、流膿或疼痛明顯變重，請盡快就醫。本頁不取代面診。"
)

LAMPS = ("green", "yellow", "red")
LAMP_LABEL = {
    "green": "實證支持",
    "yellow": "臨床經驗",
    "red": "缺乏實證警示",
}

ARTS = (
    "bottles-aside",
    "wash-face",
    "no-new-jar",
    "hat-shade",
    "iodine-aside",
    "pp-cloth",
    "calm-dressing",
    "closed-skin",
    "worried-tube",
    "three-tablets",
    "thin-layer",
    "long-vs-short",
)
PLACES = ("tl", "tr", "bl", "br")

_ICD = re.compile(r"^[A-TV-Z][0-9]{2}(\.[A-Z0-9]{1,4})?$")
_CJK = re.compile(r"[\u4e00-\u9fff]")
_BANNED = ("女老師", "印尼", "外勞", "81歲", "62歲", "47歲", "新生兒", "自以為義", "你以為你比較聰明")

_LIMITS = {
    "title": 24,
    "subtitle": 28,
    "prompt": 48,
    "option": 18,
    "headline": 20,
    "body": 220,
    "punchline": 28,
    "bubble": 22,
    "summary": 72,
    "speaker": 6,
}


class MedieduValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("；".join(errors))


def lamp_label(lamp: str) -> str:
    return LAMP_LABEL.get(lamp, lamp)


def worst_lamp(questions: list[dict[str, Any]]) -> str:
    rank = {"red": 0, "yellow": 1, "green": 2}
    found = "green"
    for question in questions:
        lamp = str((question.get("explain") or {}).get("lamp") or "green")
        if rank.get(lamp, 9) < rank.get(found, 9):
            found = lamp
    return found


def audit_lesson(lesson: dict[str, Any]) -> list[str]:
    """回傳錯誤清單。空清單代表可以進候診頁。"""
    errors: list[str] = []

    def need(text: str, key: str, label: str) -> None:
        value = (text or "").strip()
        if not value:
            errors.append(f"{label}是空的")
            return
        if len(value) > _LIMITS[key]:
            errors.append(f"{label}超過 {_LIMITS[key]} 字")

    need(str(lesson.get("title") or ""), "title", "標題")
    need(str(lesson.get("subtitle") or ""), "subtitle", "副標")
    need(str(lesson.get("summary") or ""), "summary", "總結")
    if str(lesson.get("disclaimer") or "").strip() != DISCLAIMER:
        errors.append("免責聲明必須使用系統固定文字")

    codes = lesson.get("icd10") or []
    if not isinstance(codes, list):
        errors.append("診斷碼格式不對")
    else:
        for code in codes:
            if not _ICD.match(str(code).strip().upper()):
                errors.append(f"診斷碼無法辨識：{code}")

    questions = lesson.get("questions") or []
    if not isinstance(questions, list) or len(questions) != 2:
        errors.append("每關固定兩題")
    else:
        for index, question in enumerate(questions, start=1):
            need(str(question.get("prompt") or ""), "prompt", f"第 {index} 題")
            options = question.get("options") or []
            if not isinstance(options, list) or len(options) != 2:
                errors.append(f"第 {index} 題要有兩個選項")
            else:
                correct = 0
                for option in options:
                    need(str(option.get("text") or ""), "option", f"第 {index} 題選項")
                    if option.get("correct"):
                        correct += 1
                if correct != 1:
                    errors.append(f"第 {index} 題要剛好一個正確選項")
            explain = question.get("explain") or {}
            lamp = str(explain.get("lamp") or "")
            if lamp not in LAMPS:
                errors.append(f"第 {index} 題燈號不對")
            need(str(explain.get("headline") or ""), "headline", f"第 {index} 題解析標題")
            need(str(explain.get("body") or ""), "body", f"第 {index} 題解析")
            need(str(explain.get("punchline") or ""), "punchline", f"第 {index} 題金句")

    panels = ((lesson.get("comic") or {}).get("panels") or [])
    if not isinstance(panels, list) or len(panels) != 4:
        errors.append("漫畫要有四格")
    else:
        for index, panel in enumerate(panels, start=1):
            if str(panel.get("art") or "") not in ARTS:
                errors.append(f"第 {index} 格插畫代號不對")
            prompt = str(panel.get("imagePrompt") or "")
            if _CJK.search(prompt):
                errors.append(f"第 {index} 格生圖提示含有中文，中文只能放對話框")
            if "no text" not in prompt.lower():
                errors.append(f"第 {index} 格生圖提示要註明圖上不放字")
            bubbles = panel.get("bubbles") or []
            if not isinstance(bubbles, list) or not bubbles or len(bubbles) > 2:
                errors.append(f"第 {index} 格要有 1 到 2 個對話框")
            else:
                for bubble in bubbles:
                    need(str(bubble.get("speaker") or ""), "speaker", f"第 {index} 格說話的人")
                    need(str(bubble.get("text") or ""), "bubble", f"第 {index} 格對話")
                    if not _CJK.search(str(bubble.get("text") or "")):
                        errors.append(f"第 {index} 格對話要是中文")
                    if str(bubble.get("place") or "") not in PLACES:
                        errors.append(f"第 {index} 格對話位置不對")

    blob = "\n".join(_public_strings(lesson))
    for word in _BANNED:
        if word in blob:
            errors.append(f"候診頁不放個案描述：{word}")
    return errors


def assert_lesson(lesson: dict[str, Any]) -> None:
    errors = audit_lesson(lesson)
    if errors:
        raise MedieduValidationError(errors)


def to_public(lesson: dict[str, Any]) -> dict[str, Any]:
    """候診平板與手機看的形狀。不含生圖提示、來源貼文。"""
    questions = []
    for question in lesson.get("questions") or []:
        explain = question.get("explain") or {}
        lamp = str(explain.get("lamp") or "green")
        questions.append(
            {
                "id": question.get("id"),
                "prompt": question.get("prompt") or "",
                "options": [
                    {
                        "id": option.get("id"),
                        "text": option.get("text") or "",
                        "correct": bool(option.get("correct")),
                    }
                    for option in (question.get("options") or [])
                ],
                "explain": {
                    "lamp": lamp,
                    "lampLabel": lamp_label(lamp),
                    "headline": explain.get("headline") or "",
                    "body": explain.get("body") or "",
                    "punchline": explain.get("punchline") or "",
                },
            }
        )
    panels = []
    for panel in (lesson.get("comic") or {}).get("panels") or []:
        panels.append(
            {
                "art": panel.get("art") or "",
                "bubbles": [
                    {
                        "speaker": bubble.get("speaker") or "",
                        "text": bubble.get("text") or "",
                        "place": bubble.get("place") or "tl",
                    }
                    for bubble in (panel.get("bubbles") or [])
                ],
            }
        )
    return {
        "id": lesson.get("id"),
        "title": lesson.get("title") or "",
        "subtitle": lesson.get("subtitle") or "",
        "summary": lesson.get("summary") or "",
        "disclaimer": DISCLAIMER,
        "questionCount": len(questions),
        "lamp": worst_lamp(lesson.get("questions") or []),
        "questions": questions,
        "comic": {"panels": panels},
    }


def to_admin(lesson: dict[str, Any]) -> dict[str, Any]:
    view = dict(lesson)
    view["lamp"] = worst_lamp(lesson.get("questions") or [])
    view["disclaimer"] = DISCLAIMER
    return view


def _public_strings(lesson: dict[str, Any]) -> list[str]:
    found: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, dict):
            for key, item in value.items():
                if key == "imagePrompt":
                    continue
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(to_public(lesson))
    return found
