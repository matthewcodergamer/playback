# cameras that the point solve left a little off: moved until the measured edges of the room sit on the picture
import sys; sys.path.insert(0,'/tmp/g'); from fitb import hl,vl,F,have; from fitc import *; from scipy.spatial.transform import Rotation as Ro
B=np.load('/tmp/g/bunks.npy'); T=np.load('/tmp/g/table.npy'); E=[circ(T[0],T[1],T[2],T[3])]+[circ(x,z,-11.3,2.) for x,z in ((30.16,36.13),(30.16,51.6),(45.62,51.6),(45.62,36.1))]+F(B[1],(32.8,38.8))+F(B[2],(57.,61.4))+F(B[0],(7.4,15.7))
def zl(x,y,z0,z1,n=60): return np.c_[np.full(n,x),np.full(n,y),np.linspace(z0,z1,n)]
ZB=64.0; E+=[vl(13.1,-14,11.2,ZB),vl(29.4,-14,11.2,ZB),hl(13.1,29.4,11.2,ZB),vl(30.9,-5.5,10,ZB),vl(43.8,-5.5,10,ZB),hl(30.9,43.8,-5.5,ZB),hl(30.9,43.8,10,ZB),hl(-17,67,15.1,64.21),zl(-17.27,15.1,1,64),zl(67.83,15.1,1,64),zl(67.7,9.8,32.3,56.4),zl(67.7,-5.4,32.3,56.4),vl(1.85,-15,15,44.5),vl(2.75,-15,15,44.5)]
for x in (2.8,22.6,42.4,62.2): E+=[zl(x-1.9,14.5,28.8,47.5),zl(x+1.9,14.5,28.8,47.5),hl(x-1.9,x+1.9,14.5,28.8),hl(x-1.9,x+1.9,14.5,47.5)]
def refine(k,sgs=(14,7,3,1.3),r=(1.6,.8)):
    R0,t0,f,p=CAM[k]; C0=-R0.T@t0
    def put(v): R=Ro.from_rotvec(np.radians(v[:3])).as_matrix()@R0; C=C0+v[3:6]; CAM[k]=(R,-R@C,f*np.exp(v[6]*.05),p)
    def J(v,sg):
        put(v); a=n=0
        for X in E: s,m=score(k,X,sg,12); a+=s; n+=m
        return -a/max(n,150)+.002*((v[:3]**2).sum()+.4*(v[3:]**2).sum())
    v=np.zeros(7); s0=-J(v,2)
    for sg in sgs:
        st=np.r_[np.full(3,r[0]),np.full(3,r[1]*1.6),1.5]*(sg/8)**.7; best=None
        for sign in (1,-1): q=minimize(J,v,args=(sg,),method='Nelder-Mead',options=dict(initial_simplex=np.vstack([v,v+np.diag(st*sign)]),maxiter=420,xatol=.004,fatol=1e-4)); best=q if best is None or q.fun<best.fun else best
        v=best.x
    put(v); return s0,-J(v,2),v
if __name__=='__main__':
    ks=sys.argv[1].split(','); out={}
    for k in ks:
        if k not in CAM: continue
        a,b_,v=refine(k); print(k,'edge %.2f -> %.2f'%(a,b_),'turn',v[:3].round(2),'shift',v[3:6].round(2),'lens %.3f'%np.exp(v[6]*.05),flush=True); GC.clear()
        out[k]=CAM[k]
    np.save('/tmp/g/pose_%s.npy'%ks[0],{k:(R,t,f) for k,(R,t,f,p) in out.items()},allow_pickle=True)
