"""Speech-to-text with language detection.

- ElevenLabs Scribe (`scribe_v2`, preferred): language code + word timestamps + speaker diarization.
- OpenAI `whisper-1` (verbose_json): detected language + segment timestamps (OpenAI retires it on 2027-02-26).
- OpenAI `gpt-4o-transcribe-diarize` (diarized_json): segments with speaker labels.
- Any other OpenAI transcription model (e.g. `gpt-transcribe`): text only, so speech regions are found locally
  and transcribed one by one. Models without a language field leave detection to the translation step.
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


def transcribe(settings: Settings, audio: Path, vad_source: Path | None = None) -> dict:
    """-> {"language": {...} | None, "segments": [{start, end, text, speaker}], "provider", "model", "notes"}

    `audio` is a small MP3 of the (separated) dialogue; `vad_source` the matching WAV, used to timestamp
    models that only return text. In auto mode ElevenLabs Scribe is tried first (timestamps + speakers +
    language), then OpenAI; if the first provider fails the next one is tried."""
    if settings.stt_provider in ("openai", "elevenlabs"):
        order = [settings.stt_provider]
    else:
        order = ["elevenlabs", "openai"]
    order = [p for p in order if (settings.elevenlabs_api_key if p == "elevenlabs" else settings.openai_api_key)]
    if not order:
        raise NotConfigured("Transcription is not configured: set ELEVENLABS_API_KEY or OPENAI_API_KEY on the server.")
    errors: list[str] = []
    for prov in order:
        try:
            res = _scribe(settings, audio) if prov == "elevenlabs" else _openai(settings, audio, vad_source)
            if errors:
                res.setdefault("notes", []).append("Fell back after: " + " | ".join(errors))
            return res
        except NotConfigured:
            raise
        except ProviderError as e:
            errors.append(str(e))
    raise ProviderError("Transcription failed: " + " | ".join(errors))


def _post_openai(settings: Settings, audio_name: str, audio_bytes: bytes, data: list[tuple[str, str]]) -> dict:
    resp = request("OpenAI transcription", "POST", f"{settings.openai_base_url}/audio/transcriptions",
                   headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                   files={"file": (audio_name, audio_bytes, "audio/mpeg")}, data=data, timeout=300)
    return resp.json()


def _openai(settings: Settings, audio: Path, vad_source: Path | None) -> dict:
    from .openai_models import stt_model

    model = stt_model(settings)
    if model.startswith("whisper"):
        try:
            return _openai_whisper(settings, audio, model)
        except ProviderError as e:  # e.g. whisper-1 retired: continue with a text-only model + VAD timestamps
            if e.status not in (400, 404) or vad_source is None:
                raise
            model = "gpt-transcribe"
    if "diarize" in model:
        body = _post_openai(settings, audio.name, audio.read_bytes(),
                            [("model", model), ("response_format", "diarized_json"), ("chunking_strategy", "auto")])
        segs = [{"start": float(s.get("start", 0)), "end": float(s.get("end", 0)), "text": _clean(s.get("text", "")),
                 "speaker": str(s.get("speaker") or "A")} for s in body.get("segments") or []]
        return {"language": None, "segments": [s for s in segs if s["text"]], "provider": "openai", "model": model}
    if vad_source is None:
        raise ProviderError(f"STT model '{model}' returns no timestamps and no audio was given to time it.",
                            provider="openai")
    return _openai_by_regions(settings, model, vad_source)


def _openai_whisper(settings: Settings, audio: Path, model: str) -> dict:
    body = _post_openai(settings, audio.name, audio.read_bytes(),
                        [("model", model), ("response_format", "verbose_json"), ("timestamp_granularities[]", "segment")])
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


def _openai_by_regions(settings: Settings, model: str, vad_source: Path) -> dict:
    """Text-only transcription models: find speech regions locally, transcribe each one."""
    import tempfile

    from .. import media

    regions = media.speech_regions(media.load(vad_source))
    segs = []
    with tempfile.TemporaryDirectory() as td:
        for i, (a, b) in enumerate(regions):
            clip = Path(td) / f"r{i}.mp3"
            media.cut_mp3(vad_source, clip, a, b)
            body = _post_openai(settings, clip.name, clip.read_bytes(), [("model", model), ("response_format", "json")])
            text = _clean(body.get("text", ""))
            if text:
                segs.append({"start": a, "end": b, "text": text, "speaker": "A"})
    return {"language": None, "segments": segs, "provider": "openai", "model": model,
            "notes": ["Timestamps from local voice-activity detection."]}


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
