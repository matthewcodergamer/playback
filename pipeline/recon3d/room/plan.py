import numpy as np,cv2
d=np.load('/tmp/c/room.npz'); P,c=d['P'],d['col']; 
def view(sel,ax,ay,x0,x1,y0,y1,px,flip,name):
    W,H=int((x1-x0)*px),int((y1-y0)*px); im=np.full((H,W,3),18,np.uint8)
    for g in range(-80,130,10):
        u=int((g-x0)*px); v=int((g-y0)*px); v=H-v if flip else v
        if 0<=u<W: cv2.line(im,(u,0),(u,H),(60,60,60),1); cv2.putText(im,str(g),(u+2,12),0,.42,(255,255,0),1)
        if 0<=v<H: cv2.line(im,(0,v),(W,v),(60,60,60),1); cv2.putText(im,str(g),(2,v-3),0,.42,(255,255,0),1)
    q=P[sel]; k=np.clip(c[sel].astype(int)*1.7+25,0,255)
    for a,b in zip(q,k):
        u=int((a[ax]-x0)*px); v=(a[ay]-y0)*px; v=int(H-v if flip else v)
        if 0<=u<W and 0<=v<H: cv2.circle(im,(u,v),2,tuple(int(z) for z in b[::-1]),-1)
    cv2.putText(im,name,(W-260,H-10),0,.6,(0,255,255),1); return im
top=view((P[:,1]<9)&(P[:,1]>-18),0,2,-30,90,-5,80,12,False,'plan x/z'); C=d['C']
for q in C: cv2.circle(top,(int((q[0]+30)*12),int((q[2]+5)*12)),3,(0,0,255),-1)
cv2.imwrite('/tmp/c/plan.jpg',top)
h,b=np.histogram(P[(P[:,0]>40)&(P[:,1]>-14)][:,0],np.arange(40,100,1)); print('far x',[(int(b[i]),int(v)) for i,v in enumerate(h) if v>25]); h,b=np.histogram(P[(P[:,2]>40)&(P[:,1]>-14)][:,2],np.arange(40,100,1)); print('far z',[(int(b[i]),int(v)) for i,v in enumerate(h) if v>25]); h,b=np.histogram(P[(P[:,0]<-8)&(P[:,1]>-14)][:,0],np.arange(-40,-8,1)); print('left x',[(int(b[i]),int(v)) for i,v in enumerate(h) if v>10])
f=P[(np.abs(P[:,1]+18.8)<1)]; A=np.c_[f[:,0],f[:,2],np.ones(len(f))]; s,*_=np.linalg.lstsq(A,f[:,1],rcond=None); print('floor',len(f),'tilt',s.round(4))
