# first capture (window corner, sharper) brought into the full cell: where both solves see the same pixel, the two places must agree
import numpy as np
N=np.load('/tmp/c/true.npz')['N']; p=np.load('/tmp/h/w/prep.npz'); a=np.load('/tmp/h/w/axes.npz'); I0=np.load('/tmp/h/w/inv.npy',mmap_mode='r'); c=np.load('/tmp/c/cams.npz'); I1=np.load('/tmp/c/inv.npy',mmap_mode='r'); OKK=np.load('/tmp/c/ok.npy',mmap_mode='r'); GL=np.load('/tmp/c/gl.npy',mmap_mode='r'); X=[];Y=[]; ys,xs=np.mgrid[20:480:11,10:950:11]; ys,xs=ys.ravel(),xs.ravel()
for j,k in enumerate(c['id']):
    if k>700 or k not in p['id']: continue
    i=list(p['id']).index(k); o=(np.array(OKK[j])[ys,xs]>0)&(np.array(GL[j])[ys,xs]==0); y,x=ys[o],xs[o]; z0=1/I0[i][y,x]; f0=float(p['f']); P0=np.c_[(x+.5-480)/f0*z0,(y+.5-270)/f0*z0,z0]; W0=((P0-p['t'][i])@p['R'][i]-a['O'])@a['B'].T@N.T; z1=1/I1[j][y,x]; f1=c['f'][j]; P1=np.c_[(x+.5-480)/f1*z1,(y+.5-270)/f1*z1,z1]; W1=(P1-c['t'][j])@c['R'][j]; g=(np.abs(z0/z1-1)<.15)&(W1[:,2]<17)&(W1[:,0]>3)&(W1[:,0]<30); X.append(W0[g]);Y.append(W1[g])
X=np.concatenate(X);Y=np.concatenate(Y); A=np.c_[X,np.ones(len(X))]; w=np.ones(len(X))
for _ in range(30): M=np.linalg.lstsq(A*w[:,None],Y*w[:,None],rcond=None)[0]; r=np.linalg.norm(A@M-Y,axis=1); w=1/np.sqrt(1+(r/np.median(r))**2)
print('pairs',len(X),'before %.2f after %.2f units (median)'%(np.median(np.linalg.norm(X-Y,axis=1)),np.median(r))); print(M.round(3).tolist()); np.save('/tmp/c/fuse.npy',M)
