# her shirt laid flat: across = angle round her (0 = middle of the back), down = height. red: the print, green: stitching and seams; and a swatch of the recorded weave
import cv2,numpy as np,json; from PIL import Image
OUT='/home/claude/playback/web/lab/w3d'; W,H=2048,1024; Y0,Y1=-.5,-8.1; rig=json.load(open('/tmp/g/her/rig.json')); ps=np.radians(rig['psi']); c_,s_=np.cos(ps),np.sin(ps); AX=np.array(rig['axis'])
A=(np.arange(W)+.5)/W*2*np.pi-np.pi; Y=Y0+(np.arange(H)+.5)/H*(Y1-Y0); A,Y=np.meshgrid(A,Y)
b=np.load('/tmp/g/her/body.npz'); v=b['v'][b['k']==0]-AX; X=v[:,0]*c_-v[:,2]*s_; Z=v[:,0]*s_+v[:,2]*c_; a=np.arctan2(X,Z); r=np.hypot(X,Z); k=np.abs(X)<1.62
# radius of the shirt at each angle and height
R=np.zeros((64,128)); C=np.zeros((64,128)); np.add.at(R,(np.clip(((v[:,1]-Y0)/(Y1-Y0)*64).astype(int),0,63)[k],((a+np.pi)/(2*np.pi)*128).astype(int).clip(0,127)[k]),r[k]); np.add.at(C,(np.clip(((v[:,1]-Y0)/(Y1-Y0)*64).astype(int),0,63)[k],((a+np.pi)/(2*np.pi)*128).astype(int).clip(0,127)[k]),1)
g=lambda x: cv2.GaussianBlur(np.hstack([x,x,x]).astype(np.float32),(0,0),1.6)[:,128:256]; R=g(R)/np.maximum(g(C),1e-3); R=cv2.resize(np.hstack([R,R,R]).astype(np.float32),(W*3,H),interpolation=cv2.INTER_CUBIC)[:,W:2*W]
# the print, where the 4K pictures show it: place in the unrolled cut-outs
lx,lz=R*np.sin(A),R*np.cos(A); wx,wz=lx*c_+lz*s_+AX[0],-lx*s_+lz*c_+AX[2]; ang=np.degrees(np.arctan2((wx+.95)/1.35,wz-5.23)); px=(ang+110)/220*1200; py=(Y+.6)/-3.5*700
u=(px-432)/455; t0=157+(142-157)*u; t1=265+(237-265)*u; q=(py-t0)/(t1-t0); word=cv2.imread('/tmp/k/word.png',0).astype(np.float32); k=word.shape[1]/532.; mx=(u*512+10)*k; my=(q*125+10)*k; pr=cv2.remap(word,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_AREA,borderValue=0); pr=cv2.GaussianBlur(pr,(0,0),1.3)
# stitch lines
D=np.zeros((H,W),np.float32); u1=lx; wd=lambda d,w: np.exp(-(d/w)**2)
q_=(np.abs(A)-np.radians(10))/np.radians(50); yoke=-2.66-.66*(.5*(q_+np.sqrt(q_*q_+.006))); dash=.55+.45*np.sign(np.sin(lx*2*np.pi/.085)); dv=.55+.45*np.sign(np.sin(Y*2*np.pi/.085)); bk=np.abs(A)<np.radians(66)
for o in (.045,-.045): D+=bk*(1.1*dash*wd(Y-yoke-o,.017)); D+=(Y<yoke)*(np.abs(A)<.5)*1.1*dv*wd(lx-o,.017)
D-=bk*.28*wd(Y-yoke+.012,.016); D-=(Y<yoke)*(np.abs(A)<.5)*.25*wd(lx,.014)
arm=np.radians(60)+np.radians(7)*np.clip((-Y-1.)/2.2,0,1.2)                                         # where the sleeve is set in
for s in (-1,1):
    m=(Y<-.95)&(Y>-3.75); 
    for o in (.05,.13): D+=m*.9*dv*wd((A*s-arm+0*o)*R+o,.013)
    D-=m*.35*wd((A*s-arm)*R,.02)
D+=.9*dash*wd(Y+7.02,.014)-.25*wd(Y+7.00,.03)
sl=np.abs(A)>np.radians(72); D+=sl*.55*np.sign(np.sin(A*160))*wd(Y+3.98,.014)
G=np.clip(128+D*105,0,255); img=np.dstack([pr,G,np.zeros_like(G)]).clip(0,255).astype(np.uint8); Image.fromarray(img).save(OUT+'/shirt.webp',quality=90,method=6)
# weave
I=cv2.cvtColor(cv2.imread('/tmp/g/k4/0939.jpg'),cv2.COLOR_BGR2GRAY).astype(np.float32)[1760:1890,1000:1130]; n_=130; I=np.log(I+12); I-=cv2.GaussianBlur(I,(0,0),6); F=np.abs(np.fft.fftshift(np.fft.fft2(I*np.hanning(n_)[:,None]*np.hanning(n_),(520,520)))); yy,xx=np.mgrid[-260:260,-260:260]; F[np.hypot(xx,yy)<35]=0; F[np.hypot(xx,yy)>200]=0; j=np.unravel_index(F.argmax(),F.shape); fy,fx=j[0]-260,j[1]-260; per=520/np.hypot(fx,fy); th=np.degrees(np.arctan2(fy,fx)); print('ribs every %.1f px at %.0f deg'%(per,th))
z=8/per; M=cv2.getRotationMatrix2D((65,65),th,z); N_=72; M[:,2]+=N_/2-65; q=cv2.warpAffine(I,M,(N_+16,N_+16),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); w=np.linspace(0,1,16); t=q[:64,:64].copy(); t[:,:16]=q[:64,:16]*w+q[:64,64:80]*(1-w); q2=q[64:80,:64].copy(); q2[:,:16]=q[64:80,:16]*w+q[64:80,64:80]*(1-w); t[:16]=t[:16]*w[:,None]+q2*(1-w[:,None]); t/=t.std()*2.6; Image.fromarray(np.clip(128+t*127,0,255).astype(np.uint8)).save(OUT+'/weave.png')
cv2.imwrite('/tmp/k/a.jpg',np.vstack([img[...,::-1][:,512:1536],np.dstack([np.tile(cv2.resize(np.array(Image.open(OUT+'/weave.png')),(256,256)),(1,4))]*3)]))
