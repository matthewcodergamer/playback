import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/h'); N=int(sys.argv[1]) if len(sys.argv)>1 else 4096
from scipy.spatial import cKDTree
m=np.load('/tmp/g/w/cell.npz',allow_pickle=True); o=np.fromfile('/tmp/g/w/atlas.raw',np.float32).reshape(N,N,12); L=np.load('/tmp/g/w/light.npz'); mats=[s.split('.')[0] for s in m['mats']]; parts=list(m['parts']); pm=np.zeros(len(parts),int); pm[m['part']]=m['mat']
used=o[...,7]>0; pid=np.where(used,o[...,7]-1,0).astype(int); mid=pm[pid]; conf=o[...,3]*(o[...,8]>0); lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); srgb=lambda c: np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)
cv=(o[...,7]>0)
def lt(k):   # light on the big sheet; empty texels are filled from their neighbours first
    a=L[k].astype(np.float32); n=a.shape[0]; w=(cv2.resize(cv.astype(np.float32),(n,n),interpolation=cv2.INTER_AREA)>.6).astype(np.float32); 
    for r in (3,3): g=cv2.GaussianBlur(a*w[...,None],(0,0),.8)/np.maximum(cv2.GaussianBlur(w,(0,0),.8),1e-3)[...,None]; a=np.where(w[...,None]>0,.35*a+.65*g,g)
    return cv2.resize(a,(N,N),interpolation=cv2.INTER_LINEAR).mean(-1)
# fine detail from the sharpest picture, broad tones from all of them together: no visible borders between pictures
sf=np.fromfile('/tmp/g/w/atlas.raw.soft',np.uint8).reshape(N,N,3).astype(np.float32)/170; has_=(o[...,3]>0).astype(np.float32); pp_=(o[...,7]).astype(np.int32); dl=(sf-o[...,:3])*has_[...,None]
bw=cv2.GaussianBlur(has_,(0,0),15); lowd=cv2.GaussianBlur(dl,(0,0),15)/np.maximum(bw,1e-3)[...,None]; o=np.array(o); o[...,:3]+=np.clip(lowd,-.25,.25)*has_[...,None]; del sf,dl,lowd
G=np.stack([lt(k) for k in ('sun','glow','room','shirt')]+[np.ones((N,N),np.float32)],-1); col=lin(o[...,:3].clip(0,1.2))
sel=(conf>.25); rng=np.random.default_rng(0); idx=np.argwhere(sel); idx=idx[rng.permutation(len(idx))[:400000]]; g=G[idx[:,0],idx[:,1]]; c=col[idx[:,0],idx[:,1]]; mm=mid[idx[:,0],idx[:,1]]; print('samples',len(idx))
A=np.full((len(mats),3),.35); W=np.full((5,3),.1); B0={'block':(.58,.55,.52)}
from scipy.optimize import nnls
for it in range(30):
    for ch in range(3): X=g*A[mm][:,ch:ch+1]; r=c[:,ch]; w=1/np.sqrt(1+((X@W[:,ch]-r)/.03)**2); H=(X*w[:,None]).T@(X*w[:,None]); h=(X*w[:,None]).T@(r*w); W[:,ch]=nnls(np.linalg.cholesky(H+1e-6*np.eye(5)).T,np.linalg.solve(np.linalg.cholesky(H+1e-6*np.eye(5)),h))[0]
    P=g@W
    for k in range(len(mats)):
        s=mm==k
        if s.sum()<300: continue
        for ch in range(3): p=P[s,ch]; r=c[s,ch]; w=1/(1+((A[k,ch]*p-r)/.03)**2); A[k,ch]=(w*p*r).sum()/max((w*p*p).sum(),1e-9)
    k=mats.index('block'); q=np.array(B0['block'])/A[k]; A*=q; W/=q
A=A.clip(.01,.95); pred=g@W*A[mm]; err=np.abs(srgb(pred.clip(0,1))-srgb(c.clip(0,1))); base=np.abs(srgb(c.clip(0,1))-srgb(np.array([np.median(c[mm==k],0) if (mm==k).any() else np.zeros(3) for k in range(len(mats))]))[mm])
W[3]*=.28; print('light colours (sun, glow, room, shirt, everywhere)\n',W.round(3)); print('mean difference model/footage %.3f of 1 (material colour alone, no light: %.3f)'%(err.mean(),base.mean())); 
for k in range(len(mats)): 
    s=mm==k
    if s.sum()>300: print('  %-12s'%mats[k],A[k].round(2),'n',s.sum(),'err %.3f'%err[s].mean())
np.savez('/tmp/g/w/fit.npz',A=A,W=W,mats=mats)

# ---------------------------------------------------------------- the finished sheet
import time; t0=time.time(); from scipy.ndimage import map_coordinates
conf=np.minimum(1,conf*3.2); pass
yy,xx=np.nonzero(used); P=o[yy,xx,4:7]; nn=o[yy,xx,9:12]; M=mid[yy,xx]; gg=G[yy,xx]; cf=np.clip(conf[yy,xx]*2.2-.12,0,1); cap=col[yy,xx]; print('texels',len(yy))
R3=np.random.default_rng(5).random((32,32,32)).astype(np.float32)
def noise(P,s,sh=0): return map_coordinates(R3,((P*s+sh+[.3,.7,.1])%31).T.astype(np.float32),order=1,mode='grid-wrap',prefilter=False)
def fb(P,s,n=3): return sum(noise(P,s*2.03**i,i*7.1)*.5**i for i in range(n))/sum(.5**i for i in range(n))
det=np.ones((len(yy),3),np.float32); A2=A[M].astype(np.float32); mi=lambda n: M==mats.index(n) if n in mats else np.zeros(len(M),bool)
q=mi('block'); p=P[q]; s=np.where(np.abs(nn[q][:,0])>.5,p[:,2],p[:,0]); row=np.floor((p[:,1]-.75)/1.985); fy=((p[:,1]-.75)/1.985)%1; fx=((s+6.28)/3.34+.5*(row%2))%1; line=np.minimum(np.minimum(fy,1-fy)*1.985,np.minimum(fx,1-fx)*3.34); mort=np.clip((line-.02)/.045,0,1); tint=map_coordinates(R3,np.array([row%31,np.floor((s+6.28)/3.34+.5*(row%2))%31,np.zeros(len(row))],np.float32),order=0); det[q]=((.70+.30*mort)*(.93+.14*tint)*(.86+.28*fb(p,1.9,4)))[:,None]
q=mi('floor'); p=P[q]; det[q]=((.62+.76*fb(p,.35,4))*(.9+.2*noise(p,6)))[:,None]; q=mi('ceiling'); det[q]=(.85+.3*fb(P[q],.8,3))[:,None]
for n,am in (('steel',.36),('steel_warm',.36),('metal_blue',.22),('metal',.25),('locker',.3)):
    q=mi(n); 
    if q.any(): p=P[q]; det[q]=(1-am/2+am*fb(p,1.1,4))[:,None]; ch=np.clip((fb(p,3.6,4)-.735)*14,0,1)[:,None]*(n!='metal'); A2[q]=A2[q]*(1-ch)+np.array([.20,.085,.045])*ch
q=mi('blanket'); p=P[q]; ln=np.minimum(np.abs(((p[:,2]-.7)%3.3)-1.65),np.abs(((p[:,0]+p[:,1]*.9*(p[:,0]<5)-.4)%3.3)-1.65)); det[q]=((.72+.55*fb(p,3.1,3))*(1+.55*np.clip(1-ln/.09,0,1)))[:,None]
q=mi('linen_stripe'); p=P[q]; det[q]=((.88+.18*(np.sin((p[:,0]*.94+p[:,2]*.34)*2*np.pi/.33)>0))*(.9+.2*fb(p,1.2,2)))[:,None]; q=mi('linen')|mi('mattress')|mi('towel'); det[q]=(.86+.28*fb(P[q],1.3,3))[:,None]
W_=W.astype(np.float32); mod=gg@W_; lum=lambda c: c@np.array([.3,.55,.15],np.float32); warm=lum(gg[:,[0,1,3]]@W_[[0,1,3]]); share=np.clip(warm/np.maximum(lum(mod),1e-5),0,1)
# what the footage says about the light, carried on from the seen places to the unseen ones close by (in 3D, same material)
ok=(cf>.45); I=np.flatnonzero(ok); I=I[rng.permutation(len(I))[:260000]]; base=np.maximum(mod*A[M],2e-4); lr=np.log(np.maximum(cap[I],6e-4)/base[I]).clip(-2.2,2.2).astype(np.float32); cor=np.zeros((len(yy),3),np.float32); need=cf<1
sub=((yy//4)%1==0)&(yy%4==0)&(xx%4==0); key=np.full((N//4+1,N//4+1),-1,np.int64); J_=np.flatnonzero(sub); val=np.zeros((N//4+1,N//4+1,3),np.float32); wt=np.zeros((N//4+1,N//4+1),np.float32)
for k in range(len(mats)):
    a_=J_[M[J_]==k]; b_=I[M[I]==k]; 
    if len(a_)==0: continue
    v=np.zeros((len(a_),3),np.float32)
    if len(b_)>200:
        L_=lr[M[I]==k]; T=cKDTree(P[b_]); d,j=T.query(P[a_],k=24,workers=-1); w=1/(d*d+.15); lam=.012*24; v=((L_[j]*w[...,None]).sum(1)+0*lam)/(w.sum(1)+lam)[:,None]*np.exp(-np.maximum(d[:,0]-1,0)*.025)[:,None]
    val[yy[a_]//4,xx[a_]//4]=v; wt[yy[a_]//4,xx[a_]//4]=1
for r in (1.2,3,8): g_=cv2.GaussianBlur(val*wt[...,None],(0,0),r)/np.maximum(cv2.GaussianBlur(wt,(0,0),r),1e-4)[...,None]; h_=cv2.GaussianBlur(wt,(0,0),r)>1e-3; val=np.where((wt>0)[...,None],.25*val+.75*g_ if r<2 else val,g_); wt=np.maximum(wt,(h_&(wt==0)).astype(np.float32)*.5)
cor=np.stack([map_coordinates(val[...,c],np.array([yy/4.,xx/4.],np.float32),order=1) for c in range(3)],1); A2[mi('lamp')]=.05; 

q=mi('net'); p=P[q]; nz=fb(p,.9,3)[:,None]; inside=np.where(nz>.56,np.array([.42,.13,.05]),np.where(nz<.44,np.array([.30,.29,.26]),np.array([.07,.06,.055]))); gr=np.minimum(np.abs(((p[:,1]+(p[:,0]+p[:,2])*.9)*2.6)%1-.5),np.abs(((p[:,1]-(p[:,0]+p[:,2])*.9)*2.6)%1-.5)); A2[q]=np.where((gr<.11)[:,None],np.array([.42,.38,.30]),inside)
un=np.minimum(mod*A2*det*np.exp(cor),.6)
# paint and cloth whose colour is read off the clearest frame of the recording (1079); the light on them still comes from the model
names=np.array(parts); part_=pid[yy,xx]; has=lambda *w: np.isin(part_,[i for i,n in enumerate(parts) if any(n.startswith(k) for k in w)]); Lm=lum(mod)*np.exp(np.clip(cor.mean(1),-.4,.4))
def paint(q,rgb,keep=1.,g=.75,far=None):
    if not q.any(): return
    t=lin(np.array(rgb,np.float32)/255)/np.array([3.15,2.6,2.05],np.float32); r=Lm[q]; k=np.clip(r/np.median(r),.12,2.6)**g; w=np.ones(q.sum(),np.float32) if far is None else far[q]; w=w[:,None]
    un[q]=un[q]*(1-w)+np.minimum(t*k[:,None]*det[q]/np.median(det[q]),.62)*w; cf[q]*=(1-w[:,0])+w[:,0]*keep; print('  painted',int(q.sum()),'texels, light median %.3f'%np.median(r))
away=np.clip(np.maximum((P[:,2]-15)/7*((P[:,0]>5.6)|(nn[:,2]>.5)),(P[:,0]-24)/3),0,1).astype(np.float32); bk=has('b0','b1','b2'); mb=mi('metal_blue')|mi('steel')
paint(bk&mb,(92,130,158),far=away); paint(has('stool')&mb,(98,142,164)); paint(has('table')&mb,(100,145,166)); paint(mi("blanket"),(90,95,78),far=away); paint(mi("towel_grey"),(124,125,108)); paint(has('table cup'),(196,92,48),g=.5)
# spots no picture shows: they take the look of what is next to them on the same part
from scipy.spatial import cKDTree as KD
pw=pid[yy,xx]; order=np.argsort(pw,kind='stable'); bd=np.searchsorted(pw[order],np.arange(len(parts)+1)); big=lambda n: n.startswith(('wall','floor','panel','door leaf','base','table','stool'))
for i_,n_ in enumerate(parts):
    t_=order[bd[i_]:bd[i_+1]]
    if len(t_)<30 or n_=='trees': continue
    s_=t_[cf[t_]>.8]; u_=t_[cf[t_]<.95]
    if len(s_)<40 or not len(u_): continue
    if len(s_)>30000: s_=s_[rng.permutation(len(s_))[:30000]]
    T_=KD(P[s_]); u2=u_[::3] if len(u_)>60000 else u_; d_,j_=T_.query(P[u2],k=min(40,len(s_)),workers=-1); c_=np.median(cap[s_][j_],axis=1); d0=d_[:,0]; R_=9. if big(n_) else .8; w_=np.exp(-(d0/R_)**2)[:,None]
    if len(u2)<len(u_): k_=np.repeat(np.arange(len(u2)),3)[:len(u_)]; c_=c_[k_]; w_=w_[k_]
    un[u_]=un[u_]*(1-w_)+c_*w_*(det[u_]/np.maximum(np.median(det[u_],0),1e-3) if big(n_) else 1.)
fin=un*(1-cf[:,None])+cap*cf[:,None]
fs=srgb(np.clip(fin,0,1)); pp=pid[yy,xx]; q=np.isin(pp,[i for i,n in enumerate(parts) if n.startswith('lamp') and n.endswith('light')]); fs[q]=np.array([.74,.78,.80])*(.86+.14*(np.sin(P[q][:,0]*9)>-.2)[:,None]*(np.sin(P[q][:,2]*9)>-.2)[:,None]); q=pp==parts.index('trees'); tr=cv2.imread('/tmp/c/trees.png')[...,::-1].astype(np.float32)/255; u=np.clip((P[q][:,2]-27)/35,0,.999)*tr.shape[1]; v=np.clip((14-P[q][:,1])/24,0,.999)*tr.shape[0]; fs[q]=tr[v.astype(int),u.astype(int)]
S_=np.zeros((N,N,3),np.float32); S_[yy,xx]=fs; cv_=used.astype(np.float32); out=S_.copy()
for r in (1,2,4,8): b_=cv2.GaussianBlur(out*cv_[...,None],(0,0),r); w_=cv2.GaussianBlur(cv_,(0,0),r); f_=(cv_==0)&(w_>1e-3); out[f_]=(b_/np.maximum(w_,1e-4)[...,None])[f_]; cv_=np.maximum(cv_,f_.astype(np.float32))
im=(np.clip(out,0,1)*255+.5).astype(np.uint8); from PIL import Image; Image.fromarray(im).save('/home/claude/playback/web/lab/w3d/atlas.webp',quality=86,method=4)
sh=np.zeros((N,N),np.float32); sh[yy,xx]=share; c1=used.astype(np.float32); a1=cv2.resize(sh*c1,(1024,1024),interpolation=cv2.INTER_AREA); b1=cv2.resize(c1,(1024,1024),interpolation=cv2.INTER_AREA); a2=cv2.GaussianBlur(a1,(0,0),2); b2=cv2.GaussianBlur(b1,(0,0),2); sh=np.where(b1>.1,a1/np.maximum(b1,1e-3),a2/np.maximum(b2,1e-3)); Image.fromarray((np.clip(sh,0,1)*255).astype(np.uint8)).save('/home/claude/playback/web/lab/w3d/share.webp',quality=80)
import os; print('sheet',os.path.getsize('/home/claude/playback/web/lab/w3d/atlas.webp')//1024,'KB, %.0fs'%(time.time()-t0)); cv2.imwrite('/tmp/c/atlas.jpg',cv2.resize(im,(1600,1600),interpolation=cv2.INTER_AREA)[...,::-1],[1,88])
