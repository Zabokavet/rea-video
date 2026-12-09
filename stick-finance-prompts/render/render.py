"""Render the stick-figure finance videos.

Usage:
  python3 render.py                 # all 20 videos, both formats
  python3 render.py 1 5 --fmt 9x16  # selected videos/format
  python3 render.py 1 --still 12.0  # write one PNG frame per format (body time 12 s)
"""
import argparse
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import V, font, figure, clamp, seg, pop, ORANGE, GREEN, WHITE, YELLOW, DGRAY  # noqa: E402
from videos import VIDEOS  # noqa: E402
from music import make_music  # noqa: E402

FPS = 24
INTRO, BODY, OUTRO = 2.5, 42.5, 3.0
TOTAL = INTRO + BODY + OUTRO
FORMATS = {"9x16": (1080, 1920), "16x9": (1920, 1080)}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "videos")


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.getlength(test) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_lines(d, lines, f, cx, cy, col, gap=1.25):
    h = f.size * gap
    y0 = cy - h * (len(lines) - 1) / 2
    for i, ln in enumerate(lines):
        d.text((cx, y0 + i * h), ln, font=f, fill=col, anchor="mm")
    return h * len(lines)


def fit_block(text, W, maxw, start_px, max_lines=3):
    px = start_px
    while px > 12:
        f = font(px)
        lines = wrap(text, f, maxw)
        if len(lines) <= max_lines and all(f.getlength(l) <= maxw for l in lines):
            return f, lines
        px *= 0.93
    f = font(px)
    return f, wrap(text, f, maxw)


def layout(W, H, n):
    vertical = H > W
    header = int(H * 0.085) if vertical else int(H * 0.115)
    boxes = []
    if vertical:
        ph = (H - header) / n
        for i in range(n):
            boxes.append((0, header + i * ph, W, ph))
    else:
        pw = W / n
        for i in range(n):
            boxes.append((i * pw, header, pw, H - header))
    return header, boxes, vertical


def panel_v(d, box):
    bx, by, bw, bh = box
    s = min(bw / 1000, bh / 800) * 0.98
    return V(d, bx + (bw - 1000 * s) / 2, by + (bh - 800 * s) / 2, s)


def current_mark(marks, t):
    cur = None
    for (t0, txt) in marks:
        if t >= t0:
            cur = (t0, txt)
    return cur


def body_frame(spec, W, H, tb):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    n = len(spec["panels"])
    header, boxes, vertical = layout(W, H, n)
    f, lines = fit_block(spec["title"], W, W * 0.92, header * 0.42, 2)
    draw_lines(d, lines, f, W / 2, header / 2 + 4, WHITE, 1.15)
    d.line([(W * 0.04, header - 2), (W * 0.96, header - 2)], fill=DGRAY, width=3)
    names = spec.get("names")
    marks = spec.get("marks")
    for i, (fn, box) in enumerate(zip(spec["panels"], boxes)):
        v = panel_v(d, box)
        fn(v, tb)
        if names:
            lab, col = names[i]
            v.text(30, 38, lab, 34, WHITE, anchor="lm", maxw=560)
            w = font(34 * v.s).getlength(lab) / v.s
            v.line([(30, 64), (30 + min(w, 560), 64)], col, 7)
        if marks and marks[i]:
            m = current_mark(marks[i], tb)
            if m:
                sc = pop(tb, m[0]) if tb > 0.05 else 1.0
                v.text(970, 40, m[1], 40 * sc, YELLOW, anchor="rm")
        if i > 0:
            bx, by, bw, bh = box
            if vertical:
                d.line([(W * 0.03, by), (W * 0.97, by)], fill=DGRAY, width=3)
            else:
                d.line([(bx, by + 20), (bx, H - 20)], fill=DGRAY, width=3)
    return img


def title_card(spec, W, H, tg):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vertical = H > W
    f, lines = fit_block(spec["title"], W, W * 0.86, (W * 0.085) if vertical else (H * 0.11), 4)
    draw_lines(d, lines, f, W / 2, H * (0.36 if vertical else 0.32), WHITE, 1.2)
    sc = spec.get("scarves", [ORANGE, GREEN])
    s = (W / 1000) * (1.0 if vertical else 0.55)
    v = V(d, W / 2 - 500 * s, H * (0.48 if vertical else 0.46), s)
    xs = [500 - 230 * (len(sc) - 1) / 2 + 230 * i for i in range(len(sc))]
    for x, c in zip(xs, sc):
        figure(v, x, 420, c, tg, 1 if x <= 500 else -1, mood="smile", k=1.8,
               arms=(150, 170, -15, -5) if x < 500 else None)
    return img


def final_card(spec, W, H):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vertical = H > W
    l1, l2 = spec["final"]
    maxw = W * 0.84
    start = W * 0.07 if vertical else H * 0.085
    f1, a = fit_block(l1, W, maxw, start, 3)
    f2, b = fit_block(l2, W, maxw, start, 3)
    px = min(f1.size, f2.size)
    f = font(px)
    a, b = wrap(l1, f, maxw), wrap(l2, f, maxw)
    h1 = len(a) * px * 1.25
    h2 = len(b) * px * 1.25
    gap = px * 1.2
    top = H / 2 - (h1 + gap + h2) / 2
    draw_lines(d, a, f, W / 2, top + h1 / 2, WHITE)
    draw_lines(d, b, f, W / 2, top + h1 + gap + h2 / 2, YELLOW)
    return img


def frame(spec, W, H, tg):
    if tg < INTRO - 0.4:
        img = title_card(spec, W, H, tg)
        a = clamp(tg / 0.4)
        return Image.blend(Image.new("RGB", (W, H)), img, a) if a < 1 else img
    if tg < INTRO:
        a = (tg - (INTRO - 0.4)) / 0.4
        return Image.blend(title_card(spec, W, H, tg), body_frame(spec, W, H, 0.0), a)
    tb = tg - INTRO
    if tg < INTRO + BODY:
        return body_frame(spec, W, H, tb)
    to = tg - INTRO - BODY
    card = final_card(spec, W, H)
    if to < 0.35:
        return Image.blend(body_frame(spec, W, H, BODY), card, to / 0.35)
    return card


def render(job):
    n, fmt = job
    spec = VIDEOS[n]
    W, H = FORMATS[fmt]
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, f".music_{n:02d}.wav")
    if not os.path.exists(wav):
        make_music(wav, n, TOTAL)
    out = os.path.join(OUT, f"{n:02d}_{fmt}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache_final = None
    for i in range(int(TOTAL * FPS)):
        tg = i / FPS
        if tg >= INTRO + BODY + 0.35:
            if cache_final is None:
                cache_final = final_card(spec, W, H).tobytes()
            p.stdin.write(cache_final)
        else:
            p.stdin.write(frame(spec, W, H, tg).tobytes())
    p.stdin.close()
    p.wait()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="*", type=int)
    ap.add_argument("--fmt", choices=list(FORMATS), action="append")
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("-j", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    nums = a.videos or sorted(VIDEOS)
    fmts = a.fmt or list(FORMATS)
    if a.still is not None:
        os.makedirs(os.path.join(OUT, "stills"), exist_ok=True)
        for n in nums:
            for fmt in fmts:
                W, H = FORMATS[fmt]
                for ts in (a.still or [10.0]):
                    tg = ts + INTRO if ts >= 0 else TOTAL - 1
                    frame(VIDEOS[n], W, H, tg).save(os.path.join(OUT, "stills", f"{n:02d}_{fmt}_{ts:g}.png"))
        return
    jobs = [(n, f) for n in nums for f in fmts]
    with Pool(a.j) as pool:
        for out in pool.imap_unordered(render, jobs):
            print("done", out, flush=True)


if __name__ == "__main__":
    main()
