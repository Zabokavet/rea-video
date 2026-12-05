"""FFmpeg / numpy helpers: probing, previews, timing fit, dialogue assembly, mixing and muxing."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

SR = 44100


class MediaError(RuntimeError):
    pass


def _run(cmd: list[str], *, input: bytes | None = None) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, input=input, capture_output=True)
    if r.returncode != 0:
        tail = r.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise MediaError(f"{Path(cmd[0]).name} failed: {' | '.join(tail) or 'unknown error'}")
    return r


def ffmpeg_available() -> bool:
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def probe(path: str | Path) -> dict:
    r = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    data = json.loads(r.stdout or b"{}")
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if v is None:
        raise MediaError("No video stream found in this file.")
    dur = float(data.get("format", {}).get("duration") or v.get("duration") or 0)
    fps = 0.0
    try:
        n, d = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = float(n) / float(d) if float(d) else 0.0
    except (ValueError, ZeroDivisionError):
        pass
    rotation = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rotation = int(sd["rotation"])
    return {"duration": round(dur, 3), "width": v.get("width"), "height": v.get("height"),
            "video_codec": v.get("codec_name"), "fps": round(fps, 3), "rotation": rotation,
            "has_audio": a is not None, "audio_codec": a.get("codec_name") if a else None,
            "size_bytes": int(data.get("format", {}).get("size") or 0)}


def make_preview(src: Path, dst: Path) -> None:
    """Browser-safe H.264/AAC copy for the preview player (MOV/HEVC often won't play in Chrome).
    Only used for previews; the final render always starts from the untouched original."""
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0?",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
          "-vf", "scale='min(1280,iw)':-2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dst)])


def extract_audio(src: Path, dst: Path, *, sr: int = SR, channels: int = 2) -> None:
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", str(channels), "-ar", str(sr),
          "-c:a", "pcm_s16le", str(dst)])


def to_mp3(src: Path, dst: Path, *, sr: int = 16000) -> None:
    """Small mono MP3 for upload to speech-to-text APIs (keeps 60 s far under their 25 MB limits)."""
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", str(sr), "-b:a", "64k", str(dst)])


def load(path: Path, *, sr: int = SR, channels: int = 2) -> np.ndarray:
    """Decode any audio file -> float32 [channels, n]."""
    r = _run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", str(channels), "-ar", str(sr), "-f", "f32le", "-"])
    x = np.frombuffer(r.stdout, np.float32)
    return x.reshape(-1, channels).T.copy() if x.size else np.zeros((channels, 0), np.float32)


def save_wav(x: np.ndarray, path: Path, *, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ch = x.shape[0]
    _run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-i", "-",
          "-c:a", "pcm_s16le", str(path)], input=np.clip(x, -1, 1).T.astype(np.float32).tobytes())


def duration_of(path: Path) -> float:
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def trim_silence(x: np.ndarray, *, sr: int = SR, thresh_db: float = -45.0, pad: float = 0.03) -> np.ndarray:
    """Cut leading/trailing silence TTS engines add, so clips land on the original timing."""
    if x.shape[1] == 0:
        return x
    env = np.abs(x).max(axis=0)
    thr = 10 ** (thresh_db / 20)
    idx = np.nonzero(env > thr)[0]
    if idx.size == 0:
        return x[:, :0]
    p = int(pad * sr)
    return x[:, max(0, idx[0] - p):min(x.shape[1], idx[-1] + p)]


def atempo_chain(factor: float) -> str:
    """ffmpeg atempo accepts 0.5..2.0 per filter; chain when needed. Pitch is preserved."""
    parts = []
    f = factor
    while f > 2.0:
        parts.append(2.0)
        f /= 2.0
    while f < 0.5:
        parts.append(0.5)
        f /= 0.5
    parts.append(f)
    return ",".join(f"atempo={p:.5f}" for p in parts)


def time_stretch(x: np.ndarray, factor: float, work: Path, *, sr: int = SR) -> np.ndarray:
    """Speed up (factor>1) or slow down without changing pitch."""
    if abs(factor - 1.0) < 0.01 or x.shape[1] == 0:
        return x
    src, dst = work.with_suffix(".in.wav"), work.with_suffix(".out.wav")
    save_wav(x, src, sr=sr)
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter:a", atempo_chain(factor), str(dst)])
    y = load(dst, sr=sr, channels=x.shape[0])
    src.unlink(missing_ok=True)
    dst.unlink(missing_ok=True)
    return y


def plan_fit(clip_s: float, start: float, end: float, next_start: float | None, total: float,
             max_speedup: float) -> dict:
    """Decide how a generated line fits the original slot.

    The line may borrow silence up to the next line (minus a small gap). If it is still too long it is
    sped up, at most `max_speedup`; past that it is flagged so the user can shorten the translation."""
    slot = max(0.05, end - start)
    limit = (next_start - 0.08) if next_start is not None else total
    room = max(slot, limit - start)
    if clip_s <= room:
        return {"speed": 1.0, "slot": round(slot, 3), "room": round(room, 3), "status": "ok",
                "overflow": 0.0}
    need = clip_s / room
    speed = min(need, max_speedup)
    status = "sped_up" if need <= max_speedup else "too_long"
    return {"speed": round(speed, 3), "slot": round(slot, 3), "room": round(room, 3), "status": status,
            "overflow": round(max(0.0, clip_s / speed - room), 3)}


def place(track: np.ndarray, clip: np.ndarray, start_s: float, *, sr: int = SR, fade_s: float = 0.01) -> None:
    """Add clip into track at start_s (in place), with tiny fades to avoid clicks; cut at track end."""
    s = int(round(start_s * sr))
    if s >= track.shape[1] or clip.shape[1] == 0:
        return
    n = min(clip.shape[1], track.shape[1] - s)
    c = clip[:, :n].copy()
    f = min(int(fade_s * sr), n // 2)
    if f > 0:
        ramp = np.linspace(0, 1, f, dtype=np.float32)
        c[:, :f] *= ramp
        c[:, -f:] *= ramp[::-1]
    track[:, s:s + n] += c


def speech_mask(n: int, spans: list[tuple[float, float]], *, sr: int = SR, attack: float = 0.15,
                release: float = 0.35) -> np.ndarray:
    """Smooth 0..1 mask that is 1 inside the given (start, end) spans."""
    m = np.zeros(n, np.float32)
    for a, b in spans:
        m[max(0, int(a * sr)):min(n, int(b * sr))] = 1.0
    k = max(1, int(((attack + release) / 2) * sr))
    if n > k:
        kernel = np.hanning(k * 2 + 1).astype(np.float32)
        kernel /= kernel.sum()
        m = np.convolve(m, kernel, mode="same")
    return np.clip(m * 1.5, 0, 1)


def mix(dialogue: np.ndarray, background: np.ndarray | None, *, bg_gain: float = 1.0, dlg_gain: float = 1.0,
        duck_db: float = 0.0, spans: list[tuple[float, float]] | None = None) -> np.ndarray:
    """dialogue + background, optional ducking of background under speech, soft peak limit."""
    n = dialogue.shape[1]
    out = dialogue * dlg_gain
    if background is not None and background.shape[1]:
        bg = np.zeros_like(dialogue)
        m = min(n, background.shape[1])
        bg[:, :m] = background[:, :m] * bg_gain
        if duck_db and spans:
            g = 10 ** (-abs(duck_db) / 20)
            mask = speech_mask(n, spans)
            bg *= 1 - mask * (1 - g)
        out = out + bg
    peak = float(np.abs(out).max()) if out.size else 0.0
    if peak > 0.98:
        out = out * (0.98 / peak)
    return out.astype(np.float32)


def mux(video_src: Path, audio: Path, dst: Path, *, duration: float | None = None) -> str:
    """Keep the original video stream untouched (no quality loss) and replace the audio.
    Falls back to a high-quality re-encode if the container can't take the stream as-is."""
    base = ["ffmpeg", "-v", "error", "-y", "-i", str(video_src), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0"]
    tail = ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    if duration:
        tail += ["-t", f"{duration:.3f}"]
    info = probe(video_src)
    tag = ["-tag:v", "hvc1"] if info.get("video_codec") == "hevc" else []
    try:
        _run(base + ["-c:v", "copy", *tag] + tail + [str(dst)])
        return "copy"
    except MediaError:
        _run(base + ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p"] + tail + [str(dst)])
        return "reencode"


def shrink_for_upload(src: Path, dst: Path, max_bytes: int) -> Path:
    """Lip-sync APIs cap direct uploads (sync.so: 20 MB). Re-encode at the same resolution only if needed."""
    if src.stat().st_size <= max_bytes:
        return src
    dur = max(1.0, duration_of(src))
    kbps = int(max_bytes * 8 / 1000 / dur * 0.9) - 64
    if kbps < 400:
        raise MediaError("Video is too large to send to the lip-sync service; use a shorter clip.")
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:v:0", "-c:v", "libx264", "-preset", "medium",
          "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p", "-an", str(dst)])
    return dst


def speech_regions(x: np.ndarray, *, sr: int = SR, thresh_db: float = -38.0, min_gap: float = 0.45,
                   min_len: float = 0.3, max_len: float = 12.0, pad: float = 0.12) -> list[tuple[float, float]]:
    """Energy-based voice activity on a (separated) vocal track -> [(start, end)] in seconds.

    Used to give timestamps to transcription models that return plain text only: each region is transcribed
    on its own. Long regions are split at their quietest frame so lines stay dubbing-sized."""
    if x.ndim == 2:
        x = x.mean(axis=0)
    hop = int(0.02 * sr)
    n = len(x) // hop
    if n == 0:
        return []
    frames = x[:n * hop].reshape(n, hop)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9)
    ref = np.percentile(db, 95)
    active = db > max(thresh_db, ref - 30)
    regions: list[list[float]] = []
    i = 0
    while i < n:
        if active[i]:
            j = i
            while j < n and active[j]:
                j += 1
            a, b = i * hop / sr, j * hop / sr
            if regions and a - regions[-1][1] < min_gap:
                regions[-1][1] = b
            else:
                regions.append([a, b])
            i = j
        else:
            i += 1
    out: list[tuple[float, float]] = []
    total = len(x) / sr

    def split(a: float, b: float) -> None:
        if b - a <= max_len:
            out.append((a, b))
            return
        lo, hi = int((a + max_len * 0.4) / 0.02), int((a + max_len) / 0.02)
        k = lo + int(np.argmin(db[lo:hi])) if hi > lo else int((a + max_len) / 0.02)
        cut = k * 0.02
        split(a, cut)
        split(cut, b)
    for a, b in regions:
        if b - a >= min_len:
            split(a, b)
    return [(round(max(0.0, a - pad), 3), round(min(total, b + pad), 3)) for a, b in out]


def cut_mp3(src: Path, dst: Path, start: float, end: float) -> None:
    _run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(src), "-vn", "-ac", "1",
          "-ar", "16000", "-b:a", "64k", str(dst)])


def rms_db(x: np.ndarray, spans: list[tuple[float, float]] | None = None, *, sr: int = SR) -> float | None:
    """Loudness (dBFS RMS) of x, optionally only inside the given spans."""
    if x.size == 0:
        return None
    mono = x.mean(axis=0) if x.ndim == 2 else x
    if spans:
        parts = [mono[int(a * sr):int(b * sr)] for a, b in spans if b > a]
        mono = np.concatenate(parts) if parts else mono[:0]
    if mono.size < sr // 10:
        return None
    return float(20 * np.log10(np.sqrt(np.mean(mono ** 2)) + 1e-9))
