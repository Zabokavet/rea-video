"""Lip synchronisation through the sync.so API (Sync Labs).

Flow: POST /v2/generate (multipart: video file, audio file, model, options) -> poll GET /v2/generate/{id}
until COMPLETED -> download outputUrl. Direct uploads are limited to 20 MB per file.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

import requests

from ..config import Settings
from .base import NotConfigured, ProviderError, request

API = "https://api.sync.so/v2"
MAX_UPLOAD = 20 * 1024 * 1024
SYNC_MODES = ["cut_off", "loop", "bounce", "silence", "remap"]
MODELS = ["lipsync-2", "lipsync-2-pro"]
_DONE = {"COMPLETED"}
_FAILED = {"FAILED", "REJECTED", "CANCELED", "CANCELLED", "TIMED_OUT"}
_NOOP = {"NO_OP"}  # finished without lip-syncing anything (e.g. no face found)


def _headers(settings: Settings) -> dict:
    if not settings.sync_api_key:
        raise NotConfigured("Lip sync is not configured: set SYNC_API_KEY on the server.")
    return {"x-api-key": settings.sync_api_key}


def lipsync(settings: Settings, video: Path, audio: Path, out: Path, *, model: str | None = None,
            sync_mode: str = "cut_off", progress: Callable[[str], None] | None = None,
            timeout_s: float = 1800, poll_s: float = 10.0) -> dict:
    headers = _headers(settings)
    for p in (video, audio):
        if p.stat().st_size > MAX_UPLOAD:
            raise ProviderError(f"{p.name} is larger than the 20 MB lip-sync upload limit.", provider="sync")
    model = model or settings.sync_model
    options = {"sync_mode": sync_mode if sync_mode in SYNC_MODES else "cut_off"}
    files = {"video": (video.name, video.read_bytes(), "video/mp4"),
             "audio": (audio.name, audio.read_bytes(), "audio/wav")}
    data = {"model": model, "options": json.dumps(options)}
    try:
        resp = request("Sync lip-sync", "POST", f"{API}/generate", headers=headers, timeout=600, retries=0,
                       files=files, data=data)
    except ProviderError as e:
        if e.status not in (404, 405, 415):
            raise
        # some API versions take multipart uploads on a dedicated path
        resp = request("Sync lip-sync", "POST", f"{API}/generate/upload", headers=headers, timeout=600, retries=0,
                       files=files, data=data)
    job = resp.json()
    gen_id = job.get("id")
    if not gen_id:
        raise ProviderError("The lip-sync service did not return a job id.", provider="sync")
    deadline = time.time() + timeout_s
    status = job.get("status", "PENDING")
    while True:
        if status in _DONE:
            break
        if status in _NOOP:
            raise ProviderError("Lip sync found nothing to sync (no clear face/mouth detected in the video).",
                                provider="sync")
        if status in _FAILED:
            raise ProviderError(f"Lip sync {status.lower()}: {job.get('error') or job.get('errorCode') or 'no details'}",
                                provider="sync")
        if time.time() > deadline:
            raise ProviderError("Lip sync timed out; the job may still finish on sync.so.", provider="sync")
        if progress:
            progress(f"sync.so job {gen_id[:8]}… {status.lower()}")
        time.sleep(poll_s)
        job = request("Sync lip-sync", "GET", f"{API}/generate/{gen_id}", headers=headers, timeout=60).json()
        status = job.get("status", status)
    url = job.get("outputUrl") or job.get("output_url")
    if not url:
        raise ProviderError("Lip sync finished but returned no output video.", provider="sync")
    with requests.get(url, stream=True, timeout=300) as r:
        if r.status_code >= 400:
            raise ProviderError(f"Could not download the lip-synced video ({r.status_code}).", provider="sync")
        with open(out, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    return {"id": gen_id, "model": model, "sync_mode": options["sync_mode"]}


def check_key(settings: Settings) -> dict:
    """Cheap authenticated call to validate SYNC_API_KEY without creating a generation."""
    headers = _headers(settings)
    try:
        request("Sync", "GET", f"{API}/generations", headers=headers, timeout=30, retries=0, params={"limit": 1})
        return {"ok": True, "detail": "API key accepted."}
    except ProviderError as e:
        if e.status in (401, 403):
            return {"ok": False, "detail": str(e)}
        return {"ok": None, "detail": "Key could not be checked in advance; it is verified on the first lip-sync job."}
