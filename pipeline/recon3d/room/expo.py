import numpy as np,cv2,pycolmap
from scipy.sparse import coo_matrix; from scipy.sparse.linalg import lsqr
c=np.load('/tmp/c/cams.npz'); K=list(c['id']); F=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); OKK=np.load('/tmp/c/ok.npy',mmap_mode='r'); rec=pycolmap.Reconstruction('/tmp/c/out3/0'); rows=[]
for im in rec.images.values():
    k=int(im.name[:4]); j=K.index(k); I=cv2.GaussianBlur(np.array(F[k]),(0,0),2.5)/255.; o=np.array(OKK[j])
    for p in im.points2D:
        if p.has_point3D():
            x,y=int(p.xy[0]),int(p.xy[1]); 
            if 0<=x<960 and 0<=y<540 and o[y,x]: q=((x-480)/480)**2*.76+((y-270)/270)**2*.24; rows.append((p.point3D_id,j,*(I[y,x]*np.exp(-.061*q+.439*q*q))))
A=np.array(rows); A=A[(A[:,2:].min(1)>.03)&(A[:,2:].max(1)<.93)]; u,pi=np.unique(A[:,0],return_inverse=True); n=len(A); G=np.zeros((len(K),3))
for ch in range(3):
    w=np.ones(n); b=np.log(A[:,2+ch])
    for _ in range(6): M=coo_matrix((np.r_[w,w],(np.r_[np.arange(n),np.arange(n)],np.r_[pi,len(u)+A[:,1].astype(int)])),shape=(n,len(u)+len(K))).tocsr(); x=lsqr(M,b*w,damp=.02)[0]; r=np.abs(x[pi]+x[len(u)+A[:,1].astype(int)]-b); w=1/np.sqrt(1+(r/.12)**2)
    G[:,ch]=x[len(u):]
G-=G[[i for i,k in enumerate(K) if k<=735]].mean(0); g=np.exp(G); print('gain of the game exposure (window stretch = 1):',[(int(K[i]),g[i].round(2).tolist()) for i in range(0,len(K),8)]); np.save('/tmp/c/gain.npy',g)
f=open('/tmp/c/c2.init','rb'); h=np.fromfile(f,np.int32,2); v=np.fromfile(f,np.float32,h[0]*14).reshape(-1,14); f.close(); m=np.median(g[:, :],0); v[:,11:14]=np.clip(v[:,11:14]/1.0,0,1); f=open('/tmp/c/c2.init','wb'); np.array([h[0],len(K)],np.int32).tofile(f); v.tofile(f); np.c_[g,np.zeros_like(g)].astype(np.float32).tofile(f); f.close()
