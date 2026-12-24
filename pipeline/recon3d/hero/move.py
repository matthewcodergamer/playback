# Her movement, taken from the CMU motion capture database (free for any use): one clean stride of a normal walk, and a stretch of someone just standing and waiting.
import numpy as np,json; from cyc import cycle,load; from scipy.spatial.transform import Rotation as Ro,Slerp
MAP=dict(hips='Hips',spine='LowerBack',chest='Spine1',neck='Neck1',head='Head',clavR='RightShoulder',armR='RightArm',foreR='RightForeArm',handR='RightHand',thighR='RightUpLeg',shinR='RightLeg',footR='RightFoot',toeR='RightToeBase',clavL='LeftShoulder',armL='LeftArm',foreL='LeftForeArm',handL='LeftHand',thighL='LeftUpLeg',shinL='LeftLeg',footL='LeftFoot',toeL='LeftToeBase'); B=list(MAP)
QT=np.array([[-1,0,0],[0,1,0],[0,0,-1.]])      # the capture's T-pose faces +z with its right at -x; she faces -z with her right at +x
def axes(f): f=np.array([f[0],0,f[1]])/np.hypot(*f); r=np.cross(f,[0,1,0]); return np.stack([r,[0,1,0],-f])
def track(nm,G,hd,i): T0=G[0]; Q=axes(hd); return np.stack([Q@G[i,nm.index(MAP[b])]@T0[nm.index(MAP[b])].T@QT.T for b in B]),Q
def quat(M): q=Ro.from_matrix(M).as_quat(); return q      # x y z w
def smooth_sign(q):
    for i in range(1,len(q)): q[i]=np.where((q[i]*q[i-1]).sum(-1,keepdims=True)<0,-q[i],q[i])
    return q
def mirror(q): return q*np.array([1,-1,-1,1])
sw=[B.index(b[:-1]+('L' if b[-1]=='R' else 'R')) if b[-1] in 'RL' else i for i,b in enumerate(B)]
def stride(f,a,b,N=32):
    nm,G,P,dt,D,out,vel,sz=cycle(f,0); hd=(P[b,0]-P[a,0])[[0,2]]; spd=np.hypot(*hd)/(b-a)/dt/sz; t=a+(b-a)*np.arange(N+1)/N; q=[];pos=[]
    for x in t:
        i=int(x); g=x-i; m0,Q=track(nm,G,hd,i); m1,_=track(nm,G,hd,min(i+1,len(G)-1)); q.append(quat(m0)*(1-g)+quat(m1)*np.sign((quat(m0)*quat(m1)).sum(-1,keepdims=True))*g); p=P[i]*(1-g)+P[min(i+1,len(P)-1)]*g; c=P[a,0]+(P[b,0]-P[a,0])*(x-a)/(b-a); pos.append(np.stack([Q@(p[nm.index(n)]-np.array([c[0],0,c[2]])) for n in('Hips','RightFoot','LeftFoot','RightToeBase','LeftToeBase')])/sz)
    q=smooth_sign(np.array(q)); q/=np.linalg.norm(q,axis=-1,keepdims=True); pos=np.array(pos); k=np.arange(N+1)/N
    e=q[-1]*np.sign((q[-1]*q[0]).sum(-1,keepdims=True))-q[0]; q=q-(k[:,None,None]-.5)*e; pos=pos-(k[:,None,None]-.5)*(pos[-1]-pos[0]); q=q[:-1]; pos=pos[:-1]      # joins up with itself
    m=mirror(np.roll(q,-N//2,0)[:,sw]); m*=np.sign((m*q).sum(-1,keepdims=True)); q=q+m; q/=np.linalg.norm(q,axis=-1,keepdims=True); pm=np.roll(pos,-N//2,0)[:,[0,2,1,4,3]]*np.array([-1,1,1]); pos=(pos+pm)/2; return q,pos,(b-a)*dt,spd
if __name__=="__main__":
    q,pos,T,spd=stride('82_11.bvh',289,434); print('stride %.2f s, %.2f leg lengths a second'%(T,spd))
    eu=lambda b: Ro.from_quat(q[:,B.index(b)]).as_euler('YXZ',degrees=True)
    for b in('hips','spine','chest','neck','head','armR','foreR','handR','thighR','shinR','footR'): e=eu(b); print('%-7s yaw %5.1f..%5.1f  pitch %5.1f..%5.1f  roll %5.1f..%5.1f'%(b,*np.r_[e[:,0].min(),e[:,0].max(),e[:,1].min(),e[:,1].max(),e[:,2].min(),e[:,2].max()]))
    print('hip height',pos[:,0,1].round(3)[::4],'side',pos[:,0,0].round(3)[::4]); print('right ankle height',pos[:,1,1].round(3)[::2]); print('right ankle fwd',(-pos[:,1,2]).round(2)[::2]); print('foot pitch',eu('footR')[::2,1].round(0)); print('toe pitch',eu('toeR')[::2,1].round(0))
    np.savez('stride.npz',q=q,pos=pos,T=T,spd=spd,B=B)
    # standing and waiting
    for f in('40_10.bvh','77_02.bvh','82_08.bvh'):
        nm,par,G,P,dt=load(f); h=P[:,0]; I=nm.index; L=P[:,I('LeftHand')]-h; R=P[:,I('RightHand')]-h; W=int(6/dt); best=[]
        for a in range(0,len(h)-W,int(.5/dt)): s=slice(a,a+W); drift=np.ptp(h[s][:,[0,2]],axis=0).max(); up=max(L[s][:,1].max(),R[s][:,1].max()); best.append((round(float(drift+2*max(0,up)),2),a,round(float(drift),2),round(float(up),2)))
        print(f,sorted(best)[:3])
