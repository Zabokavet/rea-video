"""Haitian Creole text-to-speech and voice management.

ElevenLabs is the recommended provider: you can use a native Haitian voice from your library or the
Voice Library, or clone a consenting speaker's voice. OpenAI TTS is offered as a secondary option; its
Haitian accent has not been validated — judge it by ear before using it for anything public.
"""
from __future__ import annotations

from ..config import Settings
from .base import NotConfigured, ProviderError, request

EL = "https://api.elevenlabs.io/v1"

EMOTIONS = ["neutral", "happy", "excited", "sad", "angry", "calm", "serious", "whisper", "curious"]

# Eleven v3 understands bracketed audio tags; older models would read them aloud, so only v3 gets them.
_V3_TAGS = {"happy": "[cheerfully]", "excited": "[excited]", "sad": "[sad]", "angry": "[angry]",
            "calm": "[calm]", "serious": "[serious]", "whisper": "[whispers]", "curious": "[curious]"}

_OPENAI_EMOTION = {"happy": "warm and happy", "excited": "energetic and excited", "sad": "sad and soft",
                   "angry": "firm and angry", "calm": "calm and relaxed", "serious": "serious and steady",
                   "whisper": "whispering", "curious": "curious", "neutral": "natural and conversational"}

STYLES = {  # user-facing speaking styles -> provider parameters
    "natural": {"stability": 0.5, "style": 0.2},
    "expressive": {"stability": 0.0, "style": 0.6},
    "steady": {"stability": 1.0, "style": 0.0},
}

OPENAI_VOICES = ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse"]


def _el_headers(settings: Settings) -> dict:
    if not settings.elevenlabs_api_key:
        raise NotConfigured("ElevenLabs is not configured: set ELEVENLABS_API_KEY on the server.")
    return {"xi-api-key": settings.elevenlabs_api_key}


def synthesize(settings: Settings, provider: str, *, text: str, voice: str, emotion: str = "neutral",
               style: str = "natural", previous_text: str = "", next_text: str = "") -> bytes:
    """Return MP3 bytes for one line of Haitian Creole."""
    text = (text or "").strip()
    if not text:
        raise ProviderError("Nothing to say: the Kreyòl line is empty.")
    if not voice:
        raise ProviderError("Choose a voice for every speaker before generating audio.")
    if provider == "elevenlabs":
        return _elevenlabs(settings, text, voice, emotion, style, previous_text, next_text)
    if provider == "openai":
        return _openai(settings, text, voice, emotion, style)
    raise NotConfigured(f"Voice provider '{provider}' is not configured on the server.")


def _elevenlabs(settings: Settings, text: str, voice: str, emotion: str, style: str, prev: str, nxt: str) -> bytes:
    model = settings.elevenlabs_tts_model
    params = STYLES.get(style, STYLES["natural"])
    is_v3 = model.startswith("eleven_v3")
    if is_v3:
        tag = _V3_TAGS.get(emotion)
        if tag:
            text = f"{tag} {text}"
        # v3 accepts only 0.0 (creative), 0.5 (natural), 1.0 (robust) for stability
        settings_body = {"stability": params["stability"]}
    else:
        settings_body = {"stability": max(0.25, params["stability"] * 0.7), "similarity_boost": 0.8,
                         "style": params["style"], "use_speaker_boost": True}
    body: dict = {"text": text, "model_id": model, "voice_settings": settings_body}
    if settings.elevenlabs_language_code:
        body["language_code"] = settings.elevenlabs_language_code
    if not is_v3:  # request stitching: neighbouring lines keep intonation continuous
        if prev:
            body["previous_text"] = prev[-300:]
        if nxt:
            body["next_text"] = nxt[:300]
    try:
        resp = request("ElevenLabs TTS", "POST", f"{EL}/text-to-speech/{voice}",
                       params={"output_format": "mp3_44100_128"}, headers=_el_headers(settings), json=body, timeout=120)
    except ProviderError as e:
        optional = [k for k in ("previous_text", "next_text", "language_code") if k in body]
        if e.status not in (400, 422) or not (optional or is_v3):
            raise
        # an optional field this model/plan rejects: retry with the plain request
        for k in optional:
            body.pop(k)
        if is_v3:
            body["voice_settings"] = {"stability": 0.5}
        resp = request("ElevenLabs TTS", "POST", f"{EL}/text-to-speech/{voice}",
                       params={"output_format": "mp3_44100_128"}, headers=_el_headers(settings), json=body, timeout=120)
    if not resp.content or len(resp.content) < 200:
        raise ProviderError("ElevenLabs returned empty audio for this line.", provider="elevenlabs")
    return resp.content


def _openai(settings: Settings, text: str, voice: str, emotion: str, style: str) -> bytes:
    if not settings.openai_api_key:
        raise NotConfigured("OpenAI TTS is not configured: set OPENAI_API_KEY on the server.")
    from .openai_models import tts_model

    model = tts_model(settings)
    body: dict = {"model": model, "voice": voice, "input": text, "response_format": "mp3"}
    if not model.startswith("tts-1"):  # gpt-*-tts models take delivery instructions
        pace = {"expressive": "lively, with natural variation", "steady": "even and clear"}.get(style, "natural")
        body["instructions"] = (
            "Speak in Haitian Creole (Kreyòl Ayisyen) like a native speaker from Haiti, with authentic Haitian "
            "pronunciation, rhythm and intonation — not a French or American accent. Use natural pauses and "
            f"breathing. Tone: {_OPENAI_EMOTION.get(emotion, 'natural')}. Delivery: {pace}.")
    resp = request("OpenAI TTS", "POST", f"{settings.openai_base_url}/audio/speech",
                   headers={"Authorization": f"Bearer {settings.openai_api_key}"}, json=body, timeout=120)
    return resp.content


def list_voices(settings: Settings, provider: str) -> list[dict]:
    if provider == "openai":
        if not settings.openai_api_key:
            raise NotConfigured("OpenAI is not configured.")
        return [{"id": v, "name": v.title(), "category": "openai", "labels": {}, "preview_url": None}
                for v in OPENAI_VOICES]
    resp = request("ElevenLabs voices", "GET", f"{EL}/voices", headers=_el_headers(settings), timeout=60)
    out = []
    for v in resp.json().get("voices") or []:
        labels = v.get("labels") or {}
        out.append({"id": v.get("voice_id"), "name": v.get("name"), "category": v.get("category"),
                    "labels": labels, "preview_url": v.get("preview_url"),
                    "haitian": _looks_haitian(v.get("name"), labels, v.get("description"))})
    out.sort(key=lambda x: (not x["haitian"], x["category"] != "cloned", (x["name"] or "").lower()))
    return out


def _looks_haitian(*fields) -> bool:
    blob = " ".join(str(f) for f in fields if f).lower()
    return any(k in blob for k in ("haiti", "haitian", "kreyòl", "kreyol", "creole"))


def search_library(settings: Settings, query: str = "haitian", gender: str = "") -> list[dict]:
    """Search the ElevenLabs Voice Library (community voices) for Haitian voices."""
    params = {"page_size": 30, "search": query or "haitian"}
    if gender in ("male", "female"):
        params["gender"] = gender
    resp = request("ElevenLabs Voice Library", "GET", f"{EL}/shared-voices", headers=_el_headers(settings),
                   params=params, timeout=60)
    out = []
    for v in resp.json().get("voices") or []:
        out.append({"id": v.get("voice_id"), "owner_id": v.get("public_owner_id"), "name": v.get("name"),
                    "gender": v.get("gender"), "accent": v.get("accent"), "language": v.get("language"),
                    "description": (v.get("description") or "")[:200], "preview_url": v.get("preview_url")})
    return out


def add_library_voice(settings: Settings, owner_id: str, voice_id: str, name: str) -> str:
    resp = request("ElevenLabs Voice Library", "POST", f"{EL}/voices/add/{owner_id}/{voice_id}",
                   headers=_el_headers(settings), json={"new_name": name[:80] or "Haitian voice"}, timeout=60)
    return resp.json().get("voice_id") or voice_id


def clone_voice(settings: Settings, *, name: str, files: list[tuple[str, bytes, str]], description: str) -> dict:
    """Instant voice clone. Only called after the user attests they have the speaker's consent."""
    data = [("name", name[:80]), ("description", description[:500]), ("remove_background_noise", "true")]
    resp = request("ElevenLabs voice cloning", "POST", f"{EL}/voices/add", headers=_el_headers(settings),
                   files=[("files", f) for f in files], data=data, timeout=180, retries=0)
    body = resp.json()
    return {"voice_id": body.get("voice_id"), "requires_verification": bool(body.get("requires_verification"))}


def delete_voice(settings: Settings, voice_id: str) -> None:
    request("ElevenLabs voices", "DELETE", f"{EL}/voices/{voice_id}", headers=_el_headers(settings), timeout=60)
