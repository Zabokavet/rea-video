"""Ten 16:9 Creole slides on the 6-digit bank-code scam, in the same look as the video."""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "silent-code", "tools"))
from engine import aa, vgrad, radial, rgba, icon_image

W, H = 1920, 1080; SZ = (W, H)
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FBO = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FSB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
CY = (70, 205, 255); RED = (235, 55, 65); GRN = (70, 220, 140); GOLD = (255, 200, 80); WHITE = (245, 246, 250); SOFT = (200, 215, 240)
HB = (0, 32, 159); HR = (210, 16, 52); NAVY = (12, 22, 48)
def F(p, s): return ImageFont.truetype(p, s)


def base(n):
    im = vgrad([(0, (10, 20, 46)), (1, (3, 7, 18))], SZ)
    im.alpha_composite(radial(380, 300, 900, HB, 0.35, SZ))
    im.alpha_composite(radial(1650, 900, 800, HR, 0.16, SZ))
    d = ImageDraw.Draw(im)
    for i in range(-20, 21): d.line([(960 + i * 40, 700), (960 + i * 260, H)], fill=(60, 140, 220, 30), width=1)
    for j in range(7):
        y = 700 + (H - 700) * (j / 7) ** 1.7; d.line([(0, y), (W, y)], fill=(60, 140, 220, 26), width=1)
    d.rectangle([0, 0, W / 2, 10], fill=rgba(HB)); d.rectangle([W / 2, 0, W, 10], fill=rgba(HR))
    if n > 1:
        d.text((W - 70, H - 50), f"{n} / 10", font=F(FBO, 28), fill=(140, 160, 200, 255), anchor="rm")
        d.text((70, H - 50), "Eskwokri Kòd 6 Chif la", font=F(FBO, 28), fill=(140, 160, 200, 255), anchor="lm")
    return im


def panel(im, box, border=CY, fill=(14, 28, 60), r=26):
    x0, y0, x1, y1 = box
    im.alpha_composite(aa(SZ, lambda d, k: d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=r * k, fill=rgba(fill, 230), outline=rgba(border, 210), width=int(3 * k)), 1))


def icon(im, name, cx, cy, size, col=CY, q=None):
    im.alpha_composite(icon_image(name, size, 0, 1.0, q, col, WHITE, (10, 18, 40)), (int(cx - size / 2), int(cy - size / 2)))


def wraptext(d, s, font, maxw):
    out, line = [], ""
    for w in s.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) > maxw and line: out.append(line); line = w
        else: line = t
    out.append(line); return out


def rich(d, xy, parts, size, maxw, lh=None):
    """parts: list of (text, color, bold?) — wraps word by word, keeps colours."""
    x0, y = xy; lh = lh or int(size * 1.32); x = x0
    for txt, col, bold in parts:
        f = F(FB if bold else FBO, size)
        for w in txt.split(" "):
            if not w: continue
            ww = d.textlength(w + " ", font=f)
            if x + ww - x0 > maxw and x > x0: x = x0; y += lh
            d.text((x, y), w, font=f, fill=rgba(col)); x += ww
    return y + lh


def header(im, kicker, title, col=WHITE):
    d = ImageDraw.Draw(im)
    d.text((110, 80), kicker, font=F(FBO, 30), fill=rgba(GOLD))
    d.text((110, 125), title, font=F(FB, 72), fill=rgba(col))


def bullets(im, items, x=110, y=300, size=42, maxw=1100, gap=26, mark=CY):
    d = ImageDraw.Draw(im)
    for it in items:
        parts = it if isinstance(it, list) else [(it, WHITE, False)]
        d.ellipse([x, y + size * 0.42 - 9, x + 18, y + size * 0.42 + 9], fill=rgba(mark))
        y = rich(d, (x + 44, y), parts, size, maxw) + gap
    return y


def numbered(im, items, x=110, y=290, size=40, maxw=1080, gap=20, col=GOLD):
    d = ImageDraw.Draw(im)
    for i, it in enumerate(items, 1):
        parts = it if isinstance(it, list) else [(it, WHITE, False)]
        d.ellipse([x, y - 6, x + 64, y + 58], fill=rgba(col))
        d.text((x + 32, y + 26), str(i), font=F(FB, 36), fill=rgba(NAVY), anchor="mm")
        y = rich(d, (x + 92, y), parts, size, maxw) + gap
    return y


def stamp_glow(im, cx, cy, r, col):
    im.alpha_composite(radial(cx, cy, r, col, 0.25, SZ))


# ---------------- slides ----------------
def s1():
    im = base(1); d = ImageDraw.Draw(im)
    d.rounded_rectangle([110, 230, 470, 300], radius=14, fill=rgba(RED))
    d.text((290, 265), "ATANSYON!", font=F(FB, 42), fill=rgba(WHITE), anchor="mm")
    d.text((110, 340), "Eskwokri", font=F(FB, 140), fill=rgba(WHITE))
    d.text((110, 500), "Kòd 6 Chif la", font=F(FB, 140), fill=rgba(GOLD))
    rich(d, (114, 700), [("Kòman pirat yo vide kont bank moun, ak kòman pou w pwoteje tèt ou ak fanmi w.", SOFT, False)], 44, 900)
    d.rectangle([110, 860, 290, 874], fill=rgba(HB)); d.rectangle([290, 860, 470, 874], fill=rgba(HR))
    stamp_glow(im, 1480, 520, 520, CY)
    icon(im, "phone", 1480, 520, 520, CY)
    d = ImageDraw.Draw(im)
    panel(im, (1290, 440, 1670, 600), border=GOLD, fill=(40, 34, 10))
    d.text((1480, 520), "• • • • • •", font=F(FB, 54), fill=rgba(GOLD), anchor="mm")
    return im


def s2():
    im = base(2); header(im, "SLID 2", "Kisa k ap pase?")
    bullets(im, [
        [("Pirat yo vòlè enfòmasyon moun nan ", WHITE, False), ("\"data leak\"", GOLD, True), (" (bank, konpayi telefòn, magazen…).", WHITE, False)],
        [("Yo gen deja: ", WHITE, False), ("non w, imèl ou, modpas ou, dat nesans ou, kat dènye chif sosyal ou.", SOFT, False)],
        [("Sèl sa ki manke yo: ", WHITE, False), ("kòd 6 chif", GOLD, True), (" bank lan voye sou telefòn ou.", WHITE, False)],
    ], y=310, maxw=1050)
    for i, lab in enumerate(["NON", "IMÈL", "MODPAS", "DAT NESANS", "SOSYAL"]):
        y = 260 + i * 112
        panel(im, (1340, y, 1800, y + 86), border=GOLD)
        ImageDraw.Draw(im).text((1570, y + 43), lab + "  ✓", font=F(FB, 36), fill=rgba(GOLD), anchor="mm")
    panel(im, (1340, 830, 1800, 930), border=RED, fill=(60, 14, 22))
    ImageDraw.Draw(im).text((1570, 880), "KÒD 6 CHIF ?", font=F(FB, 42), fill=rgba(RED), anchor="mm")
    return im


def s3():
    im = base(3); header(im, "SLID 3", "Kòman eskwokri a mache")
    steps = ["Pirat la eseye konekte sou kont bank ou.", "Bank lan voye yon kòd 6 chif sou telefòn ou.",
             [("Pirat la ", WHITE, False), ("rele w", RED, True), (", li di se bank ou ki rele.", WHITE, False)],
             "Li li enfòmasyon w pou w kwè l.", [("Li mande w kòd la ", WHITE, False), ("\"pou sekirize kont ou\"", GOLD, True), (".", WHITE, False)],
             [("Ou ba l kòd la, epi ", WHITE, False), ("li vide kont ou.", RED, True)]]
    numbered(im, steps, y=270, size=40, maxw=1150, gap=22)
    stamp_glow(im, 1560, 560, 380, RED)
    icon(im, "mask", 1560, 540, 420, RED)
    return im


def s4():
    im = base(4); header(im, "SLID 4", "Siy ki montre se yon eskwòk", RED)
    bullets(im, [
        "Yo rele w san w pa t rele yo.",
        [("Yo mande w yon ", WHITE, False), ("kòd, PIN ou, oswa modpas ou.", GOLD, True)],
        [("Yo prese w: ", WHITE, False), ("\"Fè vit, yon moun ap vòlè kont ou!\"", GOLD, False)],
        "Yo di w pa rakwoche, oswa pa pale ak pèsonn.",
        [("Yo mande w voye lajan pa ", WHITE, False), ("Zelle, kripto, oswa gift card.", GOLD, True)],
    ], y=290, size=42, maxw=1150, gap=24, mark=RED)
    stamp_glow(im, 1580, 560, 360, RED)
    icon(im, "bolt", 1580, 560, 400, RED)
    return im


def s5():
    im = base(5); header(im, "SLID 5", "Règ an lò a", GOLD)
    panel(im, (110, 290, 1810, 600), border=GOLD, fill=(40, 34, 10))
    d = ImageDraw.Draw(im)
    icon(im, "shield", 290, 445, 240, GOLD)
    rich(d, (450, 340), [("Bank ou ", WHITE, True), ("P AP JANM", RED, True), (" rele w pou mande w kòd, PIN, oswa modpas ou.", WHITE, True)], 64, 1300, 84)
    rich(d, (110, 680), [("Menm si non bank lan parèt sou telefòn ou, ", WHITE, False), ("se ka yon pirat.", RED, True),
                         (" Yo ka fè fo non sa a parèt (\"caller ID spoofing\").", SOFT, False)], 46, 1700)
    return im


def s6():
    im = base(6); header(im, "SLID 6", "Sa pou w fè si yo rele w", GRN)
    numbered(im, [[("Rakwoche", RED, True), (" touswit.", WHITE, False)],
                  [("Pa bay", GOLD, True), (" okenn enfòmasyon pèsonèl.", WHITE, False)],
                  [("Rele bank lan ou menm", GRN, True), (", ak nimewo ki dèyè kat ou.", WHITE, False)],
                  "Oswa ale nan bank lan an pèsòn."], y=300, size=48, maxw=1100, gap=40, col=GRN)
    stamp_glow(im, 1560, 560, 380, GRN)
    icon(im, "phone", 1560, 560, 440, GRN)
    return im


def s7():
    im = base(7); header(im, "SLID 7", "Pwoteje kont ou davans")
    bullets(im, [
        [("Sèvi ak yon ", WHITE, False), ("modpas diferan", GOLD, True), (" pou chak kont.", WHITE, False)],
        "Pa janm sèvi ak menm modpas la pou bank ak imèl ou.",
        [("Mete yon ", WHITE, False), ("PIN sou kont konpayi telefòn ou", GOLD, True), (", pou yo pa ka transfere nimewo w (SIM swap).", WHITE, False)],
        [("Aktive ", WHITE, False), ("alèt pou chak tranzaksyon", GOLD, True), (" nan app bank ou.", WHITE, False)],
        [("Pa klike sou lyen", RED, True), (" nan tèks oswa imèl ki di se bank ou.", WHITE, False)],
    ], y=280, size=40, maxw=1200, gap=22)
    stamp_glow(im, 1610, 560, 330, CY)
    icon(im, "lock", 1610, 560, 380, CY)
    return im


def s8():
    im = base(8); header(im, "SLID 8", "Bloke kredi w (gratis)")
    d = ImageDraw.Draw(im)
    rich(d, (110, 290), [("Ou ka bloke kredi w ", WHITE, False), ("(\"credit freeze\")", GOLD, True), (" gratis nan 3 ajans yo:", WHITE, False)], 46, 1700)
    for i, n in enumerate(["EQUIFAX", "EXPERIAN", "TRANSUNION"]):
        x = 110 + i * 580
        panel(im, (x, 430, x + 520, 580), border=GOLD)
        d = ImageDraw.Draw(im); d.text((x + 260, 505), n, font=F(FB, 50), fill=rgba(GOLD), anchor="mm")
    rich(ImageDraw.Draw(im), (110, 660), [("Konsa, ", WHITE, False), ("pèsonn pa ka louvri kont oswa pran kredi sou non w.", GRN, True),
                                          (" Ou ka debloke l nenpòt lè ou bezwen l.", SOFT, False)], 44, 1700)
    return im


def s9():
    im = base(9); header(im, "SLID 9", "Si ou deja tonbe ladan l", RED)
    numbered(im, [[("Rele bank ou ", WHITE, False), ("touswit", RED, True), (", ak nimewo ki dèyè kat ou.", WHITE, False)],
                  "Chanje modpas ou yo.",
                  [("Fè yon rapò bay FTC: ", WHITE, False), ("ReportFraud.ftc.gov", GOLD, True)],
                  [("Si yo vòlè idantite w: ", WHITE, False), ("IdentityTheft.gov", GOLD, True)],
                  [("Pa wont: ", WHITE, True), ("plis ou aji vit, plis chans ou genyen pou rekipere lajan an.", SOFT, False)]],
             y=280, size=40, maxw=1250, gap=24, col=RED)
    stamp_glow(im, 1640, 560, 300, RED)
    icon(im, "hand", 1640, 560, 320, RED)
    return im


def s10():
    im = base(10); d = ImageDraw.Draw(im)
    im.alpha_composite(radial(960, 420, 700, HB, 0.35, SZ))
    icon(im, "shield", 960, 260, 260, GOLD)
    d = ImageDraw.Draw(im)
    d.text((960, 470), "Pa janm bay kòd ou pèsonn.", font=F(FB, 92), fill=rgba(WHITE), anchor="mm")
    for i, l in enumerate(wraptext(d, "Pale ak paran w, granparan w ak zanmi w. Se yo moun pirat yo pi renmen vize.", F(FBO, 46), 1500)):
        d.text((960, 590 + i * 62), l, font=F(FBO, 46), fill=rgba(SOFT), anchor="mm")
    d.text((960, 800), "Be careful. Lajan pa fèt fasil.", font=F(FB, 64), fill=rgba(GOLD), anchor="mm")
    d.rectangle([780, 880, 960, 894], fill=rgba(HB)); d.rectangle([960, 880, 1140, 894], fill=rgba(HR))
    return im


if __name__ == "__main__":
    out = HERE; pages = []
    for i, fn in enumerate([s1, s2, s3, s4, s5, s6, s7, s8, s9, s10], 1):
        im = fn().convert("RGB"); im.save(f"{out}/slid_{i:02d}.png"); pages.append(im)
    pages[0].save(f"{out}/eskwokri_kod_6_chif_la_slides.pdf", save_all=True, append_images=pages[1:], resolution=150)
    print("ok", len(pages))
