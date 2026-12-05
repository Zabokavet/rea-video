"""Speech-to-text with language detection.

- OpenAI `whisper-1` (verbose_json): detected language + segment timestamps.
- OpenAI `gpt-4o-transcribe-diarize` (diarized_json): segments with speaker labels; no language field,
  so the translation step reports the source language instead.
- ElevenLabs Scribe (`scribe_v1`): language code + word timestamps + speaker diarization.
"""
from __future__ import annotations

from pathlib import Path

from ..config import Settings
from .base import NotConfigured, ProviderError, request

# Whisper returns language names; Scribe returns ISO 639-3 codes. Normalise both to (code, English name).
_LANG = {
    "english": ("en", "English"), "eng": ("en", "English"), "en": ("en", "English"),
    "french": ("fr", "French"), "fra": ("fr", "French"), "fre": ("fr", "French"), "fr": ("fr", "French"),
    "spanish": ("es", "Spanish"), "spa": ("es", "Spanish"), "es": ("es", "Spanish"),
    "portuguese": ("pt", "Portuguese"), "por": ("pt", "Portuguese"), "pt": ("pt", "Portuguese"),
    "haitian creole": ("ht", "Haitian Creole"), "haitian": ("ht", "Haitian Creole"), "hat": ("ht", "Haitian Creole"),
    "ht": ("ht", "Haitian Creole"),
    "german": ("de", "German"), "deu": ("de", "German"), "ger": ("de", "German"),
    "italian": ("it", "Italian"), "ita": ("it", "Italian"),
    "chinese": ("zh", "Chinese"), "zho": ("zh", "Chinese"), "cmn": ("zh", "Chinese"),
    "japanese": ("ja", "Japanese"), "jpn": ("ja", "Japanese"),
    "korean": ("ko", "Korean"), "kor": ("ko", "Korean"),
    "russian": ("ru", "Russian"), "rus": ("ru", "Russian"),
    "arabic": ("ar", "Arabic"), "ara": ("ar", "Arabic"),
    "hindi": ("hi", "Hindi"), "hin": ("hi", "Hindi"),
    "dutch": ("nl", "Dutch"), "nld": ("nl", "Dutch"),
}


def normalise_language(raw: str | None) -> dict | None:
    if not raw:
        return None
    key = raw.strip().lower()
    code, name = _LANG.get(key, (key[:3], raw.strip().title()))
    return {"code": code, "name": name, "raw": raw}


def _clean(text: str) -> str:
    return " ".join((text or "").split())


def transcribe(settings: Settings, audio: Path) -> dict:
    """-> {"language": {...} | None, "segments": [{start, end, text, speaker}], "provider", "model"}"""
    provider = settings.resolved_stt()
    if provider is None:
        raise NotConfigured("Transcription is not configured: set OPENAI_API_KEY or ELEVENLABS_API_KEY on the server.")
    if provider == "openai":
        return _openai(settings, audio)
    return _scribe(settings, audio)


def _openai(settings: Settings, audio: Path) -> dict:
    model = settings.openai_stt_model
    diarize = "diarize" in model
    data: list[tuple[str, str]] = [("model", model)]
    if diarize:
        data += [("response_format", "diarized_json"), ("chunking_strategy", "auto")]
    elif model.startswith("whisper"):
        data += [("response_format", "verbose_json"), ("timestamp_granularities[]", "segment")]
    else:
        raise ProviderError(f"STT model '{model}' does not return timestamps; use whisper-1 or "
                            "gpt-4o-transcribe-diarize (OPENAI_STT_MODEL).", provider="openai")
    resp = request("OpenAI transcription", "POST", f"{settings.openai_base_url}/audio/transcriptions",
                   headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                   files={"file": (audio.name, audio.read_bytes(), "audio/mpeg")}, data=data, timeout=300)
    body = resp.json()
    segs = []
    for s in body.get("segments") or []:
        text = _clean(s.get("text", ""))
        if not text:
            continue
        segs.append({"start": float(s.get("start", 0)), "end": float(s.get("end", 0)), "text": text,
                     "speaker": str(s.get("speaker") or "A")})
    if not segs and _clean(body.get("text", "")):
        segs = [{"start": 0.0, "end": float(body.get("duration") or 0), "text": _clean(body["text"]), "speaker": "A"}]
    return {"language": normalise_language(body.get("language")), "segments": segs, "provider": "openai",
            "model": model}


def group_words(words: list[dict], *, max_gap: float = 0.6, max_len: float = 12.0) -> list[dict]:
    """Scribe word list -> sentence-ish segments split on speaker change, pauses and sentence ends."""
    segs: list[dict] = []
    cur: dict | None = None
    for w in words:
        if w.get("type") not in (None, "word"):
            if cur is not None and w.get("type") == "spacing":
                cur["text"] += w.get("text", " ")
            continue
        spk = str(w.get("speaker_id") or "speaker_0")
        start, end = float(w.get("start", 0)), float(w.get("end", 0))
        new = (cur is None or spk != cur["speaker"] or start - cur["end"] > max_gap or
               end - cur["start"] > max_len or
               (cur["text"].rstrip().endswith((".", "?", "!")) and end - cur["start"] > 2.0))
        if new:
            if cur is not None:
                segs.append(cur)
            cur = {"start": start, "end": end, "text": w.get("text", ""), "speaker": spk}
        else:
            cur["text"] += w.get("text", "")
            cur["end"] = end
    if cur is not None:
        segs.append(cur)
    for s in segs:
        s["text"] = _clean(s["text"])
    return [s for s in segs if s["text"]]


def _scribe(settings: Settings, audio: Path) -> dict:
    resp = request("ElevenLabs Scribe", "POST", "https://api.elevenlabs.io/v1/speech-to-text",
                   headers={"xi-api-key": settings.elevenlabs_api_key},
                   files={"file": (audio.name, audio.read_bytes(), "audio/mpeg")},
                   data={"model_id": settings.elevenlabs_stt_model, "diarize": "true", "tag_audio_events": "false",
                         "timestamps_granularity": "word"}, timeout=300)
    body = resp.json()
    segs = group_words(body.get("words") or [])
    if not segs and _clean(body.get("text", "")):
        segs = [{"start": 0.0, "end": 0.0, "text": _clean(body["text"]), "speaker": "speaker_0"}]
    lang = normalise_language(body.get("language_code"))
    if lang and body.get("language_probability") is not None:
        lang["confidence"] = round(float(body["language_probability"]), 3)
    return {"language": lang, "segments": segs, "provider": "elevenlabs", "model": settings.elevenlabs_stt_model}
