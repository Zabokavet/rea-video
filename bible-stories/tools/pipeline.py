"""Render every video: frames in parallel chunks, music bed + voice mix, mux, cover. pipeline.py WORKROOT OUTDIR TTS_PY [N ...]"""
import json, os, re, subprocess, sys, time, math
root, outdir, py = sys.argv[1], sys.argv[2], sys.argv[3]
only = [int(x) for x in sys.argv[4:]]
here = os.path.dirname(os.path.abspath(__file__))
pack = json.load(open(os.path.join(here, "..", "pack.json")))
os.makedirs(outdir, exist_ok=True); os.makedirs(os.path.join(outdir, "covers"), exist_ok=True)
CORES = 4
def slug(t): return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:48]
for v in pack:
    n = v["n"]
    if only and n not in only: continue
    d = f"{root}/v{n:02d}"; t0 = time.time()
    out = f"{outdir}/{n:02d}_{slug(v['name'])}.mp4"
    info = subprocess.run(["python3", f"{here}/video.py", str(n), d, "info"], capture_output=True, text=True, check=True).stdout
    total = float(re.search(r"total ([\d.]+)", info).group(1)); end_t = float(re.search(r"end ([\d.]+)", info).group(1))
    N = int(re.search(r"frames (\d+)", info).group(1)); q = math.ceil(N / CORES)
    procs = [subprocess.Popen(["python3", f"{here}/video.py", str(n), d, "chunk", str(i * q), str(min(N, (i + 1) * q)), f"{d}/part{i}.mp4"], stdin=subprocess.DEVNULL)
             for i in range(CORES)]
    codes = [p.wait() for p in procs]
    if any(codes): print(f"V{n} FAILED {codes}", flush=True); continue
    subprocess.run([py, f"{here}/music.py", str(n), f"{d}/vo_final.wav", f"{d}/vo.json", f"{d}/mix.wav", str(total), str(end_t)], check=True, capture_output=True)
    open(f"{d}/parts.txt", "w").write("".join(f"file 'part{i}.mp4'\n" for i in range(CORES)))
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{d}/parts.txt", "-i", f"{d}/mix.wav",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-t", f"{total:.2f}", "-movflags", "+faststart", out], check=True)
    for i in range(CORES): os.remove(f"{d}/part{i}.mp4")
    subprocess.run(["python3", f"{here}/video.py", str(n), d, "cover", f"{outdir}/covers/{n:02d}_cover.png"], check=True)
    print(f"V{n} done {total:.1f}s in {time.time() - t0:.0f}s -> {os.path.getsize(out) / 1e6:.1f} MB", flush=True)
print("ALL DONE", flush=True)
