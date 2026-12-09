"""Scene choreography for the 20 videos. Panel functions draw in a 1000x800
virtual space; body time t runs 0..42.5 s."""
import math
import random

from engine import *  # noqa: F401,F403
from engine import (BLACK, WHITE, GOLD, ORANGE, GREEN, YELLOW, RED, BLUE, DBLUE, GRAY, DGRAY, LGRAY,
                    BROWN, TAN, LEAF2, METAL, GROUND)

VIDEOS = {}


def video(n, **kw):
    def deco(fns):
        kw["panels"] = fns
        VIDEOS[n] = kw
        return fns
    return deco


def flights(v, t, sched, r=11):
    """sched: list of (start, dur, a, b, h)."""
    for (s, d, a, b, h) in sched:
        fly(v, seg(t, s, s + d), a, b, h, r)


def arrived(t, sched):
    return sum(1 for (s, d, *_rest) in sched if t >= s + d)


def series(t0, n, gap, dur, a, b, h=80):
    return [(t0 + i * gap, dur, a, b, h) for i in range(n)]


def drips(v, t, x, y0, y1, period=1.0, t0=0.0, t1=1e9, r=9):
    if t < t0:
        return
    for i in range(3):
        ph = ((t - t0) / period + i / 3) % 1.0
        st = t - ph * period
        if st < t0 or st > t1:
            continue
        coin(v, x, lerp(y0, y1, ph * ph), r)


def scroll_dashes(v, t, speed=120, y=GROUND + 18, col=DGRAY):
    off = (t * speed) % 120
    for i in range(10):
        x = i * 120 - off
        if 10 < x < 960:
            v.line([(x, y), (x + 50, y)], col, 4)


def label_pop(v, t, t0, x, y, s, size=30, col=WHITE, kind="text", t1=1e9):
    if t < t0 or t > t1:
        return
    p = pop(t, t0)
    with v.fade(seg(t, t0, t0 + 0.25)):
        if kind == "bill":
            bill(v, x, y, s, size=size * p)
        else:
            v.text(x, y, s, size * p, col)


# =============================================================================
# 1. TRAVAY AK MEN VS SISTÈM KI TRAVAY
# =============================================================================

def v1_top(v, t):
    ground(v)
    jar(v, 120, GROUND, 160, 330, 0.95, label="REZÈVWA")
    fill = 0.08 + 0.42 * seg(t, 0, 30)
    bucket(v, 870, GROUND, 120, 110, fill)
    f = seg(t, 0, 31)
    if t < 31:
        P = 5.5
        trip = int(t // P)
        ph = (t % P) / P
        mood = "smile" if f < 0.3 else ("flat" if f < 0.7 else "sad")
        if ph < 0.45:
            x = lerp(260, 770, ph / 0.45)
            fig = figure(v, x, GROUND, ORANGE, t, 1, walk=t * 7, lean=10 + 22 * f,
                         arms=(165, 205, 160, 200), mood=mood, hat="straw", tired=f)
            sack(v, fig["neck"][0] - 6, fig["neck"][1] - 38, 0.9)
        elif ph < 0.55:
            fig = figure(v, 770, GROUND, ORANGE, t, 1, lean=15 + 15 * f, arms=(80, 95, 70, 85),
                         mood=mood, hat="straw", tired=f)
            q = (ph - 0.45) / 0.10
            sack(v, fig["hands"][0][0] + 10, fig["hands"][0][1] - 10, 0.85 * (1 - 0.4 * q))
            for i in range(3):
                fly(v, clamp(q * 1.4 - i * 0.2), fig["hands"][0], (870, GROUND - 100), 40, 9)
        else:
            x = lerp(770, 260, (ph - 0.55) / 0.45)
            figure(v, x, GROUND, ORANGE, t, -1, walk=t * 6, lean=6 + 14 * f, mood=mood,
                   hat="straw", tired=f)
        t0 = trip * P + 0.5 * P
        float_text(v, 870, GROUND - 150, "+$150", t, t0, 1.6)
    else:
        figure(v, 600, GROUND, ORANGE, t, -1, legs=(90, 92, 82, 86), lean=28,
               arms=(40, 10, 20, 0), mood="sad", hat="straw", sweat=True)
        sack(v, 700, GROUND - 22, 0.6)


CANAL = [(205, 420), (700, 560), (930, 560)]


def _polyline_point(pts, d):
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if d <= L:
            return lerp2(a, b, d / L)
        d -= L
    return pts[-1]


def _polyline_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def _canal(v, built_len):
    L = 0
    for a, b in zip(CANAL, CANAL[1:]):
        sl = math.dist(a, b)
        if built_len <= L:
            break
        e = b if built_len >= L + sl else lerp2(a, b, (built_len - L) / sl)
        v.line([a, e], METAL, 22)
        v.line([(a[0], a[1] - 9), (e[0], e[1] - 9)], LGRAY, 5)
        L += sl
    # joints
    for i in range(int(built_len // 80) + 1):
        p = _polyline_point(CANAL, min(i * 80, built_len))
        v.line([(p[0], p[1] - 12), (p[0], p[1] + 12)], DGRAY, 4)


def v1_bot(v, t):
    ground(v)
    jar(v, 120, GROUND, 160, 330, 0.95, label="REZÈVWA")
    total = _polyline_len(CANAL)
    built = total * ease(seg(t, 1, 19))
    _canal(v, built)
    v.text(460, 440, "KANAL", 28, WHITE) if built > total * 0.4 else None
    spouts = (700, 815, 930)
    fills = (seg(t, 20, 27), seg(t, 22.5, 30), seg(t, 25, 33))
    ov = seg(t, 33, 40)
    for i, (x, fl) in enumerate(zip(spouts, fills)):
        if i == 0 or t >= 20:
            with v.fade(1 if i == 0 else seg(t, 20, 20.5)):
                bucket(v, x, GROUND, 96, 95, fl, overflow=ov if fl >= 1 else 0)
    if t >= 20:
        n = 9
        for i in range(n):
            d = ((t - 20) * 120 + i * total / n) % total
            p = _polyline_point(CANAL, d)
            coin(v, p[0], p[1] - 16, 9)
        for x in spouts:
            drips(v, t, x, 575, GROUND - 60, 0.8, 20)
        for k in range(12):
            float_text(v, spouts[k % 3], GROUND - 150, "+$150", t, 20.5 + k * 1.8, 1.5)
    if t < 20:
        x = clamp(_polyline_point(CANAL, max(built, 40))[0], 250, 900)
        x = min(x, 640)
        sw = math.sin(t * 9)
        figure(v, x, GROUND, GREEN, t, 1, arms=(150 + 20 * sw, 175 + 25 * sw, 140, 160),
               mood="smile", hat="vest")
    elif t < 31:
        figure(v, 420, GROUND, GREEN, t, 1, arms=(35, 120, -35, -120), mood="smile", hat="vest")
    else:
        hammock(v, 300, 560, 560, 40)
        fig = figure(v, 430, GROUND, GREEN, t, 1, hip=(415, 592), lean=-72,
                     legs=(98, 108, 92, 100), arms=(120, 165, 112, 158), mood="smile", hat="vest")
        book(v, fig["hands"][0][0] + 4, fig["hands"][0][1] - 6, 0.9)


video(1, title="TRAVAY AK MEN VS SISTÈM KI TRAVAY",
      names=[("TRAVAY AK MEN", ORANGE), ("SISTÈM KI TRAVAY", GREEN)],
      marks=[[(0, "1 MWA"), (10, "3 MWA"), (20, "9 MWA"), (31, "18 MWA")]] * 2,
      final=("Salè w fini lè w kanpe.", "Yon sistèm byen bati kontinye peye w, menm lè w ap dòmi."),
      scarves=[ORANGE, GREEN])([v1_top, v1_bot])


# =============================================================================
# 2. YON SÈL SOUS VS PLIZYÈ SOUS
# =============================================================================

def v2_top(v, t):
    ground(v)
    broken = t >= 20
    sp = faucet(v, 300, 250, "SALÈ", on=0 if broken else 1, broken=broken)
    lvl = 0.30 * seg(t, 0, 4.5) - sum(0.1 * seg(t, tp, tp + 0.8) for tp in (5, 10, 15))
    lvl = clamp(lvl + 0.03 * seg(t, 16, 19.5))
    jar(v, sp[0], GROUND, 170, 230, lvl)
    drips(v, t, sp[0], sp[1], GROUND - 230 * max(lvl, 0.05), 1.1, 0, 19.5)
    items = [(5, lambda: phone(v, 640, 420)), (10, lambda: tv(v, 780, GROUND, 150, 95)),
             (15, lambda: sneaker(v, 640, GROUND, 0.9))]
    targets = [(640, 420), (780, 560), (640, 670)]
    for (tp, fn), tg in zip(items, targets):
        if t >= tp:
            with v.fade(0.4 if broken else 1):
                fn()
        for i in range(3):
            fly(v, seg(t, tp + i * 0.15, tp + i * 0.15 + 0.7), (sp[0], GROUND - 60), tg, 90)
    if not broken:
        aim = any(tp <= t < tp + 1.2 for tp in (5, 10, 15))
        figure(v, 520, GROUND, ORANGE, t, 1, arms=(95, 100, -15, -5) if aim else None, mood="smile")
    else:
        sh = 6 * math.sin(t * 22)
        figure(v, 520 + sh, GROUND, ORANGE, t, -1, arms=(160, 200, -160, -200), mood="open", sweat=True)
        label_pop(v, t, 20, 300, 140, "ROBINÈ A KASE", 30, kind="bill")


def v2_bot(v, t):
    ground(v)
    broken = t >= 20
    ons = [0 if broken else 1, ease(seg(t, 9.5, 10.5)), ease(seg(t, 13.5, 14.5))]
    xs = (260, 530, 800)
    labs = ("SALÈ", "ENVESTISMAN", "TI KOMÈS")
    sps = []
    for x, lab, on, i in zip(xs, labs, ons, range(3)):
        sps.append(faucet(v, x, 250, lab, on=on, broken=(i == 0 and broken), labsize=22))
    lvl = 0.12 * seg(t, 0, 10) + 0.25 * seg(t, 10, 20) + 0.55 * seg(t, 20, 40)
    jar(v, 545, GROUND, 720, 210, lvl)
    top = GROUND - 210 * max(lvl, 0.05)
    drips(v, t, sps[0][0], sps[0][1], top, 1.1, 0, 19.5)
    drips(v, t, sps[1][0], sps[1][1], top, 1.1 if t < 20 else 0.55, 10.3)
    drips(v, t, sps[2][0], sps[2][1], top, 1.1 if t < 20 else 0.55, 14.3)
    for tp, x in ((9.5, 490), (13.5, 760)):
        if tp <= t < tp + 1.2:
            sparkle(v, x, 205, 16 * math.sin(seg(t, tp, tp + 1.2) * math.pi))
    pointing = 9.3 <= t < 10.8 or 13.3 <= t < 14.8
    if broken:
        label_pop(v, t, 20, 220, 140, "ROBINÈ A KASE", 26, kind="bill")
    figure(v, 75, GROUND, GREEN, t, 1, k=0.95,
           arms=(130, 140, -15, -5) if pointing else ((35, 120, -35, -120) if broken else None),
           mood="smile")


video(2, title="YON SÈL SOUS VS PLIZYÈ SOUS",
      names=[("YON SÈL SOUS", ORANGE), ("PLIZYÈ SOUS", GREEN)],
      final=("Si yon sèl sous koupe, ou pa oblije koule ansanm ak li.", "Bati dezyèm sous la anvan w bezwen l."),
      scarves=[ORANGE, GREEN])([v2_top, v2_bot])


# =============================================================================
# 3. MENM $5,000, TWA DESTEN
# =============================================================================

def _v3_car(v, t, fixed_at=28):
    if t < 20:
        return
    with v.fade(seg(t, 20, 20.6)):
        car(v, 830, GROUND, (90, 120, 200), 0.9, smoke=1 - seg(t, fixed_at, fixed_at + 1), hood=t < fixed_at, t=t)
        label_pop(v, t, 20.3, 830, 470, "PANN MACHIN", 30, kind="bill")
        label_pop(v, t, 21.0, 830, 545, "$1,200", 26, col=WHITE)


def _v3_pile(v, t, n_left):
    coin_pile(v, 300, GROUND, n_left, 12)


def v3_a(v, t):
    ground(v)
    left = int(round(15 * (1 - seg(t, 2, 15))))
    _v3_pile(v, t, left)
    v.text(300, GROUND - 160, "$5,000" if t < 15 else "$0", 34, YELLOW if t < 15 else RED)
    with v.fade(0.35 if t >= 20 else 1):
        if t >= 3:
            motorcycle(v, 520, GROUND, 0.9 * pop(t, 3))
        if t >= 7:
            watch(v, 650, 470, 0.9 * pop(t, 7))
        if 11 <= t < 20:
            confetti(v, 560, 360, t, 0.9)
    for tp, tg in ((3, (520, 620)), (7, (650, 470)), (11, (560, 360))):
        flights(v, t, series(tp - 1, 4, 0.2, 0.6, (300, GROUND - 40), tg, 70), 10)
    _v3_car(v, t)
    if t >= 24:
        label_pop(v, t, 24, 470, 330, "+ DÈT $1,200", 34, kind="bill")
    figure(v, 130, GROUND, ORANGE, t, 1, mood="smile" if t < 21 else "sad", sweat=t >= 24)


def v3_b(v, t):
    ground(v)
    sched = series(2, 15, 0.65, 0.6, (300, GROUND - 40), (520, GROUND - 110), 90)
    left = 15 - arrived(t, sched)
    _v3_pile(v, t, left)
    flights(v, t, sched, 10)
    if t < 15:
        v.text(300, GROUND - 160, "$5,000", 34, YELLOW)
    fillp = 0.9 * arrived(t, sched) / 15 - 0.25 * seg(t, 24, 27)
    piggy(v, 520, GROUND, 95, fillp, label="EPAY")
    _v3_car(v, t)
    flights(v, t, series(24, 6, 0.4, 0.7, (520, GROUND - 120), (800, GROUND - 60), 90), 10)
    if t >= 26:
        v.text(520, GROUND - 230, "$3,800", 32, YELLOW)
    label_pop(v, t, 28.2, 830, 380, "PANN NAN REPARE", 28)
    figure(v, 130, GROUND, YELLOW, t, 1, mood="smile" if t < 21 or t > 28 else "flat")


def v3_c(v, t):
    ground(v)
    sched = series(2, 15, 0.4, 0.5, (300, GROUND - 40), (520, GROUND - 8), 70)
    left = 15 - arrived(t, sched)
    _v3_pile(v, t, left)
    flights(v, t, sched, 10)
    if t < 12:
        v.text(300, GROUND - 160, "$5,000", 34, YELLOW)
    soil(v, 520, GROUND, 150)
    g = 0.05 + 0.4 * ease(seg(t, 8, 18))
    harvested = 6 * seg(t, 24, 27) * (1 - seg(t, 30, 36))
    tree(v, 520, GROUND, g, coins=max(0, 8 * seg(t, 11, 18) - harvested), seed=5, t=t)
    _v3_car(v, t)
    flights(v, t, series(24, 6, 0.4, 0.7, (520, 420), (800, GROUND - 60), 60), 10)
    label_pop(v, t, 28.2, 830, 380, "PANN NAN REPARE", 28)
    label_pop(v, t, 31, 520, 250, "+ BENEFIS", 32, col=YELLOW)
    figure(v, 130, GROUND, GREEN, t, 1, mood="smile",
           arms=(100, 110, -10, 0) if 2 <= t < 9 else None)


video(3, title="MENM $5,000, TWA DESTEN",
      names=[("GASPIYÈ", ORANGE), ("PREVOYAN", YELLOW), ("BATISÈ", GREEN)],
      final=("Se pa kantite w kòmanse a ki deside.", "Se sa w fè ak li a."),
      scarves=[ORANGE, YELLOW, GREEN])([v3_a, v3_b, v3_c])


# =============================================================================
# 4. EPAY VS ENVESTISMAN
# =============================================================================

def _salary_sack(v, t, x=500, y=150, t0=0.3, t1=3.5, target=(200, 520)):
    if t > t1 + 0.6:
        return
    with v.fade(seg(t, t0, t0 + 0.3) * (1 - seg(t, t1, t1 + 0.6))):
        sack(v, x, y, 1.1)
        v.text(x, y - 70, "SALÈ", 28, WHITE)
    flights(v, t, series(t0 + 0.4, 6, 0.45, 0.7, (x, y + 20), target, -30), 10)


def v4_top(v, t):
    ground(v)
    _salary_sack(v, t, target=(260, 520))
    fillp = 0.25 * seg(t, 3, 11) + 0.65 * seg(t, 12, 22)
    stolen = 0
    if t >= 24:
        label_pop(v, t, 24, 560, 200, "ENFLASYON", 34, kind="bill")
        P = 2.2
        k = int((t - 25) // P) if t >= 25 else -1
        ph = ((t - 25) % P) / P if t >= 25 else 0
        stolen = max(0, k)
        if t >= 25:
            mx = lerp(590, 840, ph) if ph < 0.5 else lerp(840, 590, ph * 2 - 1)
            fac = 1 if ph < 0.5 else -1
            mouse(v, mx, GROUND, t, facing=fac)
            if ph < 0.5:
                coin(v, mx + fac * 34, GROUND - 14, 8)
        coin_pile(v, 880, GROUND, stolen, 8)
        fillp -= 0.03 * stolen
    piggy(v, 470, GROUND, 105, fillp)
    flights(v, t, series(3.5, 8, 0.9, 0.6, (300, 520), (470, GROUND - 175), 60), 10)
    figure(v, 230, GROUND, ORANGE, t, 1, mood="smile" if t < 25 else "open",
           arms=(90, 110, -10, 0) if 3.5 <= t < 11 else None)


def v4_bot(v, t):
    ground(v)
    _salary_sack(v, t, target=(260, 520))
    soil(v, 560, GROUND, 160)
    flights(v, t, series(3.5, 6, 0.5, 0.6, (300, 520), (560, GROUND - 6), 60), 10)
    if t < 12:
        g = 0.02 + 0.06 * seg(t, 7, 12)
        c = 0
    elif t < 24:
        g = 0.08 + 0.25 * ease(seg(t, 12, 22))
        c = 3 * seg(t, 17, 22)
    else:
        g = 0.33 + 0.67 * ease(seg(t, 24, 34))
        c = 3 + 15 * seg(t, 27, 36)
    if t >= 3.5:
        tree(v, 560, GROUND, g, coins=c, seed=11, t=t)
    if t >= 24:
        basket(v, 800, GROUND, 150, seg(t, 28, 40) * 1.4)
        for i in range(4):
            ph = ((t - 28) * 0.7 + i * 0.25) % 1.0
            if t >= 28:
                coin(v, lerp(640, 790, ph), lerp(400, GROUND - 50, ph * ph), 10)
    watering = 7 <= t < 12
    fig = figure(v, 260 if not watering else 410, GROUND, GREEN, t, 1, mood="smile",
                 arms=(80, 95, -10, 0) if watering or 3.5 <= t < 7 else None)
    if watering:
        watering_can(v, fig["hands"][0][0] + 25, fig["hands"][0][1], 0.9, t)


video(4, title="EPAY VS ENVESTISMAN",
      names=[("EPAY", ORANGE), ("ENVESTISMAN", GREEN)],
      marks=[[(0, "JOU 1"), (12, "APRE 6 MWA"), (24, "APRE 2 AN")]] * 2,
      final=("Konsève pwoteje w jodi a.", "Envesti konstwi demen w."),
      scarves=[ORANGE, GREEN])([v4_top, v4_bot])


# =============================================================================
# 5. PLEZI KOUNYE A VS LIBÈTE POU TOUJOU
# =============================================================================

def _monthly_sack(v, t, x, target):
    for m in range(6):
        t0 = 0.3 + m * 7.5
        if t0 <= t < t0 + 2.2:
            with v.fade(1 - seg(t, t0 + 1.6, t0 + 2.2)):
                y = lerp(80, 170, ease(seg(t, t0, t0 + 0.6)))
                sack(v, x, y, 0.9)
            flights(v, t, series(t0 + 0.6, 4, 0.2, 0.6, (x, 190), target, -20), 9)


def v5_top(v, t):
    ground(v)
    _monthly_sack(v, t, 330, (220, 540))
    dim = 0.3 if t >= 24 else 1
    with v.fade(dim):
        if t >= 2:
            boat(v, 560, GROUND, 0.85 * pop(t, 2))
        if t >= 5:
            phone(v, 720, 560, 55, 95)
        if t >= 8:
            plane(v, 820, 250 + 6 * math.sin(t * 2), 0.8)
    for tp, tg in ((2, (560, 600)), (5, (720, 560)), (8, (820, 250))):
        flights(v, t, series(tp - 0.6, 3, 0.2, 0.6, (220, 540), tg, 60), 10)
    for i, (tp, s) in enumerate(((13, "KAT KREDI"), (16, "ASIRANS"), (19, "REPARASYON"))):
        if t >= tp:
            y = lerp(-40, 330 + i * 70, ease(seg(t, tp, tp + 0.8)))
            bill(v, 640, y, s, size=28)
    if t < 24:
        figure(v, 220, GROUND, ORANGE, t, 1, mood="smile" if t < 14 else "flat", hat="sunglasses")
    else:
        P = 2.4
        ph = ((t - 24) % P) / P
        if ph < 0.5:
            x, fac = lerp(150, 470, ph * 2), 1
        else:
            x, fac = lerp(470, 150, ph * 2 - 1), -1
        fig = figure(v, x, GROUND, ORANGE, t, fac, walk=t * 11, lean=18, arms=(80, 100, 75, 95),
                     mood="sad", hat="sunglasses", sweat=True)
        box_item(v, fig["hands"][0][0] + fac * 12, fig["hands"][0][1] + 18, 1.1)


def v5_bot(v, t):
    ground(v)
    if t < 32:
        _monthly_sack(v, t, 330, (220, 540))
        if t >= 1.5:
            v.rect(520, 560, 800, 580, fill=BROWN)
            v.rect(535, 580, 550, GROUND, fill=BROWN)
            v.rect(770, 580, 785, GROUND, fill=BROWN)
        if t >= 4:
            v.line([(560, 545), (600, 520)], LGRAY, 6)
            v.line([(620, 545), (650, 525)], LGRAY, 6)
        if t >= 8:
            v.rect(680, 440, 790, 560, fill=DGRAY, outline=LGRAY, w=4, r=6)
            gear(v, 735, 500, 32, t * (2 if t >= 16 else 0.3))
        label_pop(v, t, 9, 660, 380, "ATELYE", 34)
        if t >= 16:
            v.line([(790, 545), (960, 545)], GRAY, 8)
            for i in range(4):
                ph = ((t - 16) * 0.5 + i / 4) % 1.0
                box_item(v, lerp(800, 960, ph), 541, 0.9)
            chest(v, 410, GROUND, 110, 70, 0.25 + 0.7 * seg(t, 16, 31))
            if t >= 24:
                flights(v, t, [(24 + k * 0.8, 0.9, (900, 520), (410, GROUND - 75), 120) for k in range(9)], 9)
        working = 2 <= t < 16
        sw = math.sin(t * 9)
        figure(v, 250 if t < 16 else 230, GROUND, GREEN, t, 1, mood="smile", hat="helmet",
               arms=(140 + 25 * sw, 170 + 25 * sw, -10, 0) if working else None)
    else:
        with v.fade(seg(t, 32, 32.8)):
            v.rect(10, GROUND - 6, 990, 790, fill=(110, 90, 50))
            v.rect(10, GROUND - 60, 990, GROUND - 6, fill=(30, 80, 140))
            sun(v, 860, 150, 45, t)
            chest(v, 560, GROUND + 50, 120, 70, 0.5 + 0.5 * seg(t, 33, 41), opened=1)
            v.rect(840, 470, 960, 485, fill=BROWN)
            gear(v, 900, 440, 24, t * 2)
            v.text(900, 400, "ATELYE", 24, WHITE)
            flights(v, t, [(33 + k * 0.9, 1.0, (900, 450), (560, GROUND - 30), 140) for k in range(10)], 9)
            figure(v, 300, GROUND + 50, GREEN, t, 1, mood="smile", hat="helmet", arms=(150, 170, -150, -170))
            figure(v, 380, GROUND + 50, None, t, -1, mood="smile", k=0.75)
            figure(v, 200, GROUND + 50, None, t, 1, mood="smile", k=0.6, arms=(150, 170, -20, -10))


video(5, title="PLEZI KOUNYE A VS LIBÈTE POU TOUJOU",
      names=[("PLEZI KOUNYE A", ORANGE), ("LIBÈTE POU TOUJOU", GREEN)],
      marks=[[(0, "2 MWA"), (8, "5 MWA"), (16, "8 MWA"), (24, "1 AN"), (32, "2 AN")]] * 2,
      final=("Depanse bay plezi kounye a.", "Bati bay libète pou tout tan."),
      scarves=[ORANGE, GREEN])([v5_top, v5_bot])


# =============================================================================
# 6. SALÈ MONTE, LAJAN DISPARÈT
# =============================================================================

def _v6_stairs(v, t):
    stairs(v, 60, GROUND, 3, 160, 55)
    step = 0 if t < 14 else (1 if t < 28 else 2)
    ps = [seg(t, 14, 15.2), seg(t, 28, 29.2)]
    sx = 140 + 160 * (ps[0] + ps[1])
    sy = GROUND - 55 - 55 * (ps[0] + ps[1])
    sal = ["SALÈ $2,000", "SALÈ $3,000", "SALÈ $4,000"][step]
    v.text(sx, sy - 230, sal, 30, YELLOW)
    walking = 14 <= t < 15.2 or 28 <= t < 29.2
    return sx, sy, walking


def v6_top(v, t):
    ground(v)
    sx, sy, walking = _v6_stairs(v, t)
    p = [0.35, 0.12, 0.0][0 if t < 14 else (1 if t < 28 else 2)]
    chest(v, 870, GROUND, 140, 85, p, opened=1)
    if t < 14:
        plate(v, 650, GROUND - 200, 0.7)
    elif t < 28:
        with v.fade(seg(t, 14.5, 15)):
            house_icon(v, 600, 360, 0.8)
            car(v, 760, 360, (200, 60, 60), 0.6, shine=1, t=t)
            shirt(v, 620, 460, 0.7)
    else:
        with v.fade(0.3):
            house_icon(v, 600, 360, 0.8)
            car(v, 760, 360, (200, 60, 60), 0.6)
        with v.fade(seg(t, 28.5, 29)):
            plane(v, 680, 200, 0.6)
            plate(v, 600, 500, 0.8)
    for tp in (15.5, 16.5, 17.5, 29.5, 30.5):
        fly(v, seg(t, tp, tp + 0.8), (870, GROUND - 80), (640, 380), 60)
    scratching = t >= 34
    if scratching:
        for i, (bx, by) in enumerate(((470, 630), (580, 645), (690, 630))):
            with v.fade(seg(t, 34 + i * 0.4, 34.4 + i * 0.4)):
                v.rect(bx - 40, by - 30, bx + 40, by + 30, fill=WHITE, r=4)
                for j in range(3):
                    v.line([(bx - 28, by - 15 + j * 12), (bx + 28, by - 15 + j * 12)], GRAY, 3)
    figure(v, sx, sy, ORANGE, t, 1, walk=t * 8 if walking else None,
           arms=(160, 235, -15, -5) if scratching else None,
           mood="smile" if t < 20 else ("flat" if t < 32 else "sad"))


def v6_bot(v, t):
    ground(v)
    sx, sy, walking = _v6_stairs(v, t)
    p = [0.3, 0.6, 0.98][0 if t < 14 else (1 if t < 28 else 2)]
    pp = lerp(p, p, 1)
    chest(v, 870, GROUND, 140, 85, pp, opened=1)
    plate(v, 650, GROUND - 200, 0.7)
    for k in range(int(t / 1.6)):
        tp = k * 1.6
        fly(v, seg(t, tp, tp + 0.9), (sx, sy - 120), (870, GROUND - 100), 80)
    figure(v, sx, sy, GREEN, t, 1, walk=t * 8 if walking else None, mood="smile")


video(6, title="SALÈ MONTE, LAJAN DISPARÈT",
      marks=[[(0, "ANE 1"), (14, "ANE 2"), (28, "ANE 3")]] * 2,
      final=("Pwoblèm nan pa salè a.", "Se depans ki monte ansanm ak li a."),
      scarves=[ORANGE, GREEN])([v6_top, v6_bot])


# =============================================================================
# 7. KAT KREDI VS KACH
# =============================================================================

def v7_top(v, t):
    ground(v)
    has_tv = t >= 3.5
    tvx = lerp(600, 340, ease(seg(t, 3, 4.5)))
    tv(v, tvx, GROUND, 150, 95)
    if t < 24:
        v.text(tvx, GROUND - 170, "$800", 30, YELLOW)
    else:
        v.text(tvx, GROUND - 170, "$1,150", 36 * pop(t, 24), RED)
    for i, (tp, s, x, y) in enumerate(((8, "ENTERÈ", 700, 260), (13, "FRÈ", 820, 350), (18, "PENALITE", 700, 440))):
        if t >= tp:
            bill(v, x, y, s, size=30 * pop(t, tp))
    if 1.5 <= t < 4:
        creditcard(v, 230, 520 - 20 * math.sin(seg(t, 2, 3) * math.pi), 0.9)
    figure(v, 160, GROUND, ORANGE, t, 1, arms=(80, 90, -10, 0) if 1.5 <= t < 4 else None,
           mood="smile" if t < 12 else ("flat" if t < 22 else "sad"))
    _ = has_tv


def v7_bot(v, t):
    ground(v)
    sched = series(1, 8, 3.0, 0.7, (200, 540), (360, GROUND - 60), 60)
    n = arrived(t, sched)
    paid = t >= 27
    envelope(v, 360, GROUND, 150, 95, (n / 8) * (1 - seg(t, 27, 28.5)), label="TELEVIZYON")
    flights(v, t, sched, 10)
    for (s, d, *_r) in sched:
        float_text(v, 360, GROUND - 130, "$100", t, s + d, 1.2)
    flights(v, t, series(27, 8, 0.15, 0.7, (360, GROUND - 60), (680, GROUND - 120), 70), 9)
    if t < 30:
        tv(v, 680, GROUND, 150, 95)
        v.text(680, GROUND - 170, "$800", 30, YELLOW)
        figure(v, 170, GROUND, GREEN, t, 1, mood="smile",
               arms=(80, 90, -10, 0) if any(s - 0.3 <= t < s + 0.6 for (s, *_r) in sched) else None)
    else:
        x = lerp(560, 900, seg(t, 31, 40))
        walking = 31 <= t < 40
        fig = figure(v, x, GROUND, GREEN, t, 1, walk=t * 7 if walking else None,
                     arms=(70, 80, 60, 70), mood="smile")
        tv(v, fig["hands"][0][0] + 30, fig["hands"][0][1] + 75, 95, 60)


video(7, title="KAT KREDI VS KACH",
      names=[("KAT KREDI", ORANGE), ("KACH", GREEN)],
      marks=[[], [(26, "8 MWA")]],
      final=("Kat la fè w peye de fwa.", "Pasyans peye yon sèl fwa."),
      scarves=[ORANGE, GREEN])([v7_top, v7_bot])


# =============================================================================
# 8. LWAYE VS BATI KAY PA W
# =============================================================================

def _sack_stack(n):
    pos = []
    row, i = 0, 0
    per = [5, 4, 4, 3, 3, 2]
    while i < n and row < len(per):
        cnt = min(per[row], n - i)
        for j in range(cnt):
            pos.append((640 + (j - (per[row] - 1) / 2) * 52 + (row % 2) * 10, GROUND - 32 - row * 50))
        i += cnt
        row += 1
    return pos


def v8_top(v, t):
    ground(v)
    P = 2.6
    sched = [(1 + k * P, 1.0) for k in range(16)]
    n = sum(1 for (s, d) in sched if t >= s + d)
    for (x, y) in _sack_stack(n):
        sack(v, x, y, 0.75)
    v.text(640, GROUND - 360, "LWAYE", 32, WHITE)
    for (s, d) in sched:
        p = seg(t, s, s + d)
        if 0 < p < 1:
            tgt = _sack_stack(sum(1 for (s2, d2) in sched if s2 + d2 <= s + d))[-1]
            x = lerp(270, tgt[0], p)
            y = lerp(560, tgt[1], p) - 120 * 4 * p * (1 - p)
            sack(v, x, y, 0.75)
    figure(v, 860, GROUND, None, t, -1, mood="smile", arms=(35, 120, -35, -120))
    f = seg(t, 0, 40)
    figure(v, 220, GROUND, ORANGE, t, 1, mood="flat" if f < 0.5 else "sad",
           arms=(85, 95, -10, 0) if any(s - 0.4 <= t < s + 0.3 for (s, d) in sched) else None)


def v8_bot(v, t):
    ground(v)
    p = ease(seg(t, 1, 35))
    house(v, 640, GROUND, p)
    v.text(640, GROUND - 400 if p > 0.85 else GROUND - 260, "EKITE", 32, YELLOW)
    v.rect(830, GROUND - 230, 860, GROUND - 30, outline=LGRAY, w=3)
    v.rect(834, GROUND - 34 - 192 * p, 856, GROUND - 34, fill=YELLOW)
    for k in range(26):
        s = 1 + k * 1.3
        q = seg(t, s, s + 0.8)
        if 0 < q < 1:
            x = lerp(270, 600, q)
            y = lerp(560, GROUND - 60 - 150 * p, q) - 100 * 4 * q * (1 - q)
            v.rect(x - 16, y - 8, x + 16, y + 8, fill=BRICK)
    holding_key = t >= 36
    fig = figure(v, 230, GROUND, GREEN, t, 1, mood="smile",
                 arms=(150, 170, -10, 0) if holding_key else (85, 95, -10, 0) if t < 35 and (t % 1.3) < 0.5 else None)
    if holding_key:
        key(v, fig["hands"][0][0], fig["hands"][0][1] - 10, 1.0 * pop(t, 36))


video(8, title="LWAYE VS BATI KAY PA W",
      names=[("LWAYE", ORANGE), ("BATI", GREEN)],
      marks=[[(0, "1 AN"), (14, "5 AN"), (28, "10 AN")]] * 2,
      final=("Lwaye a fini chak mwa.", "Sa w bati a rete pou ou."),
      scarves=[ORANGE, GREEN])([v8_top, v8_bot])


# =============================================================================
# 9. LAPLI A VIN SAN AVÈTISMAN
# =============================================================================

BILLS9 = ("PANN MACHIN", "BÒDWO LOPITAL", "TRAVAY KOUPE")


def _v9_sky(v, t):
    sunny = 1 - seg(t, 8, 9.5) + seg(t, 32, 34)
    if sunny > 0:
        with v.fade(clamp(sunny)):
            sun(v, 860, 140, 42, t)
    cl = seg(t, 7.5, 10) * (1 - seg(t, 32, 34.5))
    if cl > 0:
        cx = lerp(1200, 0, 0) if False else 0
        for i, x in enumerate((220, 520, 800)):
            off = (1 - seg(t, 7.5, 10)) * 900 + seg(t, 32, 34.5) * 900
            cloud(v, x + off, 140 + (i % 2) * 20, 1.3)
        label_pop(v, t, 10, 520, 230, "LAPLI", 34, t1=33)
    raining = 10 <= t < 33
    if raining:
        rnd = random.Random(7)
        for i in range(60):
            x0 = rnd.random() * 1000
            ph = (t * 1.6 + rnd.random()) % 1.0
            y = 180 + ph * 520
            v.line([(x0 - ph * 30, y), (x0 - ph * 30 - 6, y + 22)], BLUE, 3, cap=False)
    return raining


def v9_top(v, t):
    ground(v)
    raining = _v9_sky(v, t)
    scroll_dashes(v, t if t < 33 else 33)
    if raining:
        for i, s in enumerate(BILLS9):
            ph = ((t - 10) / 4.5 + i / 3) % 1.0
            x = (200, 480, 760)[i]
            bill(v, x + 40 * math.sin(ph * 6), lerp(200, GROUND - 30, ph), s, size=24)
        x = 450 + 230 * math.sin((t - 10) * 1.6)
        fac = 1 if math.cos((t - 10) * 1.6) > 0 else -1
        figure(v, x, GROUND, ORANGE, t, fac, walk=t * 14, lean=15, arms=(160, 200, -160, -200),
               mood="open", wet=True, sweat=True)
    elif t < 10:
        figure(v, 450, GROUND, ORANGE, t, 1, walk=t * 6, mood="smile")
    else:
        figure(v, 450, GROUND, ORANGE, t, 1, mood="sad", wet=True, arms=(10, 5, -10, -5))


def v9_bot(v, t):
    ground(v)
    raining = _v9_sky(v, t)
    scroll_dashes(v, t)
    ux, uy = 480, 380
    openp = ease(seg(t, 8.5, 9.8)) * (1 - ease(seg(t, 35, 36.2)))
    if raining:
        for i, s in enumerate(BILLS9):
            ph = ((t - 10) / 4.5 + i / 3) % 1.0
            x = (180, 480, 800)[i]
            if i == 1:
                y = lerp(160, uy - 60, min(ph * 1.6, 1))
                with v.fade(1 - seg(ph, 0.62, 0.85)):
                    bill(v, x + 90 * seg(ph, 0.62, 0.85), y + 60 * seg(ph, 0.62, 0.85), s, size=24)
            else:
                bill(v, x + 40 * math.sin(ph * 6), lerp(200, GROUND - 30, ph), s, size=24)
    walking = t < 35
    fig = figure(v, 420, GROUND, GREEN, t, 1, walk=t * 6 if walking else None,
                 arms=(150, 170, -15, -5), mood="smile")
    hx, hy = fig["hands"][0]
    umbrella(v, hx + 4, hy - 90, openp, GREEN, label="FON IJANS")
    if openp < 0.5:
        v.text(hx + 80, hy - 120, "FON IJANS", 22, WHITE)


video(9, title="LAPLI A VIN SAN AVÈTISMAN",
      final=("Ou pa ka kontwole lapli a.", "Men ou ka achte parapli a anvan l tonbe."),
      scarves=[ORANGE, GREEN])([v9_top, v9_bot])


# =============================================================================
# 10. TI BOUL NÈJ, GWO RICHÈS
# =============================================================================

def _snow_bg(v, t, scroll=True):
    for x, h in ((150, 200), (420, 260), (720, 210), (930, 170)):
        v.poly([(x - 220, GROUND), (x + 220, GROUND), (x, GROUND - h)], fill=(35, 40, 55))
        v.poly([(x - 60, GROUND - h + 60 * 60 / 220 * 220 / 60 * 0.27), (x + 60, GROUND - h + 16), (x, GROUND - h)],
               fill=(200, 205, 220))
    v.rect(10, GROUND - 4, 990, GROUND + 30, fill=(210, 215, 230))
    rnd = random.Random(2)
    for i in range(40):
        x = (rnd.random() * 1000 + t * 30) % 1000
        y = (rnd.random() * 700 + t * 60 * (0.5 + rnd.random())) % 700
        v.circle(x, y, 2.5, fill=(220, 220, 235))


def _snowball(v, x, yb, r, rot, coins=0):
    v.circle(x, yb - r, r, fill=(235, 238, 248), outline=(170, 180, 200), w=3)
    rnd = random.Random(4)
    for i in range(int(coins)):
        a = rnd.random() * math.tau + rot
        d = (0.3 + 0.6 * rnd.random()) * r
        cx, cy = x + math.cos(a) * d, yb - r + math.sin(a) * d
        coin(v, cx, cy, max(5, r * 0.07))


def v10_top(v, t):
    _snow_bg(v, t)
    P = 3.6
    ph = (t % P) / P
    fig_x = 420
    eating = ph > 0.6
    fig = figure(v, fig_x, GROUND, ORANGE, t, 1, arms=(95, 140, 85, 135) if not eating else (120, 200, 110, 195),
                 mood="open" if 0.7 < ph < 0.9 else "smile")
    hx, hy = fig["hands"][0]
    if ph < 0.6:
        r = 16 * ease(seg(ph, 0.05, 0.4))
        _snowball(v, hx + 10, hy + r, r, 0)
        if ph > 0.2:
            v.text(hx + 10, hy - 45, "$100", 28, YELLOW)
    elif ph < 0.85:
        q = seg(ph, 0.6, 0.85)
        r = 16 * (1 - q)
        if r > 1:
            _snowball(v, hx + 6, hy + r, r, 0)


def _ball_r(t):
    keys = [(0, 9), (10, 18), (20, 115), (31, 170), (42.5, 185)]
    for (a, ra), (b, rb) in zip(keys, keys[1:]):
        if t <= b:
            return lerp(ra, rb, ease(seg(t, a, b)))
    return keys[-1][1]


def v10_bot(v, t):
    _snow_bg(v, t)
    r = _ball_r(t)
    bx = 560
    travel = t * 90
    rot = -travel / max(r, 1)
    _snowball(v, bx, GROUND, r, rot, coins=3 + r / 6)
    rnd = random.Random(9)
    for i in range(8):
        x = (rnd.random() * 1000 - travel) % 1000
        v.circle(x, GROUND + 12, 4, fill=(180, 190, 210))
    if t < 10:
        v.text(bx, GROUND - 2 * r - 30, "$100", 28, YELLOW)
    if t >= 20:
        label_pop(v, t, 20, bx, max(110, GROUND - 2 * r - 40), "ENTERÈ KONPOZE", 32)
    if t < 31:
        fx = bx - r - 34
        figure(v, fx, GROUND, GREEN, t, 1, walk=t * 6, lean=22, arms=(80, 85, 70, 80), mood="smile")
    else:
        figure(v, 140, GROUND, GREEN, t, 1, arms=(150, 175, -15, -5), mood="smile")


video(10, title="TI BOUL NÈJ, GWO RICHÈS",
      marks=[[(0, "ANE 1"), (10, "ANE 5"), (20, "ANE 10"), (31, "ANE 20")]] * 2,
      final=("Enterè konpoze pa prese.", "Men li pa janm sispann grandi sa w pa touche a."),
      scarves=[ORANGE, GREEN])([v10_top, v10_bot])


# =============================================================================
# 11. CHAK DOLA GEN YON PLAS
# =============================================================================

def _sack_with_label(v, t, x, y, t1=6):
    if t < t1 + 0.6:
        with v.fade(1 - seg(t, t1, t1 + 0.6)):
            sack(v, x, y, 1.0)
            v.text(x, y - 65, "SALÈ", 26, WHITE)


def v11_top(v, t):
    ground(v)
    _sack_with_label(v, t, 330, 200)
    sched_in = series(0.8, 20, 0.2, 0.6, (330, 230), (470, GROUND - 30), 30)
    n_in = arrived(t, sched_in)
    icons = [(700, 300, lambda: phone(v, 700, 300, 50, 85)), (860, 260, lambda: cup(v, 860, 300, 0.8, t)),
             (640, 470, lambda: shirt(v, 640, 470, 0.6)), (820, 450, lambda: plate(v, 820, 480, 0.6)),
             (740, 600, lambda: sneaker(v, 740, 640, 0.6))]
    for i, (x, y, fn) in enumerate(icons):
        if t >= 6 + i * 2:
            fn()
    sched_out = [(6 + k * 1.35, 0.7, (470, GROUND - 40), (icons[k % 5][0], icons[k % 5][1]), 80) for k in range(20)]
    n_out = arrived(t, sched_out)
    coin_pile(v, 470, GROUND, max(0, n_in - n_out), 11)
    flights(v, t, sched_in, 10)
    flights(v, t, sched_out, 10)
    surprised = t >= 34
    figure(v, 230, GROUND, ORANGE, t, 1, arms=(90, 95, -90, -95) if surprised else None,
           mood="open" if surprised else "smile")


def v11_bot(v, t):
    ground(v)
    _sack_with_label(v, t, 230, 200, t1=14)
    jx = (420, 620, 820)
    labs = ("BEZWEN 50%", "DEZI 30%", "EPAY 20%")
    pattern = [0, 0, 1, 0, 2, 1, 0, 1, 0, 2]
    sched = [(1 + k * 0.55, 0.6, (230, 230), (jx[pattern[k % 10]], GROUND - 190), 60) for k in range(20)]
    cnt = [0, 0, 0]
    for (s, d, a, b, h) in sched:
        if t >= s + d:
            cnt[jx.index(b[0])] += 1
    f0 = cnt[0] / 12 - 0.6 * seg(t, 15, 21)
    f1 = cnt[1] / 12 - 0.4 * seg(t, 22, 27)
    f2 = cnt[2] / 12 + 0.55 * seg(t, 29, 41)
    flights(v, t, sched, 10)
    for x, lab, f, i in zip(jx, labs, (f0, f1, f2), range(3)):
        jar(v, x, GROUND, 130, 170, f, label=lab, labsize=22, lock=(i == 2 and t >= 28))
    if t >= 15:
        with v.fade(seg(t, 15, 15.5) * (1 - 0.6 * seg(t, 22, 23))):
            house_icon(v, 330, 330, 0.7)
            plate(v, 520, 330, 0.7)
        flights(v, t, [(15.5 + k * 0.6, 0.7, (420, GROUND - 120), ((330, 300) if k % 2 else (520, 310)), 50)
                       for k in range(9)], 9)
    if t >= 22:
        with v.fade(seg(t, 22, 22.5) * (1 - 0.6 * seg(t, 28, 29))):
            confetti(v, 640, 360, t, 0.6, seed=8)
        flights(v, t, [(22.5 + k * 0.7, 0.7, (620, GROUND - 120), (640, 320), 40) for k in range(6)], 9)
    if t >= 29:
        flights(v, t, [(29 + k * 1.2, 0.8, (180, 480), (820, GROUND - 180), 80) for k in range(10)], 9)
    figure(v, 140, GROUND, GREEN, t, 1, mood="smile")


video(11, title="CHAK DOLA GEN YON PLAS",
      final=("Lajan san plas ale tout kote.", "Lajan ak plas bati yon kote."),
      scarves=[ORANGE, GREEN])([v11_top, v11_bot])


# =============================================================================
# 12. LAJAN W AP KOULE NAN TI TWOU
# =============================================================================

HOLES = ("ABÒNMAN MIZIK", "ABÒNMAN VIDEYO", "APLIKASYON", "JWÈT")


def _leaky(v, t, lvl, lift, plugged, scarf):
    bx, byb = 440, 575 - lift
    fig = figure(v, 300, GROUND, scarf, t, 1, arms=(70 - lift * 0.6, 60 - lift * 0.8, 60 - lift * 0.6, 50 - lift * 0.8),
                 mood="open" if lift > 20 else "smile")
    bucket(v, bx, byb, 170, 140, lvl)
    offs = (-48, -16, 16, 48)
    for i, (dx, lab) in enumerate(zip(offs, HOLES)):
        hx = bx + dx * 0.76
        hy = byb + 2
        if plugged[i]:
            v.circle(hx, hy + 4, 9, fill=DGRAY, outline=LGRAY, w=2)
        elif lvl > 0.02:
            drips(v, t + i * 0.37, hx, hy + 6, GROUND - 8, 0.9, 0, r=6)
        ly = 360 + i * 80
        with v.fade(0.4 if plugged[i] else 1):
            v.line([(hx, hy + 12), (hx + 40 + i * 10, hy + 40 + i * 6), (720, ly)], GRAY, 2, cap=False)
            v.text(730, ly, lab, 26, WHITE, anchor="lm", maxw=260)
    return fig


def v12_top(v, t):
    ground(v)
    lvl = 0.95 - 0.87 * seg(t, 0, 28)
    lift = 70 * ease(seg(t, 29, 31))
    coin_pile(v, 440, GROUND, int(20 * seg(t, 0, 28)), 7)
    _leaky(v, t, lvl, lift, [False] * 4, ORANGE)


def v12_bot(v, t):
    ground(v)
    plugged = [False, t >= 6, t >= 9, t >= 12]
    lvl = 0.95 - 0.12 * seg(t, 0, 12) + 0.05 * seg(t, 12, 40)
    coin_pile(v, 440, GROUND, int(3 * seg(t, 0, 12)), 7)
    _leaky(v, t, lvl, 0, plugged, GREEN)
    for tp in (6, 9, 12):
        if tp - 0.6 <= t < tp + 0.5:
            sparkle(v, 440 + (-16 if tp == 6 else 16 if tp == 9 else 48) * 0.76, 590, 18)


video(12, title="LAJAN W AP KOULE NAN TI TWOU",
      marks=[[(0, "1 MWA"), (12, "6 MWA"), (24, "1 AN")]] * 2,
      final=("Se pa gwo depans yo sèlman ki fini ak ou.", "Se ti sa w bliye yo."),
      scarves=[ORANGE, GREEN])([v12_top, v12_bot])


# =============================================================================
# 13. LOGO A PA KONDWI
# =============================================================================

def v13_top(v, t):
    ground(v)
    label_pop(v, t, 0.5, 330, 200, "PEMAN $650 PA MWA", 28, kind="bill")
    dull = 0.6 * seg(t, 6, 30)
    car(v, 640, GROUND, (220, 40, 40), 1.2, shine=1 - seg(t, 6, 30), t=t, dull=dull)
    if t >= 10:
        label_pop(v, t, 10, 640, 330, "VALÈ A DESANN", 30)
        h = lerp(220, 90, seg(t, 10, 32))
        v.rect(860, GROUND - h, 920, GROUND, fill=GOLD)
        arrow(v, 890, 330, 890, 330 + 70 * ((t * 0.8) % 1.0), RED, 7)
    if t < 30:
        sched = [(2 + k * 2.0, 0.8, (230, 540), (560, GROUND - 60), 70) for k in range(14)]
        flights(v, t, sched, 9)
    figure(v, 180, GROUND, ORANGE, t, 1, mood="smile" if t < 15 else ("flat" if t < 30 else "sad"))


def v13_bot(v, t):
    ground(v)
    driving = t >= 30
    if driving:
        scroll_dashes(v, t, 200, GROUND + 18, LGRAY)
    car(v, 700, GROUND, (60, 110, 200), 1.1, wheel=t * 6 if driving else 0, t=t)
    label_pop(v, t, 1, 700, 470, "$8,000", 30, t1=8)
    flights(v, t, series(1.5, 6, 0.2, 0.6, (220, 540), (650, GROUND - 60), 60), 9)
    sched = [(6 + k * 1.7, 0.8, (220, 540), (420, GROUND - 200), 60) for k in range(20)]
    n = arrived(t, sched)
    jar(v, 420, GROUND, 150, 210, n / 16, label="ENVESTISMAN", labsize=24)
    flights(v, t, sched, 9)
    label_pop(v, t, 6, 420, 410, "$650 PA MWA", 26)
    figure(v, 150, GROUND, GREEN, t, 1, mood="smile",
           arms=(80, 95, -10, 0) if any(s - 0.3 <= t < s + 0.4 for (s, *_r) in sched) else None)


video(13, title="LOGO A PA KONDWI",
      names=[("MACHIN NEF", ORANGE), ("MACHIN PWÒP", GREEN)],
      marks=[[(30, "5 AN")]] * 2,
      final=("Machin nan mennen w menm kote a.", "Diferans lan se kote lajan an ale."),
      scarves=[ORANGE, GREEN])([v13_top, v13_bot])


# =============================================================================
# 14. MENM PYEBWA, TAN DIFERAN
# =============================================================================

def v14_top(v, t):
    ground(v)
    soil(v, 600, GROUND, 150)
    old = t >= 31
    if t < 20:
        sh = math.sin(t * 1.4)
        fig = figure(v, 330, GROUND, ORANGE, t, 1 if sh > 0 else -1,
                     arms=(95, 70, -95, -70) if abs(sh) < 0.4 else (70, 120, -10, 0), mood="flat")
        v.circle(fig["hands"][0][0], fig["hands"][0][1] - 6, 7, fill=BROWN)
    else:
        fly(v, seg(t, 20, 21), (400, 560), (600, GROUND - 6), 60)
        if t >= 21:
            g = 0.03 + 0.25 * ease(seg(t, 21, 42))
            tree(v, 600, GROUND, g, coins=3 * seg(t, 35, 41), seed=3, t=t)
        figure(v, 360, GROUND, ORANGE, t, 1, old=old, mood="flat" if old else "smile",
               arms=(80, 95, -10, 0) if t < 21 else None)


def v14_bot(v, t):
    ground(v)
    soil(v, 600, GROUND, 150)
    fly(v, seg(t, 0.5, 1.5), (400, 560), (600, GROUND - 6), 60)
    if t >= 1.5:
        if t < 10:
            g = 0.03 + 0.1 * seg(t, 1.5, 10)
        elif t < 20:
            g = 0.13 + 0.32 * ease(seg(t, 10, 20))
        elif t < 31:
            g = 0.45 + 0.3 * ease(seg(t, 20, 31))
        else:
            g = 0.75 + 0.25 * ease(seg(t, 31, 36))
        tree(v, 600, GROUND, g, coins=18 * seg(t, 22, 38), seed=6, t=t)
    if t < 31:
        figure(v, 360, GROUND, GREEN, t, 1, mood="smile", arms=(80, 95, -10, 0) if t < 2 else None)
    else:
        figure(v, 520, GROUND, GREEN, t, 1, legs=(90, 92, 82, 86), lean=-14,
               arms=(30, 60, -20, -10), mood="smile", old=True)


video(14, title="MENM PYEBWA, TAN DIFERAN",
      marks=[[(0, "25 AN"), (10, "35 AN"), (20, "45 AN"), (31, "65 AN")]] * 2,
      final=("Tan se engredyan sekrè a.", "Ou pa ka achte l apre."),
      scarves=[ORANGE, GREEN])([v14_top, v14_bot])


# =============================================================================
# 15. MEN W FATIGE, KONPETANS OU PA JANM FATIGE
# =============================================================================

def v15_top(v, t):
    ground(v)
    running = t < 24
    clock(v, 730, 300, 120, t, running, t_stop=24, speed=1.6)
    k = int(min(t, 24) / 1.5)
    coin_pile(v, 160, GROUND, k, 10)
    v.rect(380, 590, 560, 610, fill=BROWN)
    v.rect(395, 610, 410, GROUND, fill=BROWN)
    v.rect(530, 610, 545, GROUND, fill=BROWN)
    if running:
        sw = math.sin(t * 9)
        figure(v, 330, GROUND, ORANGE, t, 1, arms=(150 + 25 * sw, 175 + 30 * sw, -10, 0),
               mood="flat" if t > 12 else "smile", sweat=t > 14)
        for j in range(16):
            tp = j * 1.5
            fly(v, seg(t, tp, tp + 0.8), (470, 580), (160, GROUND - 40), 90)
    else:
        figure(v, 300, GROUND, ORANGE, t, 1, legs=(90, 92, 82, 86), lean=25,
               arms=(30, 10, 20, 0), mood="sad", sweat=True)


def v15_bot(v, t):
    ground(v)
    clock(v, 860, 200, 70, t, t < 30, t_stop=30, speed=1.6)
    coins_in = 0
    if t < 12:
        fig = figure(v, 300, GROUND, GREEN, t, 1, arms=(70, 140, 60, 135), mood="smile")
        book(v, fig["hands"][0][0] + 6, fig["hands"][0][1] - 4, 1.1)
    elif t < 20:
        computer(v, 470, GROUND - 60, 1.0, t)
        v.rect(380, GROUND - 60, 560, GROUND - 46, fill=BROWN)
        figure(v, 330, GROUND, GREEN, t, 1, arms=(80, 70 + 10 * math.sin(t * 16), 70, 60), mood="smile")
    else:
        figure(v, 300, GROUND, GREEN, t, 1, mood="smile", arms=(60, 100, -10, 0))
        P = 4.0
        for j in range(6):
            s = 20 + j * P
            if t < s:
                continue
            q = (t - s) / P
            if q < 0.4:
                x = lerp(1000, 520, q / 0.4)
                fig = figure(v, x, GROUND, None, t, -1, walk=t * 7, arms=(70, 80, 60, 70))
                sack(v, fig["hands"][0][0] - 15, fig["hands"][0][1] + 10, 0.7)
            elif q < 0.55:
                figure(v, 520, GROUND, None, t, -1, arms=(80, 90, -10, 0))
                qq = (q - 0.4) / 0.15
                x = lerp(480, 180, qq)
                y = lerp(560, GROUND - 40, qq) - 80 * 4 * qq * (1 - qq)
                sack(v, x, y, 0.7)
            elif q < 1.0:
                x = lerp(520, 1050, (q - 0.55) / 0.45)
                figure(v, x, GROUND, None, t, 1, walk=t * 7)
            if q >= 0.55:
                coins_in += 1
        for i in range(coins_in):
            sack(v, 120 + (i % 3) * 55, GROUND - 32 - (i // 3) * 50, 0.7)
    label_pop(v, t, 18, 470, 230, "NOUVO KONPETANS", 32, col=YELLOW)


video(15, title="MEN W FATIGE, KONPETANS OU PA JANM FATIGE",
      names=[("È SIPLEMANTÈ", ORANGE), ("KONPETANS", GREEN)],
      final=("È w yo limite.", "Sa w konnen an pa gen limit."),
      scarves=[ORANGE, GREEN])([v15_top, v15_bot])


# =============================================================================
# 16. SA W WÈ A SE PA TOUT ISTWA A
# =============================================================================

def _photo(v, x, y, s=1.0):
    v.rect(x - 140 * s, y - 110 * s, x + 140 * s, y + 110 * s, fill=(25, 40, 70), outline=WHITE, w=4 * s, r=6)
    house_icon(v, x - 60 * s, y + 70 * s, 0.9 * s)
    car(v, x + 70 * s, y + 85 * s, (230, 50, 50), 0.6 * s, shine=1)
    figure(v, x + 5 * s, y + 90 * s, None, 0, 1, k=0.55 * s, arms=(150, 170, -150, -170))


def v16_top(v, t):
    ground(v)
    v.rect(470, 120, 830, 690, fill=(20, 20, 20), outline=LGRAY, w=6, r=26)
    v.rect(490, 160, 810, 650, fill=(25, 40, 70), r=6)
    _photo(v, 650, 390, 1.0)
    label_pop(v, t, 1.5, 650, 600, "REYISIT LI", 30, col=YELLOW)
    sad = t >= 14
    fig = figure(v, 220, GROUND, ORANGE, t, 1, lean=12 * seg(t, 14, 20),
                 arms=(85, 120, -10, 0), mood="sad" if sad else "open")
    phone(v, fig["hands"][0][0] + 12, fig["hands"][0][1] - 20, 40, 70)


def v16_bot(v, t):
    p = ease(seg(t, 24, 26))
    if p < 1:
        with v.fade(1 - p):
            wl = 260
            v.rect(10, wl, 990, 790, fill=DBLUE)
            v.poly([(320, wl), (680, wl), (760, 420), (720, 600), (560, 760), (420, 740), (260, 560), (240, 400)],
                   fill=(120, 160, 200))
            v.poly([(380, wl), (620, wl), (540, wl - 60), (460, wl - 60)], fill=(200, 225, 245))
            _photo(v, 500, wl - 130, 0.45)
            v.line([(10, wl), (990, wl)], BLUE, 4)
            for i, (tp, s, x, y) in enumerate(((6, "DÈT", 420, 360), (10, "ESTRÈS", 590, 430),
                                               (14, "ÈD FAMILYAL", 470, 530), (18, "ANE TRAVAY", 560, 640))):
                label_pop(v, t, tp, x, y, s, 30)
    if p > 0:
        with v.fade(p):
            ground(v)
            soil(v, 640, GROUND, 150)
            tree(v, 640, GROUND, 0.06 + 0.18 * ease(seg(t, 27, 40)), coins=2 * seg(t, 36, 40), seed=2, t=t)
            holding = t < 29
            fig = figure(v, 380, GROUND, GREEN, t, 1, arms=(85, 120, -10, 0) if holding else None, mood="smile")
            if holding:
                with v.fade(1 - seg(t, 28, 29)):
                    phone(v, fig["hands"][0][0] + 12, fig["hands"][0][1] - 20, 40, 70, screen=(10, 10, 10))


video(16, title="SA W WÈ A SE PA TOUT ISTWA A",
      final=("Ou wè rezilta yo.", "Ou pa wè pri yo te peye a."),
      scarves=[ORANGE, GREEN])([v16_top, v16_bot])


# =============================================================================
# 17. KIYÈS KI PEYE AN PREMYE?
# =============================================================================

JX = (265, 420, 575, 730, 885)


def _v17(v, t, order, scarf, first_self):
    ground(v)
    fig = figure(v, 80, GROUND, scarf, t, 1, arms=(80, 100, -10, 0), mood="smile")
    sx, sy = fig["hands"][0][0] + 18, fig["hands"][0][1] - 5
    sack(v, sx, sy, 0.8)
    v.text(sx, sy - 60, "SALÈ", 24, WHITE)
    cyc = min(2, int(t // 14))
    c0 = cyc * 14
    tl = t - c0
    if first_self:
        plan = [(0, 4), (1, 4), (2, 4), (3, 3), (4, 3)]
    else:
        plan = [(0, 5), (1, 5), (2, 4), (3, 4), (4, 2)]
    sched = []
    s = 1.0
    for (j, n) in plan:
        for i in range(n):
            sched.append((s, 0.6, j))
            s += 0.4
    got = [0] * 5
    for (st, d, j) in sched:
        if tl >= st + d:
            got[j] += 1
        fly(v, seg(tl, st, st + d), (sx, sy), (JX[j], GROUND - 160), 70, 9)
    mine_idx = 0 if first_self else 4
    for j, name in enumerate(order):
        if j == mine_idx:
            base = (cyc * 0.3 + 0.03) if first_self else 0.05
            f = base + (got[j] / 4) * (0.3 if first_self else 0.05)
            if not first_self:
                f = got[j] * 0.06 * (1 - seg(tl, 12, 13.5))
        else:
            f = got[j] / 6 * (1 - seg(tl, 12.5, 13.8))
        jar(v, JX[j], GROUND, 120, 160, f, label=name, labsize=21)


def v17_top(v, t):
    _v17(v, t, ("LWAYE", "BÒDWO", "MANJE", "PLEZI", "POU MWEN"), ORANGE, False)


def v17_bot(v, t):
    _v17(v, t, ("POU MWEN", "LWAYE", "BÒDWO", "MANJE", "PLEZI"), GREEN, True)


video(17, title="KIYÈS KI PEYE AN PREMYE?",
      marks=[[(0, "MWA 1"), (14, "MWA 6"), (28, "MWA 12")]] * 2,
      final=("Si w tann sa k rete a, p ap janm gen anyen ki rete.", "Pran pa w la anvan."),
      scarves=[ORANGE, GREEN])([v17_top, v17_bot])


# =============================================================================
# 18. TI $5 LA PA TI VRE
# =============================================================================

def _cal(v, t):
    lab = "30 JOU" if t < 12 else "1 AN"
    flipping = t < 10 or 12 <= t < 21
    calendar(v, 850, 190, lab, 1.0, flip=((t * 3) % 1.0) if flipping else 0)


def v18_top(v, t):
    ground(v)
    _cal(v, t)
    v.rect(360, 560, 500, 580, fill=BROWN)
    v.rect(372, 580, 386, GROUND, fill=BROWN)
    v.rect(474, 580, 488, GROUND, fill=BROWN)
    cup(v, 430, 560, 0.8, t)
    v.text(430, 430, "$5", 30, YELLOW)
    ticks = [k * 0.5 for k in range(int(min(t, 21) / 0.5))]
    for tp in ticks[-3:]:
        fly(v, seg(t, tp, tp + 0.5), (250, 540), (680, GROUND - 60), 70, 9)
    n = int(6 * seg(t, 0, 10) + 30 * seg(t, 12, 21))
    coin_pile(v, 680, GROUND, n, 10)
    if t >= 10:
        v.text(680, GROUND - 160 - 40 * seg(t, 12, 21), "$150" if t < 21 else "$1,825",
               32 if t < 21 else 40 * pop(t, 21), YELLOW)
    surprised = t >= 21
    fig = figure(v, 220, GROUND, ORANGE, t, 1, arms=(90, 95, -90, -95) if surprised else (80, 130, -10, 0),
                 mood="open" if surprised else "smile")
    if not surprised:
        cup(v, fig["hands"][0][0] + 8, fig["hands"][0][1] + 20, 0.45, t)


def v18_bot(v, t):
    ground(v)
    _cal(v, t)
    ticks = [k * 0.5 for k in range(int(min(t, 21) / 0.5))]
    for tp in ticks[-3:]:
        fly(v, seg(t, tp, tp + 0.5), (250, 540), (560, GROUND - 220), 70, 9)
    f = 0.15 * seg(t, 0, 10) + 0.55 * seg(t, 12, 21) + 0.5 * seg(t, 23, 34)
    jar(v, 560, GROUND, 170, 230, f, label="ENVESTISMAN")
    if t >= 23:
        for i in range(3):
            sparkle(v, 500 + i * 60, 420 - 20 * math.sin(t * 3 + i), 14 * (0.6 + 0.4 * math.sin(t * 5 + i)))
        label_pop(v, t, 24, 560, 330, "+ KWASANS", 34, col=YELLOW)
    figure(v, 220, GROUND, GREEN, t, 1, arms=(80, 95, -10, 0) if t < 21 and (t % 0.5) < 0.25 else None,
           mood="smile")


video(18, title="TI $5 LA PA TI VRE",
      marks=[[], []],
      final=("Ti depans chak jou fè gwo chif chak ane.", "Voye ti $5 la travay olye l dòmi."),
      scarves=[ORANGE, GREEN])([v18_top, v18_bot])


# =============================================================================
# 19. LAJAN W PA DÒMI NAN BANK LA
# =============================================================================

def v19_top(v, t):
    ground(v)
    cut = t >= 8
    bank(v, 440, GROUND, 300, 250, cut=cut)
    flights(v, t, series(1, 8, 0.6, 0.7, (200, 540), (440, GROUND - 100), 80), 10)
    pile = 8 if t >= 6 else int(arrived(t, series(1, 8, 0.6, 0.7, (0, 0), (0, 0))))
    if cut:
        out = [(9 + k * 1.0, 0.8, (440, GROUND - 80), ((690, 520) if k % 2 else (870, 520)), 60) for k in range(8)]
        back = [(13 + k * 0.6, 0.8, ((690, 520) if k % 2 else (870, 520)), (440, GROUND - 80), 60) for k in range(22)]
        pile = 8 + arrived(t, back) - min(4, arrived(t, out))
        flights(v, t, out, 9)
        flights(v, t, back, 9)
        for x, lab in ((690, "8%"), (870, "KAT KREDI 22%")):
            with v.fade(seg(t, 8.5, 9)):
                figure(v, x, GROUND, None, t, -1, arms=(80, 100, -10, 0), k=0.9)
                v.text(x, 330, lab, 28, WHITE, maxw=200)
    coin_pile(v, 440, GROUND - 36, pile, 9)
    if t >= 6.5:
        label_pop(v, t, 6.5, 200, 300, "0.5%", 34, col=YELLOW)
    fly(v, seg(t, 26, 27.5), (440, GROUND - 120), (230, 520), 80, 5)
    if t >= 27.5:
        coin(v, 245, 520, 5)
    figure(v, 180, GROUND, ORANGE, t, 1, arms=(80, 95, -10, 0) if t < 9 or 26 < t < 29 else None,
           mood="smile" if t < 12 else "flat")


def v19_bot(v, t):
    ground(v)
    bank(v, 440, GROUND, 260, 230, cut=True)
    s1 = series(1, 2, 0.6, 0.7, (200, 540), (440, GROUND - 100), 80)
    s2 = series(2.5, 6, 0.6, 0.9, (200, 540), (800, GROUND - 200), 100)
    flights(v, t, s1, 10)
    flights(v, t, s2, 10)
    coin_pile(v, 440, GROUND - 36, arrived(t, s1) + int(3 * seg(t, 10, 40)), 9)
    jar(v, 800, GROUND, 160, 220, arrived(t, s2) / 20 + 0.75 * seg(t, 10, 40), label="ENVESTISMAN")
    if t >= 10:
        for i in range(2):
            sparkle(v, 760 + i * 80, 430 - 15 * math.sin(t * 3 + i), 14)
    figure(v, 180, GROUND, GREEN, t, 1, arms=(80, 95, -10, 0) if t < 8.5 else None, mood="smile")


video(19, title="LAJAN W PA DÒMI NAN BANK LA",
      final=("Bank la pa kenbe lajan w.", "Li fè l travay — pou li."),
      scarves=[ORANGE, GREEN])([v19_top, v19_bot])


# =============================================================================
# 20. OU A 70 AN AP DI W MÈSI
# =============================================================================

def _timeline(v, t):
    xs = (200, 400, 600, 800)
    v.line([(150, 140), (850, 140)], GRAY, 4)
    for x, lab in zip(xs, ("25 AN", "40 AN", "55 AN", "70 AN")):
        v.line([(x, 128), (x, 152)], LGRAY, 4)
        v.text(x, 180, lab, 24, WHITE)
    px = lerp(200, 800, ease(seg(t, 2, 28)))
    v.circle(px, 140, 12, fill=YELLOW)


def v20_top(v, t):
    ground(v)
    _timeline(v, t)
    sched = [(2 + k * 2.0, 0.8, (230, 540), (500, GROUND - 160), 70) for k in range(11)]
    n = arrived(t, sched)
    tr = seg(t, 23, 25)
    if tr < 1:
        with v.fade(1 - tr):
            jar(v, 500, GROUND, 140, 190, n / 10, label="POU PITA")
    if tr > 0:
        with v.fade(tr):
            chest(v, 580 if t >= 29 else lerp(500, 580, seg(t, 25, 29)), GROUND, 200, 120, 1.0,
                  opened=ease(seg(t, 30, 31)))
            v.text(580 if t >= 29 else lerp(500, 580, seg(t, 25, 29)), GROUND + 30, "POU PITA", 24, WHITE)
    flights(v, t, sched, 9)
    figure(v, 160, GROUND, GREEN, t, 1, k=0.95, mood="smile",
           arms=(80, 95, -10, 0) if any(s - 0.3 <= t < s + 0.4 for (s, *_r) in sched) else None)
    waving = t >= 32
    wv = math.sin(t * 8)
    figure(v, 820, GROUND, GREEN, t, -1, old=True, mood="smile",
           arms=(160 + 15 * wv, 190 + 20 * wv, -10, 0) if waving else (70, 80, -10, 0))
    label_pop(v, t, 33, 820, 300, "MÈSI", 40, col=YELLOW)


def v20_bot(v, t):
    ground(v)
    _timeline(v, t)
    jar(v, 560, GROUND, 140, 190, 0.0, label="POU PITA")
    icons = [lambda: phone(v, 380, 380, 45, 80), lambda: sneaker(v, 380, 420, 0.6),
             lambda: plate(v, 380, 420, 0.6), lambda: shirt(v, 380, 400, 0.6)]
    if 2 <= t < 27:
        k = int((t - 2) // 2.5)
        with v.fade(1 - seg((t - 2) % 2.5, 1.8, 2.5)):
            icons[k % 4]()
        fly(v, seg((t - 2) % 2.5, 0, 0.7), (230, 540), (380, 410), 60, 9)
    figure(v, 160, GROUND, ORANGE, t, 1, k=0.95, mood="smile" if t < 28 else "flat")
    head_hand = t >= 30
    figure(v, 760, GROUND, ORANGE, t, -1, old=True, mood="sad" if head_hand else "flat",
           arms=(165, 230, -10, 0) if head_hand else None)


video(20, title="OU A 70 AN AP DI W MÈSI",
      final=("Chak ti pyès ou sere jodi a se yon kado.", "Pou moun ou pral ye demen an."),
      scarves=[GREEN, ORANGE])([v20_top, v20_bot])
