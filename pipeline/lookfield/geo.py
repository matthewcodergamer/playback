import numpy as np, pycolmap, cv2
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation as Ro, RotationSpline
z=np.load('campath.npz'); ks=z['ks']; M=z['K']; f=float(z['f']); R0=M[list(ks).index(120)][:,:3]
Rk=np.array([m[:,:3] for m in M]); Ck=np.array([-m[:,:3].T@m[:,3] for m in M])
Rc=np.array([R@R0.T for R in Rk])   # world:=hub camera axes
Cw=(R0@Ck.T).T
eul=np.array([Ro.from_matrix(R.T).as_euler('YXZ',degrees=True) for R in Rc]); print('roll range',eul[:,2].min(),eul[:,2].max())
# orbit fit: C = pivot + R^T * off(pitch-independent)
A=[];b=[]
for R,c in zip(Rc,Cw):
    A.append(np.hstack([np.eye(3),R.T])); b.append(c)
x,res,_,_=np.linalg.lstsq(np.vstack(A),np.hstack(b),rcond=None); pivot,off=x[:3],x[3:]
err=np.linalg.norm(np.array([pivot+R.T@off for R in Rc])-Cw,axis=1); print('pivot',pivot,'off',off,'orbit err mean/max',err.mean(),err.max(),'radius',np.linalg.norm(off))
rec=pycolmap.Reconstruction('sfm/out/0')
X=np.array([p.xyz for p in rec.points3D.values() if p.track.length()>=4 and p.error<1.5]); X=(R0@X.T).T; print('pts',len(X)); 
q=np.percentile(X[:,2],[1,5,25,50,75,95,99]); print('depth pct in hub z',q)
np.savez('geo.npz',ks=ks,Rc=Rc,Cw=Cw,X=X,f=f,eul=eul,pivot=pivot,off=off)
