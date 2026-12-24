# views.py: what shows through the panes, all brought to the same light as the room: yard behind the end window, corridor and door window, yard behind the three windows
import sys; sys.path.insert(0,'/tmp/v4'); from meas import *; from plate3 import view as vw; import json
from scipy.interpolate import griddata
q=np.load('/tmp/v4/coarse.npz'); nm=[str(a) for a in q['names']]; import coarse; Z=coarse.goodframes(); GA={k:(np.exp(q['G'][i])*np.array(Z['G'][i]))[::-1] for i,k in enumerate(nm)}   # BGR
even=lambda I,k: np.clip(I.astype(np.float32)/GA[k],0,255)
V=np.zeros((2048,2048,3),np.float32); P=cv2.imread('/tmp/v4/plate.png').astype(np.float32)/GA['1011']; V[:680]=P; V[680:684]=P[-1:]
J,_,_=rect_('0799',2,64.14,32.,42.8,-4.5,9.,25.4); J=even(J,'0799'); a=J[:, :int(5.0*25.4)]; h=J.shape[0]; w=J.shape[1]; O=np.zeros_like(J); n=a.shape[1]; O[:,:n]=a; b=a[:,::-1]; O[:,n:2*n]=b[:,:min(n,w-n)]; O[:,2*n:]=a[:,:w-2*n]; k=np.clip(1-np.abs(np.arange(w)-n)/10.,0,1)[None,:,None]*.5; O=O*(1-k)+cv2.GaussianBlur(O,(0,0),6)*k; O[:14]=O[14:28][::-1]; O[-6:]=O[-12:-6][::-1]; V[684:684+min(340,h),4:4+w]=O[:340]
J,_,_=rect_('m_0191',2,64.14,20.98,22.5,-1.45,5.0,60); D=np.zeros((340,85,3),np.float32); y=(J!=np.array([60,0,60])).any(-1).all(1); t=int(np.argmax(y))+3; J=even(J[t:],'m_0191'); hh=340-int(340*(t/ (6.45*60))); J=cv2.resize(J,(85,hh),interpolation=cv2.INTER_AREA); D[-hh:]=J; top=340-hh; D[:top]=J[4:4+top][::-1]*np.linspace(.55,1,top)[:,None,None]; V[684:1024,300:385]=D
# ---- the yard: the living picture for the whole width, sharper pieces filmed through the panes on top
S=7.4; x0,x1,y0,y1=-130.,146.7,-62.,75.; W,H=2048,int((y1-y0)*S); D_=110.; Jj=json.load(open('/home/claude/playback/web/lab/w3d/scene.json')); nx,ny=Jj['yard']['grid']; g=np.fromfile('/home/claude/playback/web/lab/w3d/yard.bin','<f4').reshape(-1,5)[:nx*ny]; e=np.array(Jj['yard']['eye']); Y=cv2.imread('/home/claude/playback/web/lab/w3d/yard.jpg'); d=g[:,:3]-e; s=(-D_-e[2])/np.minimum(d[:,2],-1); Q=e+d*s[:,None]
X,YY=np.meshgrid(np.arange(W//4)*4/S+x0+2/S,y1-np.arange(H//4+1)*4/S-2/S); u=griddata(Q[:,:2],g[:,3],(X,YY)); v=griddata(Q[:,:2],g[:,4],(X,YY)); u=cv2.resize(np.nan_to_num(u,nan=-1).astype(np.float32),(W,H)); v=cv2.resize(np.nan_to_num(v,nan=-1).astype(np.float32),(W,H)); I=cv2.remap(Y,u*Y.shape[1]-.5,v*Y.shape[0]-.5,cv2.INTER_CUBIC,borderValue=(0,0,0)).astype(np.float32); ok=((u>.03)&(u<.97)&(v>.02)&(v<.98)).astype(np.float32)
# the solid middle, mirrored to both sides
cx0,cx1=int((-75-x0)*S),int((33-x0)*S); idx=np.arange(W); sp=cx1-cx0; r=np.abs((idx-cx0)%(2*sp)); r=np.where(r>=sp,2*sp-1-r,r)+cx0; I=I[:,r]; ok=ok[:,r]; rows=np.flatnonzero(ok.mean(1)>.9); I[:rows[0]]=I[rows[0]]; I[rows[-1]:]=I[rows[-1]]; I=I/np.array([1.02,1.02,1.0])
det=I-cv2.GaussianBlur(I,(0,0),1.6); I=np.clip(I+det*.7,0,255)
for k,(xa,xb,ya,yb) in (('m_0157',(12,46,-30,4)),('b_0012',(-13.4,16.6,-31,4.6))):
    A,m=vw(k,D_,x0,x1,y0,y1,S); A=A[:H,:W]; m=m[:H,:W]; xx=np.arange(A.shape[1])/S+x0; yy_=y1-np.arange(A.shape[0])/S; m&=((xx>xa)&(xx<xb))[None]&((yy_>ya)&(yy_<yb))[:,None]; 
    if k=='b_0012' and xa>-20: bl=(A[...,0].astype(int)-A[...,2]>10)|((np.abs(A[...,0].astype(int)-A[...,2])<14)&(A[...,1]>90)); m&=~(cv2.dilate(bl.astype(np.uint8),np.ones((15,15)))>0)
    if m.sum()<400: print('few',k); continue
    f=np.clip(cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)/(4.5*S),0,1)[...,None]; f=f*f*(3-2*f); G_=even(A,k); mu=(I[:A.shape[0],:A.shape[1]]*f).sum((0,1))/f.sum(); ms=(G_*f).sum((0,1))/f.sum(); G_=np.clip(G_*(mu/ms)**(.55 if k=='b_0012' else .25),0,255); I[:A.shape[0],:A.shape[1]]=I[:A.shape[0],:A.shape[1]]*(1-f)+G_*f; print(k,int(m.sum()))
I=I*np.array([.90,.88,.90]); V[1028:1028+H]=I[:1020]; V[1028+H:]=I[-1]; cv2.imwrite('/tmp/v4/view.png',np.clip(V,0,255).astype(np.uint8)); cv2.imwrite('/tmp/v4/view.jpg',np.clip(V,0,255).astype(np.uint8),[1,88]); json.dump(dict(x0=x0,y1=y1,S=S,D=D_),open('/tmp/v4/yard2.json','w')); print(H)
