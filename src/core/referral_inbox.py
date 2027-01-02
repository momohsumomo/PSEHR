# -*- coding: utf-8 -*-
"""Keep referral notices downloaded from the bureau.

A card read stores one person's notices. The list download (type 27) stores
the clinic's outbound and inbound rows. Neither path decides whether a row
may be deleted.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from src.app.bootstrap import get_shadow_store
from src.core.encounter_extensions import extract_reg_meta
from src.core.nhi_referral import ReferralSlip, bureau_already_accepted, needs_accept_prompt
from src.core.referral_desk import WAITING

_DDL = """
CREATE TABLE IF NOT EXISTS referral_download (
    serial TEXT NOT NULL,
    kind TEXT NOT NULL,
    id_no TEXT NOT NULL DEFAULT '',
    patient_name TEXT NOT NULL DEFAULT '',
    medical_no TEXT NOT NULL DEFAULT '',
    hosp_seq TEXT NOT NULL DEFAULT '',
    hosp_id TEXT NOT NULL DEFAULT '',
    hosp_name TEXT NOT NULL DEFAULT '',
    open_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    valid_until TEXT NOT NULL DEFAULT '',
    contact TEXT NOT NULL DEFAULT '',
    deleted INTEGER NOT NULL DEFAULT 0,
    fetched_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (serial, kind)
)
"""

_ACCEPT = """
CREATE TABLE IF NOT EXISTS referral_accept (
    serial TEXT PRIMARY KEY,
    accepted_at TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT ''
)
"""

_KIND_LABEL = {
    "1": "\u8f49\u51fa",
    "2": "\u5225\u4eba\u8f49\u4f86",
    "3": "\u8f49\u51fa\u5f8c\u8f49\u56de",
    "4": "\u5225\u4eba\u8f49\u56de",
}


def _ensure(conn) -> None:
    conn.execute(_DDL)
    conn.execute(_ACCEPT)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _iso_day(ymd: str) -> str:
    text = (ymd or "").strip()
    if re.fullmatch(r"\d{8}", text):
        return "%s-%s-%s" % (text[:4], text[4:6], text[6:8])
    return text[:10]


def mark_accepted(serial: str, source: str = "local") -> None:
    slip = (serial or "").strip()
    if not slip:
        return
    with get_shadow_store()._connect() as conn:
        _ensure(conn)
        conn.execute(
            """
            INSERT INTO referral_accept (serial, accepted_at, source)
            VALUES (?, ?, ?)
            ON CONFLICT(serial) DO NOTHING
            """,
            (slip, _now(), source),
        )


def _person(conn, id_no: str) -> tuple[str, str]:
    row = conn.execute(
        """
        SELECT family_name, given_name, medical_no
        FROM patient_index
        WHERE id_no = ?
        ORDER BY updated_at DESC
        LIMIT 1
        """,
        (id_no,),
    ).fetchone()
    if not row:
        return "", ""
    name = "".join(part for part in (row[0], row[1]) if part).strip()
    return name, str(row[2] or "").strip()


def remember_download(id_no: str, slips: list[ReferralSlip]) -> None:
    """Store every notice from one card read. Accepted ones are recorded too."""
    patient = (id_no or "").strip().upper()
    rows = [row for row in slips if row.serial]
    if not patient or not rows:
        return
    now = _now()
    with get_shadow_store()._connect() as conn:
        _ensure(conn)
        person_name, medical_no = _person(conn, patient)
        for row in rows:
            conn.execute(
                """
                INSERT INTO referral_download (
                    serial, kind, id_no, patient_name, medical_no, hosp_seq,
                    hosp_id, hosp_name, open_date, status, summary, valid_until,
                    contact, deleted, fetched_at
                ) VALUES (
                    :serial, :kind, :id_no, :patient_name, :medical_no, :hosp_seq,
                    :hosp_id, :hosp_name, :open_date, :status, :summary, :valid_until,
                    :contact, :deleted, :fetched_at
                )
                ON CONFLICT(serial, kind) DO UPDATE SET
                    id_no=excluded.id_no,
                    patient_name=CASE WHEN excluded.patient_name <> '' THEN excluded.patient_name ELSE referral_download.patient_name END,
                    medical_no=CASE WHEN excluded.medical_no <> '' THEN excluded.medical_no ELSE referral_download.medical_no END,
                    hosp_seq=excluded.hosp_seq,
                    hosp_id=excluded.hosp_id,
                    hosp_name=excluded.hosp_name,
                    open_date=excluded.open_date,
                    status=excluded.status,
                    summary=excluded.summary,
                    valid_until=excluded.valid_until,
                    contact=excluded.contact,
                    deleted=excluded.deleted,
                    fetched_at=excluded.fetched_at
                """,
                {
                    "serial": row.serial,
                    "kind": row.kind,
                    "id_no": patient,
                    "patient_name": person_name,
                    "medical_no": medical_no,
                    "hosp_seq": row.hosp_seq,
                    "hosp_id": row.hosp_id,
                    "hosp_name": row.hosp_name,
                    "open_date": row.open_date,
                    "status": row.status,
                    "summary": row.summary,
                    "valid_until": row.valid_until,
                    "contact": row.contact,
                    "deleted": 1 if row.deleted else 0,
                    "fetched_at": now,
                },
            )
            if bureau_already_accepted(row):
                conn.execute(
                    """
                    INSERT INTO referral_accept (serial, accepted_at, source)
                    VALUES (?, ?, 'bureau')
                    ON CONFLICT(serial) DO NOTHING
                    """,
                    (row.serial, now),
                )


def _stored_accepted(conn, id_no: str) -> set[str]:
    """Taken by the bureau or answered by us. A desk acceptance counts only while its visit stands."""
    found: set[str] = set()
    for row in conn.execute("SELECT serial FROM referral_accept WHERE source IN ('bureau', 'reply')"):
        if row[0]:
            found.add(str(row[0]))
    try:
        rows = conn.execute(
            """
            SELECT serial FROM referral_slip
            WHERE kind = 'reply' AND TRIM(IFNULL(serial, '')) <> ''
              AND (id_no = ? OR IFNULL(id_no, '') = '')
              AND status <> ?
            """,
            (id_no, WAITING),
        ).fetchall()
    except Exception:
        rows = []
    for row in rows:
        if row[0]:
            found.add(str(row[0]).strip())
    return found


def _encounter_accepted(conn, id_no: str) -> set[str]:
    if not id_no:
        return set()
    # CROSS JOIN: start from the one patient. A plain JOIN walks every Encounter payload (20 s).
    rows = conn.execute(
        """
        SELECT rc.payload_json
        FROM patient_index pi
        CROSS JOIN encounter_index ei ON ei.patient_id = pi.resource_id
        CROSS JOIN resource_cache rc
          ON rc.resource_type = 'Encounter' AND rc.resource_id = ei.resource_id
        WHERE pi.id_no = ?
        """,
        (id_no,),
    ).fetchall()
    return _accepted_serials(rows)


def _accepted_serials(rows) -> set[str]:
    """Serials held by standing visits, from Encounter payload rows."""
    found: set[str] = set()
    for row in rows:
        try:
            payload = json.loads(row[0] or "")
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        # A cancelled registration gives the notice back for the next registration.
        if str(payload.get("status") or "") in {"cancelled", "entered-in-error"}:
            continue
        meta = extract_reg_meta(payload)
        if str(meta.get("acceptReferral") or "").strip() != "1":
            continue
        serial = str(meta.get("referralSeq") or "").strip()
        if serial:
            found.add(serial)
    return found


def _released(conn, id_no: str) -> set[str]:
    """This person's notices we accepted whose visit was cancelled. Bureau status does not hide them.

    Runs on every registration, so it reads only this person's visits and the visits
    the waiting replies point at. Serials of other people may appear; callers only
    test this person's notices against the result.
    """
    try:
        rows = conn.execute(
            "SELECT serial, encounter_id FROM referral_slip WHERE kind = 'reply' AND status = ? AND TRIM(IFNULL(serial, '')) <> ''",
            (WAITING,),
        ).fetchall()
    except Exception:
        return set()
    waiting = {str(row[0]).strip() for row in rows if row[0]}
    if not waiting:
        return set()
    held = _encounter_accepted(conn, id_no)
    for visit in {str(row[1]).strip() for row in rows if row[1]}:
        held |= _accepted_serials(
            conn.execute(
                "SELECT payload_json FROM resource_cache WHERE resource_type = 'Encounter' AND resource_id = ?",
                (visit,),
            ).fetchall()
        )
    return waiting - held


def _asks(slip: ReferralSlip, accepted: set[str], released: set[str]) -> bool:
    if slip.serial in released and not slip.deleted and slip.kind in {"2", "4"}:
        return True
    return needs_accept_prompt(slip, accepted)


def prompts_for(id_no: str, slips: list[ReferralSlip]) -> list[ReferralSlip]:
    """Incoming notices this clinic has not accepted. Everything else stays stored."""
    patient = (id_no or "").strip().upper()
    with get_shadow_store()._connect() as conn:
        _ensure(conn)
        released = _released(conn, patient)
        if not any(_asks(row, set(), released) for row in slips):
            return []
        accepted = _stored_accepted(conn, patient) - released
        pending = [row for row in slips if _asks(row, accepted, released)]
        if not pending:
            return []
        from_chart = _encounter_accepted(conn, patient)
        if from_chart:
            accepted |= from_chart
            now = _now()
            conn.executemany(
                """
                INSERT INTO referral_accept (serial, accepted_at, source)
                VALUES (?, ?, 'chart')
                ON CONFLICT(serial) DO NOTHING
                """,
                [(serial, now) for serial in from_chart],
            )
    return [row for row in slips if _asks(row, accepted, released)]


def pending_incoming(id_no: str, hosp_id: str = "") -> ReferralSlip | None:
    """The newest downloaded notice sent to us for this person that nobody accepted yet.

    When a hospital was picked, only that hospital's notice counts.
    """
    pending = pending_list(id_no, hosp_id)
    return pending[0] if pending else None


def pending_list(id_no: str, hosp_id: str = "") -> list[ReferralSlip]:
    """Downloaded notices for this person that nobody here accepted yet, newest first. Local only."""
    patient = (id_no or "").strip().upper()
    if not patient:
        return []
    with get_shadow_store()._connect() as conn:
        _ensure(conn)
        released = _released(conn, patient)
        accepted = (_stored_accepted(conn, patient) - released) | _encounter_accepted(conn, patient)
        rows = conn.execute(
            """
            SELECT serial, kind, hosp_seq, hosp_id, hosp_name, open_date, status,
                   summary, valid_until, contact
            FROM referral_download
            WHERE id_no = ? AND deleted = 0
            ORDER BY open_date DESC, fetched_at DESC
            """,
            (patient,),
        ).fetchall()
    slips = [
        ReferralSlip(
            serial=str(r[0] or ""),
            kind=str(r[1] or ""),
            hosp_seq=str(r[2] or ""),
            hosp_id=str(r[3] or ""),
            hosp_name=str(r[4] or ""),
            open_date=str(r[5] or ""),
            status=str(r[6] or ""),
            summary=str(r[7] or ""),
            valid_until=str(r[8] or ""),
            contact=str(r[9] or ""),
            deleted=False,
        )
        for r in rows
    ]
    pending = [slip for slip in slips if _asks(slip, accepted, released)]
    want = (hosp_id or "").strip()
    if want:
        pending = [slip for slip in pending if want in {slip.hosp_id.strip(), slip.hosp_seq.strip()}]
    return pending


def download_person(serial: str) -> dict[str, str]:
    key = (serial or "").strip()
    if not key:
        return {}
    with get_shadow_store()._connect() as conn:
        _ensure(conn)
        row = conn.execute(
            """
            SELECT id_no, patient_name, medical_no, hosp_id, hosp_seq, hosp_name
            FROM referral_download WHERE serial = ? AND kind IN ('2', '4')
            ORDER BY fetched_at DESC LIMIT 1
            """,
            (key,),
        ).fetchone()
    if not row:
        return {}
    return {
        "idNo": str(row[0] or ""),
        "patientName": str(row[1] or ""),
        "medicalNo": str(row[2] or ""),
        "hospId": str(row[3] or row[4] or ""),
        "hospName": str(row[5] or ""),
    }


def _lane(kind: str, status: str) -> str:
    if "\u5df2\u56de\u5fa9" in status or "\u5df2\u56de\u590d" in status:
        if kind in {"1", "3"}:
            return "\u5c0d\u65b9\u56de\u8986"
    return _KIND_LABEL.get(kind, kind)


def _cell(row: dict[str, Any], *names: str) -> str:
    for name in names:
        value = row.get(name)
        if value is None:
            continue
        # The bureau CSV prefixes every value with ' so Excel keeps leading zeros.
        text = str(value).strip().lstrip("'").strip()
        if text:
            return text
    return ""


def _digits(text: str) -> str:
    found = re.sub(r"\D", "", text or "")
    return found


def _ymd(text: str) -> str:
    """Western YYYYMMDD from 115/10/13, 1151013 or 20261013."""
    raw = (text or "").strip().split(" ")[0]
    parts = [p for p in re.split(r"[/\-.]", raw) if p]
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        year = int(parts[0])
        if year < 1911:
            year += 1911
        return "%04d%02d%02d" % (year, int(parts[1]), int(parts[2]))
    digits = _digits(raw)
    if len(digits) == 7:
        return "%04d%s" % (int(digits[:3]) + 1911, digits[3:])
    return digits[:8]


def parse_list_csv(raw: bytes) -> list[dict[str, str]]:
    """The type 27 list file as the bureau wrote it. It is UTF-8 with a BOM; older files were Big5."""
    import csv
    import io

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp950", errors="replace")
    reader = csv.reader(io.StringIO(text))
    lines = [row for row in reader if any(cell.strip() for cell in row)]
    if not lines:
        return []
    head = [cell.strip() for cell in lines[0]]
    return [dict(zip(head, [cell.strip() for cell in row])) for row in lines[1:]]


def apply_list_rows(rows: list[dict[str, Any]], query_kind: str) -> int:
    """Align a downloaded list onto the local download table and self numbers."""
    from src.core.referral_desk import attach_bureau_serial

    kind = query_kind if query_kind in {"1", "2", "3", "4"} else "1"
    kept = 0
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        serial = _digits(_cell(raw, "\u8f49\u8a3a\u55ae\u5e8f\u865f", "serial"))
        if len(serial) != 16:
            continue
        self_seq = _cell(raw, "\u9662\u6240\u81ea\u7de8\u5e8f\u865f", "selfSeq")
        patient = _cell(raw, "\u8eab\u5206\u8b49\u865f", "\u8eab\u5206\u8b49", "idNo").upper()
        slip = ReferralSlip(
            serial=serial,
            hosp_seq=self_seq,
            open_date=_ymd(_cell(raw, "\u958b\u55ae\u65e5\u671f", "openDate")),
            kind=kind,
            summary="",
            deleted=False,
            hosp_id=_cell(raw, "\u5efa\u8b70\u8f49\u8a3a\u9662\u6240\u4ee3\u78bc", "\u8f49\u51fa\u9662\u6240\u4ee3\u78bc", "hospId"),
            hosp_name=_cell(raw, "\u5efa\u8b70\u8f49\u8a3a\u9662\u6240", "\u8f49\u51fa\u9662\u6240", "hospName"),
            status=_cell(raw, "\u72c0\u614b", "status"),
            contact=_cell(raw, "\u9023\u7e6b\u8655\u7406\u8a3b\u8a18", "contact"),
            valid_until=_ymd(_cell(raw, "\u6709\u6548\u671f\u9650", "validUntil")),
        )
        if patient:
            name = _cell(raw, "\u59d3\u540d", "patientName")
            if name and not slip.summary:
                slip.summary = name
            remember_download(patient, [slip])
        attach_bureau_serial(self_seq, serial)
        kept += 1
    return kept


def _held_by_visits(conn) -> dict[str, str]:
    """Referral serial -> the standing visit that accepted it."""
    held: dict[str, str] = {}
    rows = conn.execute(
        """
        SELECT resource_id, payload_json FROM resource_cache
        WHERE resource_type = 'Encounter' AND payload_json LIKE '%referralSeq%'
        """
    ).fetchall()
    for resource_id, raw in rows:
        try:
            payload = json.loads(raw or "")
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict) or str(payload.get("status") or "") in {"cancelled", "entered-in-error"}:
            continue
        meta = extract_reg_meta(payload)
        serial = str(meta.get("referralSeq") or "").strip()
        if serial and str(meta.get("acceptReferral") or "").strip() == "1":
            held[serial] = str(resource_id)
    return held


def _on_reply_list(conn) -> set[str]:
    from src.core.referral_desk import _ensure as ensure_slips

    ensure_slips(conn)
    rows = conn.execute(
        "SELECT serial FROM referral_slip WHERE kind = 'reply' AND TRIM(IFNULL(serial, '')) <> ''"
    ).fetchall()
    return {str(row[0]).strip() for row in rows}


def list_downloads() -> list[dict[str, Any]]:
    """Notices nobody here has taken. An accepted notice lives on the reply list instead."""
    with get_shadow_store()._connect() as conn:
        _ensure(conn)
        held = _held_by_visits(conn)
        answered = _on_reply_list(conn)
        rows = conn.execute(
            """
            SELECT serial, kind, id_no, patient_name, medical_no, hosp_id, hosp_name,
                   open_date, status, summary, valid_until, deleted, fetched_at
            FROM referral_download
            WHERE deleted = 0
            ORDER BY open_date DESC, fetched_at DESC
            LIMIT 2000
            """
        ).fetchall()
    items: list[dict[str, Any]] = []
    for row in rows:
        serial, kind, id_no, name, medical_no, hosp_id, hosp_name, opened, status, summary, valid, _deleted, fetched = row
        lane = _lane(str(kind or ""), str(status or ""))
        key = str(serial or "").strip()
        incoming = str(kind or "") in {"2", "4"}
        if incoming and key in answered:
            continue
        visit = held.get(key, "") if incoming else ""
        shown = "%s \u00b7 \u5065\u4fdd\uff1a%s" % (lane, status or "\u2014")
        if visit:
            shown += " \u00b7 \u672c\u9662\u5df2\u63a5\u53d7\uff0c\u9084\u6c92\u56de\u8986"
        items.append(
            {
                "id": "dl-%s-%s" % (kind, serial),
                "kind": "down",
                "encounterId": visit,
                "patientName": name or "",
                "medicalNo": medical_no or "",
                "idNo": id_no or "",
                "destHosp": hosp_name or "",
                "destCode": hosp_id or "",
                "dept": "",
                "purpose": "",
                "doctor": "",
                "diagnosis": "",
                "note": summary or "",
                "serial": serial or "",
                "validUntil": valid or "",
                "status": shown,
                "openedOn": _iso_day(str(opened or "")),
                "updatedAt": fetched or "",
            }
        )
    return items
