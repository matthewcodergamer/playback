# fine.py: the finished sheets. For every texel the sharpest picture that agrees with the middle colour; broad tones from the middle colour, so no borders between pictures show
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; from shellpull import surf; from coarse import goodframes,scene,LO,NR; import json,time,gc
t0=time.time(); N=4096; SC=.8; SH=json.load(open('/tmp/v4/shell2.json')); q=np.load('/tmp/v4/coarse.npz'); G,names,off,K,ref,cnt=q['G'],[str(a) for a in q['names']],q['off'],[str(a) for a in q['K']],q['ref'],q['cnt']; tc=q['tc']; o_=np.r_[0,np.cumsum(off)]; SL={k:slice(o_[i],o_[i+1]) for i,k in enumerate(K)}
Z=goodframes(); nF=len(names); fs=np.array(Z['s'],np.float32); gain=np.exp(G).astype(np.float32)
dev=np.load('/tmp/v4/dev.npy',mmap_mode='r'); cw=np.load('/tmp/v4/cw.npy',mmap_mode='r')
FORCE={'back':[('m_0067',-16.6,-8.5,-13.3,-2.6),('m_0062',-16.6,-8.5,-13.3,-2.6)],'artL':[('m_0068',15.8,30.7,-4.4,6.4),('m_0067',15.8,30.7,-4.4,6.4),('m_0063',15.8,30.7,-4.4,6.4)],'artE':[('d_0011',56,63,-3,6),('0983',56,63,-3,6)],'artK':[('m_0291',11.3,20.6,2.8,7.6),('m_0200',5.5,21,2,11.3),('m_0199',5.5,21,2,11.3)],'artB':[('d_0012',46,66,-4.3,4.1),('d_0011',46,66,-4.3,4.1),('1007',46,66,-4.3,4.1)]}
m,pos=scene(); zb=np.zeros(1920*1080,np.float32)
def load(i): im=np.ascontiguousarray(cv2.imread(str(Z['p'][i]))[...,::-1]); H,W=im.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W,W/2,H/2].astype(np.float32); cz=cam.copy(); cz[12:]*=1920/W; L.depth(len(pos),fp(pos),fp(cz),1920,1080,fp(zb),None); return im,cam,np.ascontiguousarray(Z['m'][i])
def look(i,I,P,Nn,sz,ok=None): im,cam,k=I; M=len(P); w=np.zeros(M,np.float32); c=np.zeros((M,3),np.uint8); g=np.ascontiguousarray(np.array(Z['G'][i],np.float32)*gain[i]); o=np.array(Z['O'][i],np.float32); L.look(ctypes.c_long(M),fp(P),fp(Nn),fp(sz),fp(cam),im.shape[1],im.shape[0],fp(im),fp(k if ok is None else ok),fp(zb),1920,1080,fp(g),fp(o),1,fp(w),fp(c)); return w,c
def conf(z): return np.where(np.isfinite(ref[z][:,:1]),np.exp(np.nan_to_num(ref[z]))-.012,0)
def finish_shell():
    out={}; J={}
    for n,s in ((n,s) for n,s in SH.items() if len(sys.argv)<3 or n in sys.argv[2].split(',')):
        X,U,V=surf(s,s['S']); h,wd=X.shape[:2]; lh,lw=s['lshape']; z=SL[n]; sc=np.asarray(cw[:,z],np.float32)*np.exp(-(np.asarray(dev[:,z],np.float32)/.15)**2)*fs[:,None]; sc=sc.reshape(nF,lh,lw)
        for i in range(nF): 
            if sc[i].max()>0: sc[i]=cv2.GaussianBlur(sc[i],(0,0),LO(n)*.8)*(sc[i]>0)
        # the picture whose name is forced for this place wins there
        for r,(k,u0,u1,v0,v1) in enumerate(FORCE.get(n,[])):
            i=names.index(k); lo=LO(n); uu=np.arange(lw)/lo+s['u'][0]; vv=s['v'][1]-np.arange(lh)/lo; b=((uu>u0)&(uu<u1))[None]&((vv>v0)&(vv<v1))[:,None]; sc[i]=np.where(b&(np.asarray(cw[i,z],np.float32).reshape(lh,lw)>1e-4)&((np.asarray(dev[i,z],np.float32).reshape(lh,lw)<.6)|(n=='back')),1e3/(1+r)**4,sc[i])
        J[n]=dict(X=X.reshape(-1,3),pick=sc.argmax(0),best=sc.max(0),w=np.zeros(h*wd,np.float32),c=np.zeros((h*wd,3),np.uint8),p=np.full(h*wd,-1,np.int16),hw=(h,wd),lhw=(lh,lw)); del sc
    for i in range(nF):
        need=[n for n in J if ((J[n]['pick']==i)&(J[n]['best']>0)).any()]
        if not need: continue
        I=load(i)
        for n in need:
            j=J[n]; h,wd=j['hw']; g=cv2.resize(((j['pick']==i)&(j['best']>0)).astype(np.float32),(wd,h),interpolation=cv2.INTER_LINEAR).ravel(); a=np.flatnonzero(g>.02); w,c=look(i,I,np.ascontiguousarray(j['X'][a]),np.ascontiguousarray(np.broadcast_to(np.array(NR[n],np.float32),(len(a),3))),np.full(len(a),1/SH[n]['S'],np.float32)); d=cv2.resize(np.asarray(dev[i,SL[n]],np.float32).reshape(j['lhw']),(wd,h),interpolation=cv2.INTER_LINEAR).ravel()[a]; w=np.where((d<.7)|(names[i] in [q_[0] for q_ in FORCE.get(n,[])]),w,0)*g[a]; k=w>j['w'][a]; a=a[k]; j['w'][a]=w[k]; j['c'][a]=c[k]; j['p'][a]=i
    for n,j in J.items():
        h,wd=j['hw']; lh,lw=j['lhw']; S=SH[n]['S']; r=conf(SL[n]).reshape(lh,lw,3).astype(np.float32); ok=(cnt[SL[n]].reshape(lh,lw)>0).astype(np.float32); 
        for k_,u0,u1,v0,v1 in FORCE.get(n,[])[::-1] if n=='back' else []:    # here the light itself comes from the named picture (nobody stood in the sun)
            i=names.index(k_); Xc,Uc,Vc=surf(SH[n],LO(n)); wc,cc=look(i,load(i),np.ascontiguousarray(Xc.reshape(-1,3)),np.ascontiguousarray(np.broadcast_to(np.array(NR[n],np.float32),(lh*lw,3))),np.full(lh*lw,1/LO(n),np.float32)); q_=(wc.reshape(lh,lw)>0)&(Uc>u0)&(Uc<u1)&(Vc>v0)&(Vc<v1); r[q_]=cc.reshape(lh,lw,3)[q_].astype(np.float32)/170; ok[q_]=1
        for t in (1.5,4,12,40): b=cv2.GaussianBlur(r*ok[...,None],(0,0),t); k=cv2.GaussianBlur(ok,(0,0),t); r=np.where((ok>0)[...,None],r,np.where((k>.02)[...,None],b/np.maximum(k,1e-4)[...,None],0)); ok=np.maximum(ok,(k>.02))
        R=cv2.resize(r,(wd,h),interpolation=cv2.INTER_LINEAR); c=j['c'].reshape(h,wd,3).astype(np.float32)/170; p=j['p'].reshape(h,wd); D=np.ones((h,wd,3),np.float32); sg=1.1*S
        for i in np.unique(p[p>=0]):
            k=(p==i).astype(np.float32); y,x=np.nonzero(k); q_=int(3*sg); a=(slice(max(0,y.min()-q_),y.max()+q_),slice(max(0,x.min()-q_),x.max()+q_)); K_=k[a]; e=lambda I_: cv2.resize(cv2.GaussianBlur(cv2.resize(I_,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),(0,0),sg/4),(K_.shape[1],K_.shape[0]),interpolation=cv2.INTER_LINEAR); bw=np.maximum(e(K_),1e-3)[...,None]; lo=e(c[a]*K_[...,None])/bw; lr=e(R[a]*K_[...,None])/bw; D[a]=np.where(K_[...,None]>0,c[a]/np.maximum(lo,.01)*lr,D[a])
        out[n]=(np.where((p>=0)[...,None],D,R),p>=0,R); cv2.imwrite('/tmp/v4/f_%s.jpg'%n,np.clip(out[n][0]*255*1.25,0,255).astype(np.uint8)[...,::-1],[1,92]); np.savez('/tmp/v4/f_%s.npz'%n,c=np.clip(out[n][0]*170,0,255).astype(np.uint8),ok=p>=0,low=np.clip(R*170,0,255).astype(np.uint8)); print(n,'%.0fs'%(time.time()-t0),flush=True)
def finish_things():
    t=np.load('/tmp/v4/tex.npz'); P,Nn,sz,isl,I_=t['P'],t['N'],t['sz'],t['isl'],t['I']; S_=t['S']; M=len(P); nI=int(isl.max())+1; z=SL['things']; ci=isl[tc]; lr=conf(z); st=6
    key=lambda i,x,y: (i.astype(np.int64)*700+y)*700+x
    x,y=I_%N,I_//N; ck=key(ci,x[tc]//st,y[tc]//st); od=np.argsort(ck); cks=ck[od]
    def cell(i,cx,cy): k=key(i,cx,cy); a=np.searchsorted(cks,k); a=np.minimum(a,len(cks)-1); return np.where(cks[a]==k,od[a],-1)
    near=cell(isl,x//st,y//st).astype(np.int32); fi=np.full(nI,-1,np.int64); fi[ci]=np.arange(len(ci)); near=np.where(near<0,fi[isl],near).astype(np.int32)      # the coarse point that speaks for this texel
    sc=np.asarray(cw[:,z],np.float32)*np.exp(-(np.asarray(dev[:,z],np.float32)/.17)**2)*fs[:,None]; B=np.stack([np.bincount(ci,sc[i],nI) for i in range(nF)]).astype(np.float32); B=(B/np.maximum(B.max(0),1e-9))**1.4
    w1=np.zeros(M,np.float32); w2=np.zeros(M,np.float32); c1=np.zeros((M,3),np.uint8); c2=np.zeros((M,3),np.uint8); print('things ready %.0fs'%(time.time()-t0),flush=True)
    for i in range(nF):
        a=np.flatnonzero((sc[i][near]>1e-6)&(B[i][isl]>1e-4)); 
        if len(a)<50: continue
        w,c=look(i,load(i),np.ascontiguousarray(P[a]),np.ascontiguousarray(Nn[a]),np.ascontiguousarray(sz[a])); d=np.asarray(dev[i,z],np.float32)[near[a]]; v=w*np.exp(-(d/.17)**2)*fs[i]*(.02+B[i][isl[a]]); k=v>w1[a]; b=a[k]; w2[b]=w1[b]; c2[b]=c1[b]; w1[b]=v[k]; c1[b]=c[k]; k2=(~k)&(v>w2[a]); b=a[k2]; w2[b]=v[k2]; c2[b]=c[k2]
        if i%40==39: print(i+1,'%.0fs'%(time.time()-t0),flush=True)
    r_=np.clip(w2/np.maximum(w1,1e-9),0,1)**5; r_=(r_/(1+r_))[:,None].astype(np.float32); c=(c1*(1-r_)+c2*r_)/170; seen=w1>0; del c1,c2,r_,w2; gc.collect()
    # bring the broad tones onto the middle colour, cell by cell inside each piece
    nc=len(tc); w_=np.bincount(near[seen],minlength=nc).astype(np.float32); av=np.stack([np.bincount(near[seen],c[seen,k],nc) for k in range(3)],1)/np.maximum(w_,1)[:,None]; good=(w_>0)&(cnt[z]>0); rho=np.where(good[:,None],np.log(np.maximum(lr,.012)/np.maximum(av,.012)),0).clip(-1.2,1.2); wt=good*np.minimum(w_/20,1.)
    cx,cy=x[tc]//st,y[tc]//st; nb=[cell(ci,cx+a,cy+b) for a,b in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1))]
    for it in range(6):
        s=rho*wt[:,None]; W=wt.copy(); 
        for q_ in nb: ok=q_>=0; s[ok]+=(rho*wt[:,None])[q_[ok]]; W[ok]+=wt[q_[ok]]
        rho=np.where((W>0)[:,None],s/np.maximum(W,1e-6)[:,None],rho); wt=np.maximum(wt,(W>0)*.3)
    fx=(x+.5)/st-.5; fy=(y+.5)/st-.5; ix=np.floor(fx).astype(np.int64); iy=np.floor(fy).astype(np.int64); fx=(fx-ix).astype(np.float32); fy=(fy-iy).astype(np.float32); num=np.zeros((M,3),np.float32); den=np.zeros(M,np.float32); rho=rho.astype(np.float32)
    for a,b,wq in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)): j=cell(isl,ix+a,iy+b); ok=j>=0; num[ok]+=rho[j[ok]]*wq[ok,None]; den[ok]+=wq[ok]
    rr=np.where((den>1e-3)[:,None],num/np.maximum(den,1e-3)[:,None],rho[near]); c=np.where(seen[:,None],c*np.exp(rr),0); np.savez('/tmp/v4/f_things.npz',c=np.clip(c*170,0,255).astype(np.uint8),seen=seen,near=near,w=w1.astype(np.float16)); print('things done %.0fs'%(time.time()-t0),'seen %.2f'%seen.mean())
    A=np.zeros((N,N,3),np.uint8); k=(S_==0)&seen; A.reshape(-1,3)[I_[k]]=np.clip(c[k]*255*1.25,0,255); cv2.imwrite('/tmp/v4/f_things.jpg',A[...,::-1],[1,88])
def finish_art():
    # posters, notices and drawings: whole pictures, no patchwork; the first in the list that shows a spot gives it
    A={'artL':[('m_0068',15.8,30.7,-4.4,4.15),('m_0067',15.8,30.7,-4.4,4.4),('m_0063',15.8,30.7,-4.4,4.4),('m_0062',15.8,30.7,-4.4,4.7),('m_0060',15.8,30.7,-4.4,5)],'artE':[('d_0011',55,64,-3,6)],'artK':[('m_0291',12.2,21.3,2.1,7.05),('m_0200',5.5,21.3,2,11.3),('m_0199',5.5,21.3,2,11.3)],'artB':[('d_0012',46,66,-4.3,4.1)]}
    for n,fr in A.items():
        s=SH[n]; X,U,V=surf(s,s['S']); h,wd=X.shape[:2]; Xf=np.ascontiguousarray(X.reshape(-1,3)); Nn=np.ascontiguousarray(np.broadcast_to(np.array(NR[n],np.float32),(h*wd,3))); lh,lw=s['lshape']; r=conf(SL[n]).reshape(lh,lw,3).astype(np.float32); ok=(cnt[SL[n]].reshape(lh,lw)>0).astype(np.float32); acc=np.zeros((h,wd,3),np.float32); wt=np.zeros((h,wd),np.float32); S=s['S']
        for t in (1.5,4,12,40): b=cv2.GaussianBlur(r*ok[...,None],(0,0),t); k=cv2.GaussianBlur(ok,(0,0),t); r=np.where((ok>0)[...,None],r,np.where((k>.02)[...,None],b/np.maximum(k,1e-4)[...,None],0)); ok=np.maximum(ok,(k>.02))
        R=cv2.resize(r,(wd,h),interpolation=cv2.INTER_LINEAR)
        for k_,u0,u1,v0,v1 in fr:
            i=names.index(k_); I=load(i); one=np.full((540,960),255,np.uint8)
            if n=='artL': one=I[2]
            w,c=look(i,I,Xf,Nn,np.full(h*wd,1/S,np.float32),one); w=w.reshape(h,wd); c=c.reshape(h,wd,3).astype(np.float32)/170; m_=((w>0)&(U>u0)&(U<u1)&(V>v0)&(V<v1)).astype(np.uint8); a=np.clip((cv2.distanceTransform(cv2.copyMakeBorder(m_,1,1,1,1,cv2.BORDER_REPLICATE),cv2.DIST_L2,5)[1:-1,1:-1]-2)/(S*.35),0,1)
            # tone of this picture brought onto the middle colour, only very broadly
            f=8; bl=lambda a_: cv2.resize(cv2.GaussianBlur(cv2.resize(a_,(wd//f,h//f),interpolation=cv2.INTER_AREA),(0,0),S*2.2/f),(wd,h),interpolation=cv2.INTER_LINEAR); kk=(m_>0).astype(np.float32); q=np.clip(bl(R*kk[...,None])/np.maximum(bl(c*kk[...,None]),.01),.5,2.); c=c*q
            x=a*(1-wt); acc+=c*x[...,None]; wt+=x
        rest=1-wt; blk=np.ones((h,wd),np.float32); out=acc+R*rest[...,None]; np.savez('/tmp/v4/f_%s.npz'%n,c=np.clip(out*170,0,255).astype(np.uint8),ok=wt>.5,low=np.clip(R*170,0,255).astype(np.uint8)); cv2.imwrite('/tmp/v4/f_%s.jpg'%n,np.clip(out*255*1.3,0,255).astype(np.uint8)[...,::-1],[1,92]); print(n,'covered %.2f'%(wt>.5).mean())
if __name__=='__main__': dict(shell=finish_shell,things=finish_things,art=finish_art)[sys.argv[1]]()
