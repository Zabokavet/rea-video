"""Parse PROMPTS-20-DEC13.md into pack.json and give every video its own narrator voice.

usage: pack.py PROMPTS.md pack.json
"""
import re, json, sys

# (kokoro voice, speed, pitch factor, short label) — chosen from each prompt's voice description
VOICES = {
    1: ("am_onyx", 1.0, 0.95, "deep male, calm authority"),
    2: ("af_heart", 1.0, 1.0, "warm female, gentle"),
    3: ("bm_george", 1.0, 0.93, "elderly male storyteller"),
    4: ("am_puck", 1.0, 1.0, "young energetic male"),
    5: ("af_sarah", 1.0, 0.98, "calm female, serene"),
    6: ("am_michael", 1.0, 0.93, "baritone preacher"),
    7: ("af_bella", 1.0, 0.95, "mature warm female"),
    8: ("bf_isabella", 1.0, 0.95, "elderly female storyteller"),
    9: ("am_liam", 1.0, 1.0, "determined young male"),
    10: ("am_eric", 1.0, 0.98, "calm kind male"),
    11: ("af_nova", 1.0, 1.0, "energetic female"),
    12: ("am_fenrir", 1.0, 0.9, "elderly gravelly male"),
    13: ("af_kore", 1.0, 0.9, "deep female contralto"),
    14: ("bm_lewis", 1.0, 1.0, "warm male tenor"),
    15: ("af_aoede", 1.0, 1.02, "young bright female"),
    16: ("am_echo", 1.0, 0.98, "soft-spoken calm male"),
    17: ("af_alloy", 1.0, 0.97, "gentle peaceful female"),
    18: ("bf_emma", 1.0, 0.96, "mature dramatic female"),
    19: ("bm_daniel", 1.0, 0.97, "authoritative teacher male"),
    20: ("bm_fable", 1.0, 0.88, "rugged elderly male"),
}

t = open(sys.argv[1]).read()
blocks = re.split(r"\n## (\d+) — ", t)[1:]
out = []
for i in range(0, len(blocks), 2):
    n, b = int(blocks[i]), blocks[i + 1]
    head = b.split("\n", 1)[0]
    g = lambda pat: re.search(pat, b, re.S).group(1).strip()
    end = g(r"\*\*End card:\*\* (.+?)\n")
    ref, rest = end.split(" — ", 1)
    verse, closing = re.match(r'"(.+)" / Closing line: (.+)', rest).groups()
    v, sp, pitch, label = VOICES[n]
    narr = g(r'\*\*Narration \(word for word\):\*\*\n"(.+?)"\n')
    out.append({
        "n": n, "name": head.strip(), "hook": g(r"\*\*Hook line:\*\* (.+?)\n"), "narration": narr,
        "words": len(narr.split()), "voice_desc": g(r"\*\*Voice:\*\* (.+?)\n"),
        "scenes": g(r"\*\*Scenes:\*\* (.+?)\n"), "ref": ref.strip(), "verse": verse.strip(), "closing": closing.strip(),
        "post_title": g(r"\*\*Post title:\*\* (.+?)\n"), "voice": v, "speed": sp, "pitch": pitch, "voice_label": label,
    })
json.dump(out, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print(len(out), "videos;", "words:", [o["words"] for o in out])
