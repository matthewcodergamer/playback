# how much brighter or darker each recorded frame is than our room around her (the game keeps changing its exposure)
import numpy as np,cv2,sys; sys.path.insert(0,'/tmp/p'); from beside import rec
Z=np.load('/tmp/p/inroom.npz'); P=np.load('/tmp/p/placed.npz'); idx=np.load('/tmp/p/q/idx.npy'); lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); G=[]
for a,i in enumerate(idx):
    A,B=[cv2.GaussianBlur(cv2.resize(I,(400,225),interpolation=cv2.INTER_AREA),(0,0),1.2) for I in (rec(str(P['n'][i])),cv2.imread('/tmp/p/q/%03d.jpg'%a))]; b=Z['k'][P['i'][i]][:4]/4; yy,xx=np.mgrid[:225,:400]; m=(xx>b[0]-10)&(xx<b[2]+10)&(yy>b[1]-8); near=(xx>b[0]-110)&(xx<b[2]+110)&~m; hs=[cv2.cvtColor(I,cv2.COLOR_BGR2HSV) for I in(A,B)]; ok=near&(yy>14)&(yy<212)
    for h in hs: ok&=(h[...,2]>16)&(h[...,2]<225)&~((h[...,0]<16)&(h[...,1]>110))
    r=lin(A[ok][:,::-1]/255.)/lin(B[ok][:,::-1]/255.).clip(2e-3); G.append(np.median(r,0) if ok.sum()>400 else [np.nan]*3)
G=np.array(G); print(np.nanpercentile(G,[5,25,50,75,95],0).round(2)); np.save('/tmp/p/framegain.npy',G)
S=np.load('/tmp/p/samples.npy'); g=G[S[:,0].astype(int)]; g=np.where(np.isfinite(g),g,np.nanmedian(G,0)).clip(.3,2.5); T=S[:,8:11]/g
for k,nm in((0,'shirt'),(1,'sleeves')):
    t=T[S[:,7]==k]; 
    for lo,hi in((.02,.05),(.05,.1),(.1,.2),(.2,.4),(.4,.9)): q=t[(t[:,0]>lo)&(t[:,0]<=hi)]; print(nm,lo,hi,len(q),'g/r %.3f b/r %.3f'%tuple(np.median(q[:,1:]/q[:,:1],0)) if len(q)>50 else '')
