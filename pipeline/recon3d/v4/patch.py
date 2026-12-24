import sys; sys.path.insert(0,'/tmp/v4'); from proj import *
import contextlib,io
with contextlib.redirect_stdout(io.StringIO()): from rect import CAM,img
def rect(k,ax,at,u0,u1,v0,v1,S,vg=True):
    u=np.arange(u0,u1,1/S)+.5/S; v=np.arange(v1,v0,-1/S)-.5/S; U,V=np.meshgrid(u,v); X=np.zeros((*U.shape,3))
    if ax==0: X[...,0]=at; X[...,2]=U; X[...,1]=V
    elif ax==2: X[...,2]=at; X[...,0]=U; X[...,1]=V
    else: X[...,1]=at; X[...,0]=U; X[...,2]=V
    R,t,f,_=CAM[k]; I=img(k); h,w=I.shape[:2]; q=X@R.T+t; z=np.maximum(q[...,2],.2); uu=q[...,0]/z*f*w+w/2-.5; vv=q[...,1]/z*f*w+h/2-.5; J=cv2.remap(I,uu.astype(np.float32),vv.astype(np.float32),cv2.INTER_CUBIC,borderValue=(60,0,60)); J[q[...,2]<.3]=(60,0,60)
    ppu=np.hypot(np.gradient(uu,axis=1),np.gradient(vv,axis=1)).mean()*S; ppv=np.hypot(np.gradient(uu,axis=0),np.gradient(vv,axis=0)).mean()*S
    return J,ppu,ppv
def sheet(out,ks,*a,cols=4,gain=1.6,wd=480):
    T=[]
    for k in ks:
        try: J,p,q=rect(k,*a)
        except Exception as e: print(k,e); continue
        J=cv2.convertScaleAbs(J,alpha=gain); J=cv2.resize(J,(wd,int(J.shape[0]*wd/J.shape[1])),interpolation=cv2.INTER_AREA); cv2.putText(J,'%s %.0f/%.0f'%(k,p,q),(4,16),0,.5,(0,255,255),1); T.append(J)
    while len(T)%cols: T.append(T[0]*0)
    cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]),[1,90])
def best(ax,at,u0,u1,v0,v1,n=12,minin=.9):  # pictures that hold the whole rectangle, sharpest first
    U,V=np.meshgrid(np.linspace(u0,u1,8),np.linspace(v0,v1,8)); X=np.zeros((64,3)); a,b=U.ravel(),V.ravel(); 
    if ax==0: X[:,0]=at; X[:,2]=a; X[:,1]=b
    elif ax==2: X[:,2]=at; X[:,0]=a; X[:,1]=b
    else: X[:,1]=at; X[:,0]=a; X[:,2]=b
    N_=np.zeros(3); N_[ax]=1; r=[]
    for k,(R,t,f,p) in CAM.items():
        W=3840 if k[0] not in 'm' else 1920; q=X@R.T+t; z=q[:,2]; u=q[:,0]/np.maximum(z,.1)*f; v=q[:,1]/np.maximum(z,.1)*f; ins=((z>1)&(abs(u)<.49)&(abs(v)<.275)).mean()
        if ins<minin: continue
        C=-R.T@t; d=C-X.mean(0); nv=abs(d@N_)/np.linalg.norm(d); r.append((f*W/z.mean()*np.sqrt(nv),nv,k,ins))
    return sorted(r,reverse=True)[:n]
