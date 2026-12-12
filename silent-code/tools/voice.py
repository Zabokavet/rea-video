"""Narration with word timings (Kokoro, free, CPU).

usage: voice.py VOICE SPEED OUT_PREFIX NARRATION.txt [--story] [--min 55.5] [--max 63.5]
Writes OUT.wav (24 kHz) and OUT.json {words:[{w,s,e,sent,num}], sents, dur}.
Speech stays at SPEED; to reach the minimum length the pauses between sentences
grow instead of the voice slowing down.
"""
import sys, json, re, argparse
import numpy as np, soundfile as sf
from kokoro import KPipeline

ap = argparse.ArgumentParser()
ap.add_argument("voice"); ap.add_argument("speed", type=float); ap.add_argument("out"); ap.add_argument("text")
ap.add_argument("--story", action="store_true")
ap.add_argument("--min", type=float, default=55.5); ap.add_argument("--max", type=float, default=60.0)
a = ap.parse_args()

text = open(a.text).read().strip()
sents = [s.strip() for s in re.findall(r'[^.?!]+[.?!]["”]?', text)]
NUM = "One Two Three Four Five Six Seven Eight Nine".split()
lang = "b" if a.voice.split(",")[0][0] == "b" else "a"
p = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
SR = 24000


def synth(speed):
    out = []
    for s in sents:
        audio, words, off = [], [], 0.0
        for r in p(s, voice=a.voice, speed=speed):
            # merge sub-tokens (do + n't) into whole words; punctuation attaches to the word before
            cur = None
            for tk in r.tokens:
                txt = tk.text
                if not re.search(r"\w", txt):
                    if cur: cur["w"] += txt
                    if tk.whitespace and cur: words.append(cur); cur = None
                    continue
                st = tk.start_ts if tk.start_ts is not None else (cur["e"] - off if cur else 0)
                en = tk.end_ts if tk.end_ts is not None else st + 0.2
                if cur is None:
                    cur = {"w": txt, "s": off + st, "e": off + en}
                else:
                    cur["w"] += txt; cur["e"] = off + en
                if tk.whitespace: words.append(cur); cur = None
            if cur: words.append(cur)
            x = r.audio.numpy(); audio.append(x); off += len(x) / SR
        out.append((np.concatenate(audio), words))
    return out


def layout(parts, gnum, gplain):
    audio = [np.zeros(int(SR * 0.2))]; t = 0.2; words = []
    for i, (x, ws) in enumerate(parts):
        numbered = sents[i].split(",")[0] in NUM
        if i:
            g = gnum if numbered else gplain
            audio.append(np.zeros(int(SR * g))); t += g
        for w in ws:
            words.append({"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3), "sent": i, "num": numbered})
        audio.append(x); t += len(x) / SR
    audio.append(np.zeros(int(SR * 0.3))); t += 0.3
    return np.concatenate(audio), words, t


speed = a.speed
base_n, base_p = (0.55, 0.55) if a.story else (0.42, 0.25)
for _ in range(6):
    parts = synth(speed)
    gn, gp = base_n, base_p
    audio, words, dur = layout(parts, gn, gp)
    # stretch pauses (not the voice) up to a limit to reach the minimum length
    while dur < a.min and (gn < (1.2 if a.story else 0.8) or gp < (1.1 if a.story else 0.55)):
        gn = min(gn + 0.03, 1.2 if a.story else 0.8); gp = min(gp + 0.03, 1.1 if a.story else 0.55)
        audio, words, dur = layout(parts, gn, gp)
    if dur < a.min: speed -= 0.04; continue
    if dur > a.max: speed += 0.04; continue
    break

sf.write(a.out + ".wav", audio, SR)
json.dump({"words": words, "sents": sents, "dur": dur, "speed": speed, "gaps": [gn, gp]}, open(a.out + ".json", "w"), indent=0)
nw = len(text.split())
print(f"dur {dur:.2f}s words {len(words)}/{nw} speed {speed:.2f} gaps {gn:.2f}/{gp:.2f} wpm {nw / (dur / 60):.0f}")
