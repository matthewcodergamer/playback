# her mask, closed with 3D: pixels whose measured position is inside the space she stands in belong to her as well
import numpy as np,cv2,pycolmap
p=np.load('/tmp/h/w/prep.npz'); ID=np.load('/tmp/h/w/inv.npy',mmap_mode='r'); IM=np.load('/tmp/h/w/im.npy',mmap_mode='r'); z=np.load('/tmp/f/lucia.npz'); ks=list(z['ks']); M=np.unpackbits(z['m'])[:len(ks)*540*960].reshape(-1,540,960); f=float(p['f']); ids=p['id']; R=p['R'];t=p['t']; X0=np.array([-6.84,-.73,2.4])
rec=pycolmap.Reconstruction('/tmp/f/sfm/out/0'); print('camera params',list(rec.cameras.values())[0].params)
gx,gy=np.meshgrid((np.arange(960)+.5-480)/f,(np.arange(540)+.5-270)/f); O=[]; ch=[]
for k in range(len(ids)):
    m=M[ks.index(ids[k])].copy(); ys,xs=np.nonzero(m); top=ys.min(); hd=ys<top+110; D=ID[k]; ih=np.median(D[ys[hd],xs[hd]]); cx=(R[k]@X0+t[k]); 
    dz=1/D*(cx[2]*ih)                                              # depth scaled so that her head is at the spot found from the rays
    near=(np.abs(gx*dz-cx[0])<4.4)&(dz-cx[2]<2.2)&(gy*dz-cx[1]>-2.5)
    u=(R[k]@np.load('/tmp/h/w/window.npz')['Q'].T).T+t[k]; wi=np.zeros((540,960),np.uint8); cv2.fillPoly(wi,[np.int32(u[:,:2]/u[:,2:]*f+[480,270])],1)
    near&=~((gy*f+270<top+170)&(wi>0)&(m==0))
    if k==0: print('head depth from rays / from AI depth')
    if k%10==0: print(ids[k],cx[2].round(2),(1/ih).round(2))
    kk=np.ones((3,3),np.uint8); closed=cv2.morphologyEx(cv2.copyMakeBorder(m,40,40,40,40,cv2.BORDER_REPLICATE),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))[40:-40,40:-40]
    c=((m>0)|((near>0)&(gy*f+270>top+90))).astype(np.uint8); c=cv2.morphologyEx(c,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(c); c=(l==(1+s[1:,4].argmax())).astype(np.uint8)
    inv=1-c; n,l,s,_=cv2.connectedComponentsWithStats(inv)
    for q in range(1,n):
        if s[q,4]<4000 and s[q,0]>0 and s[q,1]+s[q,3]<540: c[l==q]=1
    O.append(c); ch.append((c.sum(),m.sum(),(c&(1-m)).sum()))
O=np.array(O); np.save('/tmp/h/w/who.npy',np.packbits(O)); ch=np.array(ch); print('added share',(ch[:,2]/ch[:,0]).round(2)[::8])
T=[]
for j in list(range(0,115,5))+[112]:
    q=np.array(IM[j]); c=cv2.Canny(O[j]*255,50,100); q[cv2.dilate(c,np.ones((3,3)))>0]=(0,255,0); u=(R[j]@np.load('/tmp/h/w/window.npz')['Q'].T).T+t[j]; u=np.int32(u[:,:2]/u[:,2:]*f+[480,270]); cv2.polylines(q,[u],True,(0,160,255),2); q=cv2.resize(q,(480,270),interpolation=cv2.INTER_AREA); cv2.putText(q,str(ids[j]),(5,20),0,.6,(255,255,0),2); T.append(q)
cv2.imwrite('/tmp/h/masks.jpg',np.vstack([np.hstack(T[r*4:r*4+4]) for r in range(6)])[...,::-1])
