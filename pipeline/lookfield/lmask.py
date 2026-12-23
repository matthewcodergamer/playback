import numpy as np, cv2, json, sys; sys.path.insert(0,'/tmp/f')
from warp import *; from rembg import new_session, remove; from PIL import Image
w=np.load('wall.npz'); n,d=w['n'],float(w['d']); N=json.load(open('nodes.json')); V=np.load('v540.npy',mmap_mode='r'); s=new_session('u2net_human_seg')
R0,C0=camera(120); hit=lambda x,y:(lambda v:C0+v*((d-n@C0)/(n@v)))(R0.T@np.array([(x-480)/f,(y-270)/f,1]))
Q=[hit(*p) for p in [(258,33),(620,33),(623,465),(262,462)]]
raw=[]
for k in range(len(N)):
    m=np.array(remove(Image.fromarray(np.array(V[k])),session=s,only_mask=True))>110; c,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8)); raw.append(l==1+np.argmax(st[1:,4]))
X=np.array([q[:2] for q in N]); low=np.array([m[440:535].sum() for m in raw]); med=np.percentile(low,65); good=[k for k in range(len(N)) if .8*med<low[k]<1.3*med]; print('whole-body masks',len(good),'of',len(N))
def head(m): r=np.where(m[:220].any(1))[0][0]; xs=np.where(m[r:r+110].any(0))[0]; return np.array([(xs[0]+xs[-1])/2,r])
M=np.zeros((len(N),540,960,2),np.uint8); T=[]
for k in range(len(N)):
    m=raw[k]
    if k not in good:
        g=min(good,key=lambda q:np.hypot(*(X[q]-X[k]))); dx,dy=head(m)-head(raw[g]); m=(m|(cv2.warpAffine(raw[g].astype(np.uint8),np.float32([[1,0,dx],[0,1,dy]]),(960,540),borderMode=cv2.BORDER_REPLICATE)>0))
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((25,25)))
    # camera of a synthesised view = blend of its two real cameras
    a,b,t=N[k][3],N[k][4],N[k][5]; Ra,Ca=camera(a); Rb,Cb=camera(b); Rm=Ro.from_matrix(Ra)*Ro.from_rotvec((Ro.from_matrix(Ra).inv()*Ro.from_matrix(Rb)).as_rotvec()*t); Cm=Ca*(1-t)+Cb*t
    p=np.array([(lambda u:u[:2]/u[2]*f+[480,270])(Rm.as_matrix()@(q-Cm)) for q in Q]); y=np.zeros((540,960),np.uint8); cv2.fillPoly(y,[np.int32(p)],1); y=cv2.erode(y,np.ones((9,9))); y[cv2.dilate(m,np.ones((13,13)))>0]=0
    M[k,...,0]=cv2.GaussianBlur(m*255,(0,0),5); M[k,...,1]=cv2.GaussianBlur(y*255,(0,0),5)
    if k%12==0: o=cv2.resize(np.array(V[k]),(320,180)); q=cv2.resize(M[k],(320,180)); o=(o*.5+np.stack([q[...,0]*.5,q[...,1]*.5,0*q[...,0]],-1)).clip(0,255).astype(np.uint8); T.append(o)
np.save('vmask.npy',M[:, ::4, ::4]); T=T[:20]; cv2.imwrite('vm.jpg',np.vstack([np.hstack(T[i:i+5]) for i in range(0,len(T)//5*5,5)])[...,::-1])
