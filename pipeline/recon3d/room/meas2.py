import sys; sys.path.insert(0,'/tmp/c'); from pk import *
q=lambda i,x,y:(i,x/.6,y/.6)           # picks made on 960 wide pictures
O={'TL':[q(240,154,12),q(560,369,70)],'TR':[q(240,520,42),q(270,411,35)],'BR':[q(240,521,426),q(415,535,390),q(665,633,380)],'BL':[q(270,67,497),q(490,161*2,103*2)]}
for k,o in O.items():
    X=tri(*o); e=[]
    for i,x,y in o: j=int(np.argmin(np.abs(K-i))); p=R[j]@X+t[j]; e.append((p[:2]/p[2]*fo[j]/.6+[800,450]-[x,y]).round(1).tolist())
    print('glass',k,X.round(2),e)
def Vx(*o):
    A=np.zeros((2,2));b=np.zeros(2)
    for i,x,y in o: c,v=ray(i,x,y); v=v[[0,2]]/np.linalg.norm(v[[0,2]]); M=np.eye(2)-np.outer(v,v); A+=M;b+=M@c[[0,2]]
    return np.linalg.solve(A,b).round(2)
P_=lambda s: ((d['P']@N.T)[s])
w=P[(P[:,2]<3)&(P[:,2]>-1.5)]; 
for a,b in ((-9,-4.8),(5.3,9),(9,16),(18,28),(28,42)): s=(w[:,0]>a)&(w[:,0]<b); print('wall points x %.0f..%.0f'%(a,b),s.sum(),'z median %.2f'%np.median(w[s][:,2]) if s.sum() else '', np.percentile(w[s][:,2],[15,85]).round(2) if s.sum() else '')
print('photo TL',D(330,750,65).round(2),pl(330,750,65,z=.5).round(2),'photo BR',pl(330,823,146,z=.5).round(2)); 
F=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3); T=[]
for i in (240,330,435,570): T.append(cv2.convertScaleAbs(np.array(F[i])[:,:1100,::-1],alpha=1.5,beta=10))
im=np.vstack([np.hstack(T[:2]),np.hstack(T[2:])]); 
for x in range(0,2200,100): cv2.putText(im,str(x%1100),(x,12),0,.4,(0,255,255),1); cv2.line(im,(x,0),(x,1800),(0,120,120),1)
for y in range(0,1800,100): cv2.putText(im,str(y%900),(0,y+12),0,.4,(0,255,255),1); cv2.line(im,(0,y),(2200,y),(0,120,120),1)
cv2.imwrite('/tmp/c/w.jpg',im,[1,88])
