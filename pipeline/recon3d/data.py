# layer data for the trainer: python3 data.py room|lucia scale out_prefix [init 0/1]
import numpy as np,cv2,sys
from scipy.spatial.transform import Rotation as Ro
L,sc,pre=sys.argv[1],int(sys.argv[2]),sys.argv[3]; p=np.load('/tmp/h/w/prep.npz'); w=np.load('/tmp/h/w/window.npz'); ID=np.load('/tmp/h/w/inv.npy',mmap_mode='r'); IM=np.load('/tmp/h/w/im.npy',mmap_mode='r'); f=float(p['f']); ids=p['id']; R=p['R'];t=p['t']; K=len(ids); rd=lambda n: np.unpackbits(np.load('/tmp/h/w/%s.npy'%n))[:K*540*960].reshape(K,540,960); WHO=rd('who'); VA=np.ones((K,540,960),np.uint8)
el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); W,H=960//sc,540//sc; use=np.arange(K)
if L=='lucia': use=np.array([k for k in range(K) if ids[k]<700])
_y,_x=np.mgrid[0:540,0:960]; _r=((_x-479.5)/480)**2*.76+((_y-269.5)/270)**2*.24; VIG=np.exp(-.061*_r+.439*_r*_r)[...,None]
im=[];mk=[];iv=[];cam=[];PT=[];CO=[];SC=[];QU=[]; HC=np.array([-6.84,-.73,2.4]); hc=np.array([R[k]@HC+t[k] for k in range(K)])
for a,k in enumerate(use):
    g=np.array(IM[k]); who=WHO[k]; ig=np.zeros((540,960),np.uint8)
    if 350<=ids[k]<=600: ig[134:194,6:172]=1                                   # the recorded help box
    if ids[k]<=195: ig[:16]=1; ig[522:]=1                                      # black bars of the opening
    u=(R[k]@w['Q'].T).T+t[k]; u=u[:,:2]/u[:,2:]*f+[480,270]; gl=np.zeros((540,960),np.uint8); cv2.fillPoly(gl,[np.int32(np.round(u*16))],1,cv2.LINE_8,4)
    m=np.zeros((540,960),np.uint8); d=np.array(ID[k])
    if L=='room':
        m[:]=1; m[cv2.dilate(gl,el(2))>0]=0; m[cv2.erode(gl,el(4))>0]=2; m[cv2.dilate(who,el(7))>0]=0
    else:
        m[:]=2; m[cv2.dilate(who,el(3))>0]=0; m[cv2.erode(who,el(2),borderValue=1)>0]=1; 
        s=(1/(hc[k][2]-1.05))/np.median(d[max(0,int(hc[k][1]/hc[k][2]*f+270)-25):int(hc[k][1]/hc[k][2]*f+270)+25,int(hc[k][0]/hc[k][2]*f+480)-25:int(hc[k][0]/hc[k][2]*f+480)+25]); d=d*s   # her head at the distance found from the rays
    m[ig>0]=0
    if 'VIG' in globals(): g=np.clip(g*VIG,0,255).astype(np.uint8)
    if sc>1: g=cv2.resize(g,(W,H),interpolation=cv2.INTER_AREA); lo=cv2.erode(m,np.ones((sc,sc),np.uint8))[sc//2::sc,sc//2::sc]; hi=cv2.dilate(m,np.ones((sc,sc),np.uint8))[sc//2::sc,sc//2::sc]; m=np.where(lo==hi,lo,0).astype(np.uint8); d=cv2.resize(d,(W,H),interpolation=cv2.INTER_AREA)
    im.append(g);mk.append(m);iv.append(d.astype(np.float32)); test=float(a%8==4); cam.append(np.r_[R[k].ravel(),t[k],f/sc,480/sc,270/sc,test])
im,mk,iv,cam=map(np.array,(im,mk,iv,cam)); n=len(use); F=open(pre+'.bin','wb'); np.array([n,W,H],np.int32).tofile(F); cam.astype(np.float32).tofile(F); im.tofile(F); mk.tofile(F); iv.tofile(F); F.close(); print(L,n,'frames',W,H,'colour share %.2f'%(mk==1).mean(),'kept out',int(cam[:,-1].sum()))
if len(sys.argv)>4:
    st=int(sys.argv[4]); fo=f/sc; near=[np.argsort(np.linalg.norm((-R[use].transpose(0,2,1)@t[use][...,None])[...,0]-(-R[k].T@t[k]),axis=1)+4*np.linalg.norm(R[use][:,2]-R[k][2],axis=1))[3:26:3] for k in use]
    for a,k in enumerate(use):
        if cam[a,-1]>.5: continue
        ys,xs=np.mgrid[st//2:H:st,st//2:W:st]; ys,xs=ys.ravel(),xs.ravel(); ok=mk[a][ys,xs]==1; ys,xs=ys[ok],xs[ok]; z=1/iv[a][ys,xs]; X=np.c_[(xs+.5-480/sc)/fo*z,(ys+.5-270/sc)/fo*z,z]; Xw=(X-t[k])@R[k]; votes=np.zeros(len(z)); seen=np.zeros(len(z))
        for b in near[a]:
            q=Xw@R[use[b]].T+t[use[b]]; uu=np.int32(q[:,0]/q[:,2]*fo+480/sc); vv=np.int32(q[:,1]/q[:,2]*fo+270/sc); o=(q[:,2]>.3)&(uu>=0)&(uu<W)&(vv>=0)&(vv<H); s=np.zeros(len(z),bool); s[o]=mk[b][vv[o],uu[o]]==1; seen+=s; g=np.zeros(len(z),bool); g[s]=np.abs(iv[b][vv[s],uu[s]]*q[s,2]-1)<.07; votes+=g
        good=(votes>=2)|((seen<=2)&(votes>=seen*.5)); Xw,z,ys,xs=Xw[good],z[good],ys[good],xs[good]; PT.append(Xw);CO.append(im[a][ys,xs]/255.);SC.append(z/fo*st*.55);QU.append(np.repeat(Ro.from_matrix(R[k].T).as_quat()[None][:,[3,0,1,2]],len(z),0))
    PT,CO,SC,QU=map(np.concatenate,(PT,CO,SC,QU)); 
    vox=float(sys.argv[5]); key=np.floor(PT/vox).astype(np.int64); key=key[:,0]*1000003+key[:,1]*10007+key[:,2]; o=np.random.default_rng(0).permutation(len(key)); _,i=np.unique(key[o],return_index=True); i=o[i]; print('points',len(key),'->',len(i)); s=np.maximum(SC[i],vox*.45); v=np.c_[PT[i],np.log(np.c_[s,s,s*.35]),QU[i],np.full(len(i),-.4),CO[i]].astype(np.float32); F=open(pre+'.init','wb'); np.array([len(i),0],np.int32).tofile(F); v.tofile(F); F.close()
