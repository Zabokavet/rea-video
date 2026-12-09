"""Soft, calm background music synthesized with numpy (no samples, no copyright)."""
import wave

import numpy as np

SR = 44100

PROGS = [
    [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 7]],   # I  vi IV V
    [[0, 4, 7, 14], [-7, -3, 0, 4], [-3, 0, 4, 7], [-5, -1, 2, 5]],   # I  IV vi V
    [[-3, 0, 4, 7], [-7, -3, 0, 4], [0, 4, 7, 11], [-5, -1, 2, 7]],   # vi IV I V
]
ROOTS = [55, 57, 58, 60, 62]


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def make_music(path, seed, dur=48.0):
    rng = np.random.default_rng(seed)
    root = ROOTS[seed % len(ROOTS)]
    prog = PROGS[seed % len(PROGS)]
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    clen = 4.0
    nch = int(np.ceil(dur / clen))
    for c in range(nch):
        ch = prog[c % len(prog)]
        a = int(c * clen * SR)
        b = min(n, int((c + 1) * clen * SR + 1.5 * SR))
        tt = t[a:b] - c * clen
        env = np.minimum(1, tt / 1.2) * np.exp(-np.maximum(0, tt - clen) * 2.5)
        for m in ch:
            f = mtof(root + m)
            out[a:b] += 0.05 * env * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt + 0.3))
        fb = mtof(root + ch[0] - 12)
        out[a:b] += 0.07 * env * np.sin(2 * np.pi * fb * tt)
        # gentle plucks
        for k in range(8):
            if rng.random() < 0.3:
                continue
            st = c * clen + k * 0.5
            s0 = int(st * SR)
            if s0 >= n:
                break
            m = ch[rng.integers(len(ch))] + 12
            f = mtof(root + m)
            L = min(n - s0, int(2.0 * SR))
            tp = np.arange(L) / SR
            out[s0:s0 + L] += 0.06 * np.exp(-tp * 2.2) * np.minimum(1, tp / 0.01) * (
                np.sin(2 * np.pi * f * tp) + 0.15 * np.sin(6 * np.pi * f * tp))
    # simple echo for space
    for d, g in ((0.23, 0.3), (0.41, 0.2), (0.67, 0.12)):
        k = int(d * SR)
        out[k:] += g * out[:-k].copy()
    fade = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 2.0)
    out *= fade
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.32
    stereo = np.stack([out, np.roll(out, 300)], axis=1)
    data = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
