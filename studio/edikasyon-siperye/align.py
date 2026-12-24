"""Word timing. align.py SCENEDIR OUTDIR : SCENEDIR/s1.mp3..s10.mp3 (one per scene) -> OUTDIR/voice.wav + timing.json (MMS forced alignment)."""
import json,re,sys,os,subprocess,unicodedata
import numpy as np,soundfile as sf,torch,torchaudio
from torchaudio.functional import forced_align,merge_tokens
D,O=sys.argv[1:3];H=os.path.dirname(os.path.abspath(__file__));SEG=json.load(open(H+'/segments.json'));SR=48000;GAP=.75;LEAD=.35
from transformers import Wav2Vec2ForCTC
from huggingface_hub import hf_hub_download
R='MahmoudAshraf/mms-300m-1130-forced-aligner';M=Wav2Vec2ForCTC.from_pretrained(R).eval();DI=json.load(open(hf_hub_download(R,'vocab.json')))
rom=lambda w:re.sub(r"[^a-z]",'',unicodedata.normalize('NFD',w.lower()).encode('ascii','ignore').decode())
out=[];T=[];pos=LEAD;out.append(np.zeros(int(LEAD*SR)))
sc=[];[sc.append(s['scene']) for s in SEG if s['scene'] not in sc]
for k in sc:
    raw=subprocess.run(['ffmpeg','-v','error','-i',f'{D}/{k}.mp3','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    x=np.frombuffer(raw,np.float32).astype(np.float64)
    lv=np.sqrt(np.convolve(x**2,np.ones(960)/960,'same'));on=np.where(lv>.008)[0];a=max(0,on[0]-int(.06*SR));b=min(len(x),on[-1]+int(.2*SR));x=x[a:b]
    f=int(.02*SR);x[:f]*=np.linspace(0,1,f);x[-f:]*=np.linspace(1,0,f)
    disp=[];spoken=[]                       # displayed word -> its spoken words
    for i,s in enumerate(SEG):
        if s['scene']!=k:continue
        for m in re.finditer(r'\{([^|]*)\|([^}]*)\}(\S*)|(\S+)',s['raw']):
            w,sp=(m[1]+m[3],m[2]) if m[1] is not None else (m[4],m[4])
            t=[r for r in map(rom,re.split(r"[\s\-]+",sp)) if r]
            if not t:
                if disp and disp[-1][0]==i:disp[-1][1]+=w
                continue
            disp.append([i,w,len(spoken),len(spoken)+len(t)]);spoken+=t
    y=torchaudio.functional.resample(torch.tensor(x,dtype=torch.float32)[None],SR,16000)
    with torch.inference_mode():em=M((y-y.mean())/(y.std()+1e-7)).logits
    tk=[DI[c] for w in spoken for c in w];al,sco=forced_align(torch.log_softmax(em,-1),torch.tensor([tk],dtype=torch.int32),blank=0);sp=merge_tokens(al[0],sco[0].exp())
    r=y.shape[1]/em.shape[1]/16000;W=[];q=0
    for w in spoken:g=sp[q:q+len(w)];q+=len(w);W.append((g[0].start*r,g[-1].end*r,sum(u.score*(u.end-u.start) for u in g)/sum(u.end-u.start for u in g)))
    for i,w,p,z in disp:
        while len(T)<=i:T.append(dict(w=[]))
        T[i]['w'].append([w,round(pos+W[p][0],3),round(pos+W[z-1][1],3)])
    s_=np.array([u[2] for u in W]);print(k,f'{len(x)/SR:.1f}s words {len(W)} mean score {s_.mean():.2f} low(<.25):',[spoken[j] for j in np.where(s_<.25)[0]][:12],flush=True)
    out+=[x,np.zeros(int(GAP*SR))];pos+=len(x)/SR+GAP
for t in T:t['s'],t['e']=t['w'][0][1],t['w'][-1][2]
sf.write(O+'/voice.wav',np.concatenate(out),SR,subtype='PCM_24');json.dump(T,open(O+'/timing.json','w'),ensure_ascii=False);print('total',round(pos,1),'segments',len(T))
