"""Video 2 — The Fake Apology. Skin: handwritten letter on a dark desk, top-down; each apology written, then struck in red."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

S = 1.5
BW, BH = int(W * S), int(H * S)
INK = (24, 30, 58)
PX0, PY0, PX1, PY1 = int(BW * 0.08), int(BH * 0.12), int(BW * 0.92), int(BH * 0.86)   # paper rect

ENTRIES = [  # (spoken cue word, quote words as spoken, written lines)
    ("One:", "'I'm sorry you feel that way.'", ["I'm sorry you feel that way."]),
    ("Two:", "'I'm sorry, but you made me do it.'", ["I'm sorry, but you", "made me do it."]),
    ("Three:", "'I already said sorry. Why are you still bringing it up?'", ["I already said sorry. Why are", "you still bringing it up?"]),
    ("Four:", "'If I hurt you, I apologize.'", ["If I hurt you, I apologize."]),
    ("Five:", "'Sorry. Happy now?'", ["Sorry. Happy now?"]),
]


class V2(Video):
    hook = "“SORRY” THAT MEANS NOTHING"; hook_accent = ("NOTHING",); accent = RED; grain = 6.0

    def __init__(self, d, words):
        super().__init__(d, words)
        self.hand = font("Caveat.ttf", 104, "Bold")
        self.numf = font("Caveat.ttf", 104, "Bold")
        self.base = self.art()
        self.pen = self.pen_sprite()
        # layout + timings
        y = PY0 + 180
        self.items = []
        idx = 0
        for cue, quote, lines in ENTRIES:
            ci = self.find(cue, idx)
            qi0 = ci + 1; qn = len(quote.split()); qi1 = qi0 + qn - 1
            idx = qi1 + 1
            t_num = self.words[ci]["s"]
            ws, we = self.words[qi0]["s"], self.words[qi1]["e"]
            nxt = self.words[qi1 + 1]["s"]
            layer = Image.new("RGBA", (PX1 - PX0, 130 * len(lines) + 40), (0, 0, 0, 0))
            dd = ImageDraw.Draw(layer)
            segs = []  # (line_index, x0, x1, y)
            for li, ln in enumerate(lines):
                dd.text((150, li * 130), ln, font=self.hand, fill=INK + (240,))
                segs.append((li, 150, 150 + self.hand.getlength(ln), li * 130 + 78))
            num = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
            ImageDraw.Draw(num).text((10, 0), f"{len(self.items) + 1}.", font=self.numf, fill=(120, 20, 20, 240))
            self.items.append(dict(y=y, layer=layer, segs=segs, t_num=t_num, ws=ws, we=we,
                                   t_x=we + 0.12, t_x1=min(we + 0.75, nxt + 0.5), h=layer.height))
            y += 130 * len(lines) + 130
        self.t_real = self.ts("A real apology")
        self.t_door = self.ts("Anything else")
        self.t_close = self.ts("closing")
        e = self.speech_end
        cx = BW / 2
        shots = [(0.0, (cx, BH * 0.5, BW * 1.0), (cx, BH * 0.47, BW * 0.9)),
                 (self.ts("Listen carefully,"), (cx, BH * 0.48, BW * 0.92), (cx, BH * 0.45, BW * 0.84))]
        for k, it in enumerate(self.items):
            yc = it["y"] + it["h"] / 2 + 60
            shots.append((it["t_num"] - 0.1, (cx - 90 + 30 * (k % 2), yc, BW * 0.76), (cx - 50 - 30 * (k % 2), yc + 10, BW * 0.68)))
        shots += [(self.t_real, (cx, BH * 0.5, BW * 1.0), (cx, BH * 0.5, BW * 0.92)),
                  (self.t_door, (cx, BH * 0.5, BW * 0.92), (cx + 30, BH * 0.48, BW * 0.8))]
        self.cam = Camera(shots, e)

    def art(self):
        w, h = BW, BH
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        n = smooth_noise(w, h, 300, seed=11)
        grain = np.sin(y * 0.045 + n * 14 + np.sin(x * 0.002) * 3) * 0.5 + 0.5
        fine = smooth_noise(w, h, 6, seed=12, octaves=2)
        k = 0.55 + 0.3 * grain + 0.2 * fine
        a = np.array([52, 32, 20], np.float32)[None, None, :] * k[..., None]
        # paper shadow
        img = to_img(a)
        sh = Image.new("L", (w, h), 0)
        ImageDraw.Draw(sh).rectangle([PX0 + 20, PY0 + 34, PX1 + 30, PY1 + 40], fill=200)
        img = Image.composite(Image.new("RGB", (w, h), (8, 5, 3)), img, sh.filter(ImageFilter.GaussianBlur(28)))
        a = np.asarray(img, np.float32).copy()
        pn = smooth_noise(PX1 - PX0, PY1 - PY0, 90, seed=13) * 0.5 + smooth_noise(PX1 - PX0, PY1 - PY0, 4, seed=14, octaves=1) * 0.5
        paper = np.array([222, 209, 182], np.float32)[None, None, :] * (0.9 + 0.12 * pn[..., None])
        # ruled lines
        for ly in range(180 + 112 - 130, PY1 - PY0 - 60, 130):
            paper[ly:ly + 3] *= np.array([0.84, 0.88, 0.97], np.float32)
        paper[:, 120:123] *= np.array([1.0, 0.75, 0.75], np.float32)
        a[PY0:PY1, PX0:PX1] = paper
        # warm lamp pool from upper right + falloff
        lamp = radial(w, h, w * 0.62, h * 0.38, w * 1.1, h * 0.7, 1.2)
        a *= (0.35 + 0.75 * lamp[..., None]) * np.array([1.05, 0.98, 0.86], np.float32)
        img = to_img(a)
        return img

    def pen_sprite(self):
        L = 900
        im = Image.new("RGBA", (L * 2, L * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        c = L  # tip at centre
        d.polygon([(c, c), (c + 70, c - 16), (c + 70, c + 16)], fill=(200, 160, 70, 255))          # nib
        d.rectangle([c + 70, c - 24, c + 160, c + 24], fill=(30, 30, 34, 255))                       # grip
        d.rectangle([c + 160, c - 30, c + 190, c + 30], fill=(190, 150, 60, 255))                     # band
        d.rounded_rectangle([c + 190, c - 34, c + L - 40, c + 34], 30, fill=(18, 18, 22, 255))         # body
        d.line([(c + 200, c - 20), (c + L - 60, c - 20)], fill=(90, 90, 100, 255), width=6)            # highlight
        im = im.rotate(-38, resample=Image.BICUBIC)
        # shadow
        a = im.getchannel("A").filter(ImageFilter.GaussianBlur(14))
        shadow = Image.new("RGBA", im.size, (0, 0, 0, 0)); shadow.putalpha(a.point(lambda v: int(v * 0.5)))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(shadow, (30, 40)); out.alpha_composite(im)
        return out

    def scene(self, t, fi):
        (cx, cy, vw), _ = self.cam.at(t)
        pen_pt = None

        def dyn(im, x0, y0):
            nonlocal pen_pt
            d = ImageDraw.Draw(im)
            for it in self.items:
                if t < it["t_num"]:
                    continue
                ox, oy = PX0 - x0, it["y"] - y0
                na = min(1, (t - it["t_num"]) / 0.35)
                n = it.get("num_img")
                if n is None:
                    n = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
                    ImageDraw.Draw(n).text((6, 0), f"{self.items.index(it) + 1}.", font=self.numf, fill=(120, 20, 20, 235)); it["num_img"] = n
                nn = n.crop((0, 0, int(140 * na) + 1, 140))
                im.alpha_composite(nn, (int(ox + 20), int(oy)))
                # writing reveal
                tot = sum(s[2] - s[1] for s in it["segs"])
                p = min(1, max(0, (t - it["ws"]) / max(it["we"] - it["ws"], 0.3))) * tot
                if p > 0:
                    acc = 0
                    for li, sx0, sx1, sy in it["segs"]:
                        seg = sx1 - sx0
                        show = min(max(p - acc, 0), seg)
                        if show > 0:
                            part = it["layer"].crop((0, li * 130 - 10, int(sx0 + show) + 2, li * 130 + 128))
                            im.alpha_composite(part, (int(ox), int(oy + li * 130 - 10)))
                            if show < seg:
                                pen_pt = (PX0 + sx0 + show, it["y"] + sy)
                        acc += seg
                # red strike
                if t >= it["t_x"]:
                    q = ease((t - it["t_x"]) / 0.45)
                    for k, (li, sx0, sx1, sy) in enumerate(it["segs"]):
                        qq = min(max(q * len(it["segs"]) - k, 0), 1)
                        if qq <= 0:
                            continue
                        pts = []
                        steps = 24
                        for j in range(int(steps * qq) + 1):
                            u = j / steps
                            xx = sx0 - 20 + (sx1 - sx0 + 40) * u
                            yy = sy + 4 + 7 * math.sin(u * 9 + k) - 8 * u
                            pts.append((ox + xx, oy + yy))
                        if len(pts) > 1:
                            d.line(pts, fill=(196, 22, 22, 235), width=13, joint="curve")
            if pen_pt:
                im.alpha_composite(self.pen, (int(pen_pt[0] - x0 - self.pen.width / 2), int(pen_pt[1] - y0 - self.pen.height / 2)))
        img = view(self.base, cx, cy, vw, dyn)
        # door closing: light band shrinks from full to a sliver
        if t > self.t_door:
            u = ease((t - self.t_door) / max(self.t_close + 0.6 - self.t_door, 0.5))
            edge = lerp(W * 1.25, W * 0.2, u)
            xs = np.arange(W, dtype=np.float32)
            m = np.clip((edge - xs) / 180, 0, 1) * 0.82 + 0.18
            img = to_img(np.asarray(img, np.float32) * m[None, :, None])
        return img

    def audio(self):
        n = int(self.duration * SRA)
        pad = a_tone(self.duration, [55, 82.4, 110, 164.8], [1, .6, .35, .15], detune=0.3)
        pad = pad[:n] * (0.75 + 0.25 * np.sin(np.arange(n) / SRA * 0.4)) * db(-33)
        bed = pad + norm(a_lowpass(a_noise(self.duration, 21), 300)[:n], db(-38))
        for k, it in enumerate(self.items):
            dur = it["we"] - it["ws"]
            sc = a_bandpass(a_noise(dur, 30 + k), 2500, 7000)
            mod = (0.5 + 0.5 * np.sin(np.arange(len(sc)) / SRA * 2 * np.pi * 7)) ** 2
            a_put(bed, it["ws"], norm(sc * mod * a_env(len(sc), 0.05, 0.1), db(-30)))
            st = a_bandpass(a_noise(0.45, 40 + k), 1200, 5000) * a_env(int(0.45 * SRA), 0.02, 0.15)
            a_put(bed, it["t_x"], norm(st, db(-22)))
        thud = a_lowpass(a_noise(0.8, 99), 220) * np.exp(-np.arange(int(0.8 * SRA)) / SRA * 7)
        a_put(bed, self.t_close + 0.35, norm(thud, db(-12)))
        return bed
