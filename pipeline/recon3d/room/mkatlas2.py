import numpy as np,cv2
c=np.load('/tmp/c/cams.npz'); K=c['id'];R=c['R'];t=c['t'];fo=c['f']; n=len(K); ID=np.load('/tmp/c/inv.npy',mmap_mode='r'); OKK=np.load('/tmp/c/ok.npy',mmap_mode='r'); GL=np.load('/tmp/c/gl.npy',mmap_mode='r'); A9=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3); import os
h=np.fromfile('/tmp/c/c.out' if os.path.exists('/tmp/c/c.out') else '/tmp/c/a.out',np.int32,2); e=np.fromfile('/tmp/c/c.out' if os.path.exists('/tmp/c/c.out') else '/tmp/c/a.out',np.float32,offset=8+h[0]*56).reshape(-1,6); F=open('/tmp/c/w/frames.bin','wb'); np.array([n,1600,900],np.int32).tofile(F); cams=[]
for k in range(n):
    q0,q1=max(k-1,0),min(k+1,n-1); dt=max(K[q1]-K[q0],1); ang=np.arccos(np.clip((np.trace(R[q1]@R[q0].T)-1)/2,-1,1))/dt*986; mv=np.linalg.norm(-R[q1].T@t[q1]+R[q0].T@t[q0])/dt*986/18; sh=1/(1+((ang+mv)/2.5)**2); cams.append(np.r_[R[k].ravel(),t[k],fo[k]/.6,800,450,sh,e[k]])
np.array(cams,np.float32).tofile(F); print('sharpness',np.array(cams)[::9,15].round(2))
for k in range(n): np.array(A9[K[k]]).tofile(F)
for k in range(n):
    bad=(np.array(OKK[k])==0).astype(np.uint8); bad=cv2.resize(cv2.dilate(bad,np.ones((5,5),np.uint8)),(1600,900),interpolation=cv2.INTER_NEAREST); gl=cv2.resize(cv2.dilate(np.array(GL[k]),np.ones((3,3),np.uint8)),(1600,900),interpolation=cv2.INTER_NEAREST); dt=cv2.distanceTransform(1-bad,cv2.DIST_L2,5); ok=np.clip(18+dt*3.2,0,255); ok[(bad>0)|(gl>0)]=0; ok[:8]=0; ok[-10:]=0; ok.astype(np.uint8).tofile(F)
for k in range(n): cv2.resize(np.array(ID[k]),(1600,900),interpolation=cv2.INTER_LINEAR).astype(np.float32).tofile(F)
F.close()
