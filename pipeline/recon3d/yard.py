import numpy as np,cv2,pycolmap
p=np.load('/tmp/h/w/prep.npz'); w=np.load('/tmp/h/w/window.npz'); f=float(p['f']); ids=list(p['id']); R=p['R'];t=p['t']; n,d,Q=w['n'],float(w['d']),w['Q']; rec=pycolmap.Reconstruction('/tmp/f/sfm/out/0'); C=np.array([-R[k].T@t[k] for k in range(len(ids))])
# observations of points seen through the glass; every observation gives a ray, tested against flat layers at different distances
U=(Q[1]-Q[0])/np.linalg.norm(Q[1]-Q[0]); V=(Q[3]-Q[0])/np.linalg.norm(Q[3]-Q[0]); im={int(i.name[:4]):i for i in rec.images.values()}
tr=[]
for q in rec.points3D.values():
    s=q.xyz@n-d
    if s>-.6 or q.track.length()<4: continue
    o=[]
    for e in q.track.elements:
        I=rec.images[e.image_id]; k=ids.index(int(I.name[:4])); x=I.points2D[e.point2D_idx].xy; o.append((k,*x))
    c=C[[a[0] for a in o]]; tr.append((o,np.linalg.norm(c.max(0)-c.min(0)),-s,np.mean([a[2] for a in o])))
print('tracks',len(tr),'with camera travel >2:',sum(a[1]>2 for a in tr))
T=[a for a in tr if a[1]>1.5]
def err(D,o):
    H=[]
    for k,x,y in o: v=R[k].T@np.array([(x-480)/f,(y-270)/f,1]); H.append(C[k]+v*((d-D-n@C[k])/(n@v)))
    X=np.mean(H,0); return np.sqrt(np.mean([np.sum((((R[k]@X+t[k])[:2]/(R[k]@X+t[k])[2]*f+[480,270])-[x,y])**2) for k,x,y in o]))
Ds=[0,1,3,6,10,15,20,30,45,60,90,150,400]; E=np.array([[err(D,a[0]) for D in Ds] for a in T]); print('median pixel error per distance'); [print(D,np.median(E[:,j]).round(2),np.percentile(E[:,j],80).round(2)) for j,D in enumerate(Ds)]
b=np.array(Ds)[E.argmin(1)]; print('best distance histogram',dict(zip(*np.unique(b,return_counts=True))))
# relief: distance behind the glass as a smooth function of the direction seen from one reference point in the room
from scipy.optimize import minimize_scalar
C0=C.mean(0); P=[];Dd=[]
for a in T:
    r=minimize_scalar(lambda l: err(np.exp(l),a[0]),bounds=(np.log(4),np.log(150)),method='bounded'); D=np.exp(r.x)
    if r.fun>2.5: continue
    X=np.mean([C[k]+v*((d-D-n@C[k])/(n@v)) for k,x,y in a[0] for v in [R[k].T@np.array([(x-480)/f,(y-270)/f,1])]],0); v=X-C0; h=C0+v*((d-n@C0)/(n@v)); P.append([(h-Q[0])@U,(h-Q[0])@V]); Dd.append(D)
P=np.array(P);Dd=np.array(Dd); print('good tracks',len(Dd)); 
for lo,hi in zip([-6,0,1.5,3,4,5,6,7,8.5],[0,1.5,3,4,5,6,7,8.5,14]): s=(P[:,1]>=lo)&(P[:,1]<hi); print('height on glass %.1f..%.1f'%(lo,hi),s.sum(),np.percentile(Dd[s],[25,50,75]).round(1) if s.sum() else '')
np.savez('/tmp/h/w/yardpts.npz',P=P,D=Dd,C0=C0,U=U,V=V)
