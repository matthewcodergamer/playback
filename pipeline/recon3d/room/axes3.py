# true room axes from the whole cell: up from the floor, x along the back wall and the bunk ends
import numpy as np
d=np.load('/tmp/c/room.npz'); P=d['P']; rng=np.random.default_rng(0)
def plane(Q,n0,tol=.35,it=4000):
    best=(0,None)
    for _ in range(it):
        a,b,c=Q[rng.choice(len(Q),3,replace=False)]; n=np.cross(b-a,c-a); l=np.linalg.norm(n)
        if l<1e-6: continue
        n/=l; 
        if abs(n@n0)<.97: continue
        k=(np.abs((Q-a)@n)<tol).sum()
        if k>best[0]: best=(k,(n,a))
    n,a=best[1]; s=np.abs((Q-a)@n)<tol*1.5; c=Q[s].mean(0); n=np.linalg.svd(Q[s]-c)[2][2]; n*=np.sign(n@n0); return n,c,s.sum(),np.abs((Q[s]-c)@n).std()
fl=plane(P[(P[:,1]<-16)&(P[:,1]>-21)],np.array([0,1.,0])); bk=plane(P[(P[:,2]>60)&(P[:,0]>-10)&(P[:,1]>-15)],np.array([0,0,1.])); ew=plane(P[(P[:,0]>58)&(P[:,1]>-15)],np.array([1.,0,0]),.6); lw=plane(P[(P[:,0]<-19.5)&(P[:,2]>28)&(P[:,2]<41)],np.array([1.,0,0])); ww=plane(P[(P[:,2]<4.5)&(P[:,2]>-1)&(P[:,0]>5)&(P[:,0]<45)],np.array([0,0,1.]))
for n_,q in (('floor',fl),('back wall',bk),('end wall',ew),('left wall',lw),('window wall',ww)): print(n_,'normal',q[0].round(3),'through',q[1].round(1),'points',q[2],'spread %.2f'%q[3])
Y=fl[0]; yaw=lambda n: np.degrees(np.arctan2(n[0],n[2])) if abs(n[2])>.5 else np.degrees(np.arctan2(-n[2],n[0])); print('turned by',[ (k,round(yaw(q[0]),2)) for k,q in (('back',bk),('end',ew),('left',lw),('window wall',ww))])
Z=bk[0]-Y*(bk[0]@Y); Z/=np.linalg.norm(Z); X=np.cross(Y,Z); N=np.stack([X,Y,Z]); print('angles between walls (deg)',np.degrees(np.arccos(abs(bk[0]@ew[0]))).round(1),np.degrees(np.arccos(abs(bk[0]@lw[0]))).round(1),'floor/back',np.degrees(np.arccos(abs(bk[0]@Y))).round(1)); q=P@N.T; print('in true axes: floor y',np.median((P[(np.abs((P-fl[1])@fl[0])<.5)]@N.T)[:,1]).round(2),'back z',(bk[1]@N.T)[2].round(2),'end x',(ew[1]@N.T)[0].round(2),'left x',(lw[1]@N.T)[0].round(2),'window wall z',(ww[1]@N.T)[2].round(2)); np.savez('/tmp/c/true.npz',N=N,floor=np.median((P[(np.abs((P-fl[1])@fl[0])<.5)]@N.T)[:,1]))
g=np.load('/tmp/h/w/window.npz'); a=np.load('/tmp/h/w/axes.npz'); print('glass corners in true axes',(((g['Q']-a['O'])@a['B'].T)@N.T).round(2).tolist())
