# geo.py: the room with its remodelled corner: curtain, rope, holed partition, bracket, shelf and rolls, toilet, mirror, door window. -> geo.npz (pos nor uv part parts, uv in room units)
import numpy as np
m=np.load('/tmp/g/w/cell.npz',allow_pickle=True); P=m['pos'].astype(np.float64); Nn=m['nor'].astype(np.float64); U=m['uv'].astype(np.float64); part=m['part']; PN=[str(q) for q in m['parts']]; MT=[str(q).split('.')[0] for q in m['mats']]; pm=np.zeros(len(PN),int); pm[part]=m['mat']; MAT=[MT[i] for i in pm]
OUT=[]  # name, material, pos T33, nor T33, uv T32, old uv or None
def tri(n,mt,p,nr,uv): OUT.append((n,mt,np.asarray(p,float),np.asarray(nr,float),np.asarray(uv,float)))
def vnorm(G,wrapu=False,wrapv=False):
    du=np.gradient(G,axis=0); dv=np.gradient(G,axis=1)
    if wrapu: du=(np.roll(G[:-1],-1,0)-np.roll(G[:-1],1,0)); du=np.concatenate([du,du[:1]])
    if wrapv: dv=(np.roll(G[:,:-1],-1,1)-np.roll(G[:,:-1],1,1)); dv=np.concatenate([dv,dv[:,:1]],1)
    n=np.cross(du,dv); return n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-9)
def patch(n,mt,G,flip=False,wrapu=False,wrapv=False,maxlen=60.):   # G: nu x nv x 3 grid -> triangles with a flat layout in room units
    G=np.asarray(G,float); N=vnorm(G,wrapu,wrapv); lu=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2).mean(1))]; lv=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=1),axis=2).mean(0))]; UU,VV=np.meshgrid(lu,lv,indexing='ij'); W=np.dstack([UU,VV]); i=lambda A: (A[:-1,:-1],A[1:,:-1],A[1:,1:],A[:-1,1:])
    a,b,c,d=i(G); na,nb,nc,nd=i(N); ua,ub,uc,ud=i(W); s=-1 if flip else 1; q=lambda x,y,z: np.stack([x,y,z],2).reshape(-1,3,x.shape[-1])
    if flip: p=np.r_[q(a,c,b),q(a,d,c)]; nr=-np.r_[q(na,nc,nb),q(na,nd,nc)]; uv=np.r_[q(ua,uc,ub),q(ua,ud,uc)]
    else: p=np.r_[q(a,b,c),q(a,c,d)]; nr=np.r_[q(na,nb,nc),q(na,nc,nd)]; uv=np.r_[q(ua,ub,uc),q(ua,uc,ud)]
    A=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1); k=A>1e-7; tri(n,mt,p[k],nr[k],uv[k])
def flatpoly(n,mt,pts,nrm):  # convex fan
    pts=np.asarray(pts,float); c=pts.mean(0); nrm=np.asarray(nrm,float); e=pts[1]-pts[0]; e/=np.linalg.norm(e); f=np.cross(nrm,e); T=[]
    for a,b in zip(pts,np.roll(pts,-1,0)):
        t=np.array([c,a,b]); 
        if np.cross(t[1]-t[0],t[2]-t[0])@nrm<0: t=t[[0,2,1]]
        T.append(t)
    T=np.array(T); tri(n,mt,T,np.broadcast_to(nrm,T.shape),np.dstack([(T-c)@e,(T-c)@f]))
def quad(n,mt,a,b,c,d,nrm): flatpoly(n,mt,[a,b,c,d],nrm)
def box(n,mt,x0,x1,y0,y1,z0,z1,skip=''):
    for f,pts,nr in (('l',[(x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)],(-1,0,0)),('r',[(x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)],(1,0,0)),('b',[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],(0,-1,0)),('t',[(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],(0,1,0)),('n',[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],(0,0,-1)),('f',[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],(0,0,1))):
        if f not in skip: flatpoly(n,mt,pts,nr)
def tube(n,mt,C,r,seg=10):
    C=np.asarray(C,float); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); up=np.array([0,1.,0]) if abs(T[0][1])<.9 else np.array([1.,0,0]); A=np.cross(T,up); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(T,A); a=np.linspace(0,2*np.pi,seg+1); r=np.broadcast_to(r,(len(C),)); G=C[:,None]+r[:,None,None]*(A[:,None]*np.cos(a)[None,:,None]+B[:,None]*np.sin(a)[None,:,None]); patch(n,mt,G,wrapv=True)
    q=vnorm(G,wrapv=True); 
    if ((G-C[:,None])*q).sum()<0: OUT.pop(); patch(n,mt,G,flip=True,wrapv=True)
DROP={'towel up'}|{n for n in PN if n.startswith('bag ')}|{n for n in PN if n.startswith('lamp')}|{'crossword','poster beach','poster sun','notes','curtain','rope','panel','panel arm','ledge','toilet','mirror','trees','door leaf','door glass','obs glass','post foot'}|{n for n in PN if 'lamp' in n and n.endswith('light')}
for i,n in enumerate(PN):
    if n in DROP: continue
    k=part==i; Q=P[k]
    for s_,(a0,a1),(b0,b1),dy,(za,zb) in (('shelf2 ',(7.6,16.04),(8.7,15.7),.21,(2.48,2.33)),('shelf3 up ',(30.57,38.83),(30.9,37.9),.27,(2.39,2.35)),('shelf4 up ',(54.37,62.63),(54.2,61.2),.36,(2.39,2.35))):   # shelves set where the pictures put them
        if n.startswith(s_): Q=Q.copy(); Q[...,0]=b0+(Q[...,0]-a0)*(b1-b0)/(a1-a0); Q[...,1]+=dy; Q[...,2]=np.where(Q[...,2]>.3,.3+(Q[...,2]-.3)*(zb-.3)/(za-.3),Q[...,2])
    OUT.append((n,MAT[i],Q,Nn[k],U[k],'old'))
FL,CE,ZB=-16.4,14.5,64.2
# ---- curtain: one sheet in five folds, measured from the pictures
Y=np.r_[np.linspace(6.7,-15.7,40)]; X=np.linspace(-15.95,-12.5,108); I=lambda t,*q: np.interp(t,[a for a,_ in q],[b for _,b in q])
R=[(lambda y: I(y,(-8.5,-15.62),(-4,-15.5),(0,-15.4),(3,-15.2),(6,-15.06)),.34,.95),(lambda y: I(y,(-8.5,-15.1),(-4,-15.0),(0,-14.85),(3,-14.62),(6,-14.25)),.30,.8),(lambda y: I(y,(-4,-14.22),(0,-14.2),(4.5,-14.08)),.24,.75),(lambda y: I(y,(-8,-13.78),(4,-13.80)),.27,.7),(lambda y: I(y,(-4,-13.2),(0,-13.25),(5,-13.38)),.33,.85)]
G=np.zeros((len(X),len(Y),3))
for j,y in enumerate(Y):
    sh=.05*np.sin(y*1.3)+.03*np.sin(y*3.1+1); d=np.full(len(X),0.); 
    for q,(c,w,h) in enumerate(R):
        ww=w*(1+.10*np.sin(y*.8+q*2)); hh=h*(1+.12*np.sin(y*.55+q*1.7))*(1 if q!=2 else np.clip((4.9-y)/1.5,0,1)); u=(X-c(y))/ww; d=np.maximum(d,hh*np.sqrt(np.clip(1-np.abs(u)**2.2,0,1)))
    d=np.convolve(np.pad(d,2,mode='edge'),[.1,.2,.4,.2,.1],'valid'); edge=np.interp(y,[-9,-6,0,5.5],[-12.62,-12.6,-12.66,-12.5]); x=X.copy(); x=np.where(X>-12.9,-12.9+(X+12.9)*(edge+12.9)/(.4),X); top=np.where(x<-14.75,6.62,np.where(x<-13.92,6.5,np.where(x<-13.65,5.95,6.02)))+.05*np.sin(x*9); G[:,j,0]=x; G[:,j,1]=np.minimum(y,top); G[:,j,2]=42.95-d+sh*.4
patch('curtain','linen',G,flip=False); 
n_=OUT[-1][3]
if n_[...,2].mean()>0: OUT.pop(); patch('curtain','linen',G,flip=True)
Gb=G.copy(); Gb[...,2]+=.05; patch('curtain back','linen',Gb,flip=not (n_[...,2].mean()>0))
# ---- rope: from the post, sagging, over the curtain, to the left wall; two turns round the post and a loose end
def rope(C): C=np.asarray(C,float); return C
xs=np.linspace(1.75,-12.45,40); yr=np.interp(xs,[-12.45,-9,-5,-2,1.75],[5.52,5.36,5.62,6.05,6.88]); yr=np.convolve(np.pad(yr,3,mode='reflect',reflect_type='odd'),np.ones(7)/7,'valid'); tube('rope','linen',np.c_[xs,yr,np.linspace(43.75,42.75,40)],.075,8)
xs=np.linspace(-12.45,-17.25,16); tube('rope','linen',np.c_[xs,np.interp(xs,[-17.25,-15.2,-14,-12.45],[6.55,6.2,5.8,5.52]),np.linspace(42.75,42.4,16)],.075,8)
for y0 in (6.72,6.92): 
    c=np.array([(1.76,43.52),(2.84,43.52),(2.84,44.58),(1.76,44.58),(1.76,43.52)]); s=np.linspace(0,4,33); f=np.minimum(s.astype(int),3); q=c[f]*(1-(s-f))[:,None]+c[np.minimum(f+1,4)]*(s-f)[:,None]; q=(q-[2.3,44.05]); q*=(1-.12*np.maximum(0,np.abs(((s+.5)%1)-.5)-.35)/.15)[:,None]; q+=[2.3,44.05]; tube('rope','linen',np.c_[q[:,0],y0+.09*np.sin(s*1.6+y0*9),q[:,1]],.085,8)
tube('rope','linen',[(1.8,6.95,43.6),(1.7,7.25,43.5),(1.95,7.4,43.45),(2.1,7.1,43.45)],.07,8); s=np.linspace(0,1,24); tube('rope','linen',np.c_[1.72-.14*s+.03*np.sin(s*30),6.7-1.95*s,43.5+.03*np.cos(s*30)],.07,8); tube('rope','linen',[(2.7,6.75,43.5),(3.0,6.6,43.45),(3.1,6.72,43.4)],.06,8)
# ---- partition: plate with 6 x 8 round holes, 2.33 up and 2.17 along
HZ=45.82+2.17*np.arange(8); HY=1.62-2.33*np.arange(6); r=.215; x0,x1=2.12,2.36; zc=np.r_[44.5,(HZ[:-1]+HZ[1:])/2,63.95]; yc=np.r_[2.9,(HY[:-1]+HY[1:])/2,-12.08]; a=np.linspace(0,2*np.pi,25)
for sx,nx in ((x0,-1),(x1,1)):
    T=[];
    for i,hz in enumerate(HZ):
        for j,hy in enumerate(HY):
            z0,z1,y1,y0=zc[i],zc[i+1],yc[j],yc[j+1]; ca,sa=np.cos(a),np.sin(a); t=np.minimum(np.where(ca>1e-9,(z1-hz)/np.maximum(ca,1e-9),np.where(ca<-1e-9,(z0-hz)/np.minimum(ca,-1e-9),1e9)),np.where(sa>1e-9,(y1-hy)/np.maximum(sa,1e-9),np.where(sa<-1e-9,(y0-hy)/np.minimum(sa,-1e-9),1e9))); O=np.c_[hz+t*ca,hy+t*sa]
            # put ring points on the corners exactly
            for cz,cy in ((z0,y0),(z0,y1),(z1,y0),(z1,y1)): d_=np.hypot(O[:,0]-cz,O[:,1]-cy); O[d_==d_.min()]=(cz,cy)
            C=np.c_[hz+r*ca,hy+r*sa]
            for q in range(24): T+= [[C[q],O[q],O[q+1]],[C[q],O[q+1],C[q+1]]]
    T=np.array(T); p=np.concatenate([np.full(T.shape[:2]+(1,),sx),T[...,1:],T[...,:1]],2); f=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])[:,0]*nx<0; p[f]=p[f][:,[0,2,1]]; A=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1); p=p[A>1e-8]; tri('panel' if nx<0 else 'panel far','steel',p,np.broadcast_to([nx,0,0],p.shape),np.dstack([p[...,2],p[...,1]]))
L_=[]
for hz in HZ:
    for hy in HY: G=np.zeros((2,25,3)); G[0,:,0]=x0; G[1,:,0]=x1; G[:,:,1]=hy+r*np.sin(a); G[:,:,2]=hz+r*np.cos(a); patch('panel rim','steel',G,wrapv=True); q=OUT[-1]; c=np.array([0,hy,hz]); w=((q[2]-c)*[0,1,1]*q[3]).sum(); 
    if 0: pass
for k in range(len(OUT)):       # the inside of a hole faces its middle
    q=OUT[k]
    if q[0]=='panel rim':
        c=q[2].reshape(-1,3).mean(0); 
        if ((q[2]-c)*[0,1,1]*q[3]).sum()>0: OUT[k]=(q[0],q[1],q[2][:,[0,2,1]],-q[3][:,[0,2,1]],q[4][:,[0,2,1]])
quad('panel edge','steel',(x0,2.9,44.5),(x1,2.9,44.5),(x1,2.9,63.95),(x0,2.9,63.95),(0,1,0)); quad('panel edge','steel',(x0,-12.08,44.5),(x1,-12.08,44.5),(x1,-12.08,63.95),(x0,-12.08,63.95),(0,-1,0))
# lip along the top, as in the pictures
box('panel lip','metal_blue',x0-.05,x1+.05,2.86,2.98,44.5,62.9,'')
# ---- the long round-ended plate the partition is bolted to
c0=2.42; rr=1.2; t=np.linspace(0,np.pi,17); O=np.r_[np.c_[c0+rr*np.cos(t),3.35+rr*np.sin(t)],np.c_[c0-rr*np.cos(t),-12.75-rr*np.sin(t)]]; zf=ZB-.32
flatpoly('bracket','metal_blue',np.c_[O,np.full(len(O),zf)],(0,0,-1)); O2=np.r_[O,O[:1]]; G=np.zeros((len(O2),2,3)); G[:,:,:2]=O2[:,None]; G[:,0,2]=zf; G[:,1,2]=ZB; patch('bracket side','metal_blue',G); q=OUT[-1]; 
if ((q[2]-[c0,-4.7,0])*[1,.1,0]*q[3]).sum()<0: OUT.pop(); patch('bracket side','metal_blue',G,flip=True)
for bx,by in ((c0-.66,3.72),(c0+.66,3.72),(c0-.66,-13.1),(c0+.66,-13.1)): t=np.linspace(0,2*np.pi,15)[:-1]; flatpoly('bracket bolt','metal_blue',np.c_[bx+.15*np.cos(t),by+.15*np.sin(t),np.full(14,zf-.1)],(0,0,-1)); t=np.linspace(0,2*np.pi,15); G=np.zeros((15,2,3)); G[:,:,0]=(bx+.15*np.cos(t))[:,None]; G[:,:,1]=(by+.15*np.sin(t))[:,None]; G[:,0,2]=zf-.1; G[:,1,2]=zf; patch('bracket bolt','metal_blue',G,flip=True)
# ---- shelf with its slanted end, and two rolls
SH=dict(y=-6.32,x=.42,z0=46.3,z1=62.6)
T=[(x0,SH['z0']),(SH['x'],SH['z0']+1.6),(SH['x'],SH['z1']),(x0,SH['z1'])]; flatpoly('shelf','metal_blue',[(x,SH['y'],z) for x,z in T],(0,1,0)); flatpoly('shelf','metal_blue',[(x,SH['y']-.16,z) for x,z in T],(0,-1,0))
for (xa,za),(xb,zb_) in zip(T[:2],T[1:3]): n_=np.array([-(zb_-za),0,(xb-xa)],float); n_/=np.linalg.norm(n_); n_=n_ if n_[0]<0 else -n_; quad('shelf edge','metal_blue',(xa,SH['y'],za),(xb,SH['y'],zb_),(xb,SH['y']-.16,zb_),(xa,SH['y']-.16,za),n_)
def roll(n,cx,cz,y,R,h,ri=.24,tilt=0):
    a=np.linspace(0,2*np.pi,33); prof=[(ri,.0),(ri,h),(R-.04,h),(R,h-.05),(R,.04),(R-.04,0)]
    for (r0,h0),(r1,h1) in zip(prof,prof[1:]):
        G=np.zeros((33,2,3)); 
        for q,(rq,hq) in enumerate(((r0,h0),(r1,h1))): G[:,q]=np.c_[cx+rq*np.cos(a)+tilt*hq,np.full(33,y+hq),cz+rq*np.sin(a)]
        patch(n,'linen',G,wrapu=True); q=OUT[-1]; e=q[2]-[cx,y+h/2,cz]; 
        want=(-1 if r0==r1==ri else 1); s=((e*[1,0,1])*q[3]).sum()*want if r0!=ri or r1==ri else q[3][...,1].sum()
        if s<0: OUT.pop(); patch(n,'linen',G,flip=True,wrapu=True)
roll('shelf roll a',1.28,57.2,SH['y'],.60,1.22); roll('shelf roll b',1.22,55.85,SH['y'],.60,1.22)
# ---- toilet: egg-shaped rim, hopper inside, the body runs down to the floor
def egg(w,zf_,zb,n=41):   # from back left round the front to back right
    zs=zf_+w; t=np.linspace(0,np.pi,n); q=np.c_[-8.18-w*np.cos(t),zs-w*np.sin(t)]; return np.r_[[[-8.18-w,zb]],q,[[-8.18+w,zb]]]
prof=[(1.95,56.62,-12.42),(2.05,56.5,-12.36),(2.08,56.45,-12.5),(2.06,56.52,-12.72),(2.0,56.9,-13.3),(1.98,57.5,-14.3),(1.98,58.0,-15.3),(1.98,58.1,-16.4)]; G=np.stack([np.c_[e[:,0],np.full(len(e),y),e[:,1]] for w,z,y in prof for e in [egg(w,z,60.6)]],1); patch('toilet','metal',G); q=OUT[-1]
if (q[3][...,2]*(q[2][...,2]<58)).sum()>0: OUT.pop(); patch('toilet','metal',G,flip=True)
def oval(w,z0,z1,y,n=49): t=np.linspace(0,2*np.pi,n); return np.c_[-8.18+w*np.cos(t),np.full(n,y),(z0+z1)/2+(z1-z0)/2*np.sin(t)]
prof=[(1.62,56.95,60.3,-12.42),(1.55,57.0,60.25,-12.62),(1.35,57.4,60.1,-13.2),(1.0,57.9,59.9,-13.8),(.62,58.4,59.6,-14.2),(.3,58.8,59.3,-14.35),(.02,59.0,59.1,-14.38)]; G=np.stack([oval(*q) for q in prof],1); patch('toilet bowl','metal',G,wrapu=True); q=OUT[-1]
if q[3][...,1].sum()<0: OUT.pop(); patch('toilet bowl','metal',G,flip=True,wrapu=True)
e=egg(1.95,56.62,60.6,49-2); o=oval(1.62,56.95,60.3,-12.42,49); ang=np.arctan2(o[:,2]-59.,o[:,0]+8.18); E=np.c_[e[:,0],np.full(len(e),-12.42),e[:,1]]; E=np.r_[E,[[ -8.18,-12.42,60.6]],E[:1]]
sE=np.arctan2(E[:,2]-59.,E[:,0]+8.18); 
# rim top: join by angle
aa=np.linspace(-np.pi,np.pi,73); so=np.argsort(sE[:-1]); se=sE[:-1][so]; Ex=np.interp(aa,np.r_[se-2*np.pi,se,se+2*np.pi],np.tile(E[:-1][so][:,0],3)); Ez=np.interp(aa,np.r_[se-2*np.pi,se,se+2*np.pi],np.tile(E[:-1][so][:,2],3)); so=np.argsort(ang[:-1]); sa_=ang[:-1][so]; Ox=np.interp(aa,np.r_[sa_-2*np.pi,sa_,sa_+2*np.pi],np.tile(o[:-1][so][:,0],3)); Oz=np.interp(aa,np.r_[sa_-2*np.pi,sa_,sa_+2*np.pi],np.tile(o[:-1][so][:,2],3)); G=np.stack([np.c_[Ex,np.full(73,-12.42),Ez],np.c_[Ox,np.full(73,-12.42),Oz]],1); patch('toilet rim','metal',G,wrapu=True); q=OUT[-1]
if q[3][...,1].sum()<0: OUT.pop(); patch('toilet rim','metal',G,flip=True,wrapu=True)
# ---- mirror: polished steel with round corners in a thin frame
def rrect(x0,x1,y0,y1,r,n=7): t=np.linspace(0,np.pi/2,n); C=[(x1-r,y1-r,0),(x0+r,y1-r,1),(x0+r,y0+r,2),(x1-r,y0+r,3)]; return np.concatenate([np.c_[cx+r*np.cos(t+k*np.pi/2),cy+r*np.sin(t+k*np.pi/2)] for cx,cy,k in C])
O=rrect(-9.9,-6.42,-.18,4.4,.5); I2=rrect(-9.78,-6.54,-.06,4.28,.42); flatpoly('mirror','mirror',np.c_[I2,np.full(len(I2),ZB-.10)],(0,0,-1)); O_=np.r_[O,O[:1]]; I_=np.r_[I2,I2[:1]]; G=np.stack([np.c_[O_,np.full(len(O_),ZB)],np.c_[O_,np.full(len(O_),ZB-.16)],np.c_[I_,np.full(len(I_),ZB-.16)],np.c_[I_,np.full(len(I_),ZB-.10)]],1); patch('mirror frame','metal',G,flip=True); q=OUT[-1]
if q[3][...,2].sum()>0: OUT.pop(); patch('mirror frame','metal',G)
# ---- net bags: outlines traced on the plane z=25.4 as one picture sees them, carried along that picture's rays to where the bag really hangs
BAG={'bag 10a':((29.6,5.,40.),(25.25,26.5),[(-3.5,6.74),(-4.3,6.3),(-5.3,5.72),(-6.2,4.95),(-7.5,4.0),(-9,3.15),(-9.8,2.9),(-10.7,2.62),(-11.6,2.5),(-12.3,2.85),(-12.8,3.8),(-13.0,4.9)],[(-3.5,6.86),(-4.3,7.6),(-5,8.2),(-6,8.7),(-7,8.75),(-8,8.55),(-9,8.2),(-10,7.75),(-11,7.3),(-12,7.0),(-12.6,6.6),(-13,5.1)],(5.9,4.9)),
 'bag 10b':((29.8,4.7,34.7),(25.1,25.45),[(-1.7,17.35),(-2.6,16.6),(-3.9,15.7),(-4.9,14.95),(-5.95,14.77),(-6.7,15.05),(-7.7,15.35),(-8.05,15.8)],[(-1.7,17.45),(-2.6,17.8),(-4.15,18.1),(-5.7,18.4),(-6.95,18.15),(-7.8,17.75),(-8.05,17.3)],(16.9,18.2)),
 'bag 11a':((27.1,4.9,42.3),(25.0,25.35),[(-1.2,28.79),(-2.6,28.68),(-4.15,28.5),(-5.2,28.34),(-5.6,28.2),(-5.8,28.45),(-5.95,28.95)],[(-1.2,28.87),(-1.6,29.25),(-2.35,29.9),(-3.6,30.7),(-4.65,31.28),(-5.2,30.8),(-5.6,30.3),(-5.95,29.1)],(28.75,28.1)),
 'bag 11b':((28.7,5.3,42.2),(25.0,25.5),[(-1.39,39.56),(-2.6,38.9),(-3.5,38.25),(-4.4,37.68),(-5.9,37.5),(-7.35,37.66),(-7.6,37.95)],[(-1.39,39.66),(-2.35,40.0),(-3.65,40.45),(-4.9,40.67),(-6.3,40.7),(-7.1,40.15),(-7.6,38.4)],(40.4,41.4)),
 'bag 12':((61.1,3.4,52.),(24.95,25.4),[(-3.05,63.35),(-3.9,63.05),(-4.7,62.35),(-5.4,61.85),(-6.5,61.6),(-8.,61.65),(-9.5,61.6),(-10.6,61.75),(-11.1,62.0)],[(-3.05,63.45),(-3.9,63.75),(-4.7,64.0),(-5.8,64.2),(-7.2,64.4),(-8.4,64.62),(-9.3,65.0),(-9.85,65.2),(-10.4,64.2),(-11.1,62.4)],(63.4,64.7))}
for N_,(C_,(zt,zb),Lx,Rx,(xc,xs_)) in BAG.items():
    yt,yb=Lx[0][0],min(Lx[-1][0],Rx[-1][0]); s_=np.r_[0,np.linspace(.012,.97,30),.99,1]; yy=yt+(yb-yt)*s_; f=lambda q,y: np.interp(-y,[-a for a,_ in q],[b for _,b in q]); sm=lambda a: np.convolve(np.pad(a,1,mode='edge'),[.2,.6,.2],'valid')
    xl,xr=sm(f(Lx,yy)),sm(f(Rx,yy)); nu=36; th=np.linspace(0,2*np.pi,nu+1); G=np.zeros((nu+1,len(yy),3)); wmx=(xr-xl).max()
    for j,y in enumerate(yy):
        cx,hw=(xl[j]+xr[j])/2,(xr[j]-xl[j])/2; hw=hw*(1 if j<len(yy)-1 else .02); zc=zt+(zb-zt)*np.clip((y-yt)/(yb-yt),0,1); dz=min(hw*.80,.36*wmx)*np.sqrt(np.clip(1-max(0,s_[j]-.9)/.1*.75,0,1)); r_=1+.05*np.sin(3*th+y*1.7)+.03*np.sin(5*th-y*2.3); X_=cx+hw*np.cos(th); Z_=zc+dz*np.sin(th)*r_; Z_=np.maximum(Z_,24.62); k_=(C_[2]-Z_)/(C_[2]-25.4); G[:,j]=np.c_[C_[0]+(X_-C_[0])*k_,C_[1]+(y-C_[1])*k_,Z_]
    patch(N_,'net',G,wrapu=True); n_=OUT[-1][3]; c_=G.reshape(-1,3).mean(0)
    if ((OUT[-1][2].reshape(-1,3)-c_)*n_.reshape(-1,3)).sum()<0: OUT.pop(); patch(N_,'net',G,flip=True,wrapu=True)
    t_=G[:,0].mean(0); tube(N_+' cord','linen',[t_+[0,-.12,0],t_+[(xc-t_[0])*.5,(2.3-t_[1])*.5,-.1],(xc,2.18,24.95),(xc,2.36,24.7),(xc,2.3,24.3)],.042,8); tube(N_+' cord b','linen',[t_+[0,-.1,0],t_+[(xs_-t_[0])*.5,(-.15-t_[1])*.5-.05,-.05],(xs_,-.15,24.95),(xs_,-.1,24.4)],.042,8)
# ---- what stands on the shelves between the windows, the hats on their hooks, the photos
import cards
for n_,c_ in cards.CARD.items(): o_=cards.outline(n_); flatpoly(n_,'papers' if 'photo' in n_ else 'linen',[(x,y,c_['z']) for x,y in o_],(0,0,1))
# ---- small wooden shelf on the left wall behind the curtain
box('wood shelf','wood',-17.3,-15.7,2.0,2.72,44.4,45.1)
# ---- door: leaf with a cut-out, a raised rim round the narrow window, glass set back
zl=63.86; W=(21.22,23.22,-1.98,5.9); R_=(20.55,23.9,-2.72,6.62)
for a,b,c,d in ((14.2,W[0],FL+.1,10.1),(W[1],28.3,FL+.1,10.1),(W[0],W[1],FL+.1,W[2]),(W[0],W[1],W[3],10.1)): quad('door leaf','metal_blue',(a,c,zl),(b,c,zl),(b,d,zl),(a,d,zl),(0,0,-1))
quad('door leaf edge','metal_blue',(28.3,FL+.1,zl),(28.3,FL+.1,ZB),(28.3,10.1,ZB),(28.3,10.1,zl),(1,0,0)); quad('door leaf edge','metal_blue',(14.2,FL+.1,zl),(14.2,FL+.1,ZB),(14.2,10.1,ZB),(14.2,10.1,zl),(-1,0,0))
zr=zl-.10
for a,b,c,d in ((R_[0],W[0],R_[2],R_[3]),(W[1],R_[1],R_[2],R_[3]),(W[0],W[1],R_[2],W[2]),(W[0],W[1],W[3],R_[3])): quad('door rim','metal_blue',(a,c,zr),(b,c,zr),(b,d,zr),(a,d,zr),(0,0,-1))
for p,q,nr in (((R_[0],R_[2]),(R_[0],R_[3]),(-1,0,0)),((R_[1],R_[2]),(R_[1],R_[3]),(1,0,0)),((R_[0],R_[2]),(R_[1],R_[2]),(0,-1,0)),((R_[0],R_[3]),(R_[1],R_[3]),(0,1,0))): quad('door rim','metal_blue',(*p,zr),(*q,zr),(*q,zl),(*p,zl),nr)
zg=ZB-.06
for p,q,nr in (((W[0],W[2]),(W[0],W[3]),(1,0,0)),((W[1],W[2]),(W[1],W[3]),(-1,0,0)),((W[0],W[2]),(W[1],W[2]),(0,1,0)),((W[0],W[3]),(W[1],W[3]),(0,-1,0))): quad('door rim','metal_blue',(*p,zr),(*q,zr),(*q,zg),(*p,zg),nr)
quad('door glass','glass_in',(W[0],W[2],zg),(W[1],W[2],zg),(W[1],W[3],zg),(W[0],W[3],zg),(0,0,-1)); quad('obs glass','glass_in',(42.8,9.,ZB-.06),(32.,9.,ZB-.06),(32.,-4.5,ZB-.06),(42.8,-4.5,ZB-.06),(0,0,-1))
# ---- foot of the post, turned a little; lamps: lit panel deep behind a square grid (drawn by the page)
a=np.radians(14); c,s=np.cos(a),np.sin(a); Q=[(2.3+c*u-s*v,44.05+s*u+c*v) for u,v in ((-.95,-.95),(.95,-.95),(.95,.95),(-.95,.95))]; flatpoly('post foot','metal_blue',[(x,FL+.14,z) for x,z in Q],(0,1,0))
for (xa,za),(xb,zb_) in zip(Q,Q[1:]+Q[:1]): n_=np.array([(xa+xb)/2-2.3,0,(za+zb_)/2-44.05]); quad('post foot','metal_blue',(xa,FL,za),(xb,FL,zb_),(xb,FL+.14,zb_),(xa,FL+.14,za),n_/np.linalg.norm(n_))
for i,x in enumerate((-9.8,14.,37.7,61.4)):
    w=4.9; z0,z1=29.2,46.4; quad('lamp%d light'%i,'lamp',(x-w,CE-.43,z0),(x+w,CE-.43,z0),(x+w,CE-.43,z1),(x-w,CE-.43,z1),(0,-1,0))
    for a,b,c,d in ((x-w-.22,x-w,z0-.22,z1+.22),(x+w,x+w+.22,z0-.22,z1+.22),(x-w,x+w,z0-.22,z0),(x-w,x+w,z1,z1+.22)): box('lamp%d frame'%i,'metal_white',a,b,CE-.46,CE,c,d,'t')
# ---- foil heart on a string, up in the corner by the first window
def heart(c,yaw,W,H,D,nu=56,nv=15):
    t=np.linspace(0,2*np.pi,nu+1); hx=16*np.sin(t)**3/16; hy=(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t))/16+.12; G=[]
    for side in (1,-1):
        r=np.linspace(0,1,nv); q=np.zeros((nu+1,nv,3)); 
        for j,k in enumerate(r): z=D*np.sqrt(max(0,1-k**2.6)); wr=1+.0*k; q[:,j]=np.c_[hx*k*W/2,hy*k*H/2,np.full(nu+1,side*z)+side*.10*np.sin(t*11)*k**3*(1-k)*4]
        ca,sa=np.cos(yaw),np.sin(yaw); q=np.dstack([q[...,0]*ca+q[...,2]*sa,q[...,1],-q[...,0]*sa+q[...,2]*ca])+np.array(c); patch('balloon','foil',q,wrapu=True); e=OUT[-1]; n_=np.array([sa,0,ca])*side
        if (e[3]@n_).sum()<0: OUT.pop(); patch('balloon','foil',q,flip=True,wrapu=True)
    s=np.linspace(0,1,14); tube('balloon string','linen',np.c_[c[0]+.12*np.sin(s*5),c[1]-H*.5-9.*s,c[2]+.1*np.cos(s*4)],.03,6)
heart((-8.93,10.35,7.0),np.radians(58),4.7,4.7,1.15)
# ---- what is pinned to the walls gets its own, sharper piece of the sheet (kept level with the wall)
for n,ax,at,u0,u1,v0,v1,nr in (('art left',0,-17.2,15.9,30.6,-4.3,6.3,(1,0,0)),('art end',0,67.72,56.6,62.9,-2.1,5.6,(-1,0,0)),('art bunk',0,67.72,5.8,20.8,2.2,11.2,(-1,0,0)),('art back',2,64.10,46.3,65.4,-4.2,4.0,(0,0,-1))):
    q=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]; quad(n,'papers',*[((at,v,u) if ax==0 else (u,v,at)) for u,v in q],nr)
# ---- outside the end window: panes, one flat sheet each; the page looks through them
m0=[n for n in PN if n.startswith('ew')]
quad('end pane','glass_out',(67.98,-5.0,32.8),(67.98,-5.0,55.9),(67.98,9.4,55.9),(67.98,9.4,32.8),(-1,0,0))
A_=np.array([38.0,-7.755,39.1]); e1=np.array([3.1,0,-1.9])/3.636; e2=np.array([.525,0,.851]); quad('crossword','paper_white',A_,A_+4.1*e1,A_+4.1*e1+2.3*e2,A_+2.3*e2,(0,1,0)); quad('crossword right','paper_white',A_+2.3*e2,A_+4.1*e1+2.3*e2,A_+4.1*e1+4.75*e2,A_+4.75*e2,(0,1,0))
for i,cx in enumerate((0.,22.93,46.15)):       # the yard through the three windows, and the narrow panes above them in their frames
    quad('yard pane%d'%i,'glass_out',(cx-3.9,-4.6,-.62),(cx+3.9,-4.6,-.62),(cx+3.9,4.7,-.62),(cx-3.9,4.7,-.62),(0,0,1)); zt=.34 if i else .40
    quad('yard top%d'%i,'glass_out',(cx-4.2,6.15,zt),(cx+4.2,6.15,zt),(cx+4.2,8.35,zt),(cx-4.2,8.35,zt),(0,0,1))
    for a,b,c,d in ((cx-4.8,cx-4.2,5.6,8.9),(cx+4.2,cx+4.8,5.6,8.9),(cx-4.2,cx+4.2,5.6,6.15),(cx-4.2,cx+4.2,8.35,8.9)): box('top frame%d'%i,'metal_blue',a,b,c,d,.2,zt+.32,'n')
# the end wall stands 1.45 nearer than first measured (two groups of pictures from different sides agree on it); what hangs on it moves along the lines of sight
def nearer(p): p=p.copy(); p[...,1]=1.8+(p[...,1]-1.8)*.981; p[...,2]=38+(p[...,2]-38)*.981; p[...,0]-=1.45; return p
for k,q in enumerate(OUT):
    if q[0].startswith(('ew','art end','art bunk','end pane','conduit')): OUT[k]=(q[0],q[1],nearer(q[2]),*q[3:])
    elif q[0] in ('wall end','base end'): p=q[2].copy(); op=(np.abs(q[2][...,1]-1.8)<8.2)&(q[2][...,2]>30)&(q[2][...,2]<57.5); p[op]=nearer(q[2][op]); p[~op,0]-=1.45; OUT[k]=(q[0],q[1],p,*q[3:])
names=[]; 
for q in OUT:
    if q[0] not in names: names.append(q[0])
pid=np.concatenate([np.full(len(q[2]),names.index(q[0])) for q in OUT]); mats=sorted({q[1] for q in OUT}); mt=np.concatenate([np.full(len(q[2]),mats.index(q[1])) for q in OUT]); pos=np.concatenate([q[2] for q in OUT]); nor=np.concatenate([q[3] for q in OUT]); uv=np.concatenate([q[4] for q in OUT]); src=np.concatenate([np.full(len(q[2]),len(q)==6) for q in OUT]); piece=np.concatenate([np.full(len(q[2]),i) for i,q in enumerate(OUT)])
np.savez('/tmp/v4/geo.npz',pos=pos.astype(np.float32),nor=nor.astype(np.float32),uv=uv,part=pid,parts=names,mat=mt,mats=mats,old=src,piece=piece); print(len(pos),'triangles',len(names),'parts',mats)
