import subprocess,numpy as np,cv2,sys,torch; from ultralytics import YOLO
torch.set_num_threads(2); m=YOLO('pose.pt'); U='/mnt/user-data/uploads/'; k,f,a,b=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
r=subprocess.Popen(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',U+f,'-vf','fps=30,crop=1200:1080:480:0','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE); out=[]; prev=None; i=0
while True:
    d=r.stdout.read(1200*1080*3)
    if len(d)<1200*1080*3: break
    I=np.frombuffer(d,np.uint8).reshape(1080,1200,3); I=cv2.convertScaleAbs(I,alpha=1.5,beta=8) if k=='v' else cv2.convertScaleAbs(I,alpha=1.3,beta=5); q=m.predict(I,imgsz=704,conf=.2,verbose=False,device='cpu')[0]; best=None
    if q.keypoints is not None and len(q.boxes):
        X=q.keypoints.data.numpy(); hsv=cv2.cvtColor(I,cv2.COLOR_BGR2HSV)
        for j,box in enumerate(q.boxes.xyxy.numpy()):          # she is the one in orange
            x0,y0,x1,y1=box.astype(int); p=hsv[y0:y1:4,x0:x1:4]; o=((p[...,0]<16)&(p[...,1]>120)&(p[...,2]>60)).mean(); s=o*np.sqrt((x1-x0)*(y1-y0))
            if (x1-x0)>90 and o>.12 and (best is None or s>best[0]): best=(s,np.r_[box,X[j].ravel()])
    out.append(best[1] if best else np.full(4+51,np.nan)); i+=1
np.save('/tmp/p/%s.npy'%k,np.array(out)); print(k,len(out),np.isfinite(np.array(out)[:,0]).mean())
