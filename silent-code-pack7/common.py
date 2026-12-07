"""Shared rendering: camera, grain, vignette, karaoke captions, hook, end hold + fade, encoding."""
import json, math, os, subprocess, wave
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = Path(__file__).resolve().parent
FONTS = Path(os.environ.get("PACK7_FONTS", HERE / "fonts"))
GOLD = (255, 200, 40)
RED = (226, 38, 38)


def font(name, size, var=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if var:
        f.set_variation_by_name(var)
    return f


# ---------------------------------------------------------------- helpers
def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


def smooth_noise(w, h, scale, seed=0, octaves=4):
    """Cheap value-noise texture in [0,1], shape (h, w)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        gw, gh = max(2, int(w / scale) + 2), max(2, int(h / scale) + 2)
        g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
        g = np.asarray(g.resize((w, h), Image.BICUBIC), np.float32) / 255
        out += g * amp; tot += amp; amp *= 0.5; scale /= 2
    return out / tot


def radial(w, h, cx, cy, rx, ry=None, power=2.0):
    """Radial falloff 1 at centre -> 0 at radius."""
    ry = ry or rx
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    return np.clip(1 - d, 0, 1) ** power


def add_light(arr, mask, color, strength=1.0):
    """Additive light: arr float32 HxWx3 (0..255)."""
    arr += mask[..., None] * np.array(color, np.float32)[None, None, :] * strength
    return arr


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def glow_sprite(r, color, blur=None, core=0.35):
    s = int(r * 4)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    m = radial(s, s, s / 2, s / 2, r * 2, power=2.2)
    m2 = radial(s, s, s / 2, s / 2, r * core, power=0.6)
    a = np.clip(m * 0.85 + m2, 0, 1)
    rgb = np.ones((s, s, 3), np.float32) * np.array(color, np.float32)
    rgb = rgb * (1 - m2[..., None] * 0.6) + 255 * m2[..., None] * 0.6
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA")
    return im


def paste_center(base, sprite, x, y, alpha=1.0):
    if alpha <= 0.003:
        return
    if alpha < 1:
        sprite = sprite.copy()
        a = np.asarray(sprite.getchannel("A"), np.float32) * alpha
        sprite.putalpha(Image.fromarray(a.astype(np.uint8)))
    base.alpha_composite(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2))) if base.mode == "RGBA" else \
        base.paste(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)), sprite)


class Camera:
    """Shots: list of (t_start, (cx, cy, vw) start, (cx, cy, vw) end). Cuts at shot starts; ease inside a shot."""

    def __init__(self, shots, t_end):
        self.shots = sorted(shots, key=lambda s: s[0]); self.t_end = t_end

    def at(self, t):
        i = max(k for k, s in enumerate(self.shots) if s[0] <= t or k == 0)
        t0, a, b = self.shots[i]
        t1 = self.shots[i + 1][0] if i + 1 < len(self.shots) else self.t_end
        x = (t - t0) / max(t1 - t0, 1e-3)
        x = 0.5 - 0.5 * math.cos(math.pi * min(max(x, 0), 1))  # gentle in/out
        return tuple(lerp(a[j], b[j], x) for j in range(3)), i


def view(base, cx, cy, vw, dyn=None):
    """Crop a 9:16 window (centre cx,cy, width vw, base pixels) and scale to W x H. dyn(img, x0, y0, s) draws extras."""
    vh = vw * H / W
    x0, y0 = cx - vw / 2, cy - vh / 2
    x0 = min(max(x0, 0), base.width - vw); y0 = min(max(y0, 0), base.height - vh)
    pad = 2
    bx0, by0 = int(x0) - pad, int(y0) - pad
    bx0, by0 = max(bx0, 0), max(by0, 0)
    crop = base.crop((bx0, by0, min(int(x0 + vw) + pad + 1, base.width), min(int(y0 + vh) + pad + 1, base.height)))
    if dyn:
        crop = crop.convert("RGBA"); dyn(crop, bx0, by0)
        crop = crop.convert("RGB")
    return crop.resize((W, H), Image.BILINEAR, box=(x0 - bx0, y0 - by0, x0 - bx0 + vw, y0 - by0 + vh))


# ---------------------------------------------------------------- post: grain + vignette
_GRAIN = None
_VIG = None


def finish(img, grain=7.0, vig=0.55, seed=0):
    global _GRAIN, _VIG
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        _GRAIN = [np.asarray(Image.fromarray((128 + 40 * rng.normal(0, 1, (H // 2, W // 2))).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 40 - 3.2 for _ in range(6)]
        _VIG = (1 - vig * (np.clip(np.sqrt(((np.mgrid[0:H, 0:W][1] - W / 2) / (W * 0.75)) ** 2 +
                                           ((np.mgrid[0:H, 0:W][0] - H / 2) / (H * 0.68)) ** 2), 0, 1.4) ** 2.2))
        _VIG = np.clip(_VIG, 0, 1).astype(np.float32)[..., None]
    a = np.asarray(img, np.float32) * _VIG + _GRAIN[(seed // 2) % 6] * grain * 0.45
    return to_img(a)


# ---------------------------------------------------------------- captions
CAP_FONT = None


def pages(words, max_words=4, max_chars=18):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        txt = " ".join(words[j]["w"] for j in cur)
        end = w["w"].rstrip("'\"’")[-1:] in ".?!:" or w["w"].endswith("—")
        nxt = words[i + 1]["w"] if i + 1 < len(words) else ""
        if end or len(cur) >= max_words or len(txt) + len(nxt) + 1 > max_chars:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for k, p in enumerate(out):
        s = words[p[0]]["s"] - 0.05
        e = words[p[-1]]["e"] + 0.25
        if k + 1 < len(out):
            e = min(max(e, words[p[-1]]["e"] + 0.05), words[out[k + 1][0]]["s"] - 0.05)
        res.append((s, e, p))
    return res


def caption_layer(words, pg, t, y=1330, accent=GOLD):
    global CAP_FONT
    if CAP_FONT is None:
        CAP_FONT = font("Montserrat.ttf", 72, "ExtraBold")
    s, e, idx = pg
    toks = [words[i]["w"].upper() for i in idx]
    # layout: wrap into lines of width <= 940
    sp = CAP_FONT.getlength(" ")
    lines, cur, cw = [], [], 0
    for k, tok in zip(idx, toks):
        lw = CAP_FONT.getlength(tok)
        if cur and cw + sp + lw > 940:
            lines.append(cur); cur, cw = [], 0
        cur.append((k, tok, lw)); cw += (sp if cw else 0) + lw
    lines.append(cur)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    lh = 94
    y0 = y - lh * len(lines) / 2
    pop = ease((t - s) / 0.12)
    started = [k for k in idx if words[k]["s"] - 0.03 <= t]
    cur_k = started[-1] if started and t < words[started[-1]]["e"] + 0.45 else None
    for li, line in enumerate(lines):
        tw = sum(x[2] for x in line) + sp * (len(line) - 1)
        x = (W - tw) / 2
        for k, tok, lw in line:
            w = words[k]
            active = k == cur_k
            done = t >= w["e"]
            col = accent if active else (255, 255, 255)
            yy = y0 + li * lh + (1 - pop) * 14
            if active:
                yy -= 4
            d.text((x, yy), tok, font=CAP_FONT, fill=col + (255,), stroke_width=7, stroke_fill=(0, 0, 0, 235))
            x += lw + sp
    a = min(1, (t - s) / 0.08, (e - t) / 0.08)
    if a < 1:
        layer.putalpha(Image.fromarray((np.asarray(layer.getchannel("A"), np.float32) * max(a, 0)).astype(np.uint8)))
    # soft shadow
    sh = layer.getchannel("A").filter(ImageFilter.GaussianBlur(10))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow.putalpha(sh.point(lambda v: int(v * 0.55)))
    shadow.alpha_composite(layer)
    return shadow


# ---------------------------------------------------------------- hook
def hook_layer(text, accent_words, accent, t, dur=3.0, y=560):
    f = font("Anton-Regular.ttf", 150)
    words_ = text.split()
    lines, cur = [], []
    for w in words_:
        test = " ".join(cur + [w])
        if cur and f.getlength(test) > 930:
            lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    size = 150
    widest = max(f.getlength(" ".join(l)) for l in lines)
    if widest > 960:
        size = int(150 * 960 / widest); f = font("Anton-Regular.ttf", size)
    lh = int(size * 1.12)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    y0 = y - lh * len(lines) / 2
    for li, l in enumerate(lines):
        tw = f.getlength(" ".join(l)); x = (W - tw) / 2
        for w in l:
            col = accent if w.strip("“”\"'").upper() in accent_words else (255, 255, 255)
            d.text((x, y0 + li * lh), w, font=f, fill=col + (255,), stroke_width=8, stroke_fill=(0, 0, 0, 255))
            x += f.getlength(w + " ")
    # punch-in scale + fade out
    sc = 1 + 0.18 * (1 - ease(t / 0.22))
    if sc != 1:
        big = layer.resize((int(W * sc), int(H * sc)), Image.BILINEAR)
        cy = int(y * sc)
        layer = big.crop((int((big.width - W) / 2), cy - y, int((big.width - W) / 2) + W, cy - y + H))
    a = min(1, t / 0.08, (dur - t) / 0.25)
    sh = layer.getchannel("A").filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.putalpha(sh.point(lambda v: int(v * 0.7)))
    out.alpha_composite(layer)
    if a < 1:
        out.putalpha(Image.fromarray((np.asarray(out.getchannel("A"), np.float32) * max(a, 0)).astype(np.uint8)))
    return out


# ---------------------------------------------------------------- render loop
class Video:
    """Subclass: set self.words, implement scene(t, fi) -> RGB Image (W x H). Configure hook/accent."""
    hook = ""; hook_accent = (); accent = RED; grain = 7.0; vig = 0.55

    def __init__(self, workdir, words):
        self.dir = Path(workdir); self.words = words
        self.speech_end = words[-1]["e"] + 0.55
        self.hold = 1.0; self.fade = 0.8
        self.duration = self.speech_end + self.hold + self.fade
        self.pages = pages(words)

    def find(self, text, start=0):
        """Start time of the first word sequence matching text (case/punct-insensitive) at or after word index start."""
        norm = lambda s: "".join(c for c in s.lower() if c.isalnum())
        target = [norm(x) for x in text.split()]
        for i in range(start, len(self.words) - len(target) + 1):
            if all(norm(self.words[i + k]["w"]) == target[k] for k in range(len(target))):
                return i
        raise KeyError(text)

    def ts(self, text, start=0):
        return self.words[self.find(text, start)]["s"]

    def te(self, text, start=0):
        i = self.find(text, start); return self.words[i + len(text.split()) - 1]["e"]

    def frame(self, fi):
        t = fi / FPS
        tt = min(t, self.speech_end)                      # final hold = frozen frame
        img = self.scene(tt, int(tt * FPS))
        img = finish(img, self.grain, self.vig, seed=int(tt * FPS))
        img = img.convert("RGBA")
        for pg in self.pages:
            if pg[0] <= t < pg[1] and t < self.speech_end:
                img.alpha_composite(caption_layer(self.words, pg, t, accent=self.cap_accent()))
                break
        if t < 3.0:
            img.alpha_composite(hook_layer(self.hook, self.hook_accent, self.accent, t))
        img = img.convert("RGB")
        if t > self.speech_end + self.hold:
            k = 1 - ease((t - self.speech_end - self.hold) / self.fade)
            img = to_img(np.asarray(img, np.float32) * k)
        return img.tobytes()

    def cap_accent(self):
        return GOLD

    def audio(self):
        """Return float32 mono array at 48k of ambience/sfx (bed), same length as video."""
        return np.zeros(int(self.duration * 48000), np.float32)


_V = None


def _init(v):
    global _V
    _V = v


def _work(fi):
    return _V.frame(fi)


def render(v, out_mp4, procs=4, preview=None):
    n = int(round(v.duration * FPS))
    out_mp4 = Path(out_mp4)
    if preview is not None:   # write a few stills
        for t in preview:
            Image.frombytes("RGB", (W, H), v.frame(int(t * FPS))).save(out_mp4.parent / f"{out_mp4.stem}_{t:05.1f}.jpg", quality=85)
        return
    bed = v.audio()
    bed = np.pad(bed, (0, max(0, int(v.duration * 48000) - len(bed))))[: int(v.duration * 48000)]
    bed_wav = v.dir / "bed.wav"
    with wave.open(str(bed_wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((np.clip(bed, -1, 1) * 32767).astype(np.int16).tobytes())
    fade_st = v.speech_end + v.hold
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(v.dir / "narration.wav"), "-i", str(bed_wav),
           "-filter_complex",
           f"[1:a]adelay=0|0,apad[n];[n][2:a]amix=inputs=2:duration=longest:normalize=0,"
           f"afade=t=out:st={fade_st:.2f}:d={v.fade:.2f},atrim=0:{v.duration:.3f},alimiter=limit=0.95[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
           "-t", f"{v.duration:.3f}", str(out_mp4)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(procs, initializer=_init, initargs=(v,)) as pool:
        for b in pool.imap(_work, range(n), chunksize=4):
            p.stdin.write(b)
    p.stdin.close(); p.wait()
    assert p.returncode == 0


# ---------------------------------------------------------------- audio helpers (48 kHz)
SRA = 48000


def a_noise(sec, seed=0):
    return np.random.default_rng(seed).normal(0, 1, int(sec * SRA)).astype(np.float32)


def a_lowpass(x, fc):
    a = math.exp(-2 * math.pi * fc / SRA); y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via lfilter-free cumulative trick (chunked python loop is too slow) -> use FFT
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SRA)
    X *= 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def a_bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SRA)
    X *= (1 / np.sqrt(1 + (f / hi) ** 4)) * (1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 4))
    return np.fft.irfft(X, len(x)).astype(np.float32)


def a_tone(sec, freqs, amps=None, detune=0.0):
    t = np.arange(int(sec * SRA)) / SRA; y = np.zeros_like(t)
    for k, f in enumerate(freqs):
        a = amps[k] if amps else 1.0
        y += a * np.sin(2 * np.pi * f * t) + (a * 0.5 * np.sin(2 * np.pi * (f + detune) * t) if detune else 0)
    return y.astype(np.float32)


def a_env(n, att, rel):
    e = np.ones(n, np.float32); na, nr = int(att * SRA), int(rel * SRA)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def a_put(bed, t, x, gain=1.0):
    i = int(t * SRA)
    if i >= len(bed):
        return
    x = x[: len(bed) - i]; bed[i:i + len(x)] += x * gain


def norm(x, peak):
    return x / (np.abs(x).max() + 1e-9) * peak


def db(x):
    return 10 ** (x / 20)


def load_words(d):
    return json.loads((Path(d) / "words.json").read_text())
