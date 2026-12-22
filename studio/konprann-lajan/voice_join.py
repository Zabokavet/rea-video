"""Join the chosen OmniVoice takes (audio/takes/NN.wav + takes.json) into narration_raw.wav + timing.json."""
import json,os,numpy as np,soundfile as sf
H=os.path.dirname(os.path.abspath(__file__));SEG=json.load(open(H+'/script_ep01.json'))['segments'];T=json.load(open(H+'/audio/takes/takes.json'))
pos=.35;SR=24000;aud=[np.zeros(int(pos*SR))];segs=[]
for i,(s,t) in enumerate(zip(SEG,T)):
    w,sr=sf.read(f'{H}/audio/takes/{i:02d}.wav');assert sr==SR
    n=240;e=np.sqrt(np.convolve(w**2,np.ones(n)/n,'same'));on=np.where(e>e.max()*.02)[0];a=max(0,on[0]-600);b=min(len(w),on[-1]+2400);w=w[a:b].copy()
    v=w[np.abs(w)>.02];w*=.09/np.sqrt((v**2).mean())*.8;w[:240]*=np.linspace(0,1,240);w[-1200:]*=np.linspace(1,0,1200)
    ws=[[x,p-a/SR,q-a/SR] for x,p,q in t['words']]
    for k in range(len(ws)-1):ws[k][2]=min(max(ws[k][2],ws[k][1]+.05),ws[k+1][1])   # subtitles need ordered, non-empty words
    ws=[[x,round(max(0,p)+pos,3),round(min(len(w)/SR,q)+pos,3)] for x,p,q in ws]
    segs.append(dict(text=s['text'],start=round(pos,3),end=round(pos+len(w)/SR,3),words=ws));print(i,round(pos,2),round(len(w)/SR,2),'peak',round(np.abs(w).max(),2))
    g=np.zeros(int(s['gap']*SR));aud+=[w,g];pos+=(len(w)+len(g))/SR
x=np.concatenate(aud);sf.write(H+'/audio/narration_raw.wav',x/max(1,np.abs(x).max()/.95),SR);json.dump(dict(end=round(pos,3),segments=segs),open(H+'/audio/timing.json','w'),ensure_ascii=False,indent=0);print('end',pos)
