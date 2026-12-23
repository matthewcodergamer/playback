import sys; sys.path[:0]=['/tmp/rife','/tmp/f']
import numpy as np, cv2, json, time; from rife import flows; from scipy.spatial import Delaunay
N=json.load(open('nodes.json')); V=np.load('v540.npy',mmap_mode='r'); X=np.array([n[:2] for n in N]); W,H=96,54
tri=[]
for s in Delaunay(X).simplices:
    e=[np.linalg.norm(X[s[a]]-X[s[b]]) for a,b in ((0,1),(1,2),(2,0))]
    a=X[s[1]]-X[s[0]]; b=X[s[2]]-X[s[0]]; area=abs(a[0]*b[1]-a[1]*b[0])/2
    if max(e)<5.2 and area>.25: tri.append([int(q) for q in s])
E=sorted({tuple(sorted((s[a],s[b]))) for s in tri for a,b in ((0,1),(1,2),(2,0))}); print('tris',len(tri),'edges',len(E),'unused nodes',set(range(len(N)))-{q for s in tri for q in s})
if __name__=='__main__':
    t0=time.time(); D=np.zeros((len(E),H,W,2),np.float32)
    for k,(i,j) in enumerate(E):
        f,_=flows(np.array(V[i]),np.array(V[j]),0.5,0.5); d=(f[:2]-f[2:]).transpose(1,2,0)       # px at 960x540: where i samples, per unit weight of j
        D[k]=cv2.resize(d,(W,H),interpolation=cv2.INTER_AREA)
    np.save('edges.npy',D); json.dump(dict(tri=tri,edges=[list(e) for e in E]),open('mesh.json','w')); print('%.0fs'%(time.time()-t0),'max disp',np.abs(D).max(),'p99',np.percentile(np.abs(D),99))
