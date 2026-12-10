"""Mediedu studio. Separate from the chart database. Port 5088."""

from __future__ import annotations

import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import access_auth, art, db, google_auth
from app.gate import review
from app.llm import api_key, clear_key, compose, key_from_json, polish, save_key
from app.render_png import shoot
from app.script import build_script

ROOT = Path(__file__).resolve().parents[1]
templates = Jinja2Templates(directory=str(ROOT / "app" / "templates"))
SLUG = re.compile(r"[a-z0-9-]{2,32}")
PLACES = (("tl", "左上"), ("tr", "右上"), ("bl", "左下"), ("br", "右下"))
LAMPS = {"green": "用詞通過", "yellow": "建議改寫", "red": "先改才能繼續"}
TRIAL_LIMIT = 3

_AD = (
    "\u5b8c\u5168\u7121\u526f\u4f5c\u7528", "\u7121\u526f\u4f5c\u7528", "\u5305\u6cbb\u767e\u75c5", "\u85e5\u5230\u75c5\u9664",
    "\u767e\u5206\u4e4b\u767e", "100%", "\u5168\u570b\u7b2c\u4e00", "\u7368\u5bb6\u7642\u6548", "\u6c38\u4e45\u6839\u6cbb",
    "\u4fdd\u8b49\u6839\u6cbb", "\u6839\u6cbb", "\u4fdd\u8b49", "\u6700\u6709\u6548", "\u6c38\u4e45", "\u7121\u75db",
    "\u4e00\u5b9a\u6703\u597d", "\u7d55\u5c0d\u6709\u6548",
)
_EBM = (
    "\u504f\u65b9", "\u79d8\u65b9", "\u81ea\u5df1\u8abf\u6fc3\u5ea6", "\u81ea\u5df1\u6293\u85e5",
    "\u4e0d\u5fc5\u770b\u91ab\u5e2b", "\u4e0d\u5fc5\u5c31\u91ab", "\u6211\u7684\u7d93\u9a57", "\u7db2\u53cb\u90fd\u8aaa",
)


def split_status(gate: dict | None) -> dict:
    phrases = [hit.get("phrase") or "" for hit in (gate or {}).get("hits") or []]
    if not phrases:
        return {"ebm": "ok" if gate else "wait", "ad": "ok" if gate else "wait"}
    ebm = "bad" if any(phrase in _EBM for phrase in phrases) else "ok"
    ad = "bad" if any(phrase not in _EBM for phrase in phrases) else "ok"
    return {"ebm": ebm, "ad": ad}


EXPORT_TOKENS: dict[str, tuple[int, float]] = {}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Mediedu studio", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(ROOT / "app" / "static")), name="static")


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    if (
        path in {"/", "/login", "/health"}
        or path.startswith("/auth/")
        or path.startswith("/static")
        or path.startswith("/kiosk")
        or path.startswith("/media/logo")
        or path.startswith("/card/")
        or path.startswith("/media/panel/")
        or path.startswith("/media/photo/")
    ):
        return await call_next(request)
    if os.getenv("STUDIO_LAN_ADMIN", "").strip().lower() in {"1", "true", "yes"}:
        request.state.access_ok = True
        return await call_next(request)
    if db.clinic_id_for_session(request.cookies.get("studio_session") or "") is not None:
        return await call_next(request)
    email = access_auth.email_from(request)
    if email and google_auth.allowed(email):
        request.state.access_ok = True
        token = db.open_owner_session()
        response = await call_next(request)
        if token:
            response.set_cookie(
                "studio_session",
                token,
                httponly=True,
                samesite="lax",
                secure=google_auth._secure(),
                max_age=60 * 60 * 24 * 30,
                path="/",
            )
        return response
    if access_auth.enabled() and _external_origin(request) != google_auth.public_base(request):
        return RedirectResponse(google_auth.public_base(request) + path, status_code=303)
    return RedirectResponse("/login", status_code=303)


_PUBLIC_PREFIX = os.getenv("STUDIO_PUBLIC_PREFIX", "").strip().rstrip("/")


def _with_prefix(text: str) -> str:
    if not _PUBLIC_PREFIX:
        return text
    return (
        text.replace('="/', '="' + _PUBLIC_PREFIX + "/")
        .replace("'/media/", "'" + _PUBLIC_PREFIX + "/media/")
        .replace("'/pieces'", "'" + _PUBLIC_PREFIX + "/pieces'")
    )


@app.middleware("http")
async def public_prefix(request: Request, call_next):
    response = await call_next(request)
    if not _PUBLIC_PREFIX:
        return response
    location = response.headers.get("location")
    if location and location.startswith("/") and not location.startswith(_PUBLIC_PREFIX + "/"):
        response.headers["location"] = _PUBLIC_PREFIX + location
    media = response.media_type or response.headers.get("content-type") or ""
    if "html" not in media:
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    headers = {key: value for key, value in response.headers.items() if key.lower() != "content-length"}
    return HTMLResponse(_with_prefix(body.decode("utf-8")), status_code=response.status_code, headers=headers)


def _external_origin(request: Request) -> str:
    host = (request.headers.get("x-forwarded-host") or "").split(",")[0].strip()
    if host:
        proto = (request.headers.get("x-forwarded-proto") or "https").split(",")[0].strip()
        return proto + "://" + host
    return str(request.base_url).rstrip("/")




def _google_login() -> bool:
    return google_auth.enabled() or access_auth.enabled()


def _local_key_import() -> bool:
    if access_auth.enabled() or google_auth.enabled():
        return False
    if os.getenv("PUBLIC_BASE_URL", "").strip().lower().startswith("https://"):
        return False
    return True


def _login_href() -> str:
    if google_auth.enabled():
        return "/auth/google"
    return "/pieces"


def current(request: Request) -> dict | None:
    clinic_id = db.clinic_id_for_session(request.cookies.get("studio_session") or "")
    if clinic_id is None and getattr(request.state, "access_ok", False):
        return db.clinic_by_slug("wdd")
    if clinic_id is None:
        return None
    return db.clinic_by_id(clinic_id)


def render(request: Request, name: str, **context):
    clinic = context.get("clinic") or current(request)
    context.setdefault("clinic", clinic)
    context.setdefault("title", "Mediedu 工作室")
    response = templates.TemplateResponse(request, name, context)
    return response


def owned(request: Request, content_id: int) -> tuple[dict, dict]:
    clinic = current(request)
    item = db.get_content(content_id, clinic["id"])
    if item is None:
        raise HTTPException(status_code=404, detail="找不到這則")
    return clinic, item


def token_ok(token: str, content_id: int) -> bool:
    found = EXPORT_TOKENS.get(token)
    if not found:
        return False
    allowed_id, stamp = found
    return allowed_id == content_id and time.time() - stamp < 90


def visible(request: Request, content_id: int) -> tuple[dict, dict]:
    if token_ok(request.query_params.get("token") or "", content_id):
        item = db.get_content(content_id)
        clinic = db.clinic_by_id(item["clinic_id"]) if item else None
        if item and clinic:
            return clinic, item
    item = db.get_content(content_id)
    if item is None:
        raise HTTPException(status_code=404, detail="找不到這則")
    clinic = db.clinic_by_id(item["clinic_id"])
    if clinic is None:
        raise HTTPException(status_code=404, detail="找不到診所")
    viewer = current(request)
    if item["status"] != "published" and (viewer is None or viewer["id"] != clinic["id"]):
        raise HTTPException(status_code=404, detail="這則還沒上架")
    return clinic, item


@app.get("/")
def home(request: Request):
    clinic = db.clinic_by_slug("wdd")
    return RedirectResponse("/kiosk/" + (clinic["slug"] if clinic else "wdd"), status_code=303)


@app.get("/login")
def login_page(request: Request, error: str = ""):
    if current(request) is not None:
        return RedirectResponse("/pieces", status_code=303)
    return templates.TemplateResponse(
        request,
        "home.html",
        {"title": "衛教", "error": error, "google": _google_login(), "login_href": _login_href()},
    )


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/login")
async def login(request: Request):
    if _google_login():
        return RedirectResponse(_login_href(), status_code=303)
    form = await request.form()
    token = db.open_session(str(form.get("login") or ""), str(form.get("password") or ""))
    if not token:
        return templates.TemplateResponse(
            request, "home.html", {"title": "衛教", "error": "帳號或密碼不對。", "google": False, "login_href": "/login"}
        )
    response = RedirectResponse("/pieces", status_code=303)
    response.set_cookie("studio_session", token, httponly=True, samesite="lax", secure=google_auth._secure(), max_age=60 * 60 * 24 * 30)
    return response


@app.get("/logout")
def logout(request: Request):
    db.drop_session(request.cookies.get("studio_session") or "")
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("studio_session")
    return response


@app.get("/auth/google")
def auth_google(request: Request):
    if not google_auth.enabled():
        return RedirectResponse("/login", status_code=303)
    return google_auth.begin(request)


@app.get("/auth/google/callback")
def auth_callback(request: Request, code: str = "", state: str = ""):
    result = google_auth.finish(request, code, state)
    if not result.get("ok"):
        return templates.TemplateResponse(
            request,
            "home.html",
            {"title": "衛教", "error": result.get("error") or "", "google": True, "login_href": _login_href()},
        )
    token = db.open_owner_session()
    if not token:
        return RedirectResponse("/login", status_code=303)
    response = RedirectResponse("/pieces", status_code=303)
    response.set_cookie("studio_session", token, httponly=True, samesite="lax", secure=google_auth._secure(), max_age=60 * 60 * 24 * 30)
    response.delete_cookie("studio_oauth_state", path="/")
    return response


@app.get("/studio")
def studio(request: Request, error: str = ""):
    clinic = current(request)
    return render(
        request,
        "studio.html",
        clinic=clinic,
        items=db.list_contents(clinic["id"]),
        templates=db.list_templates(),
        error=error,
        nav="home",
        has_key=bool(api_key()),
        status={"ebm": "wait", "ad": "wait"},
    )


@app.get("/studio/manual")
def studio_manual(request: Request, error: str = ""):
    clinic = current(request)
    return render(request, "manual.html", clinic=clinic, error=error, nav="home")



@app.get("/pieces")
def pieces(request: Request):
    clinic = current(request)
    if clinic is None:
        return RedirectResponse("/", status_code=303)
    return render(request, "pieces.html", clinic=clinic, items=db.list_contents(clinic["id"]), nav="pieces")


@app.get("/library")
def library(request: Request):
    return RedirectResponse("/pieces", status_code=303)



def _soften(text: str, limit: int) -> tuple[str, bool]:
    raw = (text or "").strip()
    result = review(raw)
    changed = bool(result["hits"]) and result["revised"] != raw
    return (result["revised"] or raw).strip()[:limit], changed


def _image_suffix(data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) > 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    return ""


def _save_image_bytes(content_id: int, blobs: list[bytes], photos: list[str]) -> str:
    folder = ROOT / "data" / "photos" / str(content_id)
    folder.mkdir(parents=True, exist_ok=True)
    used = {int(name[:2]) for name in photos if _PHOTO.fullmatch(name)}
    skipped = False
    capped = False
    for data in blobs:
        if len(photos) >= 8:
            capped = True
            break
        suffix = _image_suffix(data)
        if not suffix or len(data) > 8_000_000:
            skipped = True
            continue
        number = next(i for i in range(1, 99) if i not in used)
        name = f"{number:02d}.{suffix}"
        (folder / name).write_bytes(data)
        photos.append(name)
        used.add(number)
    if capped:
        return "最多 8 張"
    if skipped:
        return "這張不是可用的照片"
    return ""


async def _take_photos(content_id: int, uploads, photos: list[str]) -> str:
    blobs = []
    for upload in uploads or []:
        if getattr(upload, "filename", ""):
            blobs.append(await upload.read())
    return _save_image_bytes(content_id, blobs, photos)


def _pdf_text(data: bytes) -> str | None:
    if not data.startswith(b"%PDF") or len(data) > 12_000_000:
        return ""
    try:
        from io import BytesIO
        from pypdf import PdfReader
    except ImportError:
        return None
    try:
        reader = PdfReader(BytesIO(data))
        parts = [(page.extract_text() or "") for page in reader.pages[:20]]
    except Exception:
        return ""
    return "\n".join(parts).strip()[:12000]


@app.post("/studio/drafts")
async def create_draft(request: Request):
    clinic = current(request)
    form = await request.form()
    title, title_changed = _soften(str(form.get("title") or ""), 42)
    prompt, prompt_changed = _soften(str(form.get("prompt") or ""), 80)
    wrong, wrong_changed = _soften(str(form.get("wrong") or ""), 42)
    right, right_changed = _soften(str(form.get("right") or ""), 42)
    explain, explain_changed = _soften(str(form.get("explain") or ""), 600)
    if len(title) < 2 or len(prompt) < 2 or len(wrong) < 1 or len(right) < 1:
        target = "/studio/manual" if form.get("manual") else "/studio"
        return RedirectResponse(target + "?error=" + quote("題目和兩個做法都要寫"), status_code=303)
    gate = review("\n".join([title, prompt, wrong, right, explain]))
    item = db.create_content(
        clinic["id"],
        {
            "title": title,
            "audience": "候診病人",
            "kind": "quiz",
            "source_text": explain,
            "revised_text": explain,
            "gate": gate,
        },
    )
    script = {
        "kind": "quiz",
        "font": "m",
        "photos": [],
        "panels": [],
        "questions": [{"prompt": prompt, "wrong": wrong, "right": right, "explain": explain}],
    }
    photo_note = await _take_photos(item["id"], form.getlist("photos"), script["photos"])
    db.save_content(item["id"], {"kind": "quiz", "source_text": explain, "revised_text": explain, "script": script, "status": "ready"})
    bits = []
    if any((title_changed, prompt_changed, wrong_changed, right_changed, explain_changed)):
        bits.append("有幾個不能寫的詞，已改成較穩的說法。")
    if photo_note:
        bits.append(photo_note)
    url = f"/studio/{item['id']}"
    if bits:
        url += "?notice=" + quote(" ".join(bits))
    return RedirectResponse(url, status_code=303)


@app.post("/studio/intake")
async def intake(request: Request):
    clinic = current(request)
    form = await request.form()
    chunks = []
    typed = str(form.get("material") or "").strip()
    if typed:
        chunks.append(typed)
    images: list[bytes] = []
    pdf_missing = False
    pdf_empty = False
    for upload in form.getlist("files"):
        if not getattr(upload, "filename", ""):
            continue
        data = await upload.read()
        if data.startswith(b"%PDF"):
            text = _pdf_text(data)
            if text is None:
                pdf_missing = True
            elif text:
                chunks.append(text)
            else:
                pdf_empty = True
        elif _image_suffix(data):
            images.append(data)
    if not chunks:
        if images:
            message = "照片會用上，還需要文字或 PDF，模型才知道要教什麼。"
        elif pdf_missing:
            message = "這台還不能讀 PDF，請把文字貼上。"
        elif pdf_empty:
            message = "這份 PDF 沒有可讀的文字，請把內容貼上。"
        else:
            message = "貼上文字，或上傳 PDF。"
        return RedirectResponse("/studio?error=" + quote(message), status_code=303)
    if not api_key():
        return RedirectResponse("/studio?error=" + quote("先到頁尾匯入金鑰。要自己寫，用自訂手動新增。"), status_code=303)
    lesson = compose("\n\n".join(chunks), clinic.get("tone_notes") or "")
    if not lesson:
        return RedirectResponse("/studio?error=" + quote("這次沒有整理出來。可以改貼短一點，或用自訂手動新增。"), status_code=303)
    title, title_changed = _soften(lesson["title"], 42)
    prompt, prompt_changed = _soften(lesson["prompt"], 80)
    wrong, wrong_changed = _soften(lesson["wrong"], 42)
    right, right_changed = _soften(lesson["right"], 42)
    explain, explain_changed = _soften(lesson["explain"], 600)
    gate = review("\n".join([title, prompt, wrong, right, explain]))
    item = db.create_content(
        clinic["id"],
        {"title": title, "audience": "候診病人", "kind": "quiz", "source_text": typed or explain, "revised_text": explain, "gate": gate},
    )
    script = {
        "kind": "quiz",
        "font": "m",
        "photos": [],
        "panels": [],
        "questions": [{"prompt": prompt, "wrong": wrong, "right": right, "explain": explain}],
    }
    photo_note = _save_image_bytes(item["id"], images, script["photos"])
    db.save_content(item["id"], {"kind": "quiz", "source_text": typed or explain, "revised_text": explain, "script": script, "status": "ready"})
    bits = ["請看過再放到候診。"]
    if any((title_changed, prompt_changed, wrong_changed, right_changed, explain_changed)):
        bits.append("有幾個不能寫的詞，已改成較穩的說法。")
    if photo_note:
        bits.append(photo_note)
    if pdf_empty:
        bits.append("有一份 PDF 沒有可讀的文字。")
    return RedirectResponse(f"/studio/{item['id']}?notice=" + quote(" ".join(bits)), status_code=303)


@app.get("/studio/{content_id}")
def open_item(request: Request, content_id: int, view: str = "", notice: str = ""):
    clinic, item = owned(request, content_id)
    status = split_status(item.get("gate"))
    return render(
        request,
        "editor.html",
        clinic=clinic,
        item=item,
        lamp=LAMPS.get(item["gate"].get("lamp"), ""),
        places=PLACES,
        view=view if view in {"comic", "quiz"} else "comic",
        notice=notice,
        nav="home",
        status=status,
        has_key=bool(api_key()),
    )


@app.post("/studio/{content_id}/adopt")
def adopt(request: Request, content_id: int):
    clinic, item = owned(request, content_id)
    revised = polish(item["gate"].get("revised") or item["source_text"], clinic["tone_notes"])
    script = build_script(item["title"], revised, item["kind"], clinic["character_prompt"])
    art.write_panels(item["id"], script)
    db.save_content(
        item["id"],
        {"revised_text": revised, "script": script, "status": "published" if item["status"] == "published" else "ready"},
    )
    return RedirectResponse(f"/studio/{item['id']}", status_code=303)



@app.post("/studio/{content_id}/text")
async def save_text(request: Request, content_id: int):
    _clinic, item = owned(request, content_id)
    form = await request.form()
    script = item["script"]
    question = (script.get("questions") or [{}])[0]
    prompt, prompt_changed = _soften(str(form.get("prompt") or question.get("prompt") or ""), 80)
    wrong, wrong_changed = _soften(str(form.get("wrong") or question.get("wrong") or ""), 42)
    right, right_changed = _soften(str(form.get("right") or question.get("right") or ""), 42)
    explain, explain_changed = _soften(str(form.get("explain") or question.get("explain") or ""), 600)
    title, title_changed = _soften(str(form.get("title") or item["title"]), 42)
    question["prompt"] = prompt
    question["wrong"] = wrong
    question["right"] = right
    question["explain"] = explain
    script["questions"] = [question] + (script.get("questions") or [{}])[1:]
    script["kind"] = "quiz"
    db.save_content(item["id"], {"title": title, "kind": "quiz", "source_text": explain, "revised_text": explain, "script": script})
    notice = "有幾個不能寫的詞，已改成較穩的說法。" if any((title_changed, prompt_changed, wrong_changed, right_changed, explain_changed)) else "已存好"
    return RedirectResponse(f"/studio/{item['id']}?notice=" + quote(notice), status_code=303)



@app.post("/studio/{content_id}/photos")
async def edit_photos(request: Request, content_id: int):
    _clinic, item = owned(request, content_id)
    form = await request.form()
    script = item["script"]
    photos = list(script.get("photos") or [])
    op = str(form.get("op") or "add")
    name = str(form.get("name") or "")
    note = "照片已更新"
    if op == "add":
        extra = await _take_photos(content_id, form.getlist("photos"), photos)
        if extra:
            note = extra
    elif name in photos and _PHOTO.fullmatch(name):
        index = photos.index(name)
        if op == "up" and index > 0:
            photos[index - 1], photos[index] = photos[index], photos[index - 1]
        elif op == "down" and index + 1 < len(photos):
            photos[index + 1], photos[index] = photos[index], photos[index + 1]
        elif op == "remove":
            photos.pop(index)
            target = ROOT / "data" / "photos" / str(content_id) / name
            target.unlink(missing_ok=True)
    script["photos"] = photos
    script["kind"] = "quiz"
    db.save_content(item["id"], {"script": script, "kind": "quiz"})
    return RedirectResponse(f"/studio/{item['id']}?notice=" + quote(note), status_code=303)


@app.post("/studio/{content_id}/polish")
def polish_explain(request: Request, content_id: int):
    clinic, item = owned(request, content_id)
    if not api_key():
        return RedirectResponse(f"/studio/{item['id']}?notice=" + quote("這台主機還沒有設定模型金鑰"), status_code=303)
    script = item["script"]
    question = (script.get("questions") or [{}])[0]
    revised = polish(question.get("explain") or "", clinic.get("tone_notes") or "")
    if not revised or revised == (question.get("explain") or ""):
        return RedirectResponse(f"/studio/{item['id']}?notice=" + quote("沒有改動。請確認主機上的金鑰。"), status_code=303)
    question["explain"] = revised[:600]
    script["questions"] = [question] + (script.get("questions") or [{}])[1:]
    db.save_content(item["id"], {"script": script, "source_text": question["explain"], "revised_text": question["explain"]})
    return RedirectResponse(f"/studio/{item['id']}?notice=" + quote("說明已改得更口語"), status_code=303)


@app.post("/studio/{content_id}/panels")
async def save_panels(request: Request, content_id: int):
    _clinic, item = owned(request, content_id)
    form = await request.form()
    script = item["script"]
    for index, panel in enumerate(script.get("panels") or []):
        panel["bubble"] = str(form.get(f"bubble_{index}") or panel["bubble"]).strip()[:25]
        place = str(form.get(f"place_{index}") or panel["place"])
        panel["place"] = place if place in {code for code, _name in PLACES} else panel["place"]
    font = str(form.get("font") or script.get("font") or "m")
    if font in {"s", "m", "l"}:
        script["font"] = font
    db.save_content(item["id"], {"script": script})
    return RedirectResponse(f"/studio/{item['id']}?notice=" + quote("文字已更新，圖沒有重畫"), status_code=303)


@app.post("/studio/{content_id}/redraw/{index}")
async def redraw(request: Request, content_id: int, index: int):
    _clinic, item = owned(request, content_id)
    panels = item["script"].get("panels") or []
    if index < 0 or index >= len(panels):
        raise HTTPException(status_code=404, detail="沒有這一格")
    form = await request.form()
    hint = str(form.get("hint") or "").strip()[:80]
    panels[index]["hint"] = hint
    art.redraw_panel(item["id"], index, hint + " " + panels[index]["scene"])
    db.save_content(item["id"], {"script": item["script"]})
    return RedirectResponse(f"/studio/{item['id']}?notice=" + quote("這一格已重畫"), status_code=303)


@app.post("/studio/{content_id}/publish")
def publish(request: Request, content_id: int):
    clinic, item = owned(request, content_id)
    if item["status"] != "published" and clinic["plan"] != "clinic" and db.count_published(clinic["id"]) >= TRIAL_LIMIT:
        return RedirectResponse("/studio?error=" + quote("試用最多上架 3 則。可先下架一則，或到診所設定改方案。"), status_code=303)
    db.save_content(item["id"], {"status": "published"})
    return RedirectResponse(f"/kiosk/{clinic['slug']}", status_code=303)


@app.post("/studio/{content_id}/unpublish")
def unpublish(request: Request, content_id: int):
    _clinic, item = owned(request, content_id)
    db.save_content(item["id"], {"status": "ready"})
    return RedirectResponse(f"/studio/{item['id']}", status_code=303)


@app.get("/card/{content_id}")
def card(request: Request, content_id: int, side: str = "comic", token: str = "", font: str = ""):
    clinic, item = visible(request, content_id)
    if side not in {"comic", "question", "answer"}:
        side = "comic"
    if not item["script"].get("panels"):
        raise HTTPException(status_code=404, detail="還沒排版")
    return templates.TemplateResponse(
        request,
        "card.html",
        {"clinic": clinic, "item": item, "side": side, "token": token, "title": item["title"], "font": font if font in {"s", "m", "l"} else (item["script"].get("font") or "m")},
    )


@app.get("/studio/{content_id}/png")
def png(request: Request, content_id: int, side: str = "comic"):
    clinic, item = owned(request, content_id)
    if side not in {"comic", "question", "answer"}:
        side = "comic"
    dest = ROOT / "data" / "export" / f"{item['id']}-{side}.png"
    token = secrets.token_urlsafe(18)
    EXPORT_TOKENS[token] = (item["id"], time.time())
    url = str(request.base_url).rstrip("/") + f"/card/{item['id']}?side={side}&token={token}"
    message = shoot(url, dest)
    if message or not dest.is_file():
        return HTMLResponse(f"<p>{message or '沒有產出圖片'}</p><p><a href='/studio/{item['id']}'>回編輯</a></p>")
    return FileResponse(dest, media_type="image/png", filename=f"{clinic['slug']}-{item['id']}-{side}.png")


@app.get("/kiosk/{slug}")
def kiosk(request: Request, slug: str):
    clinic = db.clinic_by_slug(slug)
    if clinic is None:
        raise HTTPException(status_code=404, detail="找不到診所")
    items = db.list_published(clinic["id"])
    deck = [
        {
            "id": item["id"],
            "title": item["title"],
            "v": item["updated_at"],
            "questions": item["script"].get("questions") or [],
            "photos": [name for name in (item["script"].get("photos") or []) if isinstance(name, str)],
            "panels": [
                {"bubble": panel.get("bubble") or "", "place": panel.get("place") or "tl"}
                for panel in (item["script"].get("panels") or [])
            ],
        }
        for item in items
    ]
    return templates.TemplateResponse(
        request,
        "kiosk.html",
        {"clinic": clinic, "items": items, "deck": deck, "title": clinic["name"]},
    )


@app.get("/settings")
def settings(request: Request):
    clinic = current(request)
    return render(
        request,
        "settings.html",
        clinic=clinic,
        published=db.count_published(clinic["id"]),
        nav="settings",
        has_key=bool(api_key()),
        local_import=_local_key_import(),
        notice=request.query_params.get("notice") or "",
    )


@app.post("/settings/key")
async def import_key(request: Request):
    current(request)
    if not _local_key_import():
        return RedirectResponse("/settings?notice=" + quote("這個網站不收金鑰"), status_code=303)
    form = await request.form()
    if form.get("clear_key"):
        clear_key()
        return RedirectResponse("/settings?notice=" + quote("已拿掉金鑰"), status_code=303)
    raw = ""
    upload = form.get("key_file")
    if upload is not None and getattr(upload, "filename", ""):
        data = await upload.read()
        try:
            raw = key_from_json(data)
        except ValueError:
            return RedirectResponse("/settings?notice=" + quote("這個 JSON 沒有金鑰"), status_code=303)
    else:
        raw = str(form.get("openai_key") or "")
    if not raw.strip():
        return RedirectResponse("/settings?notice=" + quote("貼上金鑰，或上傳 JSON"), status_code=303)
    if not save_key(raw):
        return RedirectResponse("/settings?notice=" + quote("金鑰格式不對"), status_code=303)
    return RedirectResponse("/settings?notice=" + quote("金鑰已存在這台主機"), status_code=303)


@app.post("/settings")
async def save_settings(request: Request):
    clinic = current(request)
    form = await request.form()
    fields = {
        "name": str(form.get("name") or clinic["name"]).strip()[:40] or clinic["name"],
        "address": str(form.get("address") or "").strip()[:80],
        "phone": str(form.get("phone") or "").strip()[:30],
        "line_id": str(form.get("line_id") or "").strip()[:40],
        "character_prompt": str(form.get("character_prompt") or "").strip()[:200],
        "tone_notes": str(form.get("tone_notes") or "").strip()[:2000],
    }
    upload = form.get("logo")
    if upload is not None and getattr(upload, "filename", ""):
        data = await upload.read()
        content_type = getattr(upload, "content_type", "") or ""
        if content_type not in {"image/png", "image/svg+xml"} or len(data) > 1_000_000:
            return RedirectResponse("/settings", status_code=303)
        if b"<script" in data.lower():
            return RedirectResponse("/settings", status_code=303)
        suffix = ".svg" if content_type == "image/svg+xml" else ".png"
        folder = ROOT / "data" / "logos"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob(f"{clinic['id']}.*"):
            old.unlink()
        target = folder / f"{clinic['id']}{suffix}"
        target.write_bytes(data)
        fields["logo_path"] = str(target)
    password = str(form.get("password") or "").strip()
    if len(password) >= 4:
        db.set_password(clinic["id"], password)
    db.update_clinic(clinic["id"], fields)
    return RedirectResponse("/settings", status_code=303)


@app.post("/settings/plan")
async def save_plan(request: Request):
    clinic = current(request)
    form = await request.form()
    plan = "clinic" if form.get("plan") == "clinic" else "trial"
    db.update_clinic(clinic["id"], {"plan": plan})
    return RedirectResponse("/settings", status_code=303)


@app.post("/clinics")
async def new_clinic(request: Request):
    form = await request.form()
    slug = str(form.get("slug") or "").strip().lower()
    name = str(form.get("name") or "").strip()[:40]
    if not SLUG.fullmatch(slug) or len(name) < 2 or db.clinic_by_slug(slug):
        return RedirectResponse("/settings", status_code=303)
    clinic = db.create_clinic(slug, name)
    response = RedirectResponse("/studio", status_code=303)
    response.set_cookie("studio_clinic", clinic["slug"], httponly=True, samesite="lax", max_age=60 * 60 * 24 * 365)
    return response


_PHOTO = re.compile(r"\d{2}\.(jpg|jpeg|png|webp)")
_PHOTO_TYPE = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


@app.get("/media/photo/{content_id}/{name}")
def photo_media(request: Request, content_id: int, name: str):
    _clinic, _item = visible(request, content_id)
    if not _PHOTO.fullmatch(name):
        raise HTTPException(status_code=404)
    path = ROOT / "data" / "photos" / str(content_id) / name
    if not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path, media_type=_PHOTO_TYPE[path.suffix.lower().lstrip(".")])


@app.get("/media/panel/{content_id}/{index}")
def panel_media(request: Request, content_id: int, index: int):
    _clinic, _item = visible(request, content_id)
    if index not in range(4):
        raise HTTPException(status_code=404)
    path = art.media_file(content_id, index)
    if not path.is_file():
        raise HTTPException(status_code=404)
    media = "image/png" if path.suffix == ".png" else "image/svg+xml"
    return FileResponse(path, media_type=media)


@app.get("/media/logo/{slug}")
def logo(slug: str):
    clinic = db.clinic_by_slug(slug)
    if clinic is None or not clinic["logo_path"]:
        raise HTTPException(status_code=404)
    path = Path(clinic["logo_path"])
    if not path.is_file():
        raise HTTPException(status_code=404)
    media = "image/svg+xml" if path.suffix == ".svg" else "image/png"
    return FileResponse(path, media_type=media)
