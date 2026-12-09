"""Cloudflare Access JWT. The waiting room does not use this."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.request

_CACHE: dict = {"at": 0.0, "keys": {}}


def enabled() -> bool:
    return bool(os.getenv("CF_ACCESS_AUD", "").strip())


def email_from(request) -> str:
    if not enabled():
        return ""
    token = request.headers.get("x-mediedu-access-jwt") or request.headers.get("cf-access-jwt-assertion") or ""
    if token.count(".") != 2:
        return ""
    try:
        return _email(token)
    except Exception:
        return ""


def _email(token: str) -> str:
    header_b, payload_b, sig_b = token.split(".")
    header = json.loads(_b64(header_b))
    if header.get("alg") != "RS256":
        return ""
    payload = json.loads(_b64(payload_b))
    if int(payload.get("exp") or 0) < time.time():
        return ""
    wanted = os.environ["CF_ACCESS_AUD"].strip()
    aud = payload.get("aud")
    auds = aud if isinstance(aud, list) else [aud]
    if wanted not in auds:
        return ""
    team = os.getenv("CF_ACCESS_TEAM", "mute-art-6b0f.cloudflareaccess.com").strip().rstrip("/")
    issuer = str(payload.get("iss") or "")
    if issuer != "https://" + team:
        return ""
    pem = _certs().get(str(header.get("kid") or ""))
    if not pem:
        return ""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.x509 import load_pem_x509_certificate

    cert = load_pem_x509_certificate(pem.encode())
    cert.public_key().verify(
        _b64(sig_b),
        f"{header_b}.{payload_b}".encode(),
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    return str(payload.get("email") or "").strip().lower()


def _certs() -> dict[str, str]:
    now = time.time()
    if _CACHE["keys"] and now - float(_CACHE["at"]) < 3600:
        return _CACHE["keys"]
    team = os.getenv("CF_ACCESS_TEAM", "mute-art-6b0f.cloudflareaccess.com").strip().rstrip("/")
    request = urllib.request.Request("https://" + team + "/cdn-cgi/access/certs")
    with urllib.request.urlopen(request, timeout=10) as response:
        body = json.loads(response.read().decode())
    keys = {}
    for item in body.get("keys") or body.get("public_certs") or []:
        kid = str(item.get("kid") or "")
        pem = str(item.get("cert") or item.get("public_cert") or "")
        if kid and pem:
            keys[kid] = pem
    _CACHE["at"] = now
    _CACHE["keys"] = keys
    return keys


def _b64(segment: str) -> bytes:
    return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
