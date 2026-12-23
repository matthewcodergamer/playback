import sys; sys.path.insert(0,'/tmp/h'); from yardlib import *
import subprocess
q_=PX/44
mos=cv2.imread('/tmp/h/mos.jpg')[...,::-1]; cov=cv2.imread('/tmp/h/moscov.jpg',0); 
x0,x1,y0,y1=[int(v) for v in ((-4.2+7)*PX,(9.9+7)*PX,(-2.4+6)*PX,(10.6+6)*PX)]; x0,y0=x0//16*16,y0//16*16; w_=(x1-x0)//16*16; h_=(y1-y0)//16*16; x1,y1=x0+w_,y0+h_; print('texture',w_,h_)
base=cv2.resize(mos,(TW,TH),interpolation=cv2.INTER_CUBIC)[y0:y1,x0:x1]; hole=(cv2.resize(cov,(TW,TH))[y0:y1,x0:x1]<19).astype(np.uint8); hole=cv2.dilate(cv2.morphologyEx(hole,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8)),np.ones((51,51),np.uint8))
s=8; b=cv2.resize(base,(w_//s,h_//s),interpolation=cv2.INTER_AREA); hh=cv2.resize(hole,(w_//s,h_//s),interpolation=cv2.INTER_NEAREST); b=cv2.inpaint(b,hh,9,cv2.INPAINT_TELEA); fill=cv2.GaussianBlur(cv2.resize(b,(w_,h_),interpolation=cv2.INTER_CUBIC),(0,0),5*q_); a=np.clip(cv2.GaussianBlur(hole.astype(np.float32),(0,0),8*q_)*2-.0,0,1)[...,None]; base=(base*(1-a)+fill*a)
N=48; X=10
def plate(fr,nm):
    I=[];M=[]
    for i in fr: a,m=view(int(i),True,7); I.append(a[y0:y1,x0:x1]);M.append(m[y0:y1,x0:x1])
    M=np.min(M,0); c=(M>250).astype(np.uint8); c=cv2.erode(c,np.ones((9,9),np.uint8)); D=cv2.distanceTransform(cv2.copyMakeBorder(c,1,1,1,1,cv2.BORDER_CONSTANT),cv2.DIST_L2,5)[1:-1,1:-1]; I=np.array(I)
    ref=base[c>0].reshape(-1,3); g=np.median(ref,0)/np.maximum(np.median(np.concatenate([q[c>0] for q in I[::12]]),0),1); g=np.clip(g,.7,1.4); fg=[g*np.median(np.concatenate([q[c>0] for q in I[::12]]),0).mean()/max(np.median(q[c>0],0).mean(),1) for q in I]; print(nm,len(I),'area %.2f'%c.mean(),'gain',g.round(2)); return I,D,fg
L=plate(np.arange(512,512+2*(N+X),2),'left'); Ce=plate(np.arange(62,62+2*(N+X),2),'centre'); r=np.arange(300,300+48,2); Rr=plate(np.r_[r,r[::-1]],'right')
# the wide light of every plate is taken from the common picture, so only what moves and the detail come from the plate
def even(q):
    I,D,g=q; c=(D>0).astype(np.float32); m=np.mean([I[j].astype(np.float32)*g[j] for j in range(0,len(I),4)],0); S=22*q_; bl=lambda a: cv2.GaussianBlur(a*c[...,None],(0,0),S)/np.maximum(cv2.GaussianBlur(c,(0,0),S),1e-3)[...,None]; return np.clip(bl(base.astype(np.float32))/np.maximum(bl(m),4),.45,2.2)
EV=[even(q) for q in (L,Ce,Rr)]; ref_=1
# where two plates overlap the one further inside its own area wins, softly
W=[np.minimum(q[1]/(14*q_),1) for q in (L,Ce,Rr)]; xx=(np.arange(w_)/w_)[None]
D=[q[1] for q in (L,Ce,Rr)]; pw=[(d+.01)**3 for d in D]; tot=sum(pw); ms=[pw[j]/tot*np.minimum(np.max(D,0)/(16*q_),1) for j in range(3)]; ms=[cv2.GaussianBlur(m.astype(np.float32),(0,0),2*q_)[...,None] for m in ms]; rest=1-sum(ms)
def fr(q,j,loop,z=0):
    I,_,g=q; a=I[j].astype(np.float32)*g[j]
    if loop and j<X: k=(j+.5)/X; a=a*k+I[j+N].astype(np.float32)*g[j+N]*(1-k)
    return a*EV[z]
F=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(w_,h_),'-r','15','-i','-','-c:v','libx264','-crf','26','-preset','veryslow','-pix_fmt','yuv420p','-movflags','+faststart','/tmp/h/w/yard.mp4'],stdin=subprocess.PIPE); K=[]
for j in range(N):
    a=base*rest+fr(L,j,1,0)*ms[0]+fr(Ce,j,1,1)*ms[1]+fr(Rr,j,0,2)*ms[2]; a=np.clip(a,0,255).astype(np.uint8); F.stdin.write(a.tobytes()); 
    if j in (0,16,32): K.append(a)
F.stdin.close(); F.wait(); cv2.imwrite('/tmp/h/w/yard.jpg',K[0][...,::-1],[1,86]); cv2.imwrite('/tmp/h/yliv.jpg',np.hstack(K)[...,::-1],[1,88]); np.savez('/tmp/h/w/yardtex.npz',u0=X0+x0/PX,u1=X0+x1/PX,v0=Y0+y0/PX,v1=Y0+y1/PX)
