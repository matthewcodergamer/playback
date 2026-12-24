import numpy as np,cv2,torch; from ultralytics import YOLO
torch.set_num_threads(2); m=YOLO('/tmp/p/pose.pt'); Z=np.load('/tmp/p/inroom.npz'); P=np.load('/tmp/p/placed.npz'); S=np.load('/tmp/p/sel.npz')['sel']; O=[]
for a,i in enumerate(S):
    I=cv2.imread('/tmp/p/r%03d.jpg'%a); q=m.predict(cv2.convertScaleAbs(I,alpha=1.5,beta=8),imgsz=896,conf=.25,verbose=False,device='cpu')[0]; hsv=cv2.cvtColor(I,cv2.COLOR_BGR2HSV); best=None
    if len(q.boxes):
        X=q.keypoints.data.numpy()
        for j,b in enumerate(q.boxes.xyxy.numpy()):
            x0,y0,x1,y1=b.astype(int); w=hsv[y0:y1:4,x0:x1:4]; o=((w[...,0]<14)&(w[...,1]>130)&(w[...,2]>30)).mean(); s=o*np.sqrt((x1-x0)*(y1-y0))
            if x1-x0>90 and o>.12 and (best is None or s>best[0]): best=(s,np.r_[b,X[j].ravel()])
    if best: O.append((P['n'][i],Z['R'][P['i'][i]],Z['t'][P['i'][i]],Z['f'][P['i'][i]],best[1]))
np.savez('/tmp/p/ours_room.npz',n=[o[0] for o in O],R=[o[1] for o in O],t=[o[2] for o in O],f=[o[3] for o in O],k=[o[4] for o in O]); a=Z['k'][P['i'][S]]; N=[o[0] for o in O]; r=np.array([Z['k'][P['i'][i]] for i in S if P['n'][i] in N]); o=np.array([x[4] for x in O]); np.savez('/tmp/p/pair.npz',r=r,o=o,n=N); np.savez('/tmp/p/real_room.npz',n=[P['n'][i] for i in S],R=Z['R'][P['i'][S]],t=Z['t'][P['i'][S]],f=Z['f'][P['i'][S]],k=a)
def W(k): K=k[4:].reshape(17,3); return np.array([K[6,0]-K[5,0],(K[11:13,1]-K[5:7,1]).mean(),K[12,0]-K[11,0],K[5:7,1].mean()-k[1]])
d=np.array([W(b)/W(a) for a,b in zip(r,o)]); print('ours over recorded: shoulder width, trunk, hip width, head top above shoulders'); print(np.median(d,0).round(3)); print(np.percentile(d,[25,75],0).round(2))
