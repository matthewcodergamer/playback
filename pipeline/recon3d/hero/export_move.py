# The recorded movement for the page: turns of each bone against her standing pose, 32 moments of the stride and 12 seconds of standing about
import numpy as np,json,base64; from rig import *; from cyc import load; from move import track,quat,smooth_sign,axes
UP=['hips','spine','chest','neck','head','clavL','armL','foreL','handL','clavR','armR','foreR','handR']
def rel(q): return np.stack([[ (Ro.from_euler('x',FIX.get(b,0),degrees=True)*Ro.from_quat(q[i,SB.index(b)])*BIND[b].inv()).as_quat() for b in UP] for i in range(len(q))])
W_=smooth_sign(rel(S['q'])); pos=S['pos']; T,spd=float(S['T']),float(S['spd'])
nm,par,G,P,dt=load('82_08.bvh'); a,b=60,1000; f=np.array([0.,1.]); 
D=G[a:b:4]; hd=[]; 
# the way he faces: across his hips
I=nm.index; r=P[a:b,I('RightUpLeg')]-P[a:b,I('LeftUpLeg')]; r=r.mean(0); fw=np.cross([0,1,0],r); print('facing',fw.round(2)); q=np.stack([quat(track(nm,G,fw[[0,2]],i)[0]) for i in range(a,b,12)]); q=smooth_sign(q); n=len(q); k=14
for i in range(k): u=i/k; m=q[n-k+i]*np.sign((q[n-k+i]*q[i]).sum(-1,keepdims=True)); q[i]=q[i]*u+m*(1-u)
q=q[:n-k]; q/=np.linalg.norm(q,axis=-1,keepdims=True); Q_=axes(fw[[0,2]]); sz=15.9; h=np.array([Q_@(P[i,0]-P[a:b,0].mean(0)) for i in range(a,b,12)])/sz
for i in range(k): u=i/k; h[i]=h[i]*u+h[n-k+i]*(1-u)
h=h[:n-k]; R_=smooth_sign(rel(q)); fps=1/(12*dt); print('standing',len(q),'moments at %.1f a second'%fps,'hips move',np.ptp(h,axis=0).round(3))
for i,b in enumerate(UP):        # only how he shifts about, not which way he happened to look or hold his arms
    r=Ro.from_quat(R_[:,i]); m=r.mean(); k=.0 if b in('neck','head') else .25; q_=(Ro.from_rotvec(m.as_rotvec()*k)*(m.inv()*r)); R_[:,i]=q_.as_quad() if 0 else q_.as_quat()
R_=smooth_sign(R_)
mean=lambda b: Ro.from_quat(R_[:,UP.index(b)]).mean().as_euler('YXZ',degrees=True).round(1)
for b in UP: print(b,mean(b),end='  ')
i16=lambda x: base64.b64encode(np.round(x*32000).astype('<i2').tobytes()).decode()
ph=np.arange(33)%32; an=pos[ph,1]; pit=np.array([Ro.from_quat(S['q'][i,SB.index('footR')]).as_euler('YXZ')[1] for i in ph]); fwd=-an[:,2]; way=fwd+spd*T*np.arange(33)/32; st=.62; g=lambda y,p: np.interp(p,np.arange(33)/32,y); w=np.linspace(0,1,13); prog=(g(way,st+(1-st)*w)-g(way,st))/(g(way,1)-g(way,st)); rise=g(an[:,1],st+(1-st)*w); rise-=rise[0]*(1-w)+rise[-1]*w; ps=g(pit,st+(1-st)*w); pp=g(pit,st*w)
print('\nprog',prog.round(2),'\nrise',rise.round(3),'\npitch in the air',np.degrees(ps).round(0),'\npitch on the ground',np.degrees(pp).round(0))
json.dump(dict(up=UP,n=32,walk=i16(W_),idle=i16(R_),ni=len(R_),fps=fps,T=round(T,4),spd=round(spd,4),hip=np.round(pos[:,0,:2]-[0,pos[:,0,1].mean()],4).tolist(),sway=np.round(h[:,[0,2]],4).tolist(),prog=prog.round(3).tolist(),rise=rise.round(4).tolist(),air=ps.round(3).tolist(),ground=pp.round(3).tolist(),land=round(float(fwd[0]),3),joints={b:J[b].round(4).tolist() for b in BN},bones=BN,parents=[PAR[b] for b in BN]),open('move.json','w'))
