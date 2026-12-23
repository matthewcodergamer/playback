import numpy as np, cv2
F9=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3)
x0,x1,y0,y1=22,280,234,318
def bridge(im,smax=46,lam=2.2):
    X0,X1=0,x1+70; W=X1-X0; a,b=y0-4,y1+4; n=b-a
    lab=cv2.cvtColor(im[y0-110:y1+110,X0:X1],cv2.COLOR_RGB2LAB).astype(np.float32); o=y0-110
    T=lab[a-6-o:a-o].mean(0); B=lab[b-o:b+6-o].mean(0)                    # colour just above / below
    # slope prior per side: structures keep the direction they already have above and below the box
    T=np.c_[cv2.GaussianBlur(T,(1,3),0),np.gradient(T[:,0])*2]; B=np.c_[cv2.GaussianBlur(B,(1,3),0),np.gradient(B[:,0])*2]
    S=np.arange(-smax,smax+1); xs=np.arange(W); C=np.zeros((W,len(S)),np.float32)
    for k,s in enumerate(S):
        i=np.clip(xs-s//2,0,W-1); j=np.clip(xs+(s-s//2),0,W-1); C[:,k]=np.minimum(np.abs(T[i]-B[j]).sum(1),60)+0.10*abs(s-14)
    C=cv2.blur(C,(1,5)); D=C.copy(); P=np.zeros_like(D,int)
    for x in range(1,W):
        prev=np.stack([D[x-1]]+[np.r_[np.full(q,1e9),D[x-1][:-q]]+lam*q for q in (1,2)]+[np.r_[D[x-1][q:],np.full(q,1e9)]+lam*q for q in (1,2)]); k=prev.argmin(0); D[x]=C[x]+prev.min(0); P[x]=np.arange(len(S))+np.array([0,-1,-2,1,2])[k]
    s=np.zeros(W); k=int(D[-1].argmin())
    for x in range(W-1,-1,-1): s[x]=S[k]; k=int(np.clip(P[x][k],0,len(S)-1))
    s=cv2.GaussianBlur(s.astype(np.float32)[None],(9,1),0)[0]
    top=im[a-5:a,X0:X1].astype(np.float32).mean(0); bot=im[b:b+5,X0:X1].astype(np.float32).mean(0); xx=xs.astype(np.float32); out=np.zeros((n,W,3),np.float32)
    samp=lambda r,x: cv2.remap(r[None],x.astype(np.float32)[None],np.zeros((1,W),np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[0]
    for r in range(n):
        v=(r+.5)/n; m=xx.copy()
        for _ in range(4): m=xx-(v-.5)*np.interp(m,xx,s)
        sm=np.interp(m,xx,s); out[r]=samp(top,m-sm/2)*(1-v)+samp(bot,m+sm/2)*v
    # texture: fine detail of the picture above and below, faded across the box
    def hf(p): p=p.astype(np.float32); return p-cv2.blur(p,(1,25))
    up=hf(im[a-n:a,X0:X1])[::-1]; dn=hf(im[b:b+n,X0:X1])[::-1]; v=np.linspace(0,1,n)[:,None,None]
    out+=0.6*np.clip(up*(1-v)+dn*v,-10,10)
    res=im.copy(); soft=np.zeros((n,W),np.float32); soft[:,max(0,x0-5):x1+5]=1; soft=cv2.blur(soft,(7,1))[...,None]
    res[a:b,X0:X1]=np.clip(im[a:b,X0:X1]*(1-soft)+out*soft,0,255).astype(np.uint8); return res
def clean(i): return bridge(F9[i]) if 355<=i<=596 else F9[i].copy()
if __name__=='__main__':
    T=[clean(i)[150:420,0:420] for i in (346,360,368,376,384,392,400,410,425,440,460,500)]
    cv2.imwrite('/tmp/f/clean.jpg',np.vstack([np.hstack(T[:6]),np.hstack(T[6:])])[...,::-1])
