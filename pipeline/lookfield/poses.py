import numpy as np, pycolmap
from scipy.interpolate import CubicSpline
r=pycolmap.Reconstruction('sfm/out/0'); cam=list(r.cameras.values())[0]; print(cam.params, 'hfov', 2*np.degrees(np.arctan(480/cam.params[0])))
K={}
for im in r.images.values():
    T=im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
    M=T.matrix(); K[int(im.name[:4])]=M
ks=sorted(K); R0=K[120][:,:3]
def yp(R):  # relative to hub camera; view dir in hub camera coords
    d=R0@R.T@np.array([0,0,1.0]); return np.degrees(np.arctan2(d[0],d[2])), np.degrees(-np.arcsin(d[1]))
Y=np.array([yp(K[k][:,:3]) for k in ks]); C=np.array([-K[k][:,:3].T@K[k][:,3] for k in ks])
fr=np.arange(60,ks[-1]+1); cs=CubicSpline(ks,Y); cc=CubicSpline(ks,C); P=cs(fr)
np.savez('campath.npz',ks=ks,Y=Y,C=C,fr=fr,P=P,K=np.array([K[k] for k in ks]),f=cam.params[0])
for k,y,c in zip(ks,Y,C):
    if k%40==0: print('%4d yaw %6.1f pitch %6.1f'%(k,*y),end='   ' if (k//10)%5 else '\n')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.figure(figsize=(11,6)); s=plt.scatter(P[:,0],P[:,1],c=fr,cmap='turbo',s=8); plt.colorbar(s)
for k,y in zip(ks,Y):
    if k%20==0: plt.text(*y,str(k),fontsize=8)
plt.gca().set_aspect('equal'); plt.grid(); plt.xlabel('yaw right +'); plt.ylabel('pitch up +'); plt.savefig('path.png',dpi=80)
