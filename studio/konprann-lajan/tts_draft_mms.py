"""DRAFT narration (facebook/mms-tts-hat, CC-BY-NC 4.0: not for publication).
usage: tts_draft_mms.py gen WORKER NWORKERS OUTDIR | join OUTDIR"""
import sys, json, re, os, glob
import numpy as np, soundfile as sf
HERE=os.path.dirname(os.path.abspath(__file__))
SEG=json.load(open(HERE+"/script_ep01.json"))["segments"]
SAY={"100":"san","etf":"e te èf"}; RATE=0.93; SR=16000; SEEDS=6
norm=lambda w: re.sub(r"[^\wàèò'-]","",w.lower())
def say(w): return SAY.get(norm(w),norm(w))
def gen(k,n,out):
    import torch; torch.set_num_threads(1)
    from transformers import VitsModel, AutoTokenizer
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    import difflib
    m=VitsModel.from_pretrained("facebook/mms-tts-hat").eval(); tok=AutoTokenizer.from_pretrained("facebook/mms-tts-hat"); V=tok.get_vocab()
    m.speaking_rate=RATE; m.noise_scale=0.5; m.noise_scale_duration=0.6
    asr=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=1)
    cap={}; m.duration_predictor.register_forward_hook(lambda a,b,o: cap.update(d=o))
    for i,s in enumerate(SEG):
        if i%n!=k: continue
        words=s["text"].split(); chars=[];own=[]
        for wi,w in enumerate(words):
            for c in (" " if wi else "")+say(w): chars.append(V[c]); own.append(wi if c!=" " else -1)
        ids=[0]*(2*len(chars)+1); ids[1::2]=chars
        ids=torch.tensor([ids]); best=None
        for seed in range(SEEDS):
            torch.manual_seed(seed*101+7)
            with torch.no_grad(): wav=m(input_ids=ids,attention_mask=torch.ones_like(ids)).waveform[0].numpy()
            d=torch.ceil(torch.exp(cap["d"])/RATE)[0,0].numpy()
            assert abs(d.sum()*256-len(wav))<600,(d.sum()*256,len(wav))
            e=np.concatenate([[0],np.cumsum(d)])*256/SR
            segs,_=asr.transcribe(wav,language="ht",beam_size=2,initial_prompt="Envestisman, aksyon, ETF, enflasyon.")
            hyp=" ".join(x.text for x in segs)
            f=lambda x:re.sub(r"[^a-zàèò]","",x.lower().replace("100","san").replace("etf","eteèf"))
            sc=difflib.SequenceMatcher(None,f(s["text"]),f(hyp),autojunk=False).ratio()
            if best is None or sc>best[0]:
                ts=[]
                for wi,w in enumerate(words):
                    idx=[2*j+1 for j,o in enumerate(own) if o==wi]; ts.append([w,float(e[idx[0]]),float(e[idx[-1]+1])])
                best=(sc,wav,ts,hyp,seed)
        sf.write(f"{out}/{i:02d}.wav",best[1],SR)
        json.dump(dict(score=best[0],hyp=best[3],seed=best[4],words=best[2]),open(f"{out}/{i:02d}.json","w"),ensure_ascii=False)
def join(out):
    pos=0.35; aud=[np.zeros(int(pos*SR))]; segs=[]
    for i,s in enumerate(SEG):
        w,_=sf.read(f"{out}/{i:02d}.wav"); j=json.load(open(f"{out}/{i:02d}.json"))
        on=np.where(np.abs(w)>0.012)[0]; a=max(0,on[0]-400); b=min(len(w),on[-1]+1200); w=w[a:b].copy()
        w*=0.09/np.sqrt((w**2).mean()); n=200; w[:n]*=np.linspace(0,1,n); w[-n:]*=np.linspace(1,0,n)
        ws=[[x,round(max(0,p-a/SR)+pos,3),round(min(len(w)/SR,q-a/SR)+pos,3)] for x,p,q in j["words"]]
        segs.append(dict(text=s["text"],start=round(pos,3),end=round(pos+len(w)/SR,3),words=ws))
        print(f"{pos:6.2f} {len(w)/SR:5.2f}s score={j['score']:.2f} | {j['hyp']}")
        g=np.zeros(int(s["gap"]*SR)); aud+= [w,g]; pos+=(len(w)+len(g))/SR
    sf.write(HERE+"/audio/narration_raw.wav",np.concatenate(aud),SR)
    json.dump(dict(end=round(pos,3),segments=segs),open(HERE+"/audio/timing.json","w"),ensure_ascii=False,indent=0); print("end",pos)
if sys.argv[1]=="gen": gen(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
else: join(sys.argv[2])
