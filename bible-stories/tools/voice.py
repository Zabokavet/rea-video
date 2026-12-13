"""Narration with word timings (Kokoro, free, CPU) at a natural ~135 wpm.

usage: voice.py VOICE SPEED OUT_PREFIX HOOK.txt NARRATION.txt [--wpm 135]
The hook line is spoken first (it is on screen while it is said), then the
narration word for word. Writes OUT.wav (24 kHz) and OUT.json
{words:[{w,s,e,sent}], sents, hook_sents, dur, speed}.
"""
import json, re, argparse
import numpy as np, soundfile as sf
from kokoro import KPipeline

ap = argparse.ArgumentParser()
ap.add_argument("voice"); ap.add_argument("speed", type=float); ap.add_argument("out")
ap.add_argument("hook"); ap.add_argument("text"); ap.add_argument("--wpm", type=float, default=135)
a = ap.parse_args()

hook = open(a.hook).read().strip(); text = open(a.text).read().strip()
split = lambda s: [x.strip() for x in re.findall(r'[^.?!]+[.?!]+["”’]?(?=\s|$)', s)]
hs, ns = split(hook), split(text)
assert " ".join(ns).split() == text.split(), "sentence split lost words"
sents = hs + ns
lang = "b" if a.voice.split(",")[0][0] == "b" else "a"
p = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
SR = 24000
GAP, HOOK_GAP, HEAD, TAIL = 0.34, 0.55, 0.15, 0.2


def synth(s, speed):
    audio, words, off = [], [], 0.0
    for r in p(s, voice=a.voice, speed=speed):
        cur = None
        for tk in r.tokens:
            txt = tk.text
            if not re.search(r"\w", txt):
                if cur: cur["w"] += txt
                elif words and txt.strip(): words[-1]["w"] += txt
                if tk.whitespace and cur: words.append(cur); cur = None
                continue
            st = tk.start_ts if tk.start_ts is not None else (cur["e"] - off if cur else 0)
            en = tk.end_ts if tk.end_ts is not None else st + 0.2
            if cur is None: cur = {"w": txt, "s": off + st, "e": off + en}
            else: cur["w"] += txt; cur["e"] = off + en
            if tk.whitespace: words.append(cur); cur = None
        if cur: words.append(cur)
        x = r.audio.numpy(); audio.append(x); off += len(x) / SR
    return np.concatenate(audio), words


def build(speed):
    audio = [np.zeros(int(SR * HEAD))]; t = HEAD; words = []; nstart = None
    for i, s in enumerate(sents):
        if i:
            g = HOOK_GAP if i == len(hs) else GAP
            audio.append(np.zeros(int(SR * g))); t += g
        if i == len(hs): nstart = t
        x, ws = synth(s, speed)
        for w in ws: words.append({"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3), "sent": i})
        audio.append(x); t += len(x) / SR
    nend = t
    audio.append(np.zeros(int(SR * TAIL))); t += TAIL
    return np.concatenate(audio), words, t, nstart, nend


speed = a.speed
nw = len(text.split())
for it in range(4):
    audio, words, dur, ns0, ns1 = build(speed)
    wpm = nw / ((ns1 - ns0) / 60)
    if abs(wpm - a.wpm) <= 3 or it == 3: break
    speed = round(speed * a.wpm / wpm, 3)

sf.write(a.out + ".wav", audio, SR)
json.dump({"words": words, "sents": sents, "hook_sents": len(hs), "dur": dur, "speed": speed,
           "narr_start": ns0, "narr_end": ns1}, open(a.out + ".json", "w"), indent=0)
print(f"dur {dur:.2f}s narration {ns1 - ns0:.1f}s words {len(words)}/{nw + len(hook.split())} speed {speed:.3f} wpm {wpm:.0f}")
