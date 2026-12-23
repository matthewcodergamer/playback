import numpy as np, cv2, json
N=json.load(open('/tmp/f/nodes.json')); M=json.load(open('/tmp/f/mesh.json')); D=np.load('/tmp/f/edges.npy'); X=np.array([n[:2] for n in N]); ix={tuple(e):k for k,e in enumerate(M['edges'])}
gx,gy=np.meshgrid(np.arange(960,dtype=np.float32),np.arange(540,dtype=np.float32))
def bary(P):
    best=None
    for s in M['tri']:
        a,b,c=X[s]; T=np.array([b-a,c-a]).T; u=np.linalg.solve(T,P-a); w=np.array([1-u.sum(),*u])
        if best is None or w.min()>best[1].min(): best=(s,w)
    s,w=best; w=np.clip(w,0,1); return s,w/w.sum()
def field(i,j):
    k=ix[tuple(sorted((i,j)))]; d=D[k]*(1 if i<j else -1); return cv2.resize(d,(960,540),interpolation=cv2.INTER_LINEAR)
def render(P,V):
    s,w=bary(P); out=0
    for a in range(3):
        d=sum(float(w[b])*field(s[a],s[b]) for b in range(3) if b!=a); out=out+w[a]*cv2.remap(np.asarray(V[s[a]]),(gx+d[...,0]).astype(np.float32),(gy+d[...,1]).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    return out,s,w
