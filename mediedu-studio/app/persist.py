"""Keep the studio database when the service restarts. Local runs skip this."""

from __future__ import annotations

import json
import os
import urllib.request

def _db_path():
    from app.db import DB_PATH
    return DB_PATH


def pull() -> None:
    token = _token()
    bucket = os.getenv("STUDIO_GCS_BUCKET", "").strip()
    if not token or not bucket:
        return
    url = f"https://storage.googleapis.com/storage/v1/b/{bucket}/o/studio.db?alt=media"
    request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()
    except Exception:
        return
    if len(payload) < 100:
        return
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def push() -> None:
    token = _token()
    bucket = os.getenv("STUDIO_GCS_BUCKET", "").strip()
    path = _db_path()
    if not token or not bucket or not path.is_file():
        return
    url = (
        "https://storage.googleapis.com/upload/storage/v1/b/"
        + bucket
        + "/o?uploadType=media&name=studio.db"
    )
    request = urllib.request.Request(
        url,
        data=path.read_bytes(),
        method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/octet-stream"},
    )
    try:
        urllib.request.urlopen(request, timeout=30).close()
    except Exception:
        return


def _token() -> str:
    request = urllib.request.Request(
        "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
        headers={"Metadata-Flavor": "Google"},
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            return str(json.loads(response.read().decode()).get("access_token") or "")
    except Exception:
        return ""
