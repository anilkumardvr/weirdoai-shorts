"""One line of a finished episode spoken again: takes the old voice out of the finished mix and puts the new line in its place, music and effects stay.
python splice.py DIR 0.025 LINE START END AT
DIR has mix.wav (the finished mix) and voice.wav (the cut voice), float, 44100; lines.json and narration.wav of the old voice run; new.line.wav (the new line).
LINE: its number in `recorded`, counted from 0. START, END: seconds of the film to replace, in pauses. AT: its second in `cut`. Writes new.wav, newvoice.wav, rest.wav.
Used for episode 3: 2 11.70 20.95 11.76. The new line must be about as long as the old one, or the cuts move."""
import json,sys,numpy as np
D,FW,LINE,START,END,AT=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),*map(float,sys.argv[4:7])
from scipy.io import wavfile
from scipy.signal import fftconvolve,butter,sosfiltfilt
sr=44100
m=wavfile.read(D+'/mix.wav')[1].mean(1).astype(float);v=wavfile.read(D+'/voice.wav')[1].astype(float)
n=min(len(m),len(v));m0=m;m=m[:n];v=v[:n]
# gain measured in 80 ms steps, kept where the voice is loud, then smoothed
h=int(.02*sr);N=4*h;T=[];G=[]
hp=butter(4,150,'high',fs=sr,output='sos');mh,vh=sosfiltfilt(hp,m),sosfiltfilt(hp,v)
for i in range(0,n-N,h):
    p=vh[i:i+N];q=p@p/N
    if q>.03**2: T.append((i+N/2)/sr);G.append(mh[i:i+N]@p/(q*N))
T,G=np.array(T),np.array(G);grid=np.arange(0,n/sr,.05);g=[]
for t in grid:
    w=np.exp(-((T-t)/.25)**2/2)
    if w.sum()<1: w=np.exp(-((T-t)/1.5)**2/2)
    o=np.argsort(G);c=np.cumsum(w[o]);g.append(G[o][np.searchsorted(c,c[-1]/2)])
g=np.interp(np.arange(n)/sr,grid,g)
slow=g.copy()
def fast(w):
    k=np.hanning(int(w*sr));k/=k.sum();num=fftconvolve(mh*vh,k,'same');den=fftconvolve(vh*vh,k,'same');lam=(.02)**2
    return (num+lam*slow)/(den+lam)   # only where the voice is loud does it leave the slow gain
g=np.clip(fast(FW),.4*slow,1.08*slow)
r=m-g*v
a,b=START,END;s=slice(int(a*sr),int(b*sr));db=lambda x:round(20*np.log10(np.sqrt(np.mean(x**2))+1e-9),1)
print('gain',g[s][::sr].round(3))
loud=fftconvolve(v**2,np.ones(2048)/2048,'same')
for lo,hi in((150,1000),(1000,3000),(3000,8000)):
    bp=butter(4,(lo,hi),'band',fs=sr,output='sos');rb,vb=sosfiltfilt(bp,r)[s],sosfiltfilt(bp,g*v)[s];L=loud[s]
    print(lo,hi,'voice',db(vb[L>.02**2]),'rest while speaking',db(rb[L>.02**2]),'rest in pauses',db(rb[L<.002**2]),'corr',round(np.corrcoef(rb,vb)[0,1],3))
# the new line, at the loudness of the old one, its first word where the timeline wants it
x=wavfile.read(D+'/new.line.wav')[1].astype(float)
d=json.load(open(D+'/lines.json'));A,B=d['lines'][LINE]
o=wavfile.read(D+'/narration.wav')[1][int(A*sr):int(B*sr)]/32768
act=lambda y:np.sqrt(np.mean(y[fftconvolve(y**2,np.ones(2048)/2048,'same')>.02**2]**2))
k=act(o)/act(x);x=x*k;print('new line x',round(k,3),'peak',abs(x).max().round(3),'old peak',abs(o).max().round(3))
i0=int(AT*sr);nv=np.zeros(n);nv[i0:i0+len(x)]=x
mask=np.zeros(n);mask[s]=1;f=int(.02*sr);mask=np.convolve(mask,np.ones(f)/f,'same')
print('old voice at the seams',abs(v[int(a*sr)-f:int(a*sr)+f]).max(),abs(v[int(b*sr)-f:int(b*sr)+f]).max())
y=m*(1-mask)+(r+slow*nv)*mask
pk=abs(y[s]).max();print('peak in the window',pk.round(3),'whole mix',abs(m).max().round(3))
over=abs(m).max()
if pk>over:  # soft limit of single peaks
    e=np.maximum(1,np.abs(y)/over);from scipy.ndimage import maximum_filter1d,uniform_filter1d
    e=uniform_filter1d(maximum_filter1d(e,441),441);y=np.where(mask>0,y/e,y)
out=np.concatenate([y,m0[n:]]);wavfile.write(D+'/new.wav',sr,np.stack([out,out],1).astype(np.float32))
nn=v.copy();nn[s]=nv[s];wavfile.write(D+'/newvoice.wav',sr,(nn*32767).astype(np.int16))
wavfile.write(D+'/rest.wav',sr,r.astype(np.float32))
