# is each picture lined up with the measured furniture? tries small shifts and keeps note of the best one
import sys; sys.path.insert(0,'/tmp/g'); from pose import *; import frames2
B=np.load('/tmp/g/bunks.npy'); T=np.load('/tmp/g/table.npy'); Gp={'table':[circ(*T)],**{'s%d'%i:[circ(x,z,-11.3,2.)] for i,(x,z) in enumerate(((30.16,36.13),(30.16,51.6),(45.62,51.6),(45.62,36.1)))},'b10':F(B[1],(7.4,15.7)),'b11':F(B[0],(32.8,38.8)),'b12':F(B[2],(57.,61.4))}
B0=[24.67,4.86,18.18,.75,.75,2.25,1.33,.47,.1,-7.2,-8.07,-10.82,-11.22]; Gp['b10']=F(B0,(7.4,15.9)); out={}
def sc(k,X,dx,dy,g):
    R,t,f,_=CAM[k]; q=X@R.T+t; z=q[:,2]; ok=z>1; u=q[:,0]/np.where(ok,z,1)*f*1600+799.5+dx; v=q[:,1]/np.where(ok,z,1)*f*1600+449.5+dy; ok&=(u>30)&(v>30)&(u<1570)&(v<840); tx=np.gradient(u); ty=np.gradient(v); l=np.hypot(tx,ty)+1e-6; nx,ny=-ty/l,tx/l; h=cv2.remap(g,u.astype(np.float32)[None],v.astype(np.float32)[None],cv2.INTER_LINEAR)[0]; s=np.sqrt(np.maximum(h[:,0]*nx*nx+h[:,1]*ny*ny+2*h[:,2]*nx*ny,0)); w=ok*(h[:,3]>.9); return (np.minimum(s,10)*w).sum(),w.sum()
S=np.arange(-32,33,4)
for k in frames2.FR:
    g=grad(k,2.5); r={}
    for n,L in Gp.items():
        M_=np.zeros((len(S),len(S))); c=0
        a=[sc(k,X,0,0,g) for X in L]; c=sum(x[1] for x in a)
        if c<90: continue
        for i,dy in enumerate(S):
            for j,dx in enumerate(S):
                q=[sc(k,X,dx,dy,g) for X in L]; M_[i,j]=sum(x[0] for x in q)/max(sum(x[1] for x in q),1)
        i,j=np.unravel_index(M_.argmax(),M_.shape); r[n]=(int(S[j]),int(S[i]),round(float(M_[8,8]),1),round(float(M_.max()),1),int(c))
    GC.clear(); out[k]=r
np.save('/tmp/g/align.npy',out,allow_pickle=True)
for k,r in out.items():
    b=[(n,)+v for n,v in r.items() if max(abs(v[0]),abs(v[1]))>=8 and v[3]>1.25*v[2]]
    if b: print(k,b)
