# Cuts her clothes: loose shapes around the body, as closed solids first, opened afterwards
import numpy as np; from skimage.measure import marching_cubes; from scipy.spatial import ConvexHull,cKDTree; from scipy.ndimage import gaussian_filter
import json; z=np.load('body0.npz'); V,F,w,names=z['V'],z['F'],z['w'],z['names'].tolist(); H=json.load(open('bones.json')); hd={k:np.array(v) for k,v in H['head'].items()}; used=np.unique(F); W=lambda *n: sum(w[:,i] for i,a in enumerate(names) if a.startswith(n))
arm=W('upperarm','lowerarm','wrist','metacarpal','finger'); 
def polar(pts,c,N=96):          # radius of the convex outline of the points round c
    h=ConvexHull(pts); e=h.equations; t=np.arange(N)/N*2*np.pi; d=np.c_[np.sin(t),np.cos(t)]; q=e[:,:2]@d.T; b=-(e[:,:2]@c+e[:,2])[:,None]; r=np.where(q>1e-9,b/np.where(q>1e-9,q,1),1e9).min(0); return r
def tube(sel,ys,cen,ease,hang=None,half=.35):     # outlines from top to bottom; cloth hangs from the widest place above
    P=V[used][sel[used]]; R_=[]
    for y in ys: q=P[np.abs(P[:,1]-y)<half]; R_.append(polar(q[:,[0,2]],cen(y))+ease(y) if len(q)>8 else R_[-1])
    R_=np.array(R_)
    if hang is not None:
        for i in range(1,len(ys)): R_[i]=np.maximum(R_[i],R_[i-1]*hang)
    return gaussian_filter(R_,(1.2,2),mode=('nearest','wrap'))
def sd_tube(X,Y,Z,ys,R_,cen):
    i=np.clip((ys[0]-Y)/(ys[0]-ys[1]),0,len(ys)-1.001); k=i.astype(int); f=i-k; c=np.array([cen(y) for y in ys]); cx=c[k,0]*(1-f)+c[k+1,0]*f; cz=c[k,1]*(1-f)+c[k+1,1]*f; dx,dz=X-cx,Z-cz; N=R_.shape[1]; a=(np.arctan2(dx,dz)/(2*np.pi)%1)*N; j=a.astype(int)%N; g=a-np.floor(a); r=lambda kk: R_[kk,j]*(1-g)+R_[kk,(j+1)%N]*g; return np.hypot(dx,dz)-(r(k)*(1-f)+r(k+1)*f)
smin=lambda a,b,k: np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)
def grid(lo,hi,h): return np.meshgrid(*[np.arange(a,b,h) for a,b in zip(lo,hi)],indexing='ij')
h=.10; torso=(arm<.45)&(W('neck','head')<.3)&(W('upperleg')<.98)
# ---- shirt
cy=lambda y: np.array([0,-.02]); ys=np.arange(-.45,-8.4,-.15); ease=lambda y: np.interp(y,[-8,-5,-2.4,-1.2,-.4],[.40,.36,.22,.11,.07]); Rs=tube(torso&(V[:,1]>-8.6),ys,cy,ease,.985)
X,Y,Z=grid((-4,-8.6,-2.6),(4,.6,2.6),h); d=sd_tube(X,Y,Z,ys,Rs,cy); d=np.maximum(np.maximum(d,Y+.35),-8.25-Y); dt=d.copy(); capv=[]      # flat top; shoulders come from the slope of the body
for sg in(-1,1):
    s='R' if sg>0 else 'L'; a,b=hd['upperarm01.'+s],hd['lowerarm01.'+s]; a=a+np.array([-sg*.25,.0,0]); L=np.linalg.norm(b-a); u=(b-a)/L; capv.append((a,u,L)); t=((X-a[0])*u[0]+(Y-a[1])*u[1]+(Z-a[2])*u[2]); q=np.sqrt(np.maximum((X-a[0])**2+(Y-a[1])**2+(Z-a[2])**2-t*t,0)); r=np.interp(t/L,[-.1,.1,.35,.75,1],[.50,.56,.64,.72,.76]); d=smin(d,np.maximum(np.maximum(q-r,-t-.35),t-.64*L),.35)
# follow the shoulders: stay just outside the body there
kd=cKDTree(V[used]); pt=np.c_[X.ravel(),Y.ravel(),Z.ravel()]; m=(np.abs(d.ravel())<.9)&(pt[:,1]>-3.2); import bpy
from mathutils.bvhtree import BVHTree; from mathutils import Vector
bv=BVHTree.FromPolygons([tuple(v) for v in V.tolist()],[tuple(f) for f in F.tolist()]); sdb=np.full(len(pt),9.)
def sdist(p): 
    o,n,_,dist=bv.find_nearest(Vector(p)); return dist*(1 if (Vector(p)-o).dot(n)>0 else -1)
i=np.where(m)[0]; sdb[i]=[sdist(pt[k]) for k in i]; sdb=sdb.reshape(X.shape); k=np.clip((Y+2.4)/1.0,0,1); d0=d.copy(); d=np.where(sdb<8,d*(1-k)+np.maximum(d,sdb-.20)*k,d); d=np.maximum(smin(d,sdb-.13,.12),Y-.25); d=gaussian_filter(d,1.0)
v,f,_,_=marching_cubes(d,0,spacing=(h,)*3); v+=[-4,-8.6,-2.6]; from scipy.interpolate import RegularGridInterpolator as RG; ti=RG((X[:,0,0],Y[0,:,0],Z[0,0,:]),dt,bounds_error=False,fill_value=9.)(v); cap=np.zeros(len(v),bool)
for a,u,L in capv: t=(v-a)@u; cap|=(np.abs(t-.64*L)<.11)&(ti>.10)&(np.linalg.norm(v-a-t[:,None]*u,axis=1)<.62)
np.savez('shirt_solid.npz',v=v,f=f,cap=cap); print('shirt',len(v),v.min(0).round(2),v.max(0).round(2))
# ---- trousers
low=W('upperleg','lowerleg','foot','pelvis','root','spine05','spine04')>.5; ys=np.arange(-5.4,-8.05,-.15); cw=lambda y: np.array([0,.05]); Rw=tube(low|(torso&(V[:,1]<-5.2)),ys,cw,lambda y: np.interp(y,[-8,-7,-5.6],[.22,.20,.07]),.96); X,Y,Z=grid((-3.6,-16.4,-2.8),(3.6,-5.0,2.6),h); d=np.maximum(np.maximum(sd_tube(X,Y,Z,ys,Rw,cw),Y+5.45),-7.7-Y)
for sg in(-1,1):
    s='R' if sg>0 else 'L'; k_,an=hd['lowerleg01.'+s],hd['foot.'+s]; hp=hd['upperleg01.'+s]; ce=lambda y: np.array([np.interp(y,[an[1],k_[1],hp[1]],[an[0],k_[0],hp[0]+.12]),np.interp(y,[an[1],k_[1],hp[1]],[an[2]+.05,k_[2]+.1,hp[2]+.1])]); yl=np.arange(-7.0,-16.3,-.2); leg=(V[:,0]*sg>.02)&(W('upperleg0','lowerleg','pelvis')>.4)&(V[:,1]<-6.9); Rl=tube(leg&(V[:,1]>-15.5),yl,ce,lambda y: np.interp(y,[-16,-14,-11,-8],[.46,.38,.26,.18]),.955); d=smin(d,np.maximum(np.maximum(sd_tube(X,Y,Z,yl,Rl,ce),Y+7.1),-16.1-Y),.18)
d=gaussian_filter(d,1.0); v,f,_,_=marching_cubes(d,0,spacing=(h,)*3); v+=[-3.6,-16.4,-2.8]; np.savez('pants_solid.npz',v=v,f=f); print('trousers',len(v),v.min(0).round(2),v.max(0).round(2))

# ---- slip-on shoes: the foot's outline with a flat sole
ft=W('foot','toe')>.5; X,Y,Z=grid((-2.6,-16.9,-2.9),(2.6,-14.7,1.0),.06); q=V[used][(ft[used])|(V[used][:,1]<-15.2)]; pt=np.c_[X.ravel(),Y.ravel(),Z.ravel()]; kd=cKDTree(q); dn,_=kd.query(pt,distance_upper_bound=1.2); i=np.where(dn<1.0)[0]; sdb=np.full(len(pt),1.2); sdb[i]=[sdist(pt[k]) for k in i]; sd=sdb.reshape(X.shape); sd=gaussian_filter(sd,(3.2,2.2,3.2)); up=np.maximum(sd-.13,Y-(-15.42-.20*np.clip(-Z-.4,0,1.2)))
plan=sd[:,(np.arange(-16.9,-14.7,.06)[:Y.shape[1]]>-16.3)&(np.arange(-16.9,-14.7,.06)[:Y.shape[1]]<-15.9)].min(1); sole=np.maximum(np.maximum(plan[:,None,:]-.21,Y+16.22),-16.62-Y); d=gaussian_filter(np.minimum(smin(up,sole,.05),9),.8)
v,f,_,_=marching_cubes(d,0,spacing=(.06,)*3); v+=[-2.6,-16.9,-2.9]; np.savez('shoes_solid.npz',v=v,f=f); print('shoes',len(v),v.min(0).round(2),v.max(0).round(2))
