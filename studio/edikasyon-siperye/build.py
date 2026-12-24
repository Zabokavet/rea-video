"""Build the video. build.py WORKDIR MEDIADIR OUT.mp4 [--to SEG] [--voice voice.wav --timing timing.json]
Without a voice the timing is estimated from word count (silent preview)."""
import json,sys,os,re,subprocess,argparse,hashlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np,soundfile as sf
import plan,sound
H=os.path.dirname(os.path.abspath(__file__));a=argparse.ArgumentParser()
for x in('work','media','out'):a.add_argument(x)
a.add_argument('--to',type=int,default=66);a.add_argument('--voice');a.add_argument('--timing');a.add_argument('--crf',default='20');a.add_argument('--bed',help='only write the music+effects track (no voice) to this wav');A=a.parse_args()
SEG=json.load(open(H+'/segments.json'));PH=json.load(open(A.media+'/photos.json'));W=A.work;os.makedirs(W,exist_ok=True);FPS=30
sh=lambda *c:subprocess.run(c,check=True)
# ---- timing: list of {s,e,w:[[word,start,end],...]}
if A.timing:TM=json.load(open(A.timing))
else:
    t=.3;TM=[]
    for i,s in enumerate(SEG):
        ws=[];s0=t
        for w,m in [(x[0] or x[2],x[1]) for x in re.findall(r'\{([^|]*)\|([^}]*)\}|(\S+)',s['raw'])]:
            if not re.search(r'\w',w) and ws:ws[-1][0]+=w;continue
            d=.13+.05*len(m or w);ws.append([w,t,t+d]);t+=d+(.22 if re.search(r'[,:;.?!…]$',w) else 0)
        TM.append(dict(s=s0,e=t,w=ws));t+=.3+(.5 if i+1<len(SEG) and SEG[i+1]['scene']!=s['scene'] else 0)
TM=TM[:A.to+1];END=TM[-1]['e']+(3.2 if A.to==66 else 1);NF=round(END*FPS)
norm=lambda w:re.sub(r'[^\wàèòéÀÈÒ]','',w).lower()
def find(q,i0,i1,after=-1):
    hit=[s for i in range(i0,min(i1,A.to)+1) for w,s,e in TM[i]['w'] if norm(w)==norm(q)]
    if hit:return next((s for s in hit if s>after),hit[-1])
    raise SystemExit(f'cue {q!r} not found in {i0}-{i1}')
# ---- shots
SH=[];LAB=[]
for k,(i0,i1,vs) in enumerate(plan.PLAN):
    if i0>A.to:break
    t0=0 if i0==0 else (TM[i0-1]['e']+TM[i0]['s'])/2;t1=END if i1>=A.to else (TM[i1]['e']+TM[i1+1]['s'])/2
    ws=np.cumsum([0]+[v[2].get('w',1) for v in vs]);b=[t0+(t1-t0)*x/ws[-1] for x in ws]
    for j,v in enumerate(vs):
        if j and v[2].get('tag'):b[j]=find(v[2]['tag'][0][0],i0,i1)-.12
    for j in range(1,len(vs)):b[j]=min(max(b[j],b[j-1]+1.3),t1-1.3*(len(vs)-j))
    for j,(kd,n,o) in enumerate(vs):
        c=[];q=b[j]-.05 if j else -1
        for x in o.get('cue',[]):q=find(x,i0,i1,q);c.append(round(max(q-b[j],.15),3))
        f0,f1=round(b[j]*FPS),round(b[j+1]*FPS);SH.append(dict(kd=kd,n=n,o=o,f0=f0,nf=f1-f0,cue=c,first=j==0 and (i0==0 or SEG[i0]['scene']!=SEG[i0-1]['scene'])))
        for w,l in o.get('tag',[]):LAB.append((max(find(w,i0,i1),b[j]),b[j+1],'Tag',l))
        if 'title' in o:LAB.append((b[j],b[j+1],'Title',o['title']))
        if kd=='p':LAB.append((b[j],b[j+1],'Cap',o['cap']+r'\N{\fs32\alpha&H30&}Foto: '+f"{PH[n]['by']} / {PH[n]['lic']}"))
        if kd=='v':LAB.append((b[j],b[j+1],'Cap',o.get('cap') or r'{\fs32\alpha&H40&}Imaj ilistrasyon'))
assert sum(s['nf'] for s in SH)==NF,(sum(s['nf'] for s in SH),NF)
if A.bed:
    N=int(END*48000);fx=np.zeros((2,N))
    for s in SH:
        t=s['f0']/FPS
        if s['first'] and t>1:sound.add(fx,t-.35,sound.whoosh(),.16)
        if s['kd']=='g':
            for j,c in enumerate(s['cue']):sound.add(fx,t+max(c,0),sound.hit() if j==0 and s['n'] in('stat_ht','stat_dr','compare','not199') else sound.tick(),.22 if j==0 else .16)
    sf.write(A.bed,np.tanh((sound.music(END)*.05+fx).T),48000);sys.exit()
# ---- render shots (cached by content)
gr=W+'/grad.png'
if not os.path.exists(gr):
    from PIL import Image
    y=np.arange(1920)[:,None];al=np.clip((y-1050)/750,0,1)**1.1*200+np.clip((330-y)/330,0,1)*120;im=np.zeros((1920,1080,4),np.uint8);im[...,3]=al;im[...,2]=14;Image.fromarray(im).save(gr)
ENC=['-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-r','30','-threads','2','-an'];SV=hashlib.md5(open(H+'/gfx.html','rb').read()).hexdigest()
G=[]
for i,s in enumerate(SH):
    s['p']=f"{W}/{s['kd']}_{s['n']}_"+hashlib.md5(json.dumps([s['n'],s['nf'],s['cue'],s['o'].get('at'),s['first'],SV if s['kd']=='g' else 1]).encode()).hexdigest()[:10]+'.mp4'
    if s['kd']=='g' and not os.path.exists(s['p']):G.append(dict(name=s['n'],frames=s['nf'],cues=s['cue'],out=s['p']))
def shot(s):
    if s['kd']=='g' or os.path.exists(s['p']):return
    d=s['nf']/FPS;fade=',fade=in:0:8' if s['first'] else '';tmp=s['p']+'.tmp.mp4'
    if s['kd']=='v':
        src=f"{A.media}/v/{s['n']}.mp4";L=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src]));at=min(s['o'].get('at',.4),max(0,L-d-.2));sp=max(1,(d+.1)/(L-at-.1))
        sh('ffmpeg','-v','error','-y','-ss',f'{at:.2f}','-i',src,'-i',gr,'-filter_complex',f"[0:v]setpts={sp:.4f}*(PTS-STARTPTS),fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=bicubic,crop=1080:1920,setsar=1,eq=contrast=1.06:saturation=.92:brightness=-.015[v];[v][1:v]overlay=0:0,tpad=stop_mode=clone:stop=30{fade}",'-frames:v',str(s['nf']),*ENC,tmp)
    else:
        n=s['nf'];rev=int(hashlib.md5(s['n'].encode()).hexdigest(),16)%2;pan=f"on/{n}" if rev else f"(1-on/{n})"
        sh('ffmpeg','-v','error','-y','-i',f"{A.media}/p/{s['n']}.jpg",'-i',gr,'-filter_complex',f"[0:v]scale='if(gt(iw/ih,0.5625),-2,2160)':'if(gt(iw/ih,0.5625),3840,-2)':flags=lanczos,crop='min(iw,2160*1.3)':'min(ih,3840)',loop={n}:1:0,crop=2160:3840:x='(iw-2160)*({pan.replace('on','n')})':y=0,scale=1080:1920,setsar=1,eq=contrast=1.05:saturation=.95[v];[v][1:v]overlay=0:0{fade}",'-frames:v',str(n),*ENC,tmp)
    os.rename(tmp,s['p'])
with ThreadPoolExecutor(3) as ex:
    fs=[ex.submit(shot,s) for s in {s['p']:s for s in SH}.values()]
    if G:
        json.dump(G,open(W+'/g.json','w'));sh('node',H+'/gfx.js',W+'/g.json')
    for q in fs:q.result()
open(W+'/list.txt','w').write(''.join(f"file '{s['p']}'\n" for s in SH))
# ---- subtitles: big, word-timed, key words in yellow
KEY=set(map(norm,'199 200 57 23 10 158 8 14 43 2024 IQ Ayiti Dominikèn enstitisyon inivèsite edikasyon diplòm fòmasyon kalite kantite laboratwa ekipman estaj travay konpetans inovasyon konesans richès devlopman refòme opinyon metòd konfyans rechèch finansman estabilite koneksyon agiman done respè entèlijans kouraj enjenyè'.split()))
ts=lambda t:f'{int(t//3600)}:{int(t//60%60):02d}:{t%60:05.2f}';sr=lambda t:f'{int(t//3600):02d}:{int(t//60%60):02d}:{int(t%60):02d},{int(t*1000%1000):03d}'
EV=[];SRT=[]
for x in TM:
    ch=[[]]
    for w in x['w']:
        if ch[-1] and (len(ch[-1])>=6 or sum(len(q[0])+1 for q in ch[-1])+len(w[0])>27 or re.search(r'[.,:;?!…]$',ch[-1][-1][0]) and len(ch[-1])>=3):ch.append([])
        ch[-1].append(w)
    if len(ch)>1 and len(ch[-1])==1 and len(ch[-2])<=6:z=ch.pop();ch[-1]+=z
    for j,c in enumerate(ch):
        e=ch[j+1][0][1] if j+1<len(ch) else x['e']+.2
        EV.append((c[0][1]-.05,e-.05,'Sub',r'{\fad(70,0)}'+' '.join((r'{\c&H2ECBFF&}'+w[0]+r'{\c&HFFFFFF&}') if norm(w[0]) in KEY else w[0] for w in c)));SRT.append((c[0][1],e,' '.join(w[0] for w in c)))
for s,e,st,x in LAB:EV.append((s,e,st,(r'{\fad(180,120)}' if st!='Cap' else r'{\fad(200,0)}')+x))
ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Sub,Barlow Condensed ExtraBold,128,&H00FFFFFF,&H00FFFFFF,&H00100804,&H80000000,0,0,0,0,100,100,0,0,1,7,3,2,60,60,350,1
Style: Tag,Barlow Condensed ExtraBold,92,&H00FFFFFF,&H00FFFFFF,&H003B3BE2,&H003B3BE2,0,0,0,0,100,100,1,0,3,16,0,8,70,70,1050,1
Style: Title,Barlow Condensed ExtraBold,118,&H00FFFFFF,&H00FFFFFF,&H00100804,&H80000000,0,0,0,0,100,100,0,0,1,7,3,8,80,80,270,1
Style: Cap,Barlow SemiBold,44,&H00FFFFFF,&H00FFFFFF,&H00100804,&H80000000,0,0,0,0,100,100,0,0,1,3,1,7,60,60,130,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
'''+''.join(f'Dialogue: 0,{ts(max(0,s))},{ts(e)},{st},,0,0,0,,{x}\n' for s,e,st,x in EV)
open(W+'/subs.ass','w').write(ass);open(os.path.splitext(A.out)[0]+'.srt','w').write(''.join(f'{i+1}\n{sr(s)} --> {sr(e)}\n{x}\n\n' for i,(s,e,x) in enumerate(SRT)))
# ---- sound
SR=48000;N=int(END*SR);mu=sound.music(END);fx=np.zeros((2,N));mus=.05 if A.voice else .16
for s in SH:
    t=s['f0']/FPS
    if s['first'] and t>1:sound.add(fx,t-.35,sound.whoosh(),.16)
    if s['kd']=='g':
        for j,c in enumerate(s['cue']):sound.add(fx,t+max(c,0),sound.hit() if j==0 and s['n'] in('stat_ht','stat_dr','compare','not199') else sound.tick(),.22 if j==0 else .16)
mix=mu*mus+fx
if A.voice:
    v,vr=sf.read(A.voice);v=v if v.ndim==1 else v.mean(1)
    if vr!=SR:
        from scipy.signal import resample_poly;v=resample_poly(v,SR,vr)
    v=np.pad(v,(0,max(0,N-len(v))))[:N];v=v/np.sqrt((v[np.abs(v)>.01]**2).mean())*.12;en=np.convolve(np.abs(v)[::480],np.ones(40)/40,'same');g=np.interp(np.arange(N),np.arange(len(en))*480,1-.45*np.clip(en/.04,0,1));mix=mix*g+v
sf.write(W+'/mix.wav',np.tanh(mix.T*1.05),SR)
sh('ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',W+'/list.txt','-i',W+'/mix.wav','-vf',f"ass={W}/subs.ass:fontsdir={H}/fonts",'-af',f"loudnorm=I={-14 if A.voice else -22}:TP=-1.5",'-c:v','libx264','-preset','veryfast','-crf',A.crf,'-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-t',f'{END:.3f}',A.out)
print('done',round(END,1),'s',len(SH),'shots')
