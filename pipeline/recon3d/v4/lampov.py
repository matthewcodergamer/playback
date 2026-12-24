import sys; sys.path.insert(0,'/tmp/v4'); from meas import *
def go(out,ks,rects,y,s=1920,crop=.42):
    T=[]
    for k in ks:
        R,t,f,p=CAM[k]; I=cv2.resize(img(k),(s,s*9//16),interpolation=cv2.INTER_AREA)
        for i,(x0,x1,z0,z1) in enumerate(rects):
            q=np.array([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],float); 
            # subdivide for clipping
            E=np.concatenate([q[a]+(q[(a+1)%4]-q[a])*np.linspace(0,1,60)[:,None] for a in range(4)]); c=E@R.T+t; uv=c[:,:2]/c[:,2:]*f*s+[s/2,s*9/32]
            for a in range(len(E)-1):
                if c[a,2]>1 and c[a+1,2]>1 and np.abs(uv[a]).max()<6000 and np.abs(uv[a+1]).max()<6000: cv2.line(I,tuple(np.round(uv[a]).astype(int).tolist()),tuple(np.round(uv[a+1]).astype(int).tolist()),[(0,0,255),(0,255,0),(255,0,255),(0,255,255)][i%4],2)
        cv2.putText(I,k,(20,40),0,1,(0,255,255),2); T.append(I[:int(s*9/16*crop)])
    while len(T)%2: T.append(T[0]*0)
    cv2.imwrite(out,np.vstack([np.hstack(T[i:i+2]) for i in range(0,len(T),2)]),[1,86])
if __name__=='__main__': go('/tmp/v4/lamp.jpg',['a_0004','0803','m_0041','0819','0783','m_0219','0899','m_0217'],[(c-w/2,c+w/2,29.2,46.4) for c,w in ((-9.8,9.8),(14,9.8),(37.7,9.8),(61.4,9.8))],14.1)
