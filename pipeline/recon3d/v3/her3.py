# packs her: one relief per angle with its match in the next angle, depth calmed over neighbours, soft pictures; plus the body below
import sys; sys.path.insert(0,'/tmp/g'); from her2 import *; import pickle; from PIL import Image; import json
OUT='/home/claude/playback/web/lab/w3d'; UV=np.load('/tmp/g/her/uv.npy').astype(np.float64); n=len(M); nx,ny=GW+1,GH+1; P=np.array(W3)           # window world axes
CAMC=np.array([-R[k].T@t[k] for k in K])
def samp(g,uv): return np.dstack([cv2.remap(g[...,c].astype(np.float32),(uv[...,0]*GW).astype(np.float32),(uv[...,1]*GH).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for c in range(g.shape[2])])
gu,gv=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny)); ID_=np.dstack([gu,gv])
# the way back: from the next angle to this one
BK=[]
for i in range(n-1):
    q=ID_.copy()
    for _ in range(12): q=q-(samp(UV[i],q)-ID_)
    BK.append(q)
# depth along each view ray, averaged with what the neighbouring angles say; three rounds
dist=lambda i,X: np.linalg.norm(X-CAMC[i],axis=-1)
ray=[(P[i]-CAMC[i])/dist(i,P[i])[...,None] for i in range(n)]; D=[dist(i,P[i]) for i in range(n)]; d0=np.array(D).copy()
for rd in range(16):
    X=[CAMC[i]+ray[i]*D[i][...,None] for i in range(n)]; E=[]
    for i in range(n):
        a=[D[i]*1.]; w=[1.]
        if i+1<n: Y=samp(X[i+1],UV[i]); a.append(((Y-CAMC[i])*ray[i]).sum(-1)); w.append(1.)
        if i>0: Y=samp(X[i-1],BK[i-1]); a.append(((Y-CAMC[i])*ray[i]).sum(-1)); w.append(1.)
        v=sum(x*y for x,y in zip(a,w))/sum(w); v=cv2.GaussianBlur(v.astype(np.float32),(0,0),.8); E.append(v)
    D=E
X=np.array([CAMC[i]+ray[i]*D[i][...,None] for i in range(n)]); print('depth moved by',np.abs(np.array(D)-d0).mean().round(3)); j=[np.linalg.norm(samp(X[i+1],UV[i])-X[i],axis=-1)[:55].mean() for i in range(n-1)]; j0=[np.linalg.norm(samp(P[i+1],UV[i])-P[i],axis=-1)[:55].mean() for i in range(n-1)]; print('neighbouring angles apart before',np.mean(j0).round(3),'after',np.mean(j).round(3),'units')
T=((X-O)@B.T)@NT.T; SH_=np.load('/tmp/g/her/shift.npy'); T=np.array([T[i]-SH_[i]*(NT@(R[K[i]][0]@B.T)) for i in range(n)]); HD=NT@np.array([-1.8,1.15,4.7]); L=[]
for i in range(n):
    im=(IM[i]*255+.5).astype(np.uint8); h=im.shape[0]
    a=im[...,3].astype(np.float32); hsv=cv2.cvtColor(IM[i][...,:3].astype(np.float32),cv2.COLOR_RGB2HSV); cl=cv2.GaussianBlur(((hsv[...,1]>.55)&(hsv[...,2]>.2)&((hsv[...,0]<22)|(hsv[...,0]>345))).astype(np.float32),(0,0),6); row=(np.arange(h)/h)[:,None]; k=np.clip((cl-.4)/.25,0,1)*np.clip((row-.5)/.06,0,1); sm=cv2.GaussianBlur((a>127).astype(np.float32),(0,0),3.2); sm=np.clip((sm-.5)*2.4+.5,0,1)*255; a=a*(1-k)+sm*k
    y=T[i][...,1]; yy=cv2.resize(y.astype(np.float32),(im.shape[1],h),interpolation=cv2.INTER_LINEAR); yb=max(-2.95,float(np.median(y[-1]))+.06); f_=np.clip((yy-yb)/.38,0,1); f_=f_*f_*(3-2*f_)*np.clip((h-1-np.arange(h)[:,None])/(h*.06),0,1); hair=np.clip((.45-cv2.GaussianBlur(cl_:=(((hsv[...,1]>.5)&(hsv[...,2]>.16)&((hsv[...,0]<22)|(hsv[...,0]>345))).astype(np.float32)),(0,0),2.5))/.25,0,1); inn=cv2.erode((a>200).astype(np.uint8),np.ones((5,5),np.uint8)); xc=np.cumsum(cl_*(a>127),axis=1); side=np.minimum(xc,xc[:,-1:]-xc)>18; hair=cv2.GaussianBlur(hair*side.astype(np.float32),(0,0),1.5); a*=np.maximum(f_,hair*np.clip((h-np.arange(h)[:,None])/(h*.035),0,1)); 
    im[...,3]=a.clip(0,255).astype(np.uint8)
    # colour carried a little outwards so that soft edges never pick up black
    c=im[...,:3].astype(np.float32); w=(im[...,3:]>200).astype(np.float32); f=c*w; 
    for r in (2,5,12): g=cv2.GaussianBlur(f,(0,0),r); q=cv2.GaussianBlur(w[...,0],(0,0),r)[...,None]; m_=(w<=0)&(q>1e-3); f=np.where(m_,g/np.maximum(q,1e-4),f); w=np.where(m_,1.,w).astype(np.float32); f=f.astype(np.float32)
    im[...,:3]=np.where(im[...,3:]>40,im[...,:3],f.clip(0,255).astype(np.uint8)); Image.fromarray(im).save(OUT+'/f%02d.webp'%i,quality=88,alpha_quality=92,method=5)
    cT=NT@np.array(M[i]['cam']); L.append(dict(az=round(float(np.degrees(np.arctan2(cT[0]-HD[0],cT[2]-HD[2]))),2),f='f%02d.webp'%i))
lo,hi=T.reshape(-1,3).min(0),T.reshape(-1,3).max(0); q=np.round((T-lo)/(hi-lo)*65535).astype('<u2'); U=np.concatenate([UV,UV[-1:]*0+ID_[None]]); u=np.round((U+.25)/1.5*65535).clip(0,65535).astype('<u2'); open(OUT+'/figure.bin','wb').write(q.tobytes()+u.tobytes())
J=json.load(open(OUT+'/scene.json')); J['figure']=dict(grid=[nx,ny],lo=lo.round(5).tolist(),hi=hi.round(5).tolist(),views=L); print([v['az'] for v in L])
b=np.load('/tmp/g/her/body.npz'); V=b['v']; bl,bh=V.min(0),V.max(0); rec=np.zeros(len(V),[('p','<u2',4),('n','i1',4),('c','u1',4)]); rec['p'][:,:3]=np.round((V-bl)/(bh-bl)*65535); rec['n'][:,:3]=np.clip(np.round(b['n']*127),-127,127); rec['c'][:,:3]=np.round(b['c'].clip(0,1)*255); rec['c'][:,3]=b['k']; open(OUT+'/legs.bin','wb').write(rec.tobytes()+b['i'].astype('<u4').tobytes()); J['legs']=dict(verts=len(V),index=int(b['i'].size),lo=bl.round(5).tolist(),hi=bh.round(5).tolist()); json.dump(J,open(OUT+'/scene.json','w'),separators=(',',':')); print('figure',os.path.getsize(OUT+'/figure.bin')//1024,'KB pictures',sum(os.path.getsize(OUT+'/f%02d.webp'%i) for i in range(n))//1024,'KB body',os.path.getsize(OUT+'/legs.bin')//1024,'KB',len(V),'verts')
