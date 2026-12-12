"""Generate every narration: voices_all.py WORKROOT TTS_PYTHON [N ...]"""
import json, os, subprocess, sys
root, py = sys.argv[1], sys.argv[2]
only = {int(x) for x in sys.argv[3:]}
here = os.path.dirname(os.path.abspath(__file__))
for v in json.load(open(os.path.join(here, "..", "pack.json"))):
    if only and v["n"] not in only: continue
    d = os.path.join(root, f"v{v['n']:02d}"); os.makedirs(d, exist_ok=True)
    open(f"{d}/narration.txt", "w").write(v["narration"])
    cmd = [py, os.path.join(here, "voice.py"), v["voice"], str(v["speed"]), f"{d}/vo", f"{d}/narration.txt"]
    if v["story"]: cmd += ["--story", "--min", "57"]
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    line = [l for l in r.stdout.splitlines() if l.startswith("dur")]
    print(f"V{v['n']}", line[0] if line else r.stderr[-400:], flush=True)
    p = v["pitch"]
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", f"{d}/vo.wav", "-af",
                    f"asetrate=24000*{p},aresample=48000,atempo={1/p:.5f},loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", f"{d}/vo_final.wav"], check=True)
