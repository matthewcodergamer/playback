# asm.py: puts the two sheets together: sharp pictures where there are any, last version's cleaned colours where people sat or nothing was filmed
import sys; sys.path.insert(0,'/tmp/v4'); import numpy as np,cv2,json,time
from scipy.spatial import cKDTree as KD
t0=time.time(); N=4096; t=np.load('/tmp/v4/tex.npz'); f=np.load('/tmp/v4/f_things.npz'); q=np.load('/tmp/v4/coarse.npz'); m=np.load('/tmp/v4/mesh.npz',allow_pickle=True); PN=[str(a) for a in m['parts']]; MT=[str(a) for a in m['mats']]
I,S,T,P,isl,ou=t['I'],t['S'],t['T'],t['P'],t['isl'],t['ou']; part=m['part'][T]; mat=m['mat'][T]; c=f['c'].astype(np.float32)/170; seen=f['seen'].copy(); near=f['near']; tc=q['tc']; nc=len(tc); cnt=q['cnt'][:nc]; ref=np.exp(np.nan_to_num(q['ref'][:nc],nan=-9))-.012
old=cv2.imread('/tmp/g/old_atlas.png'); 
if old is None:
    from PIL import Image; old=np.array(Image.open('/home/claude/playback/web/lab/w3d/atlas.webp').convert('RGB'))[...,::-1]; cv2.imwrite('/tmp/g/old_atlas.png',old)
old=old[...,::-1]; has=ou[:,0]>=0; O=np.zeros_like(c); a=np.flatnonzero(has)
for k in range(0,len(a),4000000):
    b=a[k:k+4000000]; r=(len(b)+999)//1000; mx=np.full(r*1000,-5,np.float32); my=mx.copy(); mx[:len(b)]=ou[b,0]*N-.5; my[:len(b)]=(1-ou[b,1])*N-.5; O[b]=cv2.remap(old,mx.reshape(r,1000),my.reshape(r,1000),cv2.INTER_LINEAR).reshape(-1,3)[:len(b)].astype(np.float32)/255
# how the last version's brightness relates to the pictures, piece by piece
oc=O[tc]; hc=has[tc]&(oc.sum(1)>.03)&(cnt>1); lr=np.log(np.maximum(ref,.012)/np.maximum(oc,.012)); K0=np.median(lr[hc],0); print('last version -> pictures',np.exp(K0).round(3)); d=lr-K0; nI=isl.max()+1; ci=isl[tc]; pc=part[tc]
KP=np.tile(K0,(len(PN),1))
for p in range(len(PN)):
    k=hc&(pc==p)&(np.abs(d).max(1)<.7)
    if k.sum()>40: KP[p]=K0+np.median(d[k],0)*.8
d=lr-KP[pc]; warm=(d[:,0]-d[:,2]); chroma=np.abs(d-d.mean(1,keepdims=True)).max(1); lum=d.mean(1)
name=np.array(PN)[pc]; soft=np.char.startswith; body=np.zeros(nc,bool)
for w in ('b0 blanket','b1 blanket','b2 blanket','b0 matt','b1 matt','b2 matt','b0 pillow','b1 pillow','b2 pillow','table','b1 front','b2 front','b1 ladder','b2 ladder','b1 rung','b2 rung','b1 side','b2 side','b1 post','b2 post','stool','towel 1','storage','base','panel','bracket','desk side','clog'): body|=soft(name.astype(str),w)
bad=hc&(cnt>0)&(((warm>.42)&(chroma>.26))|(lum>.85)|(chroma>.62)|((lum<-1.1)))&(body|(chroma>.75))
wood=soft(name.astype(str),('b0')); bad&=~(wood&(P[tc][:,2]<9))
# painted steel, wool, towelling, pillows: what they look like at this place and turned this way, by the middle of many neighbours; anything else on them is a person or a thing that stood in front
Pn,Nc=P[tc],t['N'][tc]; KEEP=np.ones(nc,np.float32); F=np.exp(np.log(np.maximum(oc,.012))+KP[pc]); lumr=ref@np.array([.3,.55,.15]); st_=lambda *w: np.logical_or.reduce([soft(name.astype(str),q_) for q_ in w]); satr=(ref.max(1)-ref.min(1))/np.maximum(ref.max(1),.03); warmr=ref[:,0]/np.maximum(ref[:,2],.02)
steel=st_('b0','b1','b2')&~st_('b0 bl','b1 bl','b2 bl','b0 ma','b1 ma','b2 ma','b0 pi','b1 pi','b2 pi'); wool=st_('b0 bl','b1 bl','b2 bl'); tow=st_('towel 1'); pil=st_('b0 pi','b1 pi','b2 pi','b0 ma','b1 ma','b2 ma'); tab=st_('table')&~st_('table book','table cup','table paper'); sto=st_('stool'); pan=st_('panel','bracket','post','shelf edge')&~st_('panel far'); bad&=~(st_('desk','book','books','towel desk','snack','door','ledge')); bas=st_('base'); doo=st_('door','obs')&~st_('door glass','obs glass'); lat=st_('desk side','desk top','desk end','desk front')
for nm_,k_,flt,sp,lo_,hi_ in (('steel',steel,(satr<.62)&(lumr<.7)&(warmr<2.3)&~((ref[:,1]>ref[:,2]*1.12)&(ref[:,1]>ref[:,0]*.97)),(2.6,1.3),.30,.62),('wool',wool,(warmr<1.55)&(warmr>.9)&(lumr<.38)&(satr<.40),(4.,.9),.32,.62),('towel',tow&~st_('towel 12'),(satr<.30)&(lumr>.17)&(warmr>.93),(2.2,.35),.30,.60),('towel 12',st_('towel 12'),(satr<.30)&(lumr>.24)&(warmr>.9),(9.,.15),.12,.35),('pillow',pil,(satr<.45)&(warmr<1.6)&(lumr<.6),(3.5,.9),.45,.85),('table',tab,(ref[:,2]>ref[:,0]*1.05),(5.,1.2),.30,.6),('stool',sto,(ref[:,2]>ref[:,0]*1.05),(2.5,1.2),.12,.30),('base',bas,(lumr<.22)&(satr<.5),(6.,.8),.25,.5),('door',doo,(ref[:,2]>ref[:,0]*1.12)&(satr<.62),(3.,1.2),.22,.42),('panel',pan,(satr<.5)&(warmr<1.12)&(lumr<.45),(3.,1.2),.28,.55)):
    a_=np.flatnonzero(k_); g_=a_[(flt&(cnt>1))[a_]]; X_=lambda z: np.c_[Pn[z]/sp[0],Nc[z]*sp[1]]
    if len(g_)<200: continue
    _,j=KD(X_(g_)).query(X_(a_),k=60,workers=-1); fl_=np.median(ref[g_][j],axis=1); F[a_]=fl_; dv=np.abs(np.log(np.maximum(ref[a_],.012))-np.log(np.maximum(fl_,.012))).max(1); ke=np.clip((hi_-dv)/(hi_-lo_),0,1)*(cnt[a_]>0)
    sunny=(Pn[a_,2]<10.5)&(Pn[a_,0]<20)&(np.abs(lr[a_]-KP[pc[a_]]).max(1)<.35)&(lumr[a_]>.3); ke=np.where(sunny,1,ke); KEEP[a_]=ke; bad[a_]=False; print('  %-7s'%nm_,len(a_),'samples',len(g_),'replaced %.2f'%(1-ke).mean())
# grow a little inside the same piece
x,y=I%N,I//N; ck=(ci.astype(np.int64)*700+(y[tc]//6))*700+x[tc]//6; od=np.argsort(ck); cks=ck[od]
def cell(i,cx,cy): k=(i.astype(np.int64)*700+cy)*700+cx; a=np.minimum(np.searchsorted(cks,k),len(cks)-1); return np.where(cks[a]==k,od[a],-1)
b=bad.astype(np.float32); cx,cy=x[tc]//6,y[tc]//6
nb=[cell(ci,cx+a,cy+e) for a,e in ((1,0),(-1,0),(0,1),(0,-1))]
s=b.copy(); 
for z in nb: s+=np.where(z>=0,b[z],0)
bad&=s>=2.5; b=bad.astype(np.float32)
for it in range(3):
    s=b.copy()
    for z in nb: s=np.maximum(s,np.where(z>=0,b[z],0)*.999)
    b=s if it<2 else (b+s)/2
b=np.maximum(b,1-KEEP); s=b.copy(); n_=np.ones(nc)
for z in nb: s+=np.where(z>=0,b[z],0); n_+=z>=0
b=np.maximum(b*.6+.4*s/n_,np.where(b>.9,1,0)); drop=b[near]; print('pieces of people taken out',int(bad.sum()),'of',nc,[(n,int(bad[pc==PN.index(n)].sum())) for n in ('b1 blanket','table','b0 blanket','b2 blanket','b1 front top','desk side')]); w=np.where(seen,1-np.clip(drop,0,1),0).astype(np.float32); del drop
fb=np.clip(O*np.exp(KP[part]).astype(np.float32),0,1.45); okf=has&(O.sum(1)>.02); knn=(steel|wool|tow|pil|tab|sto|pan|bas|doo)[near]; 
def smoothly(ix,val):     # a value kept per small cell, read between the cells of the same piece
    fx=(x[ix]+.5)/6-.5; fy=(y[ix]+.5)/6-.5; i0=np.floor(fx).astype(np.int64); j0=np.floor(fy).astype(np.int64); fx=(fx-i0).astype(np.float32); fy=(fy-j0).astype(np.float32); num=np.zeros((len(ix),3),np.float32); den=np.zeros(len(ix),np.float32)
    for a_,b_,q_ in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)): j=cell(isl[ix],i0+a_,j0+b_); o_=j>=0; num[o_]+=val[j[o_]]*q_[o_,None]; den[o_]+=q_[o_]
    return np.where((den>1e-3)[:,None],num/np.maximum(den,1e-3)[:,None],val[near[ix]])
kn=np.flatnonzero(knn); fb[kn]=np.maximum(np.concatenate([smoothly(kn[q_:q_+3000000],F.astype(np.float32)) for q_ in range(0,len(kn),3000000)]),0); w_s=np.concatenate([smoothly(np.arange(q_,min(q_+3000000,len(I))),np.repeat(b[:,None],3,1).astype(np.float32))[:,0] for q_ in range(0,len(I),3000000)]); w=np.where(seen,1-np.clip(w_s,0,1),0).astype(np.float32); okf|=knn
# never filmed and new: the look of the nearest filmed place on the same thing, else on the same material
un=np.flatnonzero((~okf)&(w<.99)); good=np.flatnonzero((cnt>0)&~bad); print('without any colour',len(un))
from collections import defaultdict
bypart=np.argsort(part[un],kind='stable'); up=part[un][bypart]; st=np.flatnonzero(np.r_[True,np.diff(up)>0]); en=np.r_[st[1:],len(up)]
for a_,b_ in zip(st,en):
    p=up[a_]; e=un[bypart[a_:b_]]; g=good[pc[good]==p]; src=g if len(g)>=12 else good[mat[tc[good]]==mat[e[0]]]
    if len(src)<4: fb[e]=.12; continue
    if len(src)>40000: src=src[::len(src)//40000+1]
    sub=e[::9] if len(e)>20000 else e; dd,j=KD(P[tc[src]]).query(P[sub],k=min(12,len(src)),workers=-1); wv=1/(dd**2+.05); v=(ref[src][j]*wv[...,None]).sum(1)/wv.sum(1)[:,None]
    if len(g)<12: v*=.6
    fb[e]=np.repeat(v,9,0)[:len(e)] if len(e)>20000 else v
k=np.isin(part,[i for i,n in enumerate(PN) if n=='panel far']); y_=np.clip((P[k,1]+12)/15,0,1)[:,None]; zz=np.clip((P[k,2]-44.5)/19.4,0,1)[:,None]; fb[k]=np.array([.24,.35,.46],np.float32)*(.62+.52*y_)*(1.06-.16*zz); w[k]=0
k=np.isin(part,[i for i,n in enumerate(PN) if n.startswith('top frame')]); fb[k]=np.array([.115,.125,.172],np.float32); w[k]=0
k=np.isin(part,[i for i,n in enumerate(PN) if n.startswith('towel 12')]); f_=np.sin(P[k,0]*4.1+.5*np.sin(P[k,1]*.5))*.6+.4*np.sin(P[k,0]*9.3+1+.3*P[k,1]); fb[k]*=(1.02+.20*f_)[:,None]; w[k]=0
k=np.isin(part,[i for i,n in enumerate(PN) if (n.startswith('lamp') and 'frame' in n) or n=='conduit']); fb[k]=np.array([.085,.09,.105],np.float32); w[k]=0
k=np.isin(part,[i for i,n in enumerate(PN) if n.startswith('bag') and 'cord' in n]); fb[k]=np.array([.40,.375,.33],np.float32)*(.80+.20*np.clip((P[k,1]+3)/5,0,1))[:,None]*np.where((P[k,0]<8)&(P[k,1]<-1),1.5,1.)[:,None]; w[k]=0
import crossword; k=np.isin(part,[i for i,n in enumerate(PN) if n.startswith('crossword')]); fb[k]=crossword.page(P[k]); w[k]=0
rp=np.load('/tmp/v4/repair.npz'); fb[rp['ix']]=rp['c']; w[rp['ix']]=0
pk=np.load('/tmp/v4/picks.npz'); ix=pk['ix']; ca=pk['a'].astype(np.float32)[:,None]; pn_=np.array(PN)[part[ix]].astype(str); bl_=np.char.find(pn_,'blanket')>=0; bed=np.where(np.char.startswith(pn_,'b0'),11.05,np.where(np.char.startswith(pn_,'b1'),28.95,52.6)); X_,Z_,Y_=P[ix,0],P[ix,2],P[ix,1]; g_=lambda d,p,w_: np.exp(-((((d/p+.5)%1-.5)*p)/w_)**4)
wv=.10*np.sin(Z_*.9+X_*.3)+.07*np.sin(X_*1.3+Z_*.5); drop=np.where(np.char.endswith(pn_,'low'),-9.6,.9)-Y_; e_=np.clip(drop,0,3); ln=np.maximum(g_(X_-bed+wv+e_*.6,3.25,.11),g_(Z_-21.0+wv+.05*np.sin(X_*2.1),2.85,.10)); chk=(1+.34*ln)[:,None]*np.array([1.,.985,.96],np.float32)**ln[:,None]      # the check of the blankets goes on where somebody lay on it
for q_ in np.unique(pn_[bl_]):     # the filled-in part as bright as what was seen of the same blanket
    k_=np.flatnonzero((pn_==q_)&(ca[:,0]>.9)); 
    if len(k_)>2000: r_=np.exp(np.clip(np.median(np.log(np.maximum(pk['c'][k_].astype(np.float32),.01))-np.log(np.maximum(fb[ix[k_]],.01)),0),-.9,.5)); fb[ix[pn_==q_]]*=r_; print('  ',q_,r_.round(2))
fb[ix]=pk['c'].astype(np.float32)*ca+np.where(bl_[:,None],fb[ix]*chk,fb[ix])*(1-ca); hard=np.char.startswith(pn_,'stool')|np.char.startswith(pn_,'clog'); w[ix]=np.where(hard,w[ix]*(1-ca[:,0]),0); fb[ix]=np.where(hard[:,None]&(ca>1e-3),pk['c'].astype(np.float32),fb[ix])
out=c*w[:,None]+fb*(1-w[:,None]); wm=w; print('colours %.0fs'%(time.time()-t0))
SA=np.zeros((2,N*N,3),np.uint8); cv=np.zeros((2,N*N),np.uint8)
for s in (0,1): k=S==s; SA[s][I[k]]=np.clip(out[k]*255*.8+.5,0,255); cv[s][I[k]]=1
np.save('/tmp/v4/wm.npy',(wm*255).astype(np.uint8))
SA=SA.reshape(2,N,N,3); cv=cv.reshape(2,N,N)
SH=json.load(open('/tmp/v4/shell2.json'))
import shellfix,cards; DONE={}
for n,s in SH.items():
    im=shellfix.fix(n,s) if not n.startswith('art') else shellfix.art(n,s,DONE); im=cards.paint(im,s) if n=='win' else im;  DONE[n]=(im,s); h,wd=im.shape[:2]; x0,y0=[int(round(v)) for v in s['o']]; h=min(h,N-y0); wd=min(wd,N-x0); SA[1,y0:y0+h,x0:x0+wd]=np.clip(im[:h,:wd]*255*.8+.5,0,255); cv[1,y0:y0+h,x0:x0+wd]=1
cards.cards(SA,cv)
# colour runs a little over the edges so that small sizes stay clean
for s in (0,1):
    im=SA[s]; k=cv[s].copy()
    for r in (3,3,5,9,17,33): b=cv2.blur(im*k[...,None],(r,r)).astype(np.float32); a=cv2.blur(k.astype(np.float32),(r,r)); e=(k==0)&(a>1e-3); im[e]=np.clip(b[e]/a[e][:,None],0,255); k[e]=1
    cv2.imwrite('/tmp/v4/sheet%d.png'%s,im[...,::-1],[16,1])
print('sheets %.0fs'%(time.time()-t0))
