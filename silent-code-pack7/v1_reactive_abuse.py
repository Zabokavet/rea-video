"""Video 1 — Reactive Abuse. Skin: dim interrogation room, two chairs facing, one red recording light."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

S = 1.5                       # base art scale
BW, BH = int(W * S), int(H * S)


def chair(d, x, floor_y, facing, s=1.0, col=(24, 25, 28), rim=(120, 112, 98)):
    """Side-view metal chair. facing=+1 faces right (backrest on left)."""
    seat_w, seat_y = 300 * s, floor_y - 330 * s
    back_x = x - facing * seat_w / 2
    front_x = x + facing * seat_w / 2
    lw = int(16 * s)
    # legs
    d.line([(back_x, seat_y), (back_x - facing * 18 * s, floor_y)], fill=col, width=lw)
    d.line([(front_x, seat_y), (front_x + facing * 18 * s, floor_y)], fill=col, width=lw)
    d.line([(back_x + facing * 30 * s, seat_y), (back_x + facing * 10 * s, floor_y)], fill=col, width=int(lw * .7))
    # seat
    d.rectangle([min(back_x, front_x) - 10 * s, seat_y - 26 * s, max(back_x, front_x) + 10 * s, seat_y + 6 * s], fill=col)
    # backrest posts + panel
    top = seat_y - 380 * s
    d.line([(back_x, seat_y), (back_x - facing * 34 * s, top)], fill=col, width=lw)
    d.polygon([(back_x - facing * 8 * s, top + 20 * s), (back_x - facing * 52 * s, top + 16 * s),
               (back_x - facing * 40 * s, top + 190 * s), (back_x + facing * 2 * s, top + 196 * s)], fill=col)
    # rim light from lamp above: top edges
    d.line([(min(back_x, front_x) - 10 * s, seat_y - 27 * s), (max(back_x, front_x) + 10 * s, seat_y - 27 * s)], fill=rim, width=int(5 * s))
    d.line([(back_x - facing * 52 * s, top + 15 * s), (back_x - facing * 8 * s, top + 19 * s)], fill=rim, width=int(5 * s))


class V1(Video):
    hook = "THEY MADE YOU EXPLODE"; hook_accent = ("EXPLODE",); accent = RED; grain = 8.0

    def __init__(self, d, words):
        super().__init__(d, words)
        self.base = self.art()
        self.led = (int(BW * 0.83), int(BH * 0.255))
        self.glow_s = glow_sprite(40, (255, 30, 25))
        self.glow_b = glow_sprite(160, (255, 20, 20), core=0.05)
        rng = np.random.default_rng(3)
        self.dust = rng.random((45, 4))
        t = self.ts
        self.t_explode = self.ts("explode.")
        e = self.speech_end
        cx, cy = BW / 2, BH * 0.56
        lx, ly = self.led
        self.cam = Camera([
            (0.0, (cx, cy, BW * 0.95), (cx, cy, BW * 0.78)),                       # wide push-in
            (t("A comment here."), (BW * 0.33, BH * 0.6, BW * 0.66), (BW * 0.35, BH * 0.6, BW * 0.58)),
            (t("A door slammed"), (lx, ly + 120, BW * 0.42), (lx, ly + 60, BW * 0.34)),  # red light
            (t("Then one day,"), (cx, cy, BW * 0.85), (cx, cy - 40, BW * 0.68)),
            (t("And that is the moment"), (BW * 0.67, BH * 0.6, BW * 0.66), (BW * 0.65, BH * 0.6, BW * 0.58)),
            (t("Because now they can"), (BW * 0.36, BH * 0.6, BW * 0.6), (BW * 0.38, BH * 0.6, BW * 0.5)),
            (t("This is called"), (cx, cy, BW * 0.98), (cx, cy - 30, BW * 0.84)),
            (t("They manufacture"), (lx, ly + 80, BW * 0.5), (lx, ly + 40, BW * 0.38)),
            (t("So remember this:"), (BW * 0.66, BH * 0.6, BW * 0.6), (BW * 0.64, BH * 0.6, BW * 0.5)),
            (t("They are the director."), (cx, cy, BW * 0.9), (BW * 0.6, cy - 120, BW * 0.7)),
            (t("And your reaction was"), (lx - 80, ly + 280, BW * 0.75), (lx - 10, ly + 30, BW * 0.26)),
        ], e)

    def art(self):
        w, h = BW, BH
        n = smooth_noise(w, h, 260, seed=1) * 0.6 + smooth_noise(w, h, 18, seed=2, octaves=2) * 0.4
        wall_h = int(h * 0.64)
        a = np.zeros((h, w, 3), np.float32)
        base_wall = np.array([30, 33, 38], np.float32)
        a[:wall_h] = base_wall * (0.55 + 0.6 * n[:wall_h, :, None])
        # floor: darker, perspective streaks
        fl = np.array([20, 20, 22], np.float32)
        a[wall_h:] = fl * (0.6 + 0.5 * n[wall_h:, :, None])
        a[wall_h - 3:wall_h + 3] *= 0.5
        # lamp cone (volumetric) from top centre
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        lampx, lampy = w / 2, h * 0.17
        spread = (y - lampy) * 0.55 + 60
        cone = np.clip(1 - np.abs(x - lampx) / np.maximum(spread, 1), 0, 1) ** 1.6 * (y > lampy)
        cone *= np.clip(1 - (y - lampy) / (h * 0.75), 0, 1) ** 0.6
        add_light(a, cone, (150, 140, 120), 0.32)
        # pool of light on floor + on wall behind
        add_light(a, radial(w, h, w / 2, h * 0.78, w * 0.48, h * 0.1, 1.5), (170, 158, 135), 0.75)
        add_light(a, radial(w, h, w / 2, h * 0.42, w * 0.55, h * 0.22, 1.8), (120, 115, 100), 0.35)
        img = to_img(a)
        d = ImageDraw.Draw(img)
        # lamp cord + shade
        d.line([(lampx, 0), (lampx, lampy - 60)], fill=(10, 10, 10), width=8)
        d.polygon([(lampx - 40, lampy - 70), (lampx + 40, lampy - 70), (lampx + 150, lampy + 5), (lampx - 150, lampy + 5)], fill=(18, 18, 18))
        d.ellipse([lampx - 150, lampy - 12, lampx + 150, lampy + 22], fill=(255, 238, 200))
        # chairs
        floor_y = h * 0.8
        chair(d, w * 0.3, floor_y, +1, s=1.55)
        chair(d, w * 0.7, floor_y, -1, s=1.55)
        # recording camera on wall mount, upper right
        cx, cy = w * 0.83, h * 0.255
        d.line([(w, cy - 140), (cx + 60, cy - 60)], fill=(14, 14, 15), width=18)
        d.rounded_rectangle([cx - 110, cy - 70, cx + 90, cy + 50], 18, fill=(16, 16, 18))
        d.polygon([(cx - 110, cy - 50), (cx - 190, cy - 75), (cx - 190, cy + 55), (cx - 110, cy + 30)], fill=(12, 12, 13))
        d.ellipse([cx - 205, cy - 60, cx - 175, cy + 40], fill=(8, 8, 10), outline=(60, 60, 66), width=4)
        img = img.filter(ImageFilter.GaussianBlur(1.6))
        # chair shadows on floor
        sh = Image.new("L", (w, h), 0); sd = ImageDraw.Draw(sh)
        for xx in (w * 0.31, w * 0.69):
            sd.ellipse([xx - 300, floor_y - 30, xx + 300, floor_y + 50], fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(30))
        img = Image.composite(Image.new("RGB", (w, h), (5, 5, 6)), img, sh)
        return img

    def scene(self, t, fi):
        (cx, cy, vw), shot = self.cam.at(t)
        # explode: shake + red flash
        dt = t - self.t_explode
        shake = 0
        if 0 <= dt < 0.9:
            shake = 28 * (1 - dt / 0.9)
            cx += shake * math.sin(t * 90); cy += shake * math.cos(t * 77)
        blink = 0.55 + 0.45 * (0.5 + 0.5 * math.cos(2 * math.pi * t / 1.6)) ** 3
        lx, ly = self.led

        def dyn(im, x0, y0):
            # dust in lamp cone
            d = ImageDraw.Draw(im)
            for k, (px, py, sp, sz) in enumerate(self.dust):
                yy = (py * BH * 0.62 + BH * 0.2 + t * (6 + 14 * sp)) % (BH * 0.62) + BH * 0.2
                xx = BW / 2 + (px - 0.5) * (yy - BH * 0.17) * 0.9 + 18 * math.sin(t * 0.4 + k)
                r = 1.2 + 2.6 * sz
                a = int(25 + 45 * sz)
                d.ellipse([xx - x0 - r, yy - y0 - r, xx - x0 + r, yy - y0 + r], fill=(220, 210, 190, a))
            paste_center(im, self.glow_b, lx - x0 - 190, ly - y0 - 10, 0.35 * blink)
            paste_center(im, self.glow_s, lx - x0 - 190, ly - y0 - 10, blink)
        img = view(self.base, cx, cy, vw, dyn)
        if 0 <= dt < 0.6:
            k = (1 - dt / 0.6) ** 1.5 * 0.55
            a = np.asarray(img, np.float32)
            a = a * (1 - k) + np.array([200, 20, 15], np.float32) * k + a * k * 0.8
            img = to_img(a)
        return img

    def audio(self):
        n = int(self.duration * SRA)
        bed = a_lowpass(a_noise(self.duration, 1), 140) * 2.0          # room rumble
        bed = norm(bed, db(-30))
        hum = a_tone(self.duration, [60, 120, 180], [1, .5, .25]) * db(-44)
        bed = bed[:n] + hum[:n]
        # low drone swell
        dr = a_tone(self.duration, [43.65, 65.4], [1, .6], detune=0.4) * db(-34)
        bed += dr[:n] * np.linspace(0.6, 1.0, n)
        # explosion hit: sub boom + noise burst
        boom = (a_tone(1.6, [48]) * np.exp(-np.arange(int(1.6 * SRA)) / SRA * 3.0)
                + a_lowpass(a_noise(1.6, 4), 900) * 2.5 * np.exp(-np.arange(int(1.6 * SRA)) / SRA * 6))
        a_put(bed, self.t_explode - 0.03, norm(boom, db(-9)))
        # door slam
        ds = self.ts("slammed")
        slam = a_lowpass(a_noise(0.6, 9), 500) * np.exp(-np.arange(int(0.6 * SRA)) / SRA * 14)
        a_put(bed, ds + 0.05, norm(slam, db(-16)))
        # soft rec beep on red light shots
        for k in (self.ts("A door slammed"), self.ts("They manufacture"), self.ts("And your reaction was")):
            b = a_tone(0.12, [1760]) * a_env(int(0.12 * SRA), 0.005, 0.06)
            a_put(bed, k, b, db(-34))
        return bed
