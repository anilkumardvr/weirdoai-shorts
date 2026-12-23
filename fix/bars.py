import cv2,numpy as np,subprocess,sys
c=cv2.VideoCapture('short.mp4'); W,H=1080,1920
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-i','short.mp4','-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart','fixed.mp4'],stdin=subprocess.PIPE)
i=0; log=[]
def bar(rows):
    n=0
    for r in rows:
        if r>7: break
        n+=1
    return n
while True:
    ok,f=c.read()
    if not ok: break
    t=i/30
    if 32<t<44:
        g=f[:,60:800].max(axis=2).astype(np.float32); m=np.percentile(g,95,axis=1)
        a=bar(m[:300]); b=bar(m[::-1][:300])
        if t>35.5 and (2<a<300 or 2<b<300):
            o=f.copy()
            def soft(strip,sg):
                q=cv2.resize(strip,(270,max(4,strip.shape[0]//4)),interpolation=cv2.INTER_AREA)
                return cv2.resize(cv2.GaussianBlur(q,(0,0),sg),(W,strip.shape[0]),interpolation=cv2.INTER_LINEAR)
            if 2<a<300:
                a+=8; st=o[a:a+max(a,60)][::-1][-a:].copy()
                # hair is in the middle: rebuild it from the wall on both sides
                l=st[:,150:210].astype(np.float32).mean(1,keepdims=True); r=st[:,800:860].astype(np.float32).mean(1,keepdims=True)
                w=np.linspace(0,1,620,dtype=np.float32)[None,:,None]; st[:,190:810]=(l*(1-w)+r*w).astype(np.uint8)
                st=soft(st,10); f[:a]=st
                n=36; ww=np.linspace(0,1,n,dtype=np.float32)[:,None,None]
                f[a:a+n]=(np.repeat(st[-1:],n,0)*(1-ww)+o[a:a+n]*ww).astype(np.uint8)
            if 2<b<300:
                b+=8; st=o[H-2*b:H-b][::-1].copy(); st[:,860:]=cv2.flip(st[:,640:860],1)
                f[H-b:]=soft(st,5)
            k=np.zeros((H,W),np.uint8); cv2.circle(k,(964,1804),71,255,-1,cv2.LINE_AA)
            k3=cv2.merge([k]*3).astype(np.float32)/255
            f=(o*k3+f*(1-k3)).astype(np.uint8); log.append((round(t,2),a,b))
    p.stdin.write(f.tobytes()); i+=1
p.stdin.close(); p.wait(); print(i,len(log),log[:2],log[-2:])
