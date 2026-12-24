# proj.py: pulls colours for a list of texels from all solved pictures, keeping each island to as few pictures as possible
import sys,io,contextlib,ctypes,os,numpy as np,cv2; sys.path.insert(0,'/tmp/g')
L=ctypes.CDLL('/tmp/v4/tex4.so'); fp=lambda a: a.ctypes.data_as(ctypes.c_void_p)
def frames():
    f='/tmp/v4/frames.npz'
    if not os.path.exists(f):
        with contextlib.redirect_stdout(io.StringIO()):
            import frames2 as F
        z=np.load('/tmp/g/w/gains.npz'); G=dict(zip(map(str,z['n']),z['G'])); SH=dict(zip(map(str,z['n']),z['sharp'])); RS=dict(zip(map(str,z['n']),z['res'])); h=np.fromfile('/tmp/c/c.out',np.int32,2); e=np.fromfile('/tmp/c/c.out',np.float32,offset=8+h[0]*56).reshape(-1,6)
        K=[k for k in F.FR if RS[k]<.22]; EX=[k for k in F.CAM if k[0] in 'ade' and k not in K]; R=[]
        for k in K+EX:
            g=G.get(k,np.ones(3)); o=np.zeros(3)
            if k.isdigit(): j=F.IDS.index(int(k)); g,o=e[j][:3],e[j][3:]
            q=cv2.cvtColor(cv2.resize(cv2.imread(F.CAM[k][3]),(1600,900),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY); s=float(cv2.Laplacian(cv2.GaussianBlur(q,(0,0),1),cv2.CV_32F).std()); R.append((k,*F.CAM[k][:3],g,o,s,RS.get(k,.16),F.usable(k)))
        n=[r[0] for r in R]; near=[]
        for i,k in enumerate(n): near.append(max(R[j][6] for j in range(max(0,i-3),min(len(n),i+4)) if n[j][0]==k[0]))
        np.savez(f,n=n,R=[r[1] for r in R],t=[r[2] for r in R],f=[r[3] for r in R],G=[r[4] for r in R],O=[r[5] for r in R],s=[(r[6]/a)**1.5/(1+(r[7]/.14)**2)*2 for r,a in zip(R,near)],m=np.array([r[8] for r in R]),p=[F.CAM[k][3] for k in n],new=[k in EX for k in n])
    return dict(np.load(f,allow_pickle=True))
def project(pos,P,N,sz,isl,Z=None,Q=3,only=None,skip=(),islbonus=2.,say=True,win=True,stat=None):
    """pos: T x 3 x 3 what can hide things; P,N,sz: texels; isl: island of each texel. gives w (Q x M), c (Q x M x 3), f (Q x M)"""
    Z=Z or frames(); M=len(P); P=np.ascontiguousarray(P,np.float32); N=np.ascontiguousarray(N,np.float32); sz=np.ascontiguousarray(sz,np.float32); pos=np.ascontiguousarray(pos,np.float32); nF=len(Z['n']); nI=int(isl.max())+1; ks=[i for i in range(nF) if (only is None or str(Z['n'][i]) in only) and str(Z['n'][i]) not in skip]
    zb=np.zeros(1920*1080,np.float32); w=np.zeros(M,np.float32); c=np.zeros((M,3),np.uint8); S=np.zeros((nI,nF),np.float32); st=7 if M>400000 else 1
    def one(i,step):
        I=cv2.imread(str(Z['p'][i]))[...,::-1]; I=np.ascontiguousarray(I); H,W=I.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W,W/2,H/2].astype(np.float32); cz=cam.copy(); cz[12:]*=1920/W; L.depth(len(pos),fp(pos),fp(cz),1920,1080,fp(zb),None); g=Z['G'][i].astype(np.float32); o=Z['O'][i].astype(np.float32); ok=np.ascontiguousarray(Z['m'][i])
        L.look(ctypes.c_long(M),fp(P),fp(N),fp(sz),fp(cam),W,H,fp(I),fp(ok),fp(zb),1920,1080,fp(g),fp(o),step,fp(w),fp(c)); s=float(Z['s'][i]); w[::step]*=s
        # the first take only for the window corner, the walk for everywhere else (they were filmed at different exposures)
        nm=str(Z['n'][i]); corner=(P[::step,2]<15)&(P[::step,0]<21); w[::step]*=np.where(corner,1. if nm.isdigit() and int(nm)<=480 else .05,1.) if win else 1
    for a,i in enumerate(ks): one(i,st); S[:,i]=np.bincount(isl[::st],w[::st],nI)
    B=(S/np.maximum(S.max(1,keepdims=True),1e-9))**islbonus
    if stat is not None: stat['S']=S
    bw=np.zeros((Q,M),np.float32); bc=np.zeros((Q,M,3),np.uint8); bf=np.zeros((Q,M),np.int16)
    for a,i in enumerate(ks):
        one(i,1); v=w*(.02+B[isl,i])
        for q in range(Q):
            k=v>bw[q]; 
            if not k.any(): continue
            t=bw[q][k].copy(),bc[q][k].copy(),bf[q][k].copy(); kk=np.flatnonzero(k); cc,ff=(c,np.full(1,i,np.int16)) if q==0 else (c,ff)
            bw[q][kk]=v[kk]; bc[q][kk]=c[kk]; bf[q][kk]=(i if q==0 else fv[kk]); 
            if q==0: fv=np.full(M,i,np.int16)
            v[kk]=t[0]; c[kk]=t[1]; fv[kk]=t[2]
        if say and a%40==39: print(a+1,'pictures',flush=True)
    return bw,bc,bf
