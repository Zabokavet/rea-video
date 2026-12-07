"""Narration: offline Piper TTS, phrase by phrase, with word timings for karaoke captions.

Usage: python3 tts.py <voice.onnx> <out_dir> [video numbers...]
Writes <out_dir>/<slug>/narration.wav and words.json.
"""
import json, os, re, subprocess, sys, wave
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


ASR = None


def asr_score(a, words):
    import difflib
    from verify import norm
    x = np.interp(np.arange(0, len(a), SR / 16000), np.arange(len(a)), a).astype(np.float32)
    segs, _ = ASR.transcribe(x / (np.abs(x).max() + 1e-9) * 0.8, language="en", beam_size=5)
    ref, hyp = [w for w in norm(" ".join(words)) if w], [w for w in norm(" ".join(q.text for q in segs)) if w]
    sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    global LAST_HEARD
    LAST_HEARD = " ".join(hyp)
    return sum(b.size for b in sm.get_matching_blocks()) / max(len(ref), len(hyp))


def chunks_of(text):
    """Group phrases into sentences; a sentence of <= 2 words is merged with its neighbour (the voice garbles
    one-word inputs)."""
    sents, cur = [], []
    for ws, brk in phrases(text):
        cur.append((ws, brk))
        if brk in ".?!":
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    out = []
    pending = []
    for sn in sents:
        nw = sum(len(ws) for ws, _ in sn)
        if nw <= 2:
            pending += sn; continue
        out.append(pending + sn); pending = []
    if pending:
        out[-1] += pending
    return out


def gaps(a, min_len=0.06):
    hop = int(0.01 * SR)
    e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
    sil = e < 0.04 * e.max()
    res, st = [], None
    for i, q in enumerate(sil):
        if q and st is None:
            st = i
        if not q and st is not None:
            if (i - st) * 0.01 >= min_len:
                res.append((st * 0.01, i * 0.01))
            st = None
    return res


def align_breaks(expected, cands, miss=0.6):
    """Monotonic assignment of break times to silence gaps (DP); unassigned breaks keep the expected time."""
    k, g = len(expected), len(cands)
    INF = 1e9
    D = np.full((k + 1, g + 1), INF); D[0, :] = 0
    B = {}
    for i in range(1, k + 1):
        for j in range(0, g + 1):
            best = (D[i - 1, j] + miss, ("skip", j))
            if j > 0:
                c = (cands[j - 1][0] + cands[j - 1][1]) / 2
                cost = D[i - 1, j - 1] + abs(c - expected[i - 1]) - 0.15 * min(cands[j - 1][1] - cands[j - 1][0], 0.5)
                if cost < best[0]:
                    best = (cost, ("gap", j - 1))
                if D[i, j - 1] < best[0]:
                    best = (D[i, j - 1], ("carry", j - 1))
            D[i, j] = best[0]; B[(i, j)] = best[1]
    res = [None] * k; i, j = k, g
    while i > 0:
        kind, jj = B[(i, j)]
        if kind == "carry":
            j = jj; continue
        if kind == "gap":
            res[i - 1] = cands[jj]; j = jj
        else:
            res[i - 1] = (expected[i - 1], expected[i - 1])
        i -= 1
    return res


def build(voice, n, out_root):
    v = VIDEOS[n]
    cfg = SynthesisConfig(length_scale=LENGTH_SCALE[n], noise_scale=0.6, noise_w_scale=0.7)
    audio = [np.zeros(int(0.25 * SR), np.float32)]
    t = 0.25
    words = []
    for ch in chunks_of(v["narration"]):
        allw = [w for ws, _ in ch for w in ws]
        speak = " ".join(allw).replace(" \u2014", ",")
        # prosody-only tweak (same words): this voice mumbles "Happy now?" after "Sorry." but not after "Sorry!"
        speak = speak.replace("'Sorry. Happy now?'", "Sorry! Happy now?")
        # phonemize, and glue very short sentences onto the next one (inputs of 1-2 words come out garbled)
        phs = [p_ for p_ in voice.phonemize(speak) if p_]
        merged = []
        for p_ in phs:
            if merged and sum(1 for x in merged[-1] if x == " ") < 3:
                merged[-1] = merged[-1] + [" "] + p_
            else:
                merged.append(list(p_))
        if len(merged) > 1 and sum(1 for x in merged[-1] if x == " ") < 3:
            last = merged.pop(); merged[-1] += [" "] + last
        def take():
            parts = []
            for p_ in merged:
                au = voice.phoneme_ids_to_audio(voice.phonemes_to_ids(p_), cfg)
                au = au[0] if isinstance(au, tuple) else au
                au = np.asarray(au, np.float32).reshape(-1); parts.append(trim(au / (np.abs(au).max() + 1e-9)))
            return parts
        parts, best = None, -1
        for attempt in range(14):        # keep the take whose transcript matches the script best
            cand = take()
            if ASR is None:
                parts = cand; break
            sc = asr_score(np.concatenate(cand), allw)
            if sc > best:
                parts, best = cand, sc
            if sc >= 0.999 or (attempt >= 4 and best >= 0.9):
                break
        if ASR is not None:
            if best < 0.999:
                print(f"  take score {best:.2f}: {speak[:60]}  (last heard: {LAST_HEARD})")
        sil = np.zeros(int(PAUSE["."] * SR), np.float32)
        a = np.concatenate([x for p_ in parts for x in (p_, sil)][:-1]).astype(np.float32)
        dur = len(a) / SR
        nph = sum(weight(voice, w) - 1.5 for w in allw)
        if dur > nph * 0.16 * LENGTH_SCALE[n] + 0.5 * len(parts):
            print(f"  WARNING runaway audio? {dur:.2f}s for: {speak}")
        # expected break positions (proportional), then snap to real pauses
        wts = [[weight(voice, w) for w in ws] for ws, _ in ch]
        tot = sum(map(sum, wts)) + 4 * (len(ch) - 1)
        acc, expected = 0.0, []
        for k in range(len(ch) - 1):
            acc += sum(wts[k]) + 2; expected.append(dur * acc / tot); acc += 2
        br = align_breaks(expected, gaps(a))
        bounds = [0.0] + [x for g_ in br for x in g_] + [dur]
        for k, (ws, _) in enumerate(ch):
            s0, s1 = bounds[2 * k], bounds[2 * k + 1]
            wk = wts[k]; tk = sum(wk); acc = 0.0
            for w, wt in zip(ws, wk):
                words.append(dict(w=w, s=round(t + s0 + (s1 - s0) * acc / tk, 3), e=round(t + s0 + (s1 - s0) * (acc + wt) / tk, 3)))
                acc += wt
        audio.append(a)
        p = PAUSE.get(ch[-1][1], 0.3)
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
    if os.environ.get("WHISPER_DIR"):
        from faster_whisper import WhisperModel
        ASR = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=os.environ["WHISPER_DIR"])
    out = Path(sys.argv[2])
    for n in (map(int, sys.argv[3:]) if len(sys.argv) > 3 else VIDEOS):
        build(voice, n, out)
