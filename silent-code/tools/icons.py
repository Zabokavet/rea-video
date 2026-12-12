"""Glowing line-art icon library. Each icon draws into a box with coords in [-1, 1].

draw(name, pen, t, u, param): t = seconds into the scene, u = scene progress 0..1.
Icons listed in DYNAMIC change every frame; the rest are cached.
"""
import math

DYNAMIC = {"birds", "clock", "hourglass", "candle", "cup", "bubble", "scissors", "boat", "lantern", "ripple",
           "bag", "lighthouse", "sun", "compass", "fire", "chain", "puppet", "thread", "phone", "wave", "snowflake",
           "door", "eye", "flower", "sprout", "footprints", "spotlight", "heart", "mirror", "lock", "box", "battery",
           "leaf", "train", "lamp", "fork", "stone", "dog", "glove", "scale"}


class Pen:
    def __init__(self, d, k, S, col, col2, dark, w=0.05):
        self.d, self.k, self.h = d, k, S * k / 2
        self.c, self.c2, self.dark, self.w = col, col2, dark, w

    def P(self, x, y): return (self.h + x * self.h, self.h + y * self.h)
    def W(self, w=None): return max(1, int((w or self.w) * self.h))
    def C(self, c): return self.c if c is None else (self.c2 if c == 2 else c)

    def line(self, pts, w=None, col=None, caps=True):
        c = self.C(col); ww = self.W(w)
        pp = [self.P(*q) for q in pts]
        self.d.line(pp, fill=c, width=ww, joint="curve")
        if caps:
            for q in (pp[0], pp[-1]):
                self.d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=c)

    def poly(self, pts, fill=None, w=None, col=None, stroke=True):
        pp = [self.P(*q) for q in pts]
        if fill is not None: self.d.polygon(pp, fill=self.dark if fill == "dark" else fill)
        if stroke: self.line(list(pts) + [pts[0]], w, col)

    def circle(self, x, y, r, fill=None, w=None, col=None, stroke=True):
        self.ellipse(x, y, r, r, fill, w, col, stroke)

    def ellipse(self, x, y, rx, ry, fill=None, w=None, col=None, stroke=True):
        a, b = self.P(x - rx, y - ry), self.P(x + rx, y + ry)
        f = self.dark if fill == "dark" else fill
        self.d.ellipse([a, b], fill=f, outline=self.C(col) if stroke else None, width=self.W(w) if stroke else 0)

    def arc(self, x, y, rx, ry, a0, a1, w=None, col=None):
        a, b = self.P(x - rx, y - ry), self.P(x + rx, y + ry)
        self.d.arc([a, b], a0, a1, fill=self.C(col), width=self.W(w))

    def rect(self, x0, y0, x1, y1, r=0.0, fill=None, w=None, col=None, stroke=True):
        if x1 <= x0 or y1 <= y0: return
        a, b = self.P(x0, y0), self.P(x1, y1)
        f = self.dark if fill == "dark" else fill
        self.d.rounded_rectangle([a, b], radius=r * self.h, fill=f, outline=self.C(col) if stroke else None,
                                 width=self.W(w) if stroke else 0)

    def dot(self, x, y, r, col=None):
        self.circle(x, y, r, fill=self.C(col), stroke=False)


def A(c, a): return (c[0], c[1], c[2], int(a))
def curve(f, a, b, n=24): return [f(a + (b - a) * i / n) for i in range(n + 1)]


def fig_pts(s=1.0, x=0.0, y=0.0):
    """Standing person silhouette outline (front), height ~1.9*s."""
    return [(x + px * s, y + py * s) for px, py in [
        (-0.13, -0.95), (0.13, -0.95), (0.17, -0.8), (0.13, -0.66), (0.08, -0.6), (0.36, -0.52), (0.42, -0.4), (0.44, 0.15),
        (0.34, 0.15), (0.31, -0.25), (0.27, 0.1), (0.24, 0.95), (0.05, 0.95), (0.0, 0.25), (-0.05, 0.95), (-0.24, 0.95),
        (-0.27, 0.1), (-0.31, -0.25), (-0.34, 0.15), (-0.44, 0.15), (-0.42, -0.4), (-0.36, -0.52), (-0.08, -0.6),
        (-0.13, -0.66), (-0.17, -0.8)]]


def heart_pts(s=0.05, cx=0.0, cy=0.0):
    return curve(lambda a: (cx + s * 16 * math.sin(a) ** 3, cy - s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))), 0, 2 * math.pi, 60)


def draw(name, p, t, u, q):
    q = q or {}
    if name == "eye":
        bl = 1 - max(0, math.sin(t * 2.2) ** 40)  # occasional blink
        up = curve(lambda x: (x, -0.48 * bl * (1 - (x / 0.92) ** 2)), -0.92, 0.92)
        lo = curve(lambda x: (x, 0.48 * bl * (1 - (x / 0.92) ** 2)), 0.92, -0.92)
        p.poly(up + lo, fill="dark")
        if bl > 0.3:
            p.circle(0, 0, 0.32 * bl, col=2); p.dot(0, 0, 0.14 * bl); p.dot(0.08, -0.08, 0.04, col=(255, 255, 255, 230))
    elif name == "mask":
        pts = curve(lambda a: (0.75 * math.cos(a), 0.5 * math.sin(a) + (0.25 if math.sin(a) > 0 else 0) * math.sin(a)), 0, 2 * math.pi, 48)
        p.poly(pts, fill="dark")
        for sx in (-1, 1):
            p.ellipse(sx * 0.32, -0.05, 0.2, 0.12, fill=(0, 0, 0, 255))
            p.line([(sx * 0.75, -0.1), (sx * 0.95, -0.25), (sx * 0.98, 0.1)], w=0.03, col=2)
        p.arc(0, 0.25, 0.25, 0.12, 20, 160, w=0.035, col=2)
    elif name == "tear":
        pts = curve(lambda a: (0.45 * math.cos(a), 0.25 + 0.45 * math.sin(a)), -0.35, math.pi + 0.35) + [(0, -0.8)]
        p.poly(pts, fill=A(p.c, 60))
        p.arc(-0.12, 0.3, 0.2, 0.2, 120, 200, w=0.04, col=2)
    elif name == "birds":
        for i, (x, y, s) in enumerate([(-0.5, -0.3, 0.28), (0.1, -0.55, 0.22), (0.45, -0.1, 0.32), (-0.15, 0.25, 0.25), (0.55, 0.45, 0.18)]):
            fl = math.sin(t * 9 + i * 1.7) * 0.35
            yy = y + math.sin(t * 2 + i) * 0.05 - u * 0.1
            p.line([(x - s, yy - s * (0.2 + fl)), (x - s * 0.4, yy - s * 0.05), (x, yy + s * 0.1), (x + s * 0.4, yy - s * 0.05), (x + s, yy - s * (0.2 + fl))], w=0.035)
    elif name == "phone":
        p.rect(-0.42, -0.82, 0.42, 0.82, r=0.12, fill="dark")
        p.rect(-0.34, -0.66, 0.34, 0.6, r=0.04, w=0.02, col=2)
        p.dot(0, 0.71, 0.05, col=2)
        for i in range(3):
            if q.get("feed", True):
                yy = -0.5 + i * 0.36
                p.rect(-0.26, yy, 0.26, yy + 0.24, r=0.03, fill=A(p.c2, 50), w=0.015, col=2)
        if q.get("ping", True):
            pulse = 0.5 + 0.5 * math.sin(t * 6)
            p.dot(0.42, -0.82, 0.1 + 0.03 * pulse, col=(220, 40, 40, 255))
    elif name == "chain":
        br = q.get("broken", False)
        gap = (min(1, u * 2.5) * 0.35) if br else 0
        for i, x in enumerate([-0.66, -0.22, 0.22, 0.66]):
            off = (-gap if x < 0 else gap)
            if i % 2 == 0: p.ellipse(x + off, 0, 0.3, 0.17, w=0.06)
            else: p.ellipse(x + off, 0, 0.17, 0.3, w=0.06)
        if br and gap > 0.05:
            for s in (-1, 1):
                p.line([(s * 0.05, -0.3), (s * 0.12, -0.42)], w=0.025, col=2); p.line([(s * 0.05, 0.3), (s * 0.12, 0.42)], w=0.025, col=2)
    elif name == "bolt":
        p.poly([(0.12, -0.92), (-0.45, 0.12), (-0.04, 0.12), (-0.2, 0.92), (0.46, -0.16), (0.04, -0.16)], fill=A(p.c, 110))
    elif name == "heart":
        pts = heart_pts(0.052, 0, 0.05)
        p.poly(pts, fill=A(p.c, 50))
        if q.get("crack"):
            c = min(1, u * 2)
            p.line([(0, -0.5), (-0.1, -0.25), (0.08, -0.05), (-0.06, 0.2 * c + 0.1), (0.02, 0.2 + 0.5 * c)], w=0.04, col=2)
    elif name == "key":
        p.circle(-0.5, 0, 0.3, w=0.07); p.circle(-0.5, 0, 0.1, w=0.04)
        p.line([(-0.2, 0), (0.85, 0)], w=0.08)
        p.line([(0.55, 0), (0.55, 0.25)], w=0.07); p.line([(0.75, 0), (0.75, 0.3)], w=0.07)
    elif name == "lock":
        op = q.get("open", 0) * min(1, u * 2)
        p.arc(0, -0.25 - op * 0.25, 0.36, 0.42, 180, 360, w=0.08)
        p.line([(0.36, -0.25 - op * 0.25), (0.36, -0.05 - op * 0.25)], w=0.08)
        if not op: p.line([(-0.36, -0.25), (-0.36, -0.05)], w=0.08)
        p.rect(-0.58, -0.08, 0.58, 0.8, r=0.1, fill="dark", w=0.07)
        p.dot(0, 0.28, 0.1); p.line([(0, 0.3), (0, 0.55)], w=0.07)
    elif name == "box":
        lid = q.get("open", 0) * math.sin(min(1, u * 1.5) * math.pi / 2)
        p.rect(-0.85, -0.1, 0.85, 0.72, r=0.05, fill="dark", w=0.055)
        p.line([(-0.85, 0.2), (0.85, 0.2)], w=0.03, col=2)
        p.poly([(-0.9, -0.1), (0.9, -0.1), (0.85 - lid * 0.1, -0.45 - lid * 0.35), (-0.85 + lid * 0.1, -0.45 - lid * 0.35)], fill="dark", w=0.055)
        p.rect(-0.12, -0.12, 0.12, 0.2, r=0.03, fill=A(p.c, 200), w=0.03)
        if lid: p.ellipse(0, -0.15, 0.6 * lid, 0.08 * lid, fill=A(p.c, 140), stroke=False)
    elif name == "clock":
        p.circle(0, 0, 0.86, fill="dark", w=0.06)
        for i in range(12):
            a = i / 12 * 2 * math.pi
            r0 = 0.72 if i % 3 else 0.62
            p.line([(math.sin(a) * r0, -math.cos(a) * r0), (math.sin(a) * 0.78, -math.cos(a) * 0.78)], w=0.035, col=2)
        m = (q.get("m", 10) + t * q.get("speed", 1)) / 60 * 2 * math.pi
        p.line([(0, 0), (math.sin(m / 12 + 1.2) * 0.4, -math.cos(m / 12 + 1.2) * 0.4)], w=0.06, col=2)
        p.line([(0, 0), (math.sin(m) * 0.62, -math.cos(m) * 0.62)], w=0.04, col=2)
        s = (math.floor(t) + min(1, (t % 1) / 0.12)) / 60 * 2 * math.pi * q.get("sec", 1)
        p.line([(0, 0), (math.sin(s) * 0.7, -math.cos(s) * 0.7)], w=0.02); p.dot(0, 0, 0.05)
    elif name == "hourglass":
        p.line([(-0.55, -0.85), (0.55, -0.85)], w=0.07); p.line([(-0.55, 0.85), (0.55, 0.85)], w=0.07)
        p.line([(-0.45, -0.85), (-0.45, -0.7), (-0.05, 0), (-0.45, 0.7), (-0.45, 0.85)], w=0.04, col=2)
        p.line([(0.45, -0.85), (0.45, -0.7), (0.05, 0), (0.45, 0.7), (0.45, 0.85)], w=0.04, col=2)
        lv = 0.25 + 0.55 * u
        top = 0.62 * (1 - u * 0.8)
        p.poly([(-0.4 * top / 0.62, -top), (0.4 * top / 0.62, -top), (0, -0.05)], fill=A(p.c, 200), stroke=False)
        p.poly([(-0.38, 0.78), (0.38, 0.78), (0.38 * (1 - lv), 0.78 - lv * 0.5), (-0.38 * (1 - lv), 0.78 - lv * 0.5)], fill=A(p.c, 200), stroke=False)
        p.line([(0, 0), (0, 0.7)], w=0.012)
    elif name in ("candle", "fire"):
        big = name == "fire"
        if not big:
            h = q.get("h", 1.0)
            p.rect(-0.2, 0.85 - 1.1 * h, 0.2, 0.85, r=0.04, fill=A(p.c2, 200), stroke=False)
            fy = 0.85 - 1.1 * h
        else:
            fy = 0.75
        s = (1.7 if big else 0.5) * (1 + 0.08 * math.sin(t * 13) + 0.05 * math.sin(t * 29))
        sw = math.sin(t * 7) * 0.04
        fl = curve(lambda a: (sw * (1 - math.sin(a)) + 0.22 * s * math.cos(a), fy - 0.25 * s + 0.25 * s * math.sin(a)), -0.5, math.pi + 0.5, 30) + [(sw * 3, fy - 0.95 * s)]
        p.poly(fl, fill=A(p.c, 220), stroke=False)
        inner = [(x * 0.5, fy - (fy - y) * 0.55) for x, y in fl]
        p.poly(inner, fill=(255, 240, 200, 230), stroke=False)
        if not big: p.line([(0, fy), (0, fy - 0.06)], w=0.02, col=(30, 30, 30, 255))
    elif name == "scroll":
        p.rect(-0.6, -0.62, 0.6, 0.62, fill=A(p.c2, 40), w=0.035, col=2)
        for y in (-0.7, 0.7): p.ellipse(0, y, 0.72, 0.1, fill="dark", w=0.05)
        n = int(1 + u * 9)
        for i in range(min(n, 8)):
            yy = -0.42 + i * 0.12
            p.line([(-0.42, yy), (0.42 - (i % 3) * 0.12, yy)], w=0.02, col=2)
    elif name == "quill":
        p.poly([(0.7, -0.9), (0.35, -0.75), (0.0, -0.4), (-0.35, 0.1), (-0.55, 0.55), (-0.3, 0.2), (0.15, -0.2), (0.55, -0.6)], fill=A(p.c2, 70), w=0.03, col=2)
        p.line([(0.7, -0.9), (-0.72, 0.85)], w=0.035)
    elif name == "crown":
        p.poly([(-0.75, 0.4), (-0.85, -0.45), (-0.4, -0.05), (0, -0.6), (0.4, -0.05), (0.85, -0.45), (0.75, 0.4)], fill=A(p.c, 70))
        p.rect(-0.78, 0.45, 0.78, 0.62, r=0.04, fill=A(p.c, 150), w=0.04)
        for x, y in [(-0.85, -0.45), (0, -0.6), (0.85, -0.45)]: p.dot(x, y - 0.05, 0.07, col=2)
    elif name == "coins":
        for i in range(5):
            y = 0.6 - i * 0.18
            p.ellipse(-0.25, y, 0.48, 0.14, fill="dark", w=0.04)
        for i in range(3):
            y = 0.6 - i * 0.18
            p.ellipse(0.45, y, 0.35, 0.11, fill="dark", w=0.035)
    elif name == "money":
        for i, (dx, dy, a) in enumerate([(0.08, 0.1, 0), (0, 0, 0)]):
            p.rect(-0.85 + dx, -0.45 + dy, 0.85 + dx, 0.45 + dy, r=0.05, fill="dark", w=0.05)
        p.circle(0, 0, 0.25, w=0.04, col=2)
        for x in (-0.65, 0.65): p.dot(x, 0, 0.06, col=2)
    elif name == "door":
        o = q.get("open", 0.6) * min(1, u * 1.8) if q.get("anim", True) else q.get("open", 0.6)
        if q.get("close"): o = q.get("open", 0.6) * (1 - min(1, u * 1.6))
        p.rect(-0.5, -0.9, 0.5, 0.9, fill=A(p.c, int(200 * min(1, o * 2))), w=0.05)
        x = 0.5 - 1.0 * (1 - o)
        p.poly([(-0.5, -0.9), (-0.5 + (1 - o) * 1.0, -0.9 + o * 0.08), (-0.5 + (1 - o) * 1.0, 0.9 - o * 0.08), (-0.5, 0.9)], fill="dark", w=0.04, col=2)
        p.dot(-0.5 + (1 - o) * 0.85, 0.05, 0.04)
    elif name == "chair":
        p.line([(-0.3, -0.85), (-0.3, 0.15), (0.45, 0.15), (0.45, 0.85)], w=0.07)
        p.line([(-0.3, 0.15), (-0.3, 0.85)], w=0.07); p.line([(-0.3, -0.85), (-0.15, -0.85)], w=0.07)
    elif name == "cup":
        p.ellipse(0, 0.7, 0.75, 0.13, fill="dark", w=0.04, col=2)
        p.poly([(-0.48, -0.05), (0.48, -0.05), (0.38, 0.6), (-0.38, 0.6)], fill="dark", w=0.05)
        p.arc(0.5, 0.2, 0.18, 0.18, 270, 90, w=0.05)
        for i in range(3):
            x0 = -0.2 + i * 0.2
            pts = [(x0 + 0.06 * math.sin(t * 3 + yy * 8 + i), yy) for yy in [(-0.15 - j * 0.1) for j in range(7)]]
            p.line(pts, w=0.025, col=A(p.c2, 150))
    elif name == "bubble":
        p.rect(-0.82, -0.6, 0.82, 0.35, r=0.3, fill="dark", w=0.05)
        p.poly([(-0.35, 0.3), (-0.55, 0.7), (-0.05, 0.33)], fill="dark", stroke=False)
        p.line([(-0.35, 0.36), (-0.55, 0.7), (-0.05, 0.36)], w=0.05)
        for i in range(3):
            b = 0.5 + 0.5 * math.sin(t * 6 - i * 0.9)
            p.dot(-0.35 + i * 0.35, -0.12 - b * 0.06, 0.08, col=2)
    elif name == "bubbles":
        for (x, y, s) in [(-0.3, -0.3, 0.7), (0.35, 0.35, 0.6)]:
            p.rect(x - 0.6 * s, y - 0.35 * s, x + 0.6 * s, y + 0.35 * s, r=0.2 * s, fill="dark", w=0.04)
            for i in range(3): p.dot(x - 0.25 * s + i * 0.25 * s, y, 0.05 * s, col=2)
    elif name == "hand":
        p.rect(-0.42, -0.15, 0.42, 0.6, r=0.18, fill="dark", w=0.05)
        for i, (x, l) in enumerate([(-0.3, 0.55), (-0.1, 0.68), (0.1, 0.64), (0.3, 0.5)]):
            p.rect(x - 0.08, -0.15 - l, x + 0.08, -0.05, r=0.08, fill="dark", w=0.04)
        p.poly([(-0.42, 0.1), (-0.7, -0.15), (-0.62, -0.25), (-0.42, -0.05)], fill="dark", w=0.04)
        p.rect(-0.38, 0.6, 0.38, 0.9, fill="dark", w=0.04, col=2)
    elif name == "scissors":
        a = 0.25 + 0.2 * abs(math.sin(t * 3))
        for s in (-1, 1):
            ex, ey = s * math.sin(a) * 1.2, -math.cos(a) * 1.0
            p.line([(-s * 0.28, 0.4), (ex * 0.75, ey * 0.85)], w=0.06, col=2)
            p.circle(-s * 0.32, 0.58, 0.2, w=0.06)
        p.dot(0, 0.05, 0.05)
    elif name == "umbrella":
        p.poly(curve(lambda a: (0.9 * math.cos(a), -0.1 - 0.7 * math.sin(a)), 0, math.pi, 30), fill=A(p.c, 60))
        for x in (-0.45, 0, 0.45): p.line([(0, -0.8), (x, -0.1)], w=0.02, col=2)
        p.line([(0, -0.8), (0, 0.65)], w=0.045, col=2); p.arc(-0.15, 0.65, 0.15, 0.15, 0, 180, w=0.045, col=2)
    elif name == "boat":
        bob = math.sin(t * 2) * 0.04
        p.poly([(-0.85, 0.15 + bob), (0.85, 0.15 + bob), (0.5, 0.5 + bob), (-0.5, 0.5 + bob)], fill=A(p.c2, 210), w=0.03, col=2)
        p.poly([(-0.5, 0.15 + bob), (0, -0.55 + bob), (0.5, 0.15 + bob)], fill=A(p.c2, 170), w=0.03, col=2)
        g = 0.75 + 0.25 * math.sin(t * 8)
        p.dot(0.0, 0.0 + bob, 0.1 * g, col=(255, 200, 120, 255))
        for i in range(3): p.arc(0, 0.55 + i * 0.1, 0.6 + i * 0.25, 0.05, 0, 180, w=0.015, col=A(p.c, 120 - i * 35))
    elif name == "lantern":
        g = 0.8 + 0.2 * math.sin(t * 9)
        p.arc(0, -0.75, 0.15, 0.15, 180, 360, w=0.04)
        p.rect(-0.3, -0.62, 0.3, -0.5, r=0.03, fill="dark", w=0.04)
        p.rect(-0.38, -0.5, 0.38, 0.55, r=0.12, fill=(255, 190, 110, int(200 * g)), w=0.05)
        p.rect(-0.3, 0.55, 0.3, 0.68, r=0.03, fill="dark", w=0.04)
    elif name in ("king", "pawn", "knight", "queen"):
        if name == "pawn":
            pts = [(-0.5, 0.85), (0.5, 0.85), (0.42, 0.65), (0.22, 0.55), (0.18, 0.1), (0.3, 0.0), (0.2, -0.08)] + \
                  curve(lambda a: (0.3 * math.cos(a), -0.35 + 0.3 * math.sin(a)), 0.9, -math.pi - 0.9, 20)[::-1][::-1] + \
                  [(-0.2, -0.08), (-0.3, 0.0), (-0.18, 0.1), (-0.22, 0.55), (-0.42, 0.65)]
        elif name == "knight":
            pts = [(-0.5, 0.85), (0.5, 0.85), (0.42, 0.62), (0.3, 0.55), (0.38, 0.1), (0.3, -0.35), (0.05, -0.75), (-0.1, -0.88),
                   (-0.12, -0.7), (-0.45, -0.4), (-0.55, -0.15), (-0.42, -0.05), (-0.2, -0.18), (-0.05, -0.12), (-0.3, 0.2), (-0.3, 0.55), (-0.42, 0.62)]
        elif name == "queen":
            pts = [(-0.5, 0.85), (0.5, 0.85), (0.42, 0.62), (0.25, 0.5), (0.2, -0.3), (0.42, -0.65), (0.2, -0.5), (0.1, -0.8), (0, -0.55),
                   (-0.1, -0.8), (-0.2, -0.5), (-0.42, -0.65), (-0.2, -0.3), (-0.25, 0.5), (-0.42, 0.62)]
        else:
            pts = [(-0.5, 0.85), (0.5, 0.85), (0.42, 0.62), (0.25, 0.5), (0.2, -0.3), (0.35, -0.45), (0.1, -0.55), (0.06, -0.68), (0.16, -0.68),
                   (0.16, -0.78), (0.06, -0.78), (0.06, -0.92), (-0.06, -0.92), (-0.06, -0.78), (-0.16, -0.78), (-0.16, -0.68), (-0.06, -0.68),
                   (-0.1, -0.55), (-0.35, -0.45), (-0.2, -0.3), (-0.25, 0.5), (-0.42, 0.62)]
        p.poly(pts, fill=q.get("fill", "dark"), w=0.04)
    elif name == "flower":
        grow = min(1, 0.4 + u * 1.2)
        p.line([(0, 0.9), (0.05, 0.5), (-0.03, 0.1), (0, 0.9 - 1.25 * grow)], w=0.04, col=(120, 160, 110, 255))
        p.poly([(0.02, 0.5), (0.35, 0.3), (0.45, 0.38), (0.05, 0.55)], fill=(80, 120, 80, 255), stroke=False)
        cy = 0.9 - 1.25 * grow
        for i in range(6):
            a = i / 6 * 2 * math.pi + t * 0.2
            p.ellipse(math.cos(a) * 0.17 * grow, cy + math.sin(a) * 0.17 * grow, 0.13 * grow, 0.13 * grow, fill=A(p.c, 200), stroke=False)
        p.dot(0, cy, 0.08 * grow, col=(255, 230, 160, 255))
    elif name == "pen":
        ang = -0.8
        def R(x, y): return (x * math.cos(ang) - y * math.sin(ang), x * math.sin(ang) + y * math.cos(ang))
        p.poly([R(-0.9, -0.12), R(0.35, -0.12), R(0.35, 0.12), R(-0.9, 0.12)], fill="dark", w=0.04)
        p.poly([R(0.35, -0.12), R(0.9, 0), R(0.35, 0.12)], fill=A(p.c, 220), w=0.03)
        p.line([R(0.5, 0), R(0.85, 0)], w=0.015, col=(20, 20, 20, 255))
        p.line([R(-0.55, -0.12), R(-0.55, 0.12)], w=0.03)
        ink = min(1, u * 1.5)
        x0, y0 = R(0.9, 0)
        pts = [(x0 - 0.9 * ink + i * 0.9 * ink / 20 - 0.9 + 0.9 * ink, y0 + 0.06 * math.sin(i * 1.3)) for i in range(21)]
        if ink > 0.05: p.line([(x0 - 1.3 * ink + 1.3 * ink * i / 20, y0 + 0.08 + 0.05 * math.sin(i * 1.5)) for i in range(21)], w=0.02, col=2)
    elif name == "book":
        p.poly([(0, -0.5), (-0.9, -0.6), (-0.9, 0.55), (0, 0.65)], fill="dark", w=0.04)
        p.poly([(0, -0.5), (0.9, -0.6), (0.9, 0.55), (0, 0.65)], fill="dark", w=0.04)
        for i in range(5):
            y = -0.35 + i * 0.18
            p.line([(-0.75, y - 0.03), (-0.12, y + 0.04)], w=0.02, col=2); p.line([(0.12, y + 0.04), (0.75, y - 0.03)], w=0.02, col=2)
    elif name == "katana":
        p.line(curve(lambda s: (-0.55 + 1.45 * s, 0.55 - 1.45 * s + 0.12 * math.sin(s * math.pi)), 0, 1, 20), w=0.05, col=2)
        p.ellipse(-0.6, 0.6, 0.14, 0.14, fill="dark", w=0.04)
        p.line([(-0.68, 0.68), (-0.95, 0.95)], w=0.09)
    elif name == "brush":
        p.line([(0.75, -0.85), (-0.15, 0.25)], w=0.07, col=(140, 100, 60, 255))
        p.poly([(-0.1, 0.18), (-0.25, 0.3), (-0.55, 0.85), (-0.2, 0.45)], fill=(15, 15, 15, 255), w=0.02)
        ink = min(1, u * 1.4)
        if ink > 0.05: p.line([(-0.55 + i * 0.07, 0.88 + 0.03 * math.sin(i)) for i in range(int(2 + 18 * ink))], w=0.05, col=(15, 15, 15, 255))
    elif name == "mountain":
        p.poly([(-0.95, 0.7), (-0.25, -0.55), (0.15, 0.0), (0.4, -0.3), (0.95, 0.7)], fill="dark", w=0.04)
        p.line([(-0.42, -0.25), (-0.25, -0.55), (-0.08, -0.25)], w=0.04, col=2)
    elif name == "fence":
        for i in range(5):
            x = -0.8 + i * 0.4
            p.poly([(x - 0.1, 0.8), (x - 0.1, -0.5), (x, -0.68), (x + 0.1, -0.5), (x + 0.1, 0.8)], fill="dark", w=0.035)
        for y in (-0.25, 0.45): p.line([(-0.95, y), (0.95, y)], w=0.05)
    elif name == "shoe":
        p.poly([(-0.85, 0.35), (-0.8, -0.05), (-0.55, -0.15), (-0.35, -0.45), (-0.1, -0.45), (0.05, -0.2), (0.55, -0.05), (0.85, 0.1), (0.85, 0.35)], fill="dark", w=0.04)
        p.line([(-0.85, 0.42), (0.85, 0.42)], w=0.05, col=2)
    elif name == "stone":
        for i in range(4): p.ellipse(0, 0.35, 0.5 + i * 0.16, 0.18 + i * 0.06, w=0.02, col=A(p.c2, 160 - i * 30))
        p.ellipse(0, 0.2, 0.42, 0.28, fill=(70, 72, 76, 255), w=0.03)
        p.arc(-0.05, 0.12, 0.3, 0.16, 200, 300, w=0.025, col=2)
    elif name == "ripple":
        ph = (t * 0.8) % 1.0
        if ph < 0.3: p.poly(curve(lambda a: (0.06 * math.cos(a), -0.6 + ph * 2 + 0.06 * math.sin(a)), -0.3, math.pi + 0.3, 12) + [(0, -0.75 + ph * 2)], fill=A(p.c, 230), stroke=False)
        for i in range(4):
            r = ((ph - 0.3 + i * 0.25) % 1.0)
            p.ellipse(0, 0.0, 0.1 + r * 0.85, (0.1 + r * 0.85) * 0.28, w=0.02, col=A(p.c, int(230 * (1 - r))))
    elif name == "glove":
        p.poly(curve(lambda a: (0.05 + 0.6 * math.cos(a), -0.2 + 0.55 * math.sin(a)), math.pi * 0.85, math.pi * 2.6, 30) + [(0.45, 0.45), (-0.4, 0.45)], fill=A(p.c, 140))
        p.ellipse(-0.45, 0.0, 0.2, 0.28, fill=A(p.c, 140))
        p.rect(-0.45, 0.45, 0.5, 0.85, r=0.05, fill="dark", w=0.04, col=2)
    elif name == "bag":
        ang = math.sin(t * 1.8) * 0.18 * (1 - u * 0.5)
        def R(x, y): return (x * math.cos(ang) - (y + 0.95) * math.sin(ang), x * math.sin(ang) + (y + 0.95) * math.cos(ang) - 0.95)
        p.line([R(0, -0.95), R(0, -0.6)], w=0.03, col=2)
        p.poly([R(-0.32, -0.6), R(0.32, -0.6), R(0.32, 0.85), R(-0.32, 0.85)], fill=A(p.c, 120))
        for y in (-0.3, 0.55): p.line([R(-0.32, y), R(0.32, y)], w=0.03, col=2)
    elif name == "lighthouse":
        a = t * 1.6
        bx = math.cos(a)
        p.poly([(0, -0.62), (1.5 * bx, -0.9), (1.5 * bx, -0.35)], fill=(255, 230, 160, int(90 * abs(bx))), stroke=False)
        p.poly([(-0.3, 0.9), (0.3, 0.9), (0.18, -0.45), (-0.18, -0.45)], fill="dark", w=0.04)
        for y in (0.45, 0.0): p.line([(-0.26 + (0.9 - y) * 0.04, y), (0.26 - (0.9 - y) * 0.04, y)], w=0.08, col=(180, 50, 40, 255))
        p.rect(-0.16, -0.72, 0.16, -0.48, fill=(255, 220, 140, 255), w=0.03)
        p.poly([(-0.22, -0.72), (0.22, -0.72), (0, -0.88)], fill="dark", w=0.03)
    elif name == "wave":
        for i in range(3):
            y0 = -0.3 + i * 0.35
            p.line([(x, y0 + 0.12 * math.sin(x * 4 + t * 2 + i)) for x in [j / 20 * 1.8 - 0.9 for j in range(21)]], w=0.045, col=p.c if i == 1 else 2)
    elif name == "jar":
        p.ellipse(0.0, 0.1, 0.75, 0.48, fill=(120, 72, 45, 255), w=0.04)
        p.rect(0.65, -0.12, 0.95, 0.32, r=0.05, fill=(110, 66, 40, 255), w=0.04)
        p.ellipse(0.95, 0.1, 0.06, 0.24, fill=(20, 12, 8, 255), w=0.03)
        p.line([(-0.6, 0.0), (0.55, -0.1)], w=0.02, col=A(p.c2, 120))
    elif name == "dog":
        br = 1 + 0.03 * math.sin(t * 2.5)
        p.ellipse(0.1, 0.35, 0.6, 0.22 * br, fill="dark", w=0.035)
        p.circle(-0.55, 0.15, 0.2, fill="dark", w=0.035)
        p.poly([(-0.62, 0.0), (-0.5, -0.2), (-0.45, 0.02)], fill="dark", w=0.03)
        p.line([(0.68, 0.35), (0.85, 0.25 + 0.05 * math.sin(t * 3)), (0.95, 0.3)], w=0.035)
    elif name == "sun":
        p.circle(0, 0, 0.38, fill=A(p.c, 200), w=0.04)
        for i in range(12):
            a = i / 12 * 2 * math.pi + t * 0.15
            p.line([(math.cos(a) * 0.52, math.sin(a) * 0.52), (math.cos(a) * 0.78, math.sin(a) * 0.78)], w=0.04)
    elif name == "compass":
        p.circle(0, 0, 0.82, fill="dark", w=0.05)
        a = math.sin(t * 1.5) * 0.4 * (1 - u) + 0.5
        n = (math.sin(a) * 0.65, -math.cos(a) * 0.65)
        p.poly([n, (math.cos(a) * 0.1, math.sin(a) * 0.1), (-n[0], -n[1]), (-math.cos(a) * 0.1, -math.sin(a) * 0.1)], fill=A(p.c, 220), w=0.02, col=2)
        p.dot(0, 0, 0.05, col=2)
    elif name == "fork":
        p.poly([(-0.25, 0.95), (0.25, 0.95), (0.1, 0.1), (-0.1, 0.1)], fill=A(p.c2, 60), w=0.025, col=2)
        p.poly([(-0.1, 0.1), (0.0, 0.1), (-0.65, -0.9), (-0.8, -0.85)], fill=A(p.c2, 60), w=0.025, col=2)
        p.poly([(0.0, 0.1), (0.1, 0.1), (0.8, -0.85), (0.65, -0.9)], fill=A(p.c, 120), w=0.025)
    elif name == "train":
        x = -u * 0.3
        p.rect(-0.55 + x, -0.7, 0.55 + x, 0.55, r=0.2, fill="dark", w=0.05)
        p.rect(-0.4 + x, -0.55, 0.4 + x, -0.1, r=0.05, fill=(255, 210, 140, 200), w=0.03)
        for sx in (-1, 1): p.dot(sx * 0.32 + x, 0.3, 0.08, col=(255, 240, 200, 255))
        for sx in (-0.4, 0.4): p.line([(sx + x, 0.55), (sx * 2.2, 0.95)], w=0.03, col=2)
    elif name == "leaf":
        rot = math.sin(t * 1.5) * 0.4
        def R(x, y): return (x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot))
        pts = [R(0, -0.85)] + [R(0.45 * math.sin(s * math.pi), -0.85 + 1.6 * s) for s in [i / 12 for i in range(13)]] + \
              [R(-0.45 * math.sin(s * math.pi), -0.85 + 1.6 * s) for s in [i / 12 for i in range(12, -1, -1)]]
        p.poly(pts, fill=A(p.c, 170))
        p.line([R(0, -0.8), R(0, 0.9)], w=0.025, col=2)
    elif name == "lamp":
        p.line([(0, 0.95), (0, -0.6), (0.35, -0.75)], w=0.05, col=2)
        p.poly([(0.22, -0.75), (0.5, -0.75), (0.45, -0.62), (0.27, -0.62)], fill="dark", w=0.03)
        g = 0.85 + 0.15 * math.sin(t * 5)
        p.poly([(0.27, -0.62), (0.45, -0.62), (0.85, 0.95), (-0.15, 0.95)], fill=(255, 210, 140, int(55 * g)), stroke=False)
        p.dot(0.36, -0.6, 0.06, col=(255, 230, 170, 255))
    elif name == "snowflake":
        rot = t * 0.3
        for i in range(6):
            a = i / 6 * 2 * math.pi + rot
            ca, sa = math.cos(a), math.sin(a)
            p.line([(0, 0), (ca * 0.85, sa * 0.85)], w=0.04)
            for r in (0.4, 0.62):
                for s in (-1, 1):
                    b = a + s * 0.6
                    p.line([(ca * r, sa * r), (ca * r + math.cos(b) * 0.18, sa * r + math.sin(b) * 0.18)], w=0.03)
    elif name == "mirror":
        p.ellipse(0, -0.1, 0.55, 0.78, fill=A(p.c2, 40), w=0.06)
        p.line([(0, 0.68), (0, 0.95)], w=0.06); p.line([(-0.3, 0.95), (0.3, 0.95)], w=0.06)
        c = min(1, u * 2) if q.get("crack") else 0
        if c:
            for a in (0.3, 1.4, 2.5, 3.6, 4.9):
                p.line([(0.05, -0.2), (0.05 + math.cos(a) * 0.5 * c, -0.2 + math.sin(a) * 0.7 * c)], w=0.02, col=2)
    elif name == "gift":
        p.rect(-0.65, -0.2, 0.65, 0.8, fill="dark", w=0.05)
        p.rect(-0.75, -0.42, 0.75, -0.2, fill="dark", w=0.05)
        p.line([(0, -0.42), (0, 0.8)], w=0.07, col=2)
        for s in (-1, 1): p.ellipse(s * 0.22, -0.58, 0.22, 0.14, w=0.05, col=2)
    elif name == "calendar":
        p.rect(-0.75, -0.62, 0.75, 0.78, r=0.06, fill="dark", w=0.05)
        p.rect(-0.75, -0.62, 0.75, -0.35, r=0.06, fill=A(p.c, 160), w=0.05)
        for x in (-0.4, 0.4): p.line([(x, -0.8), (x, -0.5)], w=0.06, col=2)
        for r in range(4):
            for c in range(5):
                x, y = -0.56 + c * 0.28, -0.18 + r * 0.25
                p.dot(x, y, 0.045, col=2)
        p.circle(0.28, 0.32, 0.13, w=0.035)
    elif name == "laugh":
        pts = curve(lambda a: (0.7 * math.cos(a), 0.85 * math.sin(a) * (0.9 if math.sin(a) < 0 else 1)), 0, 2 * math.pi, 40)
        p.poly(pts, fill="dark")
        for s in (-1, 1): p.arc(s * 0.3, -0.15, 0.16, 0.12, 200, 340, w=0.05, col=2)
        p.poly(curve(lambda a: (0.38 * math.cos(a), 0.2 + 0.3 * math.sin(a)), 0, math.pi, 16), fill=(0, 0, 0, 255), w=0.04, col=2)
    elif name == "shield":
        p.poly([(0, -0.88), (0.7, -0.6), (0.62, 0.15), (0, 0.9), (-0.62, 0.15), (-0.7, -0.6)], fill=A(p.c, 60), w=0.06)
        p.line([(0, -0.6), (0, 0.6)], w=0.03, col=2)
    elif name == "magnifier":
        p.circle(-0.15, -0.15, 0.5, fill=A(p.c2, 30), w=0.07)
        p.line([(0.22, 0.22), (0.8, 0.8)], w=0.12)
    elif name == "ear":
        p.poly(curve(lambda a: (0.45 * math.cos(a), -0.05 + 0.75 * math.sin(a)), -math.pi * 0.6, math.pi * 0.8, 30), fill="dark", w=0.05)
        p.arc(0.0, -0.1, 0.22, 0.38, 200, 60, w=0.04, col=2)
        for i in range(3): p.arc(0.55, 0, 0.12 + i * 0.13, 0.25 + i * 0.13, 300, 60, w=0.025, col=A(p.c, 200 - i * 50))
    elif name == "scale":
        tilt = math.sin(t * 1.5) * 0.15 * (1 - u)
        p.line([(0, 0.85), (0, -0.7)], w=0.05, col=2); p.line([(-0.4, 0.85), (0.4, 0.85)], w=0.05, col=2)
        lx, ly, rx, ry = -0.7, -0.6 + tilt, 0.7, -0.6 - tilt
        p.line([(lx, ly), (rx, ry)], w=0.05)
        for (x, y) in ((lx, ly), (rx, ry)):
            p.line([(x, y), (x - 0.22, y + 0.45)], w=0.015, col=2); p.line([(x, y), (x + 0.22, y + 0.45)], w=0.015, col=2)
            p.arc(x, y + 0.45, 0.25, 0.12, 0, 180, w=0.05)
    elif name == "sprout":
        g = min(1, 0.2 + u * 1.3)
        p.line([(-0.8, 0.7), (0.8, 0.7)], w=0.04, col=2)
        p.line([(0, 0.7), (0, 0.7 - 0.9 * g)], w=0.045, col=(130, 190, 110, 255))
        for s in (-1, 1):
            p.poly([(0, 0.7 - 0.8 * g), (s * 0.45 * g, 0.7 - 1.05 * g), (s * 0.1 * g, 0.7 - 0.65 * g)], fill=(110, 170, 95, 255), stroke=False)
    elif name == "anchor":
        p.circle(0, -0.7, 0.13, w=0.05); p.line([(0, -0.57), (0, 0.8)], w=0.07); p.line([(-0.35, -0.35), (0.35, -0.35)], w=0.06)
        p.arc(0, 0.25, 0.65, 0.55, 20, 160, w=0.07)
    elif name == "figure":
        p.poly(fig_pts(q.get("s", 0.95)), fill="dark", w=0.03)
    elif name == "crowd":
        alone = q.get("alone", False)
        for i, (x, s) in enumerate([(-0.55, 0.42), (-0.2, 0.48), (0.15, 0.44)]):
            p.poly(fig_pts(s, x, 0.35), fill=(40, 40, 44, 255), w=0.02, col=A(p.c2, 120))
        p.poly(fig_pts(0.55 if alone else 0.46, 0.65 if alone else 0.48, 0.3), fill="dark", w=0.035)
    elif name == "spotlight":
        p.poly([(-0.12, -0.95), (0.12, -0.95), (0.55, 0.85), (-0.55, 0.85)], fill=A(p.c, 50), stroke=False)
        p.ellipse(0, 0.85, 0.55, 0.1, fill=A(p.c, 90), stroke=False)
        p.poly(fig_pts(0.42, 0, 0.42), fill="dark", w=0.025)
    elif name == "puppet":
        cut = q.get("cut", 0)
        p.line([(-0.55, -0.85), (0.55, -0.85)], w=0.05); p.line([(0, -0.95), (0, -0.7)], w=0.05)
        ends = [(-0.5, -0.85, -0.38, 0.02), (0.5, -0.85, 0.38, 0.02), (-0.2, -0.85, -0.15, -0.22), (0.2, -0.85, 0.15, -0.22)]
        fall = min(1, u * 2) if cut else 0
        for i, (x0, y0, x1, y1) in enumerate(ends):
            if i < cut - 1 or (i == cut - 1 and fall >= 1):
                p.line([(x0, y0), (x0 + (x1 - x0) * 0.25, y0 + (y1 - y0) * 0.25)], w=0.012, col=2)
            else:
                p.line([(x0, y0), (x1, y1)], w=0.012, col=2)
        p.poly(fig_pts(0.42, 0, 0.45), fill="dark", w=0.025)
    elif name == "thread":
        br = q.get("broken", True)
        g = min(1, u * 2) * 0.25 if br else 0
        p.dot(-0.85, 0, 0.08, col=2); p.dot(0.85, 0, 0.08, col=2)
        p.line([(-0.85, 0), (-0.4, 0.05), (-0.05 - g, 0.1 + g)], w=0.025)
        p.line([(0.05 + g, 0.1 + g), (0.4, 0.05), (0.85, 0)], w=0.025)
    elif name == "envelope":
        p.rect(-0.8, -0.5, 0.8, 0.55, r=0.05, fill="dark", w=0.05)
        p.line([(-0.8, -0.5), (0, 0.1), (0.8, -0.5)], w=0.04, col=2)
    elif name == "battery":
        lvl = max(0.08, 0.7 * (1 - u))
        p.rect(-0.75, -0.38, 0.65, 0.38, r=0.08, fill="dark", w=0.06)
        p.rect(0.65, -0.15, 0.8, 0.15, r=0.03, fill=A(p.c, 255), stroke=False)
        p.rect(-0.63, -0.26, -0.63 + 1.16 * lvl, 0.26, r=0.04, fill=(210, 60, 50, 255) if lvl < 0.25 else A(p.c, 220), stroke=False)
    elif name == "seal":
        pts = curve(lambda a: ((0.7 + 0.06 * math.sin(a * 9)) * math.cos(a), (0.7 + 0.06 * math.sin(a * 9)) * math.sin(a)), 0, 2 * math.pi, 60)
        p.poly(pts, fill=(140, 20, 25, 255), w=0.03, col=(180, 40, 40, 255))
        p.circle(0, 0, 0.45, w=0.035, col=(90, 10, 15, 255))
        p.poly([(0, -0.3), (0.09, -0.08), (0.3, -0.08), (0.12, 0.06), (0.19, 0.28), (0, 0.14), (-0.19, 0.28), (-0.12, 0.06), (-0.3, -0.08), (-0.09, -0.08)], fill=(90, 10, 15, 255), stroke=False)
    elif name == "exit":
        p.rect(-0.45, -0.85, 0.45, 0.85, fill="dark", w=0.05)
        p.line([(-0.95, 0.0), (-0.55, 0.0)], w=0.06, col=2); p.line([(-0.72, -0.15), (-0.55, 0.0), (-0.72, 0.15)], w=0.06, col=2)
        p.dot(0.3, 0.05, 0.05)
    elif name == "moon":
        p.circle(0, 0, 0.7, fill=A(p.c2, 230), stroke=False)
        p.circle(0.3, -0.18, 0.62, fill=p.dark, stroke=False)
    elif name == "footprints":
        n = int(1 + u * 6)
        for i in range(min(n, 6)):
            x = (-0.2 if i % 2 else 0.2); y = 0.8 - i * 0.32
            p.ellipse(x, y, 0.11, 0.17, fill=A(p.c, 200), stroke=False); p.ellipse(x, y - 0.2, 0.07, 0.06, fill=A(p.c, 200), stroke=False)
    elif name == "wall":
        for r in range(6):
            for c in range(-1, 4):
                x = -0.9 + c * 0.6 + (0.3 if r % 2 else 0)
                y = -0.8 + r * 0.28
                p.rect(max(-0.9, x), y, min(0.9, x + 0.56), y + 0.24, fill="dark", w=0.025)
    elif name == "megaphone":
        p.poly([(-0.6, -0.15), (0.5, -0.55), (0.5, 0.55), (-0.6, 0.15)], fill="dark", w=0.05)
        p.rect(-0.8, -0.18, -0.6, 0.18, fill="dark", w=0.04)
        for i in range(3): p.arc(0.55, 0, 0.18 + i * 0.15, 0.3 + i * 0.15, 300, 60, w=0.03, col=A(p.c2, 220 - i * 60))
    elif name == "bust":
        p.ellipse(0, -0.45, 0.25, 0.32, fill="dark", w=0.03)
        p.poly(curve(lambda a: (0.75 * math.cos(a), 0.9 - 0.75 * math.sin(a)), 0, math.pi, 24), fill="dark", w=0.03)
    elif name == "brain":
        p.poly(curve(lambda a: (0.8 * math.cos(a) * (1 + 0.06 * math.sin(a * 7)), -0.05 + 0.6 * math.sin(a) * (1 + 0.06 * math.sin(a * 9))), 0, 2 * math.pi, 60), fill="dark", w=0.05)
        p.line([(0, -0.6), (0.05, -0.2), (-0.05, 0.1), (0, 0.5)], w=0.03, col=2)
        p.arc(-0.4, -0.1, 0.2, 0.15, 180, 360, w=0.03, col=2); p.arc(0.4, 0.1, 0.2, 0.15, 0, 180, w=0.03, col=2)
    elif name == "gavel":
        p.rect(-0.7, -0.75, 0.1, -0.35, r=0.06, fill="dark", w=0.05)
        p.line([(-0.3, -0.35), (0.6, 0.6)], w=0.08)
        p.rect(-0.6, 0.65, 0.6, 0.85, r=0.03, fill="dark", w=0.04, col=2)
    elif name == "flag":
        wv = lambda x: 0.07 * math.sin(x * 5 + t * 5)
        p.line([(-0.6, -0.9), (-0.6, 0.95)], w=0.05, col=2)
        p.poly([(-0.6 + x, -0.85 + wv(x)) for x in [i / 10 * 1.3 for i in range(11)]] + [(-0.6 + x, -0.15 + wv(x)) for x in [i / 10 * 1.3 for i in range(10, -1, -1)]], fill=(200, 30, 40, 255), w=0.02, col=(240, 70, 70, 255))
    else:
        raise KeyError(name)
