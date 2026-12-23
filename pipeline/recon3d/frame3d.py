# the room in walls-and-floor axes: x along the window wall (right), y up, z from the wall into the room; unit = window width 7.5 -> metres
import numpy as np,pycolmap,cv2
p=np.load('/tmp/h/w/prep.npz'); w=np.load('/tmp/h/w/window.npz'); Q=w['Q']; f=float(p['f']); ids=list(p['id']); R=p['R'];t=p['t']
X=(Q[1]-Q[0]+Q[2]-Q[3]); X/=np.linalg.norm(X); n=w['n']; Y=np.cross(n,X); Y/=np.linalg.norm(Y); 
if Y@(Q[0]-Q[3])<0: Y=-Y
Z=np.cross(X,Y); print('Z.n',Z@n); O=Q.mean(0); B=np.stack([X,Y,Z])   # room = B(world-O)
C=np.array([-R[k].T@t[k] for k in range(len(ids))]); c=(C-O)@B.T; print('cameras x',c[:,0].min().round(1),c[:,0].max().round(1),'y',c[:,1].min().round(1),c[:,1].max().round(1),'z',c[:,2].min().round(1),c[:,2].max().round(1)); print('head',((np.array([-6.84,-.73,2.4])-O)@B.T).round(2)); print('glass',((Q-O)@B.T).round(2).tolist())
v=np.fromfile('/tmp/h/w/room_a.out',np.float32,offset=8); n0=np.fromfile('/tmp/h/w/room_a.out',np.int32,2)[0]; v=v[:n0*14].reshape(-1,14); q=(v[:,:3]-O)@B.T; o=1/(1+np.exp(-v[:,10])); q=q[o>.3]; print('room points',len(q),np.percentile(q,[1,5,25,50,75,95,99],0).round(1).tolist())
# dominant flat surfaces along each axis
for a,nm in enumerate('xyz'): h,e=np.histogram(q[:,a],np.arange(-30,30,.25)); j=np.argsort(h)[::-1][:14]; print(nm,sorted([(round(float(e[i]),2),int(h[i])) for i in j]))
np.savez('/tmp/h/w/axes.npz',B=B,O=O)
