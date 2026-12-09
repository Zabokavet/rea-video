"""Minimal stick-figure animation engine (PIL + ffmpeg).

Every panel is drawn in a virtual 1000x800 space; the layout code scales and
places panels for 9:16 (stacked) or 16:9 (side by side).
"""
import math
import random
from contextlib import contextmanager
from functools import lru_cache

from PIL import ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

BLACK = (0, 0, 0)
WHITE = (240, 240, 240)
GOLD = (245, 197, 66)
GOLDD = (176, 128, 24)
ORANGE = (255, 138, 31)
GREEN = (61, 220, 132)
YELLOW = (255, 214, 10)
RED = (255, 77, 77)
BLUE = (90, 170, 255)
DBLUE = (20, 45, 80)
GRAY = (120, 120, 120)
DGRAY = (55, 55, 55)
LGRAY = (185, 185, 185)
BROWN = (150, 100, 60)
TAN = (222, 190, 110)
PINK = (240, 150, 180)
LEAF = (50, 165, 80)
LEAF2 = (80, 200, 105)
METAL = (150, 162, 175)
BRICK = (178, 82, 58)

GROUND = 700


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def seg(t, a, b):
    if b <= a:
        return 1.0 if t >= a else 0.0
    return clamp((t - a) / (b - a))


def ease(p):
    p = clamp(p)
    return p * p * (3 - 2 * p)


def lerp(a, b, p):
    return a + (b - a) * p


def lerp2(p0, p1, p):
    return (lerp(p0[0], p1[0], p), lerp(p0[1], p1[1], p))


@lru_cache(maxsize=256)
def font(px):
    return ImageFont.truetype(FONT_BOLD, max(6, int(px)))


class V:
    """Virtual-coordinate drawing surface."""

    def __init__(self, draw, ox, oy, s):
        self.d = draw
        self.ox, self.oy, self.s = ox, oy, s
        self.a = 1.0

    def c(self, col):
        if col is None:
            return None
        if self.a >= 0.999:
            return col
        return tuple(int(x * self.a) for x in col)

    @contextmanager
    def fade(self, a):
        old = self.a
        self.a = old * clamp(a)
        try:
            yield
        finally:
            self.a = old

    def P(self, x, y):
        return (self.ox + x * self.s, self.oy + y * self.s)

    def W(self, w):
        return max(1, int(round(w * self.s)))

    # primitives -----------------------------------------------------------
    def line(self, pts, col, w=6, cap=True):
        if self.a <= 0.01:
            return
        P = [self.P(*p) for p in pts]
        ww = self.W(w)
        self.d.line(P, fill=self.c(col), width=ww, joint="curve")
        if cap and ww > 3:
            r = ww / 2.0
            for (x, y) in (P[0], P[-1]):
                self.d.ellipse((x - r, y - r, x + r, y + r), fill=self.c(col))

    def circle(self, x, y, r, fill=None, outline=None, w=3):
        self.ellipse(x, y, r, r, fill, outline, w)

    def ellipse(self, x, y, rx, ry, fill=None, outline=None, w=3):
        if self.a <= 0.01:
            return
        X, Y = self.P(x, y)
        RX, RY = abs(rx * self.s), abs(ry * self.s)
        self.d.ellipse((X - RX, Y - RY, X + RX, Y + RY), fill=self.c(fill),
                       outline=self.c(outline), width=self.W(w) if outline else 0)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, w=3, r=0):
        if self.a <= 0.01:
            return
        a, b = self.P(x0, y0), self.P(x1, y1)
        box = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        if box[2] - box[0] < 1 or box[3] - box[1] < 1:
            return
        kw = dict(fill=self.c(fill), outline=self.c(outline), width=self.W(w) if outline else 0)
        if r > 0:
            rr = min(r * self.s, (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
            self.d.rounded_rectangle(box, radius=rr, **kw)
        else:
            self.d.rectangle(box, **kw)

    def poly(self, pts, fill=None, outline=None, w=3):
        if self.a <= 0.01 or len(pts) < 3:
            return
        self.d.polygon([self.P(*p) for p in pts], fill=self.c(fill),
                       outline=self.c(outline), width=self.W(w) if outline else 0)

    def arc(self, x, y, r, a0, a1, col, w=4, ry=None):
        if self.a <= 0.01:
            return
        X, Y = self.P(x, y)
        R = r * self.s
        RY = (ry if ry is not None else r) * self.s
        self.d.arc((X - R, Y - RY, X + R, Y + RY), a0, a1, fill=self.c(col), width=self.W(w))

    def pieslice(self, x, y, r, a0, a1, fill, ry=None):
        if self.a <= 0.01:
            return
        X, Y = self.P(x, y)
        R = r * self.s
        RY = (ry if ry is not None else r) * self.s
        self.d.pieslice((X - R, Y - RY, X + R, Y + RY), a0, a1, fill=self.c(fill))

    def text(self, x, y, s, size=36, col=WHITE, anchor="mm", stroke=True, maxw=None):
        if self.a <= 0.01 or not s:
            return
        px = size * self.s
        if maxw:
            while font(px).getlength(s) > maxw * self.s and px > 8:
                px *= 0.93
        f = font(px)
        sw = max(2, int(px * 0.09)) if stroke else 0
        self.d.text(self.P(x, y), s, font=f, fill=self.c(col), anchor=anchor,
                    stroke_width=sw, stroke_fill=(0, 0, 0))


def dirv(a, facing=1):
    r = math.radians(a)
    return (math.sin(r) * facing, math.cos(r))


def add(p, d, k=1.0):
    return (p[0] + d[0] * k, p[1] + d[1] * k)


# ---------------------------------------------------------------------------
# Stick figure
# ---------------------------------------------------------------------------

def figure(v, x, y, scarf=ORANGE, t=0.0, facing=1, walk=None, lean=0, arms=None,
           legs=None, mood="smile", hat=None, sweat=False, k=1.0, old=False,
           hip=None, wet=False, col=WHITE, tired=0.0):
    th, sh, ua, fa = 34 * k, 34 * k, 30 * k, 28 * k
    torso, head = 72 * k, 20 * k
    lw = 7 * k
    if legs is None:
        if walk is not None:
            s = math.sin(walk)
            legs = (26 * s, 26 * s - 22 * (0.5 + 0.5 * math.cos(walk)),
                    -26 * s, -26 * s - 22 * (0.5 - 0.5 * math.cos(walk)))
        else:
            legs = (9, 9, -9, -9)
    if arms is None:
        if walk is not None:
            s = math.sin(walk)
            arms = (-24 * s, -24 * s + 25, 24 * s, 24 * s + 25)
        else:
            arms = (18, 28, -18, -8)
    if old and walk is not None:
        lean += 8

    def leg_ext(a1, a2):
        return th * math.cos(math.radians(a1)) + sh * math.cos(math.radians(a2))

    if hip is None:
        hy = y - max(leg_ext(legs[0], legs[1]), leg_ext(legs[2], legs[3]), 1)
        hp = (x, hy)
    else:
        hp = hip
    up = dirv(180 - lean, facing)
    neck = add(hp, up, torso)
    hc = add(neck, up, head + 3 * k)
    shp = add(hp, up, torso - 10 * k)

    # legs
    knees, feet = [], []
    for i in (0, 2):
        kn = add(hp, dirv(legs[i], facing), th)
        ft = add(kn, dirv(legs[i + 1], facing), sh)
        v.line([hp, kn, ft], col, lw)
        knees.append(kn)
        feet.append(ft)
    # vest under arms
    if hat == "vest":
        p1 = add(shp, (-12 * k, 0))
        p2 = add(shp, (12 * k, 0))
        p3 = add(hp, (12 * k, -4 * k))
        p4 = add(hp, (-12 * k, -4 * k))
        v.poly([p1, p2, p3, p4], fill=(200, 230, 50))
    v.line([hp, neck], col, lw)
    hands = []
    for i in (0, 2):
        el = add(shp, dirv(arms[i], facing), ua)
        hd = add(el, dirv(arms[i + 1], facing), fa)
        v.line([shp, el, hd], col, lw)
        hands.append(hd)
    # scarf
    if scarf is not None:
        wob = math.sin(t * 7.0)
        n0 = add(neck, (0, 4 * k))
        v.line([add(n0, (-11 * k, 0)), add(n0, (11 * k, 0))], scarf, 10 * k)
        tail = [add(n0, (-facing * 5 * k, 2 * k)),
                add(n0, (-facing * 20 * k, 16 * k + 3 * k * wob)),
                add(n0, (-facing * 32 * k, 12 * k + 6 * k * math.sin(t * 7 + 1.3)))]
        v.line(tail, scarf, 8 * k)
    # head
    v.circle(hc[0], hc[1], head, fill=BLACK, outline=col, w=lw * 0.9)
    fx = facing * 4 * k
    if hat != "sunglasses":
        v.circle(hc[0] + fx - 6 * k, hc[1] - 3 * k, 2.6 * k, fill=col)
        v.circle(hc[0] + fx + 6 * k, hc[1] - 3 * k, 2.6 * k, fill=col)
    mx, my = hc[0] + fx, hc[1] + 6 * k
    if mood == "smile":
        v.arc(mx, my - 3 * k, 8 * k, 20, 160, col, 3.2 * k)
    elif mood == "sad":
        v.arc(mx, my + 7 * k, 7 * k, 205, 335, col, 3.2 * k)
    elif mood == "open":
        v.circle(mx, my + 2 * k, 4 * k, outline=col, w=2.5 * k)
    else:
        v.line([(mx - 6 * k, my + 2 * k), (mx + 6 * k, my + 2 * k)], col, 3 * k)
    if old:
        v.arc(hc[0], hc[1], head + 2 * k, 190, 350, LGRAY, 6 * k)
    if hat == "straw":
        v.ellipse(hc[0], hc[1] - 15 * k, 16 * k, 11 * k, fill=TAN)
        v.line([(hc[0] - 34 * k, hc[1] - 12 * k), (hc[0] + 34 * k, hc[1] - 12 * k)], TAN, 6 * k)
    elif hat == "sunglasses":
        v.rect(hc[0] + fx - 15 * k, hc[1] - 8 * k, hc[0] + fx + 15 * k, hc[1] + 1 * k,
               fill=(25, 25, 25), outline=col, w=2 * k, r=3 * k)
    elif hat == "helmet":
        v.pieslice(hc[0], hc[1] - 4 * k, 23 * k, 180, 360, YELLOW)
        v.line([(hc[0] - 27 * k, hc[1] - 4 * k), (hc[0] + 27 * k, hc[1] - 4 * k)], YELLOW, 5 * k)
    if sweat or tired > 0.3:
        for i in range(2):
            ph = (t * 1.3 + i * 0.5) % 1.0
            sx = hc[0] - facing * (24 + 8 * i) * k
            sy = hc[1] - 10 * k + ph * 30 * k
            with v.fade(1 - ph):
                drop(v, sx, sy, 5 * k)
    if wet:
        for i in range(5):
            ph = (t * 1.8 + i * 0.27) % 1.0
            bx = hc[0] + (-22 + i * 11) * k
            by = hc[1] + 10 * k + ph * 120 * k
            with v.fade(1 - ph):
                v.line([(bx, by), (bx, by + 9 * k)], BLUE, 3 * k)
    return dict(hands=hands, head=hc, neck=neck, hip=hp, shoulder=shp, feet=feet)


def drop(v, x, y, r, col=BLUE):
    v.circle(x, y, r, fill=col)
    v.poly([(x - r * 0.9, y - r * 0.3), (x + r * 0.9, y - r * 0.3), (x, y - r * 2.3)], fill=col)


# ---------------------------------------------------------------------------
# Props
# ---------------------------------------------------------------------------

def coin(v, x, y, r=11):
    v.circle(x, y, r, fill=GOLD, outline=GOLDD, w=max(1.5, r * 0.2))
    v.circle(x, y, r * 0.5, outline=GOLDD, w=max(1, r * 0.12))


def pile_positions(cx, yb, n, r=11):
    pos = []
    if n <= 0:
        return pos
    base = max(1, int(math.ceil((math.sqrt(8 * n + 1) - 1) / 2)))
    row = 0
    left = n
    while left > 0 and base - row > 0:
        cnt = min(base - row, left)
        for j in range(cnt):
            pos.append((cx + (j - (cnt - 1) / 2) * r * 1.9, yb - r - row * r * 1.55))
        left -= cnt
        row += 1
    return pos


def coin_pile(v, cx, yb, n, r=11):
    for (x, y) in pile_positions(cx, yb, int(n), r):
        coin(v, x, y, r)


def fly(v, p, a, b, h=80, r=11):
    if p <= 0 or p >= 1:
        return
    x = lerp(a[0], b[0], p)
    y = lerp(a[1], b[1], p) - h * 4 * p * (1 - p)
    coin(v, x, y, r)


def float_text(v, x, y, s, t, t0, dur=1.6, col=YELLOW, size=34):
    if t0 <= t <= t0 + dur:
        p = (t - t0) / dur
        with v.fade(1 - p * p):
            v.text(x, y - 70 * p, s, size, col)


def pop(t, t0, d=0.35):
    """Scale-in factor for appearing items."""
    if t < t0:
        return 0.0
    p = seg(t, t0, t0 + d)
    return 0.6 + 0.4 * p + 0.25 * math.sin(p * math.pi) if p < 1 else 1.0


def ellipse_fill(v, cx, cy, rx, ry, p, col):
    if p <= 0:
        return
    yl = cy + ry - 2 * ry * clamp(p)
    pts = []
    for i in range(73):
        th = math.radians(-90 + i * 5)
        px, py = cx + rx * math.cos(th), cy + ry * math.sin(th)
        if py >= yl - 0.01:
            pts.append((px, py))
    if len(pts) >= 3:
        v.poly(pts, fill=col)


def jar(v, cx, yb, w, h, p, label=None, labsize=26, lock=False, glass=(150, 190, 220)):
    x0, x1 = cx - w / 2, cx + w / 2
    pp = clamp(p)
    if pp > 0:
        top = yb - 6 - (h - 14) * pp
        v.rect(x0 + 6, top, x1 - 6, yb - 6, fill=GOLD)
        n = max(1, int((w - 12) / 20))
        for i in range(n):
            coin(v, x0 + 16 + i * (w - 32) / max(1, n - 1), top, 9)
    if p > 1:
        coin_pile(v, cx, yb - h + 4, int((p - 1) * 20), 9)
    v.rect(x0, yb - h, x1, yb, outline=glass, w=5, r=12)
    v.rect(x0 + 8, yb - h - 14, x1 - 8, yb - h + 2, fill=GRAY, r=4)
    if lock:
        lx, ly = cx, yb - h / 2
        v.arc(lx, ly - 10, 12, 180, 360, LGRAY, 5)
        v.rect(lx - 16, ly - 10, lx + 16, ly + 14, fill=LGRAY, r=3)
    if label:
        v.text(cx, yb + 26, label, labsize, WHITE, maxw=max(w + 70, 150))


def bucket(v, cx, yb, w, h, p, overflow=0, label=None):
    tw, bw = w, w * 0.76
    pp = clamp(p)
    if pp > 0:
        lh = (h - 8) * pp
        wl = lerp(bw, tw, lh / h)
        v.poly([(cx - bw / 2 + 4, yb - 4), (cx + bw / 2 - 4, yb - 4),
                (cx + wl / 2 - 4, yb - 4 - lh), (cx - wl / 2 + 4, yb - 4 - lh)], fill=GOLD)
        for i in range(4):
            coin(v, cx - wl / 2 + 14 + i * (wl - 28) / 3, yb - 4 - lh, 8)
    if overflow > 0:
        coin_pile(v, cx, yb - h + 6, int(overflow * 10), 9)
        for i in range(int(overflow * 4)):
            coin(v, cx - tw / 2 - 12 - i * 16, yb - 9, 9)
            coin(v, cx + tw / 2 + 12 + i * 16, yb - 9, 9)
    v.poly([(cx - tw / 2, yb - h), (cx + tw / 2, yb - h), (cx + bw / 2, yb), (cx - bw / 2, yb)],
           outline=METAL, w=5)
    v.arc(cx, yb - h, tw / 2 - 4, 200, 340, METAL, 3)
    if label:
        v.text(cx, yb + 26, label, 24, WHITE)


def sack(v, x, y, s=1.0, col=BROWN, sign=True):
    v.ellipse(x, y, 30 * s, 32 * s, fill=col)
    v.poly([(x - 12 * s, y - 28 * s), (x + 12 * s, y - 28 * s), (x + 6 * s, y - 40 * s),
            (x - 6 * s, y - 40 * s)], fill=col)
    v.line([(x - 12 * s, y - 30 * s), (x + 12 * s, y - 30 * s)], TAN, 4 * s)
    if sign:
        v.text(x, y + 3 * s, "$", 34 * s, GOLD, stroke=False)


def piggy(v, cx, yb, size, p, label=None):
    ry = size * 0.72
    cy = yb - ry - size * 0.22
    for dx in (-0.55, -0.25, 0.25, 0.55):
        v.rect(cx + dx * size - 7, cy + ry * 0.6, cx + dx * size + 7, yb, fill=PINK)
    v.ellipse(cx, cy, size, ry, fill=(70, 30, 45))
    ellipse_fill(v, cx, cy, size - 5, ry - 5, p, GOLD)
    v.ellipse(cx, cy, size, ry, outline=PINK, w=7)
    v.ellipse(cx + size * 0.98, cy, size * 0.16, size * 0.2, fill=PINK)
    v.poly([(cx + size * 0.45, cy - ry * 0.8), (cx + size * 0.7, cy - ry * 1.25),
            (cx + size * 0.72, cy - ry * 0.65)], fill=PINK)
    v.circle(cx + size * 0.62, cy - ry * 0.3, 4, fill=BLACK)
    v.line([(cx - size * 0.2, cy - ry + 3), (cx + size * 0.12, cy - ry + 3)], BLACK, 5)
    v.arc(cx - size - 10, cy - 8, 12, 90, 300, PINK, 4)
    if label:
        v.text(cx, yb + 26, label, 26, WHITE)


def tree(v, cx, yb, g, coins=0, seed=1, t=0.0):
    g = clamp(g)
    if g < 0.12:
        h = 18 + 140 * g
        v.line([(cx, yb), (cx, yb - h)], LEAF2, 5)
        v.ellipse(cx - 12, yb - h + 4, 12, 6, fill=LEAF2)
        v.ellipse(cx + 12, yb - h + 2, 12, 6, fill=LEAF2)
        return (cx, yb - h, 10)
    th = 40 + 200 * g
    tw = 8 + 24 * g
    v.poly([(cx - tw, yb), (cx + tw, yb), (cx + tw * 0.5, yb - th), (cx - tw * 0.5, yb - th)], fill=BROWN)
    R = 30 + 120 * g
    ccy = yb - th - R * 0.5
    sway = math.sin(t * 1.2) * 3
    for (dx, dy, rr, col) in ((-0.55, 0.15, 0.7, LEAF), (0.55, 0.15, 0.7, LEAF),
                              (0, -0.35, 0.8, LEAF), (0, 0.1, 0.85, LEAF2)):
        v.circle(cx + dx * R + sway, ccy + dy * R, rr * R, fill=col)
    rnd = random.Random(seed)
    for i in range(int(coins)):
        a = rnd.random() * math.tau
        d = math.sqrt(rnd.random()) * R * 0.85
        coin(v, cx + math.cos(a) * d + sway, ccy + math.sin(a) * d * 0.8, 8 + 4 * g)
    return (cx, ccy, R)


def soil(v, cx, yb, w=140):
    v.ellipse(cx, yb, w / 2, 14, fill=(90, 60, 35))


def house(v, cx, yb, p, w=280, h=190, door=True):
    rows = 8
    bh = h / rows
    built = p * rows
    v.rect(cx - w / 2 - 10, yb - 8, cx + w / 2 + 10, yb, fill=GRAY)
    for r in range(rows):
        frac = clamp(built - r)
        if frac <= 0:
            break
        y1 = yb - 8 - r * bh
        n = 6
        bw = w / n
        off = (bw / 2) if r % 2 else 0
        cnt = int(math.ceil(frac * n))
        for i in range(cnt):
            x0 = cx - w / 2 + i * bw + off
            x1 = min(x0 + bw, cx + w / 2)
            x0 = max(x0, cx - w / 2)
            v.rect(x0 + 1.5, y1 - bh + 1.5, x1 - 1.5, y1 - 1.5, fill=BRICK)
    rp = seg(p, 0.88, 1.0)
    if rp > 0:
        top = yb - 8 - h
        with v.fade(rp):
            v.poly([(cx - w / 2 - 25, top), (cx + w / 2 + 25, top), (cx, top - 110 * rp)], fill=(120, 40, 40))
            if door and rp >= 1:
                v.rect(cx - 25, yb - 8 - 80, cx + 25, yb - 8, fill=(100, 65, 35))
                v.rect(cx + 70, yb - 8 - 140, cx + 115, yb - 8 - 100, fill=(250, 220, 120))


def house_icon(v, cx, yb, s=1.0, col=(120, 40, 40)):
    v.rect(cx - 50 * s, yb - 70 * s, cx + 50 * s, yb, fill=BRICK)
    v.poly([(cx - 62 * s, yb - 70 * s), (cx + 62 * s, yb - 70 * s), (cx, yb - 120 * s)], fill=col)
    v.rect(cx - 12 * s, yb - 40 * s, cx + 12 * s, yb, fill=(100, 65, 35))


def sun(v, x, y, r, t=0.0):
    for i in range(10):
        a = i * math.tau / 10 + t * 0.3
        v.line([(x + math.cos(a) * r * 1.3, y + math.sin(a) * r * 1.3),
                (x + math.cos(a) * r * 1.7, y + math.sin(a) * r * 1.7)], YELLOW, 5)
    v.circle(x, y, r, fill=YELLOW)


def cloud(v, x, y, s=1.0, col=(70, 70, 80)):
    for dx, dy, r in ((-45, 8, 32), (0, -12, 42), (48, 6, 34), (20, 16, 30), (-20, 18, 30)):
        v.circle(x + dx * s, y + dy * s, r * s, fill=col)


def umbrella(v, x, y, openp=1.0, col=GREEN, label=None):
    if openp > 0.05:
        r = 85 * openp
        v.pieslice(x, y, r, 180, 360, col, ry=55 * openp)
        for i in range(4):
            sx = x - r + (i + 0.5) * r / 2
            v.pieslice(sx, y, r / 4, 0, 180, BLACK, ry=10 * openp)
    else:
        v.poly([(x - 10, y + 10), (x + 10, y + 10), (x, y - 50)], fill=col)
    v.line([(x, y - 58 * max(openp, 0.3)), (x, y + 95)], LGRAY, 4)
    v.arc(x - 10, y + 95, 10, 0, 180, LGRAY, 4)
    if label and openp > 0.5:
        v.text(x, y - 22 * openp, label, 22, WHITE, maxw=150 * openp)


def bill(v, x, y, label, col=RED, size=24, rot=0):
    w = font(size).getlength(label) + 30
    v.rect(x - w / 2, y - size * 0.9, x + w / 2, y + size * 0.9, fill=(60, 8, 8), outline=col, w=3, r=6)
    v.text(x, y, label, size, WHITE, stroke=False)


def clock(v, x, y, r, t, running=True, t_stop=None, speed=1.0):
    tt = t if (running or t_stop is None) else t_stop
    v.circle(x, y, r, fill=(20, 20, 25), outline=WHITE, w=6)
    for i in range(12):
        a = i * math.tau / 12
        v.line([(x + math.cos(a) * r * 0.82, y + math.sin(a) * r * 0.82),
                (x + math.cos(a) * r * 0.93, y + math.sin(a) * r * 0.93)], LGRAY, 3, cap=False)
    am = tt * speed * 2.0 - math.pi / 2
    ah = tt * speed * 2.0 / 12 - math.pi / 2
    v.line([(x, y), (x + math.cos(ah) * r * 0.5, y + math.sin(ah) * r * 0.5)], WHITE, 7)
    v.line([(x, y), (x + math.cos(am) * r * 0.78, y + math.sin(am) * r * 0.78)], YELLOW, 5)
    v.circle(x, y, 6, fill=WHITE)


def car(v, x, yb, col=(70, 130, 220), s=1.0, wheel=0.0, shine=0.0, smoke=0.0, hood=False, t=0.0, dull=0.0):
    c = tuple(int(lerp(ch, 110, dull)) for ch in col)
    v.rect(x - 95 * s, yb - 62 * s, x + 95 * s, yb - 22 * s, fill=c, r=14 * s)
    v.poly([(x - 55 * s, yb - 60 * s), (x + 40 * s, yb - 60 * s), (x + 20 * s, yb - 98 * s),
            (x - 40 * s, yb - 98 * s)], fill=c)
    v.poly([(x - 45 * s, yb - 63 * s), (x - 8 * s, yb - 63 * s), (x - 8 * s, yb - 92 * s),
            (x - 34 * s, yb - 92 * s)], fill=(170, 210, 235))
    v.poly([(x + 2 * s, yb - 63 * s), (x + 33 * s, yb - 63 * s), (x + 16 * s, yb - 92 * s),
            (x + 2 * s, yb - 92 * s)], fill=(170, 210, 235))
    if hood:
        v.line([(x + 50 * s, yb - 62 * s), (x + 95 * s, yb - 105 * s)], c, 8 * s)
    for wx in (-55, 55):
        v.circle(x + wx * s, yb - 20 * s, 20 * s, fill=(30, 30, 30), outline=LGRAY, w=4 * s)
        for k in range(3):
            a = wheel + k * math.tau / 3
            v.line([(x + wx * s, yb - 20 * s),
                    (x + wx * s + math.cos(a) * 14 * s, yb - 20 * s + math.sin(a) * 14 * s)], LGRAY, 3 * s)
    for i in range(int(shine * 4)):
        sx = x + (-70 + i * 45) * s
        sy = yb - (75 + 30 * ((i * 37) % 3)) * s
        tw = 0.6 + 0.4 * math.sin(t * 6 + i)
        sparkle(v, sx, sy, 10 * s * tw)
    if smoke > 0:
        for i in range(5):
            ph = (t * 0.6 + i * 0.2) % 1.0
            with v.fade(smoke * (1 - ph)):
                v.circle(x + 70 * s + ph * 30 * s, yb - 80 * s - ph * 110 * s, (10 + ph * 22) * s, fill=(110, 110, 110))


def sparkle(v, x, y, r, col=WHITE):
    v.poly([(x - r, y), (x, y - r * 0.25), (x + r, y), (x, y + r * 0.25)], fill=col)
    v.poly([(x, y - r), (x + r * 0.25, y), (x, y + r), (x - r * 0.25, y)], fill=col)


def bank(v, cx, yb, w=280, h=240, cut=False):
    v.rect(cx - w / 2 - 15, yb - 18, cx + w / 2 + 15, yb, fill=LGRAY)
    v.rect(cx - w / 2, yb - 34, cx + w / 2, yb - 18, fill=LGRAY)
    top = yb - h
    if cut:
        v.rect(cx - w / 2, top + 50, cx + w / 2, yb - 34, fill=(25, 25, 32))
        for i in (0, 1):
            x = cx - w / 2 + 8 + i * (w - 16)
            v.rect(x - 8, top + 50, x + 8, yb - 34, fill=LGRAY)
    else:
        for i in range(4):
            x = cx - w / 2 + 25 + i * (w - 50) / 3
            v.rect(x - 11, top + 50, x + 11, yb - 34, fill=LGRAY)
    v.rect(cx - w / 2 - 10, top + 38, cx + w / 2 + 10, top + 52, fill=LGRAY)
    v.poly([(cx - w / 2 - 18, top + 40), (cx + w / 2 + 18, top + 40), (cx, top - 30)], fill=LGRAY)
    v.text(cx, top + 18, "BANK", 30, (30, 30, 30), stroke=False)


def faucet(v, x, y, label=None, on=1.0, broken=False, labsize=24):
    col = METAL
    v.rect(x - 110, y - 14, x + 10, y + 14, fill=col)
    v.rect(x - 4, y - 14, x + 26, y + 40, fill=col, r=6)
    v.rect(x - 2, y + 36, x + 24, y + 46, fill=LGRAY)
    hx, hy = x - 40, y - 30
    v.line([(hx, y - 14), (hx, hy)], col, 7)
    a = on * math.pi / 2
    v.line([(hx - math.cos(a) * 26, hy - math.sin(a) * 6), (hx + math.cos(a) * 26, hy + math.sin(a) * 6)],
           RED if on > 0.5 else LGRAY, 8)
    if broken:
        v.line([(x - 70, y - 16), (x - 58, y), (x - 72, y + 6), (x - 60, y + 18)], RED, 4)
        v.line([(x + 4, y + 14), (x + 18, y + 24), (x + 8, y + 30)], RED, 4)
    if label:
        v.text(x - 45, y - 62, label, labsize, WHITE)
    return (x + 11, y + 50)


def phone(v, x, y, w=60, h=105, screen=(40, 80, 140)):
    v.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, fill=(25, 25, 25), outline=LGRAY, w=4, r=10)
    v.rect(x - w / 2 + 7, y - h / 2 + 12, x + w / 2 - 7, y + h / 2 - 12, fill=screen, r=3)


def tv(v, x, yb, w=170, h=110, on=True):
    v.line([(x, yb - 10), (x, yb - 30)], LGRAY, 6)
    v.line([(x - 40, yb - 6), (x + 40, yb - 6)], LGRAY, 6)
    v.rect(x - w / 2, yb - 30 - h, x + w / 2, yb - 30, fill=(20, 20, 20), outline=LGRAY, w=6, r=6)
    if on:
        v.rect(x - w / 2 + 10, yb - 20 - h, x + w / 2 - 10, yb - 40, fill=(50, 120, 200))
        v.poly([(x - 20, yb - 60), (x + 30, yb - 85 - h * 0.3), (x + 60, yb - 60)], fill=(80, 190, 120))


def boat(v, x, yb, s=1.0):
    v.poly([(x - 80 * s, yb - 30 * s), (x + 80 * s, yb - 30 * s), (x + 55 * s, yb), (x - 55 * s, yb)], fill=WHITE)
    v.line([(x, yb - 30 * s), (x, yb - 130 * s)], LGRAY, 5 * s)
    v.poly([(x + 4 * s, yb - 125 * s), (x + 4 * s, yb - 38 * s), (x + 70 * s, yb - 38 * s)], fill=(90, 170, 255))
    for i in range(3):
        v.arc(x - 90 * s + i * 60 * s, yb + 6 * s, 30 * s, 200, 340, BLUE, 4 * s)


def plane(v, x, y, s=1.0, col=WHITE):
    v.ellipse(x, y, 80 * s, 16 * s, fill=col)
    v.poly([(x - 10 * s, y), (x + 20 * s, y), (x - 25 * s, y + 55 * s), (x - 45 * s, y + 55 * s)], fill=LGRAY)
    v.poly([(x - 10 * s, y), (x + 20 * s, y), (x - 25 * s, y - 50 * s), (x - 45 * s, y - 50 * s)], fill=LGRAY)
    v.poly([(x - 75 * s, y), (x - 55 * s, y), (x - 80 * s, y - 35 * s), (x - 92 * s, y - 35 * s)], fill=LGRAY)


def sneaker(v, x, yb, s=1.0, col=RED):
    v.poly([(x - 45 * s, yb), (x + 50 * s, yb), (x + 50 * s, yb - 18 * s), (x + 10 * s, yb - 30 * s),
            (x - 20 * s, yb - 50 * s), (x - 45 * s, yb - 48 * s)], fill=col)
    v.rect(x - 47 * s, yb - 8 * s, x + 52 * s, yb, fill=WHITE)


def watch(v, x, y, s=1.0):
    v.rect(x - 14 * s, y - 50 * s, x + 14 * s, y + 50 * s, fill=(90, 60, 30), r=6 * s)
    v.circle(x, y, 28 * s, fill=GOLD, outline=GOLDD, w=4 * s)
    v.circle(x, y, 20 * s, fill=(30, 30, 30))
    v.line([(x, y), (x, y - 14 * s)], WHITE, 3 * s)
    v.line([(x, y), (x + 10 * s, y)], WHITE, 3 * s)


def motorcycle(v, x, yb, s=1.0, t=0.0):
    for wx in (-55, 55):
        v.circle(x + wx * s, yb - 25 * s, 25 * s, fill=(20, 20, 20), outline=LGRAY, w=5 * s)
    v.poly([(x - 45 * s, yb - 40 * s), (x + 30 * s, yb - 40 * s), (x + 45 * s, yb - 65 * s),
            (x - 20 * s, yb - 70 * s)], fill=RED)
    v.line([(x + 40 * s, yb - 60 * s), (x + 55 * s, yb - 25 * s)], LGRAY, 5 * s)
    v.line([(x + 40 * s, yb - 62 * s), (x + 50 * s, yb - 90 * s), (x + 30 * s, yb - 95 * s)], LGRAY, 5 * s)
    v.rect(x - 35 * s, yb - 82 * s, x + 5 * s, yb - 70 * s, fill=(40, 40, 40), r=4 * s)


def confetti(v, x, y, t, s=1.0, seed=3):
    rnd = random.Random(seed)
    cols = [YELLOW, RED, BLUE, GREEN, PINK, ORANGE]
    for i in range(22):
        ph = (t * 0.5 + rnd.random()) % 1.0
        cx = x + (rnd.random() - 0.5) * 220 * s + math.sin(t * 3 + i) * 8
        cy = y - 120 * s + ph * 200 * s
        c = cols[i % len(cols)]
        v.rect(cx - 5 * s, cy - 3 * s, cx + 5 * s, cy + 3 * s, fill=c)
    # balloons
    for i, c in enumerate((RED, BLUE, YELLOW)):
        bx = x - 60 * s + i * 60 * s
        by = y - 150 * s + math.sin(t * 2 + i) * 6
        v.line([(bx, by + 28 * s), (bx + 4 * s, by + 110 * s)], LGRAY, 2)
        v.ellipse(bx, by, 22 * s, 28 * s, fill=c)


def plate(v, x, yb, s=1.0):
    v.ellipse(x, yb - 8 * s, 60 * s, 14 * s, fill=WHITE)
    v.circle(x - 15 * s, yb - 22 * s, 14 * s, fill=(210, 120, 60))
    v.circle(x + 14 * s, yb - 20 * s, 12 * s, fill=LEAF2)
    v.line([(x + 70 * s, yb - 40 * s), (x + 70 * s, yb)], LGRAY, 4 * s)
    v.line([(x - 70 * s, yb - 40 * s), (x - 70 * s, yb)], LGRAY, 4 * s)


def shirt(v, x, y, s=1.0, col=(160, 90, 220)):
    v.poly([(x - 30 * s, y - 40 * s), (x - 60 * s, y - 20 * s), (x - 48 * s, y), (x - 30 * s, y - 10 * s),
            (x - 30 * s, y + 40 * s), (x + 30 * s, y + 40 * s), (x + 30 * s, y - 10 * s), (x + 48 * s, y),
            (x + 60 * s, y - 20 * s), (x + 30 * s, y - 40 * s), (x + 12 * s, y - 40 * s), (x, y - 30 * s),
            (x - 12 * s, y - 40 * s)], fill=col)


def book(v, x, y, s=1.0, col=(90, 150, 255)):
    v.poly([(x - 30 * s, y - 20 * s), (x, y - 12 * s), (x + 30 * s, y - 20 * s), (x + 30 * s, y + 16 * s),
            (x, y + 24 * s), (x - 30 * s, y + 16 * s)], fill=col)
    v.line([(x, y - 12 * s), (x, y + 24 * s)], WHITE, 2 * s)


def computer(v, x, yb, s=1.0, t=0.0):
    v.rect(x - 70 * s, yb - 150 * s, x + 70 * s, yb - 55 * s, fill=(20, 20, 20), outline=LGRAY, w=5 * s, r=6)
    for i in range(4):
        ln = 40 + 50 * ((math.sin(t * 2 + i * 1.7) + 1) / 2)
        v.line([(x - 55 * s, yb - (130 - i * 18) * s), (x + (-55 + ln) * s, yb - (130 - i * 18) * s)], GREEN, 4 * s)
    v.line([(x, yb - 55 * s), (x, yb - 25 * s)], LGRAY, 6 * s)
    v.rect(x - 75 * s, yb - 22 * s, x + 75 * s, yb - 8 * s, fill=LGRAY, r=3)


def calendar(v, x, y, label, s=1.0, flip=0.0):
    v.rect(x - 70 * s, y - 60 * s, x + 70 * s, y + 60 * s, fill=WHITE, r=6)
    v.rect(x - 70 * s, y - 60 * s, x + 70 * s, y - 30 * s, fill=RED, r=6)
    for i in range(3):
        v.line([(x - 40 * s + i * 40 * s, y - 70 * s), (x - 40 * s + i * 40 * s, y - 50 * s)], LGRAY, 5 * s)
    v.text(x, y + 15 * s, label, 30 * s, (20, 20, 20), stroke=False, maxw=130 * s)
    if flip > 0:
        h = 90 * s * (1 - flip)
        v.rect(x - 70 * s, y - 30 * s, x + 70 * s, y - 30 * s + h, fill=(225, 225, 225))


def cup(v, x, yb, s=1.0, t=0.0):
    v.poly([(x - 25 * s, yb - 60 * s), (x + 25 * s, yb - 60 * s), (x + 18 * s, yb), (x - 18 * s, yb)], fill=WHITE)
    v.rect(x - 27 * s, yb - 66 * s, x + 27 * s, yb - 58 * s, fill=BROWN)
    v.arc(x + 26 * s, yb - 35 * s, 12 * s, 270, 90, WHITE, 5 * s)
    for i in range(2):
        ph = (t + i * 0.5) % 1.0
        with v.fade(1 - ph):
            v.arc(x - 8 * s + i * 16 * s, yb - 85 * s - ph * 25 * s, 8 * s, 90, 270, LGRAY, 3 * s)


def key(v, x, y, s=1.0):
    v.circle(x, y, 14 * s, outline=YELLOW, w=6 * s)
    v.line([(x + 14 * s, y), (x + 55 * s, y)], YELLOW, 6 * s)
    v.line([(x + 42 * s, y), (x + 42 * s, y + 12 * s)], YELLOW, 5 * s)
    v.line([(x + 52 * s, y), (x + 52 * s, y + 10 * s)], YELLOW, 5 * s)


def chest(v, cx, yb, w=150, h=95, p=0.0, opened=0.0):
    if opened > 0.05:
        v.poly([(cx - w / 2, yb - h), (cx + w / 2, yb - h), (cx + w / 2 - 10, yb - h - 55 * opened),
                (cx - w / 2 + 10, yb - h - 55 * opened)], fill=(120, 75, 35), outline=GOLDD, w=3)
    v.rect(cx - w / 2, yb - h, cx + w / 2, yb, fill=(110, 70, 30), outline=GOLDD, w=4, r=6)
    if p > 0:
        n = int(clamp(p) * 18)
        coin_pile(v, cx, yb - h + 6, n, 10)
    if opened <= 0.05:
        v.rect(cx - w / 2, yb - h - 22, cx + w / 2, yb - h + 2, fill=(130, 85, 40), outline=GOLDD, w=4, r=8)
    v.rect(cx - 10, yb - h - 6, cx + 10, yb - h + 14, fill=GOLD)


def envelope(v, x, yb, w=150, h=95, p=0.0, label=None):
    v.rect(x - w / 2, yb - h, x + w / 2, yb, fill=(235, 225, 200), r=4)
    if p > 0:
        v.rect(x - w / 2 + 8, yb - 8 - (h - 30) * clamp(p), x + w / 2 - 8, yb - 8, fill=GOLD)
    v.line([(x - w / 2, yb - h), (x, yb - h * 0.45), (x + w / 2, yb - h)], (150, 140, 120), 4)
    if label:
        v.text(x, yb + 24, label, 24, WHITE)


def creditcard(v, x, y, s=1.0):
    v.rect(x - 45 * s, y - 28 * s, x + 45 * s, y + 28 * s, fill=(60, 90, 200), r=6 * s)
    v.rect(x - 32 * s, y - 12 * s, x - 12 * s, y + 4 * s, fill=GOLD, r=2)
    v.line([(x - 35 * s, y + 16 * s), (x + 30 * s, y + 16 * s)], WHITE, 3 * s)


def mouse(v, x, yb, t=0.0, facing=1):
    v.ellipse(x, yb - 14, 24, 14, fill=LGRAY)
    v.circle(x + facing * 22, yb - 18, 9, fill=LGRAY)
    v.circle(x + facing * 16, yb - 30, 7, fill=PINK)
    v.circle(x + facing * 27, yb - 20, 2.5, fill=BLACK)
    v.line([(x - facing * 22, yb - 12), (x - facing * 40, yb - 18 + 5 * math.sin(t * 8)),
            (x - facing * 52, yb - 10)], PINK, 3)


def basket(v, cx, yb, w=160, p=0.0):
    if p > 0:
        coin_pile(v, cx, yb - 30, int(p * 16), 10)
    v.poly([(cx - w / 2, yb - 50), (cx + w / 2, yb - 50), (cx + w / 2 - 20, yb), (cx - w / 2 + 20, yb)],
           fill=(160, 110, 55))
    for i in range(1, 4):
        v.line([(cx - w / 2 + 6 + i * 3, yb - 50 + i * 12), (cx + w / 2 - 6 - i * 3, yb - 50 + i * 12)],
               (110, 70, 35), 3)


def watering_can(v, x, y, s=1.0, t=0.0, pouring=True):
    v.rect(x - 28 * s, y - 22 * s, x + 28 * s, y + 22 * s, fill=(90, 160, 220), r=6)
    v.line([(x + 26 * s, y + 8 * s), (x + 62 * s, y - 14 * s)], (90, 160, 220), 7 * s)
    v.arc(x - 30 * s, y, 18 * s, 90, 270, (90, 160, 220), 6 * s)
    if pouring:
        for i in range(4):
            ph = (t * 2 + i * 0.25) % 1.0
            drop(v, x + 66 * s + ph * 6, y - 10 * s + ph * 70 * s, 3.5 * s)


def stairs(v, x0, yb, steps=3, w=170, h=70, col=DGRAY):
    for i in range(steps):
        v.rect(x0 + i * w, yb - (i + 1) * h, x0 + (i + 1) * w + 2, yb, fill=col)
        v.line([(x0 + i * w, yb - (i + 1) * h), (x0 + (i + 1) * w, yb - (i + 1) * h)], LGRAY, 4)


def gear(v, x, y, r, t, col=LGRAY):
    for i in range(8):
        a = t + i * math.tau / 8
        v.line([(x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7),
                (x + math.cos(a) * r * 1.15, y + math.sin(a) * r * 1.15)], col, r * 0.35, cap=False)
    v.circle(x, y, r * 0.8, fill=col)
    v.circle(x, y, r * 0.3, fill=BLACK)


def box_item(v, x, yb, s=1.0):
    v.rect(x - 18 * s, yb - 32 * s, x + 18 * s, yb, fill=(200, 150, 90), outline=(120, 80, 40), w=2)
    v.line([(x - 18 * s, yb - 20 * s), (x + 18 * s, yb - 20 * s)], (120, 80, 40), 2)


def hammock(v, x0, x1, y, sag=45):
    for x in (x0, x1):
        v.line([(x, GROUND), (x, y - 40)], BROWN, 10)
    pts = []
    for i in range(21):
        p = i / 20
        pts.append((lerp(x0, x1, p), y + sag * 4 * p * (1 - p)))
    v.line(pts, (220, 170, 90), 9)


def ground(v, x0=0, x1=1000, y=GROUND):
    v.line([(x0 + 10, y), (x1 - 10, y)], DGRAY, 4)


def arrow(v, x0, y0, x1, y1, col=WHITE, w=6):
    v.line([(x0, y0), (x1, y1)], col, w)
    a = math.atan2(y1 - y0, x1 - x0)
    h = 18
    v.poly([(x1 + math.cos(a) * 6, y1 + math.sin(a) * 6),
            (x1 - math.cos(a - 0.5) * h, y1 - math.sin(a - 0.5) * h),
            (x1 - math.cos(a + 0.5) * h, y1 - math.sin(a + 0.5) * h)], fill=col)


def lockicon(v, x, y, s=1.0):
    v.arc(x, y - 10 * s, 13 * s, 180, 360, LGRAY, 5 * s)
    v.rect(x - 17 * s, y - 10 * s, x + 17 * s, y + 16 * s, fill=LGRAY, r=3)
