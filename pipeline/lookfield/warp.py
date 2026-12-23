import numpy as np, cv2
from scipy.spatial.transform import Rotation as Ro, RotationSpline
from scipy.interpolate import CubicSpline
g=np.load('geo.npz'); ks=g['ks']; f=float(g['f']); X=g['X']; KK=np.array([[f,0,480],[0,f,270],[0,0,1]]); Ki=np.linalg.inv(KK)
rs=RotationSpline(ks,Ro.from_matrix(g['Rc'])); cs=CubicSpline(ks,g['Cw'])
def camera(i): return rs(i).as_matrix(), cs(i)
def plane(i):   # robust plane (inverse depth affine in image coords) of scene points visible in frame i, excluding far yard
    R,C=camera(i); P=(R@(X-C).T).T; u=P[:,:2]/P[:,2:3]*f+[480,270]; ok=(P[:,2]>.1)&(u[:,0]>0)&(u[:,0]<960)&(u[:,1]>20)&(u[:,1]<500); P=P[ok]; u=u[ok]
    A=np.c_[(u-[480,270])/f,np.ones(len(u))]; y=1/P[:,2]; w=np.ones(len(u))
    for _ in range(30):
        q=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0]; r=np.abs(A@q-y); s=np.median(r)+1e-6; w=1/np.sqrt(1+(r/(1.5*s))**2)
    return q      # q·(x,y,1)=1/z -> plane n·X=1 with n=q
def Hom(i,Rp,Cp,q=None):   # frame i pixels -> view P pixels
    R,C=camera(i); q=plane(i) if q is None else q; t=Rp@(C-Cp)
    return KK@(Rp@R.T+np.outer(t,q))@Ki
