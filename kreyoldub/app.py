"""KreyòlDub web server (FastAPI). Run with:  python -m kreyoldub  (see kreyoldub/README.md)."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from . import __version__, media
from .config import Settings
from .jobs import EMOTIONS, STAGES, STYLES, JobError, JobStore
from .providers import NotConfigured, ProviderError
from .providers import lipsync as lipsync_p
from .providers import tts as tts_p

STATIC = Path(__file__).parent / "static"
COOKIE = "kd_session"
SESSION_TTL = 7 * 24 * 3600
LOG = logging.getLogger("kreyoldub")


def create_app(settings: Settings | None = None) -> FastAPI:
    s = settings or Settings.from_env()
    store = JobStore(s)
    try:
        import os
        purged = store.purge_older_than(float(os.getenv("KREYOLDUB_RETENTION_HOURS", "168")))
        if purged:
            LOG.info("deleted %d jobs past the retention period", purged)
    except ValueError:
        pass
    app = FastAPI(title="KreyòlDub", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings, app.state.store = s, store

    # ---------- auth ----------
    def sign(exp: int) -> str:
        mac = hmac.new(s.session_secret.encode(), f"kd:{exp}".encode(), hashlib.sha256).hexdigest()
        return f"{exp}.{mac}"

    def authed(request: Request) -> bool:
        if not s.app_password:
            return True
        tok = request.cookies.get(COOKIE, "")
        try:
            exp_s, _mac = tok.split(".", 1)
            exp = int(exp_s)
        except ValueError:
            return False
        return exp > time.time() and hmac.compare_digest(tok, sign(exp))

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        public = path in ("/login", "/api/login", "/favicon.svg", "/static/app.css", "/static/login.js", "/healthz")
        if not public and not authed(request):
            if path.startswith("/api/"):
                return JSONResponse({"error": "Please sign in."}, status_code=401)
            return FileResponse(STATIC / "login.html", headers={"Cache-Control": "no-store"})
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; media-src 'self' blob: https:; style-src 'self'; "
            "script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if path.startswith("/api/"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    @app.exception_handler(JobError)
    async def job_error(_req, e: JobError):
        return JSONResponse({"error": str(e)}, status_code=e.status)

    @app.exception_handler(NotConfigured)
    async def not_configured(_req, e: NotConfigured):
        return JSONResponse({"error": str(e), "not_configured": True}, status_code=412)

    @app.exception_handler(ProviderError)
    async def provider_error(_req, e: ProviderError):
        return JSONResponse({"error": str(e)}, status_code=502)

    @app.exception_handler(media.MediaError)
    async def media_error(_req, e: media.MediaError):
        return JSONResponse({"error": f"Media processing failed: {e}"}, status_code=422)

    @app.post("/api/login")
    async def login(request: Request):
        try:
            body = await request.json()
        except (ValueError, json.JSONDecodeError):
            body = {}
        pw = str(body.get("password", ""))
        if not s.app_password or not hmac.compare_digest(pw.encode(), s.app_password.encode()):
            await asyncio.sleep(1.0)  # slow down guessing
            return JSONResponse({"error": "Wrong password."}, status_code=401)
        resp = JSONResponse({"ok": True})
        resp.set_cookie(COOKIE, sign(int(time.time()) + SESSION_TTL), max_age=SESSION_TTL, httponly=True,
                        samesite="strict", secure=request.url.scheme == "https", path="/")
        return resp

    @app.post("/api/logout")
    async def logout():
        resp = JSONResponse({"ok": True})
        resp.delete_cookie(COOKIE, path="/")
        return resp

    # ---------- pages ----------
    @app.get("/")
    async def index():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})

    @app.get("/login")
    async def login_page():
        return FileResponse(STATIC / "login.html", headers={"Cache-Control": "no-store"})

    @app.get("/static/{name}")
    async def static(name: str):
        p = STATIC / name
        if "/" in name or name.startswith(".") or not p.is_file() or p.suffix not in (".js", ".css", ".svg"):
            return JSONResponse({"error": "Not found."}, status_code=404)
        return FileResponse(p, headers={"Cache-Control": "no-cache"})

    @app.get("/favicon.svg")
    async def favicon():
        return FileResponse(STATIC / "favicon.svg")

    @app.get("/healthz")
    async def healthz():
        return {"ok": True}

    # ---------- api ----------
    @app.get("/api/status")
    async def status():
        st = s.public_status()
        st["version"] = __version__
        st["ffmpeg"] = media.ffmpeg_available()
        st["stages"] = [{"key": k, "label": label, "step": step} for k, label, step in STAGES]
        st["emotions"], st["styles"] = EMOTIONS, STYLES
        st["lipsync_options"] = {"models": lipsync_p.MODELS, "sync_modes": lipsync_p.SYNC_MODES}
        return st

    @app.get("/api/diagnostics")
    async def diagnostics():
        from .diagnostics import run
        return await run_in_threadpool(run, s)

    @app.get("/api/jobs")
    async def list_jobs():
        return {"jobs": store.list()}

    @app.post("/api/jobs")
    async def upload(file: UploadFile = File(...)):
        limit = s.max_upload_mb * 1024 * 1024

        def write(dst: Path) -> int:
            n = 0
            with open(dst, "wb") as fh:
                while True:
                    chunk = file.file.read(1 << 20)
                    if not chunk:
                        break
                    n += len(chunk)
                    if n > limit:
                        raise JobError(f"File is larger than {s.max_upload_mb} MB.", 413)
                    fh.write(chunk)
            if n == 0:
                raise JobError("The uploaded file is empty.")
            return n
        job = await run_in_threadpool(store.create, file.filename or "", write)
        return job

    @app.get("/api/jobs/{job_id}")
    async def get_job(job_id: str):
        return store.load(job_id)

    @app.delete("/api/jobs/{job_id}")
    async def delete_job(job_id: str):
        store.delete(job_id)
        return {"ok": True}

    @app.post("/api/jobs/{job_id}/analyze")
    async def analyze(job_id: str, request: Request):
        body = await _json(request)
        return store.start_analyze(job_id, str(body.get("context", "")))

    @app.post("/api/jobs/{job_id}/translate")
    async def retranslate(job_id: str, request: Request):
        body = await _json(request)
        job = store.load(job_id)
        if not job["segments"]:
            raise JobError("There is no transcript to translate.")
        if not s.openai_api_key:
            raise NotConfigured("Translation is not configured: set OPENAI_API_KEY on the server.")
        return store.start_translate(job_id, body.get("context"))

    @app.put("/api/jobs/{job_id}/segments")
    async def save_segments(job_id: str, request: Request):
        body = await _json(request)
        if not isinstance(body.get("segments"), list):
            raise JobError("segments must be a list.")
        job = store.load(job_id)
        if job["status"] in ("analyzing", "rendering"):
            raise JobError("Wait for processing to finish before editing.", 409)
        return store.save_edits(job_id, body["segments"], body.get("speakers"))

    @app.post("/api/jobs/{job_id}/preview-line")
    async def preview_line(job_id: str, request: Request):
        b = await _json(request)
        return await run_in_threadpool(
            store.preview_line, job_id, segment_id=int(b.get("segment_id") or 0), text=str(b.get("text", ""))[:2000],
            voice=str(b.get("voice", ""))[:100], provider=str(b.get("provider", "")), emotion=str(b.get("emotion", "")),
            style=str(b.get("style", "")))

    @app.post("/api/jobs/{job_id}/render")
    async def render(job_id: str, request: Request):
        return store.start_render(job_id, await _json(request))

    @app.get("/api/jobs/{job_id}/files/{name:path}")
    async def job_file(job_id: str, name: str, download: int = 0):
        p = store.file(job_id, name)
        headers = {"Cache-Control": "private, no-store"}
        if download:
            job = store.load(job_id)
            stem = Path(job["filename"]).stem.encode("ascii", "ignore").decode() or "video"
            stem = "".join(c for c in stem if c.isalnum() or c in "-_ ")[:60] or "video"
            return FileResponse(p, headers=headers, filename=f"{stem}-kreyol{p.suffix}")
        return FileResponse(p, headers=headers)

    # ---------- voices ----------
    @app.get("/api/voices")
    async def voices(provider: str = ""):
        provider = provider or s.default_tts() or ""
        if provider not in s.available_tts():
            raise NotConfigured("Voice generation is not configured: set ELEVENLABS_API_KEY (recommended) or "
                                "OPENAI_API_KEY on the server.")
        return {"provider": provider, "voices": await run_in_threadpool(tts_p.list_voices, s, provider)}

    @app.get("/api/voices/library")
    async def library(q: str = "haitian", gender: str = ""):
        return {"voices": await run_in_threadpool(tts_p.search_library, s, q[:80], gender)}

    @app.post("/api/voices/library/add")
    async def library_add(request: Request):
        b = await _json(request)
        owner, vid = str(b.get("owner_id", "")), str(b.get("voice_id", ""))
        if not owner.isalnum() or not vid.isalnum():
            raise JobError("Invalid voice.")
        new_id = await run_in_threadpool(tts_p.add_library_voice, s, owner, vid, str(b.get("name", ""))[:80])
        return {"voice_id": new_id}

    @app.post("/api/voices/clone")
    async def clone(name: str = Form(...), consent: str = Form(""), speaker_name: str = Form(""),
                    files: list[UploadFile] = File(...)):
        if consent != "yes" or not speaker_name.strip():
            raise JobError("Voice cloning needs the speaker's name and your confirmation that they gave "
                           "permission to clone their voice.")
        if not s.elevenlabs_api_key:
            raise NotConfigured("Voice cloning is not configured: set ELEVENLABS_API_KEY on the server.")
        payload, digests = [], []
        total = 0
        for f in files[:5]:
            data = await f.read()
            total += len(data)
            if total > 50 * 1024 * 1024:
                raise JobError("Voice samples are limited to 50 MB in total.", 413)
            ext = Path(f.filename or "").suffix.lower()
            if ext not in (".mp3", ".wav", ".m4a", ".ogg", ".webm", ".flac", ".aac"):
                raise JobError("Voice samples must be audio files (mp3, wav, m4a, ogg, webm, flac).")
            payload.append((Path(f.filename or "sample").name, data, f.content_type or "application/octet-stream"))
            digests.append(hashlib.sha256(data).hexdigest())
        if not payload:
            raise JobError("Upload at least one voice sample.")
        res = await run_in_threadpool(tts_p.clone_voice, s, name=name.strip() or speaker_name.strip(), files=payload,
                                      description=f"Haitian Creole voice of {speaker_name.strip()[:80]} "
                                                  "(cloned with consent via KreyòlDub)")
        # consent log: who/when/what (sample hashes only — the audio itself is not kept on this server)
        rec = {"time": time.time(), "voice_id": res["voice_id"], "voice_name": name[:80],
               "speaker_name": speaker_name.strip()[:80], "consent": True, "sample_sha256": digests}
        s.data_dir.mkdir(parents=True, exist_ok=True)
        with open(s.data_dir / "voice_consent_log.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return res

    @app.delete("/api/voices/{voice_id}")
    async def delete_voice(voice_id: str):
        if not voice_id.isalnum():
            raise JobError("Invalid voice.")
        await run_in_threadpool(tts_p.delete_voice, s, voice_id)
        return {"ok": True}

    return app


async def _json(request: Request) -> dict:
    try:
        b = await request.json()
    except (ValueError, json.JSONDecodeError):
        return {}
    return b if isinstance(b, dict) else {}
