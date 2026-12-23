# how all of her moves while she stands: a field of small shifts over her whole back, from the still-camera shot, as a closed loop
import sys; sys.path.insert(0,'/tmp/g'); import numpy as np,cv2,pickle,json
F=np.load('/tmp/f/dw_pbc.npy',mmap_mode='r'); n=len(F); W,H=960,540; g=[cv2.cvtColor(np.array(F[i]),cv2.COLOR_RGB2GRAY) for i in range(n)]; cl=cv2.createCLAHE(3,(8,8)); g=[cl.apply(x) for x in g]; r0=90
# camera drift out, measured on wall and bunk
m=np.zeros((H,W),np.uint8); m[30:320,700:900]=255; m[30:300,:90]=255; p0=cv2.goodFeaturesToTrack(g[r0],300,.01,8,mask=m); Hs=[]
for i in range(n):
    q,st,_=cv2.calcOpticalFlowPyrLK(g[r0],g[i],p0,None,winSize=(25,25)); k=st[:,0]>0; h,_=cv2.findHomography(q[k],p0[k],cv2.RANSAC,1.); Hs.append(h if h is not None else np.eye(3))
gs=[cv2.warpPerspective(g[i],Hs[i],(W,H),borderMode=cv2.BORDER_REPLICATE) for i in range(n)]
# her outline in the reference picture
from ultralytics import YOLO; I=np.array(F[r0]); r=YOLO('/tmp/g/seg/seg.pt').predict(cv2.resize(I[...,::-1],(1280,720)),imgsz=1280,conf=.2,classes=[0],verbose=False)[0]; best=max(r.masks.xyn,key=lambda p: cv2.contourArea(np.float32(p*[W,H]))); who=np.zeros((H,W),np.uint8); cv2.fillPoly(who,[np.int32(best*[W,H])],1); print('she covers',who.mean().round(3))
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); dis.setVariationalRefinementIterations(6); wm=cv2.erode(who,np.ones((3,3),np.uint8)).astype(np.float32)+1e-4; D=[]; prev=None
for i in list(range(r0,n))+list(range(r0-1,-1,-1)):
    if i==r0-1: prev=D0.copy()
    f=dis.calc(gs[r0],gs[i],None if prev is None else prev.copy()); prev=f; 
    if i==r0: D0=f.copy()
    D.append((i,np.dstack([cv2.GaussianBlur(f[...,c]*wm,(0,0),4)/cv2.GaussianBlur(wm,(0,0),4) for c in range(2)])[::4,::4]))
D=np.array([d for _,d in sorted(D,key=lambda x:x[0])]); from scipy.ndimage import gaussian_filter1d; D=gaussian_filter1d(D,1.,axis=0); w4=who[::4,::4]>0; print('moves up to',np.abs(D[:,w4]).max(0).max(0).round(1),'px; typical',np.sqrt((D[:,w4]**2).sum(-1)).mean().round(2))
# picture -> her own coordinates: the camera of this shot from the room behind her, then onto the plane of her back
import subprocess; c_=np.load('/tmp/c/cams.npz'); ids=list(map(int,c_['id'])); A5=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); sift=cv2.SIFT_create(6000,contrastThreshold=.01); bg=(cv2.dilate(who,np.ones((25,25),np.uint8))==0).astype(np.uint8)*255; k1,d1=sift.detectAndCompute(cv2.cvtColor(I,cv2.COLOR_RGB2GRAY),bg); X3=[];x2=[]
ks=[k for k in ids if 210<=k<=480]; Fo=open('/tmp/g/w/ov.bin','wb'); np.array([len(ks)],np.int32).tofile(Fo); np.array([np.r_[c_['R'][ids.index(k)].ravel(),c_['t'][ids.index(k)],c_['f'][ids.index(k)],480,270,0] for k in ks],np.float32).tofile(Fo); Fo.close(); subprocess.run(['/tmp/c/ov','/tmp/g/w/mesh.bin','/tmp/g/w/ov.bin','/tmp/g/w/ov.raw','960','540'],check=True)
for a,k in enumerate(ks):
    z=np.fromfile('/tmp/g/w/ov.raw',np.float32,H*W,offset=a*H*W*16+H*W*12).reshape(H,W); z=1/np.maximum(z,1e-6) if 0<z.max()<5 else z; k2,d2=sift.detectAndCompute(cv2.cvtColor(np.array(A5[k]),cv2.COLOR_RGB2GRAY),None); mm=[p for p,q in cv2.BFMatcher().knnMatch(d1,d2,k=2) if p.distance<.72*q.distance]; R_,t_,f0=c_['R'][ids.index(k)],c_['t'][ids.index(k)],float(c_['f'][ids.index(k)])
    for p in mm:
        x,y_=k2[p.trainIdx].pt; zz=z[min(int(y_),H-1),min(int(x),W-1)]
        if zz>1: X3.append(R_.T@(np.array([(x-480)/f0*zz,(y_-270)/f0*zz,zz])-t_)); x2.append(k1[p.queryIdx].pt)
X3=np.float32(X3); x2=np.float32(x2); near=X3[:,2]>-3; X3,x2=X3[near],x2[near]; Kc=np.array([[590.5,0,480],[0,590.5,270],[0,0,1.]]); good,rv,tv,inl=cv2.solvePnPRansac(X3,x2,Kc,None,reprojectionError=3.,iterationsCount=5000); R_=cv2.Rodrigues(rv)[0]; Cc=(-R_.T@tv)[:,0]; print('room points',len(X3),'agree',len(inl),'camera',Cc.round(2),'yaw %.1f'%np.degrees(np.arctan2(R_[2,0],-R_[2,2])))
yy,xx=np.mgrid[0:H:4,0:W:4].astype(np.float32); d_=np.dstack([(xx-480)/590.5,(yy-270)/590.5,np.ones_like(xx)])@R_; to=np.array([-1.1-Cc[0],0,6.0-Cc[2]]); fw=to/np.linalg.norm(to); rt3=np.array([-fw[2],0,fw[0]]); 
if rt3@R_[0]<0: rt3=-rt3
s_=(np.array([-1.1,0,6.0])-Cc)@fw/(d_@fw); P=Cc+d_*s_[...,None]; rt=np.array([rt3[0],rt3[2]]); u=(P[...,0]+1.32)*rt[0]+(P[...,2]-4.81)*rt[1]; y=P[...,1]; ok=w4; sc=float(np.median(s_[ok])/590.5); print('one pixel is %.4f units'%sc,'she spans u %.2f..%.2f y %.2f..%.2f'%(u[ok].min(),u[ok].max(),y[ok].min(),y[ok].max())); J=json.load(open('/home/claude/playback/web/lab/w3d/scene.json'))
GU,GY=28,36; U0,U1,Y0,Y1=-2.7,2.7,-3.3,2.5; gu=np.linspace(U0,U1,GU); gy=np.linspace(Y0,Y1,GY); X_,Y_=np.meshgrid(gu,gy); d2=(X_[...,None]-u[ok])**2+(Y_[...,None]-y[ok])**2; w=np.exp(-d2/(2*.11**2))+1e-9*np.exp(-d2/(2*.9**2)); w/=w.sum(-1,keepdims=True); G=np.stack([(w@D[:,ok][:, :, k].T) for k in range(2)],-1).transpose(2,0,1,3); G[...,1]*=-1; G*=sc; print('field',G.shape,'units',G.min((0,1,2)).round(3),G.max((0,1,2)).round(3))
# best place to close the loop, then a soft hand-over
X=G.reshape(n,-1); V=np.gradient(X,axis=0); b=min(((np.abs(X[a]-X[e]).mean()+5*np.abs(V[a]-V[e]).mean(),a,e) for a in range(12,n-140) for e in range(a+132,n-1))); print('loop',b); a,e=b[1],b[2]; L=X[a:e].copy(); k=12
for i in range(k): t=(i+1)/(k+1); t=t*t*(3-2*t); L[-k+i]=L[-k+i]*(1-t)+X[a-k+i]*t
L-=L.mean(0); U,S,Vt=np.linalg.svd(L,full_matrices=False); K=12; print('kept',(S[:K]**2).sum()/(S**2).sum()); C=(U[:,:K]*S[:K]); mx=np.abs(Vt[:K]).max(1); C*=mx; B=Vt[:K]/mx[:,None]
J['move']=dict(fps=15,n=int(len(L)),k=K,grid=[GU,GY],box=[U0,U1,Y0,Y1],right=[round(float(rt[0]),4),round(float(rt[1]),4)],c=[round(float(x),4) for x in C.ravel()],b=[int(x) for x in np.round(B.ravel()*127)]); json.dump(J,open('/home/claude/playback/web/lab/w3d/scene.json','w'),separators=(',',':')); import os; print('scene',os.path.getsize('/home/claude/playback/web/lab/w3d/scene.json')//1024,'KB'); np.save('/tmp/g/her/move.npy',L)
h=L.reshape(-1,GY,GU,2); print('head side to side %.2f, ponytail tip %.2f, shoulders up and down %.3f'%(np.ptp(h[:,30,14,0]),np.ptp(h[:,4,12,0]),np.ptp(h[:,14,24,1])))
