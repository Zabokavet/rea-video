"""Scene definitions for the 20 Bible Stories Shorts. Each video: 4 scenes, each starting at a phrase of the narration."""
import math, random
from PIL import Image, ImageDraw
from sil import *

G = 1470   # main feet line


# ---------------- shared builders ----------------
def land(sky, sun, kind="hills", seed=1, hz=1160, sun_r=70, cl=0.5, ry=0.12, gy=G + 10, grass=1.0, mid_col=None, near_col=None, mtn=True, birds_n=None):
    if birds_n is None: birds_n = 4 if sky in ("dawn", "golden", "dusk") and seed % 3 else 0
    st = Stage(sky, sun=sun, sun_r=sun_r, horizon=hz, seed=seed)
    if kind == "desert":
        st.static(0.12, mountains(hz + 10, 80, seed, 0.12, rough=0.4))
        st.static(0.35, dunes(hz + 80, 40, seed + 1, 0.35))
        st.static(0.6, dunes(hz + 190, 45, seed + 2, 0.6, col=mid_col))
    else:
        if mtn: st.static(0.12, mountains(hz - 10, 150, seed, 0.12))
        st.static(0.32, mountains(hz + 70, 70, seed + 1, 0.32, rough=0.45, col=mid_col))
        st.static(0.6, ground(hz + 190, 0.6, amp=28, seed=seed + 2, grass=0.5, col=mid_col))
    st.static(1.0, ground(gy, 1.0, amp=14, seed=seed + 4, grass=grass, col=near_col))
    if cl: st.dyn(0.05, clouds(alpha=cl, seed=seed))
    if ry: st.dyn(0.1, rays(ry))
    st.fx.append(motes("dust", 60, region=(0, 700, W, H)))
    if birds_n: st.dyn(0.2, birds(birds_n, y=random.Random(seed).uniform(420, 700), speed=35, scale=1.0, seed=seed))
    return st


def glow_at(x, y, r, alpha=0.5, col=None, depth=1.0, pulse=0.0, grow=None):
    def fn(c):
        k = ("glowat", x, y, r, alpha, col)
        if k not in c.stage.cache: c.stage.cache[k] = radial((int(2 * r), int(2 * r)), r, r, r, col or c.sky["sun"], alpha, 1.6)
        g = c.stage.cache[k]; a = (1 - pulse * (0.5 + 0.5 * math.sin(c.T * 3))) * (grow(c) if grow else 1)
        if a < 0.999: g = g.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * max(0, a))))
        xx = x(c) if callable(x) else x; yy = y(c) if callable(y) else y
        c.img.alpha_composite(g, (int(xx + c.ox(depth) - r), int(yy - r)))
    return fn


def poly_dyn(pts_fn, col, depth=1.0):
    def fn(c):
        pts = pts_fn(c)
        if not pts: return
        d = ImageDraw.Draw(c.img); ox = c.ox(depth)
        for p, cc in pts:
            d.polygon([(x + ox, y) for x, y in p], fill=rgba(cc) if len(cc) == 3 else cc)
    return fn


def rocks(cx, base, n=7, s=1.0, seed=3):
    r = random.Random(seed); S = []
    for i in range(n):
        x = cx + r.uniform(-170, 170) * s; w = r.uniform(60, 130) * s; h = r.uniform(50, 120) * s
        y = base - (0 if i < n * 0.6 else r.uniform(40, 90) * s)
        S.append(("poly", [(x - w / 2, y), (x - w * 0.45, y - h * 0.7), (x - w * 0.1, y - h), (x + w * 0.35, y - h * 0.85), (x + w / 2, y - h * 0.3), (x + w * 0.45, y)]))
    return S


def house_shapes(w, h, door=True):
    S = [("rect", (-w / 2, -h, w / 2, 0)), ("rect", (-w / 2 - 8, -h - 12, w / 2 + 8, -h))]
    return S


def house(x, y, w, h, depth=1.0, win=True, glow=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); xx = x + c.ox(depth); col = rgba(c.stage.haze(depth) if depth < 0.95 else DARK)
        d.rectangle([xx - w / 2 - 10, y - h - 14, xx + w / 2 + 10, y - h], fill=col)
        d.rectangle([xx - w / 2, y - h, xx + w / 2, y], fill=col)
        d.line([(xx - w / 2 - 10, y - h - 16), (xx + w / 2 + 10, y - h - 16)], fill=rgba(c.rim, 160), width=3)
        if win:
            g = rgba((255, 190, 100), int(230 * glow))
            d.rectangle([xx - w * 0.3, y - h * 0.7, xx - w * 0.1, y - h * 0.45], fill=g)
            d.rectangle([xx + w * 0.12, y - h * 0.55, xx + w * 0.32, y], fill=rgba((40, 26, 18)))
    return fn


def table(x, y, w, depth=1.0):
    return actor(lambda c: [("rect", (-w / 2, -14, w / 2, 0)), ("rect", (-w / 2 + 12, 0, -w / 2 + 26, 110)), ("rect", (w / 2 - 26, 0, w / 2 - 12, 110))], x, y, depth, glow=0.2)


def lamp(x, y, s=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); xx = x + c.ox(1.0)
        k = ("lampglow", x, y)
        if k not in c.stage.cache: c.stage.cache[k] = radial((900, 900), 450, 450, 450, (255, 170, 80), 0.45, 1.5)
        fl = 0.9 + 0.1 * math.sin(c.T * 11) * math.sin(c.T * 6.1)
        g = c.stage.cache[k].copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * fl)))
        c.img.alpha_composite(g, (int(xx - 450), int(y - 470)))
        d.ellipse([xx - 34 * s, y - 14 * s, xx + 34 * s, y + 8 * s], fill=rgba(DARK))
        fh = (26 + 4 * math.sin(c.T * 13)) * s
        d.polygon([(xx + 22 * s, y - 8 * s), (xx + 30 * s, y - 8 * s - fh), (xx + 38 * s, y - 8 * s)], fill=(255, 220, 140, 255))
    return fn


def jar_row(xs, y, s, depth=1.0, fill=None):
    """Static row of jars; fill(c, i) -> 0..1 glowing gold level."""
    def fn(c):
        ox = c.ox(depth)
        for i, x in enumerate(xs):
            S = jar_shapes(0, -s * 0.5, s)
            stamp(c.img, S, x + ox, y, col=DARK, rim=c.rim, light=c.light, rimw=3, glow=0.2)
            if fill:
                lv = fill(c, i)
                if lv > 0.01:
                    d = ImageDraw.Draw(c.img); top = y - s * 0.05 - lv * s * 0.75
                    d.ellipse([x + ox - s * 0.36, top - s * 0.06, x + ox + s * 0.36, top + s * 0.06], fill=(255, 205, 90, int(230 * min(1, lv * 3))))
                    k = ("jarglow", s)
                    if k not in c.stage.cache: c.stage.cache[k] = radial((int(s * 2.4), int(s * 2.4)), s * 1.2, s * 1.2, s * 1.2, (255, 190, 80), 0.5, 1.6)
                    gl = c.stage.cache[k].copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * min(1, lv * 1.5))))
                    c.img.alpha_composite(gl, (int(x + ox - s * 1.2), int(y - s * 0.5 - s * 1.2)))
    return fn


def stream(x0, y0, x1, y1, on=lambda c: 1.0, w=10):
    def fn(c):
        a = on(c)
        if a <= 0.01: return
        d = ImageDraw.Draw(c.img); ox = c.ox(1.0)
        pts = []
        for i in range(21):
            f = i / 20; x = x0 + (x1 - x0) * f + math.sin(c.T * 9 + f * 8) * 2; y = y0 + (y1 - y0) * f ** 1.3
            pts.append((x + ox, y))
        d.line(pts, fill=(255, 214, 110, int(255 * a)), width=w, joint="curve")
        d.line(pts, fill=(255, 245, 200, int(200 * a)), width=max(2, w // 3), joint="curve")
        for j in range(6):
            ph = (c.T * 2 + j / 6) % 1
            d.ellipse([x1 + ox - 6 - ph * 40, y1 - 4 - ph * 30 * math.sin(j), x1 + ox + 6 - ph * 40 + 8, y1 + 4 - ph * 30 * math.sin(j)], fill=(255, 220, 130, int(200 * (1 - ph) * a)))
    return fn


def bricks_wall(x0, y, cols, rows_fn, bw=58, bh=30, depth=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); ox = c.ox(depth); rows = rows_fn(c); n = int(rows); fr = rows - n
        for r in range(n + 1):
            k = cols if r < n else int(cols * fr)
            for i in range(k):
                x = x0 + i * bw + (bw / 2 if r % 2 else 0) + ox; yy = y - (r + 1) * bh
                d.rectangle([x + 2, yy + 2, x + bw - 2, yy + bh - 2], fill=rgba(DARK))
                d.line([(x + 2, yy + 2), (x + bw - 2, yy + 2)], fill=rgba(c.rim, 120), width=2)
    return fn


def tower_dyn(x, y, levels=8, bw=120, bh=46, tilt=lambda c: 4.0, fall=lambda c: 0.0, depth=1.0, seed=2):
    r = random.Random(seed); offs = [r.uniform(-18, 18) for _ in range(levels)]
    def fn(c):
        d = ImageDraw.Draw(c.img); ox = c.ox(depth); a = math.radians(tilt(c)); fl = fall(c)
        for i in range(levels):
            cx = x + ox + offs[i] + math.sin(a) * (i + 0.5) * bh; cy = y - math.cos(a) * (i + 0.5) * bh
            if fl > 0:
                tt = max(0, fl * 1.6 - (levels - i) * 0.06)
                cx += tt * 260 * (1 + i * 0.12); cy += min(y - cy - bh / 2, tt * tt * 900); rot = a + tt * (1.5 + i * 0.2)
            else: rot = a
            w2, h2 = bw / 2 * (1 - i * 0.03), bh / 2
            pts = [(cx + dx * math.cos(rot) - dy * math.sin(rot), cy + dx * math.sin(rot) + dy * math.cos(rot)) for dx, dy in ((-w2, -h2), (w2, -h2), (w2, h2), (-w2, h2))]
            d.polygon(pts, fill=rgba(DARK)); d.line(pts[:2], fill=rgba(c.rim, 140), width=2)
    return fn


def walkers(specs, depth=1.0):
    """specs: list of (x_fn, y, h, pose dict, walk speed)."""
    return [person(x, y, h, depth, walk=wk, **pose) for x, y, h, pose, wk in specs]


def army(n, x0, x1, y, h, speed=30, depth=0.6, seed=4, face=1):
    r = random.Random(seed); men = [(r.uniform(x0, x1), y + r.uniform(-25, 25), h * r.uniform(0.9, 1.08), r.uniform(0, 6)) for _ in range(n)]
    men.sort(key=lambda m: m[1])
    def fn(c):
        col = c.stage.haze(depth)
        for x, yy, hh, ph in men:
            p = {"walk": c.T * 1.6 * 2 * math.pi + ph, "spear": True, "shield": True, "head": "helmet", "face": face}
            stamp(c.img, person_shapes(hh, p), x + c.ox(depth) + c.t * speed * face, yy, col=col, rim=c.rim, light=c.light, rimw=2, glow=0)
    return fn


def scrolls(cx, cy, n=9, rad=320, scatter=lambda c: 0.0, seed=5):
    r = random.Random(seed); it = [(r.uniform(0, 6.28), r.uniform(0.6, 1.1), r.uniform(-1, 1), r.uniform(0.7, 1.3)) for _ in range(n)]
    def fn(c):
        d = ImageDraw.Draw(c.img); sc = scatter(c)
        for a0, rr, sp, s in it:
            a = a0 + c.T * 0.35 * sp + sc * 3 * sp
            R = rad * rr * (1 + sc * 1.6)
            x = cx + math.cos(a) * R + c.ox(1.0); y = cy + math.sin(a) * R * 0.55 - sc * 200 * s
            ang = a * 0.7 + c.T * sp; w, h = 70 * s, 48 * s
            pts = [(x + dx * math.cos(ang) - dy * math.sin(ang), y + dx * math.sin(ang) + dy * math.cos(ang)) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
            d.polygon(pts, fill=(240, 214, 160, 235))
            for k in range(3):
                f = (k + 1) / 4
                p0 = (pts[0][0] + (pts[3][0] - pts[0][0]) * f, pts[0][1] + (pts[3][1] - pts[0][1]) * f)
                p1 = (pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)
                d.line([p0, p1], fill=(150, 110, 60, 200), width=2)
            d.line([pts[0], pts[3]], fill=(120, 80, 40, 255), width=6); d.line([pts[1], pts[2]], fill=(120, 80, 40, 255), width=6)
    return fn


def gold_path(pts_far, pts_near, grow=lambda c: 1.0, y_far=1180, y_near=H):
    """Glowing golden path revealed from near to far by grow(c)."""
    def fn(c):
        g = grow(c)
        if g <= 0.01: return
        k = ("gpath", pts_far, pts_near)
        if k not in c.stage.cache:
            lay = Image.new("RGBA", (W, H), (255, 214, 120, 0)); d = ImageDraw.Draw(lay)
            (fx, fw), (nx, nw) = pts_far, pts_near
            for i in range(10):
                f = 1 - i / 10
                d.polygon([(fx - fw * f / 2, y_far), (fx + fw * f / 2, y_far), (nx + nw * f / 2, y_near), (nx - nw * f / 2, y_near)], fill=(255, 214, 120, 40))
            c.stage.cache[k] = lay.filter(ImageFilter.GaussianBlur(6))
        lay = c.stage.cache[k]
        ycut = int(y_near - (y_near - y_far) * min(1, g))
        part = lay.crop((0, ycut, W, H))
        c.img.alpha_composite(part, (int(c.ox(1.0)), ycut))
    return fn


def shoots(xs, y, grow=lambda c: 1.0, s=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); g = grow(c); ox = c.ox(1.0)
        for i, x in enumerate(xs):
            gg = max(0, min(1, g * 1.4 - i * 0.06))
            if gg <= 0: continue
            hgt = 120 * s * gg; sway = math.sin(c.T * 1.5 + i) * 6 * gg
            d.line([(x + ox, y), (x + ox + sway, y - hgt)], fill=(90, 150, 60, 255), width=int(6 * s))
            for k in range(1, 4):
                if gg < k / 4: break
                yy = y - hgt * k / 4; L = 34 * s * gg; side = 1 if k % 2 else -1
                d.polygon([(x + ox + sway * k / 4, yy), (x + ox + sway * k / 4 + side * L, yy - L * 0.6), (x + ox + sway * k / 4 + side * L * 0.4, yy - 4)], fill=(120, 190, 80, 255))
    return fn


def season_tree(x, y, s, col_fn, snow_fn=lambda c: 0.0, seed=7):
    r = random.Random(seed)
    blobs = []
    for i in range(120):
        a = r.uniform(0, math.pi); rr = r.uniform(0.1, 1.0) ** 0.5
        blobs.append((math.cos(a) * 0.46 * rr, -0.80 - math.sin(a) * 0.26 * rr + r.uniform(-0.03, 0.03), r.uniform(0.04, 0.075), r.random()))
    blobs.sort(key=lambda b: b[3])
    def fn(c):
        ox = c.ox(1.0)
        stamp(c.img, tree_shapes(s, "olive", seed, canopy=False), x, y, rim=c.rim, light=c.light)
        col, dens = col_fn(c)
        d = ImageDraw.Draw(c.img); dark = mix(col, (20, 14, 18), 0.35); lite = mix(col, (255, 240, 220), 0.25)
        for i, (bx, by, br, rk) in enumerate(blobs):
            if rk > dens: continue
            sw = math.sin(c.T * 1.2 + i) * 3
            cc = dark if by > -0.8 else (lite if bx * c.light[0] > 0.1 else col)
            d.ellipse([x + ox + (bx - br) * s + sw, y + (by - br * 0.85) * s, x + ox + (bx + br) * s + sw, y + (by + br * 0.85) * s], fill=rgba(cc, 245))
        sn = snow_fn(c)
        if sn > 0.01:
            d.rectangle([-50, y - 6, W + 50, y + 40], fill=(235, 238, 245, int(220 * sn)))
            for bx, by, br, rk in blobs[:10]:
                d.ellipse([x + ox + (bx - br) * s, y + (by - br * 0.9) * s, x + ox + (bx + br) * s, y + (by - br * 0.2) * s], fill=(240, 242, 250, int(230 * sn)))
    return fn


def chain_links(x0, y0, x1, y1, col=(70, 66, 70), n=9):
    def fn(c):
        d = ImageDraw.Draw(c.img)
        for i in range(n):
            f = i / (n - 1); x = x0 + (x1 - x0) * f; y = y0 + (y1 - y0) * f + math.sin(f * math.pi) * 40
            if i % 2: d.ellipse([x - 9, y - 16, x + 9, y + 16], outline=rgba(col), width=5)
            else: d.ellipse([x - 16, y - 9, x + 16, y + 9], outline=rgba(col), width=5)
    return fn


def banner(x, y, h=260, depth=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); xx = x + c.ox(depth)
        d.line([(xx, y), (xx, y - h)], fill=rgba(DARK), width=8)
        pts = [(xx, y - h + 4)]
        for i in range(9):
            f = i / 8; pts.append((xx + f * 150, y - h + 4 + math.sin(c.T * 5 - f * 4) * 12 * f))
        pts += [(xx + 150, y - h + 70 + math.sin(c.T * 5 - 4) * 12), (xx, y - h + 70)]
        d.polygon(pts, fill=(170, 30, 30, 255)); d.line(pts[:10], fill=rgba(c.rim, 200), width=3)
    return fn


def coins_pile(x, y, n=14, seed=3, depth=1.0):
    r = random.Random(seed); cs = [(r.uniform(-90, 90), -r.uniform(0, 30), r.uniform(12, 18)) for _ in range(n)]
    def fn(c):
        d = ImageDraw.Draw(c.img)
        for cx, cy, rr in cs:
            d.ellipse([x + cx - rr, y + cy - rr * 0.45, x + cx + rr, y + cy + rr * 0.45], fill=(230, 180, 70, 255), outline=(150, 100, 30, 255), width=2)
    return fn


def sky_shift(st, sky2, fn_amt):
    """Blend toward another sky preset over time (e.g. storm clearing)."""
    other = Stage(sky2, sun=st.sun, sun_r=st.sun_r, horizon=st.horizon, seed=st.seed)
    def fx(c):
        a = fn_amt(c)
        if a <= 0.01: return
        if "sky2" not in c.stage.cache: c.stage.cache["sky2"] = other.build_sky()
        lay = c.stage.cache["sky2"].crop((M, 0, M + W, H)).copy()
        lay.putalpha(int(255 * min(1, a)))
        c.img.alpha_composite(lay)
    st.dyn(0.02, fx)


U = lambda a, b: (lambda c: ease((c.u - a) / (b - a)))


# ======================= VIDEO 1 — GOD DIRECTS YOUR STEPS =======================
def v1a():
    st = land("dawn", (700, 1090), seed=11, sun_r=80)
    st.static(0.6, town(640, 1000, 1240, 0.6, seed=3, scale=0.55, hill=50, towers=1))
    st.dyn(1.0, glow_at(lambda c: 590, 1080, 260, 0.55, pulse=0.15))
    st.dyn(1.0, person(420, G, 470, arms=(78, 72), elbow=(-2, 6), head="cloth", fem=False))
    st.dyn(1.0, poly_dyn(lambda c: [([(560, 1050), (700, 1040), (705, 1135), (555, 1145)], (255, 214, 130)),
                                     ([(590, 1075), (640, 1090), (670, 1070)], (180, 120, 50))], (255, 214, 130)))
    return st


def v1b():
    st = land("golden", (380, 1020), seed=12, cl=0.6)
    st.static(0.8, path(560, 1235, 60, 520, 640, 0.8, light=0.35))
    st.static(0.85, shapes([(rocks(590, 1330, 12, 1.7, 4), 0, 0)], 0.85))
    st.dyn(1.0, person(lambda c: 240 + 70 * min(1, c.u * 3), G + 40, 470, walk=None, arms=lambda c: (6, -4), head="cloth", staff=True, lean=8))
    st.fx.append(motes("dust", 90))
    return st


def v1c():
    st = land("golden", (860, 1010), seed=13, cl=0.4, ry=0.18)
    st.static(0.72, trees([(-40, 1380, 300, 1), (130, 1350, 240, 2), (900, 1360, 260, 3), (1080, 1390, 320, 4)], 0.72))
    st.dyn(0.9, gold_path((860, 40), (620, 520), grow=U(0.05, 0.6), y_far=1200))
    st.dyn(1.0, beam(860, 200, 720, 700, 0, 1450, 0.35, grow=U(0.0, 0.5)))
    st.dyn(1.0, person(330, G + 10, 480, arms=lambda c: (10 + 50 * ease(c.u * 2), -6), head="cloth", staff=True, face=1))
    return st


def v1d():
    st = land("dawn", (560, 1080), seed=14, sun_r=90, ry=0.2)
    st.static(0.5, town(380, 760, 1200, 0.5, seed=8, scale=0.8, hill=90, domes=2, towers=2))
    st.static(0.8, path(560, 1220, 40, 600, 700, 0.8, light=0.4))
    st.dyn(1.0, person(lambda c: 640 - 120 * c.u, lambda c: G + 60 - 160 * c.u, 460, walk=0.9, head="cloth", staff=True, face=-1))
    return st


# ======================= VIDEO 2 — THROUGH THE DARKEST VALLEY =======================
def v2a():
    st = Stage("dusk", sun=(540, 700), sun_r=60, horizon=1000, seed=21)
    st.static(0.15, mountains(900, 120, 21, 0.15))
    st.static(0.5, valley_walls(0.5, seed=21, gap=(300, 780), top=420))
    st.static(0.85, valley_walls(0.85, seed=22, gap=(170, 910), top=620))
    st.static(1.0, ground(G + 20, 1.0, amp=10, seed=23))
    st.dyn(0.1, rays(0.12, spread=0.5))
    st.dyn(1.0, person(lambda c: 470 + 90 * c.u, G + 10, 420, walk=0.8, head="cloth", staff="crook", face=1))
    for i, (x0, sp) in enumerate([(250, 1.1), (150, 1.3), (60, 1.2), (330, 1.0)]):
        st.dyn(1.0, actor(lambda c, i=i: sheep_shapes(95 - i * 6, c.T * 5 + i, 1), lambda c, x0=x0: x0 + 90 * c.u, G + 30 + (i % 2) * 20, 1.0, glow=0.2))
    st.fx.append(motes("dust", 40))
    return st


def v2b():
    st = Stage("night", sun=(560, 300), sun_r=0, horizon=900, seed=24)
    st.static(0.4, valley_walls(0.4, seed=24, gap=(260, 820), top=200))
    st.static(0.85, valley_walls(0.85, seed=25, gap=(120, 960), top=420))
    st.static(1.0, ground(G + 20, 1.0, amp=10, seed=26))
    st.dyn(0.9, beam(560, 120, 600, 460, 0, G + 40, 0.42, col=(255, 214, 140)))
    st.dyn(1.0, glow_at(600, G - 20, 300, 0.35, col=(255, 200, 120)))
    st.dyn(1.0, person(610, G + 10, 440, head="cloth", staff="crook", face=-1, arms=(14, 0)))
    st.dyn(1.0, actor(lambda c: sheep_shapes(90, None, -1, graze=0.2), 450, G + 30))
    st.fx.append(motes("dust", 60, color=(255, 220, 150), region=(400, 0, 820, G)))
    return st


def v2c():
    st = land("dusk", (820, 980), seed=27, cl=0.3, ry=0.1, gy=G + 40)
    st.static(0.7, valley_walls(0.7, seed=28, gap=(80, 1000), top=700))
    tap = lambda c: 18 + 10 * abs(math.sin(c.T * 2.2))
    st.dyn(1.0, person(lambda c: 520 + 40 * c.u, G + 40, 560, walk=0.6, head="cloth", staff="crook", face=1))
    for i, x in enumerate((320, 200, 90)):
        st.dyn(1.0, actor(lambda c, i=i: sheep_shapes(120 - i * 10, c.T * 4 + i, 1), lambda c, x=x: x + 40 * c.u, G + 60 + (i % 2) * 18, 1.0, glow=0.2))
    return st


def v2d():
    st = land("dawn", (560, 1050), seed=29, sun_r=90, ry=0.2, mid_col=(70, 96, 52), near_col=(28, 44, 22), cl=0.4)
    st.static(0.72, trees([(110, 1360, 220, 2), (960, 1350, 260, 5)], 0.72))
    st.dyn(1.0, person(780, G + 10, 460, head="cloth", staff="crook", face=-1, arms=(10, -6)))
    r = random.Random(3)
    for i in range(6):
        x = r.uniform(80, 640); y = G + r.uniform(-30, 60); s = r.uniform(70, 105)
        st.dyn(1.0 if y > G else 0.95, actor(lambda c, s=s, i=i: sheep_shapes(s, None, 1 if i % 2 else -1, graze=0.5 + 0.5 * math.sin(c.T + i)), x, y, glow=0.2))
    st.fx.append(motes("dust", 70))
    return st


# ======================= VIDEO 3 — THE WIDOW'S LAST JAR =======================
def v3a():
    st = Stage("room", sun=(820, 700), sun_r=0, horizon=1450, seed=31)
    st.static(0.3, interior("room", window=(700, 380, 960, 1300)))
    st.dyn(0.4, beam(830, 260, 560, 760, 380, 1500, 0.3))
    st.dyn(0.6, person(780, 1300, 560, 0.6, head="hood", face=-1, arms=(10, 0), alpha=lambda c: 0.9, glow=0))
    st.dyn(0.6, person(900, 1310, 600, 0.6, head="helmet", face=-1, arms=(40, 10), glow=0))
    st.dyn(1.0, person(330, G, 470, head="veil", fem=True, face=1, arms=(55, 40), elbow=(60, 70), carry="small_jar", bow=6))
    st.dyn(1.0, person(160, G, 300, head="cloth", face=1, arms=(20, 0)))
    st.dyn(1.0, person(470, G, 270, head="cloth", face=-1, arms=(30, 5)))
    st.fx.append(motes("dust", 50, region=(500, 300, 1000, 1500)))
    return st


def v3b():
    st = land("golden", (540, 1020), seed=32, cl=0.4, ry=0.14)
    st.static(0.55, town(-150, 420, 1290, 0.55, seed=9, scale=1.1, domes=1, towers=0))
    st.static(0.55, town(680, 1230, 1290, 0.55, seed=10, scale=1.1, domes=0, towers=1))
    st.static(0.85, path(540, 1250, 220, 540, 900, 0.85, light=0.3))
    st.dyn(1.0, person(lambda c: 260 + 150 * c.u, G, 450, walk=0.8, head="veil", fem=True, carry="jar_head", arms=(150, -10), elbow=(20, 15)))
    st.dyn(0.8, person(lambda c: 700 - 120 * c.u, 1380, 340, 0.8, walk=0.8, head="cloth", carry="jar", face=-1))
    st.dyn(0.8, person(lambda c: 860 - 100 * c.u, 1400, 360, 0.8, walk=0.7, head="veil", fem=True, carry="jars", face=-1, arms=(40, 160), elbow=(20, 15)))
    st.dyn(1.0, person(lambda c: 90 + 120 * c.u, G + 30, 420, walk=0.75, head="cloth", carry="jar"))
    return st


def v3c():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=33)
    st.static(0.3, interior("room", window=(820, 300, 990, 560)))
    st.dyn(0.4, beam(900, 160, 700, 500, 300, 1500, 0.2))
    st.dyn(1.0, jar_row([150, 280, 410], 1520, 170, fill=lambda c, i: min(1, max(0, c.u * 3 - i * 0.9))))
    st.dyn(1.0, jar_row([700, 860], 1530, 190, fill=lambda c, i: min(1, max(0, c.u * 2.5 - 1.6 - i * 0.6))))
    st.dyn(1.0, person(620, G - 40, 520, head="veil", fem=True, face=-1, arms=(100, 70), elbow=(10, 20), carry="small_jar", bow=18))
    st.dyn(1.0, stream(480, 1060, 470, 1390, w=11))
    st.dyn(1.0, glow_at(470, 1380, 260, 0.55, col=(255, 200, 90), pulse=0.2))
    st.fx.append(motes("embers", 40, color=(255, 210, 120), region=(250, 900, 800, 1500)))
    return st


def v3d():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=34)
    st.static(0.3, interior("room", window=(440, 260, 640, 520)))
    st.dyn(0.4, beam(540, 200, 540, 900, 260, 1550, 0.35))
    st.dyn(0.8, jar_row([90, 230, 370, 710, 850, 990], 1330, 150, 0.8, fill=lambda c, i: 1.0))
    st.dyn(1.0, jar_row([60, 240, 840, 1020], 1640, 210, fill=lambda c, i: 1.0))
    st.dyn(1.0, person(540, 1560, 560, head="veil", fem=True, face=1, arms=lambda c: (150 + 8 * math.sin(c.T * 1.5), 155 - 8 * math.sin(c.T * 1.5)), elbow=(10, 10)))
    st.dyn(1.0, glow_at(540, 1100, 420, 0.4, pulse=0.15))
    st.fx.append(motes("dust", 80, color=(255, 214, 140)))
    return st


# ======================= VIDEO 4 — DILIGENCE BEATS HASTE =======================
def v4a():
    st = land("golden", (540, 1010), seed=41, ry=0.14)
    st.dyn(1.0, bricks_wall(120, G + 20, 6, lambda c: 3 + 4 * c.u, bw=56, bh=30))
    st.dyn(1.0, person(110, G + 20, 420, head="cloth", face=1, arms=lambda c: (60 + 30 * math.sin(c.T * 2), 40), carry="stone", bow=lambda c: 12 + 10 * math.sin(c.T * 2)))
    st.dyn(1.0, tower_dyn(800, G + 20, 9, 110, 44, tilt=lambda c: 5 + 1.5 * math.sin(c.T * 0.7)))
    st.dyn(1.0, person(620, G + 20, 420, head="cloth", face=1, arms=lambda c: (150, 130 + 20 * math.sin(c.T * 4)), elbow=(10, 10), carry="stone", walk=None))
    return st


def v4b():
    st = land("dusk", (540, 1010), seed=42, cl=0.7, ry=0.06)
    st.dyn(1.0, tower_dyn(700, G + 20, 9, 110, 44, tilt=lambda c: 5 + 6 * ease(c.u * 2), fall=lambda c: max(0, (c.u - 0.35) * 1.6)))
    st.dyn(1.0, person(260, G + 20, 430, head="cloth", face=1, arms=(120, 140), elbow=(30, 40), lean=-10, cloak=lambda c: 0.6 + 0.3 * math.sin(c.T * 6)))
    st.fx.append(motes("leaves", 30, color=(60, 40, 30), speed=2.5))
    st.fx.append(motes("dust", 120, speed=3))
    st.fx.append(tint((120, 90, 60), lambda c: 0.18 * ease((c.u - 0.4) * 3)))
    return st


def v4c():
    st = land("golden", (760, 990), seed=43, ry=0.2)
    st.dyn(1.0, house(560, G + 10, 420, 300))
    st.dyn(1.0, beam(760, 200, 600, 700, 0, G, 0.25))
    st.dyn(1.0, person(250, G + 20, 430, head="cloth", face=1, arms=(20, -5), staff=True))
    return st


def v4d():
    st = land("dawn", (520, 1060), seed=44, sun_r=90, ry=0.2)
    st.dyn(1.0, house(640, G + 10, 460, 320))
    st.dyn(1.0, actor(lambda c: [("ell", (-60, -40, 60, 0))], 330, G + 15, glow=0.1))
    st.dyn(1.0, person(330, G - 20, 430, head="cloth", face=1, sit=1.0, arms=(30, 20), elbow=(40, 30)))
    st.fx.append(motes("dust", 50))
    return st


# ======================= VIDEO 5 — WAIT AND FLY =======================
def v5a():
    st = Stage("dusk", sun=(760, 1180), sun_r=70, horizon=1250, seed=51)
    st.static(0.12, mountains(1260, 140, 51, 0.12)); st.static(0.3, mountains(1350, 90, 52, 0.3))
    st.static(1.0, cliff(560, 1330, side=1, seed=53))
    st.dyn(0.05, clouds(alpha=0.5, seed=51)); st.dyn(0.1, rays(0.12))
    st.dyn(1.0, person(400, 1340, 420, head="hood", face=1, sit=1.0, arms=(40, 30), elbow=(60, 50), bow=18))
    st.fx.append(motes("dust", 50))
    return st


def v5b():
    st = Stage("golden", sun=(540, 700), sun_r=60, horizon=900, seed=54)
    st.static(0.2, valley_walls(0.2, seed=54, gap=(330, 750), top=600))
    st.static(0.55, valley_walls(0.55, seed=55, gap=(200, 880), top=820))
    st.static(0.95, valley_walls(0.95, seed=56, gap=(40, 1040), top=1100))
    st.dyn(0.1, rays(0.16, spread=0.6))
    st.dyn(0.5, actor(lambda c: eagle_shapes(110, math.sin(c.T * 1.2) * 0.3, 1 if math.cos(c.T * 0.5) > 0 else -1), lambda c: 540 + math.sin(c.T * 0.5) * 220, lambda c: 1350 + math.cos(c.T * 0.5) * 80, 0.5, glow=0.3))
    st.fx.append(motes("dust", 80))
    return st


def v5c():
    st = Stage("dusk", sun=(760, 1150), sun_r=70, horizon=1250, seed=57)
    st.static(0.12, mountains(1260, 140, 57, 0.12)); st.static(0.3, mountains(1350, 90, 58, 0.3))
    st.static(1.0, cliff(700, 1420, side=1, seed=59))
    st.dyn(0.05, clouds(alpha=0.5, seed=57, speed=60)); st.dyn(0.1, rays(0.14))
    st.dyn(1.0, person(470, 1425, 480, head="hood", face=1, arms=lambda c: (25 + 60 * ease(c.u), 15 + 60 * ease(c.u)), elbow=(5, 5),
                       cloak=lambda c: 0.3 + 0.8 * ease(c.u) + 0.15 * math.sin(c.T * 7), lean=-4))
    st.fx.append(motes("dust", 120, speed=3))
    return st


def v5d():
    st = Stage("golden", sun=(700, 820), sun_r=80, horizon=1100, seed=58)
    st.static(0.15, mountains(1000, 260, 58, 0.15))
    st.dyn(0.1, rays(0.2))
    st.dyn(0.3, clouds(n=10, y0=1150, y1=1700, alpha=0.9, seed=8, speed=25, depth=0.3))
    st.dyn(1.0, actor(lambda c: eagle_shapes(330, -0.35 + 0.05 * math.sin(c.T), 1), lambda c: 380 + 120 * c.u, lambda c: 900 - 60 * c.u + 15 * math.sin(c.T * 0.8), 1.0, glow=0.5, rimw=4))
    st.dyn(0.6, clouds(n=6, y0=1500, y1=1900, alpha=0.8, seed=9, speed=60, depth=0.6))
    return st


# ======================= VIDEO 6 — BARTIMAEUS =======================
def crowd(n, y, h, speed, seed, x0=-200, x1=1300, depth=0.85, face=1):
    r = random.Random(seed); ppl = [(r.uniform(x0, x1), r.uniform(0.88, 1.08), r.random() < 0.4, r.uniform(0, 6)) for _ in range(n)]
    def fn(c):
        col = c.stage.haze(depth)
        for x, s, fem, ph in ppl:
            xx = (x + c.T * speed * face) % (x1 - x0) + x0
            p = {"walk": c.T * 1.4 * 2 * math.pi + ph, "head": "veil" if fem else "cloth", "fem": fem, "face": face}
            stamp(c.img, person_shapes(h * s, p), xx + c.ox(depth), y + (s - 1) * 60, col=col, rim=c.rim, light=c.light, rimw=2.5, glow=0)
    return fn


def v6a():
    st = land("noon", (760, 980), seed=61, ry=0.1, cl=0.3)
    st.static(0.85, path(540, 1250, 300, 540, 1100, 0.85, light=0.4))
    st.dyn(0.8, crowd(8, 1360, 360, 70, 61))
    st.dyn(1.0, actor(lambda c: rocks(0, 0, 3, 0.5, 9), 200, G + 20, glow=0.1))
    st.dyn(1.0, person(190, G - 20, 430, head="hood", face=1, sit=1.0, arms=(70, 50), elbow=(-20, 20), bow=10))
    st.fx.append(motes("dust", 140, speed=2))
    return st


def v6b():
    st = land("noon", (760, 980), seed=62, ry=0.1, cl=0.3)
    st.dyn(0.8, crowd(6, 1360, 360, 20, 62))
    st.dyn(1.0, person(300, G + 20, 470, head="hood", face=1, arms=lambda c: (165 + 8 * math.sin(c.T * 6), 150 + 8 * math.sin(c.T * 6 + 1)), elbow=(5, 5)))
    st.dyn(1.0, person(700, G + 10, 450, head="cloth", face=-1, arms=(80, 10), elbow=(-30, 0)))
    st.dyn(1.0, person(880, G + 20, 430, head="veil", fem=True, face=-1, arms=(95, 0), elbow=(-40, 0)))
    st.fx.append(motes("dust", 120, speed=2))
    return st


def v6c():
    st = land("golden", (760, 1000), seed=63, ry=0.12, cl=0.3)
    st.dyn(0.8, crowd(5, 1370, 360, 0, 63, face=-1))
    st.dyn(1.0, beam(740, 180, 740, 520, 0, G + 20, 0.32, grow=U(0, 0.4)))
    st.dyn(1.0, glow_at(740, 1180, 360, 0.5, grow=U(0, 0.5)))
    st.dyn(1.0, person(740, G + 20, 500, head="cloth", face=lambda c: -1 if c.u > 0.25 else 1, arms=(20, -5), rimw=5, glow=0.6))
    st.dyn(1.0, person(250, G + 10, 460, head="hood", face=1, arms=(150, 140), elbow=(5, 5)))
    return st


def v6d():
    st = land("dawn", (620, 1050), seed=64, sun_r=90, ry=0.22)
    st.static(0.85, path(620, 1220, 60, 600, 800, 0.85, light=0.45))
    st.dyn(1.0, person(lambda c: 520 + 60 * c.u, lambda c: G + 40 - 120 * c.u, 460, walk=0.7, head="cloth", face=1, rimw=5, glow=0.6))
    st.dyn(1.0, person(lambda c: 300 + 120 * c.u, lambda c: G + 80 - 100 * c.u, 470, walk=0.8, head="hood", face=1, arms=lambda c: (25 * math.sin(c.T * 5), 150), elbow=(5, 5)))
    return st


# ======================= VIDEO 7 — BLESSING WITHOUT SORROW =======================
def v7a():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=71)
    st.static(0.3, interior("room", window=(760, 260, 960, 560)))
    st.dyn(0.3, tint((0, 0, 30), lambda c: 0.35))
    st.dyn(1.0, table(540, 1380, 600))
    st.dyn(1.0, coins_pile(600, 1368, 16))
    st.dyn(1.0, lamp(380, 1366))
    st.dyn(1.0, person(820, G + 30, 520, head="cloth", face=-1, sit=1.0, arms=(150, 150), elbow=(20, 20), bow=30))
    return st


def v7b():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=72)
    st.static(0.3, interior("room", window=(760, 260, 960, 560)))
    st.dyn(0.3, tint((0, 0, 30), lambda c: 0.45))
    st.dyn(1.0, person(540, G + 40, 620, head="cloth", face=1, arms=(55, 45), elbow=(30, 30), bow=10))
    st.dyn(1.0, chain_links(380, 1230, 720, 1240, col=(120, 110, 110)))
    st.dyn(1.0, coins_pile(540, 1500, 20, seed=5))
    st.dyn(1.0, glow_at(540, 1450, 300, 0.4, col=(255, 160, 60)))
    return st


def v7c():
    st = land("dawn", (300, 1060), seed=73, sun_r=80, ry=0.18, mid_col=(150, 110, 50))
    r = random.Random(2)
    def wheat(c):
        d = ImageDraw.Draw(c.img); col = rgba((60, 42, 20))
        for i in range(120):
            x = (i * 9.3 + r.random() * 0) % (W + 100) - 50; hh = 140 + (i * 37 % 60); sw = math.sin(c.T * 1.6 + i * 0.4) * 10
            d.line([(x, G + 160), (x + sw, G + 160 - hh)], fill=col, width=4)
            d.ellipse([x + sw - 6, G + 160 - hh - 26, x + sw + 6, G + 160 - hh], fill=col)
    st.dyn(1.0, person(620, G + 20, 470, head="cloth", face=-1, arms=lambda c: (80 + 40 * math.sin(c.T * 2), 40), bow=lambda c: 20 + 10 * math.sin(c.T * 2)))
    st.dyn(1.0, person(860, G, 360, head="veil", fem=True, face=-1, arms=(10, 0)))
    st.dyn(1.0, person(950, G + 10, 250, head="cloth", face=-1, arms=(30, 10)))
    st.dyn(1.0, wheat)
    return st


def v7d():
    st = land("golden", (520, 1000), seed=74, ry=0.2)
    st.dyn(0.9, house(540, 1360, 520, 330, 0.9))
    st.dyn(1.0, table(540, 1560, 700))
    st.dyn(1.0, actor(lambda c: [("ell", (-260, -30, -160, 0)), ("ell", (-80, -40, 40, 0)), ("ell", (140, -30, 250, 0))] + jar_shapes(-10, -90, 80), 540, 1546, glow=0.3))
    for x, h, fm, fc in ((250, 380, True, 1), (830, 420, False, -1), (980, 260, False, -1)):
        st.dyn(1.0, person(x, 1690, h, head="veil" if fm else "cloth", fem=fm, face=fc, arms=(70, 20), elbow=(10, 10)))
    st.dyn(1.0, beam(520, 260, 540, 900, 0, 1600, 0.25))
    return st


# ======================= VIDEO 8 — A TIME FOR EVERYTHING =======================
SEAS = [((255, 186, 210), 1.0), ((70, 130, 50), 1.0), ((230, 150, 50), 0.8), ((80, 70, 60), 0.15)]
def season_col(c):
    x = c.u * 3; i = min(2, int(x)); f = ease(x - i)
    (c1, d1), (c2, d2) = SEAS[i], SEAS[i + 1]
    return mix(c1, c2, f), d1 + (d2 - d1) * f


def v8a():
    st = land("golden", (540, 1020), seed=81, ry=0.15, cl=0.4)
    st.dyn(1.0, season_tree(540, G + 10, 620, season_col, snow_fn=lambda c: ease((c.u - 0.75) * 4)))
    st.fx.append(motes("petals", 30, color=(255, 190, 210), alpha=1.0))
    st.fx.append(tint((200, 215, 240), lambda c: 0.25 * ease((c.u - 0.72) * 4)))
    return st


def v8b():
    st = land("dawn", (800, 1060), seed=82, sun_r=80, ry=0.2, mid_col=(90, 110, 60))
    def furrows(c):
        d = ImageDraw.Draw(c.img)
        for i in range(8):
            y = G + 40 + i * 40; d.line([(0, y), (W, y + 10)], fill=(40, 30, 22, 255), width=6)
    st.dyn(1.0, furrows)
    st.dyn(1.0, person(lambda c: 300 + 200 * c.u, G + 30, 470, walk=0.5, head="cloth", face=1, arms=lambda c: (100 + 40 * math.sin(c.T * 3), 10), elbow=(0, 0)))
    st.dyn(1.0, shoots([200, 320, 440], G + 60, grow=U(0.2, 1.0), s=0.6))
    st.fx.append(motes("dust", 60))
    return st


def v8c():
    st = land("grey", (540, 900), seed=83, sun_r=0, ry=0, cl=0.8)
    st.dyn(1.0, season_tree(800, G + 10, 520, lambda c: ((70, 64, 60), 0.0)))
    st.dyn(1.0, person(380, G + 20, 470, head="veil", fem=True, face=1, kneel=1.0, arms=(150, 160), elbow=(80, 80), bow=30))
    st.fx.append(motes("rain", 120, color=(200, 205, 215), alpha=0.8))
    return st


def v8d():
    st = land("dawn", (540, 1040), seed=84, sun_r=90, ry=0.22)
    st.dyn(1.0, season_tree(820, G + 10, 560, lambda c: ((255, 186, 210), 1.0)))
    st.dyn(1.0, person(lambda c: 380 + 40 * math.sin(c.T * 1.5), lambda c: G + 20 - abs(math.sin(c.T * 3)) * 25, 470, head="veil", fem=True,
                       face=lambda c: 1 if math.sin(c.T * 1.5) > 0 else -1, arms=lambda c: (150 + 25 * math.sin(c.T * 3), 120 - 30 * math.sin(c.T * 3)), elbow=(10, 20)))
    st.fx.append(motes("petals", 50, color=(255, 190, 210)))
    return st


# ======================= VIDEO 9 — NEHEMIAH =======================
def v9a():
    st = land("dawn", (300, 1060), seed=91, sun_r=80, ry=0.15)
    st.static(0.85, city_wall(-160, 1240, G + 10, 420, 0.85, built=0.45, seed=9))
    st.dyn(1.0, person(260, G + 10 - 420, 300, head="cloth", face=1, arms=lambda c: (100 + 20 * math.sin(c.T * 2), 60), carry="stone", bow=10))
    st.fx.append(motes("dust", 60))
    return st


def v9b():
    st = land("golden", (800, 1000), seed=92, ry=0.12)
    st.static(0.8, city_wall(-160, 700, G - 40, 520, 0.8, built=1.0, seed=10))
    st.dyn(0.8, person(330, G - 560, 260, 0.8, head="cloth", face=1, arms=(10, 0)))
    for i, x in enumerate((760, 880, 990)):
        st.dyn(1.0, person(x, G + 30 + i * 10, 430, head="cloth", face=-1, arms=lambda c, i=i: (120 + 40 * math.sin(c.T * 3 + i), -20 + 30 * math.sin(c.T * 3 + i)), elbow=lambda c, i=i: (30 + 30 * math.sin(c.T * 3 + i), 10)))
    return st


def v9c():
    st = land("dawn", (700, 1060), seed=93, sun_r=80, ry=0.18)
    st.static(1.0, city_wall(-160, 1240, G + 80, 430, 1.0, built=0.75, seed=11))
    st.dyn(1.0, person(500, G + 80 - 430, 470, head="cloth", face=lambda c: 1 if math.sin(c.T * 4) > 0 or c.u > 0.45 else -1,
                       arms=lambda c: ((150, 150) if c.u > 0.45 else (20, 0)), elbow=(10, 10), carry=lambda c: "stone" if c.u > 0.45 else None))
    return st


def v9d():
    st = land("dusk", (540, 1040), seed=94, sun_r=80, ry=0.2)
    st.static(0.6, town(-100, 1180, 1240, 0.6, seed=12, scale=0.9, domes=2, towers=2))
    st.static(0.85, city_wall(-160, 1240, G - 20, 300, 0.85, built=1.0, gate=(540, 160, 230), seed=12))
    st.dyn(1.0, glow_at(540, 1300, 500, 0.35))
    for i, x in enumerate((140, 300, 780, 940)):
        st.dyn(1.0, person(x, G + 60 + (i % 2) * 20, 400, head="veil" if i % 2 else "cloth", fem=bool(i % 2), face=1 if x < 540 else -1,
                           arms=lambda c, i=i: (160 + 10 * math.sin(c.T * 4 + i), 150 - 10 * math.sin(c.T * 4 + i)), elbow=(5, 5)))
    st.fx.append(motes("embers", 50, color=(255, 210, 140)))
    return st


# ======================= VIDEO 10 — GENEROUS =======================
def well(x, y, s=1.0):
    S = [("rect", (-110 * s, -120 * s, 110 * s, 0)), ("rect", (-130 * s, -140 * s, 130 * s, -110 * s)),
         ("rect", (-100 * s, -330 * s, -84 * s, -130 * s)), ("rect", (84 * s, -330 * s, 100 * s, -130 * s)), ("rect", (-120 * s, -345 * s, 120 * s, -320 * s)),
         ("line", [(0, -320 * s), (0, -200 * s)], 4 * s), ("poly", [(-26 * s, -200 * s), (26 * s, -200 * s), (20 * s, -150 * s), (-20 * s, -150 * s)])]
    return actor(lambda c: S, x, y, glow=0.3)


def v10a():
    st = land("golden", (540, 1000), seed=101, ry=0.15)
    st.static(0.6, town(-120, 1200, 1320, 0.6, seed=13, scale=0.8, domes=1, towers=0))
    st.dyn(1.0, well(540, G + 20))
    st.dyn(1.0, person(250, G + 30, 450, head="cloth", face=1, carry="bucket", arms=(30, 0)))
    st.dyn(1.0, person(830, G + 30, 450, head="cloth", face=-1, carry="bucket", arms=(30, 0)))
    return st


def v10b():
    st = land("dusk", (300, 1020), seed=102, ry=0.1)
    st.dyn(1.0, well(820, G + 20, 0.9))
    st.dyn(1.0, person(520, G + 30, 470, head="cloth", face=lambda c: -1 if c.u > 0.3 else 1, carry="bucket", arms=(60, 40), elbow=(80, 80), bow=12))
    st.dyn(1.0, person(250, G + 30, 260, head="cloth", face=1, arms=(80, 70), elbow=(-10, -10)))
    return st


def v10c():
    st = land("golden", (720, 1000), seed=103, ry=0.18)
    st.dyn(1.0, well(220, G + 20, 0.9))
    st.dyn(1.0, person(480, G + 30, 480, head="cloth", face=1, arms=(110, 100), elbow=(10, 20), carry="bucket", bow=14))
    st.dyn(1.0, stream(600, 1120, 660, 1250, w=8))
    st.dyn(1.0, person(720, G + 30, 430, head="cloth", face=-1, arms=(70, 60), elbow=(50, 60), bow=10))
    st.dyn(1.0, person(880, G + 40, 300, head="cloth", face=-1, arms=(20, 0)))
    st.dyn(1.0, person(990, G + 30, 420, head="veil", fem=True, face=-1, arms=(10, 0)))
    return st


def v10d():
    st = land("golden", (540, 960), seed=104, ry=0.24, mid_col=(110, 120, 50))
    st.dyn(0.95, house(560, 1400, 460, 300, 0.95))
    r = random.Random(4)
    gl = [(r.uniform(0, W), r.uniform(0, H), r.uniform(0.6, 1.4)) for _ in range(90)]
    def goldrain(c):
        d = ImageDraw.Draw(c.img)
        for x, y, s in gl:
            yy = (y + c.T * 220 * s) % H
            d.ellipse([x - 3 * s, yy - 3 * s, x + 3 * s, yy + 3 * s], fill=(255, 220, 140, int(200 * s / 1.4)))
            d.line([(x, yy - 18 * s), (x, yy)], fill=(255, 220, 140, int(90 * s / 1.4)), width=2)
    st.dyn(1.0, person(300, G + 30, 470, head="cloth", face=1, arms=(150, 140), elbow=(10, 10)))
    st.dyn(1.0, beam(540, 500, 540, 1000, 0, G + 40, 0.3))
    st.fx.append(goldrain)
    return st


# ======================= VIDEO 11 — STRENGTH IN CHAINS =======================
def cell(seed, win=(640, 300, 860, 560)):
    st = Stage("cell", sun=(750, 430), sun_r=0, horizon=1450, seed=seed)
    st.static(0.3, interior("cell", window=win, bars=True))
    return st


def v11a():
    st = cell(111)
    st.dyn(0.4, beam(750, 220, 420, 560, 300, 1600, 0.32))
    st.dyn(1.0, person(420, G + 40, 470, head="cloth", face=1, sit=1.0, arms=(40, 30), elbow=(40, 50), bow=20, old=0.4))
    st.dyn(1.0, chain_links(380, 1360, 120, 1500))
    st.fx.append(motes("dust", 80, color=(255, 220, 160), region=(260, 300, 860, 1600)))
    return st


def v11b():
    st = cell(112, win=(380, 260, 620, 540))
    st.dyn(0.4, beam(500, 240, 560, 640, 260, 1600, 0.36))
    st.dyn(1.0, person(560, G + 80, 640, head="cloth", face=1, kneel=1.0, arms=(130, 125), elbow=(15, 15), lean=-14, old=0.4))
    st.dyn(1.0, chain_links(560, 1150, 260, 1560, col=(110, 100, 96), n=12))
    st.fx.append(motes("dust", 80, color=(255, 220, 160), region=(300, 200, 800, 1600)))
    return st


def v11c():
    st = cell(113)
    st.dyn(0.4, beam(750, 260, 520, 900, 300, 1600, 0.3, grow=lambda c: 1 + 0.8 * c.u))
    st.dyn(1.0, glow_at(520, 1150, 500, 0.45, grow=U(0, 0.8)))
    st.dyn(1.0, person(520, G + 40, 560, head="cloth", face=1, arms=lambda c: (10 + 140 * ease(c.u * 1.5), 5 + 140 * ease(c.u * 1.5)), elbow=(5, 5), old=0.4, lean=lambda c: -6 * c.u))
    st.fx.append(motes("dust", 90, color=(255, 220, 160)))
    return st


def v11d():
    st = land("dawn", (540, 1040), seed=114, sun_r=110, ry=0.26)
    st.static(0.9, city_wall(-160, 1240, G + 40, 560, 0.9, built=1.0, seed=14))
    st.dyn(0.95, glow_at(540, 950, 650, 0.35))
    return st


# ======================= VIDEO 12 — THE JAR THAT NEVER EMPTIED =======================
def cracks(st, y0=G + 60):
    def fn(c):
        d = ImageDraw.Draw(c.img); r = random.Random(5)
        for i in range(14):
            x = r.uniform(0, W); y = r.uniform(y0, H - 100); pts = [(x, y)]
            for k in range(5): x += r.uniform(-60, 60); y += r.uniform(-20, 30); pts.append((x, y))
            d.line([(px + c.ox(1.0), py) for px, py in pts], fill=(8, 5, 6, 255), width=3)
    st.dyn(1.0, fn)


def v12a():
    st = land("noon", (760, 950), seed=121, ry=0.12, near_col=(70, 46, 30), grass=0.0, cl=0.2)
    st.static(0.8, city_wall(520, 1240, G - 40, 420, 0.8, built=1.0, gate=(880, 170, 300), seed=15))
    cracks(st)
    st.dyn(1.0, person(330, G + 20, 460, head="veil", fem=True, face=1, arms=(90, 60), elbow=(40, 30), bow=35, carry="sticks", old=0.2))
    st.fx.append(motes("dust", 120, speed=2))
    return st


def v12b():
    st = land("noon", (760, 950), seed=122, ry=0.12, near_col=(70, 46, 30), grass=0.0, cl=0.2)
    cracks(st)
    st.dyn(1.0, person(lambda c: 860 - 200 * ease(c.u * 1.5), G + 20, 490, walk=lambda_walk(), head="cloth", face=-1, staff=True, old=0.6))
    st.dyn(1.0, person(300, G + 20, 450, head="veil", fem=True, face=1, arms=(80, 70), elbow=(30, 40), carry="small_jar"))
    st.dyn(1.0, person(160, G + 20, 260, head="cloth", face=1, arms=(20, 0)))
    return st


def lambda_walk(): return 0.7


def v12c():
    st = Stage("night", sun=(540, 400), sun_r=0, horizon=1300, seed=123)
    st.static(0.5, town(-120, 1200, 1300, 0.5, seed=16, scale=1.0, domes=1, towers=0))
    st.static(1.0, ground(G + 20, 1.0, amp=8, seed=124, grass=0))
    st.dyn(1.0, fire(540, G + 60, 1.2))
    st.dyn(1.0, actor(lambda c: [("ell", (-55, -34, 55, 0))], 540, G - 50, glow=0.1))
    st.dyn(1.0, person(300, G + 70, 450, head="veil", fem=True, face=1, kneel=1.0, arms=(80, 60), elbow=(20, 20), bow=10))
    st.dyn(1.0, person(800, G + 70, 280, head="cloth", face=-1, sit=1.0, arms=(60, 40), elbow=(20, 20)))
    st.fx.append(motes("embers", 50, region=(380, 900, 700, G + 60)))
    return st


def v12d():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=125)
    st.static(0.3, interior("room", window=(380, 260, 700, 640)))
    st.dyn(0.4, beam(540, 300, 540, 820, 260, 1600, 0.35))
    st.dyn(1.0, table(540, 1420, 560))
    st.dyn(1.0, jar_row([540], 1405, 150, fill=lambda c, i: 0.95))
    st.dyn(1.0, person(250, G + 70, 470, head="veil", fem=True, face=1, sit=1.0, arms=(80, 60), elbow=(40, 40)))
    st.dyn(1.0, person(830, G + 70, 320, head="cloth", face=-1, sit=1.0, arms=lambda c: (90 + 20 * math.sin(c.T * 3), 60), elbow=(40, 40), carry="loaf"))
    st.fx.append(motes("dust", 60, color=(255, 220, 150)))
    return st


# ======================= VIDEO 13 — BETTER THAN A WARRIOR =======================
def v13a():
    st = land("dusk", (540, 1000), seed=131, ry=0.14, cl=0.5)
    st.static(0.7, city_wall(-160, 1240, 1380, 560, 0.7, built=1.0, gate=(540, 220, 360), seed=17))
    st.dyn(1.0, person(420, G + 40, 540, head="helmet", face=1, sword=lambda c: 10 + 8 * math.sin(c.T * 2), arms=(170, 40), elbow=(0, 20), shield=True, cloak=lambda c: 0.5 + 0.2 * math.sin(c.T * 4)))
    st.fx.append(motes("embers", 40))
    return st


def v13b():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=132)
    st.static(0.3, interior("room", window=(440, 280, 640, 560)))
    st.dyn(0.3, tint((60, 0, 0), lambda c: 0.25 + 0.05 * math.sin(c.T * 8)))
    st.dyn(1.0, lamp(540, 1240))
    st.dyn(1.0, person(330, G + 60, 540, head="cloth", face=1, arms=lambda c: (130 + 10 * math.sin(c.T * 7), 20), elbow=(-10, 30), lean=6))
    st.dyn(1.0, person(780, G + 60, 470, head="veil", fem=True, face=-1, arms=(120, 90), elbow=(40, 60), lean=-12))
    st.dyn(1.0, person(930, G + 60, 280, head="cloth", face=-1, arms=(100, 100), elbow=(50, 50), lean=-10))
    return st


def v13c():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=133)
    st.static(0.3, interior("room", window=(440, 280, 640, 560)))
    st.dyn(0.3, tint((60, 0, 0), lambda c: 0.25 * (1 - ease(c.u * 1.5))))
    st.dyn(0.4, beam(540, 200, 400, 700, 280, 1600, 0.3, grow=U(0.1, 0.7)))
    st.dyn(1.0, person(380, G + 60, 540, head="cloth", face=1, arms=lambda c: (130 - 115 * ease(c.u * 1.6), 20 - 10 * ease(c.u * 1.6)), elbow=(-10, 30), bow=lambda c: 8 * ease(c.u * 2)))
    st.dyn(1.0, person(780, G + 60, 470, head="veil", fem=True, face=-1, arms=(30, 10), elbow=(20, 20)))
    st.dyn(1.0, person(930, G + 60, 280, head="cloth", face=-1, arms=(20, 0)))
    st.fx.append(motes("dust", 50, color=(255, 220, 150)))
    return st


def v13d():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=134)
    st.static(0.3, interior("room", window=(440, 280, 640, 560)))
    st.dyn(0.4, beam(540, 260, 540, 800, 280, 1600, 0.3))
    st.dyn(1.0, table(540, 1460, 640))
    st.dyn(1.0, lamp(540, 1446))
    for x, h, fm, fc in ((190, 470, False, 1), (330, 300, False, 1), (850, 440, True, -1), (990, 260, False, -1)):
        st.dyn(1.0, person(x, G + 160, h, head="veil" if fm else "cloth", fem=fm, face=fc, sit=1.0, arms=(70, 50), elbow=(30, 30)))
    return st


# ======================= VIDEO 14 — PLANS TO GIVE YOU HOPE =======================
def v14a():
    st = land("dusk", (760, 1080), seed=141, kind="desert", ry=0.14)
    for i in range(6):
        st.dyn(0.8, person(lambda c, i=i: 80 + i * 150 + 40 * c.t, 1390 + (i % 2) * 10, 330, 0.8, walk=0.7, head="veil" if i % 3 == 1 else "cloth", fem=i % 3 == 1, carry="jar_head" if i == 2 else None, staff=i == 0))
    st.dyn(0.85, actor(lambda c: donkey_shapes(220, c.T * 4, 1), lambda c: 520 + 40 * c.t, 1400, 0.85, glow=0.2))
    st.dyn(1.0, person(lambda c: 260 + 45 * c.t, G + 40, 470, walk=0.7, head="cloth", staff=True, old=0.5))
    st.fx.append(motes("dust", 90, speed=1.5))
    return st


def v14b():
    st = Stage("night", sun=(540, 500), sun_r=0, horizon=1250, seed=142)
    st.static(0.2, dunes(1270, 40, 142, 0.2))
    st.static(1.0, ground(G + 30, 1.0, amp=8, seed=143, grass=0))
    st.dyn(1.0, fire(540, G + 60, 1.1))
    st.dyn(1.0, person(300, G + 70, 470, head="cloth", face=1, sit=1.0, arms=(110, 100), elbow=(20, 20), carry="scroll", old=0.7))
    for x, h, fm in ((760, 420, True), (880, 330, False), (1000, 440, False)):
        st.dyn(1.0, person(x, G + 70, h, head="veil" if fm else "cloth", fem=fm, face=-1, sit=1.0, arms=(40, 30), elbow=(30, 30), lean=lambda c: -8 * ease(c.u * 2)))
    st.fx.append(motes("embers", 50, region=(380, 900, 700, G + 60)))
    return st


def v14c():
    st = land("golden", (760, 1040), seed=144, ry=0.16, kind="desert", near_col=(60, 40, 26))
    def furrows(c):
        d = ImageDraw.Draw(c.img)
        for i in range(6): d.line([(0, G + 60 + i * 50), (W, G + 70 + i * 50)], fill=(36, 24, 16, 255), width=6)
    st.dyn(1.0, furrows)
    st.dyn(1.0, person(480, G + 40, 470, head="cloth", face=-1, kneel=1.0, arms=lambda c: (120 + 20 * math.sin(c.T * 2), 70), elbow=(10, 10), bow=25))
    r = random.Random(4); sd = [(r.uniform(260, 400), r.uniform(0, 1)) for _ in range(8)]
    def seeds(c):
        d = ImageDraw.Draw(c.img)
        for x, ph in sd:
            f = (c.T * 0.7 + ph) % 1
            d.ellipse([x - 5, 1300 + f * 220 - 4, x + 5, 1300 + f * 220 + 4], fill=(255, 220, 150, int(255 * (1 - f))))
    st.dyn(1.0, seeds)
    return st


def v14d():
    st = land("dawn", (540, 1060), seed=145, sun_r=100, ry=0.24, mid_col=(80, 100, 60))
    st.dyn(1.0, shoots([140, 250, 360, 470, 600, 710, 820, 930], G + 80, grow=U(0.0, 0.8), s=1.0))
    st.fx.append(motes("dust", 70))
    return st


# ======================= VIDEO 15 — ONLY ONE CAME BACK =======================
def ten_men(xs, y, h, depth=0.9, walk=None, face=1, x_fn=None, arms=(60, 40)):
    return [person((lambda c, x=x: x + x_fn(c)) if x_fn else x, y + (i % 2) * 12, h * (0.95 + (i % 3) * 0.04), depth, walk=walk, head="hood", face=face, arms=arms, elbow=(10, 20), old=0.2) for i, x in enumerate(xs)]


def v15a():
    st = land("noon", (300, 1000), seed=151, ry=0.12)
    for a in ten_men([480 + i * 58 for i in range(10)], 1380, 300, 0.8, arms=(140, 120)): st.dyn(0.8, a)
    st.dyn(1.0, person(170, G + 30, 480, head="cloth", face=1, arms=(60, 10), elbow=(0, 10), rimw=5, glow=0.6))
    st.dyn(1.0, glow_at(170, 1250, 280, 0.3))
    return st


def v15b():
    st = land("golden", (540, 1000), seed=152, ry=0.2)
    st.static(0.85, path(560, 1220, 80, 560, 700, 0.85, light=0.4))
    for a in ten_men([380 + i * 40 for i in range(10)], 1300, 280, 0.7, walk=0.8, face=-1, x_fn=lambda c: -60 * c.u, arms=(20, -10)): st.dyn(0.7, a)
    st.dyn(1.0, glow_at(540, 1200, 500, 0.4, grow=U(0, 1)))
    st.fx.append(motes("dust", 110, color=(255, 230, 170)))
    return st


def v15c():
    st = land("golden", (760, 1000), seed=153, ry=0.18)
    for a in ten_men([120 + i * 30 for i in range(9)], 1320, 240, 0.65, walk=0.8, face=-1, x_fn=lambda c: -80 * c.u, arms=(20, -10)): st.dyn(0.65, a)
    st.dyn(1.0, person(lambda c: 420 + 220 * c.u, G + 30, 480, walk=1.6, head="hood", face=1, arms=lambda c: (165 + 10 * math.sin(c.T * 9), 150), elbow=(5, 5), lean=8))
    st.fx.append(motes("dust", 90))
    return st


def v15d():
    st = land("golden", (700, 980), seed=154, ry=0.25)
    st.dyn(1.0, beam(700, 220, 640, 700, 0, G + 40, 0.3))
    st.dyn(1.0, glow_at(660, 1150, 560, 0.5, pulse=0.1))
    st.dyn(1.0, person(720, G + 30, 510, head="cloth", face=-1, arms=(40, 10), elbow=(20, 10), rimw=5, glow=0.7))
    st.dyn(1.0, person(420, G + 40, 480, head="hood", face=1, kneel=1.0, arms=(110, 120), elbow=(30, 30), bow=30))
    st.fx.append(motes("dust", 90, color=(255, 230, 170)))
    return st


# ======================= VIDEO 16 — MANY PLANS, ONE PURPOSE =======================
def v16a():
    st = land("dusk", (540, 1040), seed=161, ry=0.12, cl=0.4)
    st.dyn(1.0, person(540, G + 30, 480, head="cloth", face=1, arms=(60, 40), elbow=(60, 50), bow=8))
    st.dyn(1.0, scrolls(540, 1060, 10, 330))
    return st


def v16b():
    st = land("storm", (540, 1000), seed=162, sun_r=0, ry=0, cl=0.8)
    st.dyn(1.0, person(540, G + 30, 480, head="cloth", face=1, arms=(160, 150), elbow=(40, 40), bow=-6, cloak=lambda c: 0.7 + 0.2 * math.sin(c.T * 8)))
    st.dyn(1.0, scrolls(540, 1060, 12, 300, scatter=U(0, 1)))
    st.fx.append(motes("leaves", 40, color=(40, 36, 40), speed=3))
    return st


def v16c():
    st = land("golden", (540, 1000), seed=163, ry=0.24, cl=0.5)
    sky_shift(st, "storm", lambda c: 1 - ease(c.u * 2))
    st.dyn(0.9, gold_path((540, 60), (560, 620), grow=U(0.1, 0.8), y_far=1180))
    st.dyn(1.0, person(430, G + 60, 470, head="cloth", face=1, arms=(20, 0)))
    st.dyn(1.0, scrolls(540, 900, 6, 500, scatter=lambda c: 1.2 + c.u))
    return st


def v16d():
    st = land("dawn", (560, 1060), seed=164, sun_r=100, ry=0.26)
    st.static(0.85, path(560, 1220, 40, 560, 760, 0.85, light=0.45))
    st.dyn(1.0, person(lambda c: 520 + 30 * c.u, lambda c: G + 60 - 160 * c.u, lambda_h(), walk=0.6, head="cloth", face=1))
    st.fx.append(motes("dust", 70))
    return st


def lambda_h(): return 440


# ======================= VIDEO 17 — BE STILL =======================
def mount_cracks(x0, x1, y0, y1, seed=1):
    r = random.Random(seed); cr = []
    for i in range(5):
        x = r.uniform(x0, x1); y = r.uniform(y0, y1); pts = [(x, y)]
        for k in range(6): x += r.uniform(-40, 40); y += r.uniform(20, 50); pts.append((x, y))
        cr.append(pts)
    def fn(c):
        d = ImageDraw.Draw(c.img); a = 0.5 + 0.5 * math.sin(c.T * 6)
        for p in cr: d.line([(x + c.ox(0.3), y) for x, y in p], fill=(255, 140, 60, int(160 + 90 * a)), width=4)
    return fn


def v17a():
    st = Stage("storm", sun=(540, 700), sun_r=0, horizon=1150, seed=171)
    st.static(0.3, mountains(1150, 260, 171, 0.3))
    st.dyn(0.3, mount_cracks(150, 900, 900, 1050))
    st.dyn(0.05, clouds(n=12, y0=100, y1=800, alpha=0.8, seed=171, speed=50))
    st.dyn(0.5, waves(1250, 0.5, amp=26, n=6, rough=1.8))
    st.dyn(1.0, lightning([0.8, 3.6, 6.1]))
    st.fx.append(motes("rain", 160, color=(200, 205, 220)))
    return st


def v17b():
    st = Stage("storm", sun=(540, 700), sun_r=0, horizon=1150, seed=172)
    st.static(0.3, mountains(1150, 200, 172, 0.3))
    st.dyn(0.05, clouds(n=12, y0=100, y1=800, alpha=0.8, seed=172, speed=45))
    st.dyn(0.5, waves(1220, 0.5, amp=24, n=4, rough=1.6))
    st.static(1.0, ground(G + 20, 1.0, amp=12, seed=173, grass=0.3))
    st.dyn(1.0, person(540, G + 20, 400, head="cloth", face=1, arms=(5, -5), cloak=lambda c: 0.5 + 0.2 * math.sin(c.T * 7)))
    st.dyn(1.0, lightning([2.0, 5.5]))
    st.fx.append(motes("rain", 140, color=(200, 205, 220)))
    return st


def v17c():
    st = Stage("dawn", sun=(540, 1080), sun_r=80, horizon=1150, seed=174)
    sky_shift(st, "storm", lambda c: 1 - ease(c.u * 1.4))
    st.static(0.3, mountains(1150, 200, 174, 0.3))
    st.dyn(0.05, clouds(n=10, y0=100, y1=800, alpha=0.6, seed=174, speed=10))
    st.dyn(0.1, rays(0.2))
    st.dyn(0.5, waves(1220, 0.5, amp=10, n=4, rough=lambda_rough()))
    st.static(1.0, ground(G + 20, 1.0, amp=12, seed=175, grass=0.3))
    st.dyn(1.0, person(540, G + 20, 400, head="cloth", face=1, arms=(5, -5)))
    st.fx.append(motes("rain", 80, color=(200, 205, 220), alpha=0.5))
    return st


def lambda_rough(): return 0.6


def v17d():
    st = Stage("dawn", sun=(540, 1080), sun_r=90, horizon=1150, seed=176)
    st.static(0.3, mountains(1150, 180, 176, 0.3))
    st.static(0.5, sea(1160, 0.5))
    st.dyn(0.1, rays(0.22)); st.dyn(0.05, clouds(n=6, alpha=0.4, seed=176, speed=6))
    st.dyn(0.6, shimmer(1170, G - 40, 540, 120, 70))
    st.static(1.0, ground(G + 20, 1.0, amp=10, seed=177, grass=0.4))
    st.dyn(1.0, person(540, G + 20, 400, head="cloth", face=1, arms=(10, -5)))
    st.fx.append(motes("dust", 50))
    return st


# ======================= VIDEO 18 — ABIGAIL =======================
def v18a():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=181)
    st.static(0.3, interior("room", window=(80, 300, 300, 1300)))
    st.dyn(1.0, table(640, 1400, 640))
    st.dyn(1.0, actor(lambda c: [("ell", (-220, -40, -120, 0)), ("ell", (-60, -50, 70, 0)), ("ell", (120, -36, 220, 0))] + jar_shapes(60, -110, 90), 640, 1386, glow=0.3))
    st.dyn(1.0, lamp(860, 1386))
    st.dyn(1.0, person(830, G + 40, 520, head="cloth", face=-1, sit=1.0, arms=lambda c: (140, 60 + 10 * math.sin(c.T * 3)), elbow=(-40, 40), lean=-8))
    st.dyn(0.7, person(190, 1360, 380, 0.7, head="cloth", face=1, arms=(60, 50), elbow=(60, 60), glow=0))
    st.dyn(0.7, person(290, 1370, 360, 0.7, head="cloth", face=1, arms=(20, 0), glow=0))
    return st


def v18b():
    st = land("dusk", (760, 1060), seed=182, ry=0.12)
    st.dyn(0.6, army(16, -200, 1100, 1300, 260, speed=35, depth=0.6))
    st.dyn(1.0, person(lambda c: 300 + 40 * c.t, G + 30, 520, walk=0.8, head="helmet", face=1, sword=20, arms=(40, 20), shield=True))
    st.fx.append(motes("dust", 120, speed=2))
    return st


def v18c():
    st = land("golden", (300, 1040), seed=183, ry=0.16)
    st.dyn(0.55, army(12, 760, 1180, 1290, 180, speed=-8, depth=0.55, face=-1))
    def rider(c):
        x = 260 + 70 * c.t
        stamp(c.img, donkey_shapes(300, c.T * 4.5, 1, packs=True), x + c.ox(1.0), G + 40, rim=c.rim, light=c.light, glow=0.3)
        stamp(c.img, person_shapes(400, {"head": "veil", "fem": True, "sit": 1.0, "face": 1, "arms": (60, 40), "elbow": (20, 20)}), x - 20 + c.ox(1.0), G + 40 - 210, rim=c.rim, light=c.light, glow=0.3)
    st.dyn(1.0, rider)
    st.fx.append(motes("dust", 90))
    return st


def v18d():
    st = land("dawn", (560, 1060), seed=184, sun_r=90, ry=0.22)
    st.dyn(0.6, army(10, 650, 1200, 1300, 220, speed=0, depth=0.6, face=-1))
    st.dyn(1.0, person(740, G + 30, 520, head="helmet", face=-1, sword=lambda c: 20 + 120 * ease(c.u * 2), arms=lambda c: (60 - 40 * ease(c.u * 2), 10), elbow=(10, 10), shield=True))
    st.dyn(1.0, person(420, G + 40, 470, head="veil", fem=True, face=1, kneel=1.0, arms=(110, 120), elbow=(30, 30), bow=25))
    st.fx.append(motes("dust", 60))
    return st


# ======================= VIDEO 19 — PLANS FAIL WITHOUT COUNSEL =======================
def v19a():
    st = land("golden", (300, 1020), seed=191, ry=0.14)
    st.dyn(1.0, tower_dyn(620, G + 20, 10, 120, 46, tilt=lambda c: 3 + 2 * c.u))
    st.dyn(1.0, person(820, G + 20, 440, head="cloth", face=-1, arms=lambda c: (160, 140 + 15 * math.sin(c.T * 4)), elbow=(5, 5), carry="stone"))
    st.dyn(0.75, person(180, 1360, 320, 0.75, head="cloth", face=1, arms=(80, 50), elbow=(-20, 0)))
    st.dyn(0.75, person(290, 1370, 300, 0.75, head="cloth", face=1, arms=(40, 0), old=0.6, staff=True))
    return st


def v19b():
    st = land("dusk", (300, 1020), seed=192, ry=0.1, cl=0.6)
    st.dyn(1.0, tower_dyn(560, G + 20, 11, 120, 46, tilt=lambda c: 8 + 6 * ease(c.u) + 1.5 * math.sin(c.T * 3)))
    st.dyn(1.0, person(860, G + 20, 440, head="cloth", face=-1, arms=(140, 120), elbow=(30, 40), lean=-10))
    st.fx.append(motes("dust", 90, speed=2))
    return st


def v19c():
    st = Stage("room", sun=(540, 500), sun_r=0, horizon=1450, seed=193)
    st.static(0.3, interior("room", window=(440, 260, 640, 520)))
    st.dyn(1.0, table(540, 1420, 760))
    st.dyn(1.0, poly_dyn(lambda c: [([(330, 1404), (750, 1404), (720, 1380), (360, 1380)], (240, 214, 160))], (0, 0, 0)))
    st.dyn(1.0, lamp(540, 1380))
    for x, h, fc, old in ((150, 480, 1, 0.7), (290, 470, 1, 0.4), (800, 480, -1, 0.8), (940, 460, -1, 0.3)):
        st.dyn(1.0, person(x, G + 100, h, head="cloth", face=fc, sit=1.0, arms=(80, 60), elbow=(20, 30), old=old, bow=8))
    st.dyn(1.0, person(540, G + 120, 520, head="cloth", face=1, arms=(100, 90), elbow=(10, 10), bow=20))
    return st


def v19d():
    st = land("dawn", (700, 1050), seed=194, sun_r=90, ry=0.24)
    st.dyn(1.0, tower_dyn(540, G + 20, 13, 130, 50, tilt=lambda c: 0.0, seed=1))
    st.dyn(1.0, banner(540 + 4, G + 20 - 13 * 50, 140))
    st.dyn(1.0, glow_at(540, 1000, 520, 0.3))
    st.fx.append(motes("dust", 60))
    return st


# ======================= VIDEO 20 — GIVE ME THIS MOUNTAIN =======================
def v20a():
    st = Stage("dawn", sun=(700, 1180), sun_r=80, horizon=1250, seed=201)
    st.static(0.12, mountains(1240, 140, 201, 0.12)); st.static(0.3, mountains(1330, 70, 202, 0.3, col=(120, 110, 70)))
    st.static(0.5, ground(1420, 0.5, amp=30, seed=203, col=(90, 100, 50), grass=0.4))
    st.static(1.0, cliff(620, 1450, side=1, seed=204))
    st.dyn(0.05, clouds(alpha=0.4, seed=201)); st.dyn(0.1, rays(0.18))
    st.dyn(1.0, person(450, 1455, 440, head="cloth", face=1, arms=(80, 10), elbow=(-5, 5), staff=None))
    st.fx.append(motes("dust", 60))
    return st


def v20b():
    st = land("dusk", (760, 1080), seed=205, kind="desert", ry=0.12)
    st.dyn(0.7, crowd(9, 1360, 300, 40, 205, depth=0.7))
    st.dyn(1.0, person(lambda c: 260 + 60 * c.t, G + 40, 470, walk=0.6, head="cloth", face=1, staff=True, old=lambda c: min(1, c.u * 1.3)))
    st.fx.append(motes("dust", 80, speed=1.5))
    return st


def v20c():
    st = land("golden", (300, 1040), seed=206, ry=0.14, mtn=False)
    st.static(0.35, mountains(1180, 420, 207, 0.35, rough=0.35))
    st.static(0.38, town(340, 760, 760, 0.38, seed=18, scale=0.6, hill=0, domes=0, towers=3, windows=False))
    st.static(0.38, city_wall(300, 800, 800, 90, 0.38, built=1.0, seed=19, blocks=False))
    st.dyn(1.0, person(250, G + 30, 520, head="cloth", face=1, staff=True, arms=(20, 120), elbow=(5, -5), old=1.0))
    return st


def v20d():
    st = Stage("dawn", sun=(760, 700), sun_r=90, horizon=900, seed=208)
    st.static(0.15, mountains(980, 120, 208, 0.15))
    st.dyn(0.05, clouds(n=6, alpha=0.4, seed=208)); st.dyn(0.1, rays(0.24))
    def slope(L, st_):
        c = DARK; L.poly([(-M, 1900), (-M, 1650), (300, 1450), (700, 1150), (W + M, 1000), (W + M, H)], st_.haze(1.0))
        L.poly([(-M, 1650), (300, 1450), (700, 1150), (W + M, 1000), (W + M, 1004), (700, 1154), (300, 1454), (-M, 1654)], (*st_.sky["rim"], 200))
    st.static(1.0, slope)
    st.dyn(1.0, person(lambda c: 520 + 140 * c.u, lambda c: 1290 - 110 * c.u, 400, walk=0.5, head="cloth", face=1, staff=True, old=1.0, lean=10))
    st.dyn(1.0, banner(lambda_x(), 1000, 230))
    return st


def lambda_x(): return 900


VIDEOS = {
    1: [(None, v1a), ("Then one closed door", v1b), ("But Solomon saw", v1c), ("So plan with", v1d)],
    2: [(None, v2a), ("So when he wrote", v2b), ("Notice the word through", v2c), ("And the Shepherd does not", v2d)],
    3: [(None, v3a), ("The prophet Elisha", v3b), ("She poured", v3c), ("She sold the oil", v3d)],
    4: [(None, v4a), ("Haste feels like progress", v4b), ("The man who builds", v4c), ("Do not envy speed", v4d)],
    5: [(None, v5a), ("Isaiah spoke to people", v5b), ("Notice, the strength", v5c), ("The eagle does not", v5d)],
    6: [(None, v6a), ("Then he heard Jesus", v6b), ("And Jesus stopped", v6c), ("Immediately he received", v6d)],
    7: [(None, v7a), ("and by the time", v7b), ("Solomon knew another", v7c), ("But refuse every gain", v7d)],
    8: [(None, v8a), ("A time to plant", v8b), ("If you are in", v8c), ("Winter has never", v8d)],
    9: [(None, v9a), ("let us meet together", v9b), ("Four times they sent", v9c), ("The wall was finished", v9d)],
    10: [(None, v10a), ("One guards his bucket", v10b), ("The other pours", v10c), ("Generosity is not subtraction", v10d)],
    11: [(None, v11a), ("He wrote it from", v11b), ("This verse is not", v11c), ("Your circumstance does not", v11d)],
    12: [(None, v12a), ("Elijah asked her", v12b), ("She obeyed with", v12c), ("And every morning after", v12d)],
    13: [(None, v13a), ("Your temper has cost", v13b), ("Real strength is not", v13c), ("It is how long", v13d)],
    14: [(None, v14a), ("Into that despair", v14b), ("The promise was not", v14c), ("If you feel exiled", v14d)],
    15: [(None, v15a), ("He sent them to", v15b), ("One turned back", v15c), ("And Jesus asked", v15d)],
    16: [(None, v16a), ("Solomon looked at", v16b), ("This is not bad", v16c), ("Make your plans", v16d)],
    17: [(None, v17a), ("Psalm forty-six was", v17b), ("Be still does not", v17c), ("Breathe", v17d)],
    18: [(None, v18a), ("and David strapped", v18b), ("But Abigail", v18c), ("and fell at David's", v18d)],
    19: [(None, v19a), ("Pride makes a man", v19b), ("Wise people collect", v19c), ("Before you sign", v19d)],
    20: [(None, v20a), ("Forty-five years later", v20b), ("Now give me this", v20c), ("Age had not shrunk", v20d)],
}
