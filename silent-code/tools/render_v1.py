"""Render The Silent Code — Video 1 as motion graphics (1080x1920, 30fps)."""
import json, math, random, re, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
GOLD = (212, 168, 67); WARM = (240, 198, 107); BLACK = (6, 6, 8)
F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
D = sys.argv[1]  # work dir with vo.json, narration.txt
META = json.load(open(f"{D}/vo.json"))
WORDS = META["words"]; DUR = META["dur"]
END_T = DUR - 2.0
HOOK = ["SAY LESS.", "MEAN MORE."]
END_TEXT = "THEN WATCH HOW PEOPLE START TREATING YOU."

# ---------- helpers ----------
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def rgba(c, a=255): return (c[0], c[1], c[2], a)
def canvas(c=(0, 0, 0, 0), size=(W, H)): return Image.new("RGBA", size, c)

def aa(size, fn, k=2):
    """Draw at k x scale, downsample — antialiased shapes."""
    im = Image.new("RGBA", (size[0] * k, size[1] * k), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), k)
    return im.resize(size, Image.LANCZOS)

def vgrad(top, bot, size=(W, H)):
    t = np.linspace(0, 1, size[1])[:, None, None]
    a = np.array(top)[None, None, :] * (1 - t) + np.array(bot)[None, None, :] * t
    a = np.repeat(a, size[0], axis=1)
    return Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")

def radial(cx, cy, r, color, alpha, size=(W, H)):
    y, x = np.mgrid[0:size[1], 0:size[0]]
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2 * alpha
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = color; out[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

def beam(alpha=0.22):
    """Gold side light falling from the left."""
    def f(d, k):
        d.polygon([(0, 150 * k), (0, 700 * k), (1080 * k, 1900 * k), (1080 * k, 1100 * k)], fill=rgba(WARM, int(255 * alpha)))
    im = aa((W, H), f, 1).filter(ImageFilter.GaussianBlur(90))
    return im

DUST = [(random.Random(i).uniform(0, W), random.Random(i * 7).uniform(0, H), random.Random(i * 3).uniform(1.5, 4.5),
         random.Random(i * 5).uniform(-8, 8), random.Random(i * 11).uniform(-20, -4)) for i in range(70)]
def dust(img, t, alpha=110):
    d = ImageDraw.Draw(img)
    for x, y, r, vx, vy in DUST:
        px = (x + vx * t) % W; py = (y + vy * t) % H
        # stay mostly inside the beam
        if not (py > 150 + px * 0.5 and py < 700 + px * 1.2): continue
        tw = 0.5 + 0.5 * math.sin(t * 1.7 + x)
        d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(WARM, int(alpha * tw)))
    return img

def bust(d, cx, top, s, fill, k=1, shirt=True):
    cx, top, s = cx * k, top * k, s * k
    d.ellipse([cx - s, top, cx + s, top + 2.5 * s], fill=fill)
    d.rectangle([cx - 0.5 * s, top + 2.0 * s, cx + 0.5 * s, top + 3.4 * s], fill=fill)
    d.ellipse([cx - 3.5 * s, top + 2.9 * s, cx + 3.5 * s, top + 6.6 * s], fill=fill)  # sloped shoulders
    d.polygon([(cx - 3.5 * s, top + 4.75 * s), (cx + 3.5 * s, top + 4.75 * s), (cx + 3.15 * s, top + 13 * s), (cx - 3.15 * s, top + 13 * s)], fill=fill)
    if shirt and s > 8 * k:
        d.polygon([(cx - 0.55 * s, top + 3.05 * s), (cx + 0.55 * s, top + 3.05 * s), (cx, top + 5.2 * s)], fill=(38, 36, 34, 255))
        d.line([(cx - 0.55 * s, top + 3.05 * s), (cx - 1.2 * s, top + 7.5 * s)], fill=(30, 30, 32, 255), width=max(1, int(0.12 * s)))
        d.line([(cx + 0.55 * s, top + 3.05 * s), (cx + 1.2 * s, top + 7.5 * s)], fill=(30, 30, 32, 255), width=max(1, int(0.12 * s)))

def rim(shape_fn, size=(W, H), off=(-7, -3), blur=7, color=GOLD, strength=255):
    """shape_fn(draw, k, fill) -> silhouette with a gold rim on the light side."""
    glow = aa(size, lambda d, k: shape_fn(d, k, rgba(color, strength)))
    glow = glow.filter(ImageFilter.GaussianBlur(blur))
    base = canvas(size=size)
    base.alpha_composite(glow, (off[0], off[1]))
    base.alpha_composite(glow, (off[0] // 2, off[1] // 2))
    base.alpha_composite(aa(size, lambda d, k: shape_fn(d, k, rgba(BLACK))))
    return base

def zoom(img, z, cx=0.5, cy=0.45, dx=0, dy=0):
    if z == 1 and dx == 0 and dy == 0: return img
    w, h = W / z, H / z
    x0 = min(max(cx * W - w * cx + dx, 0), W - w); y0 = min(max(cy * H - h * cy + dy, 0), H - h)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))

def wood(size=(W, H), base=(36, 25, 17)):
    rng = np.random.default_rng(3)
    x = np.arange(size[0])
    streak = np.sin(x / 9.0 + rng.normal(0, 1)) * 4 + np.sin(x / 37.0) * 6
    a = np.zeros((size[1], size[0], 3), np.float32)
    a[:] = np.array(base, np.float32)
    a += streak[None, :, None]
    a += rng.normal(0, 3, (size[1], 1, 1))
    ygrad = np.linspace(0.75, 1.15, size[1])[:, None, None]
    a *= ygrad
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

def city_window(size, seed=1, lit=0.9):
    w, h = size
    im = vgrad((14, 20, 34), (24, 26, 38), size)
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    for _ in range(int(w * h / 900)):
        x, y = rng.uniform(0, w), rng.uniform(h * 0.25, h)
        r = rng.uniform(1, 2.6)
        c = rng.choice([(255, 214, 140), (255, 240, 210), (200, 220, 255), (255, 190, 110)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(c, int(rng.uniform(80, 230) * lit)))
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    return im

def hand(d, k, x, y, s, fill, flat=True):
    """Stylized hand + sleeve seen from above, fingers pointing up."""
    x, y, s = x * k, y * k, s * k
    d.rounded_rectangle([x - 0.9 * s, y + 1.6 * s, x + 0.9 * s, y + 6 * s], radius=0.2 * s, fill=(10, 10, 12, 255))  # sleeve
    d.rectangle([x - 0.85 * s, y + 1.45 * s, x + 0.85 * s, y + 1.75 * s], fill=(58, 54, 50, 255))  # shirt cuff
    d.rounded_rectangle([x - 0.75 * s, y - 0.2 * s, x + 0.75 * s, y + 1.5 * s], radius=0.45 * s, fill=fill)  # palm
    for i, (fx, fl) in enumerate([(-0.55, 1.0), (-0.18, 1.2), (0.18, 1.15), (0.52, 0.95)]):
        d.rounded_rectangle([x + (fx - 0.16) * s, y - fl * s, x + (fx + 0.16) * s, y + 0.2 * s], radius=0.16 * s, fill=fill)
    d.rounded_rectangle([x - 1.25 * s, y + 0.2 * s, x - 0.7 * s, y + 1.0 * s], radius=0.25 * s, fill=fill)  # thumb

SKIN = (52, 40, 33, 255)

# ---------- the boardroom (wide shots) ----------
VY, NY = 860, 1920
def thalf(y): return lerp(150, 720, (y - VY) / (NY - VY))

def room_base(door=0.0):
    im = vgrad((20, 20, 25), (12, 12, 15), (W, VY)).resize((W, VY))
    full = canvas((10, 10, 12, 255)); full.alpha_composite(im)
    for x0, x1 in [(120, 360), (420, 660)]:
        win = city_window((x1 - x0, 520), seed=x0)
        full.alpha_composite(win, (x0, 250))
        d = ImageDraw.Draw(full)
        d.rectangle([x0, 250, x1, 770], outline=(4, 4, 5, 255), width=10)
        d.line([((x0 + x1) // 2, 250), ((x0 + x1) // 2, 770)], fill=(4, 4, 5, 255), width=8)
        d.line([(x0, 510), (x1, 510)], fill=(4, 4, 5, 255), width=8)
    full.alpha_composite(beam(0.20))
    return full

def door_layer(open_amt):
    lay = canvas(); d = ImageDraw.Draw(lay)
    x0, x1, y0, y1 = 790, 930, 480, VY
    d.rectangle([x0 - 8, y0 - 8, x1 + 8, y1], fill=(16, 16, 19, 255))
    if open_amt > 0:
        w = (x1 - x0) * open_amt
        glow = radial(x0 + w / 2, (y0 + y1) / 2, 380, (255, 226, 170), 0.5 * open_amt)
        lay.alpha_composite(glow)
        d = ImageDraw.Draw(lay)
        d.rectangle([x0, y0, x0 + w, y1], fill=(255, 232, 186, 255))
        # light spill on the floor
        spill = canvas(); ds = ImageDraw.Draw(spill)
        ds.polygon([(x0, y1), (x0 + w, y1), (x0 + w * 2.2 + 120, H), (x0 - 80, H)], fill=(255, 226, 170, int(70 * open_amt)))
        lay.alpha_composite(spill.filter(ImageFilter.GaussianBlur(30)))
        d = ImageDraw.Draw(lay)
        d.rectangle([x0 + w, y0, x1, y1], fill=(22, 21, 24, 255))
    else:
        d.rectangle([x0, y0, x1, y1], fill=(22, 21, 24, 255))
        d.line([(x1 - 22, 680), (x1 - 12, 680)], fill=rgba(GOLD, 200), width=4)
    return lay

def table_layer():
    lay = canvas()
    wd = wood((W, H - VY), (40, 28, 19))
    mask = aa((W, H - VY), lambda d, k: d.polygon([((540 - 150) * k, 0), ((540 + 150) * k, 0), ((540 + 720) * k, (H - VY) * k), ((540 - 720) * k, (H - VY) * k)], fill=(255, 255, 255, 255)))
    lay.paste(wd, (0, VY), mask.split()[3])
    d = ImageDraw.Draw(lay)
    d.line([(540 - 150, VY), (540 - 720, H)], fill=rgba(GOLD, 170), width=3)  # gold edge on lit side
    sheen = canvas(); ds = ImageDraw.Draw(sheen)
    ds.polygon([(470, VY), (560, VY), (300, H), (40, H)], fill=rgba(WARM, 40))
    lay.alpha_composite(sheen.filter(ImageFilter.GaussianBlur(40)))
    return lay

CHAIR_P = [0.08, 0.22, 0.40]
def chair_pos(p, side):
    y = VY + p * (H - VY) * 0.75
    sc = lerp(0.45, 1.7, p)
    x = 540 + side * (thalf(y) + 30 * sc)
    return x, y, sc

def chairs_layer():
    lay = canvas()
    def f(d, k):
        for p in CHAIR_P:
            for side in (-1, 1):
                x, y, sc = chair_pos(p, side)
                d.rounded_rectangle([(x - 40 * sc) * k, (y - 120 * sc) * k, (x + 40 * sc) * k, (y + 10 * sc) * k], radius=12 * sc * k, fill=(14, 12, 12, 255))
                d.line([((x - 38 * sc) * k, (y - 118 * sc) * k), ((x - 38 * sc) * k, (y + 5 * sc) * k)], fill=rgba(GOLD, 90), width=int(2 * k))
    lay.alpha_composite(aa((W, H), f))
    return lay

def seated(p, side, alpha=1.0, turn=0.0):
    """A guest's bust sitting in a chair, optionally turning toward the head."""
    x, y, sc = chair_pos(p, side)
    s = 16 * sc
    lay = aa((W, H), lambda d, k: bust(d, x - side * turn * 6 * sc, y - 13 * s + 2 * s, s, (8, 8, 10, int(255 * alpha)), k, shirt=False))
    return lay

def man_far(dy=0):
    return rim(lambda d, k, fill: bust(d, 540, 700 + dy, 26, fill, k))

CACHE = {}
def cached(key, fn):
    if key not in CACHE: CACHE[key] = fn()
    return CACHE[key]

def room(door=0.0, man=True, man_dy=0):
    base = cached("room", room_base).copy()
    base.alpha_composite(door_layer(door))
    if man: base.alpha_composite(cached(("man_far", man_dy), lambda: man_far(man_dy)))
    base.alpha_composite(cached("table", table_layer))
    base.alpha_composite(cached("chairs", chairs_layer))
    return base

# ---------- scenes: fn(u, t) -> RGBA ----------
def s_wide(u, t):
    im = dust(room(), t)
    return zoom(im, lerp(1.0, 1.07, u), cy=0.42)

def studio_bg(glow_x=200):
    bg = vgrad((24, 22, 24), (8, 8, 10))
    bg.alpha_composite(radial(glow_x, 700, 900, WARM, 0.18))
    bg.alpha_composite(beam(0.16))
    return bg

def s_medium(u, t):
    bg = dust(cached("studio", studio_bg).copy(), t)
    bg.alpha_composite(cached("bigbust", lambda: rim(lambda d, k, f: bust(d, 560, 380, 92, f, k), off=(-12, -4), blur=12)))
    return zoom(bg, lerp(1.0, 1.08, u), cy=0.35)

def s_chairs(u, t):
    def base():
        im = canvas((9, 9, 11, 255))
        im.alpha_composite(radial(380, 800, 1100, WARM, 0.10))
        tab = wood((330, 1500), (38, 27, 18))
        im.alpha_composite(tab, (180, 120))
        d = ImageDraw.Draw(im); d.rectangle([180, 120, 510, 1620], outline=rgba(GOLD, 120), width=3)
        return im
    im = cached("chairs_top", base).copy()
    d = ImageDraw.Draw(im)
    for i in range(9):
        y = 150 + i * 160
        on = ease((u * 1.4 - i * 0.08) / 0.12)
        d.rounded_rectangle([600, y, 840, y + 120], radius=30, fill=(18, 15, 14, 255))
        d.rounded_rectangle([830, y + 6, 880, y + 114], radius=18, fill=(14, 12, 11, 255))
        if on > 0:
            d.rounded_rectangle([600, y, 840, y + 120], radius=30, outline=rgba(GOLD, int(230 * on)), width=5)
    return zoom(im, lerp(1.04, 1.0, u), dy=lerp(-20, 20, u))

def tabletop(seed_key="tt"):
    def mk():
        im = wood((W, H), (42, 30, 20))
        im.alpha_composite(radial(150, 500, 1300, WARM, 0.22))
        return im
    return cached(seed_key, mk).copy()

def s_folder(u, t):
    im = tabletop()
    c = ease(u / 0.6)  # closing progress
    def f(d, k):
        x0, y0, x1, y1 = 260, 420, 820, 1100
        d.rectangle([x0 * k, y0 * k, x1 * k, y1 * k], fill=(26, 16, 12, 255))  # back cover
        d.rectangle([(x0 + 30) * k, (y0 + 30) * k, (x1 - 30) * k, (y1 - 30) * k], fill=(214, 206, 190, 255))  # paper
        for i in range(9):
            yy = y0 + 90 + i * 55
            d.line([((x0 + 70) * k, yy * k), ((x1 - 70 - (i % 3) * 60) * k, yy * k)], fill=(150, 142, 130, 255), width=int(5 * k))
        # cover swinging shut from the left edge (perspective squash)
        hinge = x1
        px = lerp(x0 - (x1 - x0), x0, c)  # free edge
        lift = math.sin(c * math.pi) * 60
        d.polygon([(hinge * k, y0 * k), (px * k, (y0 - lift) * k), (px * k, (y1 + lift) * k), (hinge * k, y1 * k)], fill=(34, 22, 16, 255))
        d.line([(hinge * k, y0 * k), (hinge * k, y1 * k)], fill=rgba(GOLD, 200), width=int(4 * k))
        hx = px - 40 if c < 1 else x0 + 10
        hand(d, k, hx + 10, 780 + 160, 120, SKIN)
    im.alpha_composite(aa((W, H), f))
    if c < 1:
        im.alpha_composite(radial(540, 760, 500, (0, 0, 0), 0.25 * (1 - c)))
    return zoom(im, lerp(1.0, 1.05, u), cy=0.4)

PROFILE = [(0.00, 0.10), (0.10, 0.00), (0.32, -0.02), (0.48, 0.06), (0.56, 0.20), (0.58, 0.34), (0.66, 0.46), (0.60, 0.50),
           (0.60, 0.58), (0.63, 0.62), (0.59, 0.66), (0.60, 0.74), (0.55, 0.80), (0.46, 0.82), (0.42, 0.92), (0.40, 1.05),
           (0.70, 1.15), (0.95, 1.30), (1.05, 1.8), (-0.8, 1.8), (-0.65, 1.25), (-0.25, 1.10), (-0.15, 0.95), (-0.12, 0.70),
           (-0.15, 0.45), (-0.10, 0.25)]
def profile(d, k, cx, top, s, fill, mirror=True):
    pts = [((cx + (-x if mirror else x) * s) * k, (top + y * s) * k) for x, y in PROFILE]
    d.polygon(pts, fill=fill)

def s_glass(u, t):
    def base():
        bg = vgrad((26, 24, 26), (10, 10, 12))
        bg.alpha_composite(radial(120, 600, 900, WARM, 0.2))
        bg.alpha_composite(rim(lambda d, k, f: profile(d, k, 780, 330, 560, f), off=(-10, -4), blur=10))
        tb = wood((W, 700), (38, 27, 18)); bg.alpha_composite(tb, (0, 1220))
        d = ImageDraw.Draw(bg); d.line([(0, 1220), (W, 1220)], fill=rgba(GOLD, 120), width=3)
        return bg
    im = cached("glass_bg", base).copy()
    amp = math.exp(-4 * u)
    def f(d, k):
        cx, top, bot, wtop = 300, 760, 1230, 880
        d.polygon([((cx - 120) * k, top * k), ((cx + 120) * k, top * k), ((cx + 100) * k, bot * k), ((cx - 100) * k, bot * k)], fill=(200, 210, 220, 40))
        d.polygon([((cx - 114) * k, wtop * k), ((cx + 114) * k, wtop * k), ((cx + 100) * k, (bot - 6) * k), ((cx - 100) * k, (bot - 6) * k)], fill=(120, 140, 160, 60))
        d.ellipse([(cx - 114) * k, (wtop - 14) * k, (cx + 114) * k, (wtop + 14) * k], fill=(170, 185, 200, 90))
        for i in range(4):
            ph = (t * 1.6 + i * 0.25) % 1.0
            rr = ph * 110
            a = int(200 * amp * (1 - ph))
            if a > 4:
                d.ellipse([(cx - rr) * k, (wtop - rr * 0.12) * k, (cx + rr) * k, (wtop + rr * 0.12) * k], outline=rgba(WARM, a), width=int(3 * k))
        d.line([((cx - 120) * k, top * k), ((cx - 100) * k, bot * k)], fill=rgba(WARM, 150), width=int(4 * k))
        d.line([((cx + 120) * k, top * k), ((cx + 100) * k, bot * k)], fill=(255, 255, 255, 50), width=int(3 * k))
    im.alpha_composite(aa((W, H), f))
    return zoom(im, lerp(1.0, 1.06, u), cy=0.45)

def s_paper(u, t):
    im = tabletop("tt2")
    p = ease(u / 0.85)
    py = lerp(980, -560, p)
    def f(d, k):
        x0, x1 = 300, 780
        d.polygon([(x0 * k, py * k), (x1 * k, (py - 30) * k), ((x1 + 20) * k, (py + 640) * k), ((x0 + 20) * k, (py + 670) * k)], fill=(222, 214, 198, 255))
        for i in range(8):
            yy = py + 80 + i * 60
            d.line([((x0 + 60) * k, (yy - 2) * k), ((x1 - 80 - (i % 3) * 50) * k, (yy - 6) * k)], fill=(150, 142, 128, 255), width=int(5 * k))
        push = min(py + 700, 1250)  # fingertips follow the paper's bottom edge
        hy = push if u < 0.5 else lerp(push, 2100, ease((u - 0.5) / 0.35))
        hand(d, k, 560, hy + 120, 120, SKIN)
    im.alpha_composite(aa((W, H), f))
    return im

def bokeh_bg(t, shift=0):
    def mk():
        im = canvas((8, 9, 14, 255)); d = ImageDraw.Draw(im)
        rng = random.Random(4)
        for _ in range(60):
            x, y, r = rng.uniform(-200, W + 200), rng.uniform(100, 1300), rng.uniform(18, 60)
            c = rng.choice([(255, 200, 120), (255, 230, 190), (160, 190, 255), (255, 160, 90)])
            d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(c, rng.randint(25, 70)))
        return im.filter(ImageFilter.GaussianBlur(6))
    b = cached("bokeh", mk)
    out = canvas((8, 9, 14, 255)); out.alpha_composite(b, (int(shift), 0))
    return out

def s_lean(u, t):
    im = bokeh_bg(t, shift=lerp(40, -60, u))
    fig = cached("lean_fig", lambda: rim(lambda d, k, f: (bust(d, 540, 420, 82, f, k),
        d.polygon([(470 * k, 1240 * k), (540 * k, 1040 * k), (610 * k, 1240 * k), (575 * k, 1250 * k), (540 * k, 1110 * k), (505 * k, 1250 * k)], fill=rgba(GOLD, 255) if f[:3] == GOLD else (20, 18, 18, 255))), off=(-10, -4), blur=10))
    ang = lerp(0, -4.5, ease(u / 0.5))
    fr = fig.rotate(ang, resample=Image.BICUBIC, center=(540, 1700))
    im.alpha_composite(fr, (int(lerp(-20, 30, u)), int(lerp(0, 30, ease(u / 0.5)))))
    return zoom(im, 1.03)

def s_over_shoulder(u, t):
    def base():
        bg = vgrad((22, 20, 22), (10, 10, 12))
        bg.alpha_composite(radial(700, 600, 700, WARM, 0.22))
        tb = wood((W, 800), (36, 25, 17)); bg.alpha_composite(tb, (0, 1000))
        return bg
    im = cached("ots_bg", base).copy()
    arm = math.sin(t * 5.5) * 18 + math.sin(t * 2.3) * 10
    other = canvas()
    def fo(d, k):
        bust(d, 720, 470, 38, (30, 28, 30, 255), k, shirt=False)
        ax, ay = 720 - 110, 650
        ex, ey = ax - 90, ay + 120
        hx, hy = ex + 40 + arm, ey - 110 - arm
        d.line([(ax * k, ay * k), (ex * k, ey * k), (hx * k, hy * k)], fill=(30, 28, 30, 255), width=int(34 * k), joint="curve")
        d.ellipse([(hx - 22) * k, (hy - 22) * k, (hx + 22) * k, (hy + 22) * k], fill=(30, 28, 30, 255))
    other.alpha_composite(aa((W, H), fo))
    im.alpha_composite(rim(lambda d, k, f: bust(d, 720, 470, 38, f, k, shirt=False), off=(4, -3), blur=6, color=WARM, strength=140))
    im.alpha_composite(other)
    nod = math.sin(ease((u - 0.45) / 0.3) * math.pi) * 28
    im.alpha_composite(aa((W, H), lambda d, k: bust(d, 230, 760 + nod, 95, rgba(BLACK), k, shirt=False)))
    return zoom(im, lerp(1.0, 1.04, u))

def s_watch(u, t):
    def base():
        bg = vgrad((20, 18, 18), (8, 8, 9)); bg.alpha_composite(radial(300, 500, 1000, WARM, 0.18))
        def f(d, k):
            cx, cy, r = 540, 760, 340
            d.rounded_rectangle([(cx - 190) * k, (cy - 760) * k, (cx + 190) * k, (cy + 760) * k], radius=40 * k, fill=(16, 14, 14, 255))  # strap
            d.ellipse([(cx - r - 30) * k, (cy - r - 30) * k, (cx + r + 30) * k, (cy + r + 30) * k], fill=(120, 112, 100, 255))
            d.ellipse([(cx - r - 12) * k, (cy - r - 12) * k, (cx + r + 12) * k, (cy + r + 12) * k], fill=(60, 56, 50, 255))
            d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=(14, 14, 16, 255))
            for i in range(60):
                a = i / 60 * 2 * math.pi
                l = 46 if i % 5 == 0 else 16; w = 10 if i % 5 == 0 else 3
                r0 = r - 24
                d.line([((cx + math.sin(a) * r0) * k, (cy - math.cos(a) * r0) * k), ((cx + math.sin(a) * (r0 - l)) * k, (cy - math.cos(a) * (r0 - l)) * k)], fill=rgba(GOLD, 255 if i % 5 == 0 else 140), width=int(w * k))
            d.line([(cx * k, cy * k), ((cx + 150) * k, (cy - 110) * k)], fill=(200, 196, 188, 255), width=int(14 * k))  # hour
            d.line([(cx * k, cy * k), ((cx - 60) * k, (cy - 250) * k)], fill=(200, 196, 188, 255), width=int(9 * k))  # minute
        bg.alpha_composite(aa((W, H), f))
        bg.alpha_composite(radial(380, 560, 420, (255, 255, 255), 0.07))
        return bg
    im = cached("watch", base).copy()
    sec = math.floor(t) + ease((t % 1) / 0.12)
    a = (sec + 12) / 60 * 2 * math.pi
    cx, cy = 540, 760
    def f(d, k):
        d.line([((cx - math.sin(a) * 60) * k, (cy + math.cos(a) * 60) * k), ((cx + math.sin(a) * 300) * k, (cy - math.cos(a) * 300) * k)], fill=rgba(GOLD), width=int(5 * k))
        d.ellipse([(cx - 14) * k, (cy - 14) * k, (cx + 14) * k, (cy + 14) * k], fill=rgba(GOLD))
    im.alpha_composite(aa((W, H), f))
    b = lerp(14, 0, ease(u / 0.35))
    if b > 0.3:
        small = im.resize((W // 3, H // 3)).filter(ImageFilter.GaussianBlur(b / 3))
        im = small.resize((W, H), Image.BILINEAR)
    return zoom(im, lerp(1.0, 1.06, u), cy=0.4)

def back_fig(d, k, cx, top, s, fill):
    cx, top, s = cx * k, top * k, s * k
    d.ellipse([cx - s, top, cx + s, top + 2.5 * s], fill=fill)
    d.rectangle([cx - 0.55 * s, top + 2.0 * s, cx + 0.55 * s, top + 3.4 * s], fill=fill)
    d.rounded_rectangle([cx - 3.3 * s, top + 3.0 * s, cx + 3.3 * s, top + 6 * s], radius=1.5 * s, fill=fill)
    d.polygon([(cx - 3.3 * s, top + 4 * s), (cx + 3.3 * s, top + 4 * s), (cx + 2.7 * s, top + 14 * s), (cx - 2.7 * s, top + 14 * s)], fill=fill)
    d.rectangle([cx - 2.2 * s, top + 13 * s, cx - 0.25 * s, top + 24 * s], fill=fill)
    d.rectangle([cx + 0.25 * s, top + 13 * s, cx + 2.2 * s, top + 24 * s], fill=fill)

def s_stand(u, t):
    def base():
        bg = canvas((8, 8, 10, 255))
        win = city_window((W - 120, 1300), seed=9, lit=1.0); bg.alpha_composite(win, (60, 120))
        d = ImageDraw.Draw(bg)
        for x in (60, 60 + (W - 120) // 3, 60 + 2 * (W - 120) // 3, W - 60):
            d.line([(x, 120), (x, 1420)], fill=(4, 4, 5, 255), width=14)
        for y in (120, 700, 1420): d.line([(60, y), (W - 60, y)], fill=(4, 4, 5, 255), width=14)
        bg.alpha_composite(beam(0.14))
        return bg
    im = cached("stand_bg", base).copy()
    fig = cached("stand_fig", lambda: rim(lambda d, k, f: back_fig(d, k, 540, 330, 62, f), off=(-9, -3), blur=9))
    rise = lerp(420, 0, ease(u / 0.45))
    im.alpha_composite(fig, (0, int(rise)))
    return zoom(im, 1.06, cy=0.5, dy=lerp(60, -40, u))

def s_phone(u, t):
    im = tabletop("tt3")
    phase = (t % 1.3)
    buzz = 1.0 if phase < 0.45 else 0.0
    jx = (math.sin(t * 160) * 6) * buzz; jy = (math.cos(t * 130) * 4) * buzz
    cx, cy = 470 + jx, 760 + jy
    if buzz:
        im.alpha_composite(radial(cx, cy, 460, (190, 210, 255), 0.35))
    def f(d, k):
        d.rounded_rectangle([(cx - 160) * k, (cy - 320) * k, (cx + 160) * k, (cy + 320) * k], radius=40 * k, fill=(14, 14, 16, 255))
        d.rounded_rectangle([(cx - 160) * k, (cy - 320) * k, (cx + 160) * k, (cy + 320) * k], radius=40 * k, outline=(70, 70, 76, 255), width=int(4 * k))
        d.ellipse([(cx - 90) * k, (cy - 270) * k, (cx - 40) * k, (cy - 220) * k], outline=(60, 60, 66, 255), width=int(4 * k))
        if buzz:
            for side in (-1, 1):
                for i in range(3):
                    r = 200 + i * 40
                    d.arc([(cx + side * 0 - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], 330 if side > 0 else 150, 30 if side > 0 else 210, fill=rgba(WARM, 150 - i * 40), width=int(5 * k))
        hand(d, k, 830, 900, 115, SKIN)
    im.alpha_composite(aa((W, H), f))
    return zoom(im, lerp(1.0, 1.04, u), cy=0.4)

def walker(x, y, s, alpha):
    return aa((W, H), lambda d, k: back_fig(d, k, x, y, s, (6, 6, 8, int(255 * alpha))))

def s_door(u, t):
    o = ease(u / 0.22) * (1 - ease((u - 0.78) / 0.18))
    im = room(door=o)
    im.alpha_composite(walker(960, 560, 12.5, 1.0))  # him holding the door
    wp = ease((u - 0.2) / 0.5)
    if 0.2 < u < 0.78:
        x = lerp(700, 870, wp); y = lerp(620, 520, wp); s = lerp(14, 11.5, wp)
        im.alpha_composite(walker(x, y, s, 1 - ease((wp - 0.75) / 0.25)))
    return dust(zoom(im, 1.1, cx=0.7, cy=0.4), t)

def s_sit(u, t):
    def base():
        bg = studio_bg(160)
        tb = wood((W, 760), (38, 27, 18)); bg.alpha_composite(tb, (0, 1160))
        d = ImageDraw.Draw(bg); d.line([(0, 1160), (W, 1160)], fill=rgba(GOLD, 140), width=3)
        return bg
    im = dust(cached("sit_bg", base).copy(), t)
    fig = cached("sit_fig", lambda: rim(lambda d, k, f: bust(d, 540, 300, 68, f, k), off=(-10, -4), blur=10))
    lay = canvas(); lay.alpha_composite(fig, (0, int(lerp(-90, 0, ease(u / 0.35)))))
    # table hides the lower body
    cut = canvas(); cut.paste(lay.crop((0, 0, W, 1160)), (0, 0))
    im.alpha_composite(cut)
    im.alpha_composite(aa((W, H), lambda d, k: hand(d, k, 640, 1260, 110, SKIN)))
    return zoom(im, lerp(1.0, 1.08, u), cy=0.35)

def s_overhead_glow(u, t):
    def base():
        im = canvas((8, 8, 10, 255))
        im.alpha_composite(wood((440, 1500), (38, 27, 18)), (320, 200))
        d = ImageDraw.Draw(im)
        for i in range(6):
            y = 380 + i * 220
            for x in (220, 780):
                d.rounded_rectangle([x, y, x + 80, y + 120], radius=20, fill=(20, 17, 15, 255))
        return im
    im = cached("ovh", base).copy()
    g = ease(u)
    im.alpha_composite(radial(540, 300, lerp(250, 1500, g), WARM, lerp(0.35, 0.5, g)))
    def f(d, k):
        d.ellipse([440 * k, 90 * k, 640 * k, 230 * k], fill=rgba(BLACK))  # shoulders from above
        d.ellipse([495 * k, 105 * k, 585 * k, 205 * k], fill=(20, 18, 18, 255))  # head
    im.alpha_composite(aa((W, H), f))
    return zoom(im, lerp(1.08, 1.0, u), cy=0.3)

def s_enter(u, t):
    o = ease(u / 0.15) * (1 - ease((u - 0.85) / 0.15))
    im = room(door=o)
    seats = [(0.08, -1), (0.08, 1), (0.22, -1), (0.22, 1), (0.40, 1)]
    for i, (p, side) in enumerate(seats):
        a = ease((u - 0.12 - i * 0.12) / 0.15)
        if a > 0: im.alpha_composite(seated(p, side, a))
    for i in range(2):
        wp = ease((u - i * 0.25) / 0.35)
        if 0 < wp < 1:
            im.alpha_composite(walker(lerp(860, 760, wp), lerp(530, 600, wp), lerp(11.5, 13.5, wp), 1 - ease((wp - 0.7) / 0.3)))
    return dust(zoom(im, lerp(1.05, 1.12, u), cy=0.45), t)

def s_final(u, t):
    im = room()
    turn = ease((u - 0.2) / 0.4)
    for p, side in [(0.08, -1), (0.08, 1), (0.22, -1), (0.22, 1), (0.40, 1)]:
        im.alpha_composite(seated(p, side, 1.0, turn))
    im.alpha_composite(radial(540, 760, lerp(200, 420, u), WARM, 0.25))
    return dust(zoom(im, lerp(1.12, 1.55, ease(u)), cy=0.4), t)

# ---------- timeline ----------
SENT_START = {}
for w in WORDS: SENT_START.setdefault(w["sent"], w["s"])
def sstart(i): return max(0, SENT_START[i] - 0.18)
w14 = [w for w in WORDS if w["sent"] == 14]
split14 = next(w["s"] for w in w14 if w["w"].lower() == "and") - 0.1
SCENES = [(0, sstart(1), s_wide), (sstart(1), sstart(2), s_medium), (sstart(2), sstart(3), s_chairs),
          (sstart(3), sstart(4), s_folder), (sstart(4), sstart(5), s_glass), (sstart(5), sstart(6), s_paper),
          (sstart(6), sstart(7), s_lean), (sstart(7), sstart(8), s_over_shoulder), (sstart(8), sstart(9), s_watch),
          (sstart(9), sstart(10), s_stand), (sstart(10), sstart(11), s_phone), (sstart(11), sstart(12), s_door),
          (sstart(12), sstart(14), s_sit), (sstart(14), split14, s_overhead_glow), (split14, sstart(15), s_enter),
          (sstart(15), END_T, s_final)]

def scene_frame(t):
    for i, (a, b, fn) in enumerate(SCENES):
        if a <= t < b or (i == len(SCENES) - 1 and t >= a):
            u = (t - a) / (b - a); img = fn(u, t - a)
            XF = 0.2
            if i > 0 and t - a < XF:  # crossfade from previous scene
                pa, pb, pfn = SCENES[i - 1]
                prev = pfn(min(1.0, (t - pa) / (pb - pa)), t - pa)
                img = Image.blend(prev, img, (t - a) / XF)
            return img
    return SCENES[-1][2](1.0, 0)

# ---------- captions ----------
TOKENS = re.findall(r"[\w']+[,.?!]?", open(f"{D}/narration.txt").read())
assert len(TOKENS) == len(WORDS), (len(TOKENS), len(WORDS))
NUMW = {"One,", "Two,", "Three,", "Four,", "Five,", "Six,", "Seven,", "Eight,", "Nine,"}
chunks, cur = [], []
for i, tok in enumerate(TOKENS):
    cur.append(i)
    if tok[-1] in ",.?!" and tok not in NUMW:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
GROUPS = []
for c in chunks:
    n = math.ceil(len(c) / 4)
    size = math.ceil(len(c) / n)
    for j in range(0, len(c), size): GROUPS.append(c[j:j + size])

CAP_FONT = ImageFont.truetype(F_BLACK, 84)
def caption_layer(t):
    lay = canvas()
    if t >= END_T - 0.05: return lay
    gi = None
    for k, g in enumerate(GROUPS):
        if WORDS[g[0]]["s"] - 0.05 <= t: gi = k
    if gi is None: return lay
    g = GROUPS[gi]
    if gi + 1 == len(GROUPS) and t > WORDS[g[-1]]["e"] + 0.6: return lay
    words = [TOKENS[i].upper().rstrip(",.?!") for i in g]
    d = ImageDraw.Draw(lay)
    sp = 24
    widths = [d.textlength(w, font=CAP_FONT) for w in words]
    lines, line, lw = [], [], 0
    for idx, wdt in zip(g, widths):
        if line and lw + sp + wdt > 960: lines.append(line); line, lw = [], 0
        line.append((idx, wdt)); lw += wdt + (sp if len(line) > 1 else 0)
    lines.append(line)
    y = 1430 - (len(lines) - 1) * 55
    for ln in lines:
        total = sum(w for _, w in ln) + sp * (len(ln) - 1)
        x = (W - total) / 2
        for idx, wdt in ln:
            word = TOKENS[idx].upper().rstrip(",.?!")
            active = WORDS[idx]["s"] - 0.03 <= t < (WORDS[idx + 1]["s"] if idx + 1 < len(WORDS) else 1e9)
            col = rgba(GOLD) if active else (255, 255, 255, 255)
            d.text((x, y), word, font=CAP_FONT, fill=col, stroke_width=9, stroke_fill=(0, 0, 0, 255), anchor="lm")
            x += wdt + sp
        y += 110
    return lay

HOOK_FONT = ImageFont.truetype(F_BLACK, 150)
def hook_layer(t):
    lay = canvas()
    if t > 2.6: return lay
    a = min(1, t / 0.15) * (1 - ease((t - 2.3) / 0.3))
    sc = lerp(1.15, 1.0, ease(t / 0.25))
    tmp = canvas(); d = ImageDraw.Draw(tmp)
    d.text((W / 2, 480), HOOK[0], font=HOOK_FONT, fill=(255, 255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0, 255), anchor="mm")
    d.text((W / 2, 650), HOOK[1], font=HOOK_FONT, fill=rgba(GOLD), stroke_width=10, stroke_fill=(0, 0, 0, 255), anchor="mm")
    if sc != 1: tmp = zoom(tmp, sc, cy=0.3)
    if a < 1:
        al = tmp.split()[3].point(lambda v: int(v * a)); tmp.putalpha(al)
    lay.alpha_composite(tmp)
    return lay

def wrap(text, font, maxw, d):
    out, line = [], ""
    for w in text.split():
        test = (line + " " + w).strip()
        if d.textlength(test, font=font) > maxw and line: out.append(line); line = w
        else: line = test
    out.append(line); return out

END_FONT = ImageFont.truetype(F_BLACK, 132)
TAG_FONT = ImageFont.truetype(F_BOLD, 40)
def endcard(t):
    a = ease((t - END_T) / 0.25)
    im = canvas((5, 5, 6, 255))
    im.alpha_composite(radial(540, 800, 900, WARM, 0.08))
    d = ImageDraw.Draw(im)
    lines = wrap(END_TEXT, END_FONT, 940, d)
    y = 820 - (len(lines) - 1) * 80
    for i, ln in enumerate(lines):
        col = rgba(GOLD) if ln.endswith("YOU.") or "TREATING" in ln else (255, 255, 255, 255)
        d.text((W / 2, y), ln, font=END_FONT, fill=col, anchor="mm")
        y += 160
    tag = "T H E   S I L E N T   C O D E"
    d.text((W / 2, 1760), tag, font=TAG_FONT, fill=(170, 150, 110, 255), anchor="mm")
    d.line([(440, 1705), (640, 1705)], fill=rgba(GOLD, 160), width=2)
    return im, a

# ---------- finishing ----------
yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.55 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2), 0, 1) ** 2.2)[..., None].astype(np.float32)
GRAIN = [np.random.default_rng(s).normal(0, 5, (H, W, 1)).astype(np.float32) for s in range(6)]
del yy, xx

def frame(fi):
    t = fi / FPS
    if t >= END_T:
        ec, a = endcard(t)
        img = scene_frame(END_T - 0.01) if a < 1 else ec
        if a < 1: img = Image.blend(img, ec, a)
    else:
        img = scene_frame(t)
    arr = np.asarray(img.convert("RGB"), np.float32)
    if t < END_T: arr = arr * VIG
    arr = arr + GRAIN[fi % 6]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    img.alpha_composite(hook_layer(t))
    img.alpha_composite(caption_layer(t))
    return img.convert("RGB")

def render(start, end, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-tune", "film", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(start, end):
        p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    mode = sys.argv[2]
    if mode == "still":
        for tt in sys.argv[3:]:
            frame(int(float(tt) * FPS)).save(f"{D}/still_{tt}.png")
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4])
        render(a, b, sys.argv[5])
