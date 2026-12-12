import sys, json, re, soundfile as sf, numpy as np
from kokoro import KPipeline
voice, speed, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
text = open(sys.argv[4]).read().strip()
sents = re.findall(r'[^.?!]+[.?!]', text)
NUM = "One Two Three Four Five Six Seven Eight Nine".split()
p = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
SR=24000; audio=[]; words=[]; t=0.25; audio.append(np.zeros(int(SR*0.25)))
for i,s in enumerate(sents):
    s=s.strip()
    numbered = s.split(',')[0] in NUM
    if i>0:
        gap = 0.55 if numbered else 0.3
        audio.append(np.zeros(int(SR*gap))); t+=gap
    for r in p(s, voice=voice, speed=speed):
        a=r.audio.numpy()
        for tk in r.tokens:
            if re.search(r'\w', tk.text) and tk.start_ts is not None:
                words.append({"w":tk.text,"s":round(t+tk.start_ts,3),"e":round(t+tk.end_ts,3),"sent":i,"num":numbered})
        audio.append(a); t+=len(a)/SR
audio.append(np.zeros(int(SR*0.3)))
sf.write(out+".wav", np.concatenate(audio), SR)
json.dump({"words":words,"sents":sents,"dur":t+0.3}, open(out+".json","w"), indent=0)
print("dur", round(t+0.3,2), "words", len(words), "wpm", round(len(words)/(t/60)))
