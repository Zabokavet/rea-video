"""Pick OpenAI models the account can actually use.

Model names change (whisper-1 and the gpt-4o transcribe models are scheduled for shutdown on 2027-02-26), so the
configured model is checked against GET /v1/models and, if it is gone, the best available replacement is used.
"""
from __future__ import annotations

import re
import threading
import time

from ..config import Settings
from .base import ProviderError, request

_cache: dict[str, tuple[float, set[str]]] = {}
_lock = threading.Lock()
TTL = 3600

# preference order, most preferred first
TRANSLATE_PREFS = [r"^gpt-5(\.\d+)?$", r"^gpt-5(\.\d+)?-chat", r"^gpt-4\.1$", r"^gpt-4o$", r"^gpt-5(\.\d+)?-mini$",
                   r"^gpt-4\.1-mini$", r"^gpt-4o-mini$"]
STT_PREFS = [r"^whisper-1$", r"^gpt-transcribe$", r"^gpt-4o-transcribe$", r"^gpt-4o-mini-transcribe$", r"transcribe"]
TTS_PREFS = [r"^gpt-4o-mini-tts$", r"-tts$", r"^tts-1-hd$", r"^tts-1$"]


def available(settings: Settings, *, refresh: bool = False) -> set[str]:
    key = settings.openai_base_url + settings.openai_api_key[-6:]
    with _lock:
        hit = _cache.get(key)
        if hit and not refresh and time.time() - hit[0] < TTL:
            return hit[1]
    resp = request("OpenAI models", "GET", f"{settings.openai_base_url}/models",
                   headers={"Authorization": f"Bearer {settings.openai_api_key}"}, timeout=30, retries=1)
    ids = {m.get("id") for m in resp.json().get("data") or [] if m.get("id")}
    with _lock:
        _cache[key] = (time.time(), ids)
    return ids


def resolve(settings: Settings, configured: str, prefs: list[str], *, exclude: str = "") -> str:
    """Return `configured` if the account has it, else the best match from `prefs`. If the model list
    can't be read (e.g. a proxy without /models), trust the configured name."""
    try:
        ids = available(settings)
    except ProviderError as e:
        if e.status == 401:
            raise
        return configured
    if not ids or configured in ids:
        return configured
    for pat in prefs:
        cands = sorted((i for i in ids if re.search(pat, i) and not (exclude and re.search(exclude, i))), reverse=True)
        if cands:
            return cands[0]
    return configured


def translate_model(settings: Settings) -> str:
    return resolve(settings, settings.openai_translate_model, TRANSLATE_PREFS,
                   exclude=r"audio|realtime|search|transcribe|tts|image|codex|nano|instruct|\d{4}-\d{2}-\d{2}")


def stt_model(settings: Settings) -> str:
    return resolve(settings, settings.openai_stt_model, STT_PREFS, exclude=r"realtime|live|diarize|\d{4}-\d{2}-\d{2}")


def tts_model(settings: Settings) -> str:
    return resolve(settings, settings.openai_tts_model, TTS_PREFS, exclude=r"realtime|\d{4}-\d{2}-\d{2}")
