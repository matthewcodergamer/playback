import sys; sys.path[:0]=['/tmp/g','/tmp/f']; import numpy as np,cv2; from takes import *
E=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3)
sm=lambda x:cv2.GaussianBlur(cv2.resize(x,(240,135),interpolation=cv2.INTER_AREA),(0,0),2).astype(np.float32)
def best(P,Q,lp,lq,n=4):
    P=np.array([sm(x) for x in P]).reshape(len(P),-1); Q=np.array([sm(x) for x in Q]).reshape(len(Q),-1); P=P-P.mean(1,keepdims=True)*.5; Q=Q-Q.mean(1,keepdims=True)*.5
    D=np.abs(P[:,None]-Q[None]).mean(-1) if len(P)*len(Q)<3000 else np.array([[np.abs(p-q).mean() for q in Q] for p in P]); o=[]
    for k in np.argsort(D.ravel()):
        i,j=divmod(int(k),len(Q))
        if all(abs(lp[i]-a)>.3 or abs(lq[j]-b)>.3 for a,b,_ in o): o.append((lp[i],lq[j],round(float(D[i,j]),1)))
        if len(o)==n: break
    return o
R=lambda k,a,b,s=1:(lambda I:([fr(k,i) for i in I],[round(tm(k,i),2) for i in I]))(range(idx(k,a),idx(k,b),s))
e=lambda a,b,s=2:([np.array(E[i]) for i in range(a,b,s)],[i for i in range(a,b,s)])
for name,(P,lp),(Q,lq) in (('table spot E -> B walk to Yolanda',e(985,1062),R('b',413.6,416.4,2)),('table spot E1033 -> S look',e(985,1050),R('s1',564,569.9,4)),('Zoey route A -> B at Yolanda',R('a1',620.6,621.95,2),R('b',419,424,3)),('Mars A2 in <- B options',R('b',434.4,448.5,4),R('a2',645,652.4,5)),('after talk B -> A3 bunks',R('b',453.5,459.3,3),R('a3',669,671,2))): print(name,best(P,Q,lp,lq))
