"""Original quiet documentary bed + sound effects (all synthesized, no samples)."""
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;r=np.random.default_rng(7);T=lambda d:np.arange(int(d*SR))/SR;f=lambda m:440*2**((m-69)/12)
lp=lambda x,c:sosfilt(butter(2,c,fs=SR,output='sos'),x);bp=lambda x,a,b:sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def add(b,t,x,g=1,p=0):
    i=int(max(t,0)*SR);x=x[:max(0,b.shape[1]-i)];b[0,i:i+len(x)]+=x*g*(1-p)**.5;b[1,i:i+len(x)]+=x*g*(1+p)**.5
def whoosh(d=.7):
    t=T(d);n=r.normal(size=len(t));return sum(bp(n,q*.7,q*1.4)*np.exp(-((t/d-c)/.2)**2) for q,c in((450,.3),(1200,.5),(2800,.7)))*.5
def hit():
    t=T(1.6);return np.sin(2*np.pi*(44*t+1.4*(1-np.exp(-t*16))))*np.exp(-t*3.2)+lp(r.normal(size=len(t)),700)*np.exp(-t*22)*.8
def tick():
    t=T(.5);return sum(np.sin(2*np.pi*q*t)*a for q,a in((1175,.3),(1760,.2),(3520,.05)))*np.exp(-t*9)*np.minimum(1,t/.002)
def music(D):
    B=60/76;bar=4*B;L=8*bar;b=np.zeros((2,int((L+6)*SR)))
    pr=[(38,[57,62,65]),(38,[57,62,64]),(34,[58,62,65]),(34,[57,62,65]),(41,[57,60,65]),(36,[55,60,64]),(43,[58,62,67]),(33,[57,61,64])]
    for i,(ro,ch) in enumerate(pr):
        t=T(bar+2.5);e=np.minimum(1,t/1.6)*np.minimum(1,(bar+2.5-t)/2.4)
        for j,m in enumerate(ch):
            x=sum(((f(m)*k*t)%1)*2-1 for k in(1,1.004,.996))/3;add(b,i*bar,lp(x,620)*e,.09,(j-1)*.5)
        add(b,i*bar,np.sin(2*np.pi*f(ro)*t)*e,.16)
        for q in range(8):
            t=T(.9);m=ch[[0,1,2,1,0,2,1,2][q]]+12;add(b,i*bar+q*B/2,np.sin(2*np.pi*f(m)*t)*np.exp(-t*5)*np.minimum(1,t/.006),.05,(-1)**q*.4)
        for q in(0,2):t=T(.4);add(b,i*bar+q*B,np.sin(2*np.pi*(46*t+.8*(1-np.exp(-t*25))))*np.exp(-t*9),.16)
    ir=np.exp(-T(2.2)*2.6)*r.normal(size=(2,int(2.2*SR)));ir/=np.sqrt((ir**2).sum(1,keepdims=True))
    b=b+.45*np.stack([fftconvolve(b[c],ir[c])[:b.shape[1]] for c in(0,1)])
    o=np.zeros((2,int(D*SR)));n=int(L*SR)
    for k in range(int(D/L)+1):
        s=k*n;m=min(b.shape[1],o.shape[1]-s)
        if m>0:o[:,s:s+m]+=b[:,:m]
    t=np.arange(o.shape[1])/SR;o*=np.minimum(1,t/1.5)*np.minimum(1,np.maximum(0,(D-t)/3));return o/np.abs(o).max()
