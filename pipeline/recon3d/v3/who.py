import sys; sys.path.insert(0,'/tmp/g'); from frames2 import *; from ultralytics import YOLO; import time
m=YOLO('/tmp/g/seg/seg.pt'); t=time.time(); M=[]
for i,k in enumerate(FR):
    I=cv2.resize(cv2.imread(CAM[k][3]),(1280,720),interpolation=cv2.INTER_AREA); I=cv2.convertScaleAbs(I,alpha=1.35,beta=6); r=m.predict(I,imgsz=1280,conf=.12,classes=[0],verbose=False,retina_masks=False)[0]; o=np.zeros((540,960),np.uint8)
    if r.masks is not None:
        for p in r.masks.xyn:
            if len(p)>2: cv2.fillPoly(o,[np.int32(np.round(p*[960,540]))],1)
    M.append(o)
    if i%25==0: print(i,'%.0fs'%(time.time()-t),o.mean().round(3),flush=True)
np.savez_compressed('/tmp/g/who.npz',n=np.array(FR),m=np.packbits(np.array(M))); print('done')
