# which part of each window sends sun onto her: brightness of her shirt beyond the solved light, by the spot on the glass the ray came through
import numpy as np,sys; sys.path.insert(0,'/tmp/p'); import solve as s
S=np.load('/tmp/p/samples.npy'); W,n,K,a,b,f=S[:,1:4],S[:,4:7],S[:,7],S[:,8:11],S[:,11:14],S[:,0].astype(int); gg=np.load('/tmp/p/framegain.npy'); gg=np.where(np.isfinite(gg),gg,np.nanmedian(gg,0)).clip(.35,2.5); E0=s.old(W,n)+s.sun(W,n)[0]; T=E0*(a/gg[f])/b.clip(2e-4); z=np.load('/tmp/p/probe.npz'); P=s.rows(W,n)@z['X'].reshape(-1,3); c=z['c']; R=T[:,0]/np.where(K==0,c[0],1); ex=R-P[:,0]; L=s.L_; m=np.maximum(-(n@L),0)
gx=W[:,0]-W[:,2]*L[0]/L[2]; gy=W[:,1]-W[:,2]*L[1]/L[2]; q=(m>.35)
print('ray onto glass: rows = height on glass, columns = place along the wall; median extra light / (facing), count')
xs=np.arange(-6,58,4); ys=np.arange(-12,8,2)
print('        '+' '.join('%7.0f'%x for x in xs))
for y in ys[::-1]:
    r=[]
    for x in xs:
        k=q&(gx>=x)&(gx<x+4)&(gy>=y)&(gy<y+2); r.append('%5.2f/%-3d'%(np.median(ex[k]/m[k]),min(999,k.sum())) if k.sum()>15 else '   .    ')
    print('%5.0f '%y,' '.join(r))
