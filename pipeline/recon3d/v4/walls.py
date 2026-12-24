import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; import time
m=np.load('/tmp/g/w/cell.npz',allow_pickle=True); PN=list(m['parts']); keep=~np.isin(m['part'],[PN.index('trees')]); pos=m['pos'][keep]
S=float(sys.argv[1]) if len(sys.argv)>1 else 30
def plane(ax,at,u0,u1,v0,v1,n):  # ax 0: x fixed (u=z), 1: y fixed (u=x,v=z), 2: z fixed (u=x)
    u=np.arange(u0,u1,1/S)+.5/S; v=np.arange(v1,v0,-1/S)-.5/S; U,V=np.meshgrid(u,v); X=np.zeros((*U.shape,3),np.float32)
    if ax==0: X[...,0]=at; X[...,2]=U; X[...,1]=V
    if ax==2: X[...,2]=at; X[...,0]=U; X[...,1]=V
    if ax==1: X[...,1]=at; X[...,0]=U; X[...,2]=V
    return X,np.broadcast_to(np.array(n,np.float32),X.shape)
W=dict(left=plane(0,-17.2,2,64,-16,14.5,(1,0,0)),end=plane(0,67.7,1,64,-16,14.5,(-1,0,0)),back=plane(2,64.05,-17,67.5,-16,14.5,(0,0,-1)),win=plane(2,.5,3.5,67.5,-16,14.5,(0,0,1)))
if __name__=='__main__':
    for n in (sys.argv[2].split(',') if len(sys.argv)>2 else W):
        t=time.time(); X,Nn=W[n]; h,w_=X.shape[:2]; isl=np.zeros(h*w_,int); bw,bc,bf=project(pos,X.reshape(-1,3),Nn.reshape(-1,3),np.full(h*w_,1/S),isl,Q=2,islbonus=.5,say=False,win=False); np.savez('/tmp/v4/wall_%s.npz'%n,w=bw.reshape(2,h,w_),c=bc.reshape(2,h,w_,3),f=bf.reshape(2,h,w_)); print(n,'%.0fs'%(time.time()-t),flush=True)
        I=np.clip(bc[0].reshape(h,w_,3).astype(np.float32)*1.5,0,255).astype(np.uint8)[...,::-1].copy(); I[bw[0].reshape(h,w_)==0]=(60,0,60); cv2.imwrite('/tmp/v4/wall_%s.jpg'%n,I,[1,92])
