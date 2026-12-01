"""Waiting-room education. Public routes read published lessons only."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.app import bootstrap
from src.infrastructure.sqlite_shadow_store import DEFAULT_DB_PATH
from src.mediedu.convert import lessons_ready
from src.mediedu.schema import MedieduValidationError
from src.mediedu.store import MedieduStore

router = APIRouter(prefix="/mediedu", tags=["Mediedu"])

_MISSING = "\u627e\u4e0d\u5230\u9019\u5247\u5df2\u767c\u4f48\u7684\u885b\u6559"


class BubbleIn(BaseModel):
    speaker: str = ""
    text: str = ""
    place: str = "tl"


class PanelIn(BaseModel):
    art: str = ""
    imagePrompt: str = ""
    bubbles: list[BubbleIn] = Field(default_factory=list)


class OptionIn(BaseModel):
    id: str = ""
    text: str = ""
    correct: bool = False


class ExplainIn(BaseModel):
    lamp: str = ""
    headline: str = ""
    body: str = ""
    punchline: str = ""


class QuestionIn(BaseModel):
    id: str = ""
    prompt: str = ""
    options: list[OptionIn] = Field(default_factory=list)
    explain: ExplainIn = Field(default_factory=ExplainIn)


class ComicIn(BaseModel):
    panels: list[PanelIn] = Field(default_factory=list)


class LessonUpdate(BaseModel):
    title: str = ""
    subtitle: str = ""
    summary: str = ""
    icd10: list[str] = Field(default_factory=list)
    isPublished: bool = False
    questions: list[QuestionIn] = Field(default_factory=list)
    comic: ComicIn = Field(default_factory=ComicIn)


def store() -> MedieduStore:
    shadow = bootstrap._store
    path = shadow.db_path if shadow is not None else DEFAULT_DB_PATH
    med = MedieduStore(path)
    med.initialize()
    return med


def ensure_seed() -> MedieduStore:
    med = store()
    med.seed_missing(lessons_ready())
    return med


@router.get("/public/lessons")
def list_published() -> list[dict[str, Any]]:
    return ensure_seed().list_public()


@router.get("/public/lessons/{lesson_id}")
def get_published(lesson_id: str) -> dict[str, Any]:
    lesson = ensure_seed().get_public(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail=_MISSING)
    return lesson


@router.get("/lessons")
def list_all() -> list[dict[str, Any]]:
    return ensure_seed().list_admin()


@router.put("/lessons/{lesson_id}")
def update_lesson(lesson_id: str, body: LessonUpdate) -> dict[str, Any]:
    med = ensure_seed()
    try:
        return med.update_editable(lesson_id, body.model_dump())
    except KeyError:
        raise HTTPException(status_code=404, detail="\u627e\u4e0d\u5230\u9019\u5247\u885b\u6559") from None
    except MedieduValidationError as exc:
        raise HTTPException(status_code=400, detail={"message": exc.errors[0], "errors": exc.errors}) from None
