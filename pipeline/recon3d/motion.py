# the same on every longer standing stretch; camera drift is taken out with the wall; then the best place to close the loop
import numpy as np,cv2,sys
ref=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3)[120]; W=np.unpackbits(np.load('/tmp/h/w/who.npy'))[:115*540*960].reshape(115,540,960)[2]
R={'head':(175,95,345,265),'tail':(150,300,280,500),'left':(70,330,140,500),'right':(320,330,450,500)}; cl=cv2.createCLAHE(3,(8,8)); res={}
for k in ('53','7a','3b','75','pbc'):
    F=np.load('/tmp/f/dw_%s.npy'%k,mmap_mode='r'); g=[cl.apply(cv2.cvtColor(np.array(F[i]),cv2.COLOR_RGB2GRAY)) for i in range(len(F))]; m=np.zeros((540,960),np.uint8); m[30:320,620:900]=255; m[30:300,:110]=255; p0=cv2.goodFeaturesToTrack(g[0],300,.01,8,mask=m); cur=p0.copy(); ok=np.ones(len(p0),bool); H=[np.eye(3)]
    for a,b in zip(g,g[1:]): q,st,_=cv2.calcOpticalFlowPyrLK(a,b,cur,None,winSize=(25,25)); ok&=st[:,0]>0; cur=q; h,_=cv2.findHomography(cur[ok],p0[ok],cv2.RANSAC,1.5); H.append(h)
    C={}
    for n_,(x0,y0,x1,y1) in R.items():
        m=np.zeros((540,960),np.uint8); m[y0:y1,x0:x1]=255; m[W==0]=0; m=cv2.erode(m,np.ones((9,9),np.uint8)); p=cv2.goodFeaturesToTrack(g[0],160,.01,5,mask=m); base=p.copy(); cur=p.copy(); ok=np.ones(len(p),bool); T=[]
        for i,(a,b) in enumerate(zip(g,g[1:])):
            q,st,_=cv2.calcOpticalFlowPyrLK(a,b,cur,None,winSize=(21,21),maxLevel=2); r,_,_=cv2.calcOpticalFlowPyrLK(b,a,q,None,winSize=(21,21),maxLevel=2); ok&=(st[:,0]>0)&(np.abs(r-cur).max((1,2))<.8); cur=q; s=cv2.perspectiveTransform(cur,H[i+1]); M=cv2.estimateAffinePartial2D(base[ok],s[ok],ransacReprojThreshold=1.5)[0] if ok.sum()>6 else None; c=np.array([(x0+x1)/2,(y0+y1)/2,1]); T.append([*(M@c-c[:2]),np.degrees(np.arctan2(M[1,0],M[0,0]))] if M is not None else [np.nan]*3)
        C[n_]=np.array([[0,0,0]]+T); 
    drift=max(np.abs(h[:2,2]).max() for h in H); print(k,len(F),'camera drift %.1f px'%drift,{n_:(np.nanmin(t[:,0]).round(0),np.nanmax(t[:,0]).round(0),int(np.isnan(t[:,0]).sum())) for n_,t in C.items()}); print('   head x',C['head'][::15,0].round(0)); print('   right ',C['right'][::15,0].round(0)); res[k]=C
    X=np.concatenate([cv2.GaussianBlur(np.nan_to_num(C[n_][:,:2]).astype(np.float32),(1,9),0) for n_ in R],1); V=np.gradient(X,axis=0); best=[]
    for a in range(0,len(X)-120,3):
        for b in range(a+120,len(X),3): best.append((np.abs(X[a]-X[b]).mean()+6*np.abs(V[a]-V[b]).mean(),a,b))
    best.sort(); print('   best loops',[(round(float(e),1),a,b) for e,a,b in best[:3]])
np.save('/tmp/h/w/motion2.npy',res,allow_pickle=True)
