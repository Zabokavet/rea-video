"""Cinematic silhouette kit: golden-hour skies, parallax landscapes, rim-lit figures, animals, props, light effects."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
M = 150                      # parallax margin each side
SW = W + 2 * M               # static layer width
K = 2                        # supersampling for static layers
DARK = (16, 11, 18)

SKIES = {
    "dawn":   dict(st=[(0, (26, 26, 72)), (.30, (104, 66, 118)), (.47, (226, 128, 96)), (.58, (255, 196, 128)), (.62, (255, 222, 170))], sun=(255, 236, 190), rim=(255, 200, 130), dust=(255, 214, 150)),
    "golden": dict(st=[(0, (58, 42, 84)), (.28, (176, 92, 78)), (.46, (246, 160, 78)), (.58, (255, 210, 130)), (.62, (255, 232, 180))], sun=(255, 244, 205), rim=(255, 206, 120), dust=(255, 220, 140)),
    "dusk":   dict(st=[(0, (14, 16, 48)), (.30, (78, 38, 92)), (.47, (200, 84, 84)), (.58, (246, 146, 86)), (.62, (255, 186, 120))], sun=(255, 214, 160), rim=(255, 160, 100), dust=(255, 180, 130)),
    "night":  dict(st=[(0, (4, 6, 20)), (.40, (14, 22, 54)), (.58, (36, 48, 92)), (.62, (52, 64, 110))], sun=(225, 232, 255), rim=(170, 190, 255), dust=(200, 210, 255)),
    "storm":  dict(st=[(0, (16, 18, 26)), (.35, (44, 46, 60)), (.55, (86, 84, 96)), (.62, (112, 106, 112))], sun=(220, 220, 230), rim=(190, 200, 220), dust=(200, 200, 210)),
    "grey":   dict(st=[(0, (52, 56, 68)), (.40, (104, 106, 118)), (.58, (150, 148, 152)), (.62, (172, 168, 168))], sun=(240, 236, 226), rim=(230, 226, 214), dust=(220, 220, 225)),
    "noon":   dict(st=[(0, (96, 120, 160)), (.35, (186, 160, 130)), (.52, (240, 198, 136)), (.62, (255, 226, 170))], sun=(255, 250, 225), rim=(255, 226, 160), dust=(255, 230, 170)),
    "cell":   dict(st=[(0, (18, 14, 14)), (.6, (36, 28, 24)), (1, (24, 18, 16))], sun=(255, 226, 170), rim=(255, 200, 130), dust=(255, 220, 160)),
    "room":   dict(st=[(0, (30, 18, 12)), (.6, (62, 36, 20)), (1, (34, 20, 12))], sun=(255, 200, 120), rim=(255, 180, 100), dust=(255, 200, 130)),
}


def mix(a, b, x): return tuple(int(a[i] + (b[i] - a[i]) * x) for i in range(3))
def rgba(c, a=255): return (int(c[0]), int(c[1]), int(c[2]), int(a))
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def vgrad(stops, size):
    h = size[1]; ys = np.linspace(0, 1, h); out = np.zeros((h, 3), np.float32)
    for c in range(3): out[:, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
    return Image.fromarray(np.repeat(out[:, None, :], size[0], axis=1).astype(np.uint8), "RGB").convert("RGBA")


def radial(size, cx, cy, r, color, alpha, power=2.0, ry=None):
    y, x = np.ogrid[0:size[1], 0:size[0]]
    d = np.sqrt(((x - cx) / r) ** 2 + ((y - cy) / (ry or r)) ** 2)
    a = (np.clip(1 - d, 0, 1) ** power * alpha * 255).astype(np.uint8)
    out = np.zeros((size[1], size[0], 4), np.uint8); out[..., :3] = color[:3]; out[..., 3] = a
    return Image.fromarray(out, "RGBA")


def ridge(seed, n, amp, rough=0.55):
    """1-D midpoint displacement, values ~[-1,1]*amp, length n+1."""
    r = random.Random(seed); pts = [0.0] * (n + 1); pts[0] = r.uniform(-.5, .5); pts[n] = r.uniform(-.5, .5)
    step, sc = n, 1.0
    while step > 1:
        half = step // 2
        for i in range(half, n, step): pts[i] = (pts[i - half] + pts[i + half]) / 2 + r.uniform(-1, 1) * sc
        step = half; sc *= rough
    return [p * amp for p in pts]


class Layer:
    """A static, supersampled layer of size SW x H in stage coordinates (x from -M)."""
    def __init__(self):
        self.im = Image.new("RGBA", (SW * K, H * K)); self.d = ImageDraw.Draw(self.im)
    def P(self, x, y): return ((x + M) * K, y * K)
    def poly(self, pts, fill): self.d.polygon([self.P(x, y) for x, y in pts], fill=rgba(fill) if len(fill) == 3 else fill)
    def ell(self, x0, y0, x1, y1, fill): self.d.ellipse([*self.P(x0, y0), *self.P(x1, y1)], fill=rgba(fill) if len(fill) == 3 else fill)
    def rect(self, x0, y0, x1, y1, fill): self.d.rectangle([*self.P(x0, y0), *self.P(x1, y1)], fill=rgba(fill) if len(fill) == 3 else fill)
    def line(self, pts, fill, w): self.d.line([self.P(x, y) for x, y in pts], fill=rgba(fill) if len(fill) == 3 else fill, width=int(w * K), joint="curve")
    def gpoly(self, pts, top, bot, y0, y1):
        m = Image.new("L", self.im.size); ImageDraw.Draw(m).polygon([self.P(x, y) for x, y in pts], fill=255)
        g = vgrad([(0, top), (max(0.0, y0 / H), top), (min(1.0, y1 / H), bot), (1, bot)], self.im.size)
        self.im.paste(g, (0, 0), m)
    def done(self, blur=0):
        im = self.im.resize((SW, H), Image.LANCZOS)
        return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


# ---------------- shapes for actors (local coords: feet at 0,0; up is -y) ----------------
def person_shapes(h, pose):
    """Profile silhouette in a robe. pose: face(1/-1), walk(phase), kneel, sit, lean(deg), fem, old, head, arms, elbow,
    staff, sword, spear, shield, carry, cloak, bow(deg forward bend of upper body)."""
    f = pose.get("face", 1); ph = pose.get("walk"); kneel = pose.get("kneel", 0.0); sit = pose.get("sit", 0.0)
    fem = pose.get("fem", False); age = pose.get("old", 0.0)
    lean = math.radians(pose.get("lean", 0) + age * 10 + pose.get("bow", 0))
    bob = (abs(math.sin(ph)) * 0.012 * h) if ph is not None else 0
    drop = kneel * 0.27 * h + sit * 0.24 * h
    hip = -0.48 * h + drop
    def T(x, y, upper=True):          # local (facing right, units of h) -> shapes coords
        X, Y = x * h, y * h + (drop if upper else 0) - (bob if upper else 0)
        if upper and lean:
            dy = Y - hip
            X, Y = X + math.sin(lean) * -dy, hip + dy * math.cos(lean)
        return (X * f, Y)
    S = []
    sway = (math.sin(ph) * 0.025) if ph is not None else pose.get("wind", 0) * 0.03
    hw = 0.175 if fem else 0.155
    back = [(0.03, -0.855), (-0.035, -0.85), (-0.095, -0.815), (-0.122, -0.775), (-0.125, -0.70), (-0.112, -0.60), (-0.10, -0.50)]
    front = [(0.09, -0.50), (0.100, -0.60), (0.112, -0.68), (0.110, -0.76), (0.085, -0.81), (0.045, -0.845)]
    if kneel > 0.5:
        lower = [(-0.13, -0.45), (-0.17, -0.20), (-0.20, -0.02), (-0.02, 0.0), (0.18, 0.0), (0.25, -0.05), (0.22, -0.20), (0.12, -0.32)]
        robe = [T(*p) for p in back] + [T(x, y + 0.27, False) if y > -0.46 else T(x, y) for x, y in lower] + [T(*p) for p in front[1:]]
        robe = [T(*p) for p in back] + [(x * f, y) for x, y in [(-0.13 * h, -0.22 * h), (-0.19 * h, -0.08 * h), (-0.2 * h, 0), (0.24 * h, 0), (0.27 * h, -0.06 * h), (0.22 * h, -0.17 * h)]] + [T(*p) for p in front]
    elif sit > 0.5:
        robe = [T(*p) for p in back] + [(x * f, y) for x, y in [(-0.12 * h, -0.25 * h), (-0.10 * h, -0.2 * h), (0.24 * h, -0.22 * h), (0.27 * h, -0.17 * h), (0.25 * h, 0), (0.15 * h, 0), (0.15 * h, -0.13 * h), (0.10 * h, -0.17 * h)]] + [T(*p) for p in front]
    else:
        lower = [(-0.115, -0.35), (-hw + sway * 0.5, -0.12), (-hw - 0.01 + sway, 0.0), (0.0 + sway * 0.6, 0.008), (hw + sway, 0.0), (hw - 0.02 + sway * 0.5, -0.12), (0.10, -0.35)]
        robe = [T(*p) for p in back] + [(x * h * f, y * h) for x, y in lower] + [T(*p) for p in front]
    S.append(("poly", robe))
    if kneel < 0.5 and sit < 0.5:
        for k in (-1, 1):
            q = ph + (0 if k > 0 else math.pi) if ph is not None else None
            off = (math.sin(q) * 0.07) if q is not None else k * 0.045
            lift = max(0, math.cos(q)) * 0.02 if q is not None else 0
            S.append(("ell", ((off - 0.02) * h * f, (-0.022 - lift) * h, (off + 0.075) * h * f, (0.004 - lift) * h)))
    # head (profile with nose and chin)
    hx, hy = T(0.012, -0.915); hr = 0.058 * h
    S.append(("circle", (hx, hy, hr)))
    S.append(("poly", [T(0.055, -0.935), T(0.083, -0.905), T(0.062, -0.895), T(0.060, -0.875), T(0.040, -0.858), T(0.0, -0.86)]))
    S.append(("poly", [T(-0.03, -0.875), T(0.035, -0.875), T(0.045, -0.83), T(-0.045, -0.83)]))
    head = pose.get("head", "cloth")
    if head in ("cloth", "veil", "hood"):
        tail = {"cloth": -0.74, "veil": -0.55, "hood": -0.70}[head]
        S.append(("poly", [T(0.050, -0.955), T(0.035, -0.978), T(-0.01, -0.99), T(-0.055, -0.975), T(-0.08, -0.93), T(-0.095, -0.85),
                           T(-0.125, tail + 0.02), T(-0.10, tail), T(-0.06, -0.80), T(-0.02, -0.86), T(0.02, -0.93)]))
        if head == "cloth":
            S.append(("poly", [T(0.05, -0.955), T(0.06, -0.94), T(-0.07, -0.925), T(-0.075, -0.94)]))
    elif head == "crown":
        S.append(("poly", [T(-0.05, -0.95), T(-0.055, -1.0), T(-0.03, -0.98), T(-0.005, -1.02), T(0.02, -0.98), T(0.045, -1.0), T(0.05, -0.95)]))
    elif head == "helmet":
        S.append(("poly", [T(0.06, -0.92), T(0.05, -0.96), T(0.0, -0.985), T(-0.06, -0.965), T(-0.075, -0.90), T(-0.05, -0.86)]))
        S.append(("poly", [T(-0.02, -0.98), T(-0.06, -1.06), T(-0.11, -1.0), T(-0.07, -0.96)]))
    if age > 0.3 or head == "beard":
        S.append(("poly", [T(0.055, -0.885), T(0.075, -0.86), T(0.05, -0.80), T(0.015, -0.79), T(0.0, -0.84)]))
    # arms: angles in degrees from straight down, + is forward
    arms = pose.get("arms", (12, -8) if ph is None else (28 * math.sin(ph), -28 * math.sin(ph)))
    elb = pose.get("elbow", (18, 18))
    hands = []
    for k in (1, 0):  # back arm first
        ang, eb = arms[k], elb[k]
        sx, sy = T(0.0 + (0.01 if k == 0 else -0.01), -0.775)
        a1 = math.radians(ang) + (lean if True else 0); a2 = math.radians(ang + eb) + lean
        ex, ey = sx + math.sin(a1) * 0.175 * h * f, sy + math.cos(a1) * 0.175 * h
        wx, wy = ex + math.sin(a2) * 0.155 * h * f, ey + math.cos(a2) * 0.155 * h
        S.append(("line", [(sx, sy), (ex, ey)], 0.07 * h))
        px, py = -(wy - ey), (wx - ex); n = math.hypot(px, py) or 1; px, py = px / n, py / n
        S.append(("poly", [(ex + px * 0.034 * h, ey + py * 0.034 * h), (wx + px * 0.045 * h, wy + py * 0.045 * h), (wx - px * 0.045 * h, wy - py * 0.045 * h), (ex - px * 0.034 * h, ey - py * 0.034 * h)]))
        hx2, hy2 = wx + math.sin(a2) * 0.03 * h * f, wy + math.cos(a2) * 0.03 * h
        S.append(("circle", (hx2, hy2, 0.024 * h)))
        hands.insert(0, (hx2, hy2)) if k == 0 else hands.append((hx2, hy2))
    hands = [hands[0], hands[1]] if len(hands) == 2 else hands
    st = pose.get("staff")
    if st:
        wx, wy = hands[0]
        S.append(("line", [(wx + 0.01 * h * f, wy - 0.33 * h), (wx - 0.005 * h * f, -0.005 * h)], 0.022 * h))
        if st == "crook":
            cx, cy = wx + 0.06 * h * f, wy - 0.33 * h
            S.append(("arc", (cx - 0.05 * h, cy - 0.05 * h, cx + 0.05 * h, cy + 0.05 * h), 180, 360, 0.022 * h))
    if pose.get("sword") is not None:
        wx, wy = hands[0]; a = math.radians(pose["sword"])
        S.append(("line", [(wx, wy), (wx + math.sin(a) * 0.42 * h * f, wy - math.cos(a) * 0.42 * h)], 0.02 * h))
        S.append(("line", [(wx - 0.045 * h * math.cos(a) * f, wy - 0.045 * h * math.sin(a)), (wx + 0.045 * h * math.cos(a) * f, wy + 0.045 * h * math.sin(a))], 0.02 * h))
    if pose.get("spear"):
        wx, wy = hands[0]
        S.append(("line", [(wx - 0.01 * h * f, wy + 0.28 * h), (wx + 0.02 * h * f, wy - 0.72 * h)], 0.015 * h))
        S.append(("poly", [(wx + 0.002 * h * f, wy - 0.72 * h), (wx + 0.022 * h * f, wy - 0.84 * h), (wx + 0.04 * h * f, wy - 0.72 * h)]))
    if pose.get("shield"):
        wx, wy = hands[1]
        S.append(("ell", (wx - 0.09 * h, wy - 0.13 * h, wx + 0.09 * h, wy + 0.1 * h)))
    car = pose.get("carry")
    if car == "jar":
        wx, wy = hands[0]; S += jar_shapes(wx + 0.03 * h * f, wy + 0.06 * h, 0.16 * h)
    elif car == "jar_head":
        S += jar_shapes(hx, hy - hr * 1.9, 0.2 * h)
    elif car == "jars":
        wx, wy = hands[0]; S += jar_shapes(wx + 0.03 * h * f, wy + 0.06 * h, 0.15 * h); S += jar_shapes(hx - 0.02 * h * f, hy - hr * 1.9, 0.18 * h)
    elif car == "bucket":
        wx, wy = hands[0]
        S.append(("poly", [(wx - 0.05 * h, wy + 0.03 * h), (wx + 0.05 * h, wy + 0.03 * h), (wx + 0.04 * h, wy + 0.13 * h), (wx - 0.04 * h, wy + 0.13 * h)]))
        S.append(("arc", (wx - 0.05 * h, wy - 0.02 * h, wx + 0.05 * h, wy + 0.08 * h), 180, 360, 0.008 * h))
    elif car == "scroll":
        (ax, ay), (bx, by) = hands
        S.append(("line", [(ax, ay), (bx, by)], 0.045 * h))
    elif car == "stone":
        wx, wy = hands[0]
        S.append(("poly", [(wx - 0.07 * h, wy - 0.06 * h), (wx + 0.07 * h, wy - 0.07 * h), (wx + 0.08 * h, wy + 0.03 * h), (wx - 0.07 * h, wy + 0.04 * h)]))
    elif car == "sticks":
        wx, wy = hands[0]
        for j in range(4): S.append(("line", [(wx - 0.13 * h * f, wy + 0.01 * h + j * 0.012 * h), (wx + 0.15 * h * f, wy - 0.03 * h + j * 0.012 * h)], 0.012 * h))
    elif car == "loaf":
        wx, wy = hands[0]
        S.append(("ell", (wx - 0.06 * h, wy - 0.05 * h, wx + 0.06 * h, wy + 0.01 * h)))
    elif car == "small_jar":
        wx, wy = hands[0]; S += jar_shapes(wx + 0.02 * h * f, wy - 0.02 * h, 0.09 * h)
    if pose.get("cloak"):
        c = pose["cloak"]
        S.append(("poly", [T(-0.09, -0.80), T(-0.12, -0.70), ((-0.20 - c * 0.22) * h * f, (-0.30 - c * 0.12) * h), ((-0.17 - c * 0.30) * h * f, (-0.05 - c * 0.05) * h), (-0.12 * h * f, -0.02 * h)]))
    return S


def jar_shapes(cx, cy, s):
    return [("poly", [(cx - 0.18 * s, cy - 0.5 * s), (cx + 0.18 * s, cy - 0.5 * s), (cx + 0.14 * s, cy - 0.38 * s), (cx + 0.42 * s, cy - 0.1 * s),
                      (cx + 0.38 * s, cy + 0.3 * s), (cx + 0.18 * s, cy + 0.5 * s), (cx - 0.18 * s, cy + 0.5 * s), (cx - 0.38 * s, cy + 0.3 * s),
                      (cx - 0.42 * s, cy - 0.1 * s), (cx - 0.14 * s, cy - 0.38 * s)]),
            ("rect", (cx - 0.24 * s, cy - 0.56 * s, cx + 0.24 * s, cy - 0.47 * s))]


def sheep_shapes(s, ph=None, face=1, graze=0.0):
    S = []; b = abs(math.sin(ph)) * 0.02 * s if ph is not None else 0
    for j, (x, y, r) in enumerate([(-0.25, -0.42, 0.2), (0, -0.47, 0.22), (0.25, -0.42, 0.2), (-0.12, -0.32, 0.22), (0.14, -0.32, 0.22), (-0.32, -0.3, 0.16), (0.3, -0.3, 0.16)]):
        S.append(("circle", (x * s * face, y * s - b, r * s)))
    for k, lx in enumerate((-0.25, -0.12, 0.14, 0.27)):
        sw = math.sin(ph + k * 1.7) * 0.04 * s if ph is not None else 0
        S.append(("line", [(lx * s * face, -0.2 * s), (lx * s * face + sw, 0)], 0.05 * s))
    hy = -0.4 * s + graze * 0.3 * s
    S.append(("ell", (0.36 * s * face - 0.1 * s, hy - 0.08 * s - b, 0.36 * s * face + 0.12 * s + 0.08 * s * face, hy + 0.1 * s - b)))
    S.append(("ell", (0.38 * s * face - 0.08 * s * face - 0.04 * s, hy - 0.1 * s - b, 0.38 * s * face - 0.08 * s * face + 0.04 * s, hy - 0.02 * s - b)))
    return S


def eagle_shapes(s, flap, face=1):
    """Soaring eagle seen from below, wings spread. flap in [-1,1] lifts the wing tips."""
    S = [("ell", (-0.07 * s, -0.16 * s, 0.07 * s, 0.17 * s)), ("circle", (0, -0.2 * s, 0.05 * s)),
         ("poly", [(-0.02 * s, -0.24 * s), (0.02 * s, -0.24 * s), (0.0, -0.29 * s)]),
         ("poly", [(-0.055 * s, 0.12 * s), (0.055 * s, 0.12 * s), (0.13 * s, 0.37 * s), (0.04 * s, 0.4 * s), (-0.04 * s, 0.4 * s), (-0.13 * s, 0.37 * s)])]
    lift = flap * 0.22
    for sd in (-1, 1):
        def P(x, y): return (sd * x * s, (y - lift * x * x * 1.1) * s)
        pts = [P(0.04, -0.09), P(0.25, -0.13), P(0.5, -0.12), P(0.72, -0.08), P(0.9, -0.03), P(1.0, 0.02),
               P(0.97, 0.05), P(0.9, 0.04), P(0.93, 0.09), P(0.85, 0.08), P(0.86, 0.13), P(0.78, 0.11), P(0.78, 0.16), P(0.7, 0.13),
               P(0.6, 0.15), P(0.45, 0.16), P(0.3, 0.14), P(0.15, 0.1), P(0.05, 0.08)]
        S.append(("poly", pts))
    return S


def donkey_shapes(s, ph=None, face=1, packs=True):
    S = []; f = face; b = abs(math.sin(ph)) * 0.015 * s if ph is not None else 0
    S.append(("ell", (-0.45 * s, -0.62 * s - b, 0.4 * s, -0.3 * s - b)))
    S.append(("poly", [(0.25 * s * f, -0.55 * s - b), (0.42 * s * f, -0.9 * s - b), (0.56 * s * f, -0.95 * s - b), (0.66 * s * f, -0.72 * s - b), (0.58 * s * f, -0.66 * s - b),
                       (0.45 * s * f, -0.72 * s - b), (0.38 * s * f, -0.42 * s - b)]))
    S.append(("poly", [(0.44 * s * f, -0.92 * s - b), (0.40 * s * f, -1.15 * s - b), (0.47 * s * f, -0.93 * s - b)]))
    S.append(("poly", [(0.49 * s * f, -0.94 * s - b), (0.50 * s * f, -1.16 * s - b), (0.54 * s * f, -0.93 * s - b)]))
    S.append(("line", [(-0.44 * s * f, -0.55 * s - b), (-0.56 * s * f, -0.3 * s)], 0.035 * s))
    for k, lx in enumerate((-0.35, -0.22, 0.18, 0.3)):
        sw = math.sin(ph + k * 1.6) * 0.06 * s if ph is not None else 0
        S.append(("line", [(lx * s * f, -0.36 * s - b), (lx * s * f + sw, 0)], 0.07 * s))
    if packs:
        S.append(("ell", (-0.32 * s, -0.86 * s - b, 0.12 * s, -0.52 * s - b)))
        S.append(("ell", (-0.40 * s, -0.66 * s - b, -0.08 * s, -0.36 * s - b)))
    return S


def tree_shapes(s, kind="olive", seed=1, wind=0.0, canopy=True):
    r = random.Random(seed); S = []
    if kind == "palm":
        top = (0.15 * s + wind * 0.05 * s, -1.0 * s)
        S.append(("line", [(0, 0), (0.08 * s, -0.5 * s), top], 0.06 * s))
        for j in range(7):
            a = -math.pi / 2 + (j - 3) * 0.55 + wind * 0.15
            pts = [top]
            for k in range(1, 6):
                d = k / 5 * 0.5 * s
                pts.append((top[0] + math.cos(a) * d, top[1] + math.sin(a) * d + (k / 5) ** 2 * 0.25 * s))
            S.append(("line", pts, 0.035 * s))
        return S
    if kind == "cypress":
        S.append(("poly", [(-0.12 * s, 0), (0, -1.1 * s), (0.12 * s, 0)]))
        S.append(("ell", (-0.14 * s, -0.75 * s, 0.14 * s, 0)))
        return S
    S.append(("poly", [(-0.07 * s, 0), (-0.04 * s, -0.3 * s), (-0.06 * s, -0.4 * s), (-0.2 * s, -0.62 * s), (-0.14 * s, -0.65 * s), (0.0, -0.46 * s), (0.14 * s, -0.68 * s),
                       (0.21 * s, -0.64 * s), (0.06 * s, -0.38 * s), (0.05 * s, -0.25 * s), (0.1 * s, 0)]))
    for (x0, y0, x1, y1, x2, y2) in ((-0.17, -0.63, -0.32, -0.8, -0.42, -0.82), (-0.17, -0.63, -0.12, -0.9, -0.16, -1.0), (0.17, -0.66, 0.36, -0.82, 0.46, -0.8),
                                      (0.17, -0.66, 0.12, -0.92, 0.18, -1.02), (0.0, -0.47, 0.02, -0.8, -0.02, -0.95)):
        S.append(("line", [(x0 * s, y0 * s), (x1 * s, y1 * s), (x2 * s, y2 * s)], 0.025 * s))
    if canopy:
        for j in range(9):
            x = r.uniform(-0.42, 0.42) * s + wind * 0.03 * s; y = r.uniform(-0.95, -0.6) * s; rr = r.uniform(0.14, 0.24) * s
            S.append(("ell", (x - rr * 1.3, y - rr * 0.8, x + rr * 1.3, y + rr * 0.8)))
    return S


def draw_shapes(d, S, ox, oy, k, fill):
    for sh in S:
        kind = sh[0]
        if kind == "poly": d.polygon([((x + ox) * k, (y + oy) * k) for x, y in sh[1]], fill=fill)
        elif kind == "circle":
            x, y, r = sh[1]; d.ellipse([(x + ox - r) * k, (y + oy - r) * k, (x + ox + r) * k, (y + oy + r) * k], fill=fill)
        elif kind == "ell":
            x0, y0, x1, y1 = sh[1]; d.ellipse([(min(x0, x1) + ox) * k, (min(y0, y1) + oy) * k, (max(x0, x1) + ox) * k, (max(y0, y1) + oy) * k], fill=fill)
        elif kind == "rect":
            x0, y0, x1, y1 = sh[1]; d.rectangle([(x0 + ox) * k, (y0 + oy) * k, (x1 + ox) * k, (y1 + oy) * k], fill=fill)
        elif kind == "line":
            pts = [((x + ox) * k, (y + oy) * k) for x, y in sh[1]]; w = max(1, int(sh[2] * k))
            d.line(pts, fill=fill, width=w, joint="curve")
            r = w / 2
            for px, py in (pts[0], pts[-1]): d.ellipse([px - r, py - r, px + r, py + r], fill=fill)
        elif kind == "arc":
            x0, y0, x1, y1 = sh[1]; d.arc([(x0 + ox) * k, (y0 + oy) * k, (x1 + ox) * k, (y1 + oy) * k], sh[2], sh[3], fill=fill, width=max(1, int(sh[4] * k)))


def bbox(S):
    xs, ys = [], []
    for sh in S:
        if sh[0] == "poly":
            for x, y in sh[1]: xs.append(x); ys.append(y)
        elif sh[0] == "circle":
            x, y, r = sh[1]; xs += [x - r, x + r]; ys += [y - r, y + r]
        elif sh[0] in ("ell", "rect", "arc"):
            x0, y0, x1, y1 = sh[1]; xs += [x0, x1]; ys += [y0, y1]
        elif sh[0] == "line":
            for x, y in sh[1]: xs += [x - sh[2], x + sh[2]]; ys += [y - sh[2], y + sh[2]]
    return min(xs), min(ys), max(xs), max(ys)


def stamp(img, S, x, y, col=DARK, rim=None, light=(1, -0.3), rimw=3.0, glow=0.0, alpha=1.0, k=2):
    """Draw shapes at frame position (x,y) with optional rim light toward `light` direction."""
    x0, y0, x1, y1 = bbox(S); pad = 8 + rimw * 2
    w, h = int(x1 - x0 + 2 * pad), int(y1 - y0 + 2 * pad)
    if w < 2 or h < 2 or x + x1 < -50 or x + x0 > W + 50: return
    lay = Image.new("RGBA", (w * k, h * k)); d = ImageDraw.Draw(lay)
    ox, oy = -x0 + pad, -y0 + pad
    if rim:
        lx, ly = light; n = math.hypot(lx, ly) or 1
        draw_shapes(d, S, ox + lx / n * rimw, oy + ly / n * rimw, k, rgba(rim))
    draw_shapes(d, S, ox, oy, k, rgba(col))
    lay = lay.resize((w, h), Image.BILINEAR if k == 2 else Image.LANCZOS)
    if rim and glow:
        g = Image.new("RGBA", (w, h)); dd = ImageDraw.Draw(g); g2 = Image.new("RGBA", (w * k, h * k)); d2 = ImageDraw.Draw(g2)
        draw_shapes(d2, S, ox, oy, k, rgba(rim, int(255 * glow)))
        g = g2.resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        img.alpha_composite(g, (int(x + x0 - pad), int(y + y0 - pad)))
    if alpha < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay, (int(x + x0 - pad), int(y + y0 - pad)))


# ---------------- stage ----------------
class Ctx:
    def __init__(self, img, t, u, T, pan, sky, stage):
        self.img, self.t, self.u, self.T, self.pan, self.sky, self.stage = img, t, u, T, pan, sky, stage
    def ox(self, depth): return -self.pan * depth
    @property
    def rim(self): return self.sky["rim"]
    @property
    def light(self): return self.stage.light


class Stage:
    def __init__(self, sky="golden", sun=(560, 1080), sun_r=70, horizon=1150, seed=1):
        self.skyname, self.sky = sky, SKIES[sky]; self.sun, self.sun_r, self.horizon, self.seed = sun, sun_r, horizon, seed
        self.items = []          # (depth, kind, payload)
        self.light = (1, -0.25)
        self.fx = []
        self.cache = {}

    def color_at(self, y):
        st = self.sky["st"]; p = y / H
        for (a, c1), (b, c2) in zip(st, st[1:]):
            if a <= p <= b: return mix(c1, c2, (p - a) / (b - a + 1e-9))
        return st[-1][1] if p > st[-1][0] else st[0][1]

    def haze(self, depth, base=DARK):
        """Silhouette colour for a depth: far layers fade into the horizon colour."""
        hc = self.color_at(self.horizon - 40)
        return mix(base, hc, max(0.0, min(0.85, (1 - depth) * 0.95)))

    # static builders ------------------------------------------------
    def static(self, depth, fn, blur=0):
        self.items.append((depth, "static", (fn, blur)))

    def dyn(self, depth, fn):
        self.items.append((depth, "dyn", fn))

    def build_sky(self):
        st = self.sky["st"]
        stops = [(p, c) for p, c in st] + [(1.0, st[-1][1])]
        im = vgrad(stops, (SW, H))
        if self.skyname not in ("cell", "room"):
            sx, sy = self.sun[0] + M, self.sun[1]
            im.alpha_composite(radial((SW, H), sx, sy, 1100, self.sky["sun"], 0.55, 1.6))
            im.alpha_composite(radial((SW, H), sx, sy, 380, self.sky["sun"], 0.6, 1.4))
            if self.sun_r:
                im.alpha_composite(radial((SW, H), sx, sy, self.sun_r * 1.25, self.sky["sun"], 1.0, 0.25))
            if self.skyname == "night":
                r = random.Random(self.seed); d = ImageDraw.Draw(im)
                for _ in range(260):
                    x, y = r.uniform(0, SW), r.uniform(0, self.horizon * 0.85); s = r.uniform(0.6, 2.0)
                    d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, int(r.uniform(80, 230) * (1 - y / self.horizon))))
        return im

    def build_clouds(self, n=7, y0=250, y1=900, alpha=0.55, seed=3):
        r = random.Random(seed); Lw = SW + 400
        lay = Image.new("RGBA", (Lw // 2, H // 2), rgba(self.color_at((y0 + y1) / 2), 0)); d = ImageDraw.Draw(lay)
        sx, sy = self.sun[0] + M + 200, self.sun[1]
        for _ in range(n):
            cx, cy = r.uniform(0, Lw), r.uniform(y0, y1); w = r.uniform(260, 620); h = w * r.uniform(0.12, 0.22)
            base = self.color_at(cy); dist = math.hypot(cx - sx, cy - sy) / 1200
            lit = mix(self.sky["sun"], base, min(1, dist + 0.25))
            for j in range(6):
                ex, ey = cx + r.uniform(-w / 2, w / 2), cy + r.uniform(-h / 2, h / 3); ew = r.uniform(w * 0.25, w * 0.5)
                col = mix(lit, mix(base, (40, 30, 50), 0.35), 0.5 if ey > cy else 0.1)
                d.ellipse([(ex - ew) / 2, (ey - ew * 0.3) / 2, (ex + ew) / 2, (ey + ew * 0.3) / 2], fill=rgba(col, int(255 * alpha)))
        return lay.filter(ImageFilter.GaussianBlur(9)).resize((Lw, H), Image.BILINEAR)

    def build_rays(self, n=14, alpha=0.16, spread=1.0):
        lay = Image.new("RGBA", (SW // 2, H // 2), rgba(self.sky["sun"], 0)); d = ImageDraw.Draw(lay)
        sx, sy = (self.sun[0] + M) / 2, self.sun[1] / 2; r = random.Random(self.seed + 9)
        for j in range(n):
            a = -math.pi / 2 + (j / (n - 1) - 0.5) * math.pi * 1.6 * spread + r.uniform(-0.05, 0.05)
            wa = r.uniform(0.02, 0.06); L = 2400
            d.polygon([(sx, sy), (sx + math.cos(a - wa) * L, sy + math.sin(a - wa) * L), (sx + math.cos(a + wa) * L, sy + math.sin(a + wa) * L)],
                      fill=rgba(self.sky["sun"], int(255 * alpha * r.uniform(0.5, 1))))
        return lay.resize((SW, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(18))

    def prepare(self):
        if "ready" in self.cache: return
        self.cache["sky"] = self.build_sky()
        self.cache["layers"] = []
        for depth, kind, pay in sorted(self.items, key=lambda x: x[0]):
            if kind == "static":
                fn, blur = pay; L = Layer(); fn(L, self); self.cache["layers"].append((depth, "static", L.done(blur)))
            else:
                self.cache["layers"].append((depth, "dyn", pay))
        self.cache["ready"] = True

    def render(self, t, u, T, pan=0.0, rise=0.0):
        self.prepare()
        img = self.cache["sky"].crop((M + int(pan * 0.05), 0, M + int(pan * 0.05) + W, H))
        ctx = Ctx(img, t, u, T, pan, self.sky, self)
        for depth, kind, pay in self.cache["layers"]:
            if kind == "static":
                x = int(M + pan * depth)
                img.alpha_composite(pay.crop((x, 0, x + W, H)))
            else:
                pay(ctx)
        for f in self.fx: f(ctx)
        return img


# ---------------- static builders (functions returning fn(L, stage)) ----------------
def mountains(base_y, amp, seed, depth, rough=0.55, col=None, snow=False):
    def fn(L, st):
        c = col or st.haze(depth)
        pts = ridge(seed, 64, amp, rough); n = len(pts) - 1
        poly = [(-M + i / n * SW, base_y - amp * 0.6 - p) for i, p in enumerate(pts)] + [(W + M, H), (-M, H)]
        if depth >= 0.3: L.poly([(x, y - 2) for x, y in poly], (*mix(st.sky["rim"], c, 0.4), 120))
        L.poly(poly, c)
    return fn


def dunes(base_y, amp, seed, depth, col=None, waves=3):
    def fn(L, st):
        c = col or st.haze(depth); r = random.Random(seed)
        ph = [r.uniform(0, 6) for _ in range(waves)]; fr = [r.uniform(0.6, 2.4) for _ in range(waves)]
        pts = []
        for i in range(101):
            x = -M + i / 100 * SW
            y = base_y - sum(math.sin(x / SW * 6.28 * fr[k] + ph[k]) * amp / (k + 1) for k in range(waves))
            pts.append((x, y))
        L.poly(pts + [(W + M, H), (-M, H)], c)
    return fn


def ground(base_y, depth=1.0, col=None, amp=10, seed=2, grass=1.0):
    def fn(L, st):
        c = col or st.haze(depth)
        pts = ridge(seed, 32, amp, 0.5); n = len(pts) - 1
        poly = [(-M + i / n * SW, base_y - p) for i, p in enumerate(pts)] + [(W + M, H), (-M, H)]
        if depth >= 0.7: L.poly([(x, y - 3) for x, y in poly], (*st.sky["rim"], 150))
        if depth >= 0.95:
            top = mix(c, st.color_at(st.horizon - 30), 0.22)
            L.gpoly(poly, top, mix(c, (0, 0, 0), 0.3), base_y - amp, base_y + 260)
        else:
            L.poly(poly, c)
        if grass:
            r = random.Random(seed + 1)
            for i in range(0, n * 6):
                x = -M + r.uniform(0, SW); j = min(n, max(0, int((x + M) / SW * n))); y = base_y - pts[j]
                hh = r.uniform(8, 26) * grass
                L.line([(x, y + 4), (x + r.uniform(-8, 8), y - hh)], c, 3)
    return fn


def path(x_far, y_far, w_far, x_near, w_near, depth=1.0, col=None, light=0.3):
    def fn(L, st):
        c = col or mix(st.haze(depth), st.color_at(st.horizon - 60), light)
        L.poly([(x_far - w_far / 2, y_far), (x_far + w_far / 2, y_far), (x_near + w_near / 2, H), (x_near - w_near / 2, H)], c)
    return fn


def trees(items, depth, kind="olive"):
    """items: list of (x, base_y, size, seed)."""
    def fn(L, st):
        c = st.haze(depth)
        for x, y, s, sd in items:
            for sh in tree_shapes(s, kind, sd):
                draw_static_shape(L, sh, x, y, c)
    return fn


def draw_static_shape(L, sh, x, y, c):
    k = sh[0]
    if k == "poly": L.poly([(px + x, py + y) for px, py in sh[1]], c)
    elif k == "circle":
        px, py, r = sh[1]; L.ell(px + x - r, py + y - r, px + x + r, py + y + r, c)
    elif k == "ell":
        x0, y0, x1, y1 = sh[1]; L.ell(min(x0, x1) + x, min(y0, y1) + y, max(x0, x1) + x, max(y0, y1) + y, c)
    elif k == "rect":
        x0, y0, x1, y1 = sh[1]; L.rect(x0 + x, y0 + y, x1 + x, y1 + y, c)
    elif k == "line":
        L.line([(px + x, py + y) for px, py in sh[1]], c, sh[2])


def shapes(S_list, depth, col=None):
    """Static arbitrary shapes: list of (shapes, x, y)."""
    def fn(L, st):
        c = col or st.haze(depth)
        for S, x, y in S_list:
            for sh in S: draw_static_shape(L, sh, x, y, c)
    return fn


def town(x0, x1, base_y, depth, seed=4, scale=1.0, windows=True, domes=2, towers=1, hill=0):
    def fn(L, st):
        c = st.haze(depth); r = random.Random(seed); x = x0
        if hill:
            cx, hw2 = (x0 + x1) / 2, (x1 - x0) / 2 + 220
            L.poly([(cx + hw2 * (i / 30 * 2 - 1), base_y + 4 - hill * math.cos((i / 30 * 2 - 1) * math.pi / 2) ** 1.5) for i in range(31)] + [(cx + hw2, base_y + 300), (cx - hw2, base_y + 300)], c)
        wins = []
        while x < x1:
            w = r.uniform(50, 110) * scale; h = r.uniform(50, 130) * scale
            yb = base_y - (hill * 0.85 * (1 - ((x + w / 2 - (x0 + x1) / 2) / ((x1 - x0) / 2 + 120)) ** 2) if hill else 0)
            L.rect(x, yb - h, x + w, yb + 5, c)
            if r.random() < 0.3: L.rect(x + w * 0.1, yb - h - 10 * scale, x + w * 0.9, yb - h, c)
            if windows:
                for _ in range(r.randint(0, 2)):
                    wx, wy = x + r.uniform(0.2, 0.7) * w, yb - r.uniform(0.3, 0.8) * h
                    wins.append((wx, wy, 7 * scale, 10 * scale))
            x += w * r.uniform(0.7, 1.0)
        for j in range(domes):
            cx = r.uniform(x0 + 60, x1 - 60); yb = base_y - (hill * 0.85 * (1 - ((cx - (x0 + x1) / 2) / ((x1 - x0) / 2 + 120)) ** 2) if hill else 0)
            R = r.uniform(40, 70) * scale; L.rect(cx - R, yb - 120 * scale, cx + R, yb, c); L.ell(cx - R, yb - 120 * scale - R, cx + R, yb - 120 * scale + R, c)
        for j in range(towers):
            cx = r.uniform(x0 + 40, x1 - 40); yb = base_y - (hill * 0.85 * (1 - ((cx - (x0 + x1) / 2) / ((x1 - x0) / 2 + 120)) ** 2) if hill else 0)
            tw = 34 * scale; th = r.uniform(180, 260) * scale
            L.rect(cx - tw, yb - th, cx + tw, yb, c)
            for k in range(-1, 2, 2): L.rect(cx + k * tw - (12 * scale if k > 0 else 0), yb - th - 16 * scale, cx + k * tw + (0 if k > 0 else 12 * scale), yb - th, c)
        if windows:
            glow = (255, 190, 100)
            for wx, wy, ww, wh in wins: L.rect(wx, wy, wx + ww, wy + wh, (*glow, 220))
    return fn


def city_wall(x0, x1, base_y, height, depth, built=1.0, gate=None, seed=5, blocks=True):
    def fn(L, st):
        c = st.haze(depth); r = random.Random(seed)
        top = []
        n = 40
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            hh = height * (built if i / n > 0.35 else 1.0) * (1 - (r.uniform(0, 0.35) if built < 1 and i / n > 0.35 else 0))
            top.append((x, base_y - hh))
        L.poly(top + [(x1, base_y + 5), (x0, base_y + 5)], c)
        if built >= 1:
            for i in range(int((x1 - x0) / 46)):
                cx = x0 + i * 46 + 10; L.rect(cx, base_y - height - 22, cx + 24, base_y - height + 2, c)
        if blocks:
            lc = mix(c, st.color_at(st.horizon - 100), 0.18)
            for row in range(int(height / 34)):
                y = base_y - row * 34 - 2
                for i in range(int((x1 - x0) / 70) + 1):
                    x = x0 + i * 70 + (35 if row % 2 else 0)
                    if x < x1 - 10 and y > top[min(n, max(0, int((x - x0) / (x1 - x0) * n)))][1] + 6:
                        L.line([(x, y), (x + 62, y)], lc, 2)
        if gate:
            gx, gw, gh = gate
            dk = mix(DARK, (0, 0, 0), 0.5)
            L.rect(gx - gw / 2, base_y - gh + gw / 2, gx + gw / 2, base_y + 5, dk); L.ell(gx - gw / 2, base_y - gh, gx + gw / 2, base_y - gh + gw, dk)
    return fn


def cliff(edge_x, top_y, side=1, depth=1.0, seed=6, col=None):
    """side=1: cliff mass on the left, edge at edge_x, drops to the right."""
    def fn(L, st):
        c = col or st.haze(depth); pts = ridge(seed, 16, 20, 0.6)
        if side > 0:
            poly = [(-M, top_y + 10)] + [(-M + (edge_x + M) * i / 16, top_y - pts[i]) for i in range(17)] + [(edge_x + 30, top_y + 120), (edge_x + 10, H), (-M, H)]
        else:
            poly = [(W + M, top_y + 10)] + [(W + M - (W + M - edge_x) * i / 16, top_y - pts[i]) for i in range(17)] + [(edge_x - 30, top_y + 120), (edge_x - 10, H), (W + M, H)]
        L.poly(poly, c)
    return fn


def valley_walls(depth, seed=7, gap=(380, 700), top=300, col=None):
    def fn(L, st):
        c = col or st.haze(depth); r = random.Random(seed)
        lp = [(-M, top)]; rp = [(W + M, top)]
        for i in range(1, 13):
            y = top + (H - top) * i / 12
            lp.append((gap[0] + r.uniform(-60, 40) - (12 - i) * 6, y)); rp.append((gap[1] + r.uniform(-40, 60) + (12 - i) * 6, y))
        L.poly(lp + [(-M, H)], c); L.poly(rp + [(W + M, H)], c)
    return fn


def sea(base_y, depth=0.6, col=None):
    def fn(L, st):
        top = st.color_at(base_y - 10); c = col or mix(top, (20, 20, 40), 0.35)
        for i in range(60):
            y = base_y + (H - base_y) * (i / 60) ** 1.6; y2 = base_y + (H - base_y) * ((i + 1) / 60) ** 1.6
            L.rect(-M, y, W + M, y2 + 1, mix(c, (8, 10, 24), i / 60 * 0.85))
    return fn


def interior(kind="room", window=(700, 520, 900, 820), bars=False):
    """Back wall with a bright window; light beams are added separately."""
    def fn(L, st):
        base = (44, 28, 18) if kind == "room" else (34, 30, 30)
        r = random.Random(11)
        L.rect(-M, 0, W + M, H, base)
        for row in range(0, H, 70):
            for i in range(-3, 20):
                x = i * 120 + (60 if (row // 70) % 2 else 0)
                col = mix(base, (0, 0, 0), r.uniform(0.05, 0.3)) if kind != "room" else mix(base, (70, 44, 26), r.uniform(0, 0.3))
                L.rect(x + 3, row + 3, x + 117, row + 67, col)
        x0, y0, x1, y1 = window
        L.rect(x0, y0, x1, y1, st.sky["sun"])
        if bars:
            for i in range(1, 5): L.rect(x0 + (x1 - x0) * i / 5 - 7, y0, x0 + (x1 - x0) * i / 5 + 7, y1, DARK)
            L.rect(x0, (y0 + y1) / 2 - 6, x1, (y0 + y1) / 2 + 6, DARK)
        L.rect(-M, 1450, W + M, H, mix(base, (0, 0, 0), 0.45))
    return fn


# ---------------- dynamic helpers ----------------
def actor(S_fn, x, y, depth=1.0, rim=True, glow=0.35, rimw=3.0, col=None, alpha_fn=None):
    """S_fn(ctx) -> shapes; drawn at (x(ctx) or x, y) with parallax."""
    def fn(c):
        S = S_fn(c)
        xx = x(c) if callable(x) else x; yy = y(c) if callable(y) else y
        cc = col or (c.stage.haze(depth) if depth < 0.95 else DARK)
        a = alpha_fn(c) if alpha_fn else 1.0
        if a <= 0.01: return
        stamp(c.img, S, xx + c.ox(depth), yy, col=cc, rim=c.rim if rim else None, light=c.light, rimw=rimw * depth, glow=glow if rim else 0, alpha=a)
    return fn


def person(x, y, h, depth=1.0, walk=None, rimw=3.0, glow=0.35, alpha=None, **pose):
    """walk: speed in cycles/s or None. Pose values may be callables of ctx."""
    def S(c):
        p = {k: (v(c) if callable(v) else v) for k, v in pose.items()}
        if walk: p["walk"] = c.T * walk * 2 * math.pi
        return person_shapes(h, p)
    return actor(S, x, y, depth, rimw=rimw, glow=glow, alpha_fn=alpha)


def sun_glow(alpha=0.35, r=520):
    def fn(c):
        k = ("glow", alpha, r)
        if k not in c.stage.cache:
            c.stage.cache[k] = radial((W + 400, H), c.stage.sun[0] + 200, c.stage.sun[1], r, c.sky["sun"], alpha, 1.5)
        x = int(200 + c.pan * 0.05)
        c.img.alpha_composite(c.stage.cache[k].crop((x, 0, x + W, H)))
    return fn


def rays(alpha=0.16, n=14, spread=1.0, pulse=True):
    def fn(c):
        k = ("rays", alpha, n, spread)
        if k not in c.stage.cache: c.stage.cache[k] = c.stage.build_rays(n, alpha, spread)
        lay = c.stage.cache[k]; x = int(M + c.pan * 0.08)
        crop = lay.crop((x, 0, x + W, H))
        if pulse:
            a = 0.75 + 0.25 * math.sin(c.T * 0.8)
            crop.putalpha(crop.getchannel("A").point(lambda v: int(v * a)))
        c.img.alpha_composite(crop)
    return fn


def clouds(n=7, y0=250, y1=900, alpha=0.55, seed=3, speed=10, depth=0.1):
    def fn(c):
        k = ("clouds", n, y0, y1, alpha, seed)
        if k not in c.stage.cache: c.stage.cache[k] = c.stage.build_clouds(n, y0, y1, alpha, seed)
        lay = c.stage.cache[k]; x = int((M + 200 + c.pan * depth - c.T * speed) % 300 + 50)
        c.img.alpha_composite(lay.crop((x, 0, x + W, H)))
    return fn


def beam(x_top, w_top, x_bot, w_bot, y_top=0, y_bot=1500, alpha=0.3, grow=None, col=None):
    """Divine/window light beam (trapezoid, soft)."""
    def fn(c):
        a = alpha * (grow(c) if grow else 1.0)
        if a <= 0.01: return
        k = ("beam", x_top, w_top, x_bot, w_bot, y_top, y_bot, col)
        if k not in c.stage.cache:
            cc = col or c.sky["sun"]
            lay = Image.new("RGBA", (W // 2, H // 2), rgba(cc, 0)); d = ImageDraw.Draw(lay)
            for j in range(12):
                f = 1 - j / 12
                d.polygon([((x_top - w_top * f / 2) / 2, y_top / 2), ((x_top + w_top * f / 2) / 2, y_top / 2),
                           ((x_bot + w_bot * f / 2) / 2, y_bot / 2), ((x_bot - w_bot * f / 2) / 2, y_bot / 2)], fill=rgba(cc, 22))
            c.stage.cache[k] = lay.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10))
        lay = c.stage.cache[k]
        if a < 0.999 or True:
            lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(min(255, v * a / 0.3))))
        c.img.alpha_composite(lay)
    return fn


def motes(kind="dust", n=70, color=None, alpha=1.0, region=(0, 0, W, H), speed=1.0, size=1.0):
    rs = random.Random(hash(kind) & 0xffff)
    pts = [(rs.uniform(0, 1), rs.uniform(0, 1), rs.uniform(0.5, 1.5), rs.uniform(0, 6.28)) for _ in range(n)]
    def fn(c):
        d = ImageDraw.Draw(c.img); col = color or c.sky["dust"]; t = c.T * speed
        x0, y0, x1, y1 = region; w, h = x1 - x0, y1 - y0
        for x, y, s, ph in pts:
            if kind == "dust":
                px = x0 + (x * w + math.sin(t * 0.3 + ph) * 30 + c.ox(0.6)) % w; py = y0 + (y * h - t * 14 * s) % h
                a = int(150 * alpha * (0.5 + 0.5 * math.sin(t * 1.4 + ph))); r = 2.0 * s * size
            elif kind == "embers":
                px = x0 + (x * w + math.sin(t * 1.3 + ph) * 25) % w; py = y0 + (y * h - t * 80 * s) % h
                a = int(220 * alpha * (0.5 + 0.5 * math.sin(t * 5 + ph))); r = 2.2 * s * size
            elif kind == "rain":
                px = x0 + (x * w + t * 120) % w; py = y0 + (y * h + t * 1500 * s) % h
                d.line([(px, py), (px - 10 * s, py + 50 * s)], fill=rgba(col, int(90 * alpha * s)), width=2); continue
            elif kind == "snow":
                px = x0 + (x * w + math.sin(t * 0.7 + ph) * 40) % w; py = y0 + (y * h + t * 60 * s) % h
                a = int(210 * alpha); r = 3.2 * s * size
            elif kind in ("leaves", "petals"):
                px = x0 + (x * w + t * 60 * s + math.sin(t + ph) * 50) % w; py = y0 + (y * h + t * 90 * s) % h
                ang = t * 2 * s + ph; r = (14 if kind == "leaves" else 9) * s * size
                pts2 = [(px + math.cos(ang) * r, py + math.sin(ang) * r * 0.4), (px - math.sin(ang) * r * 0.5, py + math.cos(ang) * r * 0.9),
                        (px - math.cos(ang) * r, py - math.sin(ang) * r * 0.4), (px + math.sin(ang) * r * 0.5, py - math.cos(ang) * r * 0.9)]
                d.polygon(pts2, fill=rgba(col, int(220 * alpha))); continue
            else: continue
            d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(col, a))
    return fn


def birds(n=5, y=520, speed=40, scale=1.0, seed=2):
    r = random.Random(seed); b = [(r.uniform(0, W), y + r.uniform(-90, 90), r.uniform(0.7, 1.2), r.uniform(0, 6)) for _ in range(n)]
    def fn(c):
        d = ImageDraw.Draw(c.img); col = rgba(c.stage.haze(0.6))
        for x, yy, s, ph in b:
            px = (x + c.T * speed * s) % (W + 200) - 100; fl = math.sin(c.T * 6 * s + ph) * 8 * s * scale; w = 16 * s * scale
            d.line([(px - w, yy - fl), (px, yy), (px + w, yy - fl)], fill=col, width=max(2, int(3 * scale)), joint="curve")
    return fn


def fire(x, y, s=1.0, depth=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); xx = x + c.ox(depth)
        g = ("fireglow", s)
        if g not in c.stage.cache: c.stage.cache[g] = radial((int(500 * s), int(500 * s)), 250 * s, 250 * s, 250 * s, (255, 150, 60), 0.55, 1.6)
        fl = 0.85 + 0.15 * math.sin(c.T * 13) * math.sin(c.T * 7.3)
        gl = c.stage.cache[g]
        if fl < 1: gl = gl.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * fl)))
        c.img.alpha_composite(gl, (int(xx - 250 * s), int(y - 300 * s)))
        for j, (col, sc) in enumerate([((255, 120, 40), 1.0), ((255, 190, 80), 0.7), ((255, 240, 180), 0.4)]):
            pts = []
            for i in range(9):
                a = math.pi * i / 8; rr = 40 * s * sc
                hgt = (90 + 30 * math.sin(c.T * 9 + i * 1.7 + j)) * s * sc * math.sin(a) ** 0.6
                pts.append((xx - math.cos(a) * rr, y - hgt))
            pts += [(xx + 40 * s * sc, y), (xx - 40 * s * sc, y)]
            d.polygon(pts, fill=rgba(col, 230))
        for k in range(-2, 3): d.line([(xx + k * 18 * s - 20 * s, y + 8 * s), (xx + k * 18 * s + 20 * s, y - 4 * s)], fill=rgba(DARK), width=int(9 * s))
    return fn


def shimmer(y0, y1, cx, width=160, n=60, depth=0.6):
    r = random.Random(5); pts = [(r.uniform(-1, 1), r.uniform(0, 1), r.uniform(0.4, 1), r.uniform(0, 6)) for _ in range(n)]
    def fn(c):
        d = ImageDraw.Draw(c.img); col = c.sky["sun"]
        for x, y, s, ph in pts:
            yy = y0 + (y1 - y0) * y ** 1.5; spread = width * (0.4 + y * 1.6)
            xx = cx + c.ox(depth) + x * spread + math.sin(c.T * 1.5 + ph) * 12
            a = int(180 * s * (0.5 + 0.5 * math.sin(c.T * 3 + ph))); L = (12 + 40 * y) * s
            d.line([(xx - L, yy), (xx + L, yy)], fill=rgba(col, a), width=max(2, int(2 + 3 * y)))
    return fn


def waves(y0, depth=0.9, amp=14, col=None, n=6, rough=1.0):
    def fn(c):
        d = ImageDraw.Draw(c.img); base = col or mix(c.stage.color_at(y0 - 20), (10, 12, 30), 0.55)
        for j in range(n):
            yy = y0 + j * (60 + j * 30); A = amp * (1 + j * 0.6) * rough; ph = c.T * (1.2 + j * 0.2) + j
            pts = [(x, yy + math.sin(x / (90 + j * 25) + ph) * A) for x in range(-20, W + 40, 20)]
            d.polygon(pts + [(W + 20, H), (-20, H)], fill=rgba(mix(base, (4, 6, 16), j / n * 0.8)))
            hl = [(x, y - 2) for x, y in pts]
            d.line(hl, fill=rgba(mix(c.sky["sun"], base, 0.55), 120), width=3)
    return fn


def lightning(times, x=600):
    def fn(c):
        for t0 in times:
            dt = c.t - t0
            if 0 <= dt < 0.35:
                a = (1 - dt / 0.35)
                c.img.alpha_composite(Image.new("RGBA", (W, H), (220, 225, 255, int(120 * a))))
                if dt < 0.18:
                    r = random.Random(int(t0 * 10)); d = ImageDraw.Draw(c.img); px, py = x + r.uniform(-200, 200), 0; pts = [(px, py)]
                    while py < 900: px += r.uniform(-60, 60); py += r.uniform(40, 90); pts.append((px, py))
                    d.line(pts, fill=(240, 240, 255, 255), width=5)
    return fn


def flash_light(cx, cy, r, grow, col=None, alpha=0.6):
    """Radial light that grows with grow(ctx) in [0,1]."""
    def fn(c):
        g = grow(c)
        if g <= 0.01: return
        k = ("flash", cx, cy, r, col, alpha)
        if k not in c.stage.cache: c.stage.cache[k] = radial((W, H), cx, cy, r, col or c.sky["sun"], alpha, 1.4)
        lay = c.stage.cache[k]
        if g < 0.999: lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * g)))
        c.img.alpha_composite(lay)
    return fn


def tint(col, alpha_fn):
    def fn(c):
        a = alpha_fn(c)
        if a > 0.01: c.img.alpha_composite(Image.new("RGBA", (W, H), rgba(col, int(255 * a))))
    return fn
