"""'Test API keys' — cheap, read-only calls that confirm each configured service works before a real job."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import media
from .config import Settings
from .providers import ProviderError
from .providers import lipsync as lipsync_p
from .providers import openai_models
from .providers.base import request


def _openai(s: Settings) -> dict:
    if not s.openai_api_key:
        return {"ok": False, "configured": False, "detail": "OPENAI_API_KEY not set."}
    try:
        ids = openai_models.available(s, refresh=True)
    except ProviderError as e:
        return {"ok": False, "configured": True, "detail": str(e)}
    models = {"transcription": openai_models.stt_model(s), "translation": openai_models.translate_model(s),
              "tts": openai_models.tts_model(s)}
    missing = [f"{k}: {v}" for k, v in models.items() if ids and v not in ids]
    detail = "Key accepted. Using " + ", ".join(f"{k} → {v}" for k, v in models.items()) + "."
    if missing:
        detail += " Not listed on this account: " + "; ".join(missing) + "."
    return {"ok": not missing, "configured": True, "detail": detail, "models": models}


def _elevenlabs(s: Settings) -> dict:
    if not s.elevenlabs_api_key:
        return {"ok": False, "configured": False, "detail": "ELEVENLABS_API_KEY not set."}
    h = {"xi-api-key": s.elevenlabs_api_key}
    try:
        voices = request("ElevenLabs", "GET", "https://api.elevenlabs.io/v1/voices", headers=h, timeout=30,
                         retries=0).json().get("voices") or []
    except ProviderError as e:
        return {"ok": False, "configured": True, "detail": str(e)}
    detail = f"Key accepted. {len(voices)} voices in your library. TTS model {s.elevenlabs_tts_model}, STT {s.elevenlabs_stt_model}."
    try:
        sub = request("ElevenLabs", "GET", "https://api.elevenlabs.io/v1/user/subscription", headers=h, timeout=30,
                      retries=0).json()
        used, limit = sub.get("character_count"), sub.get("character_limit")
        if limit:
            detail += f" Plan: {sub.get('tier', '?')}, {used:,}/{limit:,} characters used."
            if sub.get("can_use_instant_voice_cloning") is False:
                detail += " Voice cloning is not included in this plan."
    except ProviderError:
        pass  # keys restricted to TTS may not read the subscription; not an error
    return {"ok": True, "configured": True, "detail": detail}


def _sync(s: Settings) -> dict:
    if not s.sync_api_key:
        return {"ok": False, "configured": False, "detail": "SYNC_API_KEY not set."}
    r = lipsync_p.check_key(s)
    return {"ok": r["ok"], "configured": True, "detail": r["detail"]}


def _local(s: Settings) -> dict:
    ok = media.ffmpeg_available()
    detail = "FFmpeg found." if ok else "FFmpeg is missing on the server."
    if s.separation != "off":
        try:
            from rea_video.stems import MODEL_NAME, models_dir
            have = (models_dir() / MODEL_NAME).is_file()
            detail += " Separation model " + ("downloaded." if have else "will download (~67 MB) on first use.")
        except ImportError:
            ok = False
            detail += " rea_video package missing: separation unavailable."
    return {"ok": ok, "configured": True, "detail": detail}


def run(s: Settings) -> dict:
    checks = {"openai": _openai, "elevenlabs": _elevenlabs, "sync": _sync, "local": _local}
    with ThreadPoolExecutor(4) as ex:
        futs = {k: ex.submit(fn, s) for k, fn in checks.items()}
        return {k: f.result() for k, f in futs.items()}
