import sys; sys.path.insert(0,'/tmp/h'); from yardlib import *; from rend import model
a=np.load('/tmp/h/w/axes.npz'); B,O=a['B'],a['O']; m=np.load('/tmp/h/w/cell.npz',allow_pickle=True); T=len(m['pos']); F=open('/tmp/h/w/mesh.bin','wb'); np.array([T],np.int32).tofile(F); np.concatenate([m['pos'],m['nor'],m['uv']],2).astype(np.float32).tofile(F); m['part'].astype(np.int32).tofile(F); F.close()
if '--mesh' in sys.argv: sys.exit()
ID=np.load('/tmp/h/w/inv.npy',mmap_mode='r'); _,e=model('/tmp/h/w/room_b.out'); K=115; F=open('/tmp/h/w/frames.bin','wb'); np.array([K,1600,900],np.int32).tofile(F); cams=[]
for k in range(K):
    d=1; q0,q1=max(k-1,0),min(k+1,K-1); ang=np.degrees(np.arccos(np.clip((np.trace(R[q1]@R[q0].T)-1)/2,-1,1)))/(ids[q1]-ids[q0]); mv=np.radians(ang)*1016; sh=1/(1+(mv/1.5)**2)
    if 60<ids[k]<200 and ids[k]!=120: sh*=.3
    if ids[k]>=700: sh=0
    Rr=R[k]@B.T; tt=t[k]+R[k]@O; cams.append(np.r_[Rr.ravel(),tt,f/.6,800,450,sh,e[k]])
np.array(cams,np.float32).tofile(F)
for k in range(K): np.array(A9[ids[k]]).tofile(F)
g=(Q-0)
for k in range(K):
    u=Q@R[k].T+t[k]; u=u[:,:2]/u[:,2:]*f/.6+[800,450]; ok=np.full((900,1600),1,np.uint8); gl=np.zeros((900,1600),np.uint8); cv2.fillPoly(gl,[np.int32(np.round(u*16))],1,cv2.LINE_8,4); ok[cv2.dilate(gl,np.ones((3,3),np.uint8))>0]=0; w_=cv2.resize(WHO[k],(1600,900),interpolation=cv2.INTER_NEAREST); ok[cv2.dilate(w_,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(45,45)))>0]=0
    if 350<=ids[k]<=600: ok[215:330,0:300]=0
    if ids[k]<=195: ok[:30]=0; ok[868:]=0
    ok*=(ids[k]<700); dt=cv2.distanceTransform(1-cv2.dilate(w_,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(45,45))),cv2.DIST_L2,5); ok=(ok*np.clip(18+dt*2.4,0,255)).astype(np.uint8); ok.tofile(F)
for k in range(K): cv2.resize(np.array(ID[k]),(1600,900),interpolation=cv2.INTER_LINEAR).astype(np.float32).tofile(F)
F.close(); print('sharpness',np.array(cams)[::10,15].round(2))
