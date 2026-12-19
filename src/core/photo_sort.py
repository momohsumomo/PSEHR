# -*- coding: utf-8 -*-
"""Sort clinic camera photos the same way as the desktop tool.

An info sheet (chart number or ID read off the picture) closes the group of
body photos that came before it. Those photos are copied into the dated
folder and into the LOOK tree. The patient list is whoever was registered
on the chosen day.
"""

from __future__ import annotations

import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from src.core.look_images import chart_folder, look_name, next_look_serial

_DSC = re.compile(r"^DSC[0-9]{5}\.JPG")
_ID = re.compile(r"[A-Z][0-9]{9}")
_CHART = re.compile(r"([0-1][0-9]{5})([\u4e00-\u9fff]{2,3})?")
_SETTING = "photo_import_output_parent"


def roc_photo_name(iso_day: str) -> str:
    year, month, day = (iso_day or "")[:10].split("-")
    return f"{int(year) - 1911}{int(month):02d}{int(day):02d}photo"


def credential_file() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "vision-credential.json"


def output_parent(store) -> str:
    raw = store.get_json_setting(_SETTING, "")
    return str(raw or "").strip()


def save_output_parent(store, path: str) -> str:
    text = (path or "").strip()
    if text and not Path(text).is_dir():
        raise ValueError("這個資料夾主機看不到。")
    store.set_json_setting(_SETTING, text)
    return text


def _patients(store, iso_day: str) -> list[dict[str, str]]:
    """Same list the old Excel had: chart, ID, and name for the chosen day."""
    with store._connect() as conn:
        rows = conn.execute(
            """
            SELECT pi.medical_no, pi.id_no, pi.family_name, pi.given_name
            FROM encounter_index ei
            JOIN patient_index pi ON pi.resource_id = ei.patient_id
            WHERE ei.encounter_date = ?
              AND IFNULL(ei.queue_status, '') != 'cancelled'
              AND IFNULL(ei.fhir_status, '') != 'cancelled'
            """,
            (iso_day[:10],),
        ).fetchall()
    found: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for medical_no, id_no, family, given in rows:
        chart = re.sub(r"\D", "", str(medical_no or ""))
        if len(chart) >= 6:
            chart = chart[:6]
        elif chart:
            chart = chart.zfill(6)
        id_text = str(id_no or "").replace(" ", "").upper()
        key = (chart, id_text)
        if key in seen:
            continue
        seen.add(key)
        name = f"{family or ''}{given or ''}".replace(" ", "").replace("?", "X")
        found.append({"chart": chart, "idNo": id_text, "name": name})
    return found


def _match(rows: list[dict[str, str]], chart: str | None, id_no: str | None) -> dict[str, str] | None:
    if chart:
        for row in rows:
            if row["chart"] == chart:
                return row
    if id_no:
        for row in rows:
            if row["idNo"] == id_no:
                return row
    return None


def _read_text(client, path: Path) -> str:
    from google.cloud import vision

    image = vision.Image(content=path.read_bytes())
    context = vision.ImageContext(language_hints=["zh-Hant", "en"])
    response = client.text_detection(image=image, image_context=context)
    notes = response.text_annotations
    if not notes:
        return ""
    # Same wrapper the old tool parsed, so the 100-character rule sees the same length.
    return '\n"{}"'.format(notes[0].description or "")


def _ocr_many(paths: list[Path]) -> list[str]:
    if not paths:
        return []
    os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", str(credential_file()))
    from google.cloud import vision

    client = vision.ImageAnnotatorClient()
    workers = min(8, len(paths))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda path: _read_text(client, path), paths))


def _is_info_sheet(chart: str | None, id_no: str | None, text: str) -> bool:
    # Same expression as AnalysisWorker. `|` binds tighter than `>`, so a short
    # date stamp stays a body photo even when the chart pattern matches it.
    return (chart is not None) | (id_no is not None) | len(text) > 100


def _parse(text: str) -> tuple[str | None, str | None, str | None]:
    id_no = None
    found = _ID.findall(text or "")
    if found and len(found[0]) >= 9:
        id_no = found[0]
    chart = None
    name = None
    hits = _CHART.findall(text or "")
    best = ""
    for index, (sn, person) in enumerate(hits):
        if len(sn) == 6:
            chart = sn
            if index == 0:
                best = sn
        if person:
            name = person
            break
        if index == 1:
            chart = best or chart
    return chart, id_no, name


def _no_conflict(path: Path) -> Path:
    if not path.exists():
        return path
    count = 1
    while True:
        candidate = path.with_name(f"{path.stem}({count}){path.suffix}")
        if not candidate.exists():
            return candidate
        count += 1


def _next_look_names(chart: str, count: int) -> list[str] | None:
    try:
        start = next_look_serial(chart)
    except ValueError:
        return None
    names = []
    for offset in range(count):
        try:
            names.append(look_name(chart, start + offset, "jpg"))
        except ValueError:
            return None
    return names


@dataclass
class SortResult:
    photos: int
    groups: int
    copied_look: int
    copied_backup: int
    unmatched: list[str]
    unfiled: int
    folder: str


def sort_photos(store, iso_day: str, source_dir: Path) -> SortResult:
    parent = output_parent(store)
    if not parent:
        raise ValueError("請先填輸出位置。")
    parent_path = Path(parent)
    if not parent_path.is_dir():
        raise ValueError("輸出位置主機看不到。")
    key = credential_file()
    if not key.is_file():
        raise ValueError("主機還沒有 data\\vision-credential.json，不能辨識照片。")
    day = (iso_day or "")[:10]
    if len(day) != 10:
        raise ValueError("請先選日期。")
    files = sorted(path for path in source_dir.iterdir() if path.is_file() and _DSC.match(path.name))
    if not files:
        raise ValueError("這個資料夾裡沒有 DSC00000.JPG 這種照片。")
    people = _patients(store, day)
    if not people:
        raise ValueError("這一天沒有掛號，沒有名單可對。")
    texts = _ocr_many(files)
    backup_root = parent_path / roc_photo_name(day)
    backup_root.mkdir(parents=True, exist_ok=True)
    pending: list[Path] = []
    groups = 0
    copied_look = 0
    copied_backup = 0
    unmatched: list[str] = []

    def flush(chart: str | None, id_no: str | None, ocr_name: str | None, on_list: bool) -> None:
        nonlocal groups, copied_look, copied_backup
        groups += 1
        chart_text = chart or "000000"
        name = (ocr_name or "XXX").replace("?", "X")
        person_dir = backup_root / f"{name}{chart_text}"
        person_dir.mkdir(parents=True, exist_ok=True)
        look_names = None
        look_dir = None
        if pending and chart and len(chart) == 6 and chart.isdigit():
            look_dir = chart_folder(chart)
            look_dir.mkdir(parents=True, exist_ok=True)
            look_names = _next_look_names(chart, len(pending))
        if chart and not on_list and chart not in unmatched:
            unmatched.append(chart)
        for index, src in enumerate(pending):
            shutil.copy(src, _no_conflict(person_dir / src.name))
            copied_backup += 1
            if look_names and look_dir is not None:
                shutil.copy(src, look_dir / look_names[index])
                copied_look += 1
        pending.clear()

    for path, text in zip(files, texts):
        chart, id_no, ocr_name = _parse(text)
        info = _is_info_sheet(chart, id_no, text)
        if not info:
            pending.append(path)
            continue
        row = _match(people, chart, id_no)
        if row:
            flush(row["chart"] or chart, row["idNo"] or id_no, row["name"] or ocr_name, True)
        else:
            flush(chart, id_no, ocr_name, False)
    return SortResult(
        photos=len(files),
        groups=groups,
        copied_look=copied_look,
        copied_backup=copied_backup,
        unmatched=unmatched,
        unfiled=len(files) - copied_backup,
        folder=str(backup_root),
    )
