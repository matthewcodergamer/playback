# true-size views: pictures laid onto a plane of the room
import numpy as np,cv2,glob,os
c=np.load('/tmp/c/cams.npz'); IDS=[int(k) for k in c['id']]; CAM={}
for j,k in enumerate(IDS):
    p='/tmp/g/k4/%04d.jpg'%k
    if os.path.exists(p): CAM['%04d'%k]=(c['R'][j],c['t'][j],float(c['f'][j])/960,p)
if os.path.exists('/tmp/g/new.npz'):
    n=np.load('/tmp/g/new.npz')
    for q,R,t,f in zip(n['n'],n['R'],n['t'],n['f']): CAM[str(q)]=(R,t,float(f),'/tmp/g/col/%s.jpg'%q)
IMG={}
def img(k):
    if k not in IMG:
        if len(IMG)>14: IMG.pop(next(iter(IMG)))
        IMG[k]=cv2.imread(CAM[k][3])
    return IMG[k]
def look(k,X):      # X: H x W x 3 room points -> picture
    R,t,f,_=CAM[k]; I=img(k); h,w=I.shape[:2]; q=X@R.T+t; z=np.where(q[...,2]>.3,q[...,2],np.nan); u=(q[...,0]/z*f*w+w/2-.5).astype(np.float32); v=(q[...,1]/z*f*w+h/2-.5).astype(np.float32); return cv2.remap(I,np.nan_to_num(u,nan=-9),np.nan_to_num(v,nan=-9),cv2.INTER_AREA if 0 else cv2.INTER_LINEAR,borderValue=(60,0,60))
def grid(O,I,u0,u1,v0,v1,X,s,lab=1):   # ruler over the picture
    I=I.copy()
    for a in np.arange(np.ceil(u0/lab)*lab,u1,lab): x=int((a-u0)*s); cv2.line(I,(x,0),(x,I.shape[0]),(255,255,255) if a%5==0 else (150,150,150),1); (a%5==0 or lab>=1) and cv2.putText(I,'%g'%a,(x+2,12),0,.38,(0,255,255),1)
    for a in np.arange(np.ceil(min(v0,v1)/lab)*lab,max(v0,v1),lab): y=int((a-v0)/(1 if v1>v0 else -1)*s); cv2.line(I,(0,y),(I.shape[1],y),(255,255,255) if a%5==0 else (150,150,150),1); cv2.putText(I,'%g'%a,(2,y-2),0,.38,(0,255,255),1)
    return I
def wall(k,z,x0,x1,y0,y1,s): xs=np.arange(x0,x1,1/s); ys=np.arange(y1,y0,-1/s); X,Y=np.meshgrid(xs,ys); return look(k,np.dstack([X,Y,np.full_like(X,z)]))
def side(k,x,z0,z1,y0,y1,s): zs=np.arange(z0,z1,1/s); ys=np.arange(y1,y0,-1/s); Z,Y=np.meshgrid(zs,ys); return look(k,np.dstack([np.full_like(Z,x),Y,Z]))
def plan(k,y,x0,x1,z0,z1,s): xs=np.arange(x0,x1,1/s); zs=np.arange(z0,z1,1/s); X,Z=np.meshgrid(xs,zs); return look(k,np.dstack([X,np.full_like(X,y),Z]))
def cover(k,P):     # how much of a set of room points is inside the picture, and how square on
    R,t,f,_=CAM[k]; q=P@R.T+t; z=q[:,2]; a=9/16
    u=q[:,0]/np.maximum(z,.1)*f; v=q[:,1]/np.maximum(z,.1)*f; return float(((z>1)&(np.abs(u)<.5)&(np.abs(v)<.5*a)).mean()), -R.T@t
