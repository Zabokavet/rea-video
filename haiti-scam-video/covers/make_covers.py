"""Two covers for the video: YouTube 16:9 (1920x1080 + 1280x720) and TikTok 9:16 (1080x1920)."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FBO = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FSB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
RED = (232, 30, 48); YEL = (255, 212, 0); WHITE = (255, 255, 255); CY = (60, 200, 255)
NAVY = (8, 16, 40); USBLUE = (20, 40, 110)
K = 2  # supersample


def F(p, s): return ImageFont.truetype(p, int(s * K))


def glow(layer, r, strength=2):
    g = layer.filter(ImageFilter.GaussianBlur(r * K))
    out = Image.new("RGBA", layer.size)
    for _ in range(strength): out.alpha_composite(g)
    return out


def radial(size, cx, cy, r, col, a):
    w, h = size
    im = Image.new("L", (w // 8, h // 8))
    px = im.load()
    for y in range(h // 8):
        for x in range(w // 8):
            d = math.hypot(x * 8 - cx, y * 8 - cy) / r
            px[x, y] = int(max(0, 1 - d) ** 2 * 255 * a)
    im = im.resize(size, Image.BILINEAR)
    lay = Image.new("RGBA", size, col + (0,)); lay.putalpha(im); return lay


def background(w, h, red_xy, blue_xy):
    W, H = w * K, h * K
    im = Image.new("RGBA", (W, H), (4, 6, 14, 255))
    top = Image.linear_gradient("L").resize((W, H))
    base = Image.new("RGBA", (W, H), NAVY + (255,)); base.putalpha(ImageChops.invert(top))
    im.alpha_composite(base)
    im.alpha_composite(radial((W, H), red_xy[0] * K, red_xy[1] * K, 0.75 * max(W, H), (190, 10, 30), 0.85))
    im.alpha_composite(radial((W, H), blue_xy[0] * K, blue_xy[1] * K, 0.6 * max(W, H), (20, 60, 200), 0.75))
    # US flag stripes, faint and waving, + stars
    fl = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(fl)
    sh = int(H / 13 * 0.55)
    for i in range(0, 26, 2):
        pts = []
        for x in range(0, W + 40, 40):
            y = i * sh + math.sin(x / (W / 3.2) + i * 0.15) * sh * 0.9
            pts.append((x, y))
        pts += [(x, y + sh) for x, y in reversed(pts)]
        d.polygon(pts, fill=(255, 40, 60, 40))
    rnd = random.Random(4)
    for i in range(70):
        x, y = rnd.uniform(0, W * 0.45), rnd.uniform(0, H * 0.4); r = rnd.uniform(4, 9) * K
        star(d, x, y, r, (255, 255, 255, rnd.randint(30, 80)))
    mask = Image.linear_gradient("L").resize((W, H))
    fl.putalpha(ImageChops.multiply(fl.getchannel("A"), ImageChops.invert(mask)))
    im.alpha_composite(fl)
    # binary rain
    rn = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(rn); f = F(FBO, 18)
    for c in range(0, W, 34 * K):
        y0 = rnd.uniform(-H, H)
        for j in range(rnd.randint(6, 22)):
            d.text((c, y0 + j * 26 * K), rnd.choice("0123456789"), font=f, fill=(80, 200, 255, int(70 * (j / 22))))
    im.alpha_composite(rn)
    # perspective grid floor
    gr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(gr); hz = int(H * 0.72)
    for i in range(-30, 31): d.line([(W / 2 + i * 50 * K, hz), (W / 2 + i * 380 * K, H)], fill=(80, 150, 255, 45), width=K)
    for j in range(9):
        y = hz + (H - hz) * (j / 9) ** 1.8; d.line([(0, y), (W, y)], fill=(80, 150, 255, 40), width=K)
    im.alpha_composite(gr)
    return im


def star(d, x, y, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.42
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def hacker(size):
    """Hooded figure with glowing eyes; returns RGBA (size x size*1.1)."""
    S = size * K; Hh = int(S * 1.1)
    im = Image.new("RGBA", (S, Hh)); d = ImageDraw.Draw(im)
    cx = S / 2
    body = [(cx - S * 0.5, Hh), (cx - S * 0.46, Hh * 0.78), (cx - S * 0.36, Hh * 0.62), (cx - S * 0.25, Hh * 0.56),
            (cx - S * 0.30, Hh * 0.36), (cx - S * 0.24, Hh * 0.13), (cx, Hh * 0.02), (cx + S * 0.24, Hh * 0.13),
            (cx + S * 0.30, Hh * 0.36), (cx + S * 0.25, Hh * 0.56), (cx + S * 0.36, Hh * 0.62), (cx + S * 0.46, Hh * 0.78),
            (cx + S * 0.5, Hh)]
    rim = Image.new("RGBA", im.size); ImageDraw.Draw(rim).line(body + [body[0]], fill=RED + (255,), width=int(10 * K * size / 600))
    im.alpha_composite(glow(rim, 14 * size / 600, 3))
    d.polygon(body, fill=(22, 22, 34, 255))
    d.line(body, fill=(255, 70, 80, 255), width=max(2, int(4 * K * size / 600)))
    # inner hood shading + face void
    d.ellipse([cx - S * 0.17, Hh * 0.17, cx + S * 0.17, Hh * 0.52], fill=(0, 0, 0, 255))
    d.line([(cx, Hh * 0.56), (cx - S * 0.1, Hh * 0.8)], fill=(40, 40, 52, 255), width=int(5 * K))
    d.line([(cx, Hh * 0.56), (cx + S * 0.1, Hh * 0.8)], fill=(40, 40, 52, 255), width=int(5 * K))
    # glowing eyes (slanted)
    ey = Image.new("RGBA", im.size); e = ImageDraw.Draw(ey)
    for sgn in (-1, 1):
        x0 = cx + sgn * S * 0.075
        e.polygon([(x0 - S * 0.06, Hh * 0.33 - sgn * 0), (x0 + S * 0.06, Hh * 0.33), (x0 + sgn * S * 0.05, Hh * 0.355),
                   (x0 - sgn * S * 0.05, Hh * 0.355)][:4], fill=RED + (255,))
        e.polygon([(x0 - S * 0.055, Hh * 0.325 + (sgn * -1) * Hh * 0.0 + (Hh * 0.012 if sgn > 0 else 0)),
                   (x0 + S * 0.055, Hh * 0.325 + (Hh * 0.012 if sgn < 0 else 0)),
                   (x0 + S * 0.045, Hh * 0.35), (x0 - S * 0.045, Hh * 0.35)], fill=(255, 90, 90, 255))
    im.alpha_composite(glow(ey, 12 * size / 600, 4)); im.alpha_composite(ey)
    return im


def phone(w, code="482 913"):
    """Upright phone with a bank SMS; returns RGBA."""
    Wp, Hp = int(w * K), int(w * 2.05 * K); pad = int(60 * K)
    im = Image.new("RGBA", (Wp + 2 * pad, Hp + 2 * pad)); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = pad, pad, pad + Wp, pad + Hp; R = int(Wp * 0.14)
    gl = Image.new("RGBA", im.size); ImageDraw.Draw(gl).rounded_rectangle([x0, y0, x1, y1], R, outline=CY + (255,), width=int(12 * K))
    im.alpha_composite(glow(gl, 22, 3))
    d.rounded_rectangle([x0, y0, x1, y1], R, fill=(20, 22, 30, 255), outline=(170, 190, 220, 255), width=int(5 * K))
    m = int(Wp * 0.045)
    sx0, sy0, sx1, sy1 = x0 + m, y0 + m, x1 - m, y1 - m
    scr = Image.new("RGBA", (sx1 - sx0, sy1 - sy0)); sd = ImageDraw.Draw(scr)
    sw, sh = scr.size
    g = Image.linear_gradient("L").resize((sw, sh))
    sc = Image.new("RGBA", (sw, sh), (14, 30, 70, 255)); sc2 = Image.new("RGBA", (sw, sh), (4, 8, 22, 255)); sc2.putalpha(g)
    sc.alpha_composite(sc2); scr.alpha_composite(sc)
    u = sw / 100
    sd.rounded_rectangle([sw * 0.35, u * 3, sw * 0.65, u * 8.5], radius=u * 3, fill=(0, 0, 0, 255))
    sd.text((u * 6, u * 4), "9:41", font=ImageFont.truetype(FBO, int(u * 4.4)), fill=(230, 235, 245, 255))
    sd.text((sw / 2, u * 22), "Mesaj", font=ImageFont.truetype(FBO, int(u * 5)), fill=(160, 180, 210, 255), anchor="mm")
    # SMS bubble
    bx0, by0, bx1, by1 = u * 6, u * 32, sw - u * 6, u * 108
    sd.rounded_rectangle([bx0, by0, bx1, by1], radius=u * 6, fill=(40, 48, 66, 255))
    sd.text((bx0 + u * 5, by0 + u * 5), "BANK ALERT", font=ImageFont.truetype(FB, int(u * 5.2)), fill=(150, 200, 255, 255))
    f2 = ImageFont.truetype(FSB, int(u * 4.6))
    for i, l in enumerate(["Your verification", "code is:"]):
        sd.text((bx0 + u * 5, by0 + u * 15 + i * u * 6.4), l, font=f2, fill=(225, 230, 240, 255))
    sd.rounded_rectangle([bx0 + u * 4, by0 + u * 31, bx1 - u * 4, by0 + u * 50], radius=u * 3, fill=(255, 212, 0, 255))
    sd.text(((bx0 + bx1) / 2, by0 + u * 40.5), code, font=ImageFont.truetype(FB, int(u * 10.5)), fill=(15, 15, 20, 255), anchor="mm")
    cl = Image.new("RGBA", scr.size); ImageDraw.Draw(cl).ellipse([bx0 - u * 1, by0 + u * 25, bx1 + u * 1, by0 + u * 56], outline=RED + (255,), width=int(u * 2.2))
    scr.alpha_composite(glow(cl, 3, 1)); scr.alpha_composite(cl)
    for i, l in enumerate(["Do NOT share this", "code with anyone."]):
        sd.text((bx0 + u * 5, by0 + u * 56 + i * u * 6.4), l, font=f2, fill=(255, 120, 130, 255))
    # incoming call banner
    cy0 = u * 122
    sd.rounded_rectangle([u * 6, cy0, sw - u * 6, cy0 + u * 34], radius=u * 6, fill=(25, 28, 38, 255), outline=(232, 30, 48, 255), width=int(u * 0.9))
    sd.text((u * 12, cy0 + u * 6), "Apèl k ap antre...", font=ImageFont.truetype(FSB, int(u * 4.2)), fill=(170, 180, 200, 255))
    sd.text((u * 12, cy0 + u * 13), "\"BANK OU\"", font=ImageFont.truetype(FB, int(u * 6.5)), fill=WHITE + (255,))
    sd.text((u * 12, cy0 + u * 23), "Nimewo fo!", font=ImageFont.truetype(FBO, int(u * 4.4)), fill=RED + (255,))
    for j, col in enumerate([(230, 50, 60), (50, 200, 110)]):
        cx = sw - u * 30 + j * u * 14; cyy = cy0 + u * 17
        sd.ellipse([cx - u * 5.5, cyy - u * 5.5, cx + u * 5.5, cyy + u * 5.5], fill=col + (255,))
    msk = Image.new("L", scr.size); ImageDraw.Draw(msk).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=R - m, fill=255)
    im.paste(scr, (sx0, sy0), msk)
    return im


def text_fx(im, xy, s, size, fill, font=FB, anchor="la", stroke=10, shadow=True, rot=0):
    W, H = im.size
    lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay); f = F(font, size)
    x, y = xy[0] * K, xy[1] * K
    if shadow:
        sl = Image.new("RGBA", (W, H)); ImageDraw.Draw(sl).text((x + 10 * K, y + 12 * K), s, font=f, fill=(0, 0, 0, 210), anchor=anchor, stroke_width=stroke * K, stroke_fill=(0, 0, 0, 210))
        im.alpha_composite(sl.filter(ImageFilter.GaussianBlur(8 * K)))
    d.text((x, y), s, font=f, fill=fill + (255,), anchor=anchor, stroke_width=stroke * K, stroke_fill=(0, 0, 0, 255))
    if rot: lay = lay.rotate(rot, resample=Image.BICUBIC, center=(x, y))
    im.alpha_composite(lay)


def fit(s, size, maxw, font=FB):
    f = ImageFont.truetype(font, size)
    while f.getlength(s) > maxw: size -= 2; f = ImageFont.truetype(font, size)
    return size


def tag(im, x, y, s, size, bg, fg=WHITE, padx=24, pady=12, rot=0):
    f = F(FB, size); d0 = ImageDraw.Draw(im)
    tw = f.getlength(s); th = size * K
    lay = Image.new("RGBA", im.size); d = ImageDraw.Draw(lay)
    X, Y = x * K, y * K
    d.rounded_rectangle([X, Y, X + tw + 2 * padx * K, Y + th + 2 * pady * K], radius=10 * K, fill=bg + (255,))
    d.text((X + padx * K, Y + pady * K + th * 0.5), s, font=f, fill=fg + (255,), anchor="lm")
    if rot: lay = lay.rotate(rot, resample=Image.BICUBIC, center=(X, Y))
    sh = Image.new("RGBA", im.size); sh.paste((0, 0, 0, 160), (0, 0), lay.getchannel("A"))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * K)), (8 * K, 10 * K))
    im.alpha_composite(lay)
    return (tw + 2 * padx * K) / K


def siren(im, cx, cy, s):
    lay = Image.new("RGBA", im.size); d = ImageDraw.Draw(lay); X, Y, S = cx * K, cy * K, s * K
    d.pieslice([X - S, Y - S, X + S, Y + S], 180, 360, fill=RED + (255,))
    d.rectangle([X - S * 1.2, Y, X + S * 1.2, Y + S * 0.35], fill=(200, 200, 210, 255))
    d.ellipse([X - S * 0.35, Y - S * 0.7, X + S * 0.05, Y - S * 0.3], fill=(255, 180, 180, 255))
    im.alpha_composite(glow(lay, 10, 2)); im.alpha_composite(lay)


def paste_c(im, lay, cx, cy, rot=0):
    if rot: lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(lay, (int(cx * K - lay.width / 2), int(cy * K - lay.height / 2)))


def vignette(im, a=0.65):
    W, H = im.size
    v = radial((W, H), W / 2, H / 2, math.hypot(W, H) * 0.62, (0, 0, 0), 1.0)
    inv = Image.new("RGBA", (W, H), (0, 0, 0, 0)); inv.putalpha(ImageChops.invert(v.getchannel("A")).point(lambda p: int(p * a)))
    im.alpha_composite(inv)


# ---------------- YouTube 16:9 ----------------
def youtube():
    w, h = 1920, 1080
    im = background(w, h, (1500, 420), (200, 900))
    paste_c(im, hacker(820), 1530, 640)
    ph = phone(380)
    paste_c(im, ph, 1290, 600, rot=-8)
    vignette(im, 0.55)
    # headline
    tag(im, 70, 60, "ALÈT • USA", 54, RED)
    tag(im, 430, 66, "NOUVO ESKWOKRI", 40, (255, 255, 255), fg=(10, 10, 20))
    text_fx(im, (66, 180), "PA BAY", 190, WHITE, stroke=12)
    text_fx(im, (60, 380), "KÒD SA A!", fit("KÒD SA A!", 230, 1040), YEL, stroke=14)
    tag(im, 70, 650, "Pirat yo ap vide kont bank", 56, (15, 20, 40), padx=26)
    tag(im, 70, 760, "AK 6 CHIF SA YO", 74, RED, padx=28, pady=14)
    out = im.resize((w, h), Image.LANCZOS).convert("RGB")
    out.save(f"{HERE}/cover_youtube_1920x1080.png")
    out.resize((1280, 720), Image.LANCZOS).save(f"{HERE}/cover_youtube_1280x720.jpg", quality=93)


# ---------------- TikTok 9:16 ----------------
def tiktok():
    w, h = 1080, 1920
    im = background(w, h, (760, 520), (200, 1500))
    paste_c(im, hacker(1000), 700, 720)
    paste_c(im, phone(450), 370, 810, rot=7)
    vignette(im, 0.5)
    siren(im, 120, 175, 46)
    tag(im, 190, 128, "ALÈT • USA", 62, RED)
    text_fx(im, (540, 270), "NOUVO ESKWOKRI", fit("NOUVO ESKWOKRI", 74, 900), WHITE, anchor="mm", stroke=8)
    text_fx(im, (540, 1290), "PA BAY", 180, WHITE, anchor="mm", stroke=12)
    text_fx(im, (540, 1465), "KÒD SA A!", fit("KÒD SA A!", 200, 980), YEL, anchor="mm", stroke=14)
    lay_w = ImageFont.truetype(FB, 62).getlength("Pirat yo ap vide kont bank") + 52
    tag(im, int((w - lay_w) / 2), 1585, "Pirat yo ap vide kont bank", 62, RED, padx=26)
    out = im.resize((w, h), Image.LANCZOS).convert("RGB")
    out.save(f"{HERE}/cover_tiktok_1080x1920.png")


if __name__ == "__main__":
    youtube(); tiktok(); print("ok")
