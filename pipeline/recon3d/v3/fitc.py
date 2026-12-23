import sys; sys.path.insert(0,'/tmp/g'); from rect import *; from scipy.optimize import minimize
MK=np.load('/tmp/g/people.npz'); MN={str(n):i for i,n in enumerate(MK['n'])}; MM=np.unpackbits(MK['m'])[:len(MK['n'])*540*960].reshape(-1,540,960); OK=np.load('/tmp/c/ok.npy',mmap_mode='r'); GC={}
def grad(k,sg):
    if (k,sg) not in GC:
        I=cv2.resize(cv2.imread(CAM[k][3]),(1600,900),interpolation=cv2.INTER_AREA).astype(np.float32); I=cv2.GaussianBlur(I,(0,0),sg); gx=cv2.Sobel(I,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(I,cv2.CV_32F,0,1,ksize=3)/8; j=np.abs(gx).argmax(-1)[...,None]; w=(gx**2+gy**2).sum(-1); 
        # structure: dominant gradient over the colours
        c=w>=0; J11=(gx*gx).sum(-1); J22=(gy*gy).sum(-1); J12=(gx*gy).sum(-1); m=np.zeros((540,960),np.uint8)
        if k in MN: m=MM[MN[k]]
        elif k.isdigit() and int(k) in IDS: m=1-np.array(OK[IDS.index(int(k))])
        m=cv2.resize(m,(1600,900),interpolation=cv2.INTER_NEAREST); GC[(k,sg)]=np.dstack([J11,J22,J12,(m==0).astype(np.float32)]).astype(np.float32)
    return GC[(k,sg)]
def score(k,X,sg,cap=14):    # X: N x 3 along an edge; how much the picture changes across it
    R,t,f,_=CAM[k]; q=X@R.T+t; z=q[:,2]; ok=z>1; u=q[:,0]/np.where(ok,z,1)*f*1600+799.5; v=q[:,1]/np.where(ok,z,1)*f*1600+449.5; ok&=(u>6)&(v>6)&(u<1593)&(v<850); tx=np.gradient(u); ty=np.gradient(v); l=np.hypot(tx,ty)+1e-6; nx,ny=-ty/l,tx/l; g=cv2.remap(grad(k,sg),u.astype(np.float32)[None],v.astype(np.float32)[None],cv2.INTER_LINEAR)[0]; s=np.sqrt(np.maximum(g[:,0]*nx*nx+g[:,1]*ny*ny+2*g[:,2]*nx*ny,0)); w=ok*(g[:,3]>.9); return (np.minimum(s,cap)*w).sum(),w.sum()
def fit(f,p,ks,sgs=(6,3,1.5),step=.4,cap=14,v=True):
    for sg in sgs:
        def J(p):
            a=b=0
            for X in f(p):
                for k in ks: s,n=score(k,X,sg,cap); a+=s; b+=n
            return -a/max(b,50)
        d=step*(sg/6)**.7; S=np.vstack([p]+[np.array(p)+d*np.eye(len(p))[i] for i in range(len(p))]); r=minimize(J,p,method='Nelder-Mead',options=dict(initial_simplex=S,maxiter=80*len(p),xatol=.003,fatol=1e-4)); p=r.x
        if v: print('  blur %.1f'%sg,np.round(p,3),'edge %.2f'%-r.fun,flush=True)
    return p
ang=np.linspace(0,2*np.pi,160,endpoint=False); circ=lambda x,z,y,r: np.c_[x+r*np.cos(ang),np.full(160,y),z+r*np.sin(ang)]
