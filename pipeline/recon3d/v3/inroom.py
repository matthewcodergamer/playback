# her joints in every recorded frame whose camera is known
import numpy as np,cv2,torch,sys; from ultralytics import YOLO
torch.set_num_threads(2); m=YOLO('/tmp/p/pose.pt'); z=np.load('/tmp/g/new.npz'); c=np.load('/tmp/c/cams.npz'); J=[]
for n,R,t,f in zip(z['n'].tolist(),z['R'],z['t'],z['f']): J.append((n,'/tmp/g/col/%s.jpg'%n,R,t,f))
for n,R,t in zip(c['id'].tolist(),c['R'],c['t']): J.append((str(n),'/tmp/g/k4/%04d.jpg'%n,R,t,.61514511))
mm=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3); O=[]
for n,p,R,t,f in J:
    I=cv2.imread(p); 
    if I is None:
        if n.isdigit() and int(n)<len(mm): I=np.array(mm[int(n)])[...,::-1].copy()
        else: print('no',n); continue
    I=cv2.resize(I,(1600,900),interpolation=cv2.INTER_AREA); B=cv2.convertScaleAbs(I,alpha=1.5,beta=8); q=m.predict(B,imgsz=896,conf=.25,verbose=False,device='cpu')[0]; best=None; hsv=cv2.cvtColor(I,cv2.COLOR_BGR2HSV)
    if q.keypoints is not None and len(q.boxes):
        X=q.keypoints.data.numpy()
        for j,b in enumerate(q.boxes.xyxy.numpy()):
            x0,y0,x1,y1=b.astype(int); w=hsv[y0:y1:4,x0:x1:4]; o=((w[...,0]<14)&(w[...,1]>130)&(w[...,2]>30)).mean(); s=o*np.sqrt((x1-x0)*(y1-y0))
            if x1-x0>90 and o>.12 and (best is None or s>best[0]): best=(s,np.r_[b,X[j].ravel()])
    if best: O.append((n,R,t,f,best[1]))
np.savez('/tmp/p/inroom.npz',n=[o[0] for o in O],R=[o[1] for o in O],t=[o[2] for o in O],f=[o[3] for o in O],k=[o[4] for o in O]); print(len(J),len(O))
