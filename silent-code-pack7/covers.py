"""Covers: 16:9 (1920x1080, YouTube) + 9:16 (1080x1920, Facebook/TikTok), same design per video.
python3 covers.py <work_dir> <out_dir>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import common
from common import font, to_img, radial, add_light, smooth_noise, glow_sprite, paste_center, load_words, RED, GOLD
from scripts_text import VIDEOS

WHITE = (255, 255, 255)
SPEC = {  # title lines: (text, colour)
    1: [("THEY MADE YOU", WHITE), ("EXPLODE", RED)],
    2: [("“SORRY” MEANS", WHITE), ("NOTHING", RED)],
    3: [("30 DAYS OF", WHITE), ("SILENCE", GOLD)],
    4: [("THE QUIET ONE IS", WHITE), ("DANGEROUS", RED)],
    5: [("THEY RUIN", WHITE), ("YOUR BIG DAY", GOLD)],
}

PROFILE = [(0.0, .45), (.05, .2), (.2, .05), (.4, 0), (.6, .05), (.72, .18), (.78, .3), (.8, .4), (.77, .45), (.81, .5),
           (.92, .6), (.82, .64), (.84, .68), (.8, .71), (.83, .74), (.79, .78), (.82, .86), (.7, .93), (.62, .98),
           (.6, 1.25), (.22, 1.25), (.26, .9), (.1, .75), (.02, .6)]
SHOUT = [(0.0, .45), (.05, .2), (.2, .05), (.4, 0), (.6, .05), (.72, .18), (.78, .3), (.8, .4), (.77, .45), (.81, .5),
         (.93, .6), (.83, .64), (.87, .67), (.74, .72), (.76, .8), (.86, .84), (.84, .97), (.7, 1.03), (.62, 1.06),
         (.6, 1.25), (.22, 1.25), (.26, .9), (.1, .75), (.02, .6)]


def poly(pts, x, y, s, flip=False):
    return [((x + (1 - px) * s) if flip else (x + px * s), y + py * s) for px, py in pts]


def art1(w, h):
    a = np.zeros((h, w, 3), np.float32) + 10
    add_light(a, radial(w, h, w * 0.72, h * 0.45, w * 0.5, h * 0.55, 1.4), (200, 20, 15), 0.55)
    add_light(a, radial(w, h, w * 0.25, h * 0.4, w * 0.4, h * 0.5, 1.8), (90, 100, 120), 0.35)
    img = to_img(a).convert("RGBA")
    s = min(w, h) * 0.62
    # calm face (left, facing right), cool rim
    calm = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(calm)
    x1, y1 = w * 0.5 - s * 1.0, h * 0.5 - s * 0.55
    d.polygon(poly(PROFILE, x1 + 10, y1 - 6, s), fill=(150, 165, 190, 255))
    d.polygon(poly(PROFILE, x1, y1, s), fill=(6, 6, 8, 255))
    # shouting face (right, facing left), red rim
    x2 = w * 0.5 + s * 0.02
    d.polygon(poly(SHOUT, x2 - 12, y1 - 6, s, flip=True), fill=(255, 60, 40, 255))
    d.polygon(poly(SHOUT, x2, y1, s, flip=True), fill=(8, 4, 4, 255))
    img.alpha_composite(calm.filter(ImageFilter.GaussianBlur(1.5)))
    return img.convert("RGB")


def art4(w, h):
    a = np.zeros((h, w, 3), np.float32) + np.array([16, 18, 22], np.float32)
    add_light(a, radial(w, h, w * 0.3, h * 0.35, w * 0.6, h * 0.6, 1.5), (90, 105, 125), 0.5)
    img = to_img(a)
    s = min(w, h) * 0.5
    cx, cy = w * 0.5, h * 0.48
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    d.ellipse([cx - s * 0.36, cy - s * 0.5, cx + s * 0.36, cy + s * 0.42], fill=255)              # head, lowered
    d.rectangle([cx - s * 0.16, cy + s * 0.2, cx + s * 0.16, cy + s * 0.7], fill=255)
    d.rounded_rectangle([cx - s * 0.95, cy + s * 0.62, cx + s * 0.95, cy + s * 2.2], int(s * 0.5), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(3))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lit = np.clip((cx + s * 0.05 - xx) / (s * 0.45), 0, 1) ** 1.3                               # left half lit
    fig = np.zeros((h, w, 3), np.float32) + 8
    fig += lit[..., None] * np.array([150, 140, 136], np.float32) * np.where(yy < cy + s * 0.45, 1.0, 0.3)[..., None]
    hair = np.clip(((cy - s * 0.18) - yy) / (s * 0.1), 0, 1)[..., None]
    fig = fig * (1 - 0.8 * hair)
    # closed eyes / brow shadow on the lit side
    out = Image.composite(to_img(fig), img, m)
    d = ImageDraw.Draw(out)
    d.arc([cx - s * 0.25, cy - s * 0.02, cx - s * 0.08, cy + s * 0.07], 20, 160, fill=(40, 40, 46), width=5)
    d.line([(cx - s * 0.05, cy + s * 0.25), (cx - s * 0.17, cy + s * 0.26)], fill=(60, 55, 58), width=5)
    return out


def scene_art(n, work, w, h):
    """9:16 or 16:9 picture for video n."""
    if n == 1:
        return art1(w, h)
    if n == 4:
        return art4(w, h)
    import importlib
    from make_helpers import load
    v = load(n, work)
    if n == 2:
        base = v.base.copy().convert("RGBA")
        from v2_fake_apology import PX0, PY0, PX1, PY1, INK
        d = ImageDraw.Draw(base)
        hf = font("Caveat.ttf", 300, "Bold")
        tx, ty = (PX0 + PX1) / 2 - hf.getlength("Sorry.") / 2, PY0 + 700
        d.text((tx, ty), "Sorry.", font=hf, fill=INK + (245,))
        d.line([(tx - 40, ty + 210), (tx + hf.getlength("Sorry.") + 40, ty + 160)], fill=(200, 20, 20, 240), width=34)
        d.line([(tx - 20, ty + 120), (tx + hf.getlength("Sorry.") + 20, ty + 250)], fill=(200, 20, 20, 220), width=26)
        base = base.convert("RGB")
        cy = PY0 + 870
    elif n == 3:
        base = v.base.copy()
        from v3_no_contact import PCX, PCY, PW, PH, CCX, CCY, CWD, CHT
        d = ImageDraw.Draw(base)
        d.rounded_rectangle([PCX - PW / 2, PCY - PH / 2, PCX + PW / 2, PCY + PH / 2], 92, fill=(22, 22, 26), outline=(60, 60, 66), width=6)
        d.rounded_rectangle([PCX - PW / 2 + 50, PCY - PH / 2 + 50, PCX - PW / 2 + 290, PCY - PH / 2 + 300], 60, fill=(30, 30, 34))
        for ox, oy in ((120, 120), (220, 120), (120, 220)):
            d.ellipse([PCX - PW / 2 + ox - 38, PCY - PH / 2 + oy - 38, PCX - PW / 2 + ox + 38, PCY - PH / 2 + oy + 38], fill=(8, 8, 10), outline=(80, 80, 90), width=5)
        base = base.convert("RGBA")
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([1080, PCY - 60, 1080 + CWD, PCY - 60 + CHT + 30], fill=(0, 0, 0, 170))
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24))); base.alpha_composite(v.page(30), (1050, PCY - 110)); base = base.convert("RGB")
        a = np.asarray(base, np.float32) * np.array([0.55, 0.6, 0.78], np.float32)
        base = to_img(a)
        cy = PCY + 80
    elif n == 5:
        # warm scene, all candles lit except one that smokes
        from v5_special_day import CAKE_X, CAKE_TOP, BW as B5
        v.t_blow = 1e9; v.cover_out = 3
        v.cam.at = lambda t: ((CAKE_X, CAKE_TOP - 120, B5 * 0.72), 0)
        img = v.scene(0.0, 0)
        return crop_to(img, w, h, focus_y=0.62)
    return crop_to(base, w, h, focus_y=cy / base.height)


def crop_to(img, w, h, focus_y=0.5):
    s = max(w / img.width, h / img.height)
    s2 = s * (1.0 if w < h else 1.0)
    im = img.resize((int(img.width * s2), int(img.height * s2)), Image.LANCZOS)
    x0 = (im.width - w) // 2
    y0 = int(min(max(focus_y * im.height - h / 2, 0), im.height - h))
    return im.crop((x0, y0, x0 + w, y0 + h))


def text_block(img, lines, x, y, maxw, size, align="center"):
    d = ImageDraw.Draw(img)
    f = font("Anton-Regular.ttf", size)
    for txt, col in lines:
        s = size
        while font("Anton-Regular.ttf", s).getlength(txt) > maxw:
            s -= 4
        f = font("Anton-Regular.ttf", s)
        tw = f.getlength(txt)
        xx = x - tw / 2 if align == "center" else x
        d.text((xx, y), txt, font=f, fill=col, stroke_width=max(6, s // 18), stroke_fill=(0, 0, 0))
        y += int(s * 1.08)
    return y


def tag(img, x, y, size=44, align="center"):
    d = ImageDraw.Draw(img); f = font("Montserrat.ttf", size, "ExtraBold")
    t = "THE SILENT CODE"
    tw = f.getlength(t) + size * 0.3 * (len(t) - 1)
    xx = x - tw / 2 if align == "center" else x
    for ch in t:
        d.text((xx, y), ch, font=f, fill=(235, 235, 235))
        xx += f.getlength(ch) + size * 0.3
    d.line([(x - tw / 2 if align == "center" else x, y - 18), ((x + tw / 2) if align == "center" else x + tw, y - 18)], fill=(200, 200, 200), width=3)


def darken(img, side):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if side == "left":
        m = np.clip(1 - xx / (w * 0.62), 0, 1) ** 1.2 * 0.88
    else:
        m = np.clip(1 - yy / (h * 0.5), 0, 1) ** 1.3 * 0.75 + np.clip((yy - h * 0.8) / (h * 0.2), 0, 1) * 0.5
    return to_img(np.asarray(img, np.float32) * (1 - m[..., None]))


def make(n, work, out):
    out.mkdir(parents=True, exist_ok=True)
    slug = VIDEOS[n]["slug"]
    # 16:9 — picture on the right, title on the left
    W1, H1 = 1920, 1080
    pic = scene_art(n, work, W1, H1)
    if n in (2, 3, 5):    # these scenes are portrait: take a landscape band and push right
        pic = scene_art(n, work, 1200, 1080)
        canvas = Image.new("RGB", (W1, H1), (8, 8, 10)); canvas.paste(pic, (W1 - 1200, 0))
        pic = canvas
        g = np.clip((np.arange(W1) - (W1 - 1200)) / 260, 0, 1).astype(np.float32)
        pic = to_img(np.asarray(pic, np.float32) * g[None, :, None])
    else:
        pic = to_img(np.asarray(pic, np.float32))
    img = darken(pic, "left") if n in (1, 4) else pic
    if n in (1, 4):   # shift faces right a bit
        img = img.transform(img.size, Image.AFFINE, (1, 0, -260, 0, 1, 0), fillcolor=(8, 8, 10))
    text_block(img, SPEC[n], 470, 250, 820, 190)
    tag(img, 470, 900, 40)
    img.save(out / f"{slug}_cover_16x9.jpg", quality=92)
    # 9:16 — full picture, title on top
    pic = scene_art(n, work, 1080, 1920)
    img = darken(pic, "top")
    text_block(img, SPEC[n], 540, 170, 960, 210)
    tag(img, 540, 1790, 40)
    img.save(out / f"{slug}_cover_9x16.jpg", quality=92)
    print("cover", n)


if __name__ == "__main__":
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    for n in (map(int, sys.argv[3:]) if len(sys.argv) > 3 else VIDEOS):
        make(n, work, out)
