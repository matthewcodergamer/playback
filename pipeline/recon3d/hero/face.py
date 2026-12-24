# Her visible skin as a finer mesh, eyes, lashes, brows, and the painted skin of the head
import bpy; import numpy as np,json,cv2,time; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.ndimage import gaussian_filter
from rig import reduce,IX,BN,J
z=np.load('body0.npz'); V,F,w=z['V'].copy(),z['F'],reduce(z['w'],z['names'].tolist()); ha=np.load('hair.npz'); TH,HL=ha['TH'],ha['HL']; HC=ha['C']; rng=np.random.default_rng(7)
# lips closed
m=np.exp(-((V[:,1]-.648)/.034)**4)*(np.abs(V[:,0])<.285)*(V[:,2]<-1.42); V[:,1]+=(.648-V[:,1])*m*.86; m=np.exp(-((V[:,1]-.70)/.05)**2-(V[:,0]/.2)**4)*(V[:,2]<-1.4); V[:,2]-=.012*m
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; me=bpy.data.meshes.new('b'); me.from_pydata([tuple(v) for v in V.tolist()],[],[tuple(f) for f in F.tolist()]); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o)
for i,b in enumerate(BN):
    k=np.where(w[:,i]>.001)[0]
    if len(k): g=o.vertex_groups.new(name=b); [g.add([int(a)],float(w[a,i]),'REPLACE') for a in k]
m=o.modifiers.new('s','SUBSURF'); m.levels=1; bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='s'); me=o.data
X=np.array([v.co for v in me.vertices]); Q=np.array([tuple(p.vertices) for p in me.polygons]); W=np.zeros((len(X),len(BN)),np.float32); gn=[IX[g.name] for g in o.vertex_groups]
for i,v in enumerate(me.vertices):
    for g in v.groups: W[i,gn[g.group]]=g.weight
W/=np.maximum(W.sum(1,keepdims=True),1e-6); N=np.array([v.normal for v in me.vertices])
sh=np.load('shirt.npz'); bs=BVHTree.FromPolygons([tuple(v) for v in sh['V'].tolist()],[tuple(int(i) for i in f if i>=0) for f in sh['F']])
sel=lambda *n: sum(W[:,IX[a]] for a in n); arm=sel('armL','armR','foreL','foreR','handL','handR'); headw=sel('head','neck','lidL','lidR'); keep=np.zeros(len(X),bool); used=np.zeros(len(X),bool); used[Q.ravel()]=True
keep|=(X[:,1]>-2.35)&(np.abs(X[:,0])<1.55)&(arm<.35); keep|=headw>.5
cov=np.zeros(len(X),bool)
for i in np.where(keep&(headw<.6)&(X[:,1]<-.3))[0]:
    h=bs.ray_cast(Vector(X[i]-N[i]*.1),Vector(N[i]),.95); cov[i]=h[0] is not None
X=np.where(cov[:,None],X-N*.055,X)
fk=keep[Q].all(1); Q=Q[fk]; vi=np.unique(Q); rm=np.full(len(X),-1); rm[vi]=np.arange(len(vi)); X,W,N,Q=X[vi],W[vi],N[vi],rm[Q]; print('skin',len(X),'points',len(Q),'faces')
# arms and hands keep the coarser mesh; they start hidden inside the sleeves
kb=np.zeros(len(V),bool)
for s in 'LR': a,b=J['arm'+s],J['fore'+s]; L=np.linalg.norm(b-a); t=(V-a)@(b-a)/L/L; kb|=(sum(w[:,IX[q+s]] for q in('arm','fore','hand'))>.5)&(t>.42)
n0_=len(X); fa=F[kb[F].all(1)]; va=np.unique(fa); rm=np.full(len(V),-1); rm[va]=np.arange(len(va))+n0_; me2=bpy.data.meshes.new('n'); me2.from_pydata([tuple(v) for v in V.tolist()],[],[tuple(f) for f in F.tolist()]); NV=np.array([v.normal for v in me2.vertices]); narm=len(va)
ZC=-.45
def uv(p): th=np.arctan2(p[...,0],-(p[...,2]-ZC)); a=np.degrees(np.abs(th)); u=np.where(a<75,.37*a/75,.37+.13*(a-75)/105); y=np.interp(p[...,1],[-1.2,.2,2.1,2.75],[0,.10,.93,1.]); return np.stack([.5+np.sign(th)*u,y],-1),th
S=1024; bv=BVHTree.FromPolygons([tuple(v) for v in X.tolist()],[tuple(f) for f in Q.tolist()])
uu=(np.arange(S)+.5)/S-.5; a=np.where(np.abs(uu)<.37,np.abs(uu)/.37*75,75+(np.abs(uu)-.37)/.13*105)*np.sign(uu); th=np.radians(a); yy=np.interp((np.arange(S)[::-1]+.5)/S,[0,.10,.93,1.],[-1.2,.2,2.1,2.75]); P=np.zeros((S,S,3),np.float32); t0=time.time()
for c in range(S):
    d=np.array([np.sin(th[c]),0,-np.cos(th[c])]); D=Vector(-d); o_=np.array([0,0,ZC])+d*2.2; last=None
    for r in range(S):
        h=bv.ray_cast(Vector((o_[0],yy[r],o_[2])),D,2.2); last=h[0] if h[0] else (Vector((0,yy[r],ZC)) if last is None else Vector((last.x,yy[r],last.z))); P[r,c]=last
print('looked up in %.0f s'%(time.time()-t0)); x,y,zz=P[...,0],P[...,1],P[...,2]
def noise(p,f,seed=0):
    q=p*f+seed*17.3; i=np.floor(q).astype(np.int64); g=q-i; g=g*g*(3-2*g); h=lambda a,b,c: ((np.sin((i[...,0]+a)*127.1+(i[...,1]+b)*311.7+(i[...,2]+c)*74.7)*43758.5453)%1)
    l=lambda a,b,t: a+(b-a)*t; return l(l(l(h(0,0,0),h(1,0,0),g[...,0]),l(h(0,1,0),h(1,1,0),g[...,0]),g[...,1]),l(l(h(0,0,1),h(1,0,1),g[...,0]),l(h(0,1,1),h(1,1,1),g[...,0]),g[...,1]),g[...,2])
fb=lambda p,f,n=4,s=0: sum(noise(p,f*2**k,s+k)/2**k for k in range(n))/sum(1/2**k for k in range(n)); ss=lambda a,b,v: (lambda q:q*q*(3-2*q))(np.clip((v-a)/(b-a),0,1)); G=lambda cx,cy,sx,sy: np.exp(-((np.abs(x)-cx)/sx)**2-((y-cy)/sy)**2); front=ss(-.9,-1.25,zz)
C=np.ones((S,S,3),np.float32)*np.array([203,154,128],np.float32)/255; mot=fb(P,2.2)-.5; C*=1+.16*mot[...,None]*np.array([.6,1.,1.2]); C*=1+.09*(fb(P,9,3,5)-.5)[...,None]*np.array([.5,1.1,1.3])
def tint(m,rgb): global C; C=C*(1-m[...,None])+C*np.array(rgb,np.float32)*m[...,None]
tint(np.clip(G(.46,1.02,.20,.18)*front*.42+G(0,1.0,.13,.10)*front*.42+G(0,.40,.14,.08)*front*.35,0,1),(1.03,.82,.80)); tint(ss(.84,.93,np.abs(x))*ss(.7,.9,y)*(1-ss(1.55,1.7,y))*.7,(1.02,.76,.74)); tint(G(.32,1.27,.15,.045)*front*.55,(.88,.82,.90)); tint(G(.33,1.45,.17,.05)*front*.45,(.90,.80,.79)); tint(ss(.62,.05,y)*ss(-.1,-.9,zz)*.12,(.92,.88,.86)); tint(G(0,1.72,.4,.25)*front*.2,(1.05,1.05,1.0))
# lips
ax=np.abs(x)/.268; up=.648+np.where(ax<.26,.082+.018*(1-np.cos(ax/.26*np.pi))/2,.100*np.clip(1-(ax-.26)/.74,0,1)**.62); lo=.648-.142*np.clip(1-ax**2.3,0,1)**.8; lip=ss(.012,-.008,np.maximum(y-up,lo-y))*(ax<1.)*front; ln=.5+.5*np.sin(x*190+6*fb(P,14)); C=C*(1-lip[...,None])+lip[...,None]*np.array([170,92,84],np.float32)/255*(1+.10*(ln-.5)[...,None]+.12*(fb(P,12)-.5)[...,None])*(1-.45*np.exp(-((y-.648)/.012)**2))[...,None]
C*=(1-.12*np.exp(-((y-.492)/.02)**2-(x/.13)**2)*front)[...,None]
# around the eyes: a wet pink edge, a dark line where the lashes grow
for s in(-1,1): 
    d=np.sqrt((x-s*.3225)**2+(y-1.365)**2+(zz+1.305)**2); rim=np.exp(-((d-.158)/.010)**2)*front; C=C*(1-.6*rim[...,None])+.6*rim[...,None]*np.array([176,104,96],np.float32)/255
    ex=(x*s-.3225)/.135; e_u=1.408-.058*ex**2+.012*ex; line=np.exp(-((y-e_u-.012)/.010)**2)*(np.abs(ex)<1.12)*front; C*=(1-.62*line)[...,None]; e_l=1.312+.05*ex**2; line=np.exp(-((y-e_l+.010)/.008)**2)*(np.abs(ex)<1.)*front; C*=(1-.28*line)[...,None]; crease=np.exp(-((y-1.462+.045*ex**2)/.007)**2)*(np.abs(ex)<1.)*front; C*=(1-.25*crease)[...,None]
fr=np.zeros((S,S),np.float32); px=lambda p: ((lambda q:(q[0]*S,(1-q[1])*S))(uv(np.array(p))[0]))
for i in range(1500):            # freckles: thick over nose and cheeks, few elsewhere
    a_=rng.normal(0,.36) if i<1050 else rng.uniform(-1,1)*1.1; b_=rng.normal(1.12,.13) if i<1050 else rng.uniform(.3,2.0); u,v=px((np.sin(a_)*1.,b_,ZC-np.cos(a_)*1.)); r=rng.uniform(.8,2.7)*(1 if i<1050 else .8); t=np.zeros_like(fr); x0,y0=int(u),int(v)
    if 6<x0<S-6 and 6<y0<S-6: g=np.mgrid[-6:7,-6:7]; k=np.exp(-((g[1]-(u-x0))**2/(r*.9)**2+(g[0]-(v-y0))**2/(r*1.15)**2)); q=fr[y0-6:y0+7,x0-6:x0+7]; q[:]=np.maximum(q,k*rng.uniform(.18,.62))
fr*=(1-lip)*(1-np.clip(G(.32,1.365,.14,.05),0,1)); C*=1-fr[...,None]*np.array([.30,.46,.55]); C*=1+.055*(noise(P,95)-.5)[...,None]+.05*(noise(P,52,3)-.5)[...,None]
# a soft shade where the brows grow
u_=(np.abs(x)-.115)/.455; bm=np.exp(-((y-np.interp(u_,[0,.35,.68,1],[1.548,1.600,1.632,1.572])-.012)/np.maximum(np.interp(u_,[0,.25,.7,1],[.040,.046,.034,.016]),.01))**2)*ss(-.10,.12,u_)*ss(1.10,.85,u_)*front; tint(bm*.62,(.62,.50,.42))
# the scalp: the colour of the hair, thinning out over the hairline
hy=np.interp(np.degrees(np.abs(np.arctan2(P[...,0]-HC[0],-(P[...,2]-HC[2])))),TH,HL); edge=y-hy+.11*(noise(P*np.array([1,.18,1]),64)-.5)+.05*(noise(P,22,9)-.5); sm=ss(-.05,.10,edge)*.94; C=C*(1-sm[...,None])+sm[...,None]*np.array([122,70,44],np.float32)/255*(1+.22*(noise(P*np.array([1,.3,1]),60)-.5))[...,None]
cv2.imwrite('skin.png',(np.clip(C,0,1)[...,::-1]*255+.5).astype(np.uint8))
from PIL import Image; Image.fromarray((np.clip(C,0,1)*255+.5).astype(np.uint8)).save('skin.webp',quality=88,method=5)
ishead=(W[:,[IX[a] for a in('head','neck','lidL','lidR')]].sum(1)>.5)|((X[:,1]>-1.15)&(np.abs(X[:,0])<1.1)&(W[:,[IX[a] for a in('armL','armR')]].sum(1)<.3)); UVs,tv=uv(X)
# behind the ear the picture shows the ear: those points take the hair's colour from further back
for i in np.where(ishead&(X[:,1]>.5)&(X[:,1]<2.0)&(np.abs(X[:,0])>.45))[0]:
    d=X[i]-HC; L_=np.linalg.norm(d); d=d/L_; t_=np.degrees(np.abs(np.arctan2(d[0],-d[2])))
    if 92<t_<135 and X[i,1]>np.interp(t_,TH,HL)+.02:
        h=bv.ray_cast(Vector(HC),Vector(d),4.)
        if h[0] is not None and h[3]>L_-.03: UVs[i,0]=.5+np.sign(d[0])*.455
# points on the seam at the back are doubled
Fh=ishead[Q].all(1); wrap=Fh&(np.ptp(tv[Q],axis=1)>np.pi); extra={}; Q=Q.copy(); X_=list(X); W_=list(W); N_=list(N); U_=list(UVs); H_=list(ishead)
for f in np.where(wrap)[0]:
    for k in range(4):
        i=Q[f,k]
        if tv[i]<0:
            if i not in extra: extra[i]=len(X_); X_.append(X[i]); W_.append(W[i]); N_.append(N[i]); U_.append(UVs[i]+[1,0]); H_.append(True)
            Q[f,k]=extra[i]
o_=len(X_); X_+=list(V[va]); W_+=list(w[va]/np.maximum(w[va].sum(1,keepdims=True),1e-6)); N_+=list(NV[va]); U_+=[[0,0]]*len(va); Q=np.concatenate([Q,rm[fa]-n0_+o_]); Fh=np.r_[Fh,np.zeros(len(fa),bool)]; print('all skin',len(X_),len(Q))
np.savez('skin.npz',V=np.array(X_),W=np.array(W_),N=np.array(N_),UV=np.array(U_),head=Fh,F=Q)
# ---- eyes
EV=[];EF=[];EN=[];EW=[];n0=0
for s,b in((-1,'eyeL'),(1,'eyeR')):
    c=np.array([s*.3225,1.365,-1.305]); A,B=36,26
    for i in range(B+1):
        e=np.pi*(i/B)**1.25*.62
        for a_ in range(A+1): g=2*np.pi*a_/A; d=np.array([np.sin(e)*np.cos(g),np.sin(e)*np.sin(g),-np.cos(e)]); r=.1585+.0165*np.clip(1-(e/.50)**2,0,1)**1.0; EV.append(c+d*r); EN.append(d)
    for i in range(B):
        for a_ in range(A): q=n0+i*(A+1)+a_; EF.append([q,q+1,q+A+2,q+A+1])
    q=np.zeros((  (A+1)*(B+1),len(BN)),np.float32); q[:,IX[b]]=1; EW.append(q); n0+=(A+1)*(B+1)
np.savez('eyes.npz',V=np.array(EV),N=np.array(EN),F=np.array(EF),W=np.concatenate(EW))
# ---- lashes and brows: every hair on its own
RV=[];RF=[];RN=[];RW=[];nr=0
def hair(p,wd,bone,nrm):
    global nr; p=np.array(p); n=len(p); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; sd=np.cross(t,nrm); sd/=np.maximum(np.linalg.norm(sd,axis=1),1e-6)[:,None]; q=(wd*np.linspace(1,.12,n))[:,None]
    RV.extend([p-sd*q/2,p+sd*q/2]); RN.extend([np.tile(nrm,(n,1))]*2); RF.extend([[nr+i,nr+i+1,nr+n+i+1,nr+n+i] for i in range(n-1)]); a=np.zeros((2*n,len(BN)),np.float32); a[:,IX[bone]]=1; RW.append(a); nr+=2*n
hv=BVHTree.FromPolygons([tuple(v) for v in V.tolist()],[tuple(f) for f in F.tolist()])
for s,L in((-1,'L'),(1,'R')):
    c=np.array([s*.3225,1.365,-1.305])
    for k in range(74):
        ex=rng.uniform(-.98,1.06); top=1.406-.050*ex**2+.010*ex; q=np.array([s*(.3225+ex*.131),top+.004,0]); h=np.sqrt(max(.166**2-(q[0]-c[0])**2-(q[1]-c[1])**2,1e-5)); q[2]=c[2]-h-.004; ln=rng.uniform(.055,.095)*(.75+.35*max(ex,0)); out=np.array([s*ex*.75,.10,-1.]); out/=np.linalg.norm(out); t=np.linspace(0,1,5)[:,None]; pts=q+out*ln*t*(1-.25*t)+np.array([s*ex*.25,1.,0])*ln*(t**2*.85-.12*t); hair(pts,.0085,'lid'+L,np.array([0,.7,-.7]))
    for k in range(40):
        ex=rng.uniform(-.8,1.0); q=np.array([s*(.3225+ex*.128),1.312+.046*ex**2-.002,0]); h=np.sqrt(max(.166**2-(q[0]-c[0])**2-(q[1]-c[1])**2,1e-5)); q[2]=c[2]-h-.003; ln=rng.uniform(.025,.045); t=np.linspace(0,1,4)[:,None]; pts=q+np.array([s*ex*.6,-.45,-.9])*ln*t+np.array([0,-.5,0])*ln*t**2; hair(pts,.006,'head',np.array([0,-.5,-.8]))
    for k in range(330):        # brows
        u_=rng.random()**.9; bx=.115+.455*u_; by=np.interp(u_,[0,.35,.68,1],[1.548,1.600,1.632,1.572]); th_=np.interp(u_,[0,.25,.7,1],[.046,.052,.036,.012]); q=np.array([s*bx,by+rng.uniform(-.5,.5)*th_*1.15,-3.]); ang=np.interp(u_,[0,.2,.6,1],[1.05,.60,.18,-.30])+rng.normal(0,.10); ln=rng.uniform(.045,.085); pts=[]
        for t in np.linspace(0,1,4): p=q+np.array([s*np.cos(ang)*ln*t,np.sin(ang)*ln*t*(1-.35*t),0]); h=hv.ray_cast(Vector(p),Vector((0,0,1)),6); pts.append(np.array(h[0])+np.array(h[1])*(.002+.004*np.sin(np.pi*min(t+.2,1)))); nn=np.array(h[1])
        hair(pts,.0044*rng.uniform(.7,1.2),'head',nn)
np.savez('lash.npz',V=np.concatenate(RV),N=np.concatenate(RN),F=np.array(RF),W=np.concatenate(RW)); print('lashes and brows',nr)
