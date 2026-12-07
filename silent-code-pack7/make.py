"""python3 make.py <video#> <work_dir> [--preview 1.0,5.0,...] [--out file.mp4]"""
import argparse, importlib, time
from pathlib import Path
from common import render, load_words
from scripts_text import VIDEOS

MODS = {1: ("v1_reactive_abuse", "V1"), 2: ("v2_fake_apology", "V2"), 3: ("v3_no_contact", "V3"),
        4: ("v4_covert_narcissist", "V4"), 5: ("v5_special_day", "V5")}
ap = argparse.ArgumentParser(); ap.add_argument("n", type=int); ap.add_argument("work")
ap.add_argument("--preview"); ap.add_argument("--out"); ap.add_argument("--procs", type=int, default=4)
a = ap.parse_args()
d = Path(a.work) / VIDEOS[a.n]["slug"]
m, c = MODS[a.n]
v = getattr(importlib.import_module(m), c)(d, load_words(d))
out = Path(a.out or d / f"{VIDEOS[a.n]['slug']}.mp4")
t0 = time.time()
if a.preview:
    (d / "prev").mkdir(exist_ok=True)
    render(v, d / "prev" / "p.mp4", preview=[float(x) for x in a.preview.split(",")])
else:
    render(v, out, procs=a.procs)
print(f"video {a.n}: {v.duration:.2f}s, rendered in {time.time()-t0:.0f}s -> {out}")
