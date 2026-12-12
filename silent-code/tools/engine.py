"""Silent Code motion-graphics engine: timeline, cameras, particles, icons, captions, hook, end card, render."""
import json, math, random, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import icons

W, H, FPS = 1080, 1920, 30
F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


# ---------------- helpers ----------------
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def mix(c1, c2, x): return tuple(int(lerp(a, b, x)) for a, b in zip(c1, c2))
def rgba(c, a=255): return (int(c[0]), int(c[1]), int(c[2]), int(a))
def canvas(c=(0, 0, 0, 0), size=(W, H)): return Image.new("RGBA", size, c)


def aa(size, fn, k=2):
    im = Image.new("RGBA", (size[0] * k, size[1] * k), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), k)
    return im.resize(size, Image.LANCZOS)


def vgrad(stops, size=(W, H)):
    """stops: list of (pos 0..1, rgb)."""
    h = size[1]; ys = np.linspace(0, 1, h)
    out = np.zeros((h, 3), np.float32)
    for c in range(3):
        out[:, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
    a = np.repeat(out[:, None, :], size[0], axis=1)
    return Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")


_RG = {}
def radial(cx, cy, r, color, alpha, size=(W, H), power=2.0):
    key = (size, )
    if key not in _RG:
        y, x = np.mgrid[0:size[1], 0:size[0]]; _RG[key] = (x.astype(np.float32), y.astype(np.float32))
    x, y = _RG[key]
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** power * alpha
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = color[:3]; out[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def zoom(img, z, cx=0.5, cy=0.45, dx=0, dy=0):
    if z == 1 and dx == 0 and dy == 0: return img
    w, h = W / z, H / z
    x0 = min(max(cx * W - w * cx + dx, 0), W - w); y0 = min(max(cy * H - h * cy + dy, 0), H - h)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def blur_small(img, r, f=4):
    s = img.resize((W // f, H // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r / f))
    return s.resize((W, H), Image.BILINEAR)


def darken(img, a):
    out = img.copy(); out.alpha_composite(canvas((0, 0, 0, int(255 * a)))); return out


def poly_layer(pts, fill, blur=0, size=(W, H)):
    lay = aa(size, lambda d, k: d.polygon([(x * k, y * k) for x, y in pts], fill=fill))
    return lay.filter(ImageFilter.GaussianBlur(blur)) if blur else lay


CACHE = {}
def cached(key, fn):
    if key not in CACHE: CACHE[key] = fn()
    return CACHE[key]


def wrap(text, font, maxw, d):
    out, line = [], ""
    for w in text.split():
        test = (line + " " + w).strip()
        if d.textlength(test, font=font) > maxw and line: out.append(line); line = w
        else: line = test
    out.append(line); return out


# ---------------- particles ----------------
def _seed(kind, n):
    r = random.Random(hash(kind) & 0xffff)
    return [(r.uniform(0, 1), r.uniform(0, 1), r.uniform(0.5, 1.5), r.uniform(0, 6.28)) for _ in range(n)]


def particles(img, kind, t, color=(240, 200, 120), n=None, alpha=1.0, region=None):
    d = ImageDraw.Draw(img)
    if kind == "dust":
        for x, y, s, ph in _seed(kind, n or 60):
            px = (x * W + math.sin(t * 0.3 + ph) * 30) % W; py = (y * H - t * 12 * s) % H
            a = int(120 * alpha * (0.5 + 0.5 * math.sin(t * 1.5 + ph)))
            r = 2.2 * s; d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(color, a))
    elif kind == "rain":
        for x, y, s, ph in _seed(kind, n or 140):
            px = (x * W + t * 60) % W; py = (y * H + t * 1700 * s) % (H + 200) - 100
            d.line([(px, py), (px - 6 * s, py + 46 * s)], fill=rgba(color, int(110 * alpha * s)), width=2)
    elif kind == "snow":
        for x, y, s, ph in _seed(kind, n or 120):
            px = (x * W + math.sin(t * 0.8 + ph) * 40 + t * 10) % W; py = (y * H + t * 70 * s) % H
            r = 2.5 * s * 1.6; d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(color, int(200 * alpha * min(1, s))))
    elif kind in ("petals", "leaves"):
        for x, y, s, ph in _seed(kind, n or 40):
            px = (x * W + t * 70 * s + math.sin(t + ph) * 50) % (W + 100) - 50
            py = (y * H + t * 110 * s) % (H + 100) - 50
            a = t * 2 * s + ph; r = (10 if kind == "petals" else 16) * s
            pts = [(px + math.cos(a) * r, py + math.sin(a) * r * 0.4), (px - math.sin(a) * r * 0.5, py + math.cos(a) * r * 0.9),
                   (px - math.cos(a) * r, py - math.sin(a) * r * 0.4), (px + math.sin(a) * r * 0.5, py - math.cos(a) * r * 0.9)]
            d.polygon(pts, fill=rgba(color, int(210 * alpha)))
    elif kind == "embers":
        for x, y, s, ph in _seed(kind, n or 50):
            px = (x * W + math.sin(t * 1.2 + ph) * 40) % W; py = (y * H - t * 90 * s) % H
            r = 2.4 * s; d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(color, int(200 * alpha * (0.5 + 0.5 * math.sin(t * 4 + ph)))))
    elif kind == "chalk":
        for x, y, s, ph in _seed(kind, n or 90):
            px = (x * W + t * 8 * s) % W; py = (y * H + math.sin(t * 0.5 + ph) * 25 - t * 6) % H
            r = 1.6 * s; d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(color, int(150 * alpha)))
    elif kind == "bokeh":
        for x, y, s, ph in _seed(kind, n or 26):
            px = (x * W + math.sin(t * 0.2 + ph) * 60) % W; py = y * H * 0.8
            r = 26 * s; d.ellipse([px - r, py - r, px + r, py + r], fill=rgba(color, int(40 * alpha * (0.6 + 0.4 * math.sin(t + ph)))))
    return img


def fog_layer(color=(200, 200, 210), alpha=0.35, seed=1):
    rng = np.random.default_rng(seed)
    n = rng.random((24, 12)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8), "L").resize((W * 2, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(60))
    a = np.asarray(im, np.float32) / 255.0
    out = np.zeros((H, W * 2, 4), np.uint8); out[..., :3] = color
    out[..., 3] = (np.clip(a * 1.6 - 0.4, 0, 1) * alpha * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def fog(img, t, color=(200, 200, 210), alpha=0.35, speed=25, seed=1):
    f = cached(("fog", color, alpha, seed), lambda: fog_layer(color, alpha, seed))
    x = int(t * speed) % W
    img.alpha_composite(f.crop((x, 0, x + W, H)))
    return img


# ---------------- icons ----------------
def icon_image(name, size, t, u, q, col, col2, dark, glow=True):
    S = size
    def fn(d, k): icons.draw(name, icons.Pen(d, k, S, rgba(col), rgba(col2), rgba(dark)), t, u, q)
    key = ("icon", name, S, json.dumps(q, sort_keys=True), col, col2, dark)
    if name in icons.DYNAMIC:
        lay = aa((S, S), fn)
    else:
        lay = cached(key, lambda: aa((S, S), fn))
    if not glow: return lay
    gkey = key + ("glow",)
    def mkglow(l=lay):
        g = l.resize((S // 3, S // 3), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((S, S), Image.BILINEAR)
        return g
    g = mkglow() if name in icons.DYNAMIC else cached(gkey, mkglow)
    out = Image.new("RGBA", (S, S)); out.alpha_composite(g); out.alpha_composite(g); out.alpha_composite(lay)
    return out


# ---------------- world base ----------------
class World:
    accent = (212, 168, 67); light = (235, 232, 225); dark = (10, 10, 12)
    endbg = (6, 6, 8); tag = (170, 150, 110)
    motif = "dust"; motif_color = (240, 200, 120)

    def base(self):  # static wide background
        return vgrad([(0, (20, 20, 24)), (1, (8, 8, 10))])

    def wide(self, t, u, c):
        im = cached(("base", id(self)), self.base).copy()
        self.hero(im, t, u, c)
        return im

    def hero(self, im, t, u, c): pass

    def close_base(self):
        b = cached(("base", id(self)), self.base)
        return darken(blur_small(zoom(b, 1.5, cy=0.4), 14), 0.35)

    def close(self, t, u, c):
        im = cached(("close", id(self)), self.close_base).copy()
        im.alpha_composite(cached(("halo", id(self)), lambda: radial(540, 760, 560, self.accent, 0.16)))
        return im

    def view(self, name, t, u, c):
        return getattr(self, name)(t, u, c)

    def post(self, im, t, u, c):
        if self.motif: particles(im, self.motif, c["T"], self.motif_color)
        return im


# ---------------- video ----------------
CAMS = [("in", 1.0, 1.08, 0, 0), ("out", 1.1, 1.02, 0, 0), ("panr", 1.12, 1.12, -50, 50), ("up", 1.1, 1.1, 60, -60),
        ("panl", 1.12, 1.12, 50, -50), ("in2", 1.03, 1.14, 0, 0)]
NUMW = {"One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"}


class Video:
    def __init__(self, D, meta, world, specs, endcard_text, hook):
        self.D = D; self.world = world
        m = json.load(open(f"{D}/vo.json"))
        self.words = m["words"]; self.dur = m["dur"]; self.sents = m["sents"]
        self.end_t = self.dur - 2.0
        self.hook = hook; self.end_text = endcard_text
        assert len(specs) == len(self.sents), (len(specs), len(self.sents), self.sents)
        self.build_scenes(specs)
        self.build_captions()
        self.mk_finish()

    # -- timeline --
    def build_scenes(self, specs):
        st = {}
        for w in self.words: st.setdefault(w["sent"], w["s"])
        starts = [0.0] + [max(0, st[i] - 0.15) for i in range(1, len(self.sents))]
        ends = starts[1:] + [self.end_t]
        raw = []
        item = 0
        for i, (a, b) in enumerate(zip(starts, ends)):
            if self.sents[i].split(",")[0] in NUMW: item += 1
            sp = specs[i]
            lst = sp if isinstance(sp, list) else [sp]
            if b <= a: continue
            dur = b - a
            n = max(len(lst), math.ceil(dur / 5.0)) if dur > 5.4 else len(lst)
            if dur / n < 2.2: n = max(1, int(dur // 2.2))
            # split at word starts inside the sentence
            ws = [w["s"] - 0.1 for w in self.words if w["sent"] == i and a + 1.5 < w["s"] - 0.1 < b - 1.5]
            cuts = [a]
            for j in range(1, n):
                target = a + dur * j / n
                if ws: cuts.append(min(ws, key=lambda x: abs(x - target)))
            cuts = sorted(set(cuts)) + [b]
            for j in range(len(cuts) - 1):
                s = dict(lst[j % len(lst)] if j < len(lst) else lst[-1])
                if j >= len(lst): s["alt"] = j
                raw.append([cuts[j], cuts[j + 1], s, item, i])
        # merge very short scenes into the previous one
        merged = []
        for r in raw:
            if merged and r[1] - r[0] < 1.4: merged[-1][1] = r[1]
            else: merged.append(r)
        self.scenes = merged
        self.items_total = item

    def scene_at(self, t):
        for i, sc in enumerate(self.scenes):
            if sc[0] <= t < sc[1]: return i
        return len(self.scenes) - 1

    def render_scene(self, i, t):
        a, b, sp, item, sent = self.scenes[i]
        u = min(1.0, max(0.0, (t - a) / (b - a))); tl = t - a
        c = {"T": t, "item": item, "items": self.items_total, "i": i, "sent": sent, "spec": sp, "prog": t / self.end_t}
        w = self.world
        view = sp.get("v", "close" if sp.get("i") else "wide")
        im = w.view(view, tl, u, c)
        if sp.get("i"):
            alt = sp.get("alt", 0)
            size = sp.get("size", 600 if not alt else 460)
            px, py = sp.get("pos", (540, 760))
            if alt: px += (-150 if alt % 2 else 150); py += 40
            ent = ease(tl / 0.45)
            sc = lerp(0.82, 1.0, ent) * (1 + 0.025 * math.sin(t * 1.3))
            S = int(size * sc) // 2 * 2
            ic = icon_image(sp["i"], size, tl, u, sp.get("q"), sp.get("col", w.accent), sp.get("col2", w.light), w.dark)
            if S != size: ic = ic.resize((S, S), Image.BILINEAR)
            if ent < 1:
                al = ic.split()[3].point(lambda v: int(v * ent)); ic.putalpha(al)
            fy = math.sin(t * 1.1) * 8
            im.alpha_composite(ic, (int(px - S / 2), int(py - S / 2 + fy)))
        im = w.post(im, tl, u, c)
        cam = sp.get("cam")
        cm = [x for x in CAMS if x[0] == cam][0] if cam else CAMS[i % len(CAMS)]
        z = lerp(cm[1], cm[2], ease(u)); dx = lerp(cm[3], cm[4], u)
        return zoom(im, z, cy=0.42, dx=dx if cm[0].startswith("pan") else 0, dy=dx if cm[0] == "up" else 0)

    def scene_frame(self, t):
        i = self.scene_at(t)
        img = self.render_scene(i, t)
        a = self.scenes[i][0]
        if i > 0 and t - a < 0.2:
            prev = self.render_scene(i - 1, min(t, self.scenes[i - 1][1] - 1e-3))
            img = Image.blend(prev, img, (t - a) / 0.2)
        return img

    # -- captions --
    def build_captions(self):
        chunks, cur = [], []
        for i, w in enumerate(self.words):
            cur.append(i)
            bare = re.sub(r"[^\w']", "", w["w"])
            if re.search(r"[,.?!;:]$", w["w"]) and bare not in NUMW:
                chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        self.groups = []
        for c in chunks:
            n = math.ceil(len(c) / 4); size = math.ceil(len(c) / n)
            for j in range(0, len(c), size): self.groups.append(c[j:j + size])
        self.cap_font = ImageFont.truetype(F_BLACK, 84)

    def cap_word(self, i):
        return re.sub(r"^[^\w']+|[^\w']+$", "", self.words[i]["w"]).upper()

    def caption_layer(self, t):
        lay = canvas()
        if t >= self.end_t - 0.05: return lay
        gi = None
        for k, g in enumerate(self.groups):
            if self.words[g[0]]["s"] - 0.05 <= t: gi = k
        if gi is None: return lay
        g = self.groups[gi]
        if t > self.words[g[-1]]["e"] + 1.2 and (gi + 1 == len(self.groups)): return lay
        d = ImageDraw.Draw(lay); sp = 24; F = self.cap_font
        items = [(i, d.textlength(self.cap_word(i), font=F)) for i in g]
        lines, line, lw = [], [], 0
        for idx, wd in items:
            if line and lw + sp + wd > 960: lines.append(line); line, lw = [], 0
            line.append((idx, wd)); lw += wd + (sp if len(line) > 1 else 0)
        lines.append(line)
        y = 1430 - (len(lines) - 1) * 55
        for ln in lines:
            total = sum(w for _, w in ln) + sp * (len(ln) - 1); x = (W - total) / 2
            for idx, wd in ln:
                nxt = self.words[idx + 1]["s"] if idx + 1 < len(self.words) else 1e9
                active = self.words[idx]["s"] - 0.03 <= t < nxt
                col = rgba(self.world.accent) if active else (255, 255, 255, 255)
                d.text((x, y), self.cap_word(idx), font=F, fill=col, stroke_width=9, stroke_fill=(0, 0, 0, 255), anchor="lm")
                x += wd + sp
            y += 110
        return lay

    # -- hook --
    def hook_layer(self, t):
        if t > 2.6: return None
        key = "hookimg"
        def mk():
            tmp = canvas(); d = ImageDraw.Draw(tmp)
            for fs in range(160, 70, -6):
                F = ImageFont.truetype(F_BLACK, fs)
                lines = wrap(self.hook, F, 960, d)
                if len(lines) <= 3 and max(d.textlength(l, font=F) for l in lines) <= 1000: break
            lh = fs * 1.12; y = 600 - (len(lines) - 1) * lh / 2
            for i, ln in enumerate(lines):
                col = rgba(self.world.accent) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255, 255)
                d.text((W / 2, y), ln, font=F, fill=col, stroke_width=max(6, fs // 15), stroke_fill=(0, 0, 0, 255), anchor="mm")
                y += lh
            return tmp
        img = cached(key, mk)
        a = min(1, t / 0.12) * (1 - ease((t - 2.3) / 0.3))
        sc = lerp(1.15, 1.0, ease(t / 0.25))
        out = zoom(img, sc, cy=0.31) if sc > 1.0005 else img.copy()
        if a < 1: out.putalpha(out.split()[3].point(lambda v: int(v * a)))
        return out

    # -- end card --
    def endcard(self):
        def mk():
            w = self.world
            im = canvas(rgba(w.endbg)); im.alpha_composite(radial(540, 820, 900, w.accent, 0.10))
            d = ImageDraw.Draw(im)
            for fs in range(140, 60, -6):
                F = ImageFont.truetype(F_BLACK, fs)
                lines = wrap(self.end_text, F, 950, d)
                if len(lines) * fs * 1.2 < 900 and len(lines) <= 6 and max(d.textlength(l, font=F) for l in lines) <= 980: break
            lh = fs * 1.2; y = 820 - (len(lines) - 1) * lh / 2
            half = len(lines) // 2
            for i, ln in enumerate(lines):
                col = rgba(w.accent) if i >= len(lines) - max(1, half) and len(lines) > 1 else (255, 255, 255, 255)
                d.text((W / 2, y), ln, font=F, fill=col, anchor="mm"); y += lh
            d.line([(440, 1705), (640, 1705)], fill=rgba(w.accent, 160), width=2)
            d.text((W / 2, 1760), "T H E   S I L E N T   C O D E", font=ImageFont.truetype(F_BOLD, 40), fill=rgba(w.tag), anchor="mm")
            return im
        return cached("endcard", mk)

    # -- finishing --
    def mk_finish(self):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vig = (1 - 0.5 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2), 0, 1) ** 2.2)[..., None]
        self.grain = [np.random.default_rng(s).normal(0, 4.5, (H, W, 1)).astype(np.float32) for s in range(4)]

    def frame(self, fi):
        t = fi / FPS
        if t >= self.end_t:
            a = ease((t - self.end_t) / 0.25)
            ec = self.endcard()
            img = ec if a >= 1 else Image.blend(self.scene_frame(self.end_t - 0.01), ec, a)
        else:
            img = self.scene_frame(t)
        arr = np.asarray(img.convert("RGB"), np.float32)
        if t < self.end_t: arr *= self.vig
        arr += self.grain[fi % 4]
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        hk = self.hook_layer(t)
        if hk: img.alpha_composite(hk)
        img.alpha_composite(self.caption_layer(t))
        return img.convert("RGB")

    def render(self, a, b, out):
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-tune", "film", "-pix_fmt", "yuv420p", out],
                             stdin=subprocess.PIPE)
        for fi in range(a, b): p.stdin.write(self.frame(fi).tobytes())
        p.stdin.close(); p.wait()
