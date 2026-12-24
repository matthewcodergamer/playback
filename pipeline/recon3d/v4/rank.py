import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; from coarse import goodframes,scene
t=np.load('/tmp/v4/tex.npz'); m,pos=scene(); PN=[str(a) for a in m['parts']]; Z=goodframes(); N=[str(a) for a in Z['n']]; part=m['part'][t['T']]; P,Nn,sz=t['P'],t['N'],t['sz']; zb=np.zeros(1920*1080,np.float32)
W=['b0 blanket','b1 blanket','b2 blanket','b0 blanket low','b1 blanket low','b2 blanket low','bag 10a','bag 10b','bag 11a','bag 11b','bag 12','towel 10 a','towel 10 c','towel 11 a','towel 11 c','towel 12 a','towel 12 b','folded towel','b0 pillow b','b1 pillow b','b2 pillow b','clog 11a','stool0','magazine']
IX=[]; 
for w in W:
    ix=np.flatnonzero(part==PN.index(w)) if w in PN else np.zeros(0,int); print(w,len(ix)); IX.append(ix[::max(1,len(ix)//4000)])
A=np.concatenate(IX); lab=np.repeat(np.arange(len(W)),[len(i) for i in IX]); R=np.zeros((len(W),len(N),2))
for i in range(len(N)):
    im=np.ascontiguousarray(cv2.imread(str(Z['p'][i]))); H,W_=im.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W_,W_/2,H/2].astype(np.float32); cz=cam.copy(); cz[12:]*=1920/W_; L.depth(len(pos),fp(pos),fp(cz),1920,1080,fp(zb),None); g=np.ones(3,np.float32); o=np.zeros(3,np.float32); w=np.zeros(len(A),np.float32); c=np.zeros((len(A),3),np.uint8); ok=np.ascontiguousarray(Z['m'][i])
    L.look(ctypes.c_long(len(A)),fp(np.ascontiguousarray(P[A])),fp(np.ascontiguousarray(Nn[A])),fp(np.ascontiguousarray(sz[A])),fp(cam),W_,H,fp(im),fp(ok),fp(zb),1920,1080,fp(g),fp(o),1,fp(w),fp(c)); n=np.bincount(lab,minlength=len(W)); R[:,i,0]=np.bincount(lab,w>1e-4,len(W))/np.maximum(n,1); R[:,i,1]=np.bincount(lab,w,len(W))/np.maximum(n,1)*float(Z['s'][i])
for a,w in enumerate(W): o=np.argsort(-R[a,:,1])[:14]; print(w,[(N[j],round(R[a,j,0],2),round(R[a,j,1]/R[a,o[0],1],2)) for j in o])
