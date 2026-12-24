# Everything of her in one file for the page
import bpy; import numpy as np,json,time; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from rig import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
LAB='/home/claude/playback/web/lab'; OUT=LAB+'/w3d/'
def edges(F): E=np.concatenate([np.stack([F[:,a],F[:,b]],1) for a,b in((0,1),(1,2),(2,3),(3,0))]); E=E[(E>=0).all(1)&(E[:,0]!=E[:,1])]; return np.unique(np.sort(E,1),axis=0,return_counts=True)
def normals(V,F):
    T=np.concatenate([F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros_like(V); [np.add.at(N,T[:,k],n) for k in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
def garment(name,cap):
    a=np.load(name+'.npz'); m=np.load(name+'_move.npz'); V,F,D,W=a['V'],a['F'],m['D'].copy(),m['W']; E,cnt=edges(F); k,l=cc(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(V),)*2)); big=l==np.bincount(l).argmax(); deg=np.bincount(E.ravel(),minlength=len(V))
    W=W.copy(); hd=[IX[b+q] for b in('hand','fore','arm') for q in 'LR']; low=np.clip((-3.6-V[:,1])/.8,0,1) if name=='shirt' else np.ones(len(V)); hw=W[:,hd].sum(1)*low; W[:,hd]*=(1-low)[:,None]; W/=np.maximum(W.sum(1,keepdims=True),1e-6); lost=W.sum(1)<.5; W[lost]=0; W[lost,IX['hips']]=1; print(name,'points that hung on a hand:',int((hw>.02).sum()))      # her hands hang beside her hips, the cloth there must not follow them
    bad=(hw>.02)|(np.linalg.norm(D,axis=2).max(0)>cap)|~np.isfinite(D).all((0,2))
    for _ in range(40):
        S_=np.zeros_like(D); c=np.zeros(len(V)); g=~bad; u,v=E[:,0],E[:,1]; 
        for x,y in((u,v),(v,u)): q=g[y]; np.add.at(c,x[q],1); [np.add.at(S_[k_],x[q],D[k_][y[q]]) for k_ in range(8)]
        f=bad&(c>0); D[:,f]=S_[:,f]/c[f][:,None]; bad=bad&~f
        if not bad.any(): break
    D=np.where(bad[None,:,None],0,D)
    for _ in range(2): S_=np.zeros_like(D); [np.add.at(S_[k_],E[:,0],D[k_][E[:,1]]) for k_ in range(8)]; [np.add.at(S_[k_],E[:,1],D[k_][E[:,0]]) for k_ in range(8)]; D=.6*D+.4*S_/np.maximum(deg,1)[None,:,None]
    keep=big; rm=np.full(len(V),-1); rm[keep]=np.arange(keep.sum()); fk=np.array([all(keep[i] for i in f if i>=0) for f in F]); F2=np.where(F[fk]>=0,rm[F[fk]],-1); V,D,W=V[keep],D[:,keep],W[keep]
    E,cnt=edges(F2); b=np.zeros(len(V),bool); b[E[cnt==1].ravel()]=True; Eb=E[cnt==1]; db=np.maximum(np.bincount(Eb.ravel(),minlength=len(V)),1)[:,None]; dg_=np.bincount(E.ravel(),minlength=len(V))[:,None]
    if name=='shirt':              # the hem hangs from the hips: it is lifted by a thigh (fit, below), it does not swing out with it
        for b_ in('thighL','thighR'): m_=W[:,IX[b_]]*.72; W[:,IX[b_]]-=m_; W[:,IX['hips']]+=m_
        N0=normals(V,F2); N0*=np.sign(np.median((N0*(V-np.c_[np.zeros(len(V)),V[:,1],np.zeros(len(V))])).sum(1))); o_=np.einsum('kij,ij->ki',D,N0); lim=.10+.8*np.clip((V[:,1]+6.6)/1.6,0,1); D-=np.maximum(o_-lim[None],0)[...,None]*N0[None]
    if name=='pants':              # the front of the thigh folds at the groin, not at the hip joint: above the fold the cloth stays with the hips
        f_=np.clip((-V[:,2]-.05)/.55,0,1); u_=np.clip((-7.-V[:,1])/2.6,0,1); u_=u_*u_*(3-2*u_); c_=1-f_*(1-u_)
        for b_ in('thighL','thighR'): m_=W[:,IX[b_]]*(1-c_); W[:,IX[b_]]-=m_; W[:,IX['hips']]+=m_
    if name=='pants':              # round the waist, under the shirt, the trousers lie still: no corner of them may stick out past the hem
        k_=np.clip((-7.6-V[:,1])/2.6,0,1); k_=k_*k_*(3-2*k_); N0=normals(V,F2); s0=np.sign(np.median((N0*(V-np.stack([V[:,0]*.0+np.sign(V[:,0])*1.1*(V[:,1]<-8),V[:,1],np.zeros(len(V))],1))).sum(1))) or 1; o_=np.einsum('kij,ij->ki',D,N0*s0); D-=(np.maximum(o_-.08-.5*np.clip((-9.5-V[:,1])/3.5,0,1)[None],0))[...,None]*(N0*s0)[None]; D*=(.12+.88*k_)[None,:,None]
    for it in range(14 if name=='pants' else 46):          # clean hems and neckline
        for X_ in [V]+[D[k_] for k_ in range(8)]: S_=np.zeros_like(X_); np.add.at(S_,Eb[:,0],X_[Eb[:,1]]); np.add.at(S_,Eb[:,1],X_[Eb[:,0]]); X_[b]+=(S_/db-X_)[b]*.5
    if name=='shirt':              # the lower edge hangs nearly level, with long soft waves instead of scallops
        h_=b&(V[:,1]<-6.5); near_=(V[:,1]<-6.2); yh=V[h_,1].copy(); a_=np.arctan2(V[h_,0],-V[h_,2]); c_=np.stack([np.ones(h_.sum())]+[f(k*a_) for k in(1,2,3) for f in(np.cos,np.sin)],1); fit_=c_@np.linalg.lstsq(c_,yh,rcond=None)[0]; dy=(fit_-yh)*.8; from scipy.spatial import cKDTree; T_=cKDTree(V[h_]); q=np.where(near_)[0]; d_,j_=T_.query(V[q],k=6); w_=1/(d_+.02); dd=(dy[j_]*w_).sum(1)/w_.sum(1)*np.clip(1-d_[:,0]/1.3,0,1); V[q,1]+=dd; print('hem was uneven by %.2f, now %.2f'%(np.abs(yh-fit_).max(),np.abs(V[h_,1]-fit_).max()))
    near=np.zeros(len(V),bool); near[E[(b[E[:,0]]|b[E[:,1]])].ravel()]=True; near&=~b
    for it in range(4): S_=np.zeros_like(V); np.add.at(S_,E[:,0],V[E[:,1]]); np.add.at(S_,E[:,1],V[E[:,0]]); V[near]+=(S_/np.maximum(dg_,1)-V)[near]*.5
    dist=np.where(b,0.,9.)       # how far from a hem
    ln=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1)
    for _ in range(12): np.minimum.at(dist,E[:,0],dist[E[:,1]]+ln); np.minimum.at(dist,E[:,1],dist[E[:,0]]+ln)
    N=normals(V,F2); ND=np.stack([normals(V+D[k_],F2) for k_ in range(8)]); 
    if np.median((N*(V-V.mean(0))).sum(1))<0: N,ND=-N,-ND; F2=np.where(F2[:,3:]>=0,F2[:,[3,2,1,0]],np.c_[F2[:,[2,1,0]],F2[:,3]])
    print(name,len(V),len(F2),'cloth moves up to %.2f'%np.linalg.norm(D,axis=2).max()); return V,F2,N,W,D,ND,dist
P=[]            # parts: V F N T UV W mat ao extra
def part(V,F,N,W,mat,T=None,UV=None,ao=None,g=None,b=None): n=len(V); P.append(dict(V=V,F=F,N=N,W=W,mat=np.full(n,mat) if np.isscalar(mat) else mat,T=np.zeros((n,3)) if T is None else T,UV=np.zeros((n,2)) if UV is None else UV,ao=np.full(n,-1.) if ao is None else ao,g=np.zeros(n) if g is None else g,b=np.zeros(n) if b is None else b))
# At eight moments of the stride the shirt is laid over the trousers as they really are then, so that a thigh coming forward lifts the hem instead of breaking through it
import subprocess; subprocess.run(['node','poses.mjs',LAB,'move.json','poses.json'],check=True); POSE=np.array(json.load(open('poses.json'))['bones']).reshape(8,-1,3,4)
def fit(gap=.13):
    V,F2,N,W_,D,ND,dist=s; Wp=p_[3]/p_[3].sum(1,keepdims=True); Wq=Wsh/Wsh.sum(1,keepdims=True); E,_=edges(F2); dg=np.maximum(np.bincount(E.ravel(),minlength=len(V)),1)[:,None]; zone=np.clip((-4.6-V[:,1])/1.2,0,1); tot=0
    for k in range(9):          # the last one is her standing still
        rest_=k==8; M=np.tile(np.eye(3,4),(POSE.shape[1],1,1)) if rest_ else POSE[k]; Ap=np.einsum('vb,bij->vij',Wp,M); As=np.einsum('vb,bij->vij',Wq,M); Pp=np.einsum('vij,vj->vi',Ap[:,:,:3],p_[0]+(0 if rest_ else p_[4][k]))+Ap[:,:,3]; Np=np.einsum('vij,vj->vi',Ap[:,:,:3],p_[2] if rest_ else p_[5][k]); Np/=np.linalg.norm(Np,axis=1)[:,None]; S0=np.einsum('vij,vj->vi',As[:,:,:3],V+(0 if rest_ else D[k]))+As[:,:,3]
        bq=BVHTree.FromPolygons([tuple(v) for v in Pp.tolist()],[tuple(int(i) for i in f if i>=0) for f in p_[1]]); X_=S0.copy(); z=np.where(zone>0)[0]; mx=0
        for it in range(6):
            mv=np.zeros_like(X_)
            for i in z:
                h=bq.find_nearest(Vector(X_[i]),2.2)
                if h[0] is None: continue
                f=p_[1][h[2]]; n=Np[[j for j in f if j>=0]].mean(0); n/=np.linalg.norm(n); g=float((X_[i]-np.array(h[0]))@n)
                if g<gap: mv[i]=n*(gap-g)*zone[i]
            m=np.linalg.norm(mv,axis=1); mx=max(mx,m.max()); hold=m>0
            if it<5:
                for _ in range(5): S_=np.zeros_like(mv); np.add.at(S_,E[:,0],mv[E[:,1]]); np.add.at(S_,E[:,1],mv[E[:,0]]); q=S_/dg; mv=np.where((np.linalg.norm(q,axis=1)>np.linalg.norm(mv,axis=1))[:,None],.5*mv+.5*q,mv)
            X_+=mv
        d=np.einsum('vij,vj->vi',np.linalg.inv(As[:,:,:3]),X_-S0); tot=max(tot,mx); print('   moment',k,'was through by up to %.2f'%(mx-gap),'points moved',int((np.linalg.norm(d,axis=1)>.01).sum()))
        if rest_: V+=d; D-=d[None]
        else: D[k]+=d
    N[:]=normals(V,F2)*np.sign(np.median((normals(V,F2)*N).sum(1))); 
    for k in range(8): n_=normals(V+D[k],F2); ND[k]=n_*np.sign(np.median((n_*N).sum(1)))
s=garment('shirt',.9); W=s[3]; y=s[0][:,1]; hem=np.clip((-3.6-y)/4.0,0,1)**1.4*.75; k_=W[:,IX['hips']]+W[:,IX['spine']]; W[:,IX['hem']]+=hem*k_; W[:,IX['hips']]*=1-hem; W[:,IX['spine']]*=1-hem; Wsh=W; p_=garment('pants',1.3); fit(); part(s[0],s[1],s[2],Wsh,7,g=np.clip(s[6]/1.2,0,1)); cv_=np.clip((p_[0][:,1]+8.6)/1.0,0,1); part(p_[0],p_[1],p_[2],p_[3],8,g=np.clip(p_[6]/1.2,0,1),b=cv_*cv_*(3-2*cv_)); D=np.concatenate([s[4],p_[4]],1); ND=np.concatenate([s[5],p_[5]],1); nc=D.shape[1]
b0=np.load('body0.npz'); used=np.unique(b0['F']); WB=reduce(b0['w'],b0['names'].tolist()); h=np.load('shoes.npz'); V,F=h['V'],h['F']; F=np.c_[F,np.full((len(F),4-F.shape[1]),-1)] if F.shape[1]<4 else F; N=normals(V,F); 
if np.median((N*(V-np.stack([np.sign(V[:,0])*1.2,np.full(len(V),-16),np.full(len(V),-1.)],1))).sum(1))<0: N=-N
WS=np.zeros((len(V),len(BN)),np.float32); toe=np.clip((-1.28-V[:,2])/.5,0,1); toe=toe*toe*(3-2*toe)
for sd,sg in(('L',-1),('R',1)): k=V[:,0]*sg>0; WS[k,IX['foot'+sd]]=1-toe[k]; WS[k,IX['toe'+sd]]=toe[k]
part(V,F,N,WS,9)
k=np.load('skin.npz'); part(k['V'],k['F'],k['N'],k['W'],np.where(np.isin(np.arange(len(k['V'])),k['F'][k['head']]),0,1),UV=k['UV']); e=np.load('eyes.npz'); part(e['V'],e['F'],e['N'],e['W'],2,ao=np.ones(len(e['V']))); ha=np.load('hair.npz'); hb=ha['b']; WH=np.zeros((len(hb),len(BN)),np.float32); on=hb>=0; WH[~on,IX['head']]=1; q=np.clip(hb[on]*7,0,6.999); i0=np.minimum(q.astype(int),6); fr=np.clip(q-i0-.5,-.5,.5); j=np.clip(i0+np.where(fr<0,-1,1),0,6); r=np.where(on)[0]; WH[r,IX['braid0']+i0]+=1-np.abs(fr); WH[r,IX['braid0']+j]+=np.abs(fr); top=np.clip(1-hb/.10,0,1)*on; WH*=(1-top)[:,None]; WH[:,IX['head']]+=np.where(on,top,0)
hs,bs_=int(ha['head_n']),int(ha['braid_n']); hm=np.full(len(hb),3); hm[hs:bs_]=4; hm[ha['mat']==1]=5; seed=(np.cumsum(np.r_[0,(np.diff(ha['UV'][:,1])<-.5)|(np.abs(np.diff(hb))>.5)])//2*0.61803)%1; solid=np.isin(hm,[4,5]); fs=solid[ha['F']].all(1)
def sub(m,F): v=np.unique(F); rm=np.full(len(hb),-1); rm[v]=np.arange(len(v)); part(ha['V'][v],rm[F],ha['N'][v],WH[v],hm[v],T=ha['T'][v],UV=ha['UV'][v],ao=ha['ao'][v],g=seed[v],b=np.clip(hb[v],0,1))
sub(solid,ha['F'][fs]); nsolid=len(P); sub(~solid,ha['F'][~fs]); l=np.load('lash.npz'); part(l['V'],l['F'],l['N'],l['W'],6,ao=np.ones(len(l['V'])),b=(l['V'][:,1]>1.49)*1.)
# shade in the hollows: how much of the sky above each point is open
occ=[]; o=0; OV=[]
for q in P[:4]+[P[5]]: OV.append(q['V']); occ+= [tuple(int(i)+o for i in f if i>=0) for f in q['F']]; o+=len(q['V'])
bv=BVHTree.FromPolygons([tuple(v) for v in np.concatenate(OV).tolist()],occ); rng=np.random.default_rng(3); d=rng.normal(size=(40,3)); d/=np.linalg.norm(d,axis=1)[:,None]; t0=time.time(); 
def opened(V,N,off=.03,bv=bv):
    A=np.zeros(len(V))
    for i in range(len(V)):
        n=N[i]; p=Vector(V[i]+n*off); s_=0.;w_=0.
        for v in d:
            c=v@n
            if c<0: c=-c; v=-v
            h_=bv.ray_cast(p,Vector(v),2.6); w_+=c; s_+=c*(1. if h_[0] is None else min(1,h_[3]/2.6)**.7)
        A[i]=s_/w_
    return A
for q in P:
    if q['ao'][0]==-1.: q['ao']=opened(q['V'],q['N'])
# under the hem of the shirt the trousers show when it lifts: there the shirt does not count
oc2=[]; o=0; O2=[]
for q in P[1:4]: O2.append(q['V']); oc2+=[tuple(int(i)+o for i in f if i>=0) for f in q['F']]; o+=len(q['V'])
b2=BVHTree.FromPolygons([tuple(v) for v in np.concatenate(O2).tolist()],oc2); k_=np.where(P[1]['b']>0)[0]; P[1]['ao'][k_]=np.maximum(P[1]['ao'][k_],.72*opened(P[1]['V'][k_],P[1]['N'][k_],bv=b2))
print('hollows in %.0f s'%(time.time()-t0)); q=P[3]; hid=(q['ao']<.10)&(q['mat']==0); fk=~hid[q['F']].all(1); q['F']=q['F'][fk]; v=np.unique(q['F']); rm=np.full(len(q['V']),-1); rm[v]=np.arange(len(v)); q['F']=rm[q['F']]; [q.__setitem__(k_,q[k_][v]) for k_ in('V','N','T','UV','W','mat','ao','g','b')]; print('skin that can be seen',len(v))
q['g']=np.clip((np.abs(q['V'][:,0])-.86)/.08,0,1)*(np.abs(q['V'][:,1]-1.2)<.5)*(q['mat']==0)      # ears let light through
A={k_:np.concatenate([q[k_] for q in P]) for k_ in('V','N','T','UV','W','mat','ao','g','b')}; off=np.cumsum([0]+[len(q['V']) for q in P]); I=[]
def tri(F,o): return np.concatenate([F[:,:3],F[F[:,3]>=0][:,[0,2,3]]])+o
idx=[tri(q['F'],off[i]) for i,q in enumerate(P)]; op=np.concatenate(idx[:nsolid]); al=np.concatenate(idx[nsolid:]); lo,hi=A['V'].min(0)-.01,A['V'].max(0)+.01; n=len(A['V'])
top=np.argsort(-A['W'],1)[:,:4]; w=np.take_along_axis(A['W'],top,1); w/=w.sum(1,keepdims=True); w8=np.round(w*255).astype(int); w8[:,0]+=255-w8.sum(1)
B=np.zeros(n,np.dtype([('p','<u2',3),('m','<u2'),('n','i1',4),('t','i1',4),('uv','<f2',2),('b','u1',4),('w','u1',4),('c','u1',4)])); B['p']=np.round((A['V']-lo)/(hi-lo)*65535); B['m']=A['mat']; B['n'][:,:3]=np.round(A['N']*127); B['t'][:,:3]=np.round(A['T']*127); B['uv']=A['UV']; B['b']=top; B['w']=w8; B['c'][:,0]=np.round(np.clip(A['ao'],0,1)*255); B['c'][:,1]=np.round(np.clip(A['g'],0,1)*255); B['c'][:,2]=np.round(np.clip(A['b'],0,1)*255)
TW=1024; dm=float(np.abs(D).max()); px=np.zeros((nc*8,2,4),np.uint8); d_=D.transpose(1,0,2).reshape(-1,3); px[:,0,:3]=np.round(np.clip(d_/dm,-1,1)*127+128); px[:,1,:3]=np.round(ND.transpose(1,0,2).reshape(-1,3)*127+128); px=px.reshape(-1,4); H=int(np.ceil(len(px)/TW)); T_=np.zeros((TW*H,4),np.uint8); T_[:len(px)]=px
raw=B.tobytes()+op.astype('<u4').tobytes()+al.astype('<u4').tobytes()+T_[:,:3].tobytes(); open(OUT+'hero.bin','wb').write(raw)
M=json.load(open('move.json')); M.update(verts=n,solid=int(op.size),soft=int(al.size),lo=lo.round(4).tolist(),hi=hi.round(4).tolist(),cloth=nc,foldw=TW,foldh=H,foldmax=round(dm,4)); json.dump(M,open(OUT+'hero.json','w'),separators=(',',':')); import shutil; shutil.copy('skin.webp',OUT+'skin.webp'); print('points',n,'triangles',len(op),'+',len(al),'file %.2f MB'%(len(raw)/1e6))
