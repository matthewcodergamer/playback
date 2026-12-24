# shellpull.py: walls, floor and ceiling laid flat. The middle value over all pictures takes the people away; the fine detail then comes from the sharpest picture that agrees with it
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; import json,time
SH=json.load(open('/tmp/v4/shell.json'))
def allframes():
    f='/tmp/v4/frames_all.npz'; import os
    if not os.path.exists(f):
        with contextlib.redirect_stdout(io.StringIO()): import frames2 as F
        Z=frames(); G=dict(zip(map(str,Z['n']),Z['G'])); O=dict(zip(map(str,Z['n']),Z['O'])); R=[]
        for k in sorted(F.CAM):
            if not (k.isdigit() or k in F.MN): continue
            q=cv2.cvtColor(cv2.resize(cv2.imread(F.CAM[k][3]),(1600,900),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY); s=float(cv2.Laplacian(cv2.GaussianBlur(q,(0,0),1),cv2.CV_32F).std()); R.append((k,*F.CAM[k][:3],G.get(k,np.ones(3)),O.get(k,np.zeros(3)),s,F.usable(k),F.CAM[k][3]))
        n=[r[0] for r in R]; near=[max(R[j][6] for j in range(max(0,i-4),min(len(n),i+5)) if n[j][0]==n[i][0] or (n[j].isdigit() and n[i].isdigit())) for i in range(len(n))]
        np.savez(f,n=n,R=[r[1] for r in R],t=[r[2] for r in R],f=[r[3] for r in R],G=[r[4] for r in R],O=[r[5] for r in R],s=[(r[6]/a)**1.5 for r,a in zip(R,near)],m=np.array([r[7] for r in R]),p=[r[8] for r in R])
    return dict(np.load(f,allow_pickle=True))
def surf(s,S):
    ax=s['ax']; u=np.arange(s['u'][0],s['u'][1],1/S)+.5/S; v=np.arange(s['v'][1],s['v'][0],-1/S)-.5/S if ax!=1 else np.arange(s['v'][0],s['v'][1],1/S)+.5/S; Uu,V=np.meshgrid(u.astype(np.float32),v.astype(np.float32)); X=np.zeros((*Uu.shape,3),np.float32); a,b=(0,1) if ax==2 else (2,1) if ax==0 else (0,2); X[...,a]=Uu; X[...,b]=V; X[...,ax]=s['at']; return X,Uu,V
if __name__=='__main__':
    m=np.load('/tmp/v4/mesh.npz',allow_pickle=True); PN=list(m['parts']); keep=~np.isin(m['part'],[PN.index('end pane')]); pos=np.ascontiguousarray(m['pos'][keep]); Z=allframes(); kp=np.array([not (str(q)[0]=='m' and 207<=int(str(q)[2:])<=278) and str(q) not in ('m_0194','m_0195') for q in Z['n']]); Z={k:v[kp] for k,v in Z.items()}; nF=len(Z['n']); names=[str(q) for q in Z['n']]
    AT=dict(back=64.12,win=.42,left=-17.22,end=67.72,floor=-16.34,ceiling=14.42); NR=dict(back=(0,0,-1),win=(0,0,1),left=(1,0,0),end=(-1,0,0),floor=(0,1,0),ceiling=(0,-1,0)); zb=np.zeros(1920*1080,np.float32)
    todo=sys.argv[1].split(',') if len(sys.argv)>1 else list(SH)
    Q={}
    for n in todo:
        s=SH[n]; s['at']=AT[n]; lo=4 if n in('ceiling','floor') else 6; Xl,_,_=surf(s,lo); X,_,_=surf(s,s['S']); Q[n]=dict(s=s,Xl=Xl,X=X,L=np.zeros((nF,*Xl.shape[:2],3),np.uint8),W=np.zeros((nF,*Xl.shape[:2]),np.float32))
    def one(i,X,S,nr,I,cam,ok,step=1):
        M=X.shape[0]*X.shape[1]; w=np.zeros(M,np.float32); c=np.zeros((M,3),np.uint8); H,W=I.shape[:2]; g=np.array(Z['G'][i],np.float32); o=np.array(Z['O'][i],np.float32); Nn=np.ascontiguousarray(np.broadcast_to(np.array(nr,np.float32),(M,3))); sz=np.full(M,1/S,np.float32); Xc=np.ascontiguousarray(X.reshape(-1,3)); L.look(ctypes.c_long(M),fp(Xc),fp(Nn),fp(sz),fp(cam),W,H,fp(I),fp(ok),fp(zb),1920,1080,fp(g),fp(o),1,fp(w),fp(c)); return w.reshape(X.shape[:2]),c.reshape(*X.shape[:2],3)
    def load(i): I=np.ascontiguousarray(cv2.imread(str(Z['p'][i]))[...,::-1]); H,W=I.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W,W/2,H/2].astype(np.float32); cz=cam.copy(); cz[12:]*=1920/W; L.depth(len(pos),fp(pos),fp(cz),1920,1080,fp(zb),None); return I,cam,np.ascontiguousarray(Z['m'][i])
    t0=time.time()
    for i in range(nF):
        I,cam,ok=load(i)
        for n in todo: q=Q[n]; q['W'][i],q['L'][i]=one(i,q['Xl'],4 if n in('ceiling','floor') else 6,NR[n],I,cam,ok)
    print('coarse %.0fs'%(time.time()-t0),flush=True)
    for n in todo:
        q=Q[n]; Lg=np.log(q.pop('L').astype(np.float32)/170+.012); ok=q['W']>1e-4; G=np.zeros((nF,3),np.float32); first=np.array([k.isdigit() for k in names]); use=ok.reshape(nF,-1).sum(1)>150; Lg[~ok]=np.nan; D=Lg
        for it in range(8):
            E=D[use]-G[use][:,None,None]; ref=np.nanmedian(E,0); r=D-ref; G=np.stack([np.nanmedian(r[...,k].reshape(nF,-1),1) if 1 else 0 for k in range(3)],1); G=np.nan_to_num(G); G-=np.median(G[use&first],0) if (use&first).sum()>3 else np.median(G[use],0)
        E=D-G[:,None,None]; E[~use]=np.nan; ref=np.nanmedian(E,0); cnt=np.isfinite(E[...,0]).sum(0); dev=np.nanmax(np.abs(E-ref),-1); dev=np.where(np.isfinite(dev),dev,9); q['ref']=ref; q['cnt']=cnt; q['G']=G; q['dev']=dev; q['use']=use; print(n,'pictures',use.sum(),'covered %.2f'%(cnt>0).mean(),'median count',np.median(cnt[cnt>0]),flush=True)
        # which picture for which place: smooth score
        sc=q['W']*np.exp(-(dev/.16)**2)*(dev<.45)*np.array(Z['s'],np.float32)[:,None,None]; sc[~use]=0; q['sc']=np.stack([cv2.GaussianBlur(a,(0,0),5) for a in sc])*(sc>0); q['pick']=q['sc'].argmax(0); q['best']=q['sc'].max(0)
        q['w']=np.zeros(q['X'].shape[:2],np.float32); q['c']=np.zeros(q['X'].shape,np.uint8); q['p']=np.full(q['X'].shape[:2],-1,np.int16); q['sum']=np.zeros((*q['X'].shape[:2],3),np.float32)
    for i in range(nF):
        need=[n for n in todo if (Q[n]['pick'][Q[n]['best']>0]==i).any()]
        if not need: continue
        I,cam,ok=load(i)
        for n in need:
            q=Q[n]; w,c=one(i,q['X'],q['s']['S'],NR[n],I,cam,ok); h,wd=w.shape; g=cv2.resize(((q['pick']==i)&(q['best']>0)).astype(np.float32),(wd,h),interpolation=cv2.INTER_LINEAR); d=cv2.resize(q['dev'][i].astype(np.float32),(wd,h),interpolation=cv2.INTER_LINEAR); w=np.where(d<.5,w,0)*g; k=w>q['w']; q['w'][k]=w[k]; q['c'][k]=c[k]; q['p'][k]=i
    for n in todo:
        q=Q[n]; np.savez('/tmp/v4/sh_%s.npz'%n,ref=q['ref'],cnt=q['cnt'],G=q['G'],w=q['w'],c=q['c'],p=q['p'],names=names); g=np.exp(q['G'])[q['p'].clip(0)]; J=np.clip((q['c']/170./g)*255*1.5,0,255).astype(np.uint8); J[q['w']==0]=(60,0,60); cv2.imwrite('/tmp/v4/sh_%s.jpg'%n,J[...,::-1],[1,90]); r=np.clip(np.exp(np.nan_to_num(q['ref'],nan=-9))*255*1.5,0,255).astype(np.uint8); cv2.imwrite('/tmp/v4/shr_%s.jpg'%n,cv2.resize(r,(q['X'].shape[1],q['X'].shape[0]))[...,::-1],[1,88]); print(n,'sharp cover %.2f'%(q['w']>0).mean())
    print('%.0fs'%(time.time()-t0))
