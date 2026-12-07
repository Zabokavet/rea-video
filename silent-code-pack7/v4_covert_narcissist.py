"""Video 4 — The Covert Narcissist. Skin: quiet soft-lit living room, muted cold colours. One person on the couch,
head in hands, playing the victim; the camera slowly reveals a second person in the corner, apologizing again."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

BW, BH = 3000, 2880
FLOOR = 2060
AX, BX = 1100, 2560          # seated figure / corner figure


def limb(d, p1, p2, w, col):
    d.line([p1, p2], fill=col, width=int(w))
    for (x, y) in (p1, p2):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)


def seated(d, x, floor, col, rim):
    """Person on couch, side view facing right, bent forward, elbows on knees, head in hands."""
    seat = floor - 500
    hip = (x - 90, seat - 70); knee = (x + 190, seat - 95); ankle = (x + 215, floor - 45)
    sh = (x + 70, seat - 390); head = (x + 215, seat - 330)
    elbow = (x + 175, seat - 150); hand = (x + 240, seat - 285)
    limb(d, hip, knee, 120, col); limb(d, knee, ankle, 88, col)
    d.ellipse([ankle[0] - 40, floor - 75, ankle[0] + 110, floor - 15], fill=col)          # foot
    limb(d, hip, sh, 200, col)                                                          # torso
    limb(d, sh, (head[0] - 40, head[1] + 10), 70, col)                                  # neck
    d.ellipse([head[0] - 74, head[1] - 80, head[0] + 74, head[1] + 76], fill=col)
    limb(d, (sh[0] + 20, sh[1] + 20), elbow, 70, col); limb(d, elbow, hand, 60, col)
    d.ellipse([hand[0] - 45, hand[1] - 55, hand[0] + 50, hand[1] + 45], fill=col)
    d.arc([head[0] - 74, head[1] - 80, head[0] + 74, head[1] + 76], 190, 290, fill=rim, width=7)
    d.arc([sh[0] - 100, sh[1] - 100, sh[0] + 100, sh[1] + 100], 200, 300, fill=rim, width=7)


def standing(d, x, floor, col, rim):
    """Person standing in the corner facing left, head bowed, hands clasped in front (apologizing)."""
    hip = (x, floor - 560); sh = (x - 25, floor - 960); head = (x - 75, floor - 1075)
    hands = (x - 95, floor - 600)
    limb(d, (x - 30, hip[1]), (x - 45, floor - 40), 92, col); limb(d, (x + 30, hip[1]), (x + 30, floor - 40), 92, col)
    d.ellipse([x - 120, floor - 70, x + 10, floor - 10], fill=col); d.ellipse([x - 50, floor - 70, x + 80, floor - 10], fill=col)
    limb(d, hip, sh, 210, col)
    limb(d, sh, (head[0] + 10, head[1] + 30), 70, col)
    d.ellipse([head[0] - 70, head[1] - 76, head[0] + 70, head[1] + 72], fill=col)
    limb(d, (sh[0] - 50, sh[1] + 10), (x - 110, floor - 760), 66, col); limb(d, (x - 110, floor - 760), hands, 58, col)
    limb(d, (sh[0] + 60, sh[1] + 10), (x + 10, floor - 740), 66, col); limb(d, (x + 10, floor - 740), hands, 58, col)
    d.ellipse([hands[0] - 48, hands[1] - 45, hands[0] + 48, hands[1] + 45], fill=col)
    d.arc([head[0] - 70, head[1] - 76, head[0] + 70, head[1] + 72], 150, 250, fill=rim, width=6)
    d.arc([sh[0] - 105, sh[1] - 90, sh[0] + 105, sh[1] + 120], 160, 230, fill=rim, width=6)


class V4(Video):
    hook = "THE QUIET ONE IS THE DANGEROUS ONE"; hook_accent = ("DANGEROUS",); accent = RED; grain = 6.0

    def __init__(self, d, words):
        super().__init__(d, words)
        self.base = self.art()
        ts = self.ts
        e = self.speech_end
        vmax = BH * W / H
        cy = 1500
        self.t_knife = ts("holding the knife.")
        self.t_sigh = ts("sigh,")
        self.cam = Camera([
            (0.0, (AX + 60, cy, 1450), (AX + 60, cy - 30, 1250)),
            (ts("The covert narcissist"), (AX + 120, cy - 120, 1000), (AX + 120, cy - 150, 860)),
            (ts("Every conversation"), (AX + 100, cy - 60, 1200), (AX + 520, cy - 60, 1250)),
            (ts("They never raise"), (AX + 600, cy - 60, 1300), (BX - 200, cy - 120, 1300)),   # the reveal
            (ts("and wait for you"), (BX - 120, cy + 0, 1100), (BX - 110, cy - 20, 950)),
            (ts("Twenty years"), ((AX + BX) / 2 + 60, cy - 40, vmax), ((AX + BX) / 2 + 60, cy - 60, vmax * 0.95)),
            (ts("the victim in every"), (AX + 130, cy - 160, 1050), (AX + 150, cy - 230, 780)),
            (ts("If someone's pain"), (BX - 110, cy + 0, 1050), (BX - 120, cy - 20, 920)),
            (ts("That is not sensitivity."), (AX + 140, cy - 160, 1000), (AX + 140, cy - 160, 900)),
            (ts("That is control,"), ((AX + BX) / 2, cy - 100, 1250), ((AX + BX) / 2 + 60, cy - 60, vmax)),
        ], e)

    def art(self):
        w, h = BW, BH
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        n = smooth_noise(w, h, 300, seed=41) * 0.7 + smooth_noise(w, h, 8, seed=42, octaves=2) * 0.3
        corner = 2300
        a = np.zeros((h, w, 3), np.float32)
        wall = np.array([58, 66, 76], np.float32); side = np.array([40, 46, 55], np.float32)
        a[:] = wall
        a[:, corner:] = side
        a[FLOOR:] = np.array([34, 33, 36], np.float32)
        a *= (0.8 + 0.3 * n[..., None])
        # skirting
        a[FLOOR - 40:FLOOR] *= 0.75
        a[:, corner - 4:corner + 4] *= 0.7
        # window (left), cold moonlight
        wx0, wx1, wy0, wy1 = 160, 700, 560, 1500
        a[wy0:wy1, wx0:wx1] = np.array([120, 150, 185], np.float32) * (0.7 + 0.3 * (1 - (y[wy0:wy1, wx0:wx1] - wy0) / (wy1 - wy0)))[..., None]
        a[wy0:wy1, (wx0 + wx1) // 2 - 10:(wx0 + wx1) // 2 + 10] = (30, 34, 40)
        a[(wy0 + wy1) // 2 - 10:(wy0 + wy1) // 2 + 10, wx0:wx1] = (30, 34, 40)
        add_light(a, radial(w, h, 430, 1000, 1100, 900, 1.6), (90, 115, 150), 0.45)
        # moonlight patch on floor
        fl = np.zeros((h, w), np.float32)
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon([(300, FLOOR + 20), (900, FLOOR + 20), (1700, h), (700, h)], fill=255)
        add_light(a, np.asarray(m.filter(ImageFilter.GaussianBlur(50)), np.float32) / 255, (70, 90, 120), 0.45)
        # floor lamp between figures: soft, muted
        lx = 1850
        add_light(a, radial(w, h, lx, 1100, 900, 800, 1.8), (150, 140, 125), 0.32)
        # picture frame
        img = to_img(a)
        d = ImageDraw.Draw(img)
        d.rectangle([1450, 820, 1820, 1120], fill=(28, 30, 34), outline=(80, 78, 74), width=12)
        d.rectangle([1490, 860, 1780, 1080], fill=(70, 76, 82))
        # lamp
        d.line([(lx, 1080), (lx, FLOOR - 10)], fill=(22, 22, 24), width=16)
        d.ellipse([lx - 110, FLOOR - 30, lx + 110, FLOOR + 10], fill=(22, 22, 24))
        d.polygon([(lx - 90, 880), (lx + 90, 880), (lx + 150, 1100), (lx - 150, 1100)], fill=(214, 204, 182))
        # rug
        d.ellipse([500, FLOOR + 160, 2300, FLOOR + 560], fill=(46, 44, 48))
        # couch
        cx0, cx1 = 520, 1640
        col = (44, 50, 60)
        d.rounded_rectangle([cx0, FLOOR - 860, cx1, FLOOR - 380], 70, fill=(40, 46, 56))       # back
        d.rounded_rectangle([cx0 - 40, FLOOR - 520, cx1 + 40, FLOOR - 220], 50, fill=col)      # seat
        d.rounded_rectangle([cx0 - 120, FLOOR - 680, cx0 + 60, FLOOR - 160], 60, fill=(38, 43, 52))
        d.rounded_rectangle([cx1 - 60, FLOOR - 680, cx1 + 120, FLOOR - 160], 60, fill=(38, 43, 52))
        for fx in (cx0 - 60, cx1 + 40):
            d.rectangle([fx, FLOOR - 170, fx + 34, FLOOR - 40], fill=(20, 20, 22))
        img = img.filter(ImageFilter.GaussianBlur(2))
        # figures (softer silhouettes)
        fig = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fd = ImageDraw.Draw(fig)
        seated(fd, AX, FLOOR - 0, (22, 24, 30, 255), (150, 170, 200, 255))
        standing(fd, BX, FLOOR + 40, (18, 20, 25, 255), (120, 135, 160, 255))
        fig = fig.filter(ImageFilter.GaussianBlur(2.5))
        # shadows under figures
        sh = Image.new("L", (w, h), 0); sd = ImageDraw.Draw(sh)
        sd.ellipse([BX - 220, FLOOR + 0, BX + 160, FLOOR + 80], fill=180)
        img = Image.composite(Image.new("RGB", (w, h), (10, 10, 12)), img, sh.filter(ImageFilter.GaussianBlur(25)))
        img = img.convert("RGBA"); img.alpha_composite(fig)
        a = np.asarray(img.convert("RGB"), np.float32)
        # muted / desaturated cold grade
        g = a.mean(axis=2, keepdims=True)
        a = g + (a - g) * 0.55
        a *= np.array([0.9, 0.97, 1.08], np.float32)
        return to_img(a)

    def scene(self, t, fi):
        (cx, cy, vw), _ = self.cam.at(t)
        img = view(self.base, cx, cy, vw)
        # slow breathing light from the lamp; darker moment at "holding the knife"
        k = 1.0 + 0.03 * math.sin(t * 1.3)
        dk = t - self.t_knife
        if -0.4 < dk < 3.0:
            k *= 1 - 0.28 * math.sin(math.pi * min(max((dk + 0.4) / 3.4, 0), 1))
        if abs(k - 1) > 0.005:
            img = to_img(np.asarray(img, np.float32) * k)
        return img

    def audio(self):
        n = int(self.duration * SRA)
        bed = norm(a_lowpass(a_noise(self.duration, 61), 180)[:n], db(-36))
        bed += a_tone(self.duration, [41.2, 61.7, 98], [1, .5, .2], detune=0.25)[:n] * db(-34)
        # clock tick
        tick = a_bandpass(a_noise(0.03, 62), 2000, 6000) * a_env(int(0.03 * SRA), 0.001, 0.025)
        tock = a_bandpass(a_noise(0.03, 63), 1200, 4000) * a_env(int(0.03 * SRA), 0.001, 0.025)
        for k in range(int(self.duration)):
            a_put(bed, k + 0.2, norm(tick if k % 2 == 0 else tock, db(-31)))
        # a quiet sigh at "sigh,"
        sg = a_bandpass(a_noise(1.3, 64), 300, 2500)
        env = np.sin(np.linspace(0, np.pi, len(sg))) ** 2
        a_put(bed, self.t_sigh - 0.2, norm(sg * env, db(-30)))
        # low swell under the knife line
        sw = a_tone(3.0, [36.7, 55], [1, .5]) * np.sin(np.linspace(0, np.pi, int(3.0 * SRA)))
        a_put(bed, self.t_knife - 1.2, sw, db(-22))
        return bed
