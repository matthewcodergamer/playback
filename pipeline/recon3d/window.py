import numpy as np,cv2,pycolmap
p=np.load('/tmp/h/w/prep.npz'); f=float(p['f']); ids=list(p['id']); R=p['R'];t=p['t']; IM=np.load('/tmp/h/w/im.npy',mmap_mode='r')
def ray(i,u): k=ids.index(i); v=R[k].T@np.array([(u[0]-480)/f,(u[1]-270)/f,1]); return -R[k].T@t[k], v/np.linalg.norm(v)
def tri(o):
    A=np.zeros((3,3));b=np.zeros(3)
    for i,u in o: c,v=ray(i,u); P=np.eye(3)-np.outer(v,v); A+=P;b+=P@c
    return np.linalg.solve(A,b)
def pj(i,X): k=ids.index(i); q=R[k]@X+t[k]; return q[:2]/q[2]*f+[480,270],q[2]
O={'TL':[(60,(259,38)),(240,(154,12)),(560,(369,70))],'TR':[(60,(621,33)),(240,(520,42)),(270,(411,35))],'BR':[(60,(615,464)),(240,(521,426)),(415,(535,390)),(665,(633,380))]}
X={k:tri(o) for k,o in O.items()}
for k,o in O.items(): print(k,X[k].round(2),[ (np.array(pj(i,X[k])[0])-u).round(1).tolist() for i,u in o])
n=np.cross(X['TR']-X['TL'],X['BR']-X['TR']); n/=np.linalg.norm(n); d=n@X['TL']; c,v=ray(270,(67,497)); X['BL']=c+v*((d-n@c)/(n@v)); print('BL',X['BL'].round(2),'par',(X['TL']+X['BR']-X['TR']).round(2)); Q=np.array([X[k] for k in ('TL','TR','BR','BL')]); print('size',np.linalg.norm(Q[1]-Q[0]).round(2),np.linalg.norm(Q[2]-Q[1]).round(2),np.linalg.norm(Q[3]-Q[2]).round(2),np.linalg.norm(Q[0]-Q[3]).round(2))
C=np.array([-R[k].T@t[k] for k in range(len(ids))]); 
if (C[0]@n-d)<0: n,d=-n,-d
rec=pycolmap.Reconstruction('/tmp/f/sfm/out/0'); P=np.array([q.xyz for q in rec.points3D.values() if q.track.length()>=4]); s=P@n-d; print('cam->glass dist',np.percentile(C@n-d,[0,50,100]).round(1)); print('points hist by distance to the glass plane (minus = outside)',np.histogram(s,[-100,-40,-20,-10,-5,-2,-1,-.3,.3,1,2,5,10,20]))
L=np.array([-6.84,-.73,2.4]); print('head to glass',(L@n-d).round(2)); np.savez('/tmp/h/w/window.npz',Q=Q,n=n,d=d)
T=[]
for i in (60,215,240,270,315,365,390,440,490,560,615,690):
    q=np.array(IM[ids.index(i)]); u=np.int32([pj(i,x)[0] for x in Q]); cv2.polylines(q,[u],True,(0,255,255),2); T.append(cv2.resize(q,(480,270),interpolation=cv2.INTER_AREA))
cv2.imwrite('/tmp/h/win.jpg',np.vstack([np.hstack(T[r*4:r*4+4]) for r in range(3)])[...,::-1])
