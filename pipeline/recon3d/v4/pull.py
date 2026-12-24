# pull.py: which texel is where, and what the pictures show there -> tex.npz (texel list), pull.npy (candidates)
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; import time
t0=time.time(); m=np.load('/tmp/v4/mesh.npz',allow_pickle=True); pos,uv,sheet=m['pos'],m['uv'],m['sheet'].astype(np.int32); N=4096; TX=[]
for s in (0,1):
    tri=np.empty(N*N,np.int32); b1=np.empty(N*N,np.float32); b2=np.empty(N*N,np.float32); ins=np.empty(N*N,np.uint8); u=np.ascontiguousarray(uv.reshape(-1,6),np.float32); sh=np.where((sheet==s)&(m['shell']<0),s,-9).astype(np.int32); L.raster(len(u),fp(u),fp(sh),s,N,N,ctypes.c_float(1.5),fp(tri),fp(b1),fp(b2),fp(ins)); id_=np.flatnonzero(tri>=0).astype(np.int32); TX.append((s,id_,tri[id_],b1[id_],b2[id_],ins[id_])); print('sheet',s,len(id_),'texels %.2f'%(len(id_)/N/N))
S=np.concatenate([np.full(len(q[1]),q[0],np.uint8) for q in TX]); I,Tt,B1,B2,IN=[np.concatenate([q[k] for q in TX]) for k in range(1,6)]; e=1-B1-B2
def bary(a): a=a[Tt]; return a[:,0]*e[:,None]+a[:,1]*B1[:,None]+a[:,2]*B2[:,None]
P=bary(pos).astype(np.float32); Nn=bary(m['nor']).astype(np.float32); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9; ou=bary(m['olduv']).astype(np.float32); isl=m['isl'][Tt]; isl=np.unique(isl,return_inverse=True)[1]; sz=m['sz'][Tt]
np.savez('/tmp/v4/tex.npz',S=S,I=I,T=Tt,IN=IN,P=P,N=Nn,ou=ou,isl=isl.astype(np.int32),sz=sz); print('texels',len(I),'%.0fs'%(time.time()-t0),flush=True)
del ou,B1,B2,e
bw,bc,bf=project(pos,P,Nn,sz,isl,Q=4,islbonus=1.5); np.savez('/tmp/v4/pull.npz',w=bw.astype(np.float16),c=bc,f=bf.astype(np.uint8)); print('done %.0fs'%(time.time()-t0),'seen',(bw[0]>0).mean())
