"""Parse the 20-video pack into pack.json and attach a voice choice for each video."""
import re, json, sys
src = sys.argv[1]
t = open(src).read()
parts = re.split(r"=+ VIDEO (\d+) — (.+?) =+", t)[1:]
# (kokoro voice, speed, pitch factor) — a different voice for every video
VOICES = {
 1: ("am_onyx", 0.97, 0.94),   2: ("af_nicole", 0.97, 0.98), 3: ("am_liam", 1.0, 1.0),
 4: ("bm_george", 0.92, 0.92), 5: ("af_sarah", 0.97, 0.98),  6: ("bm_lewis", 0.97, 0.97),
 7: ("am_michael", 0.95, 1.0), 8: ("bm_daniel", 0.92, 0.95), 9: ("af_bella", 0.97, 0.94),
 10: ("af_nova", 1.0, 1.0),    11: ("am_eric", 0.95, 0.97),  12: ("am_fenrir", 0.92, 0.93),
 13: ("am_adam", 0.97, 0.97),  14: ("af_aoede", 0.95, 0.96), 15: ("am_puck", 1.0, 0.95),
 16: ("bf_emma", 0.95, 0.95),  17: ("bm_fable", 0.97, 0.96), 18: ("af_jessica", 1.0, 1.0),
 19: ("am_echo", 0.97, 0.98),  20: ("am_eric,am_fenrir", 0.95, 0.90),
}
out = []
for i in range(0, len(parts), 3):
    n, title, b = int(parts[i]), parts[i + 1].strip(), parts[i + 2]
    g = lambda pat: re.search(pat, b, re.S).group(1).strip()
    v, sp, pitch = VOICES[n]
    out.append({"n": n, "title": title, "hook": g(r"HOOK TEXT[^:]*: (.+?)\n"), "end": g(r"END CARD TEXT[^:]*: (.+?)\n"),
                "narration": g(r'speak exactly this:\n"(.+?)"'), "voice": v, "speed": sp, "pitch": pitch,
                "story": "story, no count" in b, "voice_desc": g(r"VOICE: (.+?)\n"), "skin": g(r"VISUAL SKIN: (.+?)\n")})
json.dump(out, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print(len(out), "videos")
