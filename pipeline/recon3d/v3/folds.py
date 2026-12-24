# the real folds of her shirt: her body is placed into one sharp 4K moment by the print, seams and sleeve ends, and the light and dark of the cloth is laid flat onto the shirt map
import cv2,numpy as np,json,sys; from PIL import Image; from scipy.optimize import least_squares
OUT='/home/claude/playback/web/lab/w3d'; W,H=2048,1024; Y0,Y1=-.5,-8.1; rig=json.load(open('/tmp/g/her/rig.json')); ps=np.radians(rig['psi']); c_,s_=np.cos(ps),np.sin(ps); AX=np.array(rig['axis'])
b=np.load('/tmp/g/her/body.npz'); v=b['v'][b['k']==0]-AX; X=v[:,0]*c_-v[:,2]*s_; Z=v[:,0]*s_+v[:,2]*c_; a=np.arctan2(X,Z); r=np.hypot(X,Z); k=np.abs(X)<1.62; R=np.zeros((64,128)); C=np.zeros((64,128)); ij=(np.clip(((v[:,1]-Y0)/(Y1-Y0)*64).astype(int),0,63)[k],((a+np.pi)/(2*np.pi)*128).astype(int).clip(0,127)[k]); np.add.at(R,ij,r[k]); np.add.at(C,ij,1); g=lambda x: cv2.GaussianBlur(np.hstack([x,x,x]).astype(np.float32),(0,0),1.6)[:,128:256]; R=g(R)/np.maximum(g(C),1e-3); R=cv2.resize(np.hstack([R]*3).astype(np.float32),(W*3,H),interpolation=cv2.INTER_CUBIC)[:,W:2*W]
S=np.array(Image.open(OUT+'/shirt.webp').convert('RGB')); m=S[...,0]>150; ys,xs=np.nonzero(m); left=xs<np.percentile(xs,8); It=(xs[left].min(),ys[left].min()); Ib=(xs[left].min()+4,ys[left].max())
def P(A,y): A=np.radians(A); i=int(np.clip((y-Y0)/(Y1-Y0)*H,0,H-1)); j=int((A+np.pi)/(2*np.pi)*W)%W; q=R[i,j]; return [q*np.sin(A),y,q*np.cos(A)]
tx=lambda p: P(np.degrees((p[0]+.5)/W*2*np.pi-np.pi),Y0+(p[1]+.5)/H*(Y1-Y0)); yoke=lambda A: (lambda q: -2.66-.66*(.5*(q+np.sqrt(q*q+.006))))((np.radians(abs(A))-np.radians(10))/np.radians(50))
I=cv2.imread('/tmp/g/k4/1107.jpg'); px=lambda x,y: (560+x*1.384,500+y*1.383)
pts=[(tx(It),px(225,553),1),(tx(Ib),px(240,620),1),(P(-58,yoke(58)),px(250,697),0.),(P(58,yoke(58)),px(556,692),0.),(P(0,-3.3),px(389,775),.7),(P(0,-6.9),px(374,1175),.7),([-2.28,-4.15,.27],px(186,808),.5),([2.28,-4.15,.27],px(738,822),.15),(P(0,-2.66),px(392,735),.4)]
F=595.88*4
def proj(q,p): rx,ry,rz,x,y,z=p; Rm=cv2.Rodrigues(np.array([rx,0,0.]))[0]@cv2.Rodrigues(np.array([0,ry,0.]))[0]; Rm=cv2.Rodrigues(np.array([0,0,rz]))[0]@Rm; c=np.asarray(q)@Rm.T*np.array([1,-1,-1])+[x,y,z]; return np.stack([c[...,0]/c[...,2]*F+1920,c[...,1]/c[...,2]*F+1080],-1),c[...,2]
f=lambda p: np.concatenate([w*(proj(np.array(q,float),p)[0]-np.array(u))/20 for q,u,w in pts]+[np.array([(p[0]-TILT)*6,p[2]*4])])
best=None; TILT=np.radians(float(sys.argv[1]) if len(sys.argv)>1 else 20)
for ry in (-.5,0,.5): 
    s=least_squares(f,[.3,ry,0,-1.5,0,14.],loss='soft_l1'); best=s if best is None or s.cost<best.cost else best
p=best.x; print('tilt %.0f turn %.0f roll %.0f distance %.1f; miss px'%(*np.degrees(p[:3]),p[5]),[int(np.hypot(*(proj(np.array(q,float),p)[0]-np.array(u)))) for q,u,_ in pts])
A=(np.arange(W)+.5)/W*2*np.pi-np.pi; Y=Y0+(np.arange(H)+.5)/H*(Y1-Y0); A,Y=np.meshgrid(A,Y); Q=np.stack([R*np.sin(A),Y,R*np.cos(A)],-1); u,z=proj(Q,p)
img=cv2.GaussianBlur(I,(0,0),1.6); hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV); o=((hsv[...,0]<14)|(hsv[...,0]>175))&(hsv[...,1]>150)&(hsv[...,2]>70); o=cv2.erode(o.astype(np.uint8),np.ones((13,13)))
sm=lambda X_: cv2.remap(X_,u[...,0].astype(np.float32),u[...,1].astype(np.float32),cv2.INTER_LINEAR,borderValue=0)
L=np.log(sm(img[...,2].astype(np.float32))+10); ok=(sm(o*255)>200)&(np.abs(A)<np.radians(64))&(Y<-.95)&(Y>-7.15); ok&=cv2.dilate((np.abs(S[...,1].astype(int)-128)>14).astype(np.uint8),np.ones((5,5)))==0; ok&=cv2.dilate((S[...,0]>40).astype(np.uint8),np.ones((9,9)))==0; w=ok.astype(np.float32); G=lambda x,s: cv2.GaussianBlur(x.astype(np.float32),(0,0),s)
D=(L-G(L*w,95)/np.maximum(G(w,95),1e-3))*w; D=G(D,2.0)/np.maximum(G(w,2.0),.25); D*=np.clip(G(w,26)*1.9-.75,0,1); print('seen %.2f of the back, fold contrast %.3f'%(ok[:, 640:1408].mean(),D[ok].std()))
# where hair hid the cloth the folds fade out; the same folds, mirrored, carry on round the front
S[...,2]=np.clip(128+D*230,0,255).astype(np.uint8); Image.fromarray(S).save(OUT+'/shirt.webp',quality=92,method=6); cv2.imwrite('/tmp/k/f.jpg',np.vstack([S[:,512:1536,2],cv2.resize(cv2.cvtColor(sm(I),cv2.COLOR_BGR2GRAY)[:,512:1536],(1024,1024))]))
J=I.copy()
for q,uu,_ in pts: t=proj(np.array(q,float),p)[0]; cv2.circle(J,tuple(int(x) for x in t),12,(0,255,0),3); cv2.circle(J,tuple(int(x) for x in uu),8,(255,255,0),-1)
cv2.imwrite('/tmp/k/g.jpg',cv2.resize(J[500:2160,500:1900],None,fx=.6,fy=.6))
