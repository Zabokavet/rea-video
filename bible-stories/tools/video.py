"""Bible Stories Shorts: timeline, cameras, karaoke captions, hook, gold end card, rendering.

usage: video.py N WORKDIR still t1 t2 ...   |   video.py N WORKDIR info   |   video.py N WORKDIR chunk a b out.mp4
"""
import json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sil
from sil import W, H, ease, rgba

FPS = 30
FD = os.path.join(HERE, "..", "fonts")
F_CAP = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_CINZEL = f"{FD}/cinzel-latin-900-normal.ttf"
F_CINZEL7 = f"{FD}/cinzel-latin-700-normal.ttf"
F_SERIF_I = f"{FD}/cormorant-garamond-latin-700-italic.ttf"
GOLD = (246, 196, 92); GOLD_L = (255, 232, 160); GOLD_D = (190, 130, 40)
END_LEN = 4.0
CAP_Y = 1585

CAMS = [("in", 1.0, 1.09, 0, 0, 0, 0), ("panr", 1.05, 1.07, -70, 70, 0, 0), ("out", 1.11, 1.02, 0, 0, 0, 0),
        ("panl", 1.05, 1.07, 70, -70, 0, 0), ("rise", 1.07, 1.07, 0, 0, 50, -50), ("in2", 1.03, 1.13, -20, 20, 0, 0)]


CLOSE = [("closeL", 1.32, 1.4, -40, 40, 0, 0), ("closeR", 1.38, 1.3, 40, -40, 0, 0)]


def font(p, s, cache={}):
    k = (p, s)
    if k not in cache: cache[k] = ImageFont.truetype(p, s)
    return cache[k]


def wrap(text, F, maxw, d):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=F) > maxw and line: out.append(line); line = w
        else: line = t
    out.append(line); return out


def gold_text(size, lines, F, lh, maxw=None, glow=True, stroke=0):
    """Metallic gold text block -> RGBA image (W x hgt)."""
    hgt = int(lh * len(lines) + size)
    mask = Image.new("L", (W, hgt)); d = ImageDraw.Draw(mask)
    for i, ln in enumerate(lines): d.text((W / 2, size * 0.6 + i * lh), ln, font=F, fill=255, anchor="mm", stroke_width=stroke, stroke_fill=255)
    grad = np.zeros((hgt, W, 3), np.float32)
    ys = np.arange(hgt)[:, None]
    phase = ((ys - size * 0.6) % lh) / lh if len(lines) > 1 else (ys / hgt)
    tt = np.clip(phase, 0, 1)
    cols = np.stack([np.interp(tt[:, 0], [0, 0.35, 0.5, 0.75, 1], [GOLD_L[c], GOLD[c], GOLD_D[c], GOLD[c], GOLD_L[c]]) for c in range(3)], 1)
    grad[:] = cols[:, None, :]
    im = Image.fromarray(grad.astype(np.uint8), "RGB").convert("RGBA"); im.putalpha(mask)
    if glow:
        g = Image.new("RGBA", (W, hgt), rgba(GOLD, 0)); g.putalpha(mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55)))
        out = Image.new("RGBA", (W, hgt)); out.alpha_composite(g); out.alpha_composite(im); return out
    return im


class Video:
    def __init__(self, D, pack, scenes):
        self.D = D; self.p = pack
        m = json.load(open(f"{D}/vo.json"))
        self.words = m["words"]; self.sents = m["sents"]; self.nh = m["hook_sents"]
        self.ns, self.ne = m["narr_start"], m["narr_end"]
        self.total = round(self.ne + END_LEN - 1.4, 2)
        self.end_t = self.total - END_LEN
        self.nframes = int(math.ceil(self.total * FPS))
        self.build(scenes)
        self.build_captions()
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vig = (1 - 0.42 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.48) / (H * 0.72)) ** 2), 0, 1) ** 2.4)[..., None]
        self.grain = [np.random.default_rng(s).normal(0, 3.5, (H, W, 1)).astype(np.float32) for s in range(4)]

    # ---------- scene timeline ----------
    def word_time(self, phrase):
        toks = [re.sub(r"[^\w']", "", w["w"]).lower() for w in self.words]
        want = [re.sub(r"[^\w']", "", x).lower() for x in phrase.split()]
        for i in range(len(toks)):
            if self.words[i]["sent"] < self.nh: continue
            if toks[i:i + len(want)] == want: return self.words[i]["s"]
        raise ValueError(f"phrase not found: {phrase}")

    def build(self, scenes):
        starts = [0.0] + [self.word_time(ph) - 0.25 for ph, _ in scenes[1:]]
        ends = starts[1:] + [self.end_t]
        self.scenes = []; self.shots = []; ci = self.p["n"] % len(CAMS)
        for k, ((ph, fn), a, b) in enumerate(zip(scenes, starts, ends)):
            st = fn(); self.scenes.append((a, b, st))
            n = 1 if b - a < 10.5 else 2
            for j in range(n):
                sa, sb = a + (b - a) * j / n, a + (b - a) * (j + 1) / n
                cam = CAMS[ci % len(CAMS)] if j == 0 else CLOSE[(ci + k) % len(CLOSE)]
                self.shots.append((sa, sb, k, cam)); ci += 1

    def scene_img(self, t, shot=None):
        si = shot if shot is not None else next((i for i, s in enumerate(self.shots) if s[0] <= t < s[1]), len(self.shots) - 1)
        sa, sb, k, cam = self.shots[si]
        a, b, st = self.scenes[k]
        u_scene = min(1, max(0, (t - a) / (b - a))); u = min(1, max(0, (t - sa) / (sb - sa)))
        name, z0, z1, p0, p1, r0, r1 = cam; e = ease(u)
        pan = p0 + (p1 - p0) * u
        img = st.render(t - a, u_scene, t, pan=pan)
        z = z0 + (z1 - z0) * e; rise = r0 + (r1 - r0) * e
        if z != 1 or rise:
            w, h = W / z, H / z
            fx = 0.42 if name == "closeL" else (0.58 if name == "closeR" else 0.5)
            x0 = (W - w) * fx; y0 = min(max(H * 0.6 - h * 0.6 + rise, 0), H - h)
            img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))
        return img, si

    def scene_frame(self, t):
        img, si = self.scene_img(t)
        sa = self.shots[si][0]
        if si > 0 and t - sa < 0.4:
            prev, _ = self.scene_img(min(t, self.shots[si - 1][1] - 1e-3), si - 1)
            img = Image.blend(prev, img, ease((t - sa) / 0.4))
        return img

    # ---------- captions ----------
    def build_captions(self):
        chunks, cur = [], []
        for i, w in enumerate(self.words):
            if w["sent"] < self.nh: continue
            cur.append(i)
            if re.search(r"[,.?!;:—]$", w["w"]) or w["w"] in ("—",): chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        self.groups = []
        for c in chunks:
            n = math.ceil(len(c) / 4); size = math.ceil(len(c) / n)
            for j in range(0, len(c), size): self.groups.append(c[j:j + size])
        self.hook_idx = [i for i, w in enumerate(self.words) if w["sent"] < self.nh]

    def cap_word(self, i): return re.sub(r"^[^\w']+|[^\w'!?]+$", "", self.words[i]["w"]).upper()

    def active(self, i, t):
        nxt = self.words[i + 1]["s"] if i + 1 < len(self.words) else 1e9
        return self.words[i]["s"] - 0.04 <= t < min(nxt, self.words[i]["e"] + 0.5)

    def caption_layer(self, t):
        if t < self.ns - 0.1 or t >= self.end_t - 0.05: return None
        gi = None
        for k, g in enumerate(self.groups):
            if self.words[g[0]]["s"] - 0.06 <= t: gi = k
        if gi is None: return None
        g = self.groups[gi]
        if t > self.words[g[-1]]["e"] + 0.9 and (gi + 1 < len(self.groups) and self.words[self.groups[gi + 1][0]]["s"] - t > 0.15): return None
        lay = Image.new("RGBA", (W, 340)); d = ImageDraw.Draw(lay); F = font(F_CAP, 80); sp = 22
        items = [(i, d.textlength(self.cap_word(i), font=F)) for i in g if self.cap_word(i)]
        lines, line, lw = [], [], 0
        for idx, wd in items:
            if line and lw + sp + wd > 940: lines.append(line); line, lw = [], 0
            line.append((idx, wd)); lw += wd + (sp if len(line) > 1 else 0)
        lines.append(line)
        y = 170 - (len(lines) - 1) * 50
        for ln in lines:
            total = sum(w for _, w in ln) + sp * (len(ln) - 1); x = (W - total) / 2
            for idx, wd in ln:
                col = rgba(GOLD_L if False else GOLD) if self.active(idx, t) else (255, 255, 255, 255)
                d.text((x, y), self.cap_word(idx), font=F, fill=col, stroke_width=8, stroke_fill=(0, 0, 0, 255), anchor="lm")
                x += wd + sp
            y += 100
        return lay

    def hook_layer(self, t):
        if t > self.ns + 0.25: return None
        if not hasattr(self, "_hook"):
            tmp = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(tmp)
            words = [self.words[i] for i in self.hook_idx]
            text = " ".join(w["w"] for w in words).upper()
            for fs in range(150, 60, -4):
                F = font(F_CINZEL, fs); lines = wrap(text, F, 960, d)
                if len(lines) <= 4 and max(d.textlength(l, font=F) for l in lines) <= 990: break
            self._hook = (F, fs, lines)
        F, fs, lines = self._hook
        lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay)
        lh = fs * 1.18; y = 760 - (len(lines) - 1) * lh / 2
        wi = 0; hw = self.hook_idx
        # dark soft band for readability
        band = sil.radial((W, H), W / 2, 760, 700, (0, 0, 0), 0.55, 1.2, ry=max(260, lh * len(lines) * 0.9))
        lay.alpha_composite(band)
        for ln in lines:
            ws = ln.split(); widths = [d.textlength(w, font=F) for w in ws]; sp = d.textlength(" ", font=F)
            x = W / 2 - (sum(widths) + sp * (len(ws) - 1)) / 2
            for w, wd in zip(ws, widths):
                idx = hw[min(wi, len(hw) - 1)]
                said = self.words[idx]["s"] - 0.04 <= t
                col = rgba(GOLD) if said else (255, 255, 255, 255)
                d.text((x, y), w, font=F, fill=col, stroke_width=max(5, fs // 18), stroke_fill=(0, 0, 0, 255), anchor="lm")
                x += wd + sp; wi += 1
            y += lh
        a = min(1, t / 0.2) * (1 - ease((t - self.ns + 0.15) / 0.4))
        sc = 1.08 - 0.08 * ease(t / 0.4)
        if sc > 1.001:
            w2, h2 = W / sc, H / sc
            lay = lay.resize((W, H), Image.BILINEAR, box=((W - w2) / 2, (760 - 760 / sc), (W - w2) / 2 + w2, (760 - 760 / sc) + h2))
        if a < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * max(0, a))))
        return lay

    # ---------- end card ----------
    def endcard(self):
        if hasattr(self, "_end"): return self._end
        bg, _ = self.scene_img(self.end_t - 0.05)
        bg = bg.filter(ImageFilter.GaussianBlur(10))
        arr = np.asarray(bg.convert("RGB"), np.float32) * 0.22
        im = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
        im.alpha_composite(sil.radial((W, H), W / 2, 900, 900, GOLD, 0.13, 1.6))
        d = ImageDraw.Draw(im)
        # ornament frame
        for inset, a in ((60, 150), (76, 70)):
            d.rounded_rectangle([inset, 230 + inset - 60, W - inset, H - 230 - inset + 60], radius=28, outline=rgba(GOLD, a), width=3 if inset == 60 else 2)
        ref = self.p["ref"].upper()
        F = font(F_CINZEL, 92)
        while d.textlength(ref, font=F) > 880: F = font(F_CINZEL, F.size - 4)
        refimg = gold_text(F.size, [ref], F, F.size * 1.2)
        y = 400; im.alpha_composite(refimg, (0, int(y - F.size * 0.6)))
        self.ornament(d, y + 95)
        # verse
        verse = "“" + self.p["verse"] + "”"
        for fs in range(66, 34, -2):
            FV = font(F_SERIF_I, fs); lines = wrap(verse, FV, 820, d)
            if len(lines) * fs * 1.22 <= 620: break
        lh = fs * 1.22; yv = 860 - (len(lines) - 1) * lh / 2 + 20
        for i, ln in enumerate(lines):
            d.text((W / 2, yv + i * lh), ln, font=FV, fill=(248, 238, 220, 255), anchor="mm")
        yb = max(1230, yv + len(lines) * lh + 40)
        self.ornament(d, yb)
        cl = self.p["closing"].upper()
        for fs in range(84, 40, -2):
            FC = font(F_CINZEL, fs); cls = wrap(cl, FC, 860, d)
            if len(cls) <= 3: break
        cimg = gold_text(fs, cls, FC, fs * 1.18)
        im.alpha_composite(cimg, (0, int(yb + 70)))
        self._end = im
        return im

    def ornament(self, d, y):
        c = rgba(GOLD, 220)
        d.line([(300, y), (500, y)], fill=c, width=3); d.line([(580, y), (780, y)], fill=c, width=3)
        d.polygon([(540, y - 16), (556, y), (540, y + 16), (524, y)], fill=c)
        d.ellipse([500 - 5, y - 5, 500 + 5, y + 5], fill=c); d.ellipse([580 - 5, y - 5, 580 + 5, y + 5], fill=c)

    # ---------- frame ----------
    def frame(self, fi):
        t = fi / FPS
        if t >= self.end_t:
            a = ease((t - self.end_t) / 0.6)
            ec = self.endcard()
            img = ec if a >= 1 else Image.blend(self.scene_frame(min(t, self.end_t + 0.6)), ec, a)
            arr = np.asarray(img.convert("RGB"), np.float32)
        else:
            img = self.scene_frame(t)
            arr = np.asarray(img.convert("RGB"), np.float32) * self.vig
        if t < 0.5: arr *= ease(t / 0.5) * 0.85 + 0.15
        arr += self.grain[fi % 4]
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        hk = self.hook_layer(t)
        if hk: img.alpha_composite(hk)
        cap = self.caption_layer(t)
        if cap: img.alpha_composite(cap, (0, CAP_Y - 170))
        return img.convert("RGB")

    def render(self, a, b, out):
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-tune", "animation", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fi in range(a, b): p.stdin.write(self.frame(fi).tobytes())
        p.stdin.close(); p.wait()


def load(n, D):
    import scenes
    pack = json.load(open(os.path.join(HERE, "..", "pack.json")))[n - 1]
    return Video(D, pack, scenes.VIDEOS[n])


if __name__ == "__main__":
    n = int(sys.argv[1]); D = sys.argv[2]; v = load(n, D)
    if sys.argv[3] == "still":
        for t in sys.argv[4:]: v.frame(int(float(t) * FPS)).save(f"{D}/still_{t}.png")
    elif sys.argv[3] == "info":
        print("total", v.total, "end", v.end_t, "frames", v.nframes)
        for sa, sb, k, cam in v.shots: print(f"{sa:5.1f}-{sb:5.1f} {sb - sa:4.1f}s scene{k + 1} {cam[0]}")
    elif sys.argv[3] == "cover":
        v.endcard().convert("RGB").save(sys.argv[4])
    else:
        v.render(int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
