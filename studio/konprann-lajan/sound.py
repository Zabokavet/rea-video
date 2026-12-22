"""Original score + synthesized SFX + mix. usage: sound.py  (reads audio/narration_raw.wav, audio/cues.json)"""
import json,os,subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly,fftconvolve
H=os.path.dirname(os.path.abspath(__file__))+'/audio/';SR=48000;J=json.load(open(H+'cues.json'));D=J['dur'];N=int(D*SR);r=np.random.default_rng(4)
bp=lambda x,a,b:sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
lp=lambda x,f:sosfilt(butter(2,f,fs=SR,output='sos'),x); hp=lambda x,f:sosfilt(butter(2,f,'high',fs=SR,output='sos'),x)
T=lambda d:np.arange(int(d*SR))/SR
def add(b,t,x,g=1,p=0):
    i=int(t*SR); 
    if i<0: x=x[-i:];i=0
    x=x[:max(0,b.shape[1]-i)]; b[0,i:i+len(x)]+=x*g*np.sqrt((1-p)/2)*1.41; b[1,i:i+len(x)]+=x*g*np.sqrt((1+p)/2)*1.41
def sweep(f0,f1,d): t=T(d);f=f0*(f1/f0)**(t/d);return np.sin(2*np.pi*np.cumsum(f)/SR)
def whoosh(d=.55):
    t=T(d);n=r.normal(size=len(t));o=np.zeros_like(t)
    for f,c in[(500,.25),(1300,.5),(3200,.72)]:o+=bp(n,f*.7,f*1.4)*np.exp(-((t/d-c)/.2)**2)
    return o*.8
def ding(fs,d=.7,k=6): t=T(d);return sum(np.sin(2*np.pi*f*t)*a*np.exp(-t*k*(1+i*.4)) for i,(f,a) in enumerate(fs))*np.minimum(1,t/.002)
coin=lambda:ding([(2093*q,.35),(2093*1.5*q,.3),(5274*q,.18),(7350*q,.08)],.55,9) if (q:=r.uniform(.96,1.06)) else 0
def impact(): t=T(1.3);return np.sin(2*np.pi*(46*t+22*(1-np.exp(-t*16))/3))*np.exp(-t*3.6)*1.1+lp(r.normal(size=len(t)),900)*np.exp(-t*20)*1.2
def sfx(k):
    if k in('whoosh','whipl'):return whoosh()*.55
    if k=='coin':return coin()*.5
    if k=='coins':
        o=np.zeros(int(1.6*SR))
        for i in range(16): c=coin();s=int(r.uniform(0,1)*SR);o[s:s+len(c)]+=c[:len(o)-s]*r.uniform(.15,.4)
        return o
    if k=='impact':return impact()*.75
    if k=='riser':t=T(.9);return(bp(r.normal(size=len(t)),900,6000)*.5+sweep(200,900,.9)*.25)*(t/.9)**2.2
    if k=='rise':
        o=np.zeros(int(1.2*SR))
        for i,m in enumerate([62,65,69,74,77,81]):c=ding([(440*2**((m-69)/12)*2,.3),(440*2**((m-69)/12)*4,.1)],.5,8);s=int(i*.075*SR);o[s:s+len(c)]+=c
        return o*.7
    if k=='down':t=T(.5);return(sweep(620,190,.5)*.4+np.sign(sweep(620,190,.5))*.05)*np.exp(-t*5)*np.minimum(1,t/.005)
    if k=='low':t=T(1.1);return(sweep(110,48,1.1)*.8)*np.exp(-t*2.6)*np.minimum(1,t/.02)
    if k=='pop':t=T(.13);return sweep(380,980,.13)*np.exp(-t*28)*.6
    if k=='tick':t=T(.05);return bp(r.normal(size=len(t)),2500,6000)*np.exp(-t*120)*1.2
    if k=='ding':return ding([(1175,.3),(1760,.3),(3520,.08)],.9,5)
    if k=='alarm':t=T(.62);return lp(np.sign(np.sin(2*np.pi*np.where((t*6.5).astype(int)%2,660,880)*t)),2600)*.22*np.minimum(1,(.62-t)/.1)
    if k=='glass':
        t=T(1.3);o=hp(r.normal(size=len(t)),3000)*np.exp(-t*14)*.7
        for i in range(34):c=ding([(r.uniform(2500,8500),.2)],.3,18);s=int(r.exponential(.2)*SR);s=min(s,len(o)-len(c));o[s:s+len(c)]+=c
        return o
    if k=='final':
        o=impact();c=sum(ding([(440*2**((m-69)/12),.22),(880*2**((m-69)/12),.12)],3,1.6) for m in(62,69,74,78,81));o=np.pad(o,(0,len(c)-len(o)));return o*.6+c*.5
fx=np.zeros((2,N))
for i,c in enumerate(J['cues']):add(fx,c['t'],sfx(c['k']),c['g'],r.uniform(-.35,.35)*(c['k'] in('coin','pop','tick')))
# --- music: 96 BPM, D minor feel, resolves to D major at the end card
B=60/96;bar=4*B;f=lambda m:440*2**((m-69)/12);mu=np.zeros((2,N));dr=np.zeros((2,N))
prog=[(50,[62,65,69,72]),(46,[62,65,70,74]),(53,[60,65,69,72]),(48,[60,64,67,74])]
sc=J['scenes'];warn=(sc[7][0],sc[9][0]);endt=sc[11][0]
def saw(fr,d,c): t=T(d);return lp(sum(((fr*k*t)%1)*2-1 for k in(1,1.006,.994))/3,c)
nb=int(D/bar)+1
for b in range(nb):
    t0=b*bar;ro,ch=prog[b%4]
    if t0>=endt-.4:break
    e=np.minimum(1,T(bar+.5)/.4)*np.minimum(1,(bar+.5-T(bar+.5))/.5)
    for i,m in enumerate(ch):add(mu,t0,saw(f(m),bar+.5,900)*e,.075,(-1)**i*.5)
    t=T(bar);w=warn[0]-.3<t0<warn[1]
    for q in range(8):
        d=B/2;tt=T(d*.95);add(mu,t0+q*d,(np.sin(2*np.pi*f(ro-12)*tt)+.35*np.sin(4*np.pi*f(ro-12)*tt))*np.exp(-tt*4)*np.minimum(1,tt/.006),.2 if b else .1)
    arp=[0,2,1,3,2,1,3,2]
    if not w:
        for q in range(16):
            m=ch[arp[q%8]]+(12 if q%4 else 0);p=ding([(f(m),.3),(f(m)*2,.12),(f(m)*3,.04)],.45,9);add(mu,t0+q*B/4,p,.13*(1 if q%4==0 else .7),.6*np.sin(q));add(mu,t0+q*B/4+B*.75,p,.045,-.6*np.sin(q))
    if b>=3 and not w:
        for q in range(4):
            t=T(.28);add(dr,t0+q*B,np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*30))/3*3))*np.exp(-t*13),.42)
            t=T(.05);add(dr,t0+(q+.5)*B,hp(r.normal(size=len(t)),7500)*np.exp(-t*80),.09,.3)
            if q%2:t=T(.2);add(dr,t0+q*B,bp(r.normal(size=len(t)),1200,5000)*np.exp(-t*26),.17)
t=T(D-endt);e=np.minimum(1,t/.05)*np.exp(-t*.45)
for i,m in enumerate([38,50,57,62,66,69,74]):add(mu,endt+.3,saw(f(m),D-endt,1300)*e,.09,(-1)**i*.5)
ir=np.exp(-T(1.6)*4)*r.normal(size=(2,int(1.6*SR)));ir/=np.sqrt((ir**2).sum(1,keepdims=True))
rev=lambda x,g:x+g*np.stack([fftconvolve(x[c],ir[c])[:N] for c in(0,1)])
mu=rev(mu,.35)+dr;fx=rev(fx,.16)
# --- voice chain
v,vs=sf.read(H+'narration_raw.wav');v=resample_poly(v,SR//vs*1,1) if SR%vs==0 else resample_poly(v,SR,vs);v=np.pad(v,(0,max(0,N-len(v))))[:N]
v=hp(v,80);v+=.35*hp(v,2800)-.18*bp(v,220,420)
en=np.sqrt(lp(v**2,18).clip(0))+1e-6;v*=np.minimum(1,(.1/en))**.45;v/=np.sqrt((v[np.abs(v)>.01]**2).mean())
sf.write(H+'narration.wav',v*.12,SR)
act=np.clip(lp((np.abs(v)>.12).astype(float),3).clip(0)*2.2,0,1)
vv=np.stack([v,v])*.15;vv=rev(vv,.025)
mu*=1/np.sqrt((mu**2).mean());fx*=1/np.abs(fx).max()
mix=vv+mu*(.052*(1-.62*act))+fx*.42*(1-.42*act)
fo=np.ones(N);n=int(.5*SR);fo[-n:]=np.linspace(1,0,n);mix*=fo
sf.write(H+'premaster.wav',mix.T/ max(1,np.abs(mix).max()),SR)
p=subprocess.run(['ffmpeg','-y','-hide_banner','-i',H+'premaster.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000','-c:a','pcm_s16le',H+'mix.wav'],capture_output=True,text=True)
print(D,'speech/music dB while talking',20*np.log10(np.sqrt((vv[0][act>.8]**2).mean())/np.sqrt(((mu*(.052*(1-.62*act)))[0][act>.8]**2).mean())))
def ts(s):return f"{int(s//3600):02d}:{int(s%3600//60):02d}:{int(s%60):02d},{int(s%1*1000):03d}"
open(H+'subtitles_ht.srt','w').write('\n'.join(f"{i+1}\n{ts(max(0,c['a']))} --> {ts(c['b'])}\n{c['s']}\n" for i,c in enumerate(J['subs'])))
