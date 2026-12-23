import numpy as np,cv2
c=np.load('/tmp/c/cams.npz'); K=c['id']; ok=np.load('/tmp/c/ok.npy')
for j,k in enumerate(K):
    if 735<=k<=945: ok[j][464:504,230:740]=0
np.save('/tmp/c/ok.npy',ok)
f='/tmp/c/w/cell.npz'; m=dict(np.load(f,allow_pickle=True)); parts=list(m['parts']); t=m['part']==parts.index('b0 blanket'); q=m['pos'][t]
if 'fixed' not in m: q[...,0]+=.4*np.clip((.6-q[...,1])/.5,0,1)*(q[...,0]<5.2); m['pos'][t]=q
if 'fixed' not in m:
    for i,n in enumerate(parts):
        if n.startswith('bag') and 'cord' not in n: s=m['part']==i; P=m['pos'][s]; ce=P.reshape(-1,3).mean(0); P[...,0]=ce[0]+(P[...,0]-ce[0])*.62; P[...,2]=ce[2]+(P[...,2]-ce[2])*.6; m['pos'][s]=P
    m['fixed']=1; np.savez(f,**m)
T=len(m['pos']); F=open('/tmp/c/w/mesh.bin','wb'); np.array([T],np.int32).tofile(F); np.concatenate([m['pos'],m['nor'],m['uv']],2).astype(np.float32).tofile(F); m['part'].astype(np.int32).tofile(F); F.close()
# what lies outside the end window, from many pictures: people in front move, the trees do not
R,t,fo=c['R'],c['t'],c['f']; A9=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3); W,H=1100,680; z=np.linspace(27,62,W); y=np.linspace(14,-10,H); Z,Y=np.meshgrid(z,y); X=np.dstack([np.full_like(Z,67.83+6),Y,Z]); S=[]
h=np.fromfile('/tmp/c/b.out',np.int32,2); e=np.fromfile('/tmp/c/b.out',np.float32,offset=8+h[0]*56).reshape(-1,6)
for j,k in enumerate(K):
    if not 879<=k<=1060: continue
    q=X@R[j].T+t[j]; u=q[...,0]/q[...,2]*fo[j]/.6+800; v=q[...,1]/q[...,2]*fo[j]/.6+450; C=-R[j].T@t[j]; s=(67.6-C[0])/(X[...,0]-C[0]); wy=C[1]+(Y-C[1])*s; wz=C[2]+(Z-C[2])*s; pane=(((wy>-4.1)&(wy<4.9))|((wy>6.6)&(wy<8.6)))&(((wz>33.6)&(wz<43.5))|((wz>45.)&(wz<55.1)))&(u>4)&(v>4)&(u<1595)&(v<895); I=cv2.remap(np.array(A9[k]),u.astype(np.float32),v.astype(np.float32),cv2.INTER_LINEAR).astype(np.float32)/255; I=(I-e[j][3:])/e[j][:3]; I[~pane]=np.nan; S.append(I)
S=np.array(S); import warnings; warnings.simplefilter('ignore'); lum=S[...,0]; med=np.nanpercentile(S,62,axis=0); n=np.isfinite(S[...,0]).sum(0); dk=cv2.dilate((np.nan_to_num(med,nan=1.).max(-1)<.17).astype(np.uint8),np.ones((41,41),np.uint8)); hole=((n<3)|~np.isfinite(med[...,0])|((dk>0)&(Y<.5))).astype(np.uint8); im=(np.nan_to_num(med).clip(0,1)*255).astype(np.uint8); sm=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); hs=cv2.dilate(cv2.resize(hole,(W//4,H//4),interpolation=cv2.INTER_NEAREST),np.ones((3,3),np.uint8)); fl=cv2.resize(cv2.inpaint(sm,hs,6,cv2.INPAINT_TELEA),(W,H),interpolation=cv2.INTER_CUBIC); a=cv2.GaussianBlur(cv2.dilate(hole,np.ones((9,9),np.uint8)).astype(np.float32),(0,0),4)[...,None]; im=(im*(1-a)+fl*a).astype(np.uint8); cv2.imwrite('/tmp/c/trees.png',im[...,::-1]); print('trees seen %.2f'%(1-hole.mean()))
