import sys; sys.path[:0]=['/tmp/g']; import numpy as np,cv2; from takes import *
def track(k,t0,t1):
    I=list(range(idx(k,t0),idx(k,t1)+1)); y=[0.]; dis=cv2.DISOpticalFlow_create(1); p=None
    for i in I:
        g=cv2.cvtColor(cv2.resize(fr(k,i),(480,270),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY)
        if p is not None:
            pts=cv2.goodFeaturesToTrack(p,300,.01,6); q,s,_=cv2.calcOpticalFlowPyrLK(p,g,pts,None,winSize=(21,21),maxLevel=4); b,s2,_=cv2.calcOpticalFlowPyrLK(g,p,q,None,winSize=(21,21),maxLevel=4); ok=(s.ravel()>0)&(s2.ravel()>0)&(np.hypot(*(b-pts).reshape(-1,2).T)<.7); d=(q-pts)[ok].reshape(-1,2); x=pts[ok].reshape(-1,2); m=(x[:,1]<170)     # upper half: walls, not the floor
            M,inl=cv2.estimateAffinePartial2D(x[m],x[m]+d[m],ransacReprojThreshold=1.5); y.append(y[-1]-(M[0]@[240,100,1]-240)/6.27)   # 480 px ~ 76.4 deg -> 6.27 px/deg
        p=g
    return I,np.array(y)
if __name__=='__main__':
    out={}
    for k,a,b,st in (('b',453,459.6,.25),('s1',562,569.9,.33)):
        I,y=track(k,a,b); out[k]=(np.array(I),y); print(k,' '.join(f'{tm(k,I[n]):.2f}:{y[n]:.0f}' for n in range(0,len(I),max(1,int(st*INFO[k][1])))))
        T=[]
        for n in range(0,len(I),max(1,int(st*INFO[k][1]))): o=cv2.resize(fr(k,I[n]),(400,225),interpolation=cv2.INTER_AREA); cv2.putText(o,'%.2f y%.0f'%(tm(k,I[n]),y[n]),(6,22),0,.6,(255,255,0),2); T.append(o)
        while len(T)%6: T.append(T[0]*0)
        cv2.imwrite(f'yaw_{k}.jpg',np.vstack([np.hstack(T[i:i+6]) for i in range(0,len(T),6)])[...,::-1],[1,86])
    np.save('yaw.npy',out,allow_pickle=True)
