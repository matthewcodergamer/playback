import numpy as np,cv2
from scipy.spatial.transform import Rotation as Ro, RotationSpline
from scipy.interpolate import CubicSpline
p=np.load('/tmp/h/w/prep.npz'); w=np.load('/tmp/h/w/window.npz'); yp=np.load('/tmp/h/w/yardpts.npz'); f=float(p['f']); ids=p['id']; R=p['R'];t=p['t']; n,d,Q=w['n'],float(w['d']),w['Q']; C=np.array([-R[k].T@t[k] for k in range(len(ids))]); C0,U,V=yp['C0'],yp['U'],yp['V']
rs=RotationSpline(ids,Ro.from_matrix(R)); cs=CubicSpline(ids,C); WHO=np.unpackbits(np.load('/tmp/h/w/who.npy'))[:115*540*960].reshape(115,540,960)
A5=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); A9=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3)
def pose(i): r=rs(i).as_matrix(); return r,-r@cs(i)
def dist(v): inv=np.interp(v,[4.4,5.5,6.6,9.5,14],[1/62,1/42,1/29,1/20,1/15]); return 1/inv
X0,X1,Y0,Y1=-7,15.6,-6,14; PX=72; TW,TH=int((X1-X0)*PX)//8*8,int((Y1-Y0)*PX)//8*8
def pts(u,v): h=Q[0]+u[...,None]*U+v[...,None]*V; r=h-C0; D=dist(v); return C0+r*(((d-n@C0-D)/(r@n))[...,None])   # behind the glass by D
gu,gv=np.meshgrid(X0+(np.arange(TW)+.5)/PX,Y0+(np.arange(TH)+.5)/PX); G=pts(gu,gv).astype(np.float32)
def view(i,big=False,grow=9):   # frame i laid onto the yard, and where it is really seen
    r,tt=pose(i); q=G@r.T.astype(np.float32)+tt.astype(np.float32); x=q[...,0]/q[...,2]*f+480; y=q[...,1]/q[...,2]*f+270; x=np.where(q[...,2]>1,x,-9).astype(np.float32); y=y.astype(np.float32)
    g=(Q@r.T+tt); g=g[:,:2]/g[:,2:]*f+[480,270]; m=np.zeros((540,960),np.uint8); cv2.fillPoly(m,[np.int32(np.round(g*16))],255,cv2.LINE_8,4); m=cv2.erode(m,np.ones((9,9),np.uint8),borderValue=255); a=np.argsort(np.abs(ids-i))[:2]; o=WHO[a[0]]|WHO[a[1]] if abs(ids[a[0]]-i)>0 else WHO[a[0]]; m[cv2.dilate(o,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*grow+1,2*grow+1)))>0]=0
    if 350<=i<=600: m[130:198,2:176]=0
    if i<=195: m[:18]=0; m[520:]=0
    src=A9[i] if big else A5[i]; s=1600/960 if big else 1; im=cv2.remap(np.array(src),(x+.0)*s-.5,(y+.0)*s-.5,cv2.INTER_LINEAR); mk=cv2.remap(m,x-.5,y-.5,cv2.INTER_LINEAR,borderValue=0); return im,mk
