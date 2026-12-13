"""Soft original instrumental bed (warm pad + gentle piano + bass + reverb), different per video,
then mixed under the narration with ducking and a swell on the end card.

usage: music.py N VOICE.wav VO.json OUT.wav TOTAL_DUR END_CARD_START
"""
import sys, json, math
import numpy as np, soundfile as sf

SR = 48000
# (key root midi, bpm, progression in scale degrees, scale) — one mood per video
MOODS = [
    (50, 64, [1, 5, 6, 4], "maj"), (53, 60, [6, 4, 1, 5], "maj"), (48, 58, [1, 6, 4, 5], "maj"), (55, 70, [1, 4, 6, 5], "maj"),
    (52, 60, [4, 1, 5, 6], "maj"), (50, 66, [6, 5, 4, 5], "min"), (57, 60, [1, 3, 4, 5], "maj"), (53, 56, [1, 4, 1, 5], "maj"),
    (48, 68, [1, 5, 4, 4], "maj"), (55, 62, [1, 6, 2, 5], "maj"), (52, 70, [1, 5, 6, 4], "maj"), (50, 56, [1, 6, 7, 5], "min"),
    (45, 62, [1, 6, 3, 7], "min"), (53, 60, [1, 5, 6, 3], "maj"), (55, 66, [4, 5, 3, 6], "maj"), (48, 58, [6, 4, 1, 5], "maj"),
    (52, 54, [1, 4, 6, 5], "maj"), (50, 64, [1, 7, 6, 7], "min"), (57, 64, [1, 4, 5, 1], "maj"), (45, 66, [1, 3, 4, 1], "maj"),
]
SCALES = {"maj": [0, 2, 4, 5, 7, 9, 11], "min": [0, 2, 3, 5, 7, 8, 10]}


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def chord(root, deg, scale):
    sc = SCALES[scale]
    return [root + sc[(deg - 1 + k) % 7] + 12 * ((deg - 1 + k) // 7) for k in (0, 2, 4)]


def tone(f, n, parts=((1, 1.0), (2, 0.28), (3, 0.1), (4, 0.04)), det=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for m, a in parts:
        out += a * (np.sin(2 * np.pi * f * m * (1 + det) * t) + np.sin(2 * np.pi * f * m * (1 - det) * t + 1.3)) / 2
    return out


def env_adsr(n, att, rel):
    e = np.ones(n); a = min(n, int(att * SR)); r = min(n, int(rel * SR))
    e[:a] = np.linspace(0, 1, a) ** 1.5
    if r: e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return e


def reverb(x, secs=3.2, seed=0):
    rng = np.random.default_rng(seed); n = int(secs * SR)
    t = np.arange(n) / SR
    out = []
    for ch in range(2):
        ir = rng.normal(0, 1, n) * np.exp(-t / 0.75)
        ir[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
        L = len(x) + n; N = 1 << (L - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[: len(x)]
        out.append(y / (np.abs(y).max() + 1e-9))
    return np.stack(out, 1)


def compose(n, dur):
    root, bpm, prog, scale = MOODS[(n - 1) % len(MOODS)]
    rng = np.random.default_rng(n * 7)
    beat = 60 / bpm; bar = beat * 4
    N = int(dur * SR) + SR
    pad = np.zeros(N); keys = np.zeros(N); bass = np.zeros(N)
    nbars = int(dur / bar) + 2
    for b in range(nbars):
        deg = prog[b % len(prog)]
        notes = chord(root, deg, scale)
        s0 = int(b * bar * SR); ln = int((bar + 1.6) * SR)
        if s0 >= N: break
        ln = min(ln, N - s0)
        e = env_adsr(ln, 1.4, 1.8)
        for m in notes + [notes[0] + 12]:
            pad[s0:s0 + ln] += tone(hz(m), ln, det=0.0025) * e * 0.22
        bass[s0:s0 + ln] += tone(hz(notes[0] - 12), ln, parts=((1, 1.0), (2, 0.15))) * e * 0.28
        # gentle piano: a few notes per bar, rising arpeggio, skips in the first bar
        if b == 0: continue
        pattern = [0, 2, 1, 2] if b % 2 else [0, 1, 2, 1]
        for k, step in enumerate(pattern):
            if rng.random() < 0.18: continue
            st = s0 + int(k * beat * SR); ln2 = min(int(2.6 * SR), N - st)
            if ln2 <= 0: continue
            m = notes[step] + 12
            t = np.arange(ln2) / SR
            pl = tone(hz(m), ln2, parts=((1, 1.0), (2, 0.45), (3, 0.18), (5, 0.05))) * np.exp(-t / 0.75)
            pl[: int(0.006 * SR)] *= np.linspace(0, 1, int(0.006 * SR))
            keys[st:st + ln2] += pl * rng.uniform(0.11, 0.17)
    dry = pad + bass + keys
    wet = reverb(dry, seed=n)
    mix = np.stack([dry, dry], 1) * 0.55 + wet * np.abs(dry).max() * 0.75
    # soft high cut by simple averaging
    k = 9; ker = np.ones(k) / k
    mix = np.stack([np.convolve(mix[:, c], ker, mode="same") for c in range(2)], 1)
    mix = mix[: int(dur * SR)]
    fi, fo = int(1.2 * SR), int(2.5 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.3
    return mix / (np.sqrt(np.mean(mix ** 2)) + 1e-9)


if __name__ == "__main__":
    n = int(sys.argv[1]); vw, vj, out = sys.argv[2], sys.argv[3], sys.argv[4]
    total, end0 = float(sys.argv[5]), float(sys.argv[6])
    voice, sr = sf.read(vw)
    if voice.ndim > 1: voice = voice.mean(1)
    assert sr == SR
    mus = compose(n, total)
    N = len(mus)
    v = np.zeros(N); v[: min(N, len(voice))] = voice[:N]
    # ducking from the voice envelope
    def movavg(x, w):
        c = np.cumsum(np.concatenate([np.zeros(w // 2 + 1), x, np.zeros(w)]))
        return (c[w:w + len(x)] - c[:len(x)]) / w
    envv = np.sqrt(np.maximum(movavg(v ** 2, int(0.05 * SR)), 0))
    envv = movavg(envv, int(0.35 * SR))
    speaking = np.clip(envv / 0.03, 0, 1)
    t = np.arange(N) / SR
    level = 10 ** (-27 / 20) * (1 - 0.35 * speaking)               # ~ -27 dBFS rms bed, ducked while talking
    level *= 1 + 0.9 * np.clip((t - end0) / 1.0, 0, 1)              # swell under the end card
    mixed = np.stack([v, v], 1) + mus * level[:, None]
    peak = np.abs(mixed).max()
    if peak > 0.98: mixed *= 0.98 / peak
    sf.write(out, mixed.astype(np.float32), SR)
    print("music ok", round(N / SR, 2))
