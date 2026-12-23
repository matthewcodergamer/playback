import numpy as np,cv2,sys
from scipy.spatial.transform import Rotation as Ro
sc,pre=int(sys.argv[1]),sys.argv[2]; c=np.load('/tmp/c/cams.npz'); K=c['id'];R=c['R'];t=c['t'];fo=c['f']; ID=np.load('/tmp/c/inv.npy',mmap_mode='r'); OKK=np.load('/tmp/c/ok.npy',mmap_mode='r'); GL=np.load('/tmp/c/gl.npy',mmap_mode='r'); F=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); W,H=960//sc,540//sc; el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); y_,x_=np.mgrid[0:540,0:960]; r_=((x_-479.5)/480)**2*.76+((y_-269.5)/270)**2*.24; VIG=np.exp(-.061*r_+.439*r_*r_)[...,None]
im=[];mk=[];iv=[];cam=[]
for j,k in enumerate(K):
    m=np.ones((540,960),np.uint8); g=np.array(GL[j]); m[cv2.dilate(g,el(2))>0]=0; m[cv2.erode(g,el(4))>0]=2; m[np.array(OKK[j])==0]=0; I=np.clip(np.array(F[k])*VIG,0,255).astype(np.uint8); d=np.array(ID[j])
    if sc>1: I=cv2.resize(I,(W,H),interpolation=cv2.INTER_AREA); lo=cv2.erode(m,np.ones((sc,sc),np.uint8))[sc//2::sc,sc//2::sc]; hi=cv2.dilate(m,np.ones((sc,sc),np.uint8))[sc//2::sc,sc//2::sc]; m=np.where(lo==hi,lo,0).astype(np.uint8); d=cv2.resize(d,(W,H),interpolation=cv2.INTER_AREA)
    im.append(I);mk.append(m);iv.append(d.astype(np.float32)); cam.append(np.r_[R[j].ravel(),t[j],fo[j]/sc,480/sc,270/sc,float(j%9==5)])
im,mk,iv,cam=map(np.array,(im,mk,iv,cam)); f=open(pre+'.bin','wb'); np.array([len(K),W,H],np.int32).tofile(f); cam.astype(np.float32).tofile(f); im.tofile(f); mk.tofile(f); iv.tofile(f); f.close(); print(len(K),W,H,'kept out',int(cam[:,-1].sum()))
if len(sys.argv)>3:
    st,vox=int(sys.argv[3]),float(sys.argv[4]); PT=[];CO=[];SC=[];QU=[]; C=-np.einsum('nji,nj->ni',R,t)
    for a in range(len(K)):
        if cam[a,-1]>.5: continue
        near=np.argsort(np.linalg.norm(C-C[a],axis=1)+12*np.linalg.norm(R[:,2]-R[a][2],axis=1))[2:22:3]; ys,xs=np.mgrid[st//2:H:st,st//2:W:st]; ys,xs=ys.ravel(),xs.ravel(); o=mk[a][ys,xs]==1; ys,xs=ys[o],xs[o]; z=1/iv[a][ys,xs]; fa=fo[a]/sc; X=np.c_[(xs+.5-W/2)/fa*z,(ys+.5-H/2)/fa*z,z]; Xw=(X-t[a])@R[a]; vt=np.zeros(len(z)); sn=np.zeros(len(z))
        for b in near:
            q=Xw@R[b].T+t[b]; zz=np.maximum(q[:,2],.1); uu=np.int32(np.clip(q[:,0]/zz*fo[b]/sc+W/2,-1,W)); v=np.int32(np.clip(q[:,1]/zz*fo[b]/sc+H/2,-1,H)); o=(q[:,2]>.3)&(uu>=0)&(uu<W)&(v>=0)&(v<H); s=np.zeros(len(z),bool); s[o]=mk[b][v[o],uu[o]]==1; sn+=s; g=np.zeros(len(z),bool); g[s]=np.abs(iv[b][v[s],uu[s]]*q[s,2]-1)<.08; vt+=g
        g=(vt>=2)|((sn<=2)&(vt>=sn*.5)); PT.append(Xw[g]);CO.append(im[a][ys[g],xs[g]]/255.);SC.append(z[g]/fa*st*.55);QU.append(np.repeat(Ro.from_matrix(R[a].T).as_quat()[None][:,[3,0,1,2]],g.sum(),0))
    PT,CO,SC,QU=map(np.concatenate,(PT,CO,SC,QU)); D=np.maximum(np.linalg.norm(PT-np.array([-8,1,25]),axis=1),8); v=np.where(D<22,vox,vox*1.7); key=np.floor(PT/v[:,None]).astype(np.int64); key=key[:,0]*1000003+key[:,1]*10007+key[:,2]+(D<22)*7; o=np.random.default_rng(0).permutation(len(key)); _,i=np.unique(key[o],return_index=True); i=o[i]; print('points',len(key),'->',len(i)); s=np.maximum(SC[i],v[i]*.45); q=np.c_[PT[i],np.log(np.c_[s,s,s*.35]),QU[i],np.full(len(i),-.4),CO[i]].astype(np.float32); f=open(pre+'.init','wb'); np.array([len(i),0],np.int32).tofile(f); q.tofile(f); f.close()
