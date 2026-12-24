import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/h'); N=int(sys.argv[1]) if len(sys.argv)>1 else 4096
from scipy.spatial import cKDTree
m=np.load('/tmp/g/w/cell.npz',allow_pickle=True); o=np.fromfile('/tmp/g/w/atlas.raw',np.float32).reshape(N,N,12); L=np.load('/tmp/g/w/light.npz'); mats=[s.split('.')[0] for s in m['mats']]; parts=list(m['parts']); pm=np.zeros(len(parts),int); pm[m['part']]=m['mat']
import os
SF_=np.fromfile('/tmp/g/w/atlas.raw.soft',np.uint8).reshape(N,N,3)
for f_,names in (('desk',('desk','book red','book','books','towel desk')),('desk2',('desk side',))):          # the desk has its own passes; its front from the one moment her shadow is not on it
    if not os.path.exists('/tmp/g/w/%s.raw'%f_): continue
    od=np.memmap('/tmp/g/w/%s.raw'%f_,np.float32,'r').reshape(N,N,12); sd=np.memmap('/tmp/g/w/%s.raw.soft'%f_,np.uint8,'r').reshape(N,N,3); y_,x_=np.nonzero(np.isin(np.where(o[...,7]>0,o[...,7]-1,-1).astype(np.int16),[i for i,n in enumerate(parts) if n.startswith(names)])); v_=od[y_,x_,:4]; g_=v_[:,3]>0; y_,x_,v_=y_[g_],x_[g_],v_[g_]; v_[:,3]=np.maximum(v_[:,3],.6); o[y_,x_,:4]=v_; SF_[y_,x_]=sd[y_,x_]; print('desk texels',len(y_)); del od,sd,v_
used=o[...,7]>0; pid=np.where(used,o[...,7]-1,0).astype(int); mid=pm[pid]; conf=o[...,3]*(o[...,8]>0); lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); srgb=lambda c: np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)
cv=(o[...,7]>0)
def lt(k):   # light on the big sheet; empty texels are filled from their neighbours first
    a=L[k].astype(np.float32); n=a.shape[0]; w=(cv2.resize(cv.astype(np.float32),(n,n),interpolation=cv2.INTER_AREA)>.6).astype(np.float32); 
    for r in (3,3): g=cv2.GaussianBlur(a*w[...,None],(0,0),.8)/np.maximum(cv2.GaussianBlur(w,(0,0),.8),1e-3)[...,None]; a=np.where(w[...,None]>0,.35*a+.65*g,g)
    return cv2.resize(a,(N,N),interpolation=cv2.INTER_LINEAR).mean(-1)
# fine detail from the sharpest picture, broad tones from all of them together: no visible borders between pictures
sf=SF_.astype(np.float32)/170; has_=(o[...,3]>0).astype(np.float32); pp_=(o[...,7]).astype(np.int32); dl=(sf-o[...,:3])*has_[...,None]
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
q=mi('blanket'); p=P[q]; ln=np.minimum(np.abs(((p[:,2]-.7)%3.3)-1.65),np.abs(((p[:,0]+p[:,1]*.9*(p[:,0]<5)-.4)%3.3)-1.65)); det[q]=((.72+.55*fb(p,3.1,3))*(1+.16*np.clip(1-ln/.09,0,1)))[:,None]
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
paint(bk&mb,(92,130,158),far=away); paint(has('stool')&mb,(98,142,164)); paint(has('table')&mb,(100,145,166)); paint(mi("blanket"),(90,95,78),far=away); paint(mi("towel_grey"),(124,125,108)); paint(has('rope'),(150,146,134),keep=0.); paint(has('table cup'),(196,92,48),g=.5)
def clean(q,lo,hi):      # stains that are not the cloth: someone's shadow or a neighbour's edge that slipped into the picture
    l_=lum(cap[q]); md=np.median(l_[cf[q]>.5]) if (cf[q]>.5).any() else np.median(l_); r=l_/max(md,1e-4); w=np.clip((r-lo)/.16,0,1)*np.clip((hi-r)/.5,0,1); cf[q]*=w; print('  cleaned',int((w<.5).sum()),'of',int(q.sum()))
for n_ in parts:
    if n_.startswith(('towel 1',)): clean(has(n_),.86 if n_.startswith('towel 10') else .62,1.9)
clean(has('b0 blanket')&~has('b0 blanket low')&(P[:,2]>11),.45,2.0); nz=np.clip((P[:,2]-7.2)/3.,0,1).astype(np.float32); paint(mi('blanket')&has('b0'),(84,86,70),keep=.12,far=nz)     # the near bunk's blanket: only its window end was ever filmed cleanly
clean(has('b0 mattress top')&(P[:,2]>11),.4,2.0); clean(has('ew left','ew low'),.66,1.45)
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
fin=fin.astype(np.float32); mod=np.asarray(mod,np.float32)
# ---- walls laid flat: where a bunk, the partition or a passer-by stood between the camera and the wall, the picture of it is taken off and the wall carried on from round it
def smooth_fill(R_,ok_,S):
    out_=R_*ok_[...,None]; w_=ok_.astype(np.float32); res=np.where(ok_[...,None]>0,R_,0); hav=ok_.copy().astype(np.float32); lay=[]
    for s_ in (64,32,16,8,4,2,1):
        b_=cv2.GaussianBlur(out_,(0,0),s_*S/10); k_=cv2.GaussianBlur(w_,(0,0),s_*S/10); lay.append((b_/np.maximum(k_,1e-5)[...,None],np.clip(k_/.35,0,1)**1.5))
    f_=lay[0][0]
    for b_,k_ in lay[1:]: f_=f_*(1-k_[...,None])+b_*k_[...,None]
    return f_
def flat(names,ax,lo,hi,holes=(),keep=(),soften=(),nosrc=(),S=10):
    t_=np.flatnonzero(np.isin(pid[yy,xx],[i for i,n in enumerate(parts) if n in names])); u_=P[t_,ax]; v_=P[t_,1]; W2,H2=int((hi-lo)*S)+2,int(33*S); ui=np.clip(((u_-lo)*S).astype(int),0,W2-1); vi=np.clip(((v_+17)*S).astype(int),0,H2-1); bs=np.maximum(lum(mod[t_]*A2[t_])[:,None]*det[t_],1e-5); r_=np.log(np.clip(fin[t_]/bs,1e-3,1e3)).astype(np.float32); n_=np.bincount(vi*W2+ui,minlength=W2*H2).reshape(H2,W2).astype(np.float32); R_=np.stack([np.bincount(vi*W2+ui,weights=r_[:,c],minlength=W2*H2).reshape(H2,W2) for c in range(3)],-1).astype(np.float32)/np.maximum(n_,1)[...,None]
    U,V=np.meshgrid((np.arange(W2)+.5)/S+lo,(np.arange(H2)+.5)/S-17); box=lambda b,e=.0: ((U>b[0]-e)&(U<b[1]+e)&(V>b[2]-e)&(V<b[3]+e)); bad=np.zeros((H2,W2),bool)
    for b in holes: bad|=box(b)
    for b in keep: bad&=~box(b)
    ok_=(n_>0)&~bad
    for b in tuple(keep)+tuple(nosrc): ok_&=~box(b,.3)
    F_=smooth_fill(R_,ok_.astype(np.float32),S); B_=cv2.GaussianBlur(bad.astype(np.float32),(0,0),.22*S); B_=np.where(bad,np.maximum(B_,.999*(cv2.erode(bad.astype(np.uint8),np.ones((3,3)))>0)),B_*1.2).clip(0,1); fl_=F_[vi,ui]; w_=B_[vi,ui][:,None]; nr=r_*(1-w_)+fl_*w_
    for b,sg in soften: G_=smooth_fill(R_,ok_.astype(np.float32),S); wk=(n_>0).astype(np.float32)*(~bad); G_=cv2.GaussianBlur(R_*wk[...,None],(0,0),sg*S)/np.maximum(cv2.GaussianBlur(wk,(0,0),sg*S),1e-3)[...,None]; k_=cv2.GaussianBlur((box(b)).astype(np.float32),(0,0),.5*S)[vi,ui][:,None]; nr=nr*(1-k_)+np.where(wk[vi,ui][:,None]>0,G_[vi,ui],fl_)*k_
    ch=np.abs(nr-r_).max(1)>1e-4; fin[t_[ch]]=np.clip(np.exp(nr[ch])*bs[ch],0,.62); print('  wall',names[0],'taken off',int((w_>.5).sum())); return t_,u_,v_
ww=('wall window','wall window b','wall window c'); flat(ww,0,-17.3,67.8,holes=[(-17.3,-10.3,-16.4,.6),(39.8,41.4,5.8,9.2),(4.35,5.6,5.7,9.)],soften=[((-17.3,5.4,-16.4,5.4),1.5),((51.2,67.8,-14.5,5),.9)])
flat(('wall back',),0,-17.3,67.8,holes=[(-.6,5.4,-14.5,5.6),(6.2,13.2,-5.3,-2.2),(-16.6,-12.6,-13,-9.4),(3,11,2.2,4)],nosrc=[(13.2,29.6,-17,11.5),(-17.4,-6.3,-17,16)]); flat(('wall end',),2,0,64.2,holes=[(0,26.6,-15,12.),(26,31,5,9.8),(22,33.5,-16,-9),(31.2,33.4,-9.5,-6)],keep=[(18.9,22.7,2.9,5.2)]); flat(('door leaf',),0,14.2,28.3,holes=[(14.2,17.3,-9,.2)])
# the strip of sun beside the door, with its edges
t_=np.flatnonzero(np.isin(pid[yy,xx],[parts.index('wall back')])); e_=lambda v,a,b,s: np.clip((v-a)/s+.5,0,1)*np.clip((b-v)/s+.5,0,1); k_=(e_(P[t_,0],6.8,20.,.35)*e_(P[t_,1]+(P[t_,0]-10)*.03,-4.65,-3.0,.22))[:,None]*.95; fin[t_]=fin[t_]*(1-k_)+k_*lin(np.array([244,206,140],np.float32)/255)*det[t_]/np.median(det[t_])
# the narrow panes over the windows: evening sky behind wired glass, a painted frame round them
for x0,x1 in((18.7,27.2),(41.9,50.4)):
    t_=np.flatnonzero(np.isin(pid[yy,xx],[i for i,n in enumerate(parts) if n in ww])&(P[:,0]>x0-1.2)&(P[:,0]<x1+1.2)&(P[:,1]>5.55)&(P[:,1]<9.4)); X_,Y_=P[t_,0],P[t_,1]; g_=np.clip((Y_-6.1)/2.3,0,1)[:,None]; sky=np.array([238,176,128],np.float32)*(1-g_)+np.array([247,222,196],np.float32)*g_; wr=np.minimum(np.abs(((X_*1.02+Y_)/.335)%1-.5),np.abs(((X_*1.02-Y_)/.335)%1-.5)); sky=sky*(.93+.14*noise(P[t_],1.4))[:,None]*(1-.16*(wr<.06))[:,None]
    pane=(e_(X_,x0,x1,.10)*e_(Y_,6.15,8.35,.10))[:,None]; rim=(e_(X_,x0-.55,x1+.55,.10)*e_(Y_,5.6,8.9,.10))[:,None]; fr_=lin(np.array([66,70,92],np.float32)/255)*(.8+.4*noise(P[t_],2.))[:,None]; q3=np.clip(1-np.minimum(np.minimum(X_-x0,x1-X_),np.minimum(Y_-6.15,8.35-Y_))/.35,0,1)[:,None]; c_=fin[t_]*(1-rim)+fr_*rim; fin[t_]=c_*(1-pane)+lin(sky/255)*(1-.45*q3)*pane
fin=fin.astype(np.float32)
for k_ in ('un','cap','cf','det','cor','A2','gg','W_','W','T_','order','Lm','away','part_','warm','bk','mb','od','sd','o','q'):
    globals().pop(k_,None)
import gc; gc.collect()
# the floor was filmed in many short looks, each in slightly different light: it keeps its grain, wear and drain, the light is evened out so no seams show
fl=np.where(np.isin(pw,[i for i,n in enumerate(parts) if n=='floor' or n.startswith('floor')])&(nn[:,1]>.8))[0]; print('  floor parts',[n for n in parts if n.startswith('floor')],len(fl))
if len(fl):
    u_=np.clip(((P[fl,0]+18)*16).astype(int),0,1375); v_=np.clip(((P[fl,2]+1)*16).astype(int),0,1055); n_=np.bincount(v_*1376+u_,minlength=1376*1056).astype(np.float32).reshape(1056,1376)
    gr=lambda val: np.stack([np.bincount(v_*1376+u_,weights=val[:,k],minlength=1376*1056).reshape(1056,1376) for k in range(3)],-1).astype(np.float32)/np.maximum(n_,1)[...,None]
    # the bunk's slippers were moved after the light was baked: their shadow goes with them
    M_=gr(mod[fl]); fz=(n_==0).astype(np.uint8); w0_=cv2.blur((1-fz).astype(np.float32),(3,3)); M_=np.where(fz[...,None]>0,cv2.blur(M_,(3,3))/np.maximum(w0_,.05)[...,None],M_).astype(np.float32); by,bx=slice(int((25.3+1)*16),int((30.4+1)*16)),slice(int((6.9+18)*16),int((14.2+18)*16)); hole=np.zeros(M_.shape[:2],np.uint8); hole[by,bx]=1; soft=(1-hole)*(n_>0); base=cv2.GaussianBlur(M_*soft[...,None],(0,0),40)/np.maximum(cv2.GaussianBlur(soft.astype(np.float32),(0,0),40),1e-4)[...,None]; ed=cv2.GaussianBlur(cv2.dilate(hole,np.ones((3,3))).astype(np.float32),(0,0),6)[...,None]; dark=cv2.GaussianBlur(np.where((hole[...,None]>0)&(M_.sum(-1,keepdims=True)>0),M_/np.maximum(base,1e-5),1).clip(.1,1.).astype(np.float32),(0,0),1.2); clean_=M_*(1-ed)+base*ed; mv=np.roll(np.roll(dark,int(-3.45*16),0),int(-1.7*16),1); I0=gr(fin[fl]); M_=clean_*mv; k0=gr(mod[fl]); k_=np.where(n_[...,None]>0,M_/np.maximum(k0,1e-5),1).clip(.05,20); mod=mod.copy(); mod[fl]=mod[fl]*k_[v_,u_]; fin[fl]=np.where((hole[v_,u_]>0)[:,None],fin[fl]*k_[v_,u_],fin[fl]); del I0
    I_=gr(fin[fl]); M_=gr(mod[fl]); ok=(n_>0).astype(np.float32); R_=I_/np.maximum(M_,1e-3); md=np.median(R_[ok>0],0); R_=np.where(ok[...,None]>0,R_,md)
    L_=np.log(np.clip(R_/md,.08,12)).astype(np.float32); near=np.stack([cv2.medianBlur(((np.clip(L_[...,k],-2.5,2.5)+2.5)*51).astype(np.uint8),101).astype(np.float32)/51-2.5 for k in range(3)],-1); sat=(L_-L_.mean(-1,keepdims=True)); bad=((np.abs(L_-near).max(-1)>.85)|(np.abs(sat).max(-1)>.42)).astype(np.uint8); bad=cv2.dilate(bad,np.ones((9,9)))
    w1=(ok*(1-bad))[...,None]; far_=lambda x,s: cv2.GaussianBlur(x*w1,(0,0),s)/np.maximum(cv2.GaussianBlur(w1[...,0],(0,0),s),1e-3)[...,None]; low=far_(L_,60)
    edge=np.stack([cv2.bilateralFilter(L_[...,k],0,.16,9) for k in range(3)],-1); grain=np.clip(cv2.GaussianBlur(L_-edge,(0,0),.6)*1.25+.35*(cv2.GaussianBlur(edge,(0,0),3)-cv2.GaussianBlur(edge,(0,0),26)).clip(-.35,.35),-.7,.6)*(1-cv2.GaussianBlur(bad.astype(np.float32),(0,0),3))[...,None]
    out_=np.exp(low+grain)*md; fin[fl]=np.clip(out_[v_,u_]*mod[fl],0,.6)
fs=srgb(np.clip(fin,0,1)); pp=pid[yy,xx]; q=np.isin(pp,[i for i,n in enumerate(parts) if n.startswith('lamp') and n.endswith('light')]); lx=np.min(np.abs(P[q][:,0][:,None]-np.array([4.35,24.15,43.95,63.75])[None]+np.array(0.)),1); tube_=np.maximum(np.exp(-((lx-.85)/.62)**2),np.exp(-((lx-2.55)/.62)**2)); gx=np.abs(((P[q][:,0]+.4)/.42)%1-.5); gz=np.abs((P[q][:,2]/.42)%1-.5); fs[q]=(np.array([.80,.86,.90])*(.60+.42*tube_)[:,None]*(1-.42*np.clip((np.maximum(gx,gz)-.36)/.10,0,1))[:,None]).clip(0,1); q=pp==parts.index('trees'); tr=cv2.imread('/tmp/c/trees.png')[...,::-1].astype(np.float32)/255; u=np.clip((P[q][:,2]-27)/35,0,.999)*tr.shape[1]; v=np.clip((14-P[q][:,1])/24,0,.999)*tr.shape[0]; fs[q]=tr[v.astype(int),u.astype(int)]
S_=np.zeros((N,N,3),np.float32); S_[yy,xx]=fs; cv_=used.astype(np.float32); out=S_.copy()
for r in (1,2,4,8): b_=cv2.GaussianBlur(out*cv_[...,None],(0,0),r); w_=cv2.GaussianBlur(cv_,(0,0),r); f_=(cv_==0)&(w_>1e-3); out[f_]=(b_/np.maximum(w_,1e-4)[...,None])[f_]; cv_=np.maximum(cv_,f_.astype(np.float32))
im=(np.clip(out,0,1)*255+.5).astype(np.uint8); dm=np.zeros((N,N),np.uint8); q_=np.isin(pp,[i for i,n in enumerate(parts) if n.startswith(('door','wall back'))]); dm[yy[q_],xx[q_]]=1; q_=np.isin(pp,[i for i,n in enumerate(parts) if n.startswith('door')]); dm[yy[q_],xx[q_]]=2; med=cv2.medianBlur(im,13); d_=(im.astype(np.int16)-med).min(-1); ln=((d_>np.where(dm==2,3,9))&(dm>0)).astype(np.uint8); n9,l9,st9,_=cv2.connectedComponentsWithStats(cv2.dilate(ln,np.ones((3,3)))); keep_=np.zeros(n9,bool); keep_[1:]=(np.maximum(st9[1:,2],st9[1:,3])>22)&(st9[1:,4]<.35*st9[1:,2]*st9[1:,3]+8*np.maximum(st9[1:,2],st9[1:,3])); lm=cv2.dilate((keep_[l9]).astype(np.uint8),np.ones((3,3)))>0; im[lm&(dm>0)]=med[lm&(dm>0)]; print('  thin lines of the button prompt taken off the door and wall:',int(lm.sum()))      # the prompt's frame was in the recording
from PIL import Image; Image.fromarray(im).save('/home/claude/playback/web/lab/w3d/atlas.webp',quality=86,method=4)
sh=np.zeros((N,N),np.float32); sh[yy,xx]=share; c1=used.astype(np.float32); a1=cv2.resize(sh*c1,(1024,1024),interpolation=cv2.INTER_AREA); b1=cv2.resize(c1,(1024,1024),interpolation=cv2.INTER_AREA); a2=cv2.GaussianBlur(a1,(0,0),2); b2=cv2.GaussianBlur(b1,(0,0),2); sh=np.where(b1>.1,a1/np.maximum(b1,1e-3),a2/np.maximum(b2,1e-3)); Image.fromarray((np.clip(sh,0,1)*255).astype(np.uint8)).save('/home/claude/playback/web/lab/w3d/share.webp',quality=80)
import os; print('sheet',os.path.getsize('/home/claude/playback/web/lab/w3d/atlas.webp')//1024,'KB, %.0fs'%(time.time()-t0)); cv2.imwrite('/tmp/c/atlas.jpg',cv2.resize(im,(1600,1600),interpolation=cv2.INTER_AREA)[...,::-1],[1,88])
