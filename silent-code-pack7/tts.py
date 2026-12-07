"""Narration: offline Piper TTS, phrase by phrase, with word timings for karaoke captions.

Usage: python3 tts.py <voice.onnx> <out_dir> [video numbers...]
Writes <out_dir>/<slug>/narration.wav and words.json.
"""
import json, re, subprocess, sys, wave
from pathlib import Path

import numpy as np
from piper import PiperVoice, SynthesisConfig

from scripts_text import VIDEOS

SR = 22050
LENGTH_SCALE = {1: 1.2, 2: 0.95, 3: 1.12, 4: 1.22, 5: 1.24}
PAUSE = {".": 0.42, "?": 0.45, "!": 0.42, ":": 0.34, ",": 0.17, ";": 0.25, "—": 0.30}


def tokens(text):
    """Split narration into words; return list of (word, trailing_break) where break is punctuation or ''."""
    out = []
    raw = text.split()
    for i, w in enumerate(raw):
        if w == "—":           # standalone dash: attach a pause to the previous word, show it in captions
            out[-1] = (out[-1][0] + " —", "—")
            continue
        core = w.rstrip("'\"’")
        brk = ""
        if core and core[-1] in ".?!:,;":
            brk = core[-1]
        if w.lower() in ("2",):
            brk = ""
        out.append((w, brk))
    return out


def phrases(text):
    cur, res = [], []
    for w, b in tokens(text):
        cur.append(w)
        if b:
            res.append((cur, b)); cur = []
    if cur:
        res.append((cur, "."))
    return res


def trim(a, thr=0.02):
    env = np.abs(a)
    idx = np.where(env > thr * env.max())[0]
    if len(idx) == 0:
        return a
    s = max(idx[0] - int(0.01 * SR), 0); e = min(idx[-1] + int(0.04 * SR), len(a))
    return a[s:e]


def weight(voice, word):
    w = re.sub(r"[^\w'.]", "", word)
    ph = voice.phonemize(w or "a")
    n = sum(1 for s in ph for p in s if p not in "ˈˌː .,'")
    return max(n, 1) + 1.5


def build(voice, n, out_root):
    v = VIDEOS[n]
    cfg = SynthesisConfig(length_scale=LENGTH_SCALE[n], noise_scale=0.6, noise_w_scale=0.7)
    audio = [np.zeros(int(0.25 * SR), np.float32)]
    t = 0.25
    words = []
    for ws, brk in phrases(v["narration"]):
        speak = " ".join(ws).replace("—", "").replace("2 a.m.", "two A M.")
        chunks = list(voice.synthesize(speak, syn_config=cfg))
        a = trim(np.concatenate([c.audio_float_array for c in chunks]))
        dur = len(a) / SR
        wts = [weight(voice, w) for w in ws]
        tot = sum(wts); acc = 0.0
        for w, wt in zip(ws, wts):
            words.append(dict(w=w, s=round(t + dur * acc / tot, 3), e=round(t + dur * (acc + wt) / tot, 3)))
            acc += wt
        audio.append(a.astype(np.float32))
        p = PAUSE.get(brk, 0.3)
        if ws[0] in ("One:", "Two:", "Three:", "Four:", "Five:"):
            p = 0.3
        audio.append(np.zeros(int(p * SR), np.float32))
        t += dur + p
    a = np.concatenate(audio)
    a = a / np.abs(a).max() * 0.9
    d = out_root / v["slug"]; d.mkdir(parents=True, exist_ok=True)
    raw = d / "narration_raw.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())
    # Deeper, heavier timbre: pitch down ~6% (duration preserved), low-end warmth, a little room.
    f = 0.94
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af",
                    f"asetrate={SR}*{f},aresample=48000,atempo={1/f:.5f},"
                    "equalizer=f=120:t=q:w=1:g=3,equalizer=f=3500:t=q:w=1.5:g=1.5,"
                    "aecho=0.8:0.5:40|75:0.12|0.07,highpass=f=55,loudnorm=I=-16:TP=-1.5",
                    "-ar", "48000", "-ac", "1", str(d / "narration.wav")], check=True)
    (d / "words.json").write_text(json.dumps(words, indent=0, ensure_ascii=False))
    assert " ".join(x["w"] for x in words).replace(" —", " —") == " ".join(v["narration"].split())
    print(n, v["slug"], f"{t:.1f}s", len(words), "words")


if __name__ == "__main__":
    voice = PiperVoice.load(sys.argv[1])
    out = Path(sys.argv[2])
    for n in (map(int, sys.argv[3:]) if len(sys.argv) > 3 else VIDEOS):
        build(voice, n, out)
