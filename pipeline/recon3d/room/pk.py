import numpy as np,cv2,pycolmap
c=np.load('/tmp/c/cams.npz'); K=c['id'];R=c['R'];t=c['t'];fo=c['f']; ID=np.load('/tmp/c/inv.npy',mmap_mode='r'); C=-np.einsum('nji,nj->ni',R,t)
d=np.load('/tmp/c/room.npz'); N=np.load('/tmp/c/true.npz')['N']; P=d['P']@N.T
def ray(i,x,y): j=int(np.argmin(np.abs(K-i))); v=R[j].T@np.array([(x*.6-480)/fo[j],(y*.6-270)/fo[j],1]); return C[j],v      # x,y in the 1600 picture
def D(i,x,y): j=int(np.argmin(np.abs(K-i))); o,v=ray(i,x,y); u,w=int(x*.6),int(y*.6); return o+v/np.median(ID[j][max(0,w-2):w+3,max(0,u-2):u+3])
def pl(i,u_,v_,**p): o,v=ray(i,u_,v_); a,q=list(p.items())[0]; k='xyz'.index(a); return o+v*((q-o[k])/v[k])
def tri(*O):
    A=np.zeros((3,3));b=np.zeros(3)
    for i,x,y in O: o,v=ray(i,x,y); v=v/np.linalg.norm(v); M=np.eye(3)-np.outer(v,v); A+=M;b+=M@o
    return np.linalg.solve(A,b)
