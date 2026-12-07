"""Video 5 — They Ruin Every Special Day. Skin: birthday table, candles, cake, warm lights; the warmth drains as a
figure at the table goes cold and silent. Ends on the candles being blown out by nobody."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

S = 1.5
BW, BH = int(W * S), int(H * S)
TABLE_Y = int(BH * 0.6)
CAKE_X, CAKE_TOP = BW // 2, int(BH * 0.6) + 40
CANDLES = [(-170, 22), (-85, 34), (0, 38), (85, 34), (170, 22)]   # x offset, y offset on top ellipse
CANDLE_H = 170


class V5(Video):
    hook = "THE FIGHT STARTS THE NIGHT BEFORE YOUR DAY"; hook_accent = ("YOUR", "DAY"); accent = GOLD; grain = 6.0

    def __init__(self, d, words):
        super().__init__(d, words)
        rng = np.random.default_rng(5)
        self.bokeh = [(rng.random() * BW, rng.random() * BH * 0.45 + 60, 30 + rng.random() * 60, rng.random()) for _ in range(38)]
        self.warm_img = self.art(1.0)
        self.cold_img = self.art(0.0)
        self.fglow = glow_sprite(60, (255, 170, 60), core=0.08)
        ts = self.ts
        self.t_cold0 = ts("Suddenly they are cold.")
        self.t_cold1 = ts("ruins the whole room.") + 0.8
        self.t_poison = ts("So they poison")
        self.t_blow = ts("Some people are not invited") + 0.5
        e = self.speech_end
        top = CAKE_TOP + 60
        self.cam = Camera([
            (0.0, (BW / 2, BH * 0.52, BW * 0.98), (BW / 2, BH * 0.54, BW * 0.85)),
            (ts("Your birthday."), (CAKE_X, top - 40, BW * 0.55), (CAKE_X, top - 60, BW * 0.48)),
            (ts("The holiday"), (BW / 2, BH * 0.5, BW * 0.9), (BW / 2, BH * 0.48, BW * 0.8)),
            (ts("Suddenly they are"), (BW / 2, BH * 0.4, BW * 0.62), (BW / 2, BH * 0.38, BW * 0.5)),     # the figure
            (ts("This is not bad"), (BW / 2, BH * 0.52, BW * 0.95), (BW / 2, BH * 0.5, BW * 0.85)),
            (ts("Your happiness"), (CAKE_X - 80, top - 60, BW * 0.6), (CAKE_X + 60, top - 60, BW * 0.52)),
            (ts("So they poison"), (BW / 2, BH * 0.42, BW * 0.66), (BW / 2, BH * 0.4, BW * 0.55)),
            (ts("Once you see"), (BW / 2, BH * 0.5, BW * 0.98), (BW / 2, BH * 0.52, BW * 0.85)),
            (ts("Some people"), (CAKE_X, top - 70, BW * 0.66), (CAKE_X, top - 80, BW * 0.58)),
        ], e)

    def art(self, warm):
        w, h = BW, BH
        n = smooth_noise(w, h, 300, seed=71)
        a = np.zeros((h, w, 3), np.float32)
        wallc = np.array([52, 32, 24], np.float32) * warm + np.array([26, 30, 38], np.float32) * (1 - warm)
        a[:] = wallc * (0.7 + 0.4 * n[..., None])
        # bokeh string lights
        img = to_img(a)
        bk = Image.new("RGB", (w, h), (0, 0, 0)); bd = ImageDraw.Draw(bk)
        for x, y, r, c in self.bokeh:
            col = (255, 180 + int(40 * c), 90) if warm > 0.5 else (90, 100, 120)
            k = 0.55 + 0.45 * c
            bd.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * k * (0.45 + 0.55 * warm)) for v in col))
        bk = bk.filter(ImageFilter.GaussianBlur(9))
        a = np.asarray(img, np.float32) + np.asarray(bk, np.float32) * (0.25 + 0.6 * warm)
        # candle-light pool
        add_light(a, radial(w, h, CAKE_X, CAKE_TOP - 100, w * 0.75, h * 0.38, 1.6), (255, 150, 70), 0.55 * warm + 0.05)
        img = to_img(a)
        d = ImageDraw.Draw(img)
        # the figure seated behind the table (chest-up silhouette)
        fx, fy = BW / 2, TABLE_Y
        figc = (20, 14, 12) if warm > 0.5 else (14, 16, 20)
        rim = (255, 170, 90) if warm > 0.5 else (110, 130, 160)
        d.rounded_rectangle([fx - 250, fy - 400, fx + 250, fy + 200], 170, fill=figc)          # shoulders/torso
        d.rectangle([fx - 55, fy - 500, fx + 55, fy - 380], fill=figc)                        # neck
        d.ellipse([fx - 100, fy - 700, fx + 100, fy - 455], fill=figc)                        # head
        d.arc([fx - 100, fy - 700, fx + 100, fy - 455], 200, 340, fill=rim, width=6 if warm > 0.5 else 4)
        d.arc([fx - 250, fy - 400, fx - 10, fy - 60], 180, 260, fill=rim, width=6 if warm > 0.5 else 4)
        d.arc([fx + 10, fy - 400, fx + 250, fy - 60], 280, 360, fill=rim, width=6 if warm > 0.5 else 4)
        # table + cloth
        cloth_top = np.array([236, 216, 190]) if warm > 0.5 else np.array([150, 160, 172])
        d.polygon([(-200, h), (w + 200, h), (w - 40, TABLE_Y), (40, TABLE_Y)], fill=tuple(int(v * 0.8) for v in cloth_top))
        # plates
        for px in (BW * 0.17, BW * 0.83):
            d.ellipse([px - 170, TABLE_Y + 220, px + 170, TABLE_Y + 300], fill=tuple(int(v * 0.95) for v in cloth_top), outline=tuple(int(v * 0.7) for v in cloth_top), width=6)
        # gift box left
        gx, gy = BW * 0.12, TABLE_Y + 120
        boxc = (150, 30, 40) if warm > 0.5 else (70, 60, 70)
        d.rectangle([gx - 90, gy - 170, gx + 90, gy], fill=boxc)
        d.rectangle([gx - 14, gy - 170, gx + 14, gy], fill=(230, 190, 90) if warm > 0.5 else (140, 140, 150))
        # cake: two tiers
        cx = CAKE_X
        frost = (245, 226, 228) if warm > 0.5 else (176, 180, 190)
        side = (232, 170, 176) if warm > 0.5 else (140, 140, 155)
        b_top, b_bot = CAKE_TOP + 230, CAKE_TOP + 480
        d.rectangle([cx - 360, b_top, cx + 360, b_bot], fill=side)
        d.ellipse([cx - 360, b_bot - 60, cx + 360, b_bot + 60], fill=side)
        d.ellipse([cx - 360, b_top - 60, cx + 360, b_top + 60], fill=frost)
        t_top, t_bot = CAKE_TOP, CAKE_TOP + 230
        d.rectangle([cx - 250, t_top, cx + 250, t_bot], fill=side)
        d.ellipse([cx - 250, t_bot - 45, cx + 250, t_bot + 45], fill=side)
        d.ellipse([cx - 250, t_top - 50, cx + 250, t_top + 50], fill=frost)
        for k in range(-5, 6):    # drips
            x = cx + k * 42
            d.rounded_rectangle([x - 14, t_top, x + 14, t_top + 60 + 30 * ((k * 7) % 3)], 14, fill=frost)
        for k in range(-8, 9):
            x = cx + k * 42
            d.rounded_rectangle([x - 14, b_top, x + 14, b_top + 50 + 25 * ((k * 5) % 3)], 14, fill=frost)
        # candles (sticks only; flames are dynamic)
        for ox, oy in CANDLES:
            x, y = cx + ox, t_top + oy
            d.rectangle([x - 13, y - CANDLE_H, x + 13, y], fill=(250, 246, 236) if warm > 0.5 else (190, 195, 205))
            for s in range(4):
                yy = y - CANDLE_H + 20 + s * 40
                d.polygon([(x - 13, yy), (x + 13, yy - 14), (x + 13, yy), (x - 13, yy + 14)], fill=(220, 80, 90) if warm > 0.5 else (120, 120, 140))
            d.line([(x, y - CANDLE_H), (x, y - CANDLE_H - 18)], fill=(30, 30, 30), width=4)
        img = img.filter(ImageFilter.GaussianBlur(1.2))
        a = np.asarray(img, np.float32)
        if warm < 0.5:
            g = a.mean(axis=2, keepdims=True); a = (g + (a - g) * 0.45) * np.array([0.8, 0.88, 1.05], np.float32)
        return to_img(a)

    def warmth(self, t):
        w = 1 - 0.7 * ease((t - self.t_cold0) / (self.t_cold1 - self.t_cold0))
        w -= 0.2 * ease((t - self.t_poison) / 4)
        return max(w, 0.05)

    def scene(self, t, fi):
        (cx, cy, vw), _ = self.cam.at(t)
        wm = self.warmth(t)
        top = CAKE_TOP

        def dyn(im, x0, y0):
            d = ImageDraw.Draw(im)
            smoke = None
            for k, (ox, oy) in enumerate(CANDLES):
                x, y = CAKE_X + ox - x0, top + oy - CANDLE_H - 18 - y0
                tb = self.t_blow + k * 0.12          # breath passes left -> right
                if k == getattr(self, "cover_out", None):
                    tb = t - 1.6
                if t < tb + 0.25:
                    u = max(0.0, (t - tb) / 0.25)    # 0 = lit, 1 = out
                    fl = 1 + 0.12 * math.sin(t * 23 + k * 2.1) + 0.08 * math.sin(t * 37 + k)
                    hgt = 62 * fl * (1 - u)
                    lean = 6 * math.sin(t * 5 + k) + 40 * ease(u * 1.6)
                    if hgt > 2:
                        paste_center(im, self.fglow, x + lean * 0.5, y - hgt * 0.5, (0.55 + 0.1 * fl) * (1 - u))
                        d.polygon([(x - 15, y - 4), (x + 15, y - 4), (x + lean, y - hgt)], fill=(255, 170, 50, 235))
                        d.ellipse([x - 16, y - 26, x + 16, y + 4], fill=(255, 190, 70, 245))
                        d.ellipse([x - 7, y - 18, x + 7, y + 2], fill=(255, 250, 220, 255))
                else:
                    # smoke wisp rising from the wick
                    age = t - tb - 0.25
                    pts = []
                    for j in range(40):
                        s_ = j / 39
                        hh = s_ * min(60 + age * 260, 640)
                        pts.append((x + 22 * math.sin(s_ * 7 + age * 2.2 + k) * s_ + 30 * s_ * s_, y - hh))
                    alpha = int(max(0, 150 - age * 25))
                    if alpha > 0 and len(pts) > 1:
                        if smoke is None:
                            smoke = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(smoke)
                        sd.line(pts, fill=(205, 205, 215, alpha), width=14, joint="curve")
                        sd.line(pts[:20], fill=(230, 230, 236, min(255, alpha + 40)), width=7)
                    d.ellipse([x - 4, y + 10, x + 4, y + 18], fill=(255, 90, 30, int(max(0, 230 - age * 200))))   # ember
            if smoke is not None:
                im.alpha_composite(smoke.filter(ImageFilter.GaussianBlur(5)))
        base = self.warm_img if wm >= 0.999 else (self.cold_img if wm <= 0.001 else Image.blend(self.cold_img, self.warm_img, wm))
        img = view(base, cx, cy, vw, dyn)
        if t > self.t_blow + 0.4:      # the room loses its candle light
            k = 1 - 0.25 * ease((t - self.t_blow - 0.4) / 0.8)
            img = to_img(np.asarray(img, np.float32) * k)
        return img

    def audio(self):
        n = int(self.duration * SRA)
        tt = np.arange(n) / SRA
        wv = np.array([self.warmth(x) for x in np.arange(0, self.duration, 0.05)])
        wenv = np.interp(tt, np.arange(len(wv)) * 0.05, wv).astype(np.float32)
        # warm music-box arpeggio (C major) that fades as the warmth drains
        bed = np.zeros(n, np.float32)
        notes = [523.25, 659.25, 783.99, 1046.5, 783.99, 659.25]
        step = 0.42
        for k in range(int(self.duration / step)):
            f = notes[k % len(notes)]
            ln = int(1.2 * SRA)
            x = (np.sin(2 * np.pi * f * np.arange(ln) / SRA) + 0.3 * np.sin(4 * np.pi * f * np.arange(ln) / SRA)) * np.exp(-np.arange(ln) / SRA * 4)
            a_put(bed, k * step, x.astype(np.float32), db(-34))
        bed *= wenv ** 2
        cold = a_tone(self.duration, [46.25, 49, 69.3], [1, .7, .4], detune=0.3)[:n] * db(-31)
        bed += cold * (1 - wenv)
        bed += norm(a_lowpass(a_noise(self.duration, 72), 220)[:n], db(-38))
        # the breath that blows the candles out
        bl = a_bandpass(a_noise(1.0, 73), 400, 3500)
        env = np.concatenate([np.linspace(0, 1, int(0.25 * SRA)), np.linspace(1, 0, int(0.75 * SRA)) ** 2])[:len(bl)]
        a_put(bed, self.t_blow - 0.1, norm(bl * env, db(-20)))
        return bed
