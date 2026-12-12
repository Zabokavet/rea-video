"""Per-video worlds (look + hero animation) and scene plans (one entry per narration sentence)."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import (World, W, H, aa, vgrad, radial, canvas, cached, rgba, lerp, ease, mix, zoom, blur_small, darken,
                    particles, fog, poly_layer)
import icons


def I(name, **kw):
    d = {"i": name}
    for k in ("v", "pos", "size", "cam", "col", "col2"):
        if k in kw: d[k] = kw.pop(k)
    if kw: d["q"] = kw
    return d


def V(view="wide", **kw): d = {"v": view}; d.update(kw); return d


def figure(d, k, x, y, h, fill):
    """Standing silhouette, feet at (x, y), height h."""
    s = h / 1.9
    d.polygon([((x + px * s) * k, (y - 0.95 * s + py * s) * k) for px, py in icons.fig_pts(1.0)], fill=fill)


def rim_fig(x, y, h, fill, rimc, off=(-6, -3), blur=6):
    g = aa((W, H), lambda d, k: figure(d, k, x, y, h, rgba(rimc))).filter(ImageFilter.GaussianBlur(blur))
    out = canvas(); out.alpha_composite(g, off); out.alpha_composite(aa((W, H), lambda d, k: figure(d, k, x, y, h, rgba(fill))))
    return out


def windows(d, x0, y0, x1, y1, rng, cols, rows, colors, p=0.5):
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    for r in range(rows):
        for c in range(cols):
            if rng.random() < p:
                d.rectangle([x0 + c * cw + cw * 0.25, y0 + r * ch + ch * 0.25, x0 + c * cw + cw * 0.75, y0 + r * ch + ch * 0.7], fill=rng.choice(colors))


# ======================= V2 red thread =======================
class W2(World):
    accent = (225, 40, 50); light = (235, 220, 220); dark = (8, 6, 7); endbg = (6, 3, 4); tag = (170, 90, 90)
    motif = "embers"; motif_color = (160, 30, 30)

    def base(self):
        im = vgrad([(0, (10, 7, 8)), (1, (2, 2, 3))])
        im.alpha_composite(radial(540, 900, 700, (90, 10, 15), 0.35))
        im.alpha_composite(rim_fig(230, 1300, 760, (5, 5, 6), (150, 30, 35)))
        im.alpha_composite(rim_fig(850, 1300, 760, (5, 5, 6), (150, 30, 35), off=(6, -3)))
        return im

    def thread(self, im, y0, x0, x1, broken, t, wobble=8):
        segs = 7; d = ImageDraw.Draw(im)
        xs = [lerp(x0, x1, i / segs) for i in range(segs + 1)]
        for i in range(segs):
            a, b = xs[i], xs[i + 1]
            ya = y0 + math.sin(t * 2 + i) * wobble; yb = y0 + math.sin(t * 2 + i + 1) * wobble
            if i < broken:
                d.line([(a, ya), (a + 12, ya + 90 + i * 6)], fill=rgba(self.accent, 170), width=4)
                d.line([(b, yb), (b - 12, yb + 80 + i * 5)], fill=rgba(self.accent, 170), width=4)
            else:
                d.line([(a, ya), (b, yb)], fill=rgba(self.accent), width=5)

    def hero(self, im, t, u, c):
        lay = canvas(); self.thread(lay, 860, 330, 750, c["item"], c["T"])
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6))); im.alpha_composite(lay)

    def close(self, t, u, c):
        im = super().close(t, u, c)
        lay = canvas(); self.thread(lay, 260, -20, W + 20, c["item"], c["T"], 4)
        im.alpha_composite(lay)
        return im


S2 = [V(), I("thread"), I("bolt"), I("mask"), I("spotlight"), I("birds"), [I("eye"), I("phone")], I("fire"),
      I("crowd", alone=True), I("snowflake"), V(cam="out"), [I("shield"), V(cam="in2")]]


# ======================= V3 interrogation =======================
class W3(World):
    accent = (215, 230, 110); light = (230, 230, 215); dark = (12, 13, 11); endbg = (8, 9, 7); tag = (160, 165, 120)
    motif = "dust"; motif_color = (220, 225, 170)

    def base(self):
        im = vgrad([(0, (10, 11, 10)), (0.6, (16, 17, 15)), (1, (6, 6, 6))])
        d = ImageDraw.Draw(im)
        d.rectangle([0, 1180, W, H], fill=(14, 14, 13, 255))
        d.polygon([(90, 1080), (990, 1080), (1080, 1300), (0, 1300)], fill=(34, 33, 28, 255))
        for x, s in ((210, -1), (870, 1)):  # two people, half in shadow
            lay = aa((W, H), lambda dd, k, x=x: (dd.ellipse([(x - 95) * k, 600 * k, (x + 95) * k, 840 * k], fill=(20, 20, 19, 255)),
                     dd.rounded_rectangle([(x - 230) * k, 820 * k, (x + 230) * k, 1250 * k], radius=110 * k, fill=(20, 20, 19, 255))))
            im.alpha_composite(lay)
            half = aa((W, H), lambda dd, k, x=x, s=s: dd.ellipse([(x - 95) * k, 600 * k, (x + 95) * k, 840 * k], outline=(200, 205, 150, 200), width=int(5 * k)))
            m = canvas(); ImageDraw.Draw(m).rectangle([x if s < 0 else 0, 0, W if s < 0 else x, H], fill=(255, 255, 255, 255))
            hh = canvas(); hh.paste(half, (0, 0), m.split()[3]); im.alpha_composite(hh)
        return im

    def hero(self, im, t, u, c):
        sw = math.sin(c["T"] * 0.9) * 25
        cone = poly_layer([(540 + sw - 60, 330), (540 + sw + 60, 330), (900 + sw * 2, 1220), (180 + sw * 2, 1220)], (230, 235, 180, 70), 25)
        im.alpha_composite(cone)
        d = ImageDraw.Draw(im)
        d.line([(540, 0), (540 + sw, 250)], fill=(40, 40, 38, 255), width=4)
        d.polygon([(540 + sw - 40, 250), (540 + sw + 40, 250), (540 + sw + 90, 340), (540 + sw - 90, 340)], fill=(30, 32, 30, 255))
        d.ellipse([540 + sw - 40, 320, 540 + sw + 40, 350], fill=(255, 255, 220, 255))
        im.alpha_composite(radial(540 + sw * 2, 1150, 430, (230, 235, 180), 0.25))


S3 = [V(), I("figure"), V(cam="up"), I("bubble"), I("scroll"), I("hand"), I("fire"), I("bubbles"), I("exit"), I("laugh"),
      I("book"), I("eye"), I("magnifier"), V(cam="in2")]


# ======================= V4 Rome at dawn =======================
class W4(World):
    accent = (245, 160, 110); light = (240, 228, 210); dark = (30, 22, 20); endbg = (16, 10, 9); tag = (200, 160, 130)
    motif = "dust"; motif_color = (255, 210, 150)

    def base(self):
        im = vgrad([(0, (40, 30, 70)), (0.35, (150, 80, 90)), (0.55, (245, 150, 90)), (0.62, (255, 200, 130)), (1, (60, 40, 35))])
        im.alpha_composite(radial(540, 1150, 380, (255, 230, 170), 0.9))
        d = ImageDraw.Draw(im)
        d.ellipse([440, 1050, 640, 1250], fill=(255, 236, 190, 255))
        def temple(dd, k):
            dd.polygon([(60 * k, 900 * k), (540 * k, 720 * k), (1020 * k, 900 * k)], fill=(40, 26, 30, 255))
            dd.rectangle([80 * k, 900 * k, 1000 * k, 950 * k], fill=(40, 26, 30, 255))
            for i in range(8):
                x = 120 + i * 120
                dd.rectangle([(x - 26) * k, 950 * k, (x + 26) * k, 1420 * k], fill=(46, 30, 34, 255))
            dd.rectangle([40 * k, 1420 * k, 1040 * k, 1480 * k], fill=(40, 26, 30, 255))
            dd.rectangle([0, 1480 * k, W * k, H * k], fill=(30, 20, 22, 255))
        im.alpha_composite(aa((W, H), temple))
        return im

    def hero(self, im, t, u, c): fog(im, c["T"], (255, 205, 160), 0.4, 18)

    def statue(self, t, u, c):
        def mk():
            im = vgrad([(0, (60, 40, 50)), (1, (20, 14, 16))])
            im.alpha_composite(radial(250, 600, 900, (255, 190, 130), 0.4))
            marble = (222, 212, 196, 255)
            def f(d, k):
                pts = [((560 - x * 520) * k, (330 + y * 520) * k) for x, y in [(0.00, 0.10), (0.10, 0.00), (0.32, -0.05), (0.48, 0.06), (0.56, 0.20), (0.58, 0.34), (0.66, 0.46), (0.60, 0.50), (0.60, 0.58), (0.63, 0.62), (0.59, 0.66), (0.60, 0.74), (0.55, 0.80), (0.46, 0.84), (0.42, 0.95), (0.40, 1.08), (0.70, 1.18), (0.95, 1.33), (1.05, 2.4), (-0.8, 2.4), (-0.65, 1.25), (-0.25, 1.10), (-0.15, 0.95), (-0.12, 0.70), (-0.15, 0.45), (-0.10, 0.25)]]
                d.polygon(pts, fill=marble)
                for (hx, hy) in [(600, 330), (640, 360), (650, 410), (600, 380), (630, 450), (560, 345), (520, 340)]:
                    d.ellipse([(hx - 34) * k, (hy - 34) * k, (hx + 34) * k, (hy + 34) * k], fill=(200, 188, 170, 255))
            im.alpha_composite(aa((W, H), f))
            mask = im.split()[3]
            g = np.linspace(1.15, 0.35, W)[None, :, None]
            arr = np.asarray(im.convert("RGB"), np.float32)
            stat = np.asarray(aa((W, H), f).split()[3], np.float32)[..., None] / 255
            arr = arr * (1 - stat) + np.clip(arr * g, 0, 255) * stat
            im = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
            return im
        im = cached("statue", mk).copy()
        im.alpha_composite(radial(400, 700, lerp(300, 700, u), (255, 200, 140), 0.3 * u))
        fog(im, c["T"], (255, 205, 160), 0.35, 18)
        return im

    def desk(self, t, u, c):
        def mk():
            im = vgrad([(0, (26, 18, 16)), (1, (10, 7, 6))])
            d = ImageDraw.Draw(im); d.rectangle([0, 1100, W, H], fill=(60, 38, 26, 255))
            im.alpha_composite(radial(800, 700, 700, (255, 180, 110), 0.35))
            return im
        im = cached("desk4", mk).copy()
        from engine import icon_image
        sc = icon_image("scroll", 640, t, u, None, self.accent, self.light, self.dark)
        im.alpha_composite(sc, (220, 560))
        q = icon_image("quill", 380, t, u, None, self.accent, self.light, self.dark)
        im.alpha_composite(q, (620 + int(math.sin(t * 3) * 10), 640))
        return im


S4 = [V(), V("desk"), I("crown"), I("book"), V("statue"), I("scroll"), I("ripple"), I("bust"), V("statue", cam="in2"),
      I("book", v="desk"), [V(cam="out"), V("statue")]]


# ======================= V5 rainy neon city =======================
class W5(World):
    accent = (60, 215, 235); light = (220, 240, 245); dark = (8, 10, 18); endbg = (4, 6, 12); tag = (110, 170, 190)
    motif = "rain"; motif_color = (170, 200, 230)

    def base(self):
        im = vgrad([(0, (8, 8, 22)), (0.55, (22, 14, 40)), (0.56, (10, 10, 18)), (1, (6, 6, 12))])
        rng = random.Random(5); d = ImageDraw.Draw(im)
        x = -40
        while x < W:
            w = rng.randint(120, 220); h = rng.randint(500, 950)
            d.rectangle([x, 1060 - h, x + w, 1060], fill=(12, 12, 22, 255))
            windows(d, x, 1060 - h, x + w, 1050, rng, 4, h // 60, [(255, 210, 140, 200), (120, 200, 255, 160)], 0.25)
            x += w + rng.randint(0, 20)
        for (x0, y0, x1, y1, col) in [(120, 640, 330, 680, (255, 60, 170)), (700, 560, 760, 820, (60, 220, 240)), (420, 760, 560, 790, (255, 120, 60))]:
            gl = canvas(); ImageDraw.Draw(gl).rounded_rectangle([x0, y0, x1, y1], radius=12, fill=rgba(col, 255))
            im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(18))); im.alpha_composite(gl)
        top = im.crop((0, 0, W, 1060))
        ref = top.transpose(Image.FLIP_TOP_BOTTOM).resize((W, H - 1060)).filter(ImageFilter.GaussianBlur(6))
        ref = darken(ref, 0.45)
        im.paste(ref, (0, 1060))
        return im

    def hero(self, im, t, u, c):
        x = lerp(260, 820, c["prog"]); y = 1250
        def f(d, k):
            figure(d, k, x, y, 330, (5, 5, 8, 255))
            d.pieslice([(x - 120) * k, (y - 420) * k, (x + 120) * k, (y - 230) * k], 180, 360, fill=(10, 30, 40, 255))
            d.arc([(x - 120) * k, (y - 420) * k, (x + 120) * k, (y - 230) * k], 180, 360, fill=rgba(self.accent), width=int(5 * k))
            d.line([(x * k, (y - 325) * k), (x * k, (y - 200) * k)], fill=(30, 30, 40, 255), width=int(5 * k))
        im.alpha_composite(aa((W, H), f))


S5 = [V(), I("umbrella"), I("hand"), I("spotlight"), I("coins"), I("door"), I("scale"), I("hourglass"), I("wall"),
      [I("fence"), V(cam="out")]]


# ======================= V6 chessboard in fog =======================
class W6(World):
    accent = (150, 195, 245); light = (230, 236, 245); dark = (14, 16, 22); endbg = (6, 8, 12); tag = (140, 160, 190)
    motif = None

    def board(self, top=False):
        im = vgrad([(0, (40, 48, 62)), (0.5, (22, 26, 36)), (1, (10, 12, 16))])
        d = ImageDraw.Draw(im)
        if top:
            s = 150; ox, oy = -60, 360
            for r in range(9):
                for c in range(9):
                    col = (215, 218, 225, 255) if (r + c) % 2 == 0 else (24, 26, 32, 255)
                    d.rectangle([ox + c * s, oy + r * s, ox + (c + 1) * s, oy + (r + 1) * s], fill=col)
        else:
            vy = 600; rows = 9
            def X(col, y): return 540 + (col - 4) * lerp(60, 330, (y - vy) / (H - vy))
            for r in range(rows):
                y0 = vy + (H - vy) * (r / rows) ** 1.6; y1 = vy + (H - vy) * ((r + 1) / rows) ** 1.6
                for c in range(-2, 11):
                    col = (210, 214, 222, 255) if (r + c) % 2 == 0 else (22, 24, 30, 255)
                    d.polygon([(X(c, y0), y0), (X(c + 1, y0), y0), (X(c + 1, y1), y1), (X(c, y1), y1)], fill=col)
        return im

    def base(self): return self.board()

    def pieces(self, im, t, c, top=False):
        from engine import icon_image
        moving = c["i"] % 4
        sets = [("king", 540, 820, 300), ("pawn", 300, 1000, 230), ("knight", 800, 980, 260), ("queen", 380, 760, 220)]
        for j, (n, x, y, s) in enumerate(sets):
            if top: s = int(s * 0.7)
            dx = ease(min(1, t / 3)) * 120 if j == moving else 0
            ic = icon_image(n, s, 0, 0, {"fill": (30, 32, 40, 255) if j % 2 else (225, 228, 235, 255)}, self.accent, self.light, self.dark)
            im.alpha_composite(ic, (int(x - s / 2 + dx), int(y - s / 2)))

    def hero(self, im, t, u, c):
        self.pieces(im, t, c); fog(im, c["T"], (200, 210, 230), 0.45, 30)

    def top(self, t, u, c):
        im = cached("top6", lambda: self.board(True)).copy()
        self.pieces(im, t, c, True); fog(im, c["T"], (200, 210, 230), 0.4, 30)
        return im

    def close(self, t, u, c):
        im = super().close(t, u, c); fog(im, c["T"], (200, 210, 230), 0.3, 30); return im


S6 = [V(), I("king"), V("top"), I("hourglass"), I("clock", speed=60), I("chain"), I("hand"), I("eye"), I("shield"),
      I("crowd", alone=True), I("knight"), [V("top"), V(cam="out")]]


# ======================= V7 ocean at blue hour =======================
class W7(World):
    accent = (255, 165, 90); light = (215, 240, 240); dark = (8, 24, 32); endbg = (4, 14, 20); tag = (120, 180, 180)
    motif = None

    def base(self):
        im = vgrad([(0, (10, 30, 60)), (0.42, (30, 90, 110)), (0.5, (230, 140, 90)), (0.505, (20, 60, 75)), (1, (4, 16, 24))])
        d = ImageDraw.Draw(im)
        rng = random.Random(7)
        for i in range(160):
            y = rng.uniform(980, H); w = rng.uniform(40, 220) * (y - 900) / 1000
            x = rng.uniform(0, W)
            d.line([(x - w, y), (x + w, y)], fill=(255, 170, 100, int(rng.uniform(20, 70))), width=2)
        return im

    BOATS = [(160, 1120, 0.7), (420, 1300, 1.0), (760, 1180, 0.8), (600, 1560, 1.3), (900, 1450, 1.1)]

    def hero(self, im, t, u, c):
        from engine import icon_image
        T = c["T"]
        for j, (x, y, s) in enumerate(self.BOATS):
            S = int(260 * s)
            ic = icon_image("boat", S, T + j, 0, None, self.accent, self.light, self.dark)
            xx = (x + T * 12 * s) % (W + 300) - 150
            im.alpha_composite(radial(xx, y + 40, 170 * s, (255, 170, 90), 0.25), (0, 0))
            im.alpha_composite(ic, (int(xx - S / 2), int(y - S / 2)))

    def post(self, im, t, u, c):
        return particles(im, "bokeh", c["T"], (255, 180, 110), n=12, alpha=0.35)


S7 = [V(), V(cam="panl"), I("boat"), I("fire"), I("phone"), I("shield"), I("lock"), I("bubble"), I("battery"), I("scale"),
      I("sun"), I("envelope"), [I("ear"), V(cam="out")]]


# ======================= V8 winter, barbed wire, a flower =======================
class W8(World):
    accent = (225, 200, 140); light = (215, 215, 212); dark = (26, 27, 29); endbg = (12, 12, 13); tag = (170, 160, 130)
    motif = "snow"; motif_color = (225, 225, 228)

    def base(self):
        im = vgrad([(0, (120, 122, 126)), (0.55, (80, 82, 86)), (0.56, (52, 48, 44)), (1, (28, 26, 24))])
        d = ImageDraw.Draw(im)
        for x in range(60, W, 240):
            d.rectangle([x - 10, 640, x + 10, 1180], fill=(38, 34, 30, 255))
        for y in (700, 820, 940, 1060):
            pts = [(x, y + 8 * math.sin(x / 70)) for x in range(-20, W + 40, 40)]
            d.line(pts, fill=(36, 34, 32, 255), width=4)
            for x, yy in pts[::2]:
                d.line([(x - 10, yy - 10), (x + 10, yy + 10)], fill=(36, 34, 32, 255), width=3)
                d.line([(x - 10, yy + 10), (x + 10, yy - 10)], fill=(36, 34, 32, 255), width=3)
        rng = random.Random(8)
        for _ in range(140):
            x, y = rng.uniform(0, W), rng.uniform(1080, H)
            d.ellipse([x - 30, y - 6, x + 30, y + 6], fill=(46, 42, 38, 120))
        return im

    def hero(self, im, t, u, c):
        from engine import icon_image
        g = 0.2 + 0.8 * c["prog"]
        ic = icon_image("flower", 340, 5, g, None, self.accent, self.light, self.dark)
        im.alpha_composite(radial(540, 1180, 260, (230, 210, 150), 0.25 * g))
        im.alpha_composite(ic, (370, 1020))

    def desk(self, t, u, c):
        def mk():
            im = vgrad([(0, (30, 29, 28)), (1, (12, 12, 12))]); d = ImageDraw.Draw(im)
            d.rectangle([0, 1150, W, H], fill=(48, 42, 36, 255))
            im.alpha_composite(radial(820, 520, 620, (235, 210, 150), 0.45))
            d = ImageDraw.Draw(im)
            d.line([(820, 300), (820, 560)], fill=(20, 20, 20, 255), width=8); d.polygon([(700, 560), (940, 560), (880, 470), (760, 470)], fill=(24, 24, 22, 255))
            d.rectangle([220, 1120, 860, 1180], fill=(225, 220, 205, 255))
            return im
        return cached("desk8", mk).copy()


S8 = [V(), I("heart", crack=1), V(cam="panl"), I("eye"), I("flower"), I("book", v="desk"), I("key"), I("compass"),
      I("flower", v="close"), [V(cam="in2"), I("pen", v="desk")]]


# ======================= V9 dinner table, candles =======================
class W9(World):
    accent = (235, 80, 105); light = (240, 225, 225); dark = (20, 6, 10); endbg = (12, 3, 6); tag = (180, 110, 120)
    motif = None

    def base(self):
        im = vgrad([(0, (40, 8, 16)), (0.6, (24, 4, 10)), (1, (8, 2, 4))])
        d = ImageDraw.Draw(im)
        d.polygon([(390, 820), (690, 820), (1080, 1700), (0, 1700)], fill=(60, 48, 46, 255))
        d.polygon([(390, 820), (690, 820), (680, 835), (400, 835)], fill=(90, 70, 66, 255))
        return im

    def hero(self, im, t, u, c):
        from engine import icon_image
        h = 1 - 0.75 * c["prog"]
        T = c["T"]
        k = c["item"]
        def ch(dd, kk):
            for j, (x, y, s) in enumerate([(340, 980, 0.7), (740, 980, 0.7), (230, 1250, 1.0), (850, 1250, 1.0), (110, 1560, 1.3), (970, 1560, 1.3)]):
                off = (-1 if x < 540 else 1) * (90 * s if j < k else 0)
                xx = x + off
                dd.rounded_rectangle([(xx - 50 * s) * kk, (y - 200 * s) * kk, (xx + 50 * s) * kk, (y + 20 * s) * kk], radius=18 * s * kk, fill=(14, 4, 8, 255))
        im.alpha_composite(aa((W, H), ch))
        for j, (x, y, s) in enumerate([(470, 900, 0.5), (610, 900, 0.5), (420, 1060, 0.7), (660, 1060, 0.7), (360, 1260, 0.9), (720, 1260, 0.9)]):
            S = int(300 * s)
            im.alpha_composite(radial(x, y - S * 0.2, 160 * s, (255, 170, 90), 0.35))
            ic = icon_image("candle", S, T + j * 0.7, 0, {"h": round(h, 2)}, (255, 180, 90), (235, 225, 210), self.dark, glow=False)
            im.alpha_composite(ic, (int(x - S / 2), int(y - S / 2)))


S9 = [V(), I("candle"), V(cam="in2"), I("gift"), I("bubbles"), I("laugh"), I("phone"), I("envelope"), I("clock"), I("candle", h=0.4),
      I("eye"), [V(cam="out"), I("chair")]]


# ======================= V10 the white line =======================
class W10(World):
    accent = (180, 130, 255); light = (230, 230, 240); dark = (16, 12, 24); endbg = (8, 6, 14); tag = (160, 150, 190)
    motif = None

    def base(self):
        im = vgrad([(0, (10, 8, 16)), (0.45, (26, 20, 40)), (1, (14, 10, 22))])
        d = ImageDraw.Draw(im); rng = random.Random(10)
        for _ in range(40):
            x = rng.uniform(-200, W); y = rng.uniform(700, H)
            d.line([(x, y), (x + rng.uniform(100, 400), y + rng.uniform(-60, 60)), (x + rng.uniform(300, 700), y + rng.uniform(-80, 80))], fill=(70, 60, 90, 90), width=2)
        line = canvas(); ImageDraw.Draw(line).rectangle([0, 1095, W, 1105], fill=(255, 255, 255, 255))
        im.alpha_composite(line.filter(ImageFilter.GaussianBlur(14))); im.alpha_composite(line.filter(ImageFilter.GaussianBlur(4))); im.alpha_composite(line)
        return im

    def hero(self, im, t, u, c):
        dist = lerp(620, 40, c["item"] / 7) - ease(u) * 25
        y = 1100 - dist
        sc = lerp(0.6, 1.0, 1 - dist / 620)
        def f(d, k):
            for s in (-1, 1):
                x = 540 + s * 70 * sc
                d.polygon([((x - 60 * sc) * k, y * k), ((x + 60 * sc) * k, y * k), ((x + 55 * sc) * k, (y - 160 * sc) * k), ((x + 25 * sc) * k, (y - 210 * sc) * k), ((x - 35 * sc) * k, (y - 200 * sc) * k), ((x - 60 * sc) * k, (y - 30 * sc) * k)], fill=(8, 6, 12, 255))
                d.rectangle([(x - 30 * sc) * k, (y - 420 * sc) * k, (x + 25 * sc) * k, (y - 190 * sc) * k], fill=(8, 6, 12, 255))
        im.alpha_composite(aa((W, H), f))
        im.alpha_composite(radial(540, y, 260, (200, 160, 255), 0.18))


S10 = [V(), I("footprints"), V(cam="in2"), I("laugh"), I("clock", speed=8), I("box", open=1), I("megaphone"), I("hand"), I("mask"),
       I("eye"), I("scale"), [V(cam="out"), I("shield")]]


# ======================= V11 antique study =======================
class W11(World):
    accent = (220, 185, 100); light = (230, 225, 205); dark = (10, 22, 16); endbg = (5, 12, 9); tag = (170, 160, 110)
    motif = "dust"; motif_color = (230, 200, 130)

    def base(self):
        im = vgrad([(0, (12, 30, 22)), (0.6, (8, 22, 16)), (1, (4, 10, 7))])
        d = ImageDraw.Draw(im)
        for x in range(0, W, 270):
            d.rectangle([x + 20, 150, x + 250, 1000], outline=(24, 48, 36, 255), width=6)
        rng = random.Random(11)
        for row in range(3):
            y = 260 + row * 230
            x = 40
            while x < W - 40:
                w = rng.randint(22, 46); hgt = rng.randint(120, 190)
                d.rectangle([x, y + 200 - hgt, x + w, y + 200], fill=rng.choice([(70, 30, 24, 255), (30, 50, 40, 255), (90, 70, 40, 255), (40, 30, 26, 255)]))
                x += w + 4
            d.rectangle([20, y + 200, W - 20, y + 214], fill=(50, 34, 22, 255))
        d.rectangle([0, 1180, W, H], fill=(48, 30, 20, 255))
        im.alpha_composite(radial(780, 1000, 700, (255, 190, 110), 0.35))
        return im

    def hero(self, im, t, u, c):
        from engine import icon_image
        im.alpha_composite(icon_image("box", 520, t, 0, None, self.accent, self.light, self.dark), (130, 820))
        im.alpha_composite(icon_image("candle", 300, c["T"], 0, {"h": 0.8}, (255, 190, 100), (235, 225, 200), self.dark), (700, 860))
        im.alpha_composite(icon_image("key", 240, 0, 0, None, self.accent, self.light, self.dark), (640, 1120))


S11 = [V(), I("lock"), I("shield"), I("box"), I("footprints"), I("coins"), I("heart"), I("bubbles"), I("gift"), I("key"), I("sprout"),
       I("brain"), I("seal"), [I("box", open=1), V(cam="out")]]


# ======================= V12 ink painting, Musashi =======================
class W12(World):
    accent = (200, 40, 40); light = (25, 22, 20); dark = (236, 226, 204); endbg = (16, 14, 12); tag = (200, 80, 70)
    motif = "petals"; motif_color = (240, 170, 185)

    def base(self):
        im = vgrad([(0, (238, 228, 205)), (1, (222, 210, 185))])
        rng = np.random.default_rng(12)
        tex = Image.fromarray((rng.normal(0, 7, (H // 4, W // 4)) + 128).clip(0, 255).astype(np.uint8), "L").resize((W, H))
        im = Image.composite(darken(im, 0.06), im, tex.point(lambda v: 255 if v > 132 else 0))
        im.alpha_composite(radial(700, 520, 150, (200, 40, 40), 1.0, power=0.15))
        for j, (y, col, a) in enumerate([(900, (120, 115, 110), 0.6), (1000, (70, 66, 62), 0.8), (1120, (30, 28, 26), 0.9)]):
            pts = [(-50, H)] + [(x, y - 260 * abs(math.sin(x / (260 + j * 90) + j)) - 80 * math.sin(x / 70 + j)) for x in range(-50, W + 60, 30)] + [(W + 50, H)]
            im.alpha_composite(poly_layer(pts, rgba(col, int(255 * a)), 6 - j * 2))
        cave = canvas(); dd = ImageDraw.Draw(cave)
        dd.polygon([(0, 0), (W, 0), (W, H), (980, H), (1040, 900), (960, 300), (700, 120), (380, 120), (120, 320), (60, 900), (120, H), (0, H)], fill=(18, 16, 14, 255))
        im.alpha_composite(cave.filter(ImageFilter.GaussianBlur(14)))
        def sage(d, k):
            x, y = 540, 1560
            d.ellipse([(x - 55) * k, (y - 520) * k, (x + 55) * k, (y - 400) * k], fill=(16, 14, 12, 255))
            d.polygon([((x - 60) * k, (y - 410) * k), ((x + 60) * k, (y - 410) * k), ((x + 230) * k, y * k), ((x - 230) * k, y * k)], fill=(16, 14, 12, 255))
            d.ellipse([(x - 30) * k, (y - 560) * k, (x + 30) * k, (y - 500) * k], fill=(16, 14, 12, 255))  # topknot
        im.alpha_composite(aa((W, H), sage))
        return im

    def close_base(self):
        im = vgrad([(0, (238, 228, 205)), (1, (220, 208, 182))])
        im.alpha_composite(radial(540, 760, 520, (200, 40, 40), 0.08))
        return im

    def close(self, t, u, c):
        im = cached(("close", id(self)), self.close_base).copy()
        d = ImageDraw.Draw(im); d.rectangle([840, 1180, 960, 1300], fill=(190, 36, 36, 255))
        d.rectangle([860, 1200, 940, 1280], outline=(236, 226, 204, 255), width=6)
        return im


S12 = [I("katana"), V(), [I("katana"), I("brush")], I("scroll"), I("stone"), I("leaf"), I("mountain"), V(cam="in2"), I("mirror"),
       V(cam="in2")]


# ======================= V13 theatre, marionette =======================
class W13(World):
    accent = (255, 160, 60); light = (240, 225, 210); dark = (14, 4, 6); endbg = (8, 2, 3); tag = (190, 120, 90)
    motif = "dust"; motif_color = (255, 210, 160)

    def base(self):
        im = vgrad([(0, (8, 2, 3)), (1, (4, 1, 2))])
        d = ImageDraw.Draw(im)
        for side in (0, 1):
            for i in range(9):
                x0 = (i * 36) if side == 0 else (W - 330 + i * 36)
                sh = 60 + 60 * (0.5 + 0.5 * math.sin(i * 1.7))
                d.rectangle([x0, 0, x0 + 36, H], fill=(int(sh * 1.6), 10, 18, 255))
        d.rectangle([0, 0, W, 170], fill=(110, 10, 20, 255))
        for i in range(12): d.ellipse([i * 95 - 20, 120, i * 95 + 110, 230], fill=(110, 10, 20, 255))
        d.rectangle([0, 1380, W, H], fill=(28, 18, 14, 255))
        im.alpha_composite(poly_layer([(470, 170), (610, 170), (860, 1420), (220, 1420)], (255, 225, 170, 60), 30))
        im.alpha_composite(radial(540, 1400, 360, (255, 220, 160), 0.3))
        return im

    def hero(self, im, t, u, c):
        from engine import icon_image
        cut = math.ceil(c["item"] * 4 / 7) if c["items"] else 0
        free = c["item"] >= 7 and c["sent"] >= 10
        ic = icon_image("puppet", 760, t, u if not free else 1.0, {"cut": 4 if free else cut}, self.accent, self.light, self.dark)
        im.alpha_composite(ic, (160, 560 + int(math.sin(c["T"] * 1.5) * 8 * (0 if free else 1))))


S13 = [V(), I("mask"), V(cam="in2"), I("fence"), I("megaphone"), I("scale"), I("phone", ping=False), I("gift"), I("mirror", crack=1),
       I("door", close=1), I("scissors"), [V(cam="out"), I("puppet", cut=4)]]


# ======================= V14 zen garden =======================
class W14(World):
    accent = (90, 225, 235); light = (235, 238, 240); dark = (54, 58, 64); endbg = (20, 22, 26); tag = (140, 170, 175)
    motif = "rain"; motif_color = (200, 220, 230)

    def base(self):
        im = vgrad([(0, (70, 76, 84)), (0.35, (96, 100, 106)), (1, (150, 152, 150))])
        d = ImageDraw.Draw(im)
        for i in range(60):
            y = 640 + i * 22
            d.line([(x, y + 4 * math.sin(x / 40 + i)) for x in range(0, W + 20, 20)], fill=(180, 182, 180, 255), width=3)
        for r in range(1, 9):
            d.ellipse([540 - r * 46, 1150 - r * 20, 540 + r * 46, 1150 + r * 20], fill=None, outline=(200, 202, 200, 255), width=3)
        d.ellipse([440, 1080, 640, 1190], fill=(50, 52, 56, 255))
        d.ellipse([140, 1420, 400, 1560], fill=(70, 72, 76, 255))
        d.ellipse([180, 1430, 360, 1480], fill=(30, 70, 80, 255))
        d.rectangle([0, 0, W, 620], fill=(46, 50, 56, 255))
        return im

    def hero(self, im, t, u, c):
        T = c["T"]; d = ImageDraw.Draw(im)
        for j in range(3):
            ph = (T * 0.7 + j / 3) % 1
            r = ph * 90
            d.ellipse([270 - r, 1455 - r * 0.25, 270 + r, 1455 + r * 0.25], outline=rgba(self.accent, int(220 * (1 - ph))), width=3)


S14 = [V(), I("stone"), V(cam="in2"), I("wave"), I("mirror"), I("bubbles"), I("bubble"), I("ripple"), I("footprints"), I("stone"),
       V(cam="panl"), [I("ripple"), V(cam="out")]]


# ======================= V15 boxing gym =======================
class W15(World):
    accent = (235, 200, 60); light = (220, 228, 235); dark = (16, 22, 30); endbg = (8, 11, 15); tag = (150, 160, 170)
    motif = "chalk"; motif_color = (230, 225, 200)

    def base(self):
        im = vgrad([(0, (30, 44, 60)), (0.7, (20, 30, 42)), (1, (12, 16, 22))])
        d = ImageDraw.Draw(im)
        for i, x in enumerate((120, 420, 720)):
            d.rectangle([x, 160, x + 220, 520], fill=(120, 120, 90, 255))
            d.line([(x + 110, 160), (x + 110, 520)], fill=(30, 40, 50, 255), width=8); d.line([(x, 340), (x + 220, 340)], fill=(30, 40, 50, 255), width=8)
            im.alpha_composite(poly_layer([(x, 160), (x + 220, 160), (x + 520, 1700), (x + 120, 1700)], (235, 210, 120, 45), 40))
        d = ImageDraw.Draw(im)
        for y in (1180, 1260, 1340): d.line([(0, y), (W, y - 40)], fill=(180, 40, 40, 255), width=10)
        d.rectangle([0, 1420, W, H], fill=(24, 28, 32, 255))
        return im

    def hero(self, im, t, u, c):
        from engine import icon_image
        ic = icon_image("bag", 900, c["T"], 0, None, (120, 40, 36), self.light, self.dark, glow=False)
        im.alpha_composite(ic, (90, 0))


S15 = [V(), I("glove"), I("hand"), I("laugh"), I("bubbles"), I("scale"), I("phone"), I("clock", speed=120), I("megaphone"),
       I("footprints"), I("bag", v="close"), I("mirror"), [V(cam="out"), I("glove")]]


# ======================= V16 lighthouse, storm to sunrise =======================
class W16(World):
    accent = (255, 180, 70); light = (235, 230, 220); dark = (20, 24, 30); endbg = (10, 10, 12); tag = (190, 160, 120)
    motif = "rain"; motif_color = (190, 200, 215)

    def sky(self, p):
        top = mix((30, 34, 42), (70, 90, 140), p); mid = mix((60, 66, 76), (250, 170, 90), p); hor = mix((80, 86, 96), (255, 215, 140), p)
        return vgrad([(0, top), (0.45, mid), (0.6, hor), (0.61, mix((30, 36, 44), (60, 70, 90), p)), (1, (14, 18, 24))])

    def wide(self, t, u, c):
        p = round(ease(c["prog"]) * 12) / 12
        def mk():
            im = self.sky(p)
            if p > 0.5: im.alpha_composite(radial(300, 1170, 420, (255, 210, 140), (p - 0.5) * 1.6))
            d = ImageDraw.Draw(im)
            d.polygon([(560, 1000), (720, 900), (1080, 880), (1080, H), (480, H)], fill=(18, 20, 24, 255))
            d.polygon([(800, 890), (900, 890), (880, 520), (820, 520)], fill=(200, 200, 196, 255))
            for y in (600, 720, 840): d.line([(816 + (y - 520) * 0.02, y), (884 - (y - 520) * 0.02, y)], fill=(170, 50, 40, 255), width=26)
            d.rectangle([815, 470, 885, 520], fill=(255, 220, 140, 255)); d.polygon([(805, 470), (895, 470), (850, 420)], fill=(30, 30, 34, 255))
            d.rectangle([960, 820, 1000, 860], fill=(255, 200, 110, 255))
            return im
        im = cached(("w16", p), mk).copy()
        a = c["T"] * 1.4; bx = math.cos(a)
        im.alpha_composite(poly_layer([(850, 495), (850 + 1200 * bx, 380), (850 + 1200 * bx, 620)], (255, 235, 170, int(80 * abs(bx) * (1 - p * 0.6))), 20))
        d = ImageDraw.Draw(im)
        T = c["T"]
        for i in range(10):
            y = 1180 + i * 70
            amp = (40 - 25 * p) * (1 - i / 14)
            d.line([(x, y + amp * math.sin(x / 90 + T * 2 + i)) for x in range(-20, 600, 20)], fill=(140, 150, 160, 160), width=4)
        return im

    def post(self, im, t, u, c):
        p = c["prog"]
        if p < 0.75: particles(im, "rain", c["T"], (190, 200, 215), n=int(140 * (1 - p / 0.75)) + 1)
        return im


S16 = [V(), I("lighthouse"), V(cam="in2"), I("mask"), I("book"), I("key"), I("door", close=1), I("scale"), I("umbrella"),
       I("heart", crack=1), [V(cam="out"), I("sun")]]


# ======================= V17 Greek street =======================
class W17(World):
    accent = (40, 120, 235); light = (250, 248, 240); dark = (22, 28, 44); endbg = (10, 16, 30); tag = (150, 170, 200)
    motif = None

    def base(self):
        im = vgrad([(0, (40, 120, 220)), (0.5, (130, 190, 245)), (0.51, (238, 232, 218)), (1, (210, 200, 182))])
        d = ImageDraw.Draw(im)
        for (x0, x1, top) in [(-20, 300, 420), (700, 1100, 360)]:
            d.rectangle([x0, top, x1, 980], fill=(246, 242, 232, 255))
            for wx in range(x0 + 50, x1 - 40, 110):
                d.rectangle([wx, top + 120, wx + 50, top + 230], fill=(40, 90, 170, 255))
            d.rectangle([x0, top - 20, x1, top], fill=(220, 214, 200, 255))
        for x in range(360, 680, 80): d.rectangle([x, 640, x + 34, 980], fill=(236, 230, 216, 255))
        d.rectangle([340, 610, 700, 645], fill=(236, 230, 216, 255))
        d.polygon([(0, 980), (W, 980), (W, H), (0, H)], fill=(214, 204, 186, 255))
        for i in range(14): d.line([(0, 1000 + i * 70), (W, 1000 + i * 70)], fill=(200, 190, 172, 255), width=2)
        return im

    def hero(self, im, t, u, c):
        from engine import icon_image
        L = lerp(200, 900, min(1, c["prog"] * 1.6))
        sh = canvas()
        for j, x in enumerate((700, 820, 940)):
            def f(d, k, x=x):
                d.polygon([(x * k, 1500 * k), ((x + 50) * k, 1500 * k), ((x - 30 - L * 0.4) * k, (1500 - L) * k), ((x - 80 - L * 0.4) * k, (1500 - L) * k)], fill=(60, 60, 90, 110))
                d.line([((x + 25) * k, 1500 * k), ((x - 40 - L * 0.42) * k, (1500 - L * 1.15) * k)], fill=(60, 60, 90, 110), width=int(8 * k))
            sh.alpha_composite(aa((W, H), f))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
        im.alpha_composite(icon_image("jar", 420, 0, 0, None, (150, 90, 60), (250, 240, 230), self.dark, glow=False), (80, 1050))
        im.alpha_composite(icon_image("dog", 300, c["T"], 0, None, (60, 50, 40), (250, 240, 230), (50, 42, 36), glow=False), (480, 1250))
        im.alpha_composite(icon_image("dog", 220, c["T"] + 1, 0, None, (60, 50, 40), (250, 240, 230), (60, 50, 44), glow=False), (720, 1140))

    def close_base(self):
        im = vgrad([(0, (90, 160, 235)), (0.18, (170, 205, 245)), (0.19, (246, 241, 230)), (1, (214, 204, 186))])
        d = ImageDraw.Draw(im)
        for i in range(16): d.line([(0, 1040 + i * 60), (W, 1040 + i * 60)], fill=(200, 190, 172, 255), width=2)
        im.alpha_composite(radial(540, 760, 620, (255, 250, 235), 0.6))
        return im


S17 = [I("crown"), V(), I("jar"), V(cam="in2"), I("coins"), I("sun"), I("laugh"), I("crown"), I("coins"), I("dog"), [V(cam="out"), I("sun")]]


# ======================= V18 neon cafe, red flags =======================
class W18(World):
    accent = (255, 70, 170); light = (245, 225, 235); dark = (14, 6, 12); endbg = (8, 3, 7); tag = (200, 110, 150)
    motif = None

    def base(self):
        im = vgrad([(0, (12, 4, 10)), (1, (4, 2, 4))])
        d = ImageDraw.Draw(im)
        d.rectangle([140, 300, 940, 860], fill=(20, 10, 22, 255), outline=(40, 20, 40, 255), width=10)
        rng = random.Random(18)
        for _ in range(40):
            x, y = rng.uniform(160, 920), rng.uniform(520, 840); r = rng.uniform(4, 14)
            d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(rng.choice([(255, 80, 160), (255, 160, 60), (120, 100, 255)]), 90))
        for (x0, y0, x1, y1) in [(200, 380, 600, 400), (640, 380, 880, 400), (520, 420, 540, 560)]:
            gl = canvas(); ImageDraw.Draw(gl).rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(255, 70, 170, 255))
            im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(20))); im.alpha_composite(gl)
        d = ImageDraw.Draw(im)
        d.ellipse([240, 1060, 840, 1200], fill=(30, 16, 26, 255)); d.rectangle([520, 1130, 560, 1500], fill=(24, 12, 20, 255))
        return im

    LIGHTS = [(80, 250), (1000, 260), (60, 700), (1020, 640), (90, 1100), (990, 1080), (300, 160), (780, 170), (540, 980)]

    def hero(self, im, t, u, c):
        from engine import icon_image
        for x in (400, 680):
            im.alpha_composite(icon_image("cup", 240, c["T"] + x, 0, None, self.accent, self.light, self.dark), (x - 120, 920))
        on = c["item"] if c["sent"] < 12 else 9
        for j, (x, y) in enumerate(self.LIGHTS):
            if j < on:
                fl = 0.75 + 0.25 * math.sin(c["T"] * 7 + j)
                im.alpha_composite(radial(x, y, 160, (255, 30, 40), 0.55 * fl))
                ImageDraw.Draw(im).ellipse([x - 16, y - 16, x + 16, y + 16], fill=(255, 80, 80, 255))
            else:
                ImageDraw.Draw(im).ellipse([x - 14, y - 14, x + 14, y + 14], fill=(50, 14, 18, 255))

    def close(self, t, u, c):
        im = super().close(t, u, c)
        on = c["item"]
        for j, (x, y) in enumerate(self.LIGHTS[:on]):
            im.alpha_composite(radial(x, y, 120, (255, 30, 40), 0.35))
        return im


S18 = [V(), I("ear"), V(cam="in2"), I("bubbles"), I("bubble"), I("mask"), I("lock", open=1), I("laugh"), I("megaphone"), I("heart"),
       I("snowflake"), I("scroll"), I("flag"), V(cam="out"), [I("cup"), V(cam="in2")]]


# ======================= V19 autumn road and the train =======================
class W19(World):
    accent = (240, 125, 55); light = (240, 225, 210); dark = (26, 14, 22); endbg = (14, 8, 14); tag = (190, 130, 100)
    motif = "leaves"; motif_color = (220, 110, 40)

    def base(self):
        im = vgrad([(0, (40, 26, 70)), (0.45, (150, 80, 110)), (0.55, (240, 150, 90)), (0.56, (40, 22, 26)), (1, (22, 12, 14))])
        d = ImageDraw.Draw(im); rng = random.Random(19)
        for _ in range(26):
            x = rng.uniform(-60, W + 60); y = rng.uniform(860, 1100); r = rng.uniform(80, 170)
            d.ellipse([x - r, y - r * 1.4, x + r, y + r * 0.4], fill=rgba(rng.choice([(150, 60, 30), (120, 45, 30), (180, 90, 40), (90, 35, 30)])))
            d.rectangle([x - 8, y, x + 8, y + 240], fill=(30, 16, 16, 255))
        d.polygon([(470, H), (610, H), (560, 1300), (520, 1300)], fill=(60, 44, 40, 255))
        d.polygon([(520, 1300), (560, 1300), (330, 1080), (300, 1080)], fill=(60, 44, 40, 255))
        d.polygon([(520, 1300), (560, 1300), (790, 1080), (760, 1080)], fill=(80, 56, 46, 255))
        return im

    def station(self, t, u, c):
        def mk():
            im = vgrad([(0, (50, 30, 80)), (0.5, (220, 120, 90)), (0.58, (255, 210, 150)), (0.59, (30, 20, 26)), (1, (16, 10, 14))])
            d = ImageDraw.Draw(im)
            d.rectangle([0, 1120, 460, 1180], fill=(40, 28, 30, 255)); d.rectangle([40, 860, 300, 1120], fill=(34, 22, 26, 255))
            d.polygon([(20, 860), (320, 860), (170, 760)], fill=(28, 18, 22, 255)); d.rectangle([120, 940, 200, 1020], fill=(255, 200, 120, 255))
            for o in (-30, 30): d.line([(540 + o * 6, H), (560 + o * 0.3, 1130)], fill=(70, 60, 60, 255), width=6)
            return im
        im = cached("st19", mk).copy()
        x = lerp(620, 900, ease(u)); s = lerp(1.0, 0.55, ease(u))
        def f(d, k):
            for j in range(3):
                xx = x - j * 210 * s; ww = 200 * s
                d.rounded_rectangle([(xx - ww) * k, (1130 - 160 * s) * k, xx * k, 1130 * k], radius=20 * s * k, fill=(24, 18, 22, 255))
                for wi in range(3): d.rectangle([(xx - ww + 20 * s + wi * 60 * s) * k, (1130 - 130 * s) * k, (xx - ww + 60 * s + wi * 60 * s) * k, (1130 - 90 * s) * k], fill=(255, 200, 120, 255))
        im.alpha_composite(aa((W, H), f))
        return im


S19 = [V(), I("leaf"), V(cam="in2"), I("box"), I("compass"), I("leaf"), I("mirror"), I("sprout"), I("scale"), V(cam="panl"),
       I("fork"), [V("station"), I("train")]]


# ======================= V20 snowy night street =======================
class W20(World):
    accent = (150, 210, 255); light = (235, 242, 250); dark = (10, 16, 26); endbg = (5, 8, 14); tag = (140, 165, 190)
    motif = "snow"; motif_color = (235, 240, 250)

    def base(self):
        im = vgrad([(0, (6, 10, 22)), (0.55, (20, 32, 52)), (0.56, (150, 170, 190)), (1, (80, 96, 116))])
        d = ImageDraw.Draw(im); rng = random.Random(20)
        x = -30
        while x < W:
            w = rng.randint(140, 240); h = rng.randint(380, 760)
            d.rectangle([x, 1060 - h, x + w, 1060], fill=(10, 14, 26, 255))
            d.polygon([(x, 1060 - h), (x + w, 1060 - h), (x + w - 10, 1060 - h - 14), (x + 10, 1060 - h - 14)], fill=(200, 210, 225, 255))
            windows(d, x, 1060 - h, x + w, 1050, rng, 3, h // 90, [(255, 200, 130, 140)], 0.12)
            x += w + 10
        lay = canvas(); dd = ImageDraw.Draw(lay)
        dd.rectangle([700, 560, 716, 1220], fill=(16, 18, 24, 255)); dd.line([(708, 570), (640, 540)], fill=(16, 18, 24, 255), width=10)
        dd.polygon([(590, 540), (680, 540), (670, 575), (600, 575)], fill=(16, 18, 24, 255))
        im.alpha_composite(poly_layer([(605, 575), (665, 575), (900, 1240), (380, 1240)], (255, 205, 140, 70), 30))
        im.alpha_composite(radial(635, 1220, 330, (255, 200, 130), 0.35))
        im.alpha_composite(lay)
        im.alpha_composite(radial(635, 575, 90, (255, 220, 160), 0.9))
        return im

    def hero(self, im, t, u, c):
        T = c["T"]
        im.alpha_composite(aa((W, H), lambda d, k: figure(d, k, 300, 1320, 380, (8, 10, 16, 255))))
        br = (T * 0.5) % 1
        im.alpha_composite(radial(320 + br * 40, 980 - br * 30, 40 + br * 50, (230, 235, 245), 0.35 * (1 - br)))


S20 = [V(), I("snowflake"), I("lamp"), V(cam="in2"), I("bolt"), I("fire"), I("gavel"), I("scroll"), I("mask"), I("crown"),
       I("lock"), I("ear"), I("scissors"), V(cam="out"), [V(cam="in2"), I("lamp")]]


WORLDS = {2: (W2, S2), 3: (W3, S3), 4: (W4, S4), 5: (W5, S5), 6: (W6, S6), 7: (W7, S7), 8: (W8, S8), 9: (W9, S9), 10: (W10, S10),
          11: (W11, S11), 12: (W12, S12), 13: (W13, S13), 14: (W14, S14), 15: (W15, S15), 16: (W16, S16), 17: (W17, S17),
          18: (W18, S18), 19: (W19, S19), 20: (W20, S20)}
