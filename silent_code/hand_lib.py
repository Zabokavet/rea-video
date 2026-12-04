"""Hand-and-pen reading reels (9:16): a book page with the narration printed on it,
a right hand tracing the words with a pen, and a yellow highlighter following the voice.
Run with SC_VERTICAL=1."""
import re
from draw import *  # noqa
from engine import Base

VOICES = {"n": ("am_onyx", 0.9)}  # one deep, calm American male narrator for the whole pack
GAP = 0.35
LEAD = 0.4
END_HOLD = 2.6
CAP_WORDS = 5

PX0, PY0, PX1, PY1 = 120, 330, 1010, 1660    # the right-hand page (the one the hand works on)
TX0, TX1, TY0 = 185, 950, 450                 # text block on that page
FS, LH = 52, 80
SKIN = hx("5b3a29")
SKIN_HI = hx("7a4f37")
SKIN_DK = hx("3f281c")
SLEEVE = hx("141416")
INK = hx("1c1a18")
HL = hx("ffe066")
GOLD = hx("d9b45a")


def make_beats(narration, tts_fix=None):
    """Split the narration into sentence-sized beats (exact text kept); tts_fix maps printed->spoken words."""
    text = " ".join(narration.split())
    parts = re.findall(r'.+?(?:[.!?](?=\s)|$)', text)
    beats = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        b = dict(say=p, v=dict(k="page"))
        if tts_fix:
            spoken = p
            for a, c in tts_fix.items():
                spoken = re.sub(r"\b%s\b" % re.escape(a), c, spoken)
            if spoken != p:
                assert len(spoken.split()) == len(p.split()), (p, spoken)
                b["tts"] = spoken
        beats.append(b)
    return beats


def desk_and_book():
    # dark wooden desk
    img = gradient(hx("3a2416"), hx("1c110a"))
    d = D(img)
    rnd = random.Random(5)
    for x in range(-40, W + 40, 150):
        d.line([(x, 0), (x + rnd.uniform(-20, 20), H)], fill=A((0, 0, 0), 0.35), width=4)
        for k in range(18):
            yy = rnd.uniform(0, H)
            d.arc((x + 10, yy - 80, x + 140, yy + 80), 250, 290, fill=A(hx("5a3a24"), 0.35), width=3)
    img = texture(img, 10, 2, seed=3, blur=1)
    d = D(img)
    # book shadow + left page edge + right page
    rrect(d, (40, PY0 + 30, PX1 + 40, PY1 + 50), 20, fill=A((0, 0, 0), 0.55))
    d.polygon([(0, PY0 + 20), (PX0 + 10, PY0), (PX0 + 10, PY1), (0, PY1 + 20)], fill=A(hx("efe6d2"), 1))
    for i in range(6):
        d.line([(PX1 + 4 + i * 3, PY0 + 6 + i * 3), (PX1 + 4 + i * 3, PY1 + 4 + i * 3)], fill=A(hx("d9cdb4"), 1), width=2)
    page = Image.new("RGB", (PX1 - PX0, PY1 - PY0), hx("f6efdf"))
    page = texture(page, 5, 2, seed=9, blur=1)
    arr = np.asarray(page).astype(np.float32)
    xs = np.arange(PX1 - PX0, dtype=np.float32)
    shade = 1 - 0.22 * np.exp(-(xs / 60) ** 2) - 0.06 * np.exp(-((xs - (PX1 - PX0)) / 40) ** 2)
    arr *= shade[None, :, None]
    img.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8)), (PX0, PY0))
    d = D(img)
    d.line([(PX0 + 2, PY0), (PX0 + 2, PY1)], fill=A((60, 40, 20), 0.35), width=6)
    # warm lamp light from the top-left
    light = radial((255, 214, 150), (0, 0, 0), cx=W * 0.15, cy=H * 0.12, r=1900)
    a = np.asarray(img).astype(np.float32) * (0.5 + 0.75 * np.asarray(light).astype(np.float32) / 255)
    return vignette(Image.fromarray(a.clip(0, 255).astype(np.uint8)), 0.55)


def hand_with_pen(d, tx, ty, S=1.3):
    """Right hand holding a black pen, pen tip at (tx, ty); forearm in a black sleeve from bottom-right."""
    u = (0.5, -0.866)          # pen direction (tip -> top), up-right
    v = (0.866, 0.5)           # perpendicular, toward the hand
    P = lambda s, o=0: (tx + (u[0] * s + v[0] * o) * S, ty + (u[1] * s + v[1] * o) * S)
    _line = d.line
    _ell = d.ellipse

    class _D:  # scale widths/radii of the hand parts with S
        def line(self, pts, fill=None, width=1, joint=None):
            _line(pts, fill=fill, width=int(width * S), joint=joint)

        def ellipse(self, box, fill=None, outline=None, width=1):
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            rx, ry = (box[2] - box[0]) / 2 * S, (box[3] - box[1]) / 2 * S
            _ell((cx - rx, cy - ry, cx + rx, cy + ry), fill=fill, outline=outline, width=width)

        def polygon(self, pts, fill=None):
            dd.polygon(pts, fill=fill)

        def arc(self, box, a0, a1, fill=None, width=1):
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            rx, ry = (box[2] - box[0]) / 2 * S, (box[3] - box[1]) / 2 * S
            dd.arc((cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=fill, width=int(width * S))
    dd = d
    d = _D()
    c = P(120, 110)            # centre of the back of the hand
    # forearm in a black sleeve, a realistic width, running off-frame to the bottom-right
    w0 = P(150, 190)
    anc = (W + 260, H + 260)
    dx, dy = anc[0] - w0[0], anc[1] - w0[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    r0, r1 = 62 * S, 92 * S
    dd.polygon([(w0[0] + nx * r0, w0[1] + ny * r0), (anc[0] + nx * r1, anc[1] + ny * r1), (anc[0] - nx * r1, anc[1] - ny * r1),
                (w0[0] - nx * r0, w0[1] - ny * r0)], fill=A(SLEEVE, 1))
    dd.polygon([(w0[0] + nx * r0 * 0.5, w0[1] + ny * r0 * 0.5), (anc[0] + nx * r1 * 0.45, anc[1] + ny * r1 * 0.45),
                (anc[0] + nx * r1 * 0.1, anc[1] + ny * r1 * 0.1), (w0[0] + nx * r0 * 0.15, w0[1] + ny * r0 * 0.15)], fill=A(hx("26262b"), 1))
    # wrist + back of hand
    d.ellipse((w0[0] - 70, w0[1] - 95, w0[0] + 50, w0[1] + 5), fill=A(SKIN, 1))
    d.ellipse((c[0] - 105, c[1] - 75, c[0] + 95, c[1] + 80), fill=A(SKIN, 1))
    d.ellipse((c[0] - 70, c[1] - 55, c[0] + 40, c[1] + 10), fill=A(SKIN_HI, 0.45))
    # cuff over the wrist
    dd.polygon([(w0[0] + nx * r0 * 1.15, w0[1] + ny * r0 * 1.15), (w0[0] - nx * r0 * 1.15, w0[1] - ny * r0 * 1.15),
                (w0[0] - nx * r0 * 1.15 + dx / L * 60 * S, w0[1] - ny * r0 * 1.15 + dy / L * 60 * S),
                (w0[0] + nx * r0 * 1.15 + dx / L * 60 * S, w0[1] + ny * r0 * 1.15 + dy / L * 60 * S)], fill=A(SLEEVE, 1))
    # curled ring + little fingers (under the hand)
    for off, ln in ((150, 60), (175, 40)):
        a0 = P(55, off - 40)
        d.line([P(85, off - 10), a0], fill=A(SKIN_DK, 1), width=34, joint="curve")
        d.ellipse((a0[0] - 17, a0[1] - 17, a0[0] + 17, a0[1] + 17), fill=A(SKIN_DK, 1))
    # middle finger, curled under the pen
    m0, m1 = P(115, 70), P(38, 22)
    d.line([m0, m1], fill=A(SKIN_DK, 1), width=36)
    d.ellipse((m1[0] - 18, m1[1] - 18, m1[0] + 18, m1[1] + 18), fill=A(SKIN_DK, 1))
    # pen
    tip = (tx, ty)
    top = P(300)
    d.line([P(28), top], fill=A(hx("0c0c0e"), 1), width=20)
    d.line([P(40, -5), P(290, -5)], fill=A((255, 255, 255), 0.14), width=4)
    dd.polygon([tip, (P(30, -10)), (P(30, 10))], fill=A(hx("2a2a2e"), 1))
    dd.ellipse((tx - 3, ty - 3, tx + 3, ty + 3), fill=A(hx("0a0a0a"), 1))
    r0 = P(210)
    d.line([P(205), P(222)], fill=A(hx("c9c9cc"), 1), width=22)
    # index finger along the pen
    i0, i1 = P(150, 52), P(48, 14)
    d.line([i0, P(100, 30), i1], fill=A(SKIN, 1), width=38, joint="curve")
    d.ellipse((i1[0] - 19, i1[1] - 19, i1[0] + 19, i1[1] + 19), fill=A(SKIN, 1))
    d.ellipse((i1[0] - 12, i1[1] - 9, i1[0] + 6, i1[1] + 7), fill=A(hx("b48a74"), 0.85))
    d.line([P(120, 38), P(70, 22)], fill=A(SKIN_HI, 0.5), width=6)
    # thumb on the other side of the pen
    t0, t1 = P(130, 40), P(62, -16)
    d.line([t0, t1], fill=A(SKIN, 1), width=36)
    d.ellipse((t1[0] - 18, t1[1] - 18, t1[0] + 18, t1[1] + 18), fill=A(SKIN, 1))
    d.ellipse((t1[0] - 11, t1[1] - 12, t1[0] + 5, t1[1] + 4), fill=A(hx("b48a74"), 0.85))
    # knuckle highlights
    for o in (40, 75, 110):
        k = P(150, o)
        d.arc((k[0] - 20, k[1] - 14, k[0] + 20, k[1] + 14), 200, 320, fill=A(SKIN_HI, 0.6), width=4)


class HandPen(Base):
    xfade = 0
    cap = None

    def setup(self):
        m = self.tl.mod
        self.HOOK = m.HOOK
        self.BG = desk_and_book()
        self.font = F("ebgaramond", FS)
        self.words = [w for b in self.beats for w in b.words]
        # lay out the whole narration on the one page
        x, y = TX0, TY0
        sp = self.font.getlength(" ")
        self.pos = []
        for w in self.words:
            wd = self.font.getlength(w["w"])
            if x + wd > TX1 and x > TX0:
                x, y = TX0, y + LH
            self.pos.append((x, y, wd))
            x += wd + sp
        self.last_y = y
        assert y < PY1 - 80, "narration does not fit on the page"
        self.tip = None

    def bg(self, t):
        return self.BG.copy()

    def current(self, t):
        cur = -1
        for i, w in enumerate(self.words):
            if w["t0"] <= t:
                cur = i
        return cur

    def frame(self, t):
        img = self.BG.copy()
        d = D(img)
        cur = self.current(t)
        speaking = cur >= 0 and t <= self.words[cur]["t1"] + 0.6
        # highlighter: read words stay softly marked, the current word is marked as it is read
        for i, (x, y, wd) in enumerate(self.pos):
            if i < cur or (i == cur and not speaking):
                d.rectangle((x - 4, y - FS * 0.78, x + wd + 4, y + FS * 0.22), fill=A(HL, 0.38))
            elif i == cur:
                w = self.words[i]
                fr = clamp01((t - w["t0"]) / max(0.08, w["t1"] - w["t0"]))
                d.rectangle((x - 4, y - FS * 0.78, x + 4 + wd * fr, y + FS * 0.22), fill=A(HL, 0.75))
        for (x, y, wd), w in zip(self.pos, self.words):
            d.text((x, y), w["w"], font=self.font, fill=A(INK, 0.95), anchor="ls")
        # pen tip: follows the word being read, rests under the last word otherwise
        if cur < 0:
            x, y, wd = self.pos[0]
            target = (x - 20, y + 30)
        else:
            x, y, wd = self.pos[cur]
            w = self.words[cur]
            fr = clamp01((t - w["t0"]) / max(0.08, w["t1"] - w["t0"]))
            target = (x + wd * fr, y + 12)
        if self.tip is None or abs(self.tip[1] - target[1]) > 2 * LH:
            self.tip = target
        else:
            k = 0.45
            self.tip = (lerp(self.tip[0], target[0], k), lerp(self.tip[1], target[1], k))
        hand_with_pen(d, self.tip[0], self.tip[1])
        # hook (first 3 s) and signature (last 3 s)
        if t < 3.4:
            a = ease(t / 0.25) * (1 - ease((t - 3.0) / 0.4))
            f = F("montserrat", 74, 900)
            lines = wrap(self.HOOK, f, 980)
            for i, l in enumerate(lines):
                yy = 150 - (len(lines) - 1) * 44 + i * 88
                text(d, (W / 2, yy), l, f, (255, 255, 255), alpha=a, stroke=6, sfill=(10, 8, 6))
        if t > self.tl.total - 3.0:
            a = ease((t - (self.tl.total - 3.0)) / 0.5)
            text(d, (W / 2, 1800), "THE SILENT CODE", F("cinzel", 40, 700), GOLD, alpha=a)
        return img
