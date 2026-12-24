"""Narration with Fatiman-TTS-v2 (jsbeaudry, CC-BY-4.0; pip install pocket-tts==3.3.0 tokenizers==0.22.1). Free, CPU.
narrate.py OUTDIR VOICE TAKES PART NPARTS  -> OUTDIR/<unit>_<take>.wav + units.json. Units are whole sentences."""
import json,os,re,sys,time
H=os.path.dirname(os.path.abspath(__file__));SAY={'katrevendisnèf':'katrevendiznèf','senkantwit':'senkantuit'}   # spelling the model was trained on
def units():
    U=[];buf=None
    for i,s in enumerate(json.load(open(H+'/segments.json'))):
        if buf and buf[0]!=s['scene']:U.append(buf);buf=None
        buf=[s['scene'],(buf[1]+' '+s['say']) if buf else s['say']]
        if re.search(r'[.?!…]$',buf[1]) and len(buf[1])>=45 or len(buf[1])>190:U.append(buf);buf=None
    if buf:U.append(buf)
    out=[]
    for sc,t in U:                                 # split very long units between sentences
        p=re.split(r'(?<=[.?!…]) ',t);cur=''
        for q in p:
            if cur and len(cur)+len(q)>170 and len(cur)>=45:out.append([sc,cur]);cur=q
            else:cur=(cur+' '+q).strip()
        if len(cur)<30 and out and out[-1][0]==sc:out[-1][1]+=' '+cur
        else:out.append([sc,cur])
    return out
if __name__=='__main__':
    O,V,N,P,K=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6]);os.makedirs(O,exist_ok=True)
    import numpy as np,soundfile as sf,torch
    from huggingface_hub import snapshot_download
    from pocket_tts import TTSModel
    torch.set_num_threads(1);f=snapshot_download("jsbeaudry/Fatiman-TTS-v2",allow_patterns=['*.json','*.yaml','model.safetensors','voices/man*']);c=f'{O}/cfg{P}.yaml';open(c,'w').write(open(f+'/config.template.yaml').read().replace('@MODEL_DIR@',f))
    m=TTSModel.load_model(config=c);st=m.get_state_for_audio_prompt(f'{f}/voices/{V}.safetensors');U=units();json.dump(U,open(f'{O}/units.json','w'),ensure_ascii=False)
    for k in range(N):
        for i in range(P,len(U),K):
            w=f'{O}/{i:02d}_{k}.wav'
            if os.path.exists(w):continue
            t=U[i][1]
            for a,b in SAY.items():t=t.replace(a,b)
            torch.manual_seed(k*17+i);x=np.concatenate([z.detach().cpu().numpy().reshape(-1) for z in m.generate_audio_stream(st,t)]);sf.write(w,x,m.sample_rate);print(w,round(len(x)/m.sample_rate,1),flush=True)
