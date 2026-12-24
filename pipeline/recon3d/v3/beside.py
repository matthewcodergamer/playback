import numpy as np,cv2,sys,os
S=np.load('/tmp/p/sel.npz'); Z=np.load('/tmp/p/inroom.npz'); P=np.load('/tmp/p/placed.npz'); N=S['n'].tolist(); T=[]; mm=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3)
def rec(n):
    p='/tmp/g/col/%s.jpg'%n if not n.isdigit() else '/tmp/g/k4/%04d.jpg'%int(n); I=cv2.imread(p)
    if I is None: I=np.array(mm[int(n)])[...,::-1].copy()
    return cv2.resize(I,(1600,900),interpolation=cv2.INTER_AREA)
if __name__=='__main__':
    for n in sys.argv[1].split(','):
        a=N.index(n); b=Z['k'][P['i'][S['sel'][a]]][:4]; cx=(b[0]+b[2])/2; w=min(1600,max(500,(b[2]-b[0])*1.5)); h=min(900,w*1.15); w=h/1.15; x0=int(np.clip(cx-w/2,0,1600-w)); y0=int(np.clip(b[1]-h*.06,0,900-h)); c=[cv2.resize(I[y0:y0+int(h),x0:x0+int(w)],(520,598),interpolation=cv2.INTER_AREA) for I in (rec(n),cv2.imread('/tmp/p/r%03d.jpg'%a))]; cv2.putText(c[0],n,(6,22),0,.7,(255,255,255),2); T.append(np.hstack(c))
    while len(T)%2: T.append(T[0]*0)
    cv2.imwrite('/tmp/k/a.jpg',np.vstack([np.hstack(T[i:i+2]) for i in range(0,len(T),2)]),[1,90])
