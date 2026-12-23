# living loops for the window: Lucia's own idle motion at its recorded strength, and yard movement measured at three angles
import sys; sys.path.insert(0,'/tmp/f'); import numpy as np,cv2,json; from warp import *
A=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); D=np.load('dw_75.npy'); N=json.load(open('nodes.json')); VM=np.load('vmask.npy')
def stab(F,ref,box):
    g0=cv2.cvtColor(np.array(ref),cv2.COLOR_RGB2GRAY); k=np.zeros((540,960),np.uint8)
    for x0,y0,x1,y1 in box: k[y0:y1,x0:x1]=255
    p0=cv2.goodFeaturesToTrack(g0,400,.008,7,mask=k); o=[]; q=p0; gp=g0; e=[]
    for f in F:
        g=cv2.cvtColor(np.array(f),cv2.COLOR_RGB2GRAY); p,s,_=cv2.calcOpticalFlowPyrLK(g0,g,p0,q.copy(),winSize=(31,31),maxLevel=3,flags=cv2.OPTFLOW_USE_INITIAL_FLOW); ok=s.ravel()>0
        M,inl=cv2.estimateAffinePartial2D(p[ok],p0[ok],ransacReprojThreshold=1.2); q=p; e.append((np.hypot(*(M[:,2]+M[:,:2]@[480,270]-[480,270])),inl.mean())); o.append(cv2.warpAffine(np.array(f),M,(960,540),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
    e=np.array(e); print('camera drift removed: max %.1f px, inliers min %.2f'%(e[:,0].max(),e[:,1].min())); return np.array(o)
def loop(S,X): S=np.asarray(S,np.float32); L=len(S)-X; return np.array([S[i]*(i/X)+S[L+i]*(1-i/X) if i<X else S[i] for i in range(L)])
def pingpong(S): return np.concatenate([S,S[-2:0:-1]])
right=[(660,20,950,500)]
W=stab(D[::2],D[90],right); 
lm=cv2.resize(VM[0,...,0],(960,540)); 
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g0=cv2.cvtColor(W[45],cv2.COLOR_RGB2GRAY); w=(cv2.warpAffine(lm,np.float32([[1,0,-8],[0,1,0]]),(960,540))>90).astype(np.float32); Fl=[]
for f in W:
    fl=dis.calc(g0,cv2.cvtColor(f,cv2.COLOR_RGB2GRAY),None); k=(0,0); d=cv2.GaussianBlur(w,k,16)+2e-2; Fl.append(cv2.resize(np.dstack([cv2.GaussianBlur(np.clip(fl[...,c],-30,30)*w,k,16)/d for c in (0,1)]),(48,27),interpolation=cv2.INTER_AREA))
Fl=np.array(Fl); Fl=np.array([sum(Fl[np.clip(i+o,0,len(Fl)-1)]*c for o,c in ((-1,.25),(0,.5),(1,.25))) for i in range(len(Fl))]); S=loop(Fl,14); S-=S.mean(0); m=cv2.resize(w,(48,27),interpolation=cv2.INTER_AREA); h=np.hypot(S[...,0],S[...,1])
S*=4.5/((h*m).sum((1,2)).mean()/m.sum()); S*=np.minimum(1,9/np.maximum(np.hypot(S[...,0],S[...,1]),1e-3))[...,None]; h=np.hypot(S[...,0],S[...,1])
print('sway: frames',len(S),'typical %.1f px, largest %.1f px at 960 wide'%((h*m).sum((1,2)).mean()/m.sum(),(h*(m>.5)).max())); np.save('sway2.npy',S)
def yard(F,ref,rect,ex_lum=9,gain=1.):
    """movement behind the glass relative to its average, Lucia's whole path cut out"""
    F=F.astype(np.float32); base=np.median(F[::2],0); d=np.abs(F-base).mean(-1); return F-base,base,d.max(0)
out={}
def lock(F,m):
    """hold the far scenery still (it slides against the window frame when the recorded camera drifts)"""
    G=[cv2.GaussianBlur(cv2.cvtColor(f,cv2.COLOR_RGB2GRAY),(0,0),2.2) for f in F]; g0=G[len(G)//2]; p0=cv2.goodFeaturesToTrack(g0,250,.004,6,mask=m); o=[]; q=p0; mv=[]
    for f,g in zip(F,G):
        p,s,_=cv2.calcOpticalFlowPyrLK(g0,g,p0,None,winSize=(25,25)); ok=s.ravel()>0; M,_=cv2.estimateAffinePartial2D(p[ok],p0[ok],ransacReprojThreshold=.6); mv.append(np.hypot(*(M[:,2]+M[:,:2]@[450,250]-[450,250]))); o.append(cv2.GaussianBlur(cv2.warpAffine(f,M,(960,540),borderMode=cv2.BORDER_REPLICATE),(0,0),1.5))
    print('scenery slide removed: max %.1f px'%max(mv)); return np.array(o)
def make(name,F,view_mask,X=None):
    ym0=view_mask[...,1].copy(); ym0[cv2.dilate((view_mask[...,0]>40).astype(np.uint8),np.ones((45,45)))>0]=0; F=lock(F,(cv2.erode(ym0,np.ones((25,25)))>200).astype(np.uint8)*255)
    r,base,mx=yard(F,None,None); body=(view_mask[...,0]>40).astype(np.uint8); mu=((mx>12)&(cv2.dilate(body,np.ones((61,61)))>0)).astype(np.uint8); mu=cv2.morphologyEx(mu,cv2.MORPH_OPEN,np.ones((3,3)))|body
    c,l,st,_=cv2.connectedComponentsWithStats(mu); ex=cv2.dilate((l==1+np.argmax(st[1:,4])).astype(np.uint8),np.ones((21,21))); y=view_mask[...,1].copy(); y[ex>0]=0; y[y<200]=0; y=cv2.GaussianBlur(cv2.erode(y,np.ones((27,27))),(0,0),6).astype(np.float32)/255
    xs,ys=np.where(y.max(0)>.02)[0],np.where(y.max(1)>.02)[0]; x0,x1,y0,y1=xs[0],xs[-1]+1,ys[0],ys[-1]+1
    R_=[cv2.resize(cv2.GaussianBlur(q*y[...,None],(0,0),.8)[y0:y1,x0:x1],(192,216),interpolation=cv2.INTER_AREA) for q in r]; R_=loop(R_,X) if X else pingpong(np.array(R_)); R_-=R_.mean(0); print(name,'frames',len(R_),'strongest movement %.0f / 255'%np.abs(R_).max(),'rect',x0,y0,x1,y1)
    out[name]=(R_.astype(np.float32),[int(x0),int(y0),int(x1-x0),int(y1-y0)])
vm=lambda k:cv2.resize(VM[k],(960,540)); X_=np.array([n[:2] for n in N])
make('hub',W,vm(0),14)
P=np.load('campath.npz'); pose={int(a):b for a,b in zip(P['fr'],P['P'])}
for name,(a,b),box in (('left',(538,584),[(700,20,950,520),(0,20,110,520)]),):
    r_=(a+b)//2; k=int(np.argmin(np.hypot(*(X_-pose[r_]).T))); print(name,'pose',pose[a].round(1),pose[b].round(1),'view',k,X_[k].round(1)); F=stab([A[i] for i in range(a,b,2)],A[r_],box); make(name,F,vm(k)); out[name]+=(r_,)
np.save('life.npy',out,allow_pickle=True)
