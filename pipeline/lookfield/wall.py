import numpy as np, cv2
from warp import *
rng=np.random.default_rng(0); P=X[np.abs(X).max(1)<40]; best=(0,None)
for _ in range(4000):
    a,b,c=P[rng.choice(len(P),3,replace=False)]; n=np.cross(b-a,c-a); l=np.linalg.norm(n)
    if l<1e-6: continue
    n/=l; d=n@a
    if abs(n[2])<0.5: continue          # facing the hub camera
    k=(np.abs(P@n-d)<0.05).sum()
    if k>best[0]: best=(k,(n,d))
n,d=best[1]; inl=P[np.abs(P@n-d)<0.08]; c=inl.mean(0); n=np.linalg.svd(inl-c)[2][2]; d=n@c; print('wall inliers',len(inl),'of',len(P),'n',n,'d',d)
np.savez('wall.npz',n=n,d=d)
R,C=camera(120); u=(R@(inl-C).T).T; u=u[:,:2]/u[:,2:]*f+[480,270]
F=np.memmap('ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3)
def draw(i):
    im=cv2.resize(F[i],(960,540),interpolation=cv2.INTER_AREA).copy(); R,C=camera(i)
    for A,col in ((P[np.abs(P@n-d)>=.08],(0,120,255)),(inl,(0,255,0))):
        q=(R@(A-C).T).T; ok=q[:,2]>.1; q=q[ok]; q=q[:,:2]/q[:,2:]*f+[480,270]
        for x,y in q:
            if 0<x<960 and 0<y<540: cv2.circle(im,(int(x),int(y)),2,col,-1)
    return im
cv2.imwrite('wall.jpg',np.vstack([np.hstack([draw(120),draw(440)]),np.hstack([draw(620),draw(280)])])[...,::-1])
