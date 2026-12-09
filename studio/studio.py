#!/usr/bin/env python3
"""rea-video studio: render a video on a free Kaggle GPU and bring back an MP4.

    python3 studio/studio.py doctor
    python3 studio/studio.py render "cinematic prompt..." [--image start.jpg] [--quality hd|preview]
    python3 studio/studio.py status | fetch

Standard library only. Needs the `kaggle` CLI, ffmpeg, and two environment
variables: KAGGLE_USERNAME, and KAGGLE_API_TOKEN (in Claude Code cloud sessions the
real token is injected by the network proxy, so this can be a placeholder).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = HERE / ".jobs"
OUTPUTS = HERE / "outputs"
RUNNER = HERE / "kaggle_runner.py"
KERNEL_SLUG = "rea-studio-render"
KERNEL_TITLE = "rea studio render"
ACCELERATOR = "NvidiaTeslaT4"
GPU_TIMEOUT_S = 3 * 3600  # hard cap per job so a stuck run can't eat the weekly quota

# Wan 2.2 TI2V-5B: sizes must be multiples of 32; it was trained around 1280x704.
SIZES = {
    "hd":      {"9:16": (704, 1280), "16:9": (1280, 704), "1:1": (960, 960)},
    "preview": {"9:16": (480, 832),  "16:9": (832, 480),  "1:1": (640, 640)},
}
FPS = 24
MAX_FRAMES = 121  # ~5 s, the model's native clip length

# Wan's own recommended negative prompt (it was trained with it), plus English realism terms.
DEFAULT_NEGATIVE = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，"
    "JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，"
    "手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走, "
    "cartoon, anime, 3d render, CGI, plastic skin, waxy skin, airbrushed, doll face, uncanny, "
    "deformed hands, extra fingers, warped face, morphing, flicker, jitter, text, watermark, logo, subtitles"
)


class StudioError(Exception):
    pass


# ---------- pure helpers (unit-tested) ----------

def frames_for(seconds: float) -> int:
    """Wan needs 4n+1 frames; clamp to the model's ~5 s window."""
    n = max(1, round(seconds * FPS / 4))
    return min(4 * n + 1, MAX_FRAMES)


def slugify(text: str, n: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:n].rstrip("-")) or "video"


def build_job(prompt: str, *, negative: str | None = None, quality: str = "hd", aspect: str = "9:16",
              seconds: float = 5.0, seed: int | None = None, steps: int = 20, cfg: float = 5.0,
              image_b64: str | None = None) -> dict:
    if not prompt.strip():
        raise StudioError("prompt is empty")
    if quality not in SIZES:
        raise StudioError(f"quality must be one of {list(SIZES)}")
    if aspect not in SIZES[quality]:
        raise StudioError(f"aspect must be one of {list(SIZES[quality])}")
    w, h = SIZES[quality][aspect]
    return {
        "model": "wan22_ti2v_5b",
        "prompt": prompt.strip(),
        "negative": negative or DEFAULT_NEGATIVE,
        "width": w, "height": h,
        "frames": frames_for(seconds), "fps": FPS,
        "seed": seed if seed is not None else random.randint(1, 2**31 - 1),
        "steps": steps, "cfg": cfg, "shift": 8.0,
        "quality": quality, "aspect": aspect,
        "image_b64": image_b64,
    }


def render_runner_script(job: dict) -> str:
    src = RUNNER.read_text(encoding="utf-8")
    if src.count("__JOB_B64__") != 1:
        raise StudioError("kaggle_runner.py must contain the __JOB_B64__ marker exactly once")
    payload = base64.b64encode(json.dumps(job).encode("utf-8")).decode("ascii")
    return src.replace("__JOB_B64__", payload)


def kernel_metadata(username: str) -> dict:
    return {
        "id": f"{username}/{KERNEL_SLUG}",
        "title": KERNEL_TITLE,
        "code_file": "kaggle_runner.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }


def parse_status(text: str) -> str:
    """Map `kaggle kernels status` output to queued/running/complete/error/cancelled/unknown."""
    m = re.search(r'has status "([^"]+)"', text)
    raw = (m.group(1) if m else text).lower()
    for key, name in (("cancel", "cancelled"), ("error", "error"), ("complete", "complete"),
                      ("running", "running"), ("queued", "queued")):
        if key in raw:
            return name
    return "unknown"


# ---------- side effects ----------

def kaggle_bin() -> str:
    exe = shutil.which("kaggle") or str(Path.home() / ".local/bin/kaggle")
    if not Path(exe).exists():
        raise StudioError("kaggle CLI not found; install it with: uv tool install kaggle --with six")
    return exe


def username() -> str:
    u = os.environ.get("KAGGLE_USERNAME", "").strip()
    if not u:
        raise StudioError("KAGGLE_USERNAME is not set (your Kaggle username, as in kaggle.com/<username>)")
    return u


def kaggle_python() -> str:
    """The interpreter the kaggle CLI was installed into (read from its shebang)."""
    first = Path(kaggle_bin()).read_text(errors="replace").splitlines()[0]
    if not first.startswith("#!"):
        raise StudioError("cannot locate the kaggle CLI's Python interpreter")
    return first[2:].strip().split()[0]


def kaggle(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    # Placeholder only: the network proxy replaces the Authorization header with the real token.
    env.setdefault("KAGGLE_API_TOKEN", "proxy-injected-placeholder-token-0000000000")
    username()  # fail early with a clear message
    p = subprocess.run([kaggle_python(), "-I", str(HERE / "kaggle_cli.py"), *args],
                       capture_output=True, text=True, env=env)
    p.stdout = "\n".join(l for l in p.stdout.splitlines() if not _is_auth_banner(l))
    if check and p.returncode != 0:
        raise StudioError(f"kaggle {' '.join(args[:2])} failed:\n{(p.stdout + p.stderr).strip()[-2000:]}")
    return p


_AUTH_BANNER = ("Authentication required", "First, you will need", "https://www.kaggle.com/account/login",
                "Recommended: log in", "No token to manage", "kaggle auth login", "If you'd rather not",
                "https://www.kaggle.com/settings/api", "and supply it to the CLI", "Option A:", "Option B:",
                "export KAGGLE_API_TOKEN", "Save the token to")


def _is_auth_banner(line: str) -> bool:
    """The package prints a login banner on import, before the wrapper's re-authentication."""
    return line.strip().startswith(_AUTH_BANNER)


def kernel_ref(version: int | None = None) -> str:
    ref = f"{username()}/{KERNEL_SLUG}"
    return f"{ref}/{version}" if version else ref


def parse_version(push_output: str) -> int | None:
    m = re.search(r"version\s*#?\s*(\d+)", push_output, re.IGNORECASE)
    return int(m.group(1)) if m else None


def current_status(version: int | None = None) -> tuple[str, str]:
    p = kaggle("kernels", "status", kernel_ref(version), check=False)
    text = (p.stdout + p.stderr).strip()
    if p.returncode != 0:
        return ("missing" if "404" in text or "not found" in text.lower() else "unknown"), text
    return parse_status(text), text


def prepare_image(path: str, aspect: str, quality: str) -> str:
    """Center-crop and scale a start frame to the target size; return base64 JPEG."""
    src = Path(path)
    if not src.is_file():
        raise StudioError(f"image not found: {path}")
    w, h = SIZES[quality][aspect]
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "start.jpg"
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", vf,
                        "-frames:v", "1", "-q:v", "2", str(out)], check=True)
        data = out.read_bytes()
    if len(data) > 1_500_000:
        raise StudioError("start image is too large after resizing")
    return base64.b64encode(data).decode("ascii")


def write_kernel_dir(job: dict, job_dir: Path) -> Path:
    kdir = job_dir / "kernel"
    kdir.mkdir(parents=True, exist_ok=True)
    (kdir / "kaggle_runner.py").write_text(render_runner_script(job), encoding="utf-8")
    (kdir / "kernel-metadata.json").write_text(json.dumps(kernel_metadata(username()), indent=2))
    return kdir


def align_with_server(kdir: Path) -> None:
    """Reuse the existing notebook's id_no and code file name.

    Pushing a new version of an existing notebook with only the `id` slug returned
    409 Conflict on Kaggle; pushing with the metadata Kaggle itself returns works.
    """
    with tempfile.TemporaryDirectory() as td:
        p = kaggle("kernels", "pull", kernel_ref(), "-p", td, "-m", check=False)
        meta_path = Path(td) / "kernel-metadata.json"
        if p.returncode != 0 or not meta_path.exists():
            return  # first push: the notebook does not exist yet
        server = json.loads(meta_path.read_text())
    meta = json.loads((kdir / "kernel-metadata.json").read_text())
    if server.get("id_no"):
        meta["id_no"] = server["id_no"]
    code_file = server.get("code_file") or meta["code_file"]
    if code_file != meta["code_file"]:
        (kdir / meta["code_file"]).rename(kdir / code_file)
        meta["code_file"] = code_file
    (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))


def save_record(job_dir: Path, record: dict) -> None:
    (job_dir / "record.json").write_text(json.dumps(record, indent=2))
    JOBS.mkdir(exist_ok=True)
    (JOBS / "last.json").write_text(json.dumps({"job_dir": str(job_dir)}))


def load_last() -> tuple[Path, dict]:
    try:
        job_dir = Path(json.loads((JOBS / "last.json").read_text())["job_dir"])
        return job_dir, json.loads((job_dir / "record.json").read_text())
    except (OSError, KeyError, ValueError):
        raise StudioError("no previous render found in studio/.jobs") from None


def wait(max_s: int, version: int | None = None, poll_s: int = 60) -> str:
    t0 = time.time()
    last = None
    while True:
        state, text = current_status(version)
        if state != last:
            print(f"[{time.strftime('%H:%M:%S')}] Kaggle status: {state}", flush=True)
            last = state
        if state in ("complete", "error", "cancelled"):
            if state != "complete":
                print(text, flush=True)
            return state
        if time.time() - t0 > max_s:
            print(f"still {state} after {max_s // 60} min; run `studio.py status` later", flush=True)
            return state
        time.sleep(poll_s)


def fetch(job_dir: Path, record: dict) -> Path | None:
    dl = job_dir / "kaggle_output"
    dl.mkdir(exist_ok=True)
    kaggle("kernels", "output", kernel_ref(record.get("version")), "-p", str(dl), "-o")
    meta = next(iter(dl.rglob("job.json")), None)
    if meta and json.loads(meta.read_text()).get("seed") != record["job"]["seed"]:
        raise StudioError("Kaggle returned the output of a different run; wait a minute and run `fetch` again")
    found = list(dl.rglob("video.mp4"))
    if not found:
        logs = [p for p in dl.rglob("*.log")]
        print("No video.mp4 in the Kaggle output. Logs:", *(str(p) for p in logs), sep="\n  ")
        return None
    OUTPUTS.mkdir(exist_ok=True)
    final = OUTPUTS / f"{record['stamp']}_{record['slug']}.mp4"
    shutil.copy(found[0], final)
    poster = next(iter(dl.rglob("poster.png")), None)
    if poster:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(poster), "-q:v", "3",
                        str(final.with_suffix(".jpg"))], check=False)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=codec_name,width,height,nb_frames:format=duration",
                            "-of", "json", str(final)], capture_output=True, text=True)
    try:
        info = json.loads(probe.stdout)
        s, fmt = info["streams"][0], info["format"]
        print(f"verified: {s['codec_name']} {s['width']}x{s['height']}, {float(fmt['duration']):.1f}s, "
              f"{final.stat().st_size / 1e6:.1f} MB")
    except (ValueError, KeyError, IndexError):
        raise StudioError(f"downloaded file is not a playable video: {final}") from None
    return final


# ---------- commands ----------

def cmd_doctor(_args) -> int:
    ok = True

    def check(name, good, hint=""):
        nonlocal ok
        ok &= bool(good)
        print(f"{'OK  ' if good else 'MISSING'}  {name}" + ("" if good else f"  -> {hint}"))

    check("ffmpeg", shutil.which("ffmpeg"), "apt-get install ffmpeg")
    try:
        kaggle_bin()
        check("kaggle CLI", True)
    except StudioError as e:
        check("kaggle CLI", False, str(e))
    check("KAGGLE_USERNAME", os.environ.get("KAGGLE_USERNAME"), "set it on the cloud environment")
    if ok:
        p = kaggle("kernels", "list", "--mine", "--page-size", "1", check=False)
        out = (p.stdout + p.stderr).strip()
        check("Kaggle API login", p.returncode == 0 and "401" not in out and "403" not in out,
              "API token missing/invalid, or api.kaggle.com not allowed on this environment:\n    " + out[-400:])
    print("ready" if ok else "not ready")
    return 0 if ok else 1


def cmd_render(args) -> int:
    image_b64 = prepare_image(args.image, args.aspect, args.quality) if args.image else None
    job = build_job(args.prompt, negative=args.negative, quality=args.quality, aspect=args.aspect,
                    seconds=args.seconds, seed=args.seed, steps=args.steps, cfg=args.cfg,
                    image_b64=image_b64)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = slugify(args.name or args.prompt)
    job_dir = JOBS / f"{stamp}_{slug}"
    kdir = write_kernel_dir(job, job_dir)
    record = {"stamp": stamp, "slug": slug, "job": {k: v for k, v in job.items() if k != "image_b64"},
              "mode": "image-to-video" if image_b64 else "text-to-video"}
    save_record(job_dir, record)
    print(f"job: {record['mode']}, {job['width']}x{job['height']}, {job['frames']} frames @ {FPS} fps, "
          f"seed {job['seed']}")
    if args.dry_run:
        print(f"dry run: kernel folder written to {kdir}")
        return 0

    state, _ = current_status()
    if state in ("queued", "running"):
        raise StudioError("a render is already queued/running on Kaggle; use `status`, then `fetch`")
    align_with_server(kdir)
    p = kaggle("kernels", "push", "-p", str(kdir), "--accelerator", ACCELERATOR, "-t", str(GPU_TIMEOUT_S))
    print(p.stdout.strip())
    record["version"] = parse_version(p.stdout + p.stderr)
    record["pushed_at"] = time.time()
    save_record(job_dir, record)
    print("submitted to Kaggle GPU; first run of a session also installs ComfyUI and downloads ~18 GB "
          "of models on Kaggle's side", flush=True)
    time.sleep(30)
    state = wait(args.max_wait_min * 60, record["version"])
    if state != "complete":
        return 0 if state in ("queued", "running") else 2
    final = fetch(job_dir, record)
    if not final:
        return 2
    print(f"MP4: {final}")
    return 0


def cmd_status(_args) -> int:
    try:
        version = load_last()[1].get("version")
    except StudioError:
        version = None
    state, text = current_status(version)
    print(state)
    print(text)
    return 0


def cmd_fetch(_args) -> int:
    job_dir, record = load_last()
    final = fetch(job_dir, record)
    if final:
        print(f"MP4: {final}")
        return 0
    return 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="studio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check tools and Kaggle login").set_defaults(fn=cmd_doctor)
    r = sub.add_parser("render", help="render a clip on Kaggle and download the MP4")
    r.add_argument("prompt")
    r.add_argument("--negative")
    r.add_argument("--image", help="start frame for image-to-video")
    r.add_argument("--quality", choices=list(SIZES), default="hd")
    r.add_argument("--aspect", choices=["9:16", "16:9", "1:1"], default="9:16")
    r.add_argument("--seconds", type=float, default=5.0)
    r.add_argument("--seed", type=int)
    r.add_argument("--steps", type=int, default=20)
    r.add_argument("--cfg", type=float, default=5.0)
    r.add_argument("--name", help="short name for the output file")
    r.add_argument("--max-wait-min", type=int, default=150)
    r.add_argument("--dry-run", action="store_true", help="build the Kaggle job without submitting it")
    r.set_defaults(fn=cmd_render)
    sub.add_parser("status", help="status of the last Kaggle job").set_defaults(fn=cmd_status)
    sub.add_parser("fetch", help="download the last finished job's MP4").set_defaults(fn=cmd_fetch)
    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except StudioError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
