import sys; sys.path.insert(0,"/tmp/v4"); import patch; from patch import *; rect_=patch.rect; RR=sys.modules["rect"]
def ruled(out,ks,ax,at,u0,u1,v0,v1,S,g=1.8,lab=1,cols=3):
    T=[]
    for k in ks:
        if k not in CAM: continue
        J,p,q=globals()['rect_'](k,ax,at,u0,u1,v0,v1,S); J=RR.grid(None,cv2.convertScaleAbs(J,alpha=g),u0,u1,v1,v0,None,S,lab); cv2.putText(J,k,(100,40),0,.8,(0,255,255),2); T.append(J)
    while len(T)%cols: T.append(T[0]*0)
    cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]),[1,88])
