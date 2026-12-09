"""Runs on a free Kaggle GPU. Uploaded by `studio.py render`; do not run locally.

Installs a pinned ComfyUI, downloads the Wan 2.2 TI2V-5B files from Hugging Face
into scratch space (never into /kaggle/working, which is the 20 GB output area),
renders one clip headlessly through ComfyUI's HTTP API, and encodes an H.264 MP4
into /kaggle/working so `kaggle kernels output` can fetch it.

The job settings are injected by studio.py in place of the JOB marker string below.
"""

import base64
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

JOB = json.loads(base64.b64decode("__JOB_B64__").decode("utf-8"))

COMFY_TAG = "v0.48.0"
WORK = "/tmp/studio"
COMFY = f"{WORK}/ComfyUI"
OUT_FRAMES = f"{WORK}/frames"
RESULT = "/kaggle/working"
PORT = 8188

# (repo, path in repo, ComfyUI models subfolder)
MODEL_FILES = {
    "wan22_ti2v_5b": [
        ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged", "split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors", "diffusion_models"),
        ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged", "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors", "text_encoders"),
        ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged", "split_files/vae/wan2.2_vae.safetensors", "vae"),
    ],
}


def log(msg):
    print(f"[studio {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def run(cmd, **kw):
    log("$ " + (cmd if isinstance(cmd, str) else " ".join(cmd)))
    subprocess.run(cmd, check=True, shell=isinstance(cmd, str), **kw)


def build_workflow(job, has_image):
    """ComfyUI API-format graph for Wan 2.2 TI2V-5B (text-to-video, or image-to-video with a start frame)."""
    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "wan2.2_vae.safetensors"}},
        "4": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["1", 0], "shift": job["shift"]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": job["prompt"], "clip": ["2", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": job["negative"], "clip": ["2", 0]}},
        "8": {"class_type": "Wan22ImageToVideoLatent", "inputs": {
            "vae": ["3", 0], "width": job["width"], "height": job["height"],
            "length": job["frames"], "batch_size": 1}},
        "9": {"class_type": "KSampler", "inputs": {
            "model": ["4", 0], "seed": job["seed"], "steps": job["steps"], "cfg": job["cfg"],
            "sampler_name": "uni_pc", "scheduler": "simple",
            "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["8", 0], "denoise": 1.0}},
        # VAEDecode retries tiled on its own if the GPU runs out of memory.
        "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
        "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": "studio_frames"}},
    }
    if has_image:
        wf["7"] = {"class_type": "LoadImage", "inputs": {"image": "start.jpg"}}
        wf["8"]["inputs"]["start_image"] = ["7", 0]
    return wf


def http_json(url, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def setup_comfy():
    os.makedirs(WORK, exist_ok=True)
    if not os.path.isdir(COMFY):
        run(["git", "clone", "-q", "--depth", "1", "--branch", COMFY_TAG,
             "https://github.com/Comfy-Org/ComfyUI.git", COMFY])
    # torch is already on the Kaggle image; requirements leave it unpinned.
    run([sys.executable, "-m", "pip", "install", "-q", "-r", f"{COMFY}/requirements.txt"])


def download_models(model_key):
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        run([sys.executable, "-m", "pip", "install", "-q", "huggingface_hub"])
        from huggingface_hub import hf_hub_download
    for repo, path, sub in MODEL_FILES[model_key]:
        t = time.time()
        local = hf_hub_download(repo_id=repo, filename=path, local_dir=f"{WORK}/hf")
        dest_dir = f"{COMFY}/models/{sub}"
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, os.path.basename(path))
        if not os.path.exists(dest):
            os.symlink(local, dest)
        log(f"model ready: {os.path.basename(path)} ({os.path.getsize(local)/1e9:.1f} GB, {time.time()-t:.0f}s)")


def start_server():
    logf = open(f"{WORK}/comfyui.log", "w")
    proc = subprocess.Popen(
        [sys.executable, "main.py", "--listen", "127.0.0.1", "--port", str(PORT),
         "--disable-auto-launch", "--output-directory", OUT_FRAMES],
        cwd=COMFY, stdout=logf, stderr=subprocess.STDOUT)
    for _ in range(120):
        if proc.poll() is not None:
            raise RuntimeError("ComfyUI exited during startup; see comfyui.log")
        try:
            http_json(f"http://127.0.0.1:{PORT}/system_stats", timeout=5)
            log("ComfyUI is up")
            return proc
        except Exception:
            time.sleep(5)
    raise RuntimeError("ComfyUI did not start within 10 minutes")


def render(proc, wf):
    resp = http_json(f"http://127.0.0.1:{PORT}/prompt", {"prompt": wf, "client_id": "studio"})
    if resp.get("node_errors"):
        raise RuntimeError("workflow rejected: " + json.dumps(resp["node_errors"])[:2000])
    pid = resp["prompt_id"]
    log(f"queued prompt {pid}")
    t0 = time.time()
    while True:
        if proc.poll() is not None:
            raise RuntimeError("ComfyUI crashed while rendering; see comfyui.log")
        hist = http_json(f"http://127.0.0.1:{PORT}/history/{pid}")
        if pid in hist:
            status = hist[pid].get("status", {})
            if status.get("status_str") != "success":
                raise RuntimeError("render failed: " + json.dumps(status.get("messages", []))[-3000:])
            log(f"render finished in {time.time()-t0:.0f}s")
            return
        if int(time.time() - t0) % 120 < 10:
            log(f"rendering... {time.time()-t0:.0f}s")
        time.sleep(10)


def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    run([sys.executable, "-m", "pip", "install", "-q", "imageio-ffmpeg"])
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def encode(fps):
    frames = sorted(glob.glob(f"{OUT_FRAMES}/studio_frames_*.png"))
    if not frames:
        raise RuntimeError("no frames were written")
    log(f"encoding {len(frames)} frames at {fps} fps")
    # SaveImage names frames studio_frames_00001_.png, studio_frames_00002_.png, ...
    ff = ffmpeg_exe()
    run([ff, "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", "1",
         "-i", f"{OUT_FRAMES}/studio_frames_%05d_.png",
         "-c:v", "libx264", "-preset", "slow", "-crf", "17",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{RESULT}/video.mp4"])
    shutil.copy(frames[len(frames) // 2], f"{RESULT}/poster.png")


def main():
    t0 = time.time()
    os.makedirs(RESULT, exist_ok=True)
    meta = {k: v for k, v in JOB.items() if k != "image_b64"}
    with open(f"{RESULT}/job.json", "w") as f:
        json.dump(meta, f, indent=2)
    log("job: " + json.dumps(meta)[:1500])
    subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True)
    try:
        import torch
        log(f"python {sys.version.split()[0]}, torch {torch.__version__}, cuda {torch.cuda.is_available()}")
    except Exception as e:  # noqa: BLE001
        log(f"torch import failed: {e}")

    proc = None
    try:
        setup_comfy()
        download_models(JOB["model"])
        has_image = bool(JOB.get("image_b64"))
        if has_image:
            os.makedirs(f"{COMFY}/input", exist_ok=True)
            with open(f"{COMFY}/input/start.jpg", "wb") as f:
                f.write(base64.b64decode(JOB["image_b64"]))
        proc = start_server()
        render(proc, build_workflow(JOB, has_image))
        encode(JOB["fps"])
        log(f"done in {time.time()-t0:.0f}s total")
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
        if os.path.exists(f"{WORK}/comfyui.log"):
            with open(f"{WORK}/comfyui.log") as src, open(f"{RESULT}/comfyui_tail.log", "w") as dst:
                dst.writelines(src.readlines()[-400:])


if __name__ == "__main__":
    main()
