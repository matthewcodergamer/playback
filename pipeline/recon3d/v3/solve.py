import numpy as np,json; from scipy.sparse import coo_matrix,vstack,csr_matrix; from scipy.optimize import lsq_linear
S=np.load('/tmp/p/samples.npy'); J=json.load(open('/home/claude/playback/web/lab/w3d/scene.json')); az,el=np.radians(J['sun']); WIN=np.array(J['window'])/1.0
UL=np.load('/tmp/p/ul.npy') if 0 else None
def sundir(): 
    return np.array([-np.sin(az)*np.cos(el),-np.sin(el),np.cos(az)*np.cos(el)])
L_=sundir(); HW=WIN
def slab(o,d,a,b):
    k=1/(d+np.array([1e-5]*3)); t0=(a-o)*k; t1=(b-o)*k; l=np.minimum(t0,t1); h=np.maximum(t0,t1); return (np.maximum(np.maximum(l[:,0],l[:,1]),np.maximum(l[:,2],0))<=np.minimum(h[:,0],np.minimum(h[:,1],h[:,2]))).astype(float)
ss=lambda a,b,x: (lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def sun(W,n):
    E=np.zeros((len(W),3)); B=np.zeros(len(W))
    for i in range(3):
        s=slab(W,-L_[None],np.array([4.9+23.2*i,.9,.4]),np.array([18.2+23.2*i,2.7,24.6])); g=np.abs(W[:,:2]-W[:,2:3]*L_[:2]/L_[2]-np.array([23.*i,0])); b=ss(HW[0]+.25,HW[0]-.5,g[:,0])*ss(HW[1]+.25,HW[1]-.5,g[:,1])*(1-s); E+=(b*np.maximum(-(n@L_),0))[:,None]*np.array([1.55,.80,.34]); B=np.maximum(B,b)
    return E,B
def old(W,n):
    E=np.array([.105,.103,.094])+(np.array([.150,.158,.162])-np.array([.105,.103,.094]))*(n[:,1:2]*.5+.5)
    for i in range(4):
        d=np.c_[np.full(len(W),4.35+19.8*i),np.full(len(W),14.4),np.clip(W[:,2],29.6,46.2)]-W; r=(d*d).sum(1); d/=np.sqrt(r)[:,None]; E=E+(np.maximum((n*d).sum(1)*.65+.35,0)*d[:,1]*105/(r+90))[:,None]*np.array([1,.985,.93])
    for i in range(3):
        d=np.array([23.*i,0,-.5])-W; r=(d*d).sum(1); d/=np.sqrt(r)[:,None]; E=E+(np.maximum((n*d).sum(1)*.7+.3,0)*np.maximum(-d[:,2],0)*22/(r+34))[:,None]*np.array([1,.5,.25])
    return E
GX=np.linspace(-15,66,11); GZ=np.linspace(2,62,9); NX,NZ=11,9
def cube(n): p=np.maximum(n,0)**2; q=np.maximum(-n,0)**2; return np.c_[p[:,0],q[:,0],p[:,1],q[:,1],p[:,2],q[:,2]]
def rows(W,n):
    fx=np.clip((W[:,0]-GX[0])/(GX[1]-GX[0]),0,NX-1.001); fz=np.clip((W[:,2]-GZ[0])/(GZ[1]-GZ[0]),0,NZ-1.001); ix,iz=fx.astype(int),fz.astype(int); ux,uz=fx-ix,fz-iz; ux=ux*ux*(3-2*ux); uz=uz*uz*(3-2*uz); c=cube(n); I=[];Jc=[];D=[]
    for a,b,w in((0,0,(1-ux)*(1-uz)),(1,0,ux*(1-uz)),(0,1,(1-ux)*uz),(1,1,ux*uz)):
        node=(iz+b)*NX+ix+a
        for d in range(6): I.append(np.arange(len(W)));Jc.append(node*6+d);D.append(w*c[:,d])
    return csr_matrix((np.concatenate(D),(np.concatenate(I),np.concatenate(Jc))),shape=(len(W),NX*NZ*6))
if __name__=='__main__':
    W,n,K,a,b,f=S[:,1:4],S[:,4:7],S[:,7],S[:,8:11],S[:,11:14],S[:,0].astype(int); s,B=sun(W,n); E0=old(W,n)+s; gg=np.load('/tmp/p/framegain.npy'); gg=np.where(np.isfinite(gg),gg,np.nanmedian(gg,0)).clip(.35,2.5); a=a/gg[f]; T=E0*a/b.clip(2e-4); use=(B<.02); print('kept',use.mean().round(2)); W,n,K,T,f,E0=W[use],n[use],K[use],T[use],f[use],E0[use]; A=rows(W,n); cnt=np.bincount(f,minlength=f.max()+1)
    # smooth over the room, and where she was never filmed it keeps the shape of the old light at the measured strength
    Rr=[];Rc=[];Rd=[];m=0
    for iz in range(NZ):
        for ix in range(NX):
            for dx,dz in((1,0),(0,1)):
                if ix+dx<NX and iz+dz<NZ:
                    for d in range(6): p,q=(iz*NX+ix)*6+d,((iz+dz)*NX+ix+dx)*6+d; Rr+=[m,m];Rc+=[p,q];Rd+=[1,-1];m+=1
    G=csr_matrix((Rd,(Rr,Rc)),shape=(m,A.shape[1])); node=np.array([[GX[i%NX],-3.,GZ[i//NX]] for i in range(NX*NZ)]); Dn=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1.]]); PR=np.concatenate([old(np.repeat(node,6,0),np.tile(Dn,(NX*NZ,1)))])*np.array([.50,.44,.48])
    c=np.array([1.2,.94,1.12]); hold=(f%5==2); 
    def fit(tr,c):
        X=np.zeros((A.shape[1],3)); r=np.ones(len(T))
        for ch in range(3):
            t=T[:,ch]/np.where(K==0,c[ch],1); w0=1/np.sqrt(cnt[f])*8/(np.median(t)+.5*t); w0=w0*np.where(K==0,(1.,.45,.05)[ch],(1.6,2.2,3.)[ch]); w=w0*tr; x=None
            for it in range(5):
                M=vstack([A.multiply(w[:,None]).tocsr(),G*6.0*4,csr_matrix((np.full(A.shape[1],3.0),(range(A.shape[1]),range(A.shape[1]))))]); y=np.r_[w*t,np.zeros(m),3.0*PR[:,ch]]; x=lsq_linear(M,y,bounds=(0,np.inf),lsmr_tol='auto',max_iter=60).x; e=(A@x-t)*w0; q=np.median(np.abs(e[tr>0]))*1.8+1e-6; w=w0*tr*np.sqrt(1/np.maximum(1,np.abs(e)/q))
            X[:,ch]=x
        # its colour changes slowly over the room: only the strength is free at every point, the ratio to red is one smooth field, read mostly off the white sleeves
        from scipy.sparse import diags
        Ar=(A@diags(X[:,0])).tocsr()
        for ch in (1,2):
            t=T[:,ch]/np.where(K==0,c[ch],1); w0=1/np.sqrt(cnt[f])*8/(np.median(t)+.5*t)*tr*np.where(K==0,(1.,.45,.10)[ch],3.); r0=np.median((T[:,ch]/T[:,0].clip(1e-3))[(K==1)&(tr>0)]); y=np.r_[w0*t,np.zeros(m),np.full(A.shape[1],2.0*r0)]
            M=vstack([Ar.multiply(w0[:,None]).tocsr(),G*12.0,csr_matrix((np.full(A.shape[1],2.0),(range(A.shape[1]),range(A.shape[1]))))]); q=lsq_linear(M,y,bounds=(.35,1.25),lsmr_tol='auto',max_iter=80).x; X[:,ch]=X[:,0]*q; print('  ratio to red',ch,np.percentile(q,[5,50,95]).round(2),'sleeves say',round(float(r0),2))
        return X
    for it in range(3):
        X=fit(np.ones(len(T)),c); e=A@X; q=K==0; c=np.array([np.median(T[q,k]/e[q,k].clip(1e-3)) for k in range(3)])/np.array([np.median(T[~q,k]/e[~q,k].clip(1e-3)) for k in range(3)]); print('cloth',c.round(3))
    Xh=fit((~hold).astype(float),c); srgb=lambda v: np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
    alb=np.array([.66,.150,.056]); al=np.where(K[:,None]==0,alb,np.array([.69,.70,.65])); true=srgb(T*al); 
    for nm,pred,c_ in(('light before',E0*al,None),('light now, frames it was solved on',(A@X)*al*np.where(K[:,None]==0,c,1),None),('light now, frames kept out of it',(A@Xh)*al*np.where(K[:,None]==0,c,1),'h')):
        g=hold if c_ else np.ones(len(T),bool); d=np.abs(srgb(pred[g])-true[g])*255; print('%-40s mean miss of 255: shirt %s  sleeves %s'%(nm,d[K[g]==0].mean(0).round(1),d[K[g]==1].mean(0).round(1)))
    np.savez('/tmp/p/probe.npz',X=X.reshape(NZ,NX,6,3),c=c); print('range',X.min().round(3),X.max().round(3),'albedo',(alb*c).round(3)); print('mean per side (+x -x up down +z -z)\n',X.reshape(-1,6,3).mean(0).round(3))
