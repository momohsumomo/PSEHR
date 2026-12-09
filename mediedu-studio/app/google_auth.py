"""Google sign-in for the studio. The waiting room stays open."""

from __future__ import annotations

import json
import os
import secrets
import urllib.parse
import urllib.request
from hmac import compare_digest

from fastapi import Request
from fastapi.responses import RedirectResponse

STATE_COOKIE = "studio_oauth_state"
DEFAULT_ALLOWED = "wmhsu82@gmail.com,ry820117@gmail.com,hsu.minglong55@gmail.com"


def enabled() -> bool:
    return bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))


def allowed_emails() -> set[str]:
    raw = os.getenv("ALLOWED_GOOGLE_EMAILS", DEFAULT_ALLOWED)
    return {part.strip().lower() for part in raw.split(",") if part.strip()}


def allowed(email: str) -> bool:
    return email.strip().lower() in allowed_emails()


def public_base(request: Request) -> str:
    configured = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if configured:
        return configured
    return str(request.base_url).rstrip("/")


def begin(request: Request) -> RedirectResponse:
    state = secrets.token_urlsafe(24)
    redirect_uri = public_base(request) + "/auth/google/callback"
    query = urllib.parse.urlencode(
        {
            "client_id": os.environ["GOOGLE_CLIENT_ID"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
            "access_type": "online",
        }
    )
    response = RedirectResponse("https://accounts.google.com/o/oauth2/v2/auth?" + query, status_code=302)
    response.set_cookie(STATE_COOKIE, state, httponly=True, samesite="lax", max_age=600, path="/", secure=_secure())
    return response


def finish(request: Request, code: str, state: str) -> dict:
    expected = request.cookies.get(STATE_COOKIE, "")
    if not state or not expected or not compare_digest(state, expected):
        return {"ok": False, "error": "\u767b\u5165\u72c0\u614b\u5c0d\u4e0d\u4e0a\uff0c\u8acb\u518d\u6309\u4e00\u6b21\u3002"}
    redirect_uri = public_base(request) + "/auth/google/callback"
    token = _post(
        "https://oauth2.googleapis.com/token",
        {
            "code": code,
            "client_id": os.environ["GOOGLE_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
    )
    access = str(token.get("access_token") or "")
    if not access:
        return {"ok": False, "error": "Google \u6c92\u6709\u6838\u767c\u767b\u5165\u6191\u8b49\u3002"}
    info = _get("https://www.googleapis.com/oauth2/v3/userinfo", {"Authorization": "Bearer " + access})
    if str(info.get("email_verified", "")).lower() in {"false", "0"}:
        return {"ok": False, "error": "\u9019\u500b Google \u5e33\u865f\u7684\u4fe1\u7bb1\u9084\u6c92\u9a57\u8b49\u3002"}
    email = str(info.get("email") or "").strip().lower()
    if not email:
        return {"ok": False, "error": "Google \u6c92\u6709\u63d0\u4f9b\u4fe1\u7bb1\u3002"}
    if not allowed(email):
        return {"ok": False, "error": "\u9019\u500b\u5e33\u865f\u9084\u6c92\u6709\u958b\u653e\u3002"}
    return {"ok": True, "email": email}


def _secure() -> bool:
    return os.getenv("PUBLIC_BASE_URL", "").startswith("https://")


def _post(url: str, form: dict) -> dict:
    data = urllib.parse.urlencode(form).encode()
    request = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode())
    except Exception:
        return {}


def _get(url: str, headers: dict) -> dict:
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode())
    except Exception:
        return {}
