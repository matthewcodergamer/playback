# one body, many pictures: where she stands and faces in each, and how tall and wide she is in all of them
import numpy as np,sys; from scipy.optimize import least_squares
z=np.load(sys.argv[1] if len(sys.argv)>1 else '/tmp/p/inroom.npz'); n=z['n'].tolist(); A0=np.array([-.93,5.24]); FL=-16.39
R,t,f,k=z['R'],z['t'],z['f'],z['k']; box,K=k[:,:4],k[:,4:].reshape(-1,17,3); keep=[]
for i in range(len(n)):
    q=K[i]; bw=box[i,2]-box[i,0]
    if q[5,2]<.6 or q[6,2]<.6 or q[5,0]>q[6,0]-.18*bw or q[0,2]>.6 or box[i,1]<4: continue     # her back to the camera, head in the picture
    keep.append(i)
# frames close together show nearly the same: thin the cams.npz ones
print(len(n),'pictures,',len(keep),'usable')
def proj(i,P): c=(R[i]@P.T).T+t[i]; F=f[i]*1600 if not S0 else FF; return np.c_[c[:,0]/c[:,2]*F+800,SY*c[:,1]/c[:,2]*F+450],c[:,2]
S0=False; FF=0
C=np.array([-R[i].T@t[i] for i in range(len(n))])
# is the camera's second row up or down?
SY=-1 if R[keep[0]][1][1]>0 else 1
J0=np.array([1.5,-1.9,.30, 1.0,-7.6,.05, 3.05])     # shoulder half width, height, depth; hip half width, height, depth; top of head
def body(p,g):
    x,zz,h=p; b=h; c,s=np.cos(b),np.sin(b); X=np.array([[-g[0],g[1],g[2]],[g[0],g[1],g[2]],[-g[3],g[4],g[5]],[g[3],g[4],g[5]],[0,g[6],0]]); return np.c_[x+X[:,0]*c+X[:,2]*s,X[:,1],zz-X[:,0]*s+X[:,2]*c]
def start(i,g):
    F=R[i][2]; mid=K[i][5:7,:2].mean(0); d=np.array([(mid[0]-800)/(f[i]*1600),SY*(mid[1]-450)/(f[i]*1600),1.]); w=R[i].T@d; best=None
    for D in np.linspace(3,30,28):
        P=C[i]+w*D; h=np.arctan2(-F[0],-F[2])
        for dh in(-.6,-.3,0,.3,.6):
            r=res1([P[0],P[2],h+dh],i,g); v=np.minimum(np.abs(r),40).sum()
            if best is None or v<best[0]: best=(v,[P[0],P[2],h+dh])
    return best[1]
def res1(p,i,g):
    q,zc=proj(i,body(p,g)); s=1600*f[i]/max(1.5,zc.mean()); k=K[i]; r=[]
    for a,j in((0,5),(1,6),(2,11),(3,12)):
        c=k[j,2]; w=np.clip((c-.3)/.5,0,1)*(1 if j<7 else .6)*(k[j,1]<880); r+=[(q[a]-k[j,:2])*w/s*60]
    r+=[np.array([0,(q[4,1]-box[i,1])/s*60*.8])]; return np.concatenate(r)
g=J0.copy(); P={}
for it in range(3):
    for i in keep: P[i]=least_squares(res1,P.get(i) if it else start(i,g),args=(i,g),loss='soft_l1',f_scale=6).x
    cost={i:np.abs(res1(P[i],i,g)).mean() for i in keep}; good=[i for i in keep if cost[i]<np.percentile(list(cost.values()),80)]
    def allr(v): G=v[:7]; return np.concatenate([res1(v[7+3*a:10+3*a],i,G) for a,i in enumerate(good)]+[(G[[2,5]]-J0[[2,5]])*4000])
    from scipy.sparse import lil_matrix
    m=len(good); S=lil_matrix((m*10+2,7+3*m),dtype=int); S[:,:7]=1
    for a in range(m): S[a*10:a*10+10,7+3*a:10+3*a]=1
    s=least_squares(allr,np.r_[g,np.concatenate([P[i] for i in good])],jac_sparsity=S,loss='soft_l1',f_scale=6,max_nfev=40); g=s.x[:7]
    for a,i in enumerate(good): P[i]=s.x[7+3*a:10+3*a]
    print(it,'joints',g.round(2),'miss',round(float(np.mean([cost[i] for i in good])),2))
np.savez(sys.argv[2] if len(sys.argv)>2 else '/tmp/p/placed.npz',n=[n[i] for i in keep],p=[P[i] for i in keep],cost=[cost[i] for i in keep],g=g,i=keep)
for i in keep[::9]: print(n[i],P[i].round(2),round(cost[i],1),end=' | ')
