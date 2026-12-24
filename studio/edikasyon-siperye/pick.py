"""Score takes against the script (CTC alignment), keep the best, join per scene. pick.py TAKEDIR OUTDIR [score|join]"""
import json,sys,glob,os,re,subprocess,unicodedata
import numpy as np,soundfile as sf,torch,torchaudio
from torchaudio.functional import forced_align,merge_tokens
D,O,W=sys.argv[1:4];U=json.load(open(D+'/units.json'));PART=sys.argv[4] if len(sys.argv)>4 else '';SC=D+f'/scores{PART}.json';R={}
for f in glob.glob(D+'/scores*.json'):R.update(json.load(open(f)))
rom=lambda w:re.sub(r"[^a-z]",'',unicodedata.normalize('NFD',w.lower()).encode('ascii','ignore').decode())
if W=='score':
    from transformers import Wav2Vec2ForCTC
    from huggingface_hub import hf_hub_download
    N='MahmoudAshraf/mms-300m-1130-forced-aligner';M=Wav2Vec2ForCTC.from_pretrained(N).eval();V=json.load(open(hf_hub_download(N,'vocab.json')))
    for p in sorted(glob.glob(D+'/[0-9]*_*.wav')):
        k=os.path.basename(p)[:-4]
        if k in R or PART and int(k[:2])%3!=int(PART):continue
        i=int(k.split('_')[0]);x,sr=sf.read(p,dtype='float32');y=torchaudio.functional.resample(torch.tensor(x),sr,16000)
        ws=[r for r in map(rom,U[i][1].split()) if r];tk=[V[c] for w in ws for c in w]
        with torch.inference_mode():e=torch.log_softmax(M(((y-y.mean())/(y.std()+1e-7))[None]).logits,-1)
        a,s=forced_align(e,torch.tensor([tk],dtype=torch.int32),blank=0);g=merge_tokens(a[0],s[0].exp());q=0;z=[]
        for w in ws:z.append(sum(t.score for t in g[q:q+len(w)])/len(w));q+=len(w)
        R[k]=dict(mean=float(np.mean(z)),p10=float(np.percentile(z,10)),rate=len(tk)/(len(x)/sr),low=[ws[j] for j in range(len(ws)) if z[j]<.2]);json.dump(R,open(SC,'w'))
    print(len(R),'scored')
med=np.median([r['rate'] for r in R.values()]);best={}
for k,r in R.items():
    i=int(k.split('_')[0]);v=r['mean']+.5*r['p10']-.6*max(0,abs(r['rate']/med-1)-.12)
    if i not in best or v>best[i][0]:best[i]=(v,k)
if W=='score':
    for i in sorted(best):k=best[i][1];r=R[k];print(k,f"{r['mean']:.2f} {r['rate']/med:.2f}",r['low'])
else:
    os.makedirs(O,exist_ok=True);AF="highpass=f=75,afftdn=nr=8:nf=-52,rubberband=pitch=1.035:formant=preserved:pitchq=quality:tempo=1.05,equalizer=f=180:t=q:w=1:g=-3,equalizer=f=350:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.1:g=3,treble=g=2:f=8000,deesser=i=0.25,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=140,loudnorm=I=-16:TP=-1.5:LRA=7"
    sc={};
    for i,(s,t) in enumerate(U):
        x,sr=sf.read(f'{D}/{best[i][1]}.wav');e=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'));on=np.where(e>.006)[0];x=x[max(0,on[0]-960):on[-1]+2400].copy();q=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'))<.006;ed=np.flatnonzero(np.diff(np.r_[0,q,0]));keep=np.ones(len(x),bool)
        for a,b in zip(ed[::2],ed[1::2]):            # cap inner pauses at 0.42 s
            if b-a>.42*sr:keep[a+int(.21*sr):b-int(.21*sr)]=False
        x=x[keep];x*=.09/np.sqrt((x[np.abs(x)>.01]**2).mean());n=240;x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
        sc.setdefault(s,[]).extend([x,np.zeros(int(sr*(.22 if t[-1] in '.?!…' else .02)))])
    for s,p in sc.items():
        sf.write(f'{O}/{s}_raw.wav',np.concatenate(p),sr);subprocess.run(['ffmpeg','-v','error','-y','-i',f'{O}/{s}_raw.wav','-af',AF,'-ar','48000','-b:a','256k',f'{O}/{s}.mp3'],check=True)
    print({s:round(sum(map(len,p))/sr,1) for s,p in sc.items()})
