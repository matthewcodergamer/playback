# which pictures the surfaces are taken from, what hides them, and how bright each one is against the first capture
import sys; sys.path.insert(0,'/tmp/g'); from rect import *; from ov2 import mesh; import subprocess
S={r[0]:r for r in np.load('/tmp/g/sel.npy',allow_pickle=True)}; FR=[]
for k in sorted(CAM):
    if k.isdigit(): FR.append(k); continue
    if k[0] in 'bc':
        if k[0]=='b' and int(k[2:])>=6: FR.append(k)
        continue
    if k[0]!='m': continue
    n=int(k[2:]); _,s,c_,pts,er=S[k]
    if pts<200 or er>1.12 or 20<=n<=51 or 194<=n<=203 or 207<=n<=278 or n in (0,1,2,6,122,124,126,129,136,141,146,148,150,304,308,312,297,298): continue
    FR.append(k)
# standing shots repeat the same view: one of each is enough
def _pose(k): R,t,f,p=CAM[k]; return -R.T@t,R[2]
_k=[]
for k in sorted(FR,key=lambda k: (0 if k.isdigit() else 1 if k[0]=='b' else 2,k)):
    c_,d_=_pose(k)
    if all(np.linalg.norm(c_-a)>.7 or d_@b<np.cos(np.radians(3.)) or (k.isdigit()!=j.isdigit()) for j,a,b in _k): _k.append((k,c_,d_))
FR=sorted(k for k,_,_ in _k)
print(len(FR),'pictures', sum(k.isdigit() for k in FR),'in the first take')
MK=np.load('/tmp/g/people.npz'); MN={str(n):i for i,n in enumerate(MK['n'])}; MM=np.unpackbits(MK['m'])[:len(MK['n'])*540*960].reshape(-1,540,960); OK=np.load('/tmp/c/ok.npy',mmap_mode='r'); GL=np.load('/tmp/c/gl.npy',mmap_mode='r'); el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
import os
WH=None
if os.path.exists('/tmp/g/who.npz'):
    q_=np.load('/tmp/g/who.npz'); WN={str(n):i for i,n in enumerate(q_['n'])}; WH=np.unpackbits(q_['m'])[:len(WN)*540*960].reshape(-1,540,960)
def usable(k):
    if k.isdigit():
        j=IDS.index(int(k)); m=(np.array(OK[j])==0)|(cv2.dilate(np.array(GL[j]),el(1))>0)
    else:
        m=MM[MN[k]].copy()
        if WH is not None and k in WN:
            n_,lb,st,_=cv2.connectedComponentsWithStats(m); w_=WH[WN[k]]; hit=np.bincount(lb.ravel(),w_.ravel(),n_)
            for r in range(1,n_):
                if st[r,4]<1800 and hit[r]<20: m[lb==r]=0
        m=m>0; m[462:506,280:700]=1; m[464:530,850:960]=1; m[120:172,0:180]=1
        if k[0]=='m' and int(k[2:])<40: m[120:172,0:240]=1
        if k[0] in 'bc': m[112:176,0:190]=1
    n_=int(k[-4:])
    if (k.isdigit() and n_>=930) or k[0]=='b' or (k[0]=='m' and 66<=n_<=125): m=np.array(m,dtype=bool); m[134:194,0:248]=1
    # skin and socks next to orange cloth: grow the mask where the person goes on
    m=m.astype(np.uint8)
    if WH is not None and k in WN: m|=cv2.dilate(WH[WN[k]],el(7))
    d=cv2.distanceTransform(1-m,cv2.DIST_L2,5); o=np.clip(18+d*5.5,0,255); o[m>0]=0; o[:4]=0; o[-5:]=0; o[:,:3]=0; o[:,-3:]=0; return o.astype(np.uint8)
if __name__=='__main__':
    mesh(); h=np.fromfile('/tmp/c/c.out',np.int32,2); e=np.fromfile('/tmp/c/c.out',np.float32,offset=8+h[0]*56).reshape(-1,6); m=np.load('/tmp/g/w/cell.npz',allow_pickle=True); P=m['pos'].astype(np.float64); parts=list(m['parts']); A=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2; A[m['part']==parts.index('trees')]=0; A=np.minimum(A,40); rng=np.random.default_rng(1); T=rng.choice(len(A),50000,p=A/A.sum()); a,b=rng.random((2,50000)); f_=a+b>1; a[f_]=1-a[f_]; b[f_]=1-b[f_]; X=P[T,0]+a[:,None]*(P[T,1]-P[T,0])+b[:,None]*(P[T,2]-P[T,0]); N=np.cross(P[T,1]-P[T,0],P[T,2]-P[T,0]); nn=m['nor'][T].mean(1); N*=np.sign((N*nn).sum(1))[:,None]; N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    C=np.full((len(FR),50000,3),np.nan,np.float32); sharp=[]; W,H=960,540
    for q0 in range(0,len(FR),20):
        ks=FR[q0:q0+20]; F=open('/tmp/g/w/ov.bin','wb'); np.array([len(ks)],np.int32).tofile(F); np.array([np.r_[CAM[k][0].ravel(),CAM[k][1],CAM[k][2]*W,W/2,H/2,0] for k in ks],np.float32).tofile(F); F.close(); subprocess.run(['/tmp/c/ov','/tmp/g/w/mesh.bin','/tmp/g/w/ov.bin','/tmp/g/w/ov.raw',str(W),str(H)],check=True)
        for i,k in enumerate(ks):
            z=np.fromfile('/tmp/g/w/ov.raw',np.float32,H*W,offset=i*H*W*16+H*W*12).reshape(H,W); R,t,f,p=CAM[k]; I=cv2.imread(p)[...,::-1]; g=cv2.cvtColor(cv2.resize(I,(1600,900),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY); I=cv2.GaussianBlur(cv2.resize(I,(W,H),interpolation=cv2.INTER_AREA),(0,0),1.2).astype(np.float32)/255; u_=usable(k); q=X@R.T+t; Z=q[:,2]; u=q[:,0]/np.maximum(Z,.1)*f*W+W/2-.5; v=q[:,1]/np.maximum(Z,.1)*f*W+H/2-.5; ok=(Z>1)&(u>3)&(v>3)&(u<W-4)&(v<H-4); ui=np.clip(np.round(u),0,W-1).astype(int); vi=np.clip(np.round(v),0,H-1).astype(int); zz=z[vi,ui]
            if z.max()<5 and z.max()>0: zz=1/np.maximum(zz,1e-6)      # the tool may hand back 1/z
            Cc=-R.T@t; d=Cc-X; nv=np.abs((d*N).sum(1))/np.linalg.norm(d,axis=1); ok&=(np.abs(zz/np.maximum(Z,.1)-1)<.02)&(nv>.2)&(u_[vi,ui]>90); x_=(ui+.5-W/2)/(W/2); y_=(vi+.5-H/2)/(H/2); r2=x_*x_*.76+y_*y_*.24; vg=np.exp(-.061*r2+.439*r2*r2); c=I[vi,ui]*vg[:,None]
            if k.isdigit(): j=IDS.index(int(k)); c=(c-e[j][3:]*vg[:,None])/e[j][:3]
            C[q0+i][ok]=c[ok]; sharp.append(float(cv2.Laplacian(cv2.GaussianBlur(g,(0,0),1),cv2.CV_32F).std()))
        print(q0,'seen',[int(np.isfinite(C[q0+i,:,0]).sum()) for i in range(len(ks))][::4],flush=True)
    L=np.log(np.clip(C,.008,1.5)); fix=np.array([k.isdigit() for k in FR]); G=np.zeros((len(FR),3)); 
    for it in range(25):
        D=L-G[:,None]; wt=np.where(fix[:,None],3.,1.)
        ref=np.nanmedian(D,axis=0) if it<4 else np.nansum(D*(1/(1+(np.abs(D-ref)/.12)**2))*wt[...,None],0)/np.maximum(np.nansum(np.isfinite(D)*(1/(1+(np.abs(D-ref)/.12)**2))*wt[...,None],0),1e-6)
        for i in range(len(FR)):
            if not fix[i]: r=L[i]-ref; G[i]=np.nanmedian(r,axis=0)
    n=np.isfinite(C[...,0]).sum(0); print('points seen',(n>0).mean().round(3),'by 3+',(n>2).mean().round(3)); r=np.nanmedian(np.abs(L-G[:,None]-ref),axis=(1,2)); print('gains',[(FR[i],G[i].round(2).tolist(),round(float(r[i]),3),round(sharp[i],1)) for i in range(0,len(FR)) if not fix[i]][::7]); np.savez('/tmp/g/w/gains.npz',n=np.array(FR),G=np.exp(G),res=r,sharp=sharp)
