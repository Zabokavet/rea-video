"""Render every video as soon as its narration is ready. pipeline.py WORKROOT OUTDIR"""
import json, os, re, subprocess, sys, time, math
root, outdir = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
pack = json.load(open(os.path.join(here, "..", "pack.json")))
os.makedirs(outdir, exist_ok=True)
CORES = 3
def ready(n):
    d = f"{root}/v{n:02d}"; f = f"{d}/vo_final.wav"
    return os.path.exists(f) and os.path.exists(f"{d}/vo.json") and time.time() - os.path.getmtime(f) > 8
def slug(t): return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:50]
pending = [v["n"] for v in pack if not os.path.exists(f"{outdir}/{v['n']:02d}_{slug(v['title'])}.mp4")]
while pending:
    todo = [n for n in pending if ready(n)]
    if not todo: time.sleep(15); continue
    n = todo[0]; v = pack[n - 1]; d = f"{root}/v{n:02d}"
    t0 = time.time()
    dur = json.load(open(f"{d}/vo.json"))["dur"]; N = math.ceil(dur * 30); q = math.ceil(N / CORES)
    procs = []
    for i in range(CORES):
        a, b = i * q, min(N, (i + 1) * q)
        if n == 1: cmd = ["python3", f"{here}/render_v1.py", d, "chunk", str(a), str(b), f"{d}/part{i}.mp4"]
        else: cmd = ["python3", f"{here}/make.py", str(n), d, "chunk", str(a), str(b), f"{d}/part{i}.mp4"]
        procs.append(subprocess.Popen(cmd, stdin=subprocess.DEVNULL))
    codes = [p.wait() for p in procs]
    if any(codes): print(f"V{n} FAILED {codes}", flush=True); pending.remove(n); continue
    open(f"{d}/parts.txt", "w").write("".join(f"file 'part{i}.mp4'\n" for i in range(CORES)))
    out = f"{outdir}/{n:02d}_{slug(v['title'])}.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{d}/parts.txt", "-i", f"{d}/vo_final.wav",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    for i in range(CORES): os.remove(f"{d}/part{i}.mp4")
    print(f"V{n} done {dur:.1f}s in {time.time() - t0:.0f}s -> {os.path.getsize(out) / 1e6:.1f} MB", flush=True)
    pending.remove(n)
print("ALL DONE", flush=True)
