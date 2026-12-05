"""Server-side settings. Every secret comes from the environment (or an env file) and never reaches the browser."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path


def load_env_file(path: str | Path | None) -> None:
    """Minimal KEY=VALUE loader so the app runs without python-dotenv. Existing env vars win."""
    if not path:
        return
    p = Path(path).expanduser()
    if not p.is_file():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _float(name: str, default: float) -> float:
    try:
        return float(_env(name) or default)
    except ValueError:
        return default


@dataclass
class Settings:
    data_dir: Path
    app_password: str
    session_secret: str
    max_upload_mb: int
    min_seconds: float
    max_seconds: float
    # OpenAI: transcription (Whisper), translation, optional TTS
    openai_api_key: str
    openai_base_url: str
    openai_stt_model: str
    openai_translate_model: str
    openai_tts_model: str
    # ElevenLabs: Haitian Creole TTS, voice cloning, optional diarized STT (Scribe)
    elevenlabs_api_key: str
    elevenlabs_tts_model: str
    elevenlabs_stt_model: str
    elevenlabs_language_code: str
    # Sync (sync.so): lip sync
    sync_api_key: str
    sync_model: str
    # Pipeline
    stt_provider: str
    tts_provider: str
    max_speedup: float
    separation: str
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = Path(_env("KREYOLDUB_DATA_DIR") or (Path.home() / ".kreyoldub")).expanduser()
        secret = _env("KREYOLDUB_SESSION_SECRET")
        if not secret:
            secret = secrets.token_hex(32)  # sessions reset on restart; fine for a private test server
        return cls(
            data_dir=data_dir,
            app_password=_env("KREYOLDUB_PASSWORD"),
            session_secret=secret,
            max_upload_mb=int(_float("KREYOLDUB_MAX_UPLOAD_MB", 500)),
            min_seconds=_float("KREYOLDUB_MIN_SECONDS", 1),
            max_seconds=_float("KREYOLDUB_MAX_SECONDS", 180),
            openai_api_key=_env("OPENAI_API_KEY"),
            openai_base_url=(_env("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/"),
            openai_stt_model=_env("OPENAI_STT_MODEL") or "whisper-1",
            openai_translate_model=_env("OPENAI_TRANSLATE_MODEL") or "gpt-4.1",
            openai_tts_model=_env("OPENAI_TTS_MODEL") or "gpt-4o-mini-tts",
            elevenlabs_api_key=_env("ELEVENLABS_API_KEY"),
            elevenlabs_tts_model=_env("ELEVENLABS_TTS_MODEL") or "eleven_v3",
            elevenlabs_stt_model=_env("ELEVENLABS_STT_MODEL") or "scribe_v2",
            elevenlabs_language_code=_env("ELEVENLABS_LANGUAGE_CODE"),
            sync_api_key=_env("SYNC_API_KEY"),
            sync_model=_env("SYNC_MODEL") or "lipsync-2",
            stt_provider=(_env("KREYOLDUB_STT_PROVIDER") or "auto").lower(),
            tts_provider=(_env("KREYOLDUB_TTS_PROVIDER") or "auto").lower(),
            max_speedup=max(1.0, min(_float("KREYOLDUB_MAX_SPEEDUP", 1.3), 2.0)),
            separation=(_env("KREYOLDUB_SEPARATION") or "mdx").lower(),
        )

    @property
    def jobs_dir(self) -> Path:
        return self.data_dir / "jobs"

    def resolved_stt(self) -> str | None:
        if self.stt_provider == "openai":
            return "openai" if self.openai_api_key else None
        if self.stt_provider == "elevenlabs":
            return "elevenlabs" if self.elevenlabs_api_key else None
        # auto: Scribe first (timestamps + speakers + language, not affected by the whisper-1 retirement)
        if self.elevenlabs_api_key:
            return "elevenlabs"
        if self.openai_api_key:
            return "openai"
        return None

    def available_tts(self) -> list[str]:
        out = []
        if self.elevenlabs_api_key:
            out.append("elevenlabs")
        if self.openai_api_key:
            out.append("openai")
        return out

    def public_status(self) -> dict:
        """What the UI may know: which features are configured. Never any key material."""
        stt = self.resolved_stt()
        return {
            "auth_enabled": bool(self.app_password),
            "limits": {"max_upload_mb": self.max_upload_mb, "min_seconds": self.min_seconds,
                       "max_seconds": self.max_seconds, "recommended": [15, 60]},
            "features": {
                "transcription": {"configured": stt is not None, "provider": stt,
                                  "model": {"openai": self.openai_stt_model,
                                            "elevenlabs": self.elevenlabs_stt_model}.get(stt or "", None),
                                  "needs": "OPENAI_API_KEY or ELEVENLABS_API_KEY"},
                "translation": {"configured": bool(self.openai_api_key), "provider": "openai",
                                "model": self.openai_translate_model, "needs": "OPENAI_API_KEY"},
                "tts": {"configured": bool(self.available_tts()), "providers": self.available_tts(),
                        "default": self.default_tts(), "elevenlabs_model": self.elevenlabs_tts_model,
                        "openai_model": self.openai_tts_model,
                        "needs": "ELEVENLABS_API_KEY (recommended) or OPENAI_API_KEY"},
                "voice_cloning": {"configured": bool(self.elevenlabs_api_key), "provider": "elevenlabs",
                                  "needs": "ELEVENLABS_API_KEY"},
                "lipsync": {"configured": bool(self.sync_api_key), "provider": "sync.so",
                            "model": self.sync_model, "needs": "SYNC_API_KEY"},
                "separation": {"configured": self.separation != "off", "provider": "local UVR MDX-Net (ONNX)"
                               if self.separation != "off" else None, "needs": "nothing (runs locally)"},
                "render": {"configured": True, "provider": "FFmpeg (local)"},
            },
        }

    def default_tts(self) -> str | None:
        avail = self.available_tts()
        if self.tts_provider in avail:
            return self.tts_provider
        return avail[0] if avail else None
