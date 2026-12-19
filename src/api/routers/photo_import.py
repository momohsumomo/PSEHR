# -*- coding: utf-8 -*-
"""Edge page: pick a day, browse camera photos, sort them on the host."""

from __future__ import annotations

import asyncio
import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from src.app.bootstrap import get_shadow_store
from src.core.look_images import look_root
from src.core.photo_sort import output_parent, save_output_parent, sort_photos

router = APIRouter(prefix="/photo-import", tags=["Photo import"])


class OutputBody(BaseModel):
    path: str = Field("", max_length=400)


@router.get("/settings")
def photo_settings() -> dict:
    store = get_shadow_store()
    parent = output_parent(store)
    return {
        "outputParent": parent,
        "lookRoot": str(look_root()),
    }


@router.put("/settings")
def photo_settings_save(body: OutputBody) -> dict:
    store = get_shadow_store()
    try:
        parent = save_output_parent(store, body.path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"outputParent": parent}


@router.post("/run")
async def photo_run(
    day: str = Form(..., max_length=10),
    files: list[UploadFile] = File(...),
) -> dict:
    store = get_shadow_store()
    tmp = Path(tempfile.mkdtemp(prefix="photo-import-"))
    try:
        kept = 0
        for item in files:
            name = Path(item.filename or "").name
            if not name:
                continue
            target = tmp / name
            with target.open("wb") as out:
                shutil.copyfileobj(item.file, out)
            kept += 1
        if kept == 0:
            raise HTTPException(status_code=422, detail="沒有收到照片。")

        def work() -> dict:
            result = sort_photos(store, day, tmp)
            return {
                "photos": result.photos,
                "groups": result.groups,
                "copiedLook": result.copied_look,
                "copiedBackup": result.copied_backup,
                "unmatched": result.unmatched,
                "unfiled": result.unfiled,
                "folder": result.folder,
            }

        try:
            return await asyncio.to_thread(work)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
