"""Job storage and the dubbing pipeline.

Each job lives in its own private folder under DATA_DIR/jobs/<uuid>/ with a job.json state file.
Long steps run in background threads; the browser polls GET /api/jobs/<id>.
"""
from __future__ import annotations

import hashlib
import json
import logging
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

import numpy as np

from . import media
from .config import Settings
from .providers import NotConfigured, ProviderError
from .providers import lipsync as lipsync_p
from .providers import separation as separation_p
from .providers import stt as stt_p
from .providers import translate as translate_p
from .providers import tts as tts_p

LOG = logging.getLogger("kreyoldub")

# (key, label, workflow step) — shown in this order in the UI
STAGES = [
    ("upload", "Upload video", 1),
    ("separate", "Separate dialogue / background", 2),
    ("detect", "Detect spoken language", 2),
    ("transcribe", "Transcribe dialogue", 3),
    ("translate", "Translate to Haitian Creole", 4),
    ("review", "Review & edit translation", 5),
    ("voice", "Generate Haitian Creole voice", 6),
    ("align", "Fit timing to the video", 6),
    ("lipsync", "Lip synchronisation", 7),
    ("mix", "Mix dialogue with background", 8),
    ("render", "Render final MP4", 9),
    ("export", "Preview & download", 10),
]
ANALYZE_STAGES = ["separate", "detect", "transcribe", "translate", "review"]
RENDER_STAGES = ["voice", "align", "lipsync", "mix", "render", "export"]

ALLOWED_EXT = {".mp4", ".mov"}
SERVABLE = {"preview.mp4", "final.mp4", "background.wav", "dialogue.wav", "mix.wav", "vocals.wav"}
EMOTIONS = tts_p.EMOTIONS
STYLES = list(tts_p.STYLES)

_locks: dict[str, threading.RLock] = {}
_locks_guard = threading.Lock()
_workers = threading.BoundedSemaphore(2)  # at most two heavy pipelines at once


def _lock(job_id: str) -> threading.RLock:
    with _locks_guard:
        return _locks.setdefault(job_id, threading.RLock())


class JobError(RuntimeError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def valid_id(job_id: str) -> bool:
    try:
        return str(uuid.UUID(job_id)) == job_id
    except (ValueError, AttributeError):
        return False


class JobStore:
    def __init__(self, settings: Settings):
        self.s = settings
        self.s.jobs_dir.mkdir(parents=True, exist_ok=True)
        try:
            self.s.data_dir.chmod(0o700)
        except OSError:
            pass
        self.recover_interrupted()

    def recover_interrupted(self) -> int:
        """Jobs left 'analyzing'/'rendering' by a server restart can never finish: mark them failed so the
        user can simply run the step again instead of waiting forever."""
        n = 0
        for p in self.s.jobs_dir.glob("*/job.json"):
            try:
                j = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if j.get("status") in ("analyzing", "rendering"):
                was = j["status"]
                for st in j.get("stages", {}).values():
                    if st.get("status") == "running":
                        st.update(status="error", message="Interrupted by a server restart.", progress=None)
                j["status"] = "review" if was == "analyzing" and j.get("segments") else \
                    ("review" if was == "rendering" else "error")
                j["error"] = "Processing was interrupted by a server restart — please run this step again."
                self.save(j)
                n += 1
        return n

    # ---------- storage ----------
    def dir(self, job_id: str) -> Path:
        if not valid_id(job_id):
            raise JobError("Unknown job.", 404)
        d = self.s.jobs_dir / job_id
        if not (d / "job.json").is_file():
            raise JobError("Unknown job.", 404)
        return d

    def load(self, job_id: str) -> dict:
        d = self.dir(job_id)
        with _lock(job_id):
            return json.loads((d / "job.json").read_text(encoding="utf-8"))

    def save(self, job: dict) -> None:
        d = self.s.jobs_dir / job["id"]
        with _lock(job["id"]):
            job["updated"] = time.time()
            tmp = d / "job.json.tmp"
            tmp.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(d / "job.json")

    def update(self, job_id: str, fn: Callable[[dict], Any]) -> dict:
        with _lock(job_id):
            job = self.load(job_id)
            fn(job)
            self.save(job)
            return job

    def list(self) -> list[dict]:
        out = []
        for p in self.s.jobs_dir.glob("*/job.json"):
            try:
                j = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append({k: j.get(k) for k in ("id", "filename", "created", "status", "info", "language")})
        return sorted(out, key=lambda j: j.get("created") or 0, reverse=True)

    def delete(self, job_id: str) -> None:
        d = self.dir(job_id)
        with _lock(job_id):
            job = json.loads((d / "job.json").read_text(encoding="utf-8"))
            if job.get("status") in ("analyzing", "rendering"):
                raise JobError("This job is still processing; wait for it to finish before deleting it.", 409)
            shutil.rmtree(d)

    def purge_older_than(self, hours: float) -> int:
        if hours <= 0:
            return 0
        cutoff = time.time() - hours * 3600
        n = 0
        for p in self.s.jobs_dir.glob("*/job.json"):
            try:
                j = json.loads(p.read_text(encoding="utf-8"))
                if (j.get("updated") or j.get("created") or 0) < cutoff and j.get("status") not in ("analyzing", "rendering"):
                    shutil.rmtree(p.parent)
                    n += 1
            except (OSError, ValueError):
                continue
        return n

    def file(self, job_id: str, name: str) -> Path:
        d = self.dir(job_id)
        if name in SERVABLE:
            p = d / name
        elif name.startswith("previews/") and name.count("/") == 1 and name.endswith(".mp3"):
            leaf = name.split("/", 1)[1]
            if not leaf.replace("_", "").replace("-", "").replace(".mp3", "").isalnum():
                raise JobError("Not found.", 404)
            p = d / "previews" / leaf
        elif name == "original":
            job = self.load(job_id)
            p = d / f"original{job.get('ext', '.mp4')}"
        else:
            raise JobError("Not found.", 404)
        if not p.is_file():
            raise JobError("Not found.", 404)
        return p

    # ---------- creation ----------
    def create(self, filename: str, write_to: Callable[[Path], int]) -> dict:
        ext = Path(filename or "").suffix.lower()
        if ext not in ALLOWED_EXT:
            raise JobError("Please upload an MP4 or MOV video.")
        job_id = str(uuid.uuid4())
        d = self.s.jobs_dir / job_id
        d.mkdir(parents=True, mode=0o700)
        src = d / f"original{ext}"
        try:
            write_to(src)
            try:
                info = media.probe(src)
            except media.MediaError as e:
                raise JobError(f"This file could not be read as a video ({e}).") from e
            if not info["has_audio"]:
                raise JobError("This video has no audio track, so there is no dialogue to dub.")
            if info["duration"] < self.s.min_seconds or info["duration"] > self.s.max_seconds:
                raise JobError(f"Video length {info['duration']:.0f}s is outside the allowed range "
                               f"({self.s.min_seconds:.0f}–{self.s.max_seconds:.0f}s). Start with a 15–60 s clip.")
            media.make_preview(src, d / "preview.mp4")
        except Exception:
            shutil.rmtree(d, ignore_errors=True)
            raise
        warnings = []
        if not 15 <= info["duration"] <= 60:
            warnings.append(f"This test version is tuned for 15–60 s clips (this one is {info['duration']:.0f} s).")
        job = {
            "id": job_id, "filename": Path(filename).name[:200], "ext": ext, "created": time.time(),
            "info": info, "status": "uploaded", "error": None, "warnings": warnings,
            "stages": {k: {"status": "pending", "message": "", "progress": None} for k, _, _ in STAGES},
            "language": None, "transcription": None, "translation": None, "separation": None,
            "segments": [], "speakers": {}, "settings": default_render_settings(self.s), "outputs": {},
        }
        job["stages"]["upload"] = {"status": "done", "message": f"{info['width']}×{info['height']}, "
                                   f"{info['duration']:.1f} s, {info['video_codec']}", "progress": None}
        self.save(job)
        return job

    # ---------- helpers ----------
    def _stage(self, job_id: str, key: str, status: str, message: str = "", progress: float | None = None) -> None:
        def fn(j):
            j["stages"][key] = {"status": status, "message": message, "progress": progress}
        self.update(job_id, fn)

    def _start(self, job_id: str, busy: str, stages: list[str], target: Callable[[str], None]) -> dict:
        with _lock(job_id):
            job = self.load(job_id)
            if job["status"] in ("analyzing", "rendering"):
                raise JobError("This job is already processing.", 409)
            job["status"], job["error"] = busy, None
            for k in stages:
                job["stages"][k] = {"status": "pending", "message": "", "progress": None}
            self.save(job)

        def run():
            with _workers:
                try:
                    target(job_id)
                except Exception as e:  # never leave a job stuck in a busy state
                    LOG.exception("job %s failed", job_id)
                    msg = str(e) if isinstance(e, (ProviderError, JobError, media.MediaError)) else \
                        f"Unexpected error: {type(e).__name__}: {e}"

                    def fail(j):
                        j["status"], j["error"] = "error", msg
                        for k in stages:
                            if j["stages"][k]["status"] == "running":
                                j["stages"][k] = {"status": "error", "message": msg, "progress": None}
                    self.update(job_id, fail)

        threading.Thread(target=run, name=f"job-{job_id[:8]}", daemon=True).start()
        return self.load(job_id)

    # ---------- STEP 2-5: analyze ----------
    def start_analyze(self, job_id: str, context: str = "") -> dict:
        self.update(job_id, lambda j: j["settings"].__setitem__("context", (context or "")[:1000]))
        return self._start(job_id, "analyzing", ANALYZE_STAGES, self._analyze)

    def _analyze(self, job_id: str) -> None:
        d = self.dir(job_id)
        job = self.load(job_id)
        src = d / f"original{job['ext']}"

        # separation
        self._stage(job_id, "separate", "running", "Extracting audio…")
        mix = media.load(src)
        if mix.shape[1] < media.SR // 4:
            raise JobError("The audio track is empty.")
        media.save_wav(mix, d / "audio.wav")
        sep_info: dict
        try:
            self._stage(job_id, "separate", "running", "Separating voice from music and ambience (local model)…")
            vocals, background, method = separation_p.separate(self.s, mix)
            media.save_wav(vocals, d / "vocals.wav")
            media.save_wav(background, d / "background.wav")
            sep_info = {"ok": True, "method": method}
            self._stage(job_id, "separate", "done", f"Background preserved with {method}.")
        except Exception as e:  # keep going: the mix step will duck the original audio instead
            LOG.warning("separation failed: %s", e)
            sep_info = {"ok": False, "method": None, "reason": f"{type(e).__name__}: {str(e)[:200]}"}
            self._stage(job_id, "separate", "warning",
                        "Separation unavailable — the original voice will be lowered (ducked) under the new "
                        f"dialogue instead of removed. Reason: {sep_info['reason']}")
        self.update(job_id, lambda j: j.__setitem__("separation", sep_info))

        # transcription (+ language detection)
        stt_src = d / ("vocals.wav" if sep_info["ok"] else "audio.wav")
        media.to_mp3(stt_src, d / "stt.mp3")
        self._stage(job_id, "detect", "running", "Listening…")
        self._stage(job_id, "transcribe", "running", "Transcribing dialogue…")
        try:
            res = stt_p.transcribe(self.s, d / "stt.mp3", vad_source=stt_src)
        except NotConfigured as e:
            for k in ("detect", "transcribe"):
                self._stage(job_id, k, "not_configured", str(e))
            self._stage(job_id, "translate", "skipped", "Needs a transcript first (type lines manually to continue).")
            self._stage(job_id, "review", "waiting", "Add the dialogue lines manually, or configure an API key.")
            self.update(job_id, lambda j: j.update(status="review"))
            return
        if res.get("notes"):
            notes = res["notes"]
            self.update(job_id, lambda j: j["warnings"].extend(f"Transcription: {n}" for n in notes))
        segs = []
        for i, s in enumerate(res["segments"]):
            segs.append({"id": i + 1, "start": round(s["start"], 3), "end": round(max(s["end"], s["start"] + 0.2), 3),
                         "speaker": s.get("speaker") or "A", "text": s["text"], "kreyol": "",
                         "emotion": "neutral", "fit": None})
        lang = res.get("language")

        def put(j):
            j["segments"] = segs
            j["language"] = lang
            j["transcription"] = {"provider": res["provider"], "model": res["model"]}
            j["speakers"] = {sp: j["speakers"].get(sp, {"voice": "", "label": f"Speaker {sp}"})
                             for sp in sorted({s["speaker"] for s in segs})}
        self.update(job_id, put)
        if not segs:
            self._stage(job_id, "detect", "warning", "No speech detected.")
            self._stage(job_id, "transcribe", "warning", "No spoken dialogue was found in this video.")
            self._stage(job_id, "translate", "skipped", "Nothing to translate.")
            self._stage(job_id, "review", "waiting", "Add lines manually if the video does contain speech.")
            self.update(job_id, lambda j: j.update(status="review"))
            return
        self._stage(job_id, "detect", "done" if lang else "running",
                    f"{lang['name']}" + (f" ({lang['confidence']:.0%})" if lang and lang.get("confidence") else "")
                    if lang else "Will be identified during translation…")
        n_spk = len({s["speaker"] for s in segs})
        self._stage(job_id, "transcribe", "done",
                    f"{len(segs)} lines, {n_spk} speaker{'s' if n_spk != 1 else ''} ({res['provider']} {res['model']}).")
        self._translate(job_id)

    # ---------- STEP 4 (also re-run on demand) ----------
    def start_translate(self, job_id: str, context: str | None = None) -> dict:
        if context is not None:
            self.update(job_id, lambda j: j["settings"].__setitem__("context", context[:1000]))
        return self._start(job_id, "analyzing", ["translate", "review"], self._translate)

    def _translate(self, job_id: str) -> None:
        job = self.load(job_id)
        segs = job["segments"]
        lang = job.get("language")
        self._stage(job_id, "translate", "running", f"Translating {len(segs)} lines into Kreyòl…")
        try:
            res = translate_p.translate(self.s, segs, lang["name"] if lang else None, job["settings"].get("context", ""))
        except NotConfigured as e:
            self._stage(job_id, "translate", "not_configured", str(e))
            if not lang:
                self._stage(job_id, "detect", "warning", "Language not identified.")
            self._stage(job_id, "review", "waiting", "Type the Haitian Creole lines in the editor.")
            self.update(job_id, lambda j: j.update(status="review"))
            return

        def put(j):
            for s in j["segments"]:
                if s["id"] in res["lines"]:
                    s["kreyol"] = res["lines"][s["id"]]
                    s["fit"] = None
            j["translation"] = {"provider": "openai", "model": res.get("model")}
            if not j.get("language") and res.get("source_language"):
                j["language"] = stt_p.normalise_language(res["source_language"]) | {"source": "translation model"}
            j["status"] = "review"
        job = self.update(job_id, put)
        if job["stages"]["detect"]["status"] != "done":
            lang = job.get("language")
            self._stage(job_id, "detect", "done" if lang else "warning",
                        f"{lang['name']} (identified by the translation model)" if lang else "Language not identified.")
        self._stage(job_id, "translate", "done", f"{len(res['lines'])} lines translated ({res.get('model')}).")
        self._stage(job_id, "review", "waiting", "Check every line with a native speaker's ear, then render.")

    # ---------- STEP 5: edits ----------
    def save_edits(self, job_id: str, segments: list[dict], speakers: dict | None) -> dict:
        clean = []
        seen = set()
        job = self.load(job_id)
        dur = job["info"]["duration"]
        for i, s in enumerate(segments):
            try:
                sid = int(s.get("id") or 0) or (max(seen, default=0) + 1)
                start, end = float(s["start"]), float(s["end"])
            except (KeyError, TypeError, ValueError) as e:
                raise JobError(f"Line {i + 1}: start and end times are required.") from e
            if sid in seen:
                sid = max(seen) + 1
            seen.add(sid)
            start, end = max(0.0, min(start, dur)), max(0.0, min(end, dur))
            if end - start < 0.2:
                raise JobError(f"Line {i + 1}: end time must be after start time.")
            emotion = s.get("emotion") if s.get("emotion") in EMOTIONS else "neutral"
            speaker = str(s.get("speaker") or "A")[:40]
            clean.append({"id": sid, "start": round(start, 3), "end": round(end, 3), "speaker": speaker,
                          "text": str(s.get("text") or "")[:2000], "kreyol": " ".join(str(s.get("kreyol") or "").split())[:2000],
                          "emotion": emotion, "fit": None})
        clean.sort(key=lambda s: s["start"])

        def put(j):
            old = {s["id"]: s for s in j["segments"]}
            for s in clean:
                o = old.get(s["id"])
                if o and o.get("kreyol") == s["kreyol"] and o.get("start") == s["start"] and o.get("end") == s["end"]:
                    s["fit"] = o.get("fit")
            j["segments"] = clean
            spk = dict(j.get("speakers") or {})
            for sp, v in (speakers or {}).items():
                spk[str(sp)[:40]] = {"voice": str((v or {}).get("voice") or "")[:100],
                                     "label": str((v or {}).get("label") or f"Speaker {sp}")[:60]}
            used = {s["speaker"] for s in clean}
            j["speakers"] = {k: spk.get(k, {"voice": "", "label": f"Speaker {k}"}) for k in sorted(used)}
            if j["status"] in ("uploaded",) and clean:
                j["status"] = "review"
        return self.update(job_id, put)

    # ---------- voice synthesis with cache ----------
    def _tts(self, job_id: str, *, provider: str, text: str, voice: str, emotion: str, style: str,
             prev: str = "", nxt: str = "") -> Path:
        d = self.dir(job_id)
        model = self.s.elevenlabs_tts_model if provider == "elevenlabs" else self.s.openai_tts_model
        key = hashlib.sha256(json.dumps([provider, model, voice, text, emotion, style, prev, nxt,
                                         self.s.elevenlabs_language_code]).encode()).hexdigest()[:24]
        p = d / "tts" / f"{key}.mp3"
        if p.is_file() and p.stat().st_size > 0:
            return p
        audio = tts_p.synthesize(self.s, provider, text=text, voice=voice, emotion=emotion, style=style,
                                 previous_text=prev, next_text=nxt)
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(audio)
        return p

    def preview_line(self, job_id: str, *, segment_id: int, text: str, voice: str, provider: str,
                     emotion: str, style: str) -> dict:
        provider = provider or self.s.default_tts() or ""
        if provider not in self.s.available_tts():
            raise NotConfigured("Voice generation is not configured: set ELEVENLABS_API_KEY (recommended) or "
                                "OPENAI_API_KEY on the server.")
        p = self._tts(job_id, provider=provider, text=text, voice=voice,
                      emotion=emotion if emotion in EMOTIONS else "neutral", style=style if style in STYLES else "natural")
        d = self.dir(job_id)
        (d / "previews").mkdir(exist_ok=True)
        name = f"seg{int(segment_id)}-{p.stem[:10]}.mp3"
        shutil.copyfile(p, d / "previews" / name)
        dur = media.duration_of(p)
        return {"url": f"/api/jobs/{job_id}/files/previews/{name}", "duration": round(dur, 2)}

    # ---------- STEP 6-10: render ----------
    def start_render(self, job_id: str, settings: dict) -> dict:
        job = self.load(job_id)
        rs = normalise_render_settings(self.s, settings)
        if "context" not in (settings or {}):
            rs["context"] = job["settings"].get("context", "")
        if not job["segments"]:
            raise JobError("There are no dialogue lines to dub.")
        empty = [s["id"] for s in job["segments"] if not s["kreyol"].strip()]
        if empty:
            raise JobError(f"Lines {empty[:10]} have no Haitian Creole text yet.")
        if rs["tts_provider"] not in self.s.available_tts():
            raise JobError("Voice generation is not configured: set ELEVENLABS_API_KEY (recommended) or "
                           "OPENAI_API_KEY on the server, then restart.", 412)
        no_voice = [k for k, v in job["speakers"].items() if not v.get("voice")]
        if no_voice:
            raise JobError(f"Choose a voice for: {', '.join(job['speakers'][k]['label'] for k in no_voice)}.")
        self.update(job_id, lambda j: j.update(settings=rs, outputs={}))
        return self._start(job_id, "rendering", RENDER_STAGES, self._render)

    def _render(self, job_id: str) -> None:
        d = self.dir(job_id)
        job = self.load(job_id)
        rs = job["settings"]
        segs = job["segments"]
        dur = job["info"]["duration"]
        warnings: list[str] = []

        # voice
        clips = {}
        for i, s in enumerate(segs):
            self._stage(job_id, "voice", "running", f"Line {i + 1} of {len(segs)}", (i) / len(segs))
            prev = segs[i - 1]["kreyol"] if i and segs[i - 1]["speaker"] == s["speaker"] else ""
            nxt = segs[i + 1]["kreyol"] if i + 1 < len(segs) and segs[i + 1]["speaker"] == s["speaker"] else ""
            clips[s["id"]] = self._tts(job_id, provider=rs["tts_provider"], text=s["kreyol"],
                                       voice=job["speakers"][s["speaker"]]["voice"], emotion=s["emotion"],
                                       style=rs["style"], prev=prev, nxt=nxt)
        self._stage(job_id, "voice", "done", f"{len(segs)} lines voiced with {rs['tts_provider']}.", 1.0)

        # align
        self._stage(job_id, "align", "running", "Fitting each line to its time slot…")
        n = int(round(dur * media.SR))
        track = np.zeros((2, n), np.float32)
        fits = {}
        work = d / "work"
        work.mkdir(exist_ok=True)
        for i, s in enumerate(segs):
            clip = media.trim_silence(media.load(clips[s["id"]]))
            clip_s = clip.shape[1] / media.SR
            nxt = segs[i + 1]["start"] if i + 1 < len(segs) else None
            fit = media.plan_fit(clip_s, s["start"], s["end"], nxt, dur, rs["max_speedup"])
            clip = media.time_stretch(clip, fit["speed"], work / f"seg{s['id']}")
            media.place(track, clip, s["start"])
            fit["clip_seconds"] = round(clip_s, 2)
            fits[s["id"]] = fit
        shutil.rmtree(work, ignore_errors=True)
        media.save_wav(track, d / "dialogue.wav")
        too_long = [sid for sid, f in fits.items() if f["status"] == "too_long"]
        sped = [sid for sid, f in fits.items() if f["status"] == "sped_up"]

        def put_fit(j):
            for s in j["segments"]:
                s["fit"] = fits.get(s["id"])
        self.update(job_id, put_fit)
        msg = f"{len(segs) - len(sped) - len(too_long)} natural, {len(sped)} slightly sped up"
        if too_long:
            msg += f", {len(too_long)} too long (lines {too_long[:8]}) — shorten them for tighter sync"
            warnings.append(f"Lines {too_long[:8]} run past their slot; shorten the Kreyòl text and render again.")
        self._stage(job_id, "align", "warning" if too_long else "done", msg + ".")

        # lip sync
        video_src = d / f"original{job['ext']}"
        lipsynced = False
        if not rs["lipsync"]["enabled"]:
            self._stage(job_id, "lipsync", "skipped", "Lip sync turned off in settings.")
        elif not self.s.sync_api_key:
            self._stage(job_id, "lipsync", "not_configured",
                        "Lip sync is not configured (SYNC_API_KEY). The video is dubbed without mouth sync.")
            warnings.append("This MP4 is dubbed but NOT lip-synced (no lip-sync API configured).")
        else:
            try:
                self._stage(job_id, "lipsync", "running", "Preparing upload…")
                up_video = d / "lipsync_in.mp4"
                if job["ext"] != ".mp4":
                    media._run(["ffmpeg", "-v", "error", "-y", "-i", str(video_src), "-map", "0:v:0", "-c:v", "libx264",
                                "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(up_video)])
                    up_src = up_video
                else:
                    up_src = video_src
                up_src = media.shrink_for_upload(up_src, d / "lipsync_small.mp4", lipsync_p.MAX_UPLOAD - 512 * 1024)
                dlg_mono = d / "lipsync_audio.wav"
                media._run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "dialogue.wav"), "-ac", "1", "-ar", "44100",
                            str(dlg_mono)])
                info = lipsync_p.lipsync(self.s, up_src, dlg_mono, d / "lipsync.mp4", model=rs["lipsync"]["model"],
                                         sync_mode=rs["lipsync"]["sync_mode"],
                                         progress=lambda m: self._stage(job_id, "lipsync", "running", m))
                video_src = d / "lipsync.mp4"
                lipsynced = True
                self._stage(job_id, "lipsync", "done", f"Mouth movements re-synced ({info['model']}).")
            except (ProviderError, media.MediaError) as e:
                self._stage(job_id, "lipsync", "error", f"{e} — continuing without lip sync.")
                warnings.append(f"Lip sync failed: {e}. The MP4 below is dubbed but NOT lip-synced.")
            finally:
                for f in ("lipsync_in.mp4", "lipsync_small.mp4", "lipsync_audio.wav"):
                    (d / f).unlink(missing_ok=True)

        # mix
        self._stage(job_id, "mix", "running", "Mixing Kreyòl dialogue with the original background…")
        spans = [(s["start"], s["start"] + (fits[s["id"]]["clip_seconds"] / max(fits[s["id"]]["speed"], 1e-3)))
                 for s in segs]
        sep_ok = bool((job.get("separation") or {}).get("ok")) and (d / "background.wav").is_file()
        # match the Kreyòl dialogue loudness to the original speaker (within ±9 dB)
        ref_path = d / ("vocals.wav" if sep_ok and (d / "vocals.wav").is_file() else "audio.wav")
        orig_spans = [(s["start"], s["end"]) for s in segs]
        ref_db = media.rms_db(media.load(ref_path), orig_spans)
        new_db = media.rms_db(track, spans)
        if ref_db is not None and new_db is not None:
            gain_db = max(-9.0, min(9.0, ref_db - new_db - (0 if sep_ok else 2)))
            track = track * (10 ** (gain_db / 20))
            media.save_wav(track, d / "dialogue.wav")
        if sep_ok:
            bg = media.load(d / "background.wav")
            out = media.mix(track, bg, bg_gain=rs["background_gain"], duck_db=rs["duck_db"], spans=spans)
            mix_msg = "Background music and ambience preserved from the separated stem."
        else:
            bg = media.load(d / "audio.wav")
            out = media.mix(track, bg, bg_gain=rs["background_gain"], duck_db=max(rs["duck_db"], 18.0), spans=spans)
            mix_msg = "Fallback: original audio lowered under the new dialogue (separation was unavailable)."
            warnings.append("Original voices may be faintly audible under the Kreyòl dialogue (no separation).")
        media.save_wav(out, d / "mix.wav")
        self._stage(job_id, "mix", "done" if sep_ok else "warning", mix_msg)

        # render
        self._stage(job_id, "render", "running", "Writing MP4…")
        mode = media.mux(video_src, d / "mix.wav", d / "final.mp4", duration=dur)
        if lipsynced:
            (d / "lipsync.mp4").unlink(missing_ok=True)
        fin = media.probe(d / "final.mp4")
        quality = "original video stream kept bit-for-bit" if mode == "copy" and not lipsynced else \
            ("lip-synced video from sync.so" if lipsynced else "re-encoded at high quality (CRF 16)")
        self._stage(job_id, "render", "done", f"{fin['width']}×{fin['height']}, {fin['duration']:.1f} s — {quality}.")
        self._stage(job_id, "export", "done", "Ready to preview and download.")

        def finish(j):
            j["status"] = "done"
            j["warnings"] = [w for w in j.get("warnings", []) if w.startswith("This test version")] + warnings
            j["outputs"] = {"final": "final.mp4", "mix": "mix.wav", "dialogue": "dialogue.wav", "lipsynced": lipsynced,
                            "video_mode": mode, "width": fin["width"], "height": fin["height"],
                            "size_bytes": (d / "final.mp4").stat().st_size, "rendered": time.time()}
        self.update(job_id, finish)


def default_render_settings(s: Settings) -> dict:
    return {"tts_provider": s.default_tts() or "", "style": "natural", "max_speedup": s.max_speedup,
            "background_gain": 1.0, "duck_db": 0.0, "context": "",
            "lipsync": {"enabled": bool(s.sync_api_key), "model": s.sync_model, "sync_mode": "cut_off"}}


def normalise_render_settings(s: Settings, raw: dict) -> dict:
    base = default_render_settings(s)
    raw = raw or {}
    out = dict(base)
    if raw.get("tts_provider") in ("elevenlabs", "openai"):
        out["tts_provider"] = raw["tts_provider"]
    if raw.get("style") in STYLES:
        out["style"] = raw["style"]

    def num(k, lo, hi):
        try:
            return max(lo, min(hi, float(raw.get(k, base[k]))))
        except (TypeError, ValueError):
            return base[k]
    out["max_speedup"] = num("max_speedup", 1.0, 1.6)
    out["background_gain"] = num("background_gain", 0.0, 2.0)
    out["duck_db"] = num("duck_db", 0.0, 30.0)
    out["context"] = str(raw.get("context", ""))[:1000]
    ls = raw.get("lipsync") or {}
    out["lipsync"] = {"enabled": bool(ls.get("enabled", base["lipsync"]["enabled"])),
                      "model": ls.get("model") if ls.get("model") in lipsync_p.MODELS else s.sync_model,
                      "sync_mode": ls.get("sync_mode") if ls.get("sync_mode") in lipsync_p.SYNC_MODES else "cut_off"}
    return out
