import sys; sys.path[:0]=['/tmp/g']; import numpy as np,cv2; from takes import *
def cam(k,t0,t1,step):
    p=None; o=[]
    for i in range(idx(k,t0),idx(k,t1)+1,step):
        g=cv2.cvtColor(cv2.resize(fr(k,i),(480,270),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY)
        if p is not None:
            x=cv2.goodFeaturesToTrack(p,300,.01,6); q,s,_=cv2.calcOpticalFlowPyrLK(p,g,x,None,winSize=(21,21),maxLevel=3); ok=s.ravel()>0; d=np.hypot(*(q-x)[ok].reshape(-1,2).T)*2; o.append((tm(k,i),float(np.percentile(d,40))/step*INFO[k][1]/30))
        p=g
    return o
for k,a,b in (('a1',617,622),('b',416,424.4),('b',434,437),('b',443.5,449.5),('b',459,478),('a2',645,652.4),('a3',669,691),('s2',569,575)):
    o=cam(k,a,b,3 if k!='s2' else 6); print(k,' '.join(f'{t:.1f}:{v:.1f}' for t,v in o)); 
