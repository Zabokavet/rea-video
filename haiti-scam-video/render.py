"""16:9 YouTube video: intro (speaker, background replaced) + illustrated explainer, with Creole captions.

usage: render.py WORKDIR still t1 t2 ...  |  render.py WORKDIR chunk a b out.mp4  |  render.py WORKDIR info
WORKDIR holds fr/ (enhanced intro frames), al/ (mattes), voice_map.json.
"""
import json, math, os, sys, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "silent-code", "tools"))
import icons
from engine import aa, vgrad, radial, ease, lerp, rgba, cached, icon_image
from captions import INTRO, VOICE

D = sys.argv[1]
YW, YH, FPS = 1920, 1080, 30
SZ = (YW, YH)
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FBO = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FSB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
CY = (70, 205, 255); RED = (235, 55, 65); GRN = (70, 220, 140); GOLD = (255, 200, 80); WHITE = (245, 246, 250)
NAVY = (12, 22, 48); HB = (0, 32, 159); HR = (210, 16, 52)  # Haitian flag blue / red

INTRO_DUR = 19.85; GAP = 0.5; VOFF = INTRO_DUR + GAP
IV = json.load(open(f"{D}/voice_map.json"))
VDUR = sum(b - a for a, b in IV)
OUTRO = 4.0
TOTAL = VOFF + VDUR + OUTRO


def vm(t):
    """original voice time -> output time"""
    acc = 0.0
    for a, b in IV:
        if t >= b: acc += b - a
        elif t >= a: return VOFF + acc + t - a
        else: return VOFF + acc
    return VOFF + acc


def F(path, size): return cached(("font", path, size), lambda: ImageFont.truetype(path, size))
def C(c=(0, 0, 0, 0)): return Image.new("RGBA", SZ, c)
def app(g, t0, d=0.4): return ease((g - t0) / d)


def text(im, xy, s, size, col=WHITE, font=FBO, anchor="la", alpha=1.0, stroke=0):
    if alpha <= 0.01: return
    lay = C(); d = ImageDraw.Draw(lay)
    d.text(xy, s, font=F(font, size), fill=rgba(col, 255 * alpha), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, int(255 * alpha)))
    im.alpha_composite(lay)


def panel(im, x0, y0, x1, y1, alpha=1.0, border=CY, fill=(14, 28, 60)):
    if alpha <= 0.01: return
    def f(d, k):
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=26 * k, fill=rgba(fill, 225 * alpha), outline=rgba(border, 200 * alpha), width=int(3 * k))
    im.alpha_composite(aa(SZ, f, 1))


def icon(im, name, cx, cy, size, col=CY, alpha=1.0, t=0.0, u=1.0, q=None, col2=WHITE, dark=(10, 18, 40)):
    if alpha <= 0.01: return
    ic = icon_image(name, size, t, u, q, col, col2, dark)
    if alpha < 1: ic.putalpha(ic.split()[3].point(lambda v: int(v * alpha)))
    im.alpha_composite(ic, (int(cx - size / 2), int(cy - size / 2)))


def zoomc(img, z, cx=0.5, cy=0.5):
    if abs(z - 1) < 1e-4: return img
    w, h = YW / z, YH / z
    x0 = cx * YW - w * cx; y0 = cy * YH - h * cy
    return img.resize(SZ, Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


# ---------------- backgrounds ----------------
def bg_base():
    im = vgrad([(0, (10, 20, 46)), (1, (3, 7, 18))], SZ)
    im.alpha_composite(radial(380, 300, 900, HB, 0.35, SZ))
    im.alpha_composite(radial(1650, 900, 800, HR, 0.18, SZ))
    d = ImageDraw.Draw(im)
    for i in range(-20, 21):  # perspective floor grid
        d.line([(960 + i * 40, 640), (960 + i * 260, YH)], fill=(60, 140, 220, 40), width=1)
    for j in range(8):
        y = 640 + (YH - 640) * (j / 8) ** 1.7
        d.line([(0, y), (YW, y)], fill=(60, 140, 220, 35), width=1)
    return im


HEX = "0123456789ABCDEF"
RAIN = [(random.Random(i).uniform(0, YW), random.Random(i * 3).uniform(0, YH), random.Random(i * 7).uniform(40, 110)) for i in range(46)]


def bg(g, glyphs=True):
    im = cached("bg", bg_base).copy()
    if glyphs:
        lay = C(); d = ImageDraw.Draw(lay); f = F(FSB, 22)
        for i, (x, y, sp) in enumerate(RAIN):
            yy = (y + g * sp) % (YH + 200) - 100
            s = "".join(HEX[(i * 7 + int(g * 3) + j) % 16] for j in range(2))
            d.text((x, yy), s, font=f, fill=(80, 170, 255, 45))
        im.alpha_composite(lay)
    return im


# ---------------- reusable drawings ----------------
def hacker(im, x, y, s, g, glow=CY):
    """hooded figure behind a glowing laptop, (x, y) = top centre of the laptop lid"""
    fl = 0.85 + 0.15 * math.sin(g * 9)
    hx, hy = x, y - 250 * s
    im.alpha_composite(radial(hx, hy + 60 * s, 260 * s, glow, 0.30 * fl, SZ))
    def f(d, k):
        P = lambda pts: [(px * k, py * k) for px, py in pts]
        d.rounded_rectangle([(x - 300 * s) * k, (y - 110 * s) * k, (x + 300 * s) * k, (y + 260 * s) * k], radius=120 * s * k, fill=(8, 10, 18, 255))
        d.polygon(P([(hx - 150 * s, hy + 150 * s), (hx - 135 * s, hy - 40 * s), (hx - 70 * s, hy - 130 * s), (hx + 10 * s, hy - 160 * s), (hx + 90 * s, hy - 120 * s), (hx + 140 * s, hy - 40 * s), (hx + 150 * s, hy + 150 * s)]), fill=(10, 13, 22, 255))
        d.ellipse([(hx - 82 * s) * k, (hy - 70 * s) * k, (hx + 82 * s) * k, (hy + 120 * s) * k], fill=(2, 3, 6, 255))
        d.line(P([(hx - 135 * s, hy - 40 * s), (hx - 70 * s, hy - 130 * s), (hx + 10 * s, hy - 160 * s)]), fill=rgba(glow, 90), width=int(4 * k))
        d.polygon(P([(x - 210 * s, y), (x + 210 * s, y), (x + 230 * s, y + 230 * s), (x - 230 * s, y + 230 * s)]), fill=(26, 32, 46, 255))
        d.polygon(P([(x - 210 * s, y), (x + 210 * s, y), (x + 230 * s, y + 230 * s), (x - 230 * s, y + 230 * s), (x - 210 * s, y)]), outline=rgba(glow, 200), width=int(3 * k))
        d.rectangle([(x - 280 * s) * k, (y + 230 * s) * k, (x + 280 * s) * k, (y + 252 * s) * k], fill=(44, 50, 66, 255))
    im.alpha_composite(aa(SZ, f))
    im.alpha_composite(radial(hx, hy + 70 * s, 90 * s, glow, 0.35 * fl, SZ))
    d = ImageDraw.Draw(im)
    for i in (-1, 1):
        d.ellipse([hx + i * 32 * s - 7 * s, hy + 30 * s - 4 * s, hx + i * 32 * s + 7 * s, hy + 30 * s + 4 * s], fill=rgba(glow, 230))


def phone(im, cx, cy, s, g, screen=None, ring=False, alpha=1.0):
    w, h = 300 * s, 600 * s
    sh = math.sin(g * 40) * 6 * s if ring and (g % 1.2) < 0.5 else 0
    x0, y0 = cx - w / 2 + sh, cy - h / 2
    def f(d, k):
        d.rounded_rectangle([x0 * k, y0 * k, (x0 + w) * k, (y0 + h) * k], radius=44 * s * k, fill=(8, 10, 16, int(255 * alpha)), outline=(120, 130, 150, int(255 * alpha)), width=int(5 * k))
        d.rounded_rectangle([(x0 + 16 * s) * k, (y0 + 40 * s) * k, (x0 + w - 16 * s) * k, (y0 + h - 40 * s) * k], radius=20 * s * k, fill=(16, 26, 50, int(255 * alpha)))
    im.alpha_composite(aa(SZ, f))
    if ring and (g % 1.2) < 0.5:
        for i in range(3):
            r = 200 * s + i * 40 * s
            ImageDraw.Draw(im).arc([cx - r, cy - r, cx + r, cy + r], 300, 60, fill=rgba(GRN, 180 - 50 * i), width=4)
            ImageDraw.Draw(im).arc([cx - r, cy - r, cx + r, cy + r], 120, 240, fill=rgba(GRN, 180 - 50 * i), width=4)
    if screen: screen(im, x0 + 16 * s, y0 + 40 * s, w - 32 * s, h - 80 * s)


def bubble(im, x, y, w, h, title, body, col=CY, alpha=1.0, tsize=30, bsize=40):
    panel(im, x, y, x + w, y + h, alpha, border=col)
    text(im, (x + 28, y + 22), title, tsize, col, FBO, alpha=alpha)
    text(im, (x + 28, y + 26 + tsize + 14), body, bsize, WHITE, FB, alpha=alpha)


def stamp(im, x, y, s, label, col=RED, alpha=1.0, rot=-12):
    if alpha <= 0.01: return
    lay = Image.new("RGBA", (700, 260))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 690, 250], radius=24, outline=rgba(col, 255 * alpha), width=12)
    d.text((350, 130), label, font=F(FB, 120), fill=rgba(col, 255 * alpha), anchor="mm")
    lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * s), int(lay.height * s)), Image.BILINEAR)
    im.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))


def building(im, x, y, w, h, label, kind, alpha=1.0, hit=0.0):
    def f(d, k):
        d.rectangle([(x - w / 2) * k, (y - h) * k, (x + w / 2) * k, y * k], fill=(18, 30, 60, int(255 * alpha)), outline=rgba(CY, 160 * alpha), width=int(3 * k))
        if kind == "bank":
            d.polygon([((x - w / 2 - 20) * k, (y - h) * k), ((x + w / 2 + 20) * k, (y - h) * k), (x * k, (y - h - 70) * k)], fill=(18, 30, 60, int(255 * alpha)), outline=rgba(CY, 160 * alpha))
            for i in range(4):
                cx = x - w / 2 + w * (i + 0.5) / 4
                d.rectangle([(cx - 10) * k, (y - h + 30) * k, (cx + 10) * k, (y - 20) * k], fill=rgba(CY, 120 * alpha))
        else:
            for r in range(int(h // 50)):
                for c in range(int(w // 50)):
                    d.rectangle([(x - w / 2 + 15 + c * 50) * k, (y - h + 15 + r * 50) * k, (x - w / 2 + 40 + c * 50) * k, (y - h + 40 + r * 50) * k], fill=rgba(GOLD, 110 * alpha))
            if kind == "tel":
                d.line([(x * k, (y - h) * k), (x * k, (y - h - 110) * k)], fill=rgba(CY, 255 * alpha), width=int(6 * k))
    im.alpha_composite(aa(SZ, f))
    if hit > 0: im.alpha_composite(radial(x, y - h / 2, w, RED, 0.4 * hit, SZ))
    text(im, (x, y + 22), label, 30, WHITE, FBO, "ma", alpha)


def card(im, x, y, w, h, lines, col=CY, alpha=1.0, title=None):
    panel(im, x, y, x + w, y + h, alpha, border=col)
    yy = y + 24
    if title: text(im, (x + 26, yy), title, 28, col, FBO, alpha=alpha); yy += 48
    for a, b in lines:
        text(im, (x + 26, yy), a, 26, (170, 190, 220), FSB, alpha=alpha)
        text(im, (x + w - 26, yy), b, 30, WHITE, FB, "ra", alpha=alpha); yy += 52


def money(im, x, y, s, alpha=1.0):
    def f(d, k):
        d.rounded_rectangle([(x - 70 * s) * k, (y - 36 * s) * k, (x + 70 * s) * k, (y + 36 * s) * k], radius=8 * s * k, fill=(40, 120, 70, int(255 * alpha)), outline=(120, 230, 150, int(255 * alpha)), width=int(3 * k))
        d.ellipse([(x - 20 * s) * k, (y - 20 * s) * k, (x + 20 * s) * k, (y + 20 * s) * k], outline=(160, 240, 180, int(255 * alpha)), width=int(3 * k))
    im.alpha_composite(aa(SZ, f))


def title(im, s, g, t0, col=WHITE, y=80, size=64):
    a = app(g, t0)
    text(im, (YW / 2, y + (1 - a) * 20), s, size, col, FB, "ma", a, stroke=0)


# ---------------- intro ----------------
CROP = (0, 300, 1080, 1920)
PH = YH; PW = int(1080 * PH / (CROP[3] - CROP[1]))
PX = YW - PW
EDGE = Image.fromarray((np.clip(np.linspace(0, 1, 1080) / 0.16, 0, 1) * 255).astype(np.uint8)[None, :].repeat(1620, 0), 'L')


def intro_frame(g):
    im = bg(g)
    im.alpha_composite(cached("introglow", lambda: radial(PX + PW / 2, 520, 620, CY, 0.22, SZ)))
    for i, (nm, x, y, s) in enumerate([("shield", 230, 840, 150), ("lock", 760, 830, 120), ("phone", 560, 900, 120)]):
        icon(im, nm, x, y + math.sin(g * 1.3 + i) * 10, s, CY, 0.55 * app(g, 0.8 + i * 0.3))
    fi = min(595, int(g * 30)) + 1
    fr = Image.open(f"{D}/fr/{fi:04d}.jpg").crop(CROP).resize((PW, PH), Image.LANCZOS)
    al = Image.open(f"{D}/al/{fi:04d}.png").crop(CROP)
    al = Image.fromarray((np.asarray(al, np.float32) * np.asarray(EDGE, np.float32) / 255).astype(np.uint8), "L").resize((PW, PH), Image.LANCZOS)
    rimg = Image.new("RGBA", (PW, PH), rgba(CY)); rimg.putalpha(al.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(rimg, (PX - 6, -4))
    person = fr.convert("RGBA"); person.putalpha(al)
    im.alpha_composite(person, (PX, 0))
    # title block
    a1, a2, a3 = app(g, 0.3), app(g, 0.7), app(g, 1.1)
    def tag(d, k):
        d.rounded_rectangle([110 * k, 150 * k, 470 * k, 214 * k], radius=12 * k, fill=rgba(RED, 255 * a1))
    if a1 > 0: im.alpha_composite(aa(SZ, tag)); text(im, (290, 182), "ATANSYON!", 38, WHITE, FB, "mm", a1)
    text(im, (110, 250 + (1 - a2) * 20), "Eskwokri", 104, WHITE, FB, alpha=a2)
    text(im, (110, 365 + (1 - a2) * 20), "Kòd 6 Chif la", 104, GOLD, FB, alpha=a2)
    text(im, (114, 500), "Kòman pirat yo vide kont bank moun,", 40, (200, 215, 240), FBO, alpha=a3)
    text(im, (114, 552), "ak kòman pou w pwoteje tèt ou.", 40, (200, 215, 240), FBO, alpha=a3)
    def flag(d, k):
        d.rectangle([110 * k, 630 * k, 230 * k, 642 * k], fill=rgba(HB, 255 * a3)); d.rectangle([230 * k, 630 * k, 350 * k, 642 * k], fill=rgba(HR, 255 * a3))
    if a3 > 0: im.alpha_composite(aa(SZ, flag, 1))
    return im


# ---------------- explainer scenes (start times on the ORIGINAL voice clock) ----------------
def s_leak(g, t0):
    im = bg(g)
    title(im, "DATA LEAK", g, t0, RED)
    hits = [vm(3.0), vm(4.3), vm(5.6)]
    for i, (x, lab, kind) in enumerate([(300, "BANK", "bank"), (620, "KONPAYI TELEFÒN", "tel"), (940, "LÒT KONPAYI", "co")]):
        building(im, x, 700, 220, 300, lab, kind, app(g, t0 + 0.2 * i), app(g, hits[i]))
        if g > hits[i]: stamp(im, x, 520, 0.36, "PIRATE", RED, app(g, hits[i], 0.25))
    hacker(im, 1560, 740, 0.9, g)
    items = [("IMÈL", vm(10.0)), ("NIMEWO", vm(11.4)), ("MODPAS", vm(12.6)), ("SOSYAL ***-**-1234", vm(14.5))]
    for i, (lab, te) in enumerate(items):
        p = ease((g - te) / 1.6)
        if p <= 0: continue
        x0, y0 = 300 + (i % 3) * 320, 450; x1, y1 = 1300, 300 + i * 90
        x = lerp(x0, x1, p); y = lerp(y0, y1, p) - math.sin(p * math.pi) * 120
        panel(im, x - 150, y - 34, x + 150, y + 34, min(1, p * 3), border=GOLD)
        text(im, (x, y), lab, 28, GOLD, FB, "mm", min(1, p * 3))
    return im


BANKS = [("JP MORGAN CHASE", 24.8), ("WELLS FARGO", 28.7), ("BANK OF AMERICA", 32.4), ("+ YON PIL LÒT BANK", 36.5)]


def s_login(g, t0):
    im = bg(g)
    title(im, "Yo eseye konekte sou kont bank ou", g, t0, WHITE, size=56)
    hacker(im, 420, 760, 0.8, g)
    panel(im, 820, 230, 1340, 760)
    text(im, (1080, 270), "KONEKTE", 36, CY, FB, "ma")
    for i, (lab, val) in enumerate([("Imèl", "j••••@gmail.com"), ("Modpas", "••••••••••")]):
        y = 360 + i * 140
        text(im, (860, y), lab, 26, (170, 190, 220), FSB)
        panel(im, 860, y + 36, 1300, y + 100, border=(90, 110, 150), fill=(8, 16, 36))
        n = int(max(0, min(1, (g - t0 - 1 - i * 1.2) / 1.0)) * len(val))
        text(im, (884, y + 68), val[:n], 30, WHITE, FBO, "lm")
    pul = 0.5 + 0.5 * math.sin(g * 4)
    panel(im, 960, 650, 1200, 720, border=CY, fill=(30, 90, 160))
    text(im, (1080, 685), "ANTRE", 30, WHITE, FB, "mm")
    for i, (b, te) in enumerate(BANKS):
        a = app(g, vm(te))
        panel(im, 1420, 260 + i * 120, 1840, 350 + i * 120, a, border=GOLD if i < 3 else CY)
        text(im, (1630, 305 + i * 120), b, 32, WHITE, FB, "mm", a)
    return im


def s_reuse(g, t0):
    im = bg(g)
    title(im, "Menm modpas la pou plizyè kont = DANJE", g, t0, GOLD, size=56)
    icon(im, "key", 960, 560, 300, GOLD, app(g, t0 + 0.3), g)
    accs = [("BANK", "box"), ("IMÈL", "envelope"), ("SOSYAL", "lock"), ("TELEFÒN", "phone")]
    for i, (lab, ic) in enumerate(accs):
        ang = -math.pi / 2 + i * math.pi / 2 + math.pi / 4
        x, y = 960 + math.cos(ang) * 520, 560 + math.sin(ang) * 300
        a = app(g, t0 + 0.8 + i * 0.4)
        ImageDraw.Draw(im).line([(960, 560), (x, y)], fill=rgba(GOLD, 120 * a), width=4)
        icon(im, "lock", x, y - 20, 170, RED if g < vm(44.5) else GRN, a, g, q={"open": 1 if g > vm(44.5) else 0})
        text(im, (x, y + 80), lab, 30, WHITE, FB, "ma", a)
    return im


def s_otp(g, t0):
    im = bg(g)
    title(im, "Bank lan pwoteje w ak yon kòd 6 chif", g, t0, WHITE, size=56)
    hacker(im, 330, 780, 0.7, g, glow=RED)
    panel(im, 640, 360, 1040, 560, app(g, t0 + 0.5), border=RED)
    text(im, (840, 400), "NOUVO APARÈY", 30, RED, FB, "ma", app(g, t0 + 0.5))
    text(im, (840, 470), "Bloke jiskaske", 30, WHITE, FBO, "ma", app(g, t0 + 0.8))
    text(im, (840, 510), "ou bay kòd la", 30, WHITE, FBO, "ma", app(g, t0 + 0.8))
    icon(im, "shield", 840, 740, 220, CY, app(g, t0 + 0.6), g)
    ts = vm(55.0)
    def scr(im2, x, y, w, h):
        a = app(g, ts)
        panel(im2, x + 14, y + 80, x + w - 14, y + 300, a, border=GRN)
        text(im2, (x + 34, y + 100), "MESAJ • BANK", 24, GRN, FBO, alpha=a)
        text(im2, (x + 34, y + 150), "Kòd verifikasyon ou:", 24, WHITE, FSB, alpha=a)
        text(im2, (x + w / 2, y + 240), "482 917", 54, GOLD, FB, "mm", a)
    phone(im, 1420, 600, 1.15, g, scr)
    return im


def s_call(g, t0):
    im = bg(g)
    title(im, "Apre sa, pirat la RELE OU", g, t0, RED, size=60)
    def scr(im2, x, y, w, h):
        text(im2, (x + w / 2, y + 90), "Apèl k ap antre", 26, (170, 190, 220), FSB, "mm")
        text(im2, (x + w / 2, y + 160), "\"BANK\"", 46, WHITE, FB, "mm")
        for i, c in enumerate((RED, GRN)):
            cx = x + w * (0.27 + 0.46 * i)
            ImageDraw.Draw(im2).ellipse([cx - 46, y + h - 150, cx + 46, y + h - 58], fill=rgba(c))
    phone(im, 400, 600, 1.15, g, scr, ring=True)
    hacker(im, 1500, 800, 0.62, g, glow=RED)
    lines = [("Non konplè", "Jean ••••••"), ("Dat nesans", "••/••/19••"), ("4 dènye chif sosyal", "6789"), ("Telefòn", "(•••) •••-4410")]
    a = app(g, t0 + 1.5)
    card(im, 760, 260, 560, 300, [(l, v) for l, v in lines[:max(0, min(4, int((g - t0 - 1.5) / 1.3) + 1))]], RED, a, "YO GEN TOUT ENFÒMASYON W")
    if g > vm(68.6):
        bubble(im, 760, 620, 560, 170, "PIRAT LA DI:", "\"Nou se JP Morgan...\"", GOLD, app(g, vm(68.6)))
    return im


def s_fake(g, t0):
    im = bg(g)
    title(im, "Yo fè w kwè se bank ou", g, t0, WHITE, size=58)
    a = app(g, t0 + 0.4)
    panel(im, 160, 250, 900, 520, a, border=RED, fill=(50, 14, 22))
    icon(im, "bolt", 250, 385, 130, RED, a, g)
    text(im, (330, 300), "ALÈT", 34, RED, FB, alpha=a)
    text(im, (330, 360), "Yon moun ap eseye antre", 36, WHITE, FBO, alpha=a)
    text(im, (330, 410), "sou kont ou!", 36, WHITE, FBO, alpha=a)
    text(im, (330, 465), "\"Nou pral sekirize l pou ou.\"", 30, GOLD, FSB, alpha=app(g, vm(79.0)))
    hacker(im, 1450, 790, 0.62, g, glow=RED)
    tr = ease((g - vm(96.0)) / max(1, vm(106.5) - vm(96.0)))
    panel(im, 160, 620, 900, 760, app(g, vm(91.9)))
    text(im, (190, 645), "KONFYANS OU NAN APÈL LA", 28, CY, FB, alpha=app(g, vm(91.9)))
    def bar(d, k):
        d.rounded_rectangle([190 * k, 700 * k, 870 * k, 735 * k], radius=16 * k, fill=(30, 40, 70, 255))
        if tr > 0: d.rounded_rectangle([190 * k, 700 * k, (190 + 680 * max(0.04, tr)) * k, 735 * k], radius=16 * k, fill=rgba(GOLD))
    if g > vm(91.9): im.alpha_composite(aa(SZ, bar))
    if g > vm(86.2):
        bubble(im, 960, 250, 520, 190, "PIRAT LA DI:", "\"Ba m kòd 6 chif la\"", GOLD, app(g, vm(88.6)), 26, 36)
    return im


def s_drain(g, t0):
    im = bg(g)
    title(im, "Yon sèl kòd... epi kont ou VID", g, t0, RED, size=60)
    tc = vm(109.5)
    def scr(im2, x, y, w, h):
        text(im2, (x + w / 2, y + 120), "Kòd ou:", 26, WHITE, FSB, "mm")
        text(im2, (x + w / 2, y + 190), "482 917", 52, GOLD, FB, "mm")
    phone(im, 300, 600, 1.0, g, scr)
    p = ease((g - tc) / 1.4)
    if p > 0:
        x = lerp(420, 900, p)
        panel(im, x - 110, 560, x + 110, 640, min(1, p * 3), border=GOLD)
        text(im, (x, 600), "482 917", 34, GOLD, FB, "mm", min(1, p * 3))
    hacker(im, 1060, 820, 0.5, g, glow=RED)
    panel(im, 1300, 250, 1820, 800, app(g, t0 + 0.5))
    text(im, (1560, 290), "KONT BANK OU", 32, CY, FB, "ma", app(g, t0 + 0.5))
    dr = ease((g - vm(111.4)) / max(1, vm(121.0) - vm(111.4)))
    bal = 8450.0 * (1 - dr)
    text(im, (1560, 420), f"${bal:,.2f}", 72, GRN if dr < 0.6 else RED, FB, "mm", app(g, t0 + 0.5))
    if dr > 0:
        icon(im, "lock", 1560, 600, 160, RED, 1, g, q={"open": 1})
        text(im, (1560, 720), "ANTRE: AKSÈ BAY", 30, RED, FB, "mm")
    return im


def s_out(g, t0):
    im = bg(g)
    title(im, "Lajan an soti...", g, t0, RED, size=60)
    for i, (lab, te) in enumerate([("VOLE LAJAN", 123.0), ("ZELLE", 124.2), ("TRANZAKSYON", 125.0), ("ACHTE KRIPTO", 126.4)]):
        a = app(g, vm(te))
        x = 260 + i * 470
        panel(im, x - 200, 300, x + 200, 400, a, border=RED)
        text(im, (x, 350), lab, 38, WHITE, FB, "mm", a)
    rng = random.Random(3)
    for i in range(16):
        ph = ((g - t0) * 0.5 + rng.random()) % 1
        money(im, 200 + rng.random() * 1520, 1000 - ph * 520, 0.9, (1 - ph) * app(g, t0 + 0.5))
    return im


def s_hangup(g, t0):
    im = bg(g, False)
    im.alpha_composite(radial(960, 520, 700, RED, 0.25 + 0.1 * math.sin(g * 6), SZ))
    text(im, (960, 120), "BE CAREFUL!", 60, GOLD, FB, "ma", app(g, t0))
    text(im, (960, 230), "Si yon bank rele w:", 50, WHITE, FBO, "ma", app(g, vm(129.7)))
    s = 1 + 0.06 * math.sin(g * 5)
    a = app(g, vm(133.1))
    def f(d, k):
        d.ellipse([(960 - 170 * s) * k, (520 - 170 * s) * k, (960 + 170 * s) * k, (520 + 170 * s) * k], fill=rgba(RED, 255 * a))
        d.rounded_rectangle([(860) * k, (495) * k, (1060) * k, (555) * k], radius=26 * k, fill=(255, 255, 255, int(255 * a)))
    im.alpha_composite(aa(SZ, f))
    text(im, (960, 790), "RAKWOCHE!", 120, RED, FB, "mm", a, stroke=4)
    return im


def s_callback(g, t0):
    im = bg(g)
    title(im, "Rele bank lan OU MENM, ak nimewo ki dèyè kat ou", g, t0, WHITE, size=50)
    a = app(g, vm(138.6))
    def cardback(d, k):
        d.rounded_rectangle([420 * k, 280 * k, 1500 * k, 900 * k], radius=40 * k, fill=(30, 40, 70, int(255 * a)), outline=rgba(CY, 200 * a), width=int(4 * k))
        d.rectangle([420 * k, 360 * k, 1500 * k, 470 * k], fill=(5, 5, 8, int(255 * a)))
        d.rounded_rectangle([480 * k, 540 * k, 1100 * k, 610 * k], radius=10 * k, fill=(220, 220, 225, int(255 * a)))
    im.alpha_composite(aa(SZ, cardback))
    text(im, (500, 575), "Siyati", 28, (80, 80, 90), FSB, "lm", a)
    hl = app(g, vm(142.6))
    if hl > 0:
        panel(im, 470, 680, 1450, 840, hl, border=GOLD, fill=(60, 50, 20))
        text(im, (960, 730), "Sèvis kliyan:", 30, GOLD, FBO, "mm", hl)
        text(im, (960, 795), "1-800-•••-••••", 54, WHITE, FB, "mm", hl)
    icon(im, "phone", 1660, 600, 220, GRN, app(g, vm(143.5)), g)
    return im


def s_rule(g, t0):
    im = bg(g)
    title(im, "SONJE:", g, t0, GOLD, size=60)
    a1 = app(g, vm(145.6)); a2 = app(g, vm(148.9)); a3 = app(g, vm(152.1))
    panel(im, 200, 220, 1720, 420, a1, border=RED, fill=(50, 14, 22))
    if a1 > 0.01:
        ImageDraw.Draw(im).line([(250, 290), (310, 350)], fill=rgba(RED, 255 * a1), width=14); ImageDraw.Draw(im).line([(310, 290), (250, 350)], fill=rgba(RED, 255 * a1), width=14)
    text(im, (380, 270), "Bank Ozetazini PA RELE MOUN", 48, WHITE, FB, alpha=a1)
    text(im, (380, 340), "pou mande yo kòd, PIN, oswa modpas.", 40, (230, 200, 200), FBO, alpha=a2)
    panel(im, 200, 500, 1720, 760, a3, border=GRN, fill=(14, 46, 34))
    text(im, (280, 630), "✓", 90, GRN, FB, "mm", a3)
    text(im, (380, 550), "Yo ka voye yon kòd pou verifye w", 48, WHITE, FB, alpha=a3)
    text(im, (380, 620), "SÈLMAN si se OU MENM ki rele yo.", 44, GOLD, FB, alpha=app(g, vm(157.4)))
    return im


def s_example(g, t0):
    im = bg(g)
    title(im, "Egzanp: OU MENM ki rele bank ou", g, t0, GRN, size=56)
    def scr(im2, x, y, w, h):
        text(im2, (x + w / 2, y + 110), "W ap rele...", 26, (170, 190, 220), FSB, "mm")
        text(im2, (x + w / 2, y + 180), "BANK OU", 40, WHITE, FB, "mm")
        text(im2, (x + w / 2, y + 230), "(nimewo dèyè kat la)", 22, GRN, FSB, "mm")
    phone(im, 360, 600, 1.1, g, scr)
    qs = [("Dat nesans ou?", 164.6), ("4 dènye chif kat debi ou?", 166.0), ("4 dènye chif sosyal ou?", 169.0), ("Kòd verifikasyon sou telefòn ou", 171.5)]
    for i, (q, te) in enumerate(qs):
        a = app(g, vm(te))
        panel(im, 720, 230 + i * 140, 1760, 340 + i * 140, a, border=CY)
        text(im, (760, 285 + i * 140), q, 38, WHITE, FBO, "lm", a)
        icon(im, "shield", 1690, 285 + i * 140, 80, GRN, a, g)
    a = app(g, vm(175.0))
    text(im, (1240, 840), "✓ Sa a nòmal: se ou ki rele yo.", 44, GRN, FB, "mm", a)
    return im


def s_spoof(g, t0):
    im = bg(g)
    title(im, "Bank pa rele w pou mande PIN ou", g, t0, RED, size=58)
    def scr(im2, x, y, w, h):
        text(im2, (x + w / 2, y + 90), "Apèl k ap antre", 26, (170, 190, 220), FSB, "mm")
        text(im2, (x + w / 2, y + 160), "BANK OU", 44, WHITE, FB, "mm")
    phone(im, 620, 600, 1.15, g, scr, ring=True)
    rv = app(g, vm(186.7), 0.8)
    icon(im, "mask", 1250, 470, 300, RED, rv, g)
    text(im, (1250, 680), "Menm si non bank lan parèt,", 40, WHITE, FBO, "mm", rv)
    text(im, (1250, 735), "se ka yon PIRAT!", 50, RED, FB, "mm", rv)
    return im


def s_steps(g, t0):
    im = bg(g)
    title(im, "Sa pou w fè", g, t0, GOLD, size=64)
    steps = [("1", "RAKWOCHE", 190.6), ("2", "Pa bay okenn enfòmasyon pèsonèl nan telefòn", 191.4), ("3", "Ale nan bank lan pou verifye", 194.5), ("4", "Rele nimewo ki dèyè kat ou, ou menm", 198.7)]
    for i, (n, s, te) in enumerate(steps):
        a = app(g, vm(te)); y = 230 + i * 175
        panel(im, 220, y, 1700, y + 140, a, border=GOLD if i == 0 else CY)
        def num(d, k, y=y, a=a):
            d.ellipse([260 * k, (y + 25) * k, 350 * k, (y + 115) * k], fill=rgba(GOLD, 255 * a))
        if a > 0: im.alpha_composite(aa(SZ, num))
        text(im, (305, y + 70), n, 50, NAVY, FB, "mm", a)
        text(im, (400, y + 70), s, 46, WHITE, FB, "lm", a)
    return im


def s_end(g, t0):
    im = bg(g)
    text(im, (960, 120), "Yo deja gen tout enfòmasyon w...", 56, WHITE, FBO, "ma", app(g, t0))
    pieces = [("IMÈL", GOLD), ("MODPAS", GOLD), ("SOSYAL", GOLD), ("DAT NESANS", GOLD)]
    for i, (lab, c) in enumerate(pieces):
        a = app(g, t0 + 0.3 + i * 0.25)
        x = 360 + i * 400
        panel(im, x - 170, 300, x + 170, 420, a, border=c)
        text(im, (x, 360), lab, 36, WHITE, FB, "mm", a)
    a = app(g, vm(208.8))
    p = 0.5 + 0.5 * math.sin(g * 5)
    panel(im, 660, 500, 1260, 680, a, border=RED, fill=(60, 14, 22))
    text(im, (960, 590), "+ KÒD 6 CHIF OU", 60, RED, FB, "mm", a)
    text(im, (960, 790), "Pa janm bay li!", 70, GOLD, FB, "mm", app(g, vm(209.6)))
    text(im, (960, 900), "Be careful. Lajan pa fèt fasil.", 48, WHITE, FBO, "mm", app(g, vm(210.4)))
    return im


def outro(g, t0):
    im = bg(g, False)
    im.alpha_composite(radial(960, 540, 800, HB, 0.35, SZ))
    a = app(g, t0); b = app(g, t0 + 0.6)
    icon(im, "shield", 960, 330, 260, GOLD, a, g)
    text(im, (960, 560), "PA JANM BAY KÒD OU PESONN", 76, WHITE, FB, "mm", a)
    text(im, (960, 670), "Pataje videyo sa a ak fanmi w ak zanmi w.", 46, GOLD, FBO, "mm", b)
    def flag(d, k):
        d.rectangle([780 * k, 760 * k, 960 * k, 774 * k], fill=rgba(HB, 255 * b)); d.rectangle([960 * k, 760 * k, 1140 * k, 774 * k], fill=rgba(HR, 255 * b))
    im.alpha_composite(aa(SZ, flag, 1))
    return im


SCENES_ORIG = [(0.0, s_leak), (17.0, s_login), (37.65, s_reuse), (47.4, s_otp), (57.4, s_call), (78.45, s_fake), (106.85, s_drain),
               (122.4, s_out), (127.8, s_hangup), (136.42, s_callback), (144.56, s_rule), (159.5, s_example), (179.58, s_spoof),
               (190.5, s_steps), (203.28, s_end)]
SCENES = [(0.0, INTRO_DUR + GAP, lambda g, t0: intro_frame(min(g, INTRO_DUR - 0.01)))]
for i, (ts, fn) in enumerate(SCENES_ORIG):
    a = VOFF if i == 0 else vm(ts)
    b = vm(SCENES_ORIG[i + 1][0]) if i + 1 < len(SCENES_ORIG) else VOFF + VDUR + 0.3
    SCENES.append((a, b, fn))
SCENES.append((VOFF + VDUR + 0.3, TOTAL + 1, outro))


def scene_img(g):
    for i, (a, b, fn) in enumerate(SCENES):
        if a <= g < b:
            u = (g - a) / max(0.01, b - a)
            img = zoomc(fn(g, a), 1.0 + 0.035 * u) if i else fn(g, a)
            if i and g - a < 0.35:
                pa, pb, pf = SCENES[i - 1]
                prev = pf(min(g, pb - 0.001), pa)
                if i - 1: prev = zoomc(prev, 1.035)
                img = Image.blend(prev, img, (g - a) / 0.35)
            return img
    return SCENES[-1][2](g, SCENES[-1][0])


# ---------------- captions ----------------
def chunks():
    out = []
    for src, conv in ((INTRO, lambda t: t), (VOICE, vm)):
        for s, e, txt in src:
            words = txt.split(); parts, cur = [], ""
            for w in words:
                if len(cur) + len(w) + 1 > 84 and cur: parts.append(cur); cur = w
                else: cur = (cur + " " + w).strip()
            parts.append(cur)
            S, E = conv(s), conv(e); tot = sum(len(p) for p in parts); t = S
            for p in parts:
                d = (E - S) * len(p) / tot; out.append((t, t + d, p)); t += d
    return out


CAPS = chunks()


def caption(im, g):
    cur = None
    for i, (s, e, p) in enumerate(CAPS):
        nxt = CAPS[i + 1][0] if i + 1 < len(CAPS) else e + 0.6
        if s - 0.05 <= g < min(nxt, e + 0.8): cur = p
    if not cur: return
    f = F(FBO, 50); d0 = ImageDraw.Draw(im)
    words = cur.split(); lines, line = [], ""
    for w in words:
        test = (line + " " + w).strip()
        if d0.textlength(test, font=f) > 1560 and line: lines.append(line); line = w
        else: line = test
    lines.append(line)
    lh = 64; h = len(lines) * lh + 30
    wmax = max(d0.textlength(l, font=f) for l in lines) + 60
    y0 = YH - 50 - h
    lay = Image.new("RGBA", SZ); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([(YW - wmax) / 2, y0, (YW + wmax) / 2, y0 + h], radius=18, fill=(0, 0, 0, 190))
    for i, l in enumerate(lines):
        d.text((YW / 2, y0 + 15 + lh * i + lh / 2), l, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.alpha_composite(lay)


yy, xx = np.mgrid[0:YH, 0:YW].astype(np.float32)
VIG = (1 - 0.35 * np.clip(np.sqrt(((xx - YW / 2) / (YW * 0.7)) ** 2 + ((yy - YH / 2) / (YH * 0.75)) ** 2), 0, 1) ** 2)[..., None]
del yy, xx


def frame(fi):
    g = fi / FPS
    img = scene_img(g)
    arr = np.asarray(img.convert("RGB"), np.float32) * VIG
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    if g < TOTAL - OUTRO + 0.2: caption(img, g)
    return img.convert("RGB")


if __name__ == "__main__":
    mode = sys.argv[2]
    if mode == "info":
        print(f"total {TOTAL:.2f}s frames {math.ceil(TOTAL * FPS)}")
        for a, b, fn in SCENES: print(f"{a:7.2f}-{b:7.2f} {b - a:5.1f}s {getattr(fn, '__name__', 'intro')}")
    elif mode == "still":
        for t in sys.argv[3:]: frame(int(float(t) * FPS)).save(f"{D}/yt_{t}.png")
    else:
        a, b, out = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{YW}x{YH}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fi in range(a, b): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
