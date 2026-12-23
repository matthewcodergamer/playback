import cv2,numpy as np,sys
J=eval(sys.argv[1]); T=[cv2.resize(cv2.imread('/tmp/h/s%d.jpg'%i)[y:y+h,x:x+w],(800,int(800*h/w)),interpolation=cv2.INTER_CUBIC) for i,x,y,w,h in J]; m=min(t.shape[0] for t in T); cv2.imwrite('/tmp/t/z.jpg',np.vstack([np.hstack([t[:m] for t in T[i:i+int(sys.argv[2])]]) for i in range(0,len(T),int(sys.argv[2]))]),[1,92])
