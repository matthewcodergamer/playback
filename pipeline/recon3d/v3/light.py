# The light on her, solved from the recordings: at every place she was filmed, the colour of her shirt and sleeves says how much light came from each side.
# Unknown: light from six directions on a grid over the room (smooth), and the true colour of the cloth. Known: the camera, where she stands, the shape of her body.
import numpy as np,cv2,sys; sys.path.insert(0,'/tmp/p'); from beside import rec
from scipy.sparse import coo_matrix,vstack; from scipy.optimize import lsq_linear
Z=np.load('/tmp/p/inroom.npz'); P=np.load('/tmp/p/placed.npz'); idx=np.load('/tmp/p/q/idx.npy'); b=np.load('/tmp/g/her/body.npz'); AX=np.array([-.93,0,5.24]); PSI=np.radians(16); D2R=np.pi/180
lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4)
rng=np.random.default_rng(1); V,N,K,AO=b['v'],b['n'],b['k'],b['ao']; s=np.concatenate([rng.choice(np.where(K==0)[0],5000,False),rng.choice(np.where((K==1)&(V[:,1]<-4.2))[0],1500,False)]); V,N,K,AO=V[s],N[s],K[s],AO[s]
def yaw(v,h): c,q=np.cos(h),np.sin(h); return np.c_[v[:,0]*c+v[:,2]*q,v[:,1],-v[:,0]*q+v[:,2]*c]
S=[]
for a,i in enumerate(idx):
    n=str(P['n'][i]); R,t,f=(Z[k][P['i'][i]] for k in('R','t','f')); x,z,h=P['p'][i]; w=yaw(V-AX,h-PSI)+[x,0,z]; m=yaw(N,h-PSI); C=-R.T@t; d=C-w; d/=np.linalg.norm(d,axis=1)[:,None]; c=(R@w.T).T+t; F=f*1600; u=c[:,0]/c[:,2]*F+800; vv=-c[:,1]/c[:,2]*F+450 if R[1][1]>0 else c[:,1]/c[:,2]*F+450
    A=cv2.GaussianBlur(rec(n),(0,0),2.2); B=cv2.GaussianBlur(cv2.imread('/tmp/p/q/%03d.jpg'%a),(0,0),2.2); ok=(u>12)&(u<1588)&(vv>12)&(vv<888)&((m*d).sum(1)>.3)&(c[:,2]>1.5)
    # nearest of the sampled points in each small square: hides the far side
    cell=(vv//14).astype(int)*200+(u//14).astype(int); order=np.argsort(c[:,2]); near={}
    for j in order:
        if ok[j] and cell[j] not in near: near[cell[j]]=c[j,2]
    ok&=np.array([near.get(q,1e9)+.35>zc for q,zc in zip(cell,c[:,2])]); j=np.where(ok)[0]; pa=A[vv[j].astype(int),u[j].astype(int),::-1]/255.; pb=B[vv[j].astype(int),u[j].astype(int),::-1]/255.
    def org(p): return (p[:,0]>.10)&(p[:,1]<.60*p[:,0])&(p[:,2]<.48*p[:,0])
    def whi(p): return (p.min(1)>.10)&(p.min(1)>.55*p.max(1))
    g=np.where(K[j]==0,org(pa)&org(pb),whi(pa)&whi(pb)); j=j[g]; S.append(np.c_[np.full(len(j),a),w[j],m[j],K[j],lin(pa[g]),lin(pb[g])])
S=np.concatenate(S); np.save('/tmp/p/samples.npy',S); r=S[:,8:11]/S[:,11:14].clip(1e-4); print(S.shape,'recorded over ours, shirt',np.median(r[S[:,7]==0],0).round(3),'sleeves',np.median(r[S[:,7]==1],0).round(3))
for a in range(0,len(idx),12): q=S[S[:,0]==a]; print(P['n'][idx[a]],P['p'][idx[a]].round(1),len(q),np.median(q[q[:,7]==0][:,8:11]/q[q[:,7]==0][:,11:14].clip(1e-4),0).round(2) if len(q) else '')
