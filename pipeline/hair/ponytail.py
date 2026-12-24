# A low, loose ponytail with a full wavy tail, grown hair by hair on a plain mannequin.
#   1 the mannequin: a few smooth shapes run together, no face   2 hair combed back over the skull to the tie   3 the tail: locks with their own wave, thick below the tie, thin and ragged at the end
#   4 the tie, a strand of hair wound round   5 what has come loose   6 guide hairs for the movement   7 packed for the page
import json, sys; import numpy as np; from scipy.ndimage import gaussian_filter, map_coordinates; from scipy.spatial import cKDTree; from skimage.measure import marching_cubes
OUT=__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../web/lab/w3d/'); HAIR=OUT+'../../hair/'; rng=np.random.default_rng(21); NP=34; NHEAD,NTAIL=4700,2500
ss=lambda a,b,x: (lambda q:q*q*(3-2*q))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); unit=lambda a: a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
# ---- 1
def ell(p,c,r): q=(p-np.array(c))/np.array(r); k0=np.linalg.norm(q,axis=-1); k1=np.linalg.norm(q/np.array(r),axis=-1); return k0*(k0-1)/np.maximum(k1,1e-6)
def cap(p,a,b,r0,r1): a,b=np.array(a,float),np.array(b,float); h=np.clip(((p-a)@(b-a))/((b-a)@(b-a)),0,1); return np.linalg.norm(p-a-h[...,None]*(b-a),axis=-1)-(r0+(r1-r0)*h)
def mn(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def head(p,ears=True):
    d=ell(p,(0,1.62,-.45),(.84,1.03,.99)); d=mn(d,ell(p,(0,1.02,-.86),(.60,.76,.66)),.30); d=mn(d,ell(p,(0,.62,-1.02),(.40,.36,.42)),.25); d=d
    if ears: q=p.copy(); q[...,0]=np.abs(q[...,0]); d=mn(d,ell(q,(.86,1.20,-.36),(.075,.27,.17)),.07)
    return d
def bust(p,ears=True):      # a short neck between real shoulders: the line of the shoulders lies less than a hand's width below the tie
    q=p.copy(); q[...,0]=np.abs(q[...,0]); d=mn(head(p,ears),cap(p,(0,.75,-.30),(0,-.6,.14),.385,.50),.28); d=mn(d,cap(q,(0,-.36,.29),(1.55,-.92,.31),.36,.46),.42); d=mn(d,ell(p,(0,-1.82,.29),(1.95,1.33,.95)),.50); return np.maximum(d,-2.95-p[...,1])
LO,HI,NG=np.array([-3.4,-3.4,-3.0]),np.array([3.4,3.6,2.6]),np.array([86,88,72]); ST=(HI-LO)/(NG-1); GX=np.stack(np.meshgrid(*[LO[i]+ST[i]*np.arange(NG[i]) for i in range(3)],indexing='ij'),-1); D=bust(GX).astype(np.float32)
sd=lambda p: map_coordinates(D,((p-LO)/ST).T,order=1,mode='nearest')
def grad(p,f=sd): e=.04; return unit(np.stack([f(p+np.eye(3)[k]*e)-f(p-np.eye(3)[k]*e) for k in range(3)],-1))
C=np.array([0,1.60,-.42]); K=np.array([0,.61,0.]); K[2]=np.interp(0,sd(np.c_[np.zeros(80),np.full(80,.61),np.linspace(-.1,1,80)]),np.linspace(-.1,1,80))+.125; print('tie',K.round(3)); AX=unit(np.array([0,-.90,.44]))      # the middle of the skull; where the hair is tied; which way the tail leaves
skin=lambda d: (lambda t: [t:=t-head(C+d*t[:,None],False)*.8 for _ in range(40)][-1])(np.full(len(d),1.0))
TH=[0,14,28,42,54,64,74,84,92,100,108,118,135,155,180]; HL=[1.98,2.03,2.0,1.84,1.66,1.60,1.46,1.42,1.58,1.44,1.02,.90,.68,.46,.33]
def hairline(p): d=p-C; th=np.arctan2(d[:,0],-d[:,2]); return np.interp(np.degrees(np.abs(th)),TH,HL)+.030*np.sin(th*7.3+1.)+.022*np.sin(th*17.1+2.)+.015*np.sin(th*41.)
def roots(n,f=None,soft=.10):
    P=[]
    while sum(map(len,P))<n:
        d=unit(rng.normal(size=(n*5,3))); p=C+d*skin(d)[:,None]; k=(p[:,1]>.22)&~((p[:,1]<.90)&(p[:,2]<-.25))&(rng.random(len(d))<ss(-.04,soft,p[:,1]-hairline(p))); p=p[k]; P.append(p if f is None else p[f(p)])
    return np.concatenate(P)[:n]
def resample(path,end,n=NP,pw=1.):
    m=len(path); L=np.concatenate([np.zeros((m,1)),np.cumsum(np.linalg.norm(np.diff(path,axis=1),axis=-1),1)],1); O=np.empty((m,n,3)); u=np.linspace(0,1,n)**pw
    for i in range(m): l=L[i,:end[i]+1]; O[i]=np.stack([np.interp(u*l[-1],l,path[i,:end[i]+1,a]) for a in range(3)],1)
    return O
def smooth(Q,k,a=.5):
    for _ in range(k): Q[:,1:-1]=Q[:,1:-1]*(1-a)+(Q[:,:-2]+Q[:,2:])*a/2
    return Q
# ---- 2
f0=lambda p: head(p,False); side0=.16
def comb(R,lay,ds=.085,steps=56,loose=0.):
    n=len(R); p=R.copy(); N0=grad(R,f0); front=ss(-.35,-1.15,R[:,2])*ss(1.2,1.9,R[:,1]); s_=np.tanh((R[:,0]-side0)*3.); c0=np.stack([s_*(.28+.20*rng.random(n)),.62*front+.10,.55+.45*front],-1); a=rng.normal(0,.05,n); path=[p.copy()]; end=np.full(n,steps); live=np.ones(n,bool); d=None
    goal=K-AX*.10
    for i in range(1,steps+1):
        s=i*ds; nr=grad(p,f0); w=np.exp(-(s/1.25)**2)[...] if np.ndim(s) else np.exp(-(s/1.25)**2); to=unit(goal-p); ear=ss(.52,.70,np.abs(p[:,0]))*ss(1.74,1.50,p[:,1])*ss(-1.0,-.75,p[:,2])*ss(-.02,-.22,p[:,2]); want=c0*(w*front)[:,None]+to*(1-w*front*.92)[:,None]+np.array([0,1.25,.25])*ear[:,None]; want=unit(want-nr*(want*nr).sum(1,keepdims=True)*.92); d=unit(want+nr*.25) if d is None else unit(d*.55+want*.45); q=p+d*ds
        near=np.linalg.norm(q-goal,axis=1); c=lay*np.minimum(s/.30,1)*(.55+.45*ss(.25,.95,near))+.10*lay/.10*ss(1.1,.55,near)*ss(.18,.5,near)*.55+.012; dist=f0(q); q+=grad(q,f0)*((c-dist)*np.where(dist<c,.75,.28)*ss(.15,.45,near))[:,None]
        stop=live&(near<.17); end[stop]=i; live&=~stop; p=np.where((live|stop)[:,None],q,p); path.append(p.copy())
    return np.array(path).transpose(1,0,2),end
R=roots(NHEAD); h_=np.clip((R[:,1]-.4)/2.2,0,1); lay=.030+.085*h_+.055*rng.random(NHEAD)**1.5; P,e=comb(R,lay); H=smooth(resample(P,e),3)
# the hairs gather into flat bands on their way back
def kmeans(X,k,it=12):
    c=X[rng.choice(len(X),k,replace=False)]
    for _ in range(it): j=cKDTree(c).query(X)[1]; n_=np.bincount(j,minlength=k); s_=np.stack([np.bincount(j,weights=X[:,a],minlength=k) for a in range(X.shape[1])],1); c=np.where(n_[:,None]>0,s_/np.maximum(n_,1)[:,None],c)
    return cKDTree(c).query(X)[1]
u=np.linspace(0,1,NP); mean=lambda Q,i,k: np.stack([np.stack([np.bincount(i,weights=Q[:,j,a],minlength=k) for a in range(3)],1) for j in range(NP)],1)/np.maximum(np.bincount(i,minlength=k),1)[:,None,None]
b1=kmeans(np.c_[H[:,0],H[:,NP//2]*.7],230); b2=kmeans(np.c_[H[:,0],H[:,NP//2]*.7],1300); g1=(ss(.05,.6,u)*.34)[None,:,None]; g2=(ss(.05,.5,u)*.55)[None,:,None]; H=H+(mean(H,b1,230)[b1]-H)*g1; H=H+(mean(H,b2,1300)[b2]-H)*g2
Lh=lambda Q: np.concatenate([np.zeros((len(Q),1)),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=-1),1)],1); S=Lh(H); wb=rng.random((230,2))*6.28; H+=np.stack([.014*np.sin(S*3.1+wb[b1,0:1])+.010*np.sin(S*5.7+wb[b1,1:2]),.012*np.sin(S*3.7+wb[b1,1:2]),0*S],-1)*(np.sin(np.pi*u)[None,:,None]); H+=np.stack([.006*np.sin(S*rng.uniform(4,9,(NHEAD,1))+rng.random((NHEAD,1))*6.28) for _ in range(3)],-1)*np.sin(np.pi*u)[None,:,None]
XA=np.array([1.,0,0]); YA=np.cross(AX,XA); RT=.118
ang=np.arctan2((H[:,-6]-K)@YA,(H[:,-6]-K)@XA); rr=RT*np.sqrt(rng.uniform(.25,1,NHEAD)); endp=K+XA*(np.cos(ang)*rr)[:,None]+YA*(np.sin(ang)*rr)[:,None]; k_=ss(.72,1.,u)[None,:,None]; H+=(endp-H[:,-1])[:,None]*k_; H=smooth(H,1)
# ---- 3
n=NTAIL; NL=52; NW=520; gold=np.arange(NL)*2.39996; lr=np.sqrt((np.arange(NL)+.5)/NL); LC=np.c_[np.cos(gold)*lr,np.sin(gold)*lr]+rng.normal(0,.05,(NL,2)); lock=rng.integers(0,NL,n); NW=NL*6; wis=rng.integers(0,6,n)+lock*6; rib=wis//3; NR=NL*2      # a lock is two thick clumps, a clump three wisps that lie together
ro=rng.normal(0,.155,(NR,2)); wo=rng.normal(0,.050,(NW,2))+ro[np.arange(NW)//3]; ho=rng.normal(0,.060,(n,2))*[1.,.7]; LEN=2.68; llen=np.clip(rng.normal(1.0,.055,NL),.86,1.08)*(1-.13*lr**2); rl=1-.50*rng.random(NR)**1.2; ln=LEN*llen[lock]*rl[rib]*np.clip(rng.normal(1,.045,NW),.8,1.1)[wis]*np.clip(rng.normal(.985,.035,n),.80,1.05)
t=u**1.0; s=ln[:,None]*t[None]      # length along each hair
# the tail's middle: out from the tie, over the nape, then down the back
mid=[K.copy()]; d=AX.copy(); 
for i in range(80): 
    d=unit(d+np.array([0,-1.,0])*np.interp(i*.045,[0,.5,1.4,3.],[.075,.044,.018,.012])); q=mid[-1]+d*.045; r=np.interp(i*.045,[0,.3,1.2,3.],[.08,.17,.30,.32]); gap=float(sd(q[None])[0])-r-.03
    if gap<0: q=q+grad(q[None])[0]*(-gap)*.7
    d=unit(q-mid[-1]); mid.append(q)
mid=np.array(mid); 
for _ in range(60): mid[1:-1]=mid[1:-1]*.5+(mid[:-2]+mid[2:])*.25
ms=np.r_[0,np.cumsum(np.linalg.norm(np.diff(mid,axis=0),axis=1))]; at=lambda x,A: np.stack([np.interp(x,ms,A[:,a]) for a in range(3)],-1); mt=unit(np.gradient(mid,axis=0)); mx=np.tile([1.,0,0],(len(mid),1)); my=np.cross(mt,mx)
xs=np.linspace(-1,5,1200); sm=lambda v: gaussian_filter(np.interp(xs,[0,.11,.28,.46,.70,1.0,1.4,1.80,2.12,2.4,2.6],v),15,mode='nearest')      # one smooth outline, no corner anywhere
RX,RY=sm([.095,.105,.27,.42,.52,.56,.55,.52,.43,.32,.22]),sm([.12,.15,.25,.31,.34,.35,.35,.33,.29,.22,.16]); Rx=np.interp(s,xs,RX); Ry=np.interp(s,xs,RY)
wi=ss(.05,.9,s)[...,None]; ho_=ho[:,None]*(1.15-.95*ss(.45,1.,t))[None,:,None]; sl_=s/LEN; open_=ss(.22,.85,sl_)[...,None]; off=LC[lock][:,None]*(1-.04*wi)+ro[rib][:,None]*(1+.55*open_)+((wo[wis]-ro[rib])[:,None]+ho[:,None])*(1.10-.88*ss(.66,1.,t))[None,:,None]; tw=.55*rng.normal(0,1,NL)[lock][:,None]*ss(.2,2.5,s); off=np.stack([off[...,0]*np.cos(tw)-off[...,1]*np.sin(tw),off[...,0]*np.sin(tw)+off[...,1]*np.cos(tw)],-1); nrm_=np.linalg.norm(off,axis=-1,keepdims=True); off=off/np.maximum(nrm_,1)*np.minimum(nrm_,1.18)
# each lock's own wave: slack at first, tighter towards the ends, turning like a loose corkscrew
tight=(rng.random(NR)<.18); lam=(np.clip(rng.normal(1.32,.15,NL),1.0,1.7)[lock]*(rng.normal(1,.05,NR)*np.where(tight,.80,1.))[rib])*rng.normal(1,.003,n); am=(np.clip(rng.normal(.104,.022,NR),.062,.145)*np.where(tight,.86,1.))[rib]*rng.uniform(.97,1.03,NW)[wis]; ph=(rng.random(NL)*6.28)[lock]+rng.normal(0,.45,NR)[rib]+rng.normal(0,.06,NW)[wis]+rng.normal(0,.035,n); sg=np.where(rng.random(NL)<.5,1,-1)[lock]; fi=ph[:,None]+2*np.pi*s/lam[:,None]*(1+.22*(s/LEN)**2); amp=(am*np.where(fz_:=rng.random(n)<.022,.7,1))[:,None]*ss(.16,.85,s)*(.95+.42*ss(.35,.95,s/LEN)); cx=off[...,0]*Rx+amp*np.cos(fi)*1.05; cy=off[...,1]*Ry+amp*np.sin(fi)*.82*sg[:,None]
fz=fz_; fa=np.where(fz,.034,.0075)[:,None]*ss(.1,.8,s); cx=cx+fa*np.sin(s*rng.uniform(3,8,(n,1))+rng.random((n,1))*6.28)+fz[:,None]*rng.normal(0,.19,(n,1))*ss(.1,1.1,s); cy=cy+fa*np.sin(s*rng.uniform(3,8,(n,1))+rng.random((n,1))*6.28)+fz[:,None]*rng.normal(.03,.12,(n,1))*ss(.2,1.6,s)
T=at(s,mid)+at(s,mx)*cx[...,None]+at(s,my)*cy[...,None]
def clear(Q,m=.02,it=4,first=2):
    for _ in range(it):
        f=Q.reshape(-1,3); d_=sd(f); k=(d_<m)&np.tile(np.arange(Q.shape[1])>=first,len(Q)); f[k]+=grad(f[k])*(m-d_[k])[:,None]; Q=f.reshape(Q.shape); Q[:,2:-1]=Q[:,2:-1]*.8+(Q[:,1:-2]+Q[:,3:])*.1
    return Q
T=clear(T,.035)
# ---- 4
m=150; a0=rng.random(m)*6.28; a_=a0[:,None]+u[None]*rng.uniform(4.2,7.0,(m,1)); lv=rng.uniform(-.030,.030,m)[:,None]+.010*np.sin(a_*1.+a0[:,None]); r_=RT*1.40+.022*np.sqrt(np.maximum(1-(lv/.045)**2,0))+rng.uniform(-.004,.005,(m,1)); TI=K+AX*.055+XA*(np.cos(a_)*r_)[...,None]+YA*(np.sin(a_)*r_)[...,None]+AX*lv[...,None]
# ---- 5
def fly(n):            # short broken hairs that stand off the smooth part
    i=rng.integers(0,NHEAD,n); a=rng.integers(0,NP-12,n); m=rng.integers(5,11,n); q=np.empty((n,NP,3))
    for k in range(n): c=H[i[k],a[k]:a[k]+m[k]+1]; q[k]=np.stack([np.interp(u*m[k],np.arange(m[k]+1),c[:,b]) for b in range(3)],1)
    nr=grad(q.reshape(-1,3),f0).reshape(q.shape); up=(rng.uniform(.015,.10,n)*(1-.55*ss(2.1,2.55,q[:,0,1])))[:,None]*np.sin(np.pi*.80*u)[None]; sw=rng.normal(0,.07,(n,3)); return smooth(q+nr*up[...,None]+sw[:,None]*(u[None]**1.7)[...,None]+np.array([0,-.10,0])*(u**2.6)[None,:,None]*rng.random((n,1,1)),2)
F1=fly(170)
def curl(r,to,ln,am,lam_,out,n):       # wisps let go at the hairline
    k=len(r); nr=grad(r,f0); L=np.linalg.norm(to,axis=1,keepdims=True); q=np.empty((k,NP,3)); g=rng.random(k)*.6+rng.random()*6.28
    for j,x in enumerate(u): q[:,j]=r+to*x**.9*ln[:,None]+nr*(out[:,None]*np.sin(np.pi*min(x*.9+.05,1)))+np.array([0,-.42,0])*(x**2.0*ln[:,None]*L)+unit(np.cross(nr,to))*(am*np.sin(x*ln*L[:,0]*6.28/lam_+g)*x**.7)[:,None]
    return clear(smooth(q,2),.02,2)
def group(cs,per,spread):  c=np.repeat(np.array(cs,float),per,0); return c+rng.normal(0,spread,c.shape),np.repeat(np.arange(len(cs)),per)
def onhead(p): d=unit(p-C); return C+d*skin(d)[:,None]
Q=[]
# over the forehead and temples: small soft pieces, a handful of hairs each
def ringlet(c,to,ln,am,lam_,per,spread,phase):      # one soft curl of a few hairs: leaves the hairline, turns, ends in a hook
    r=onhead(np.repeat(np.array([c],float),per,0)+rng.normal(0,spread,(per,3))); nr=grad(r,f0); to=unit(np.repeat(np.array([to],float),per,0)+rng.normal(0,.05,(per,3))); sd_=unit(np.cross(nr,to)); q=np.empty((per,NP,3)); l=ln*rng.uniform(.86,1.06,per); f=phase+rng.normal(0,.16,per)
    for j,x in enumerate(u): sg_=x*l; a=am*ss(0,.35,x)*(1+.5*x); w_=f+6.283*sg_/lam_*(1+.5*x); q[:,j]=r+to*sg_[:,None]*(1-.18*x)+nr*(.05+a*(1+np.sin(w_)))[:,None]*ss(0,.15,x)+sd_*(a*np.cos(w_))[:,None]+np.array([0,-.42,0])*(x*x*l)[:,None]
    return clear(smooth(q,1),.02,2)
for a in [((-.10,2.04,-1.28),(-.80,.18,.02),.50,.030,.95,5,.018,.4),((.30,2.04,-1.22),(.85,.02,.06),.62,.034,1.0,5,.018,2.),((-.44,1.93,-1.12),(-.45,-.62,.04),.62,.036,.85,4,.016,1.1),((.60,1.86,-1.0),(.22,-.85,.0),.55,.032,.80,4,.014,3.2),((-.81,1.50,-.66),(-.03,-1.,-.06),.85,.036,.80,5,.014,.2),((.81,1.50,-.66),(.03,-1.,-.06),.66,.034,.75,4,.014,2.4),((-.34,.42,.34),(-.05,-1.,.10),.50,.028,.8,4,.03,.7),((.38,.42,.32),(.08,-1.,.10),.62,.030,.9,5,.03,1.9)]: Q.append(ringlet(*a))
# baby hairs: fine curls let go all along the hairline, most of them in front of and behind the ears and at the nape
for sd0 in (-1,1):
    for th0 in (18,34,50,64,73,79,106,118,133,150,167):
        for _ in range(1):
            th=np.radians(th0+rng.normal(0,4)); y=np.interp(np.degrees(th),TH,HL)+rng.uniform(-.03,.06); c=(sd0*np.sin(th)*.86,y,C[2]-np.cos(th)*.95); front=th0<50; to=(sd0*(.45 if front else .12)+rng.normal(0,.2),(-.35 if front else -1.)+rng.normal(0,.15),(.25 if front else (.25 if th0<100 else -.05))+rng.normal(0,.25)); Q.append(ringlet(c,to,rng.uniform(.22,.52)*(1.35 if 60<th0<85 else 1),rng.uniform(.022,.042),rng.uniform(.55,.95),int(rng.integers(1,4)),.009,rng.random()*6.28))
b=roots(170,lambda p:(p[:,1]-hairline(p)<.06)); nn=grad(b,f0); to=unit(K-b); to=unit(to-nn*(to*nn).sum(1,keepdims=True)+rng.normal(0,.28,(len(b),3))); Q.append(curl(b,to*rng.uniform(.05,.13,(len(b),1)),np.ones(len(b)),np.full(len(b),.018),np.full(len(b),.11),rng.uniform(.01,.05,len(b)),0)); LOOSE=np.concatenate(Q); LOOSE=LOOSE[~((LOOSE[...,1].min(1)<.80)&(LOOSE[...,2].min(1)<-.30))]       # nothing may creep along the jaw
# loops that sag out of the tie at the nape
i=rng.integers(0,NHEAD,90); q=H[i].copy(); nr=grad(q.reshape(-1,3),f0).reshape(q.shape); q+=nr*(rng.uniform(.01,.035,90)[:,None]*np.sin(np.pi*u)[None]**2)[...,None]; LOOP=smooth(q,2)
# ---- all together. kind 0 combed, 1 tail, 2 flyaway, 3 tie
H,LOOP,F1=[smooth(clear(q,.034,10,2),2,.35) for q in (H,LOOP,F1)]; X=np.concatenate([H,F1,LOOSE,LOOP,TI,T]); nh=len(X)-len(T); N=len(X); kind=np.r_[np.zeros(NHEAD),np.full(len(F1),2),np.full(len(LOOSE),2),np.zeros(len(LOOP)),np.full(len(TI),3),np.where(fz,2,1)].astype(int); lk=np.r_[b1,rng.integers(0,230,len(F1)+len(LOOSE)+len(LOOP)+len(TI)),230+lock]; wp=np.r_[b2,rng.integers(0,1300,nh-NHEAD),1300+wis]
vs=.09; allp=X.reshape(-1,3); g0=allp.min(0)-.3; dim=((allp.max(0)+.3-g0)/vs).astype(int)+1; sl=np.linalg.norm(np.gradient(X,axis=1),axis=-1); den=np.zeros(dim,np.float32); np.add.at(den,tuple(((allp-g0)/vs).astype(int).T),sl.ravel()); den=gaussian_filter(den,.9); dn=den/np.percentile(den[den>den.max()*.02],60); ac=np.zeros(N*NP); w0=0
for dv,w_ in [((0,1,0),1.4),((1,.3,0),.8),((-1,.3,0),.8),((0,.3,-1),.8),((0,.3,1),1.),((.7,.7,-.7),.7),((-.7,.7,-.7),.7),((.7,.4,.7),.8),((-.7,.4,.7),.8),((0,-.6,.8),.5)]:
    v=unit(np.array(dv,float)); o=0
    for k in range(1,9): q=allp+v*(k*vs*1.4); o=o+map_coordinates(dn,((q-g0)/vs).T,order=1,mode='constant')+6*(sd(q)<0)
    ac+=w_*np.exp(-o*.30); w0+=w_
ao=(ac/w0).reshape(N,NP); ao=np.clip(ao/np.percentile(ao,97),0,1); print('hairs',N,'open to the light: %.2f middle, %.2f deep'%(np.median(ao),np.percentile(ao,5)))
# ---- 6: guide 0 is stiff and goes with the head; the others carry the tail, one through the middle of every few locks
MG=16; tg=np.linspace(0,1,MG); GT=[]
for a in range(NL):
    x=LEN*llen[a]*1.05*tg; w_=.55*0; ox,oy=LC[a]*.98; GT.append(at(x,mid)+at(x,mx)*(ox*np.interp(x,xs,RX))[:,None]+at(x,my)*(oy*np.interp(x,xs,RY))[:,None])
GT=clear(np.array(GT),.085,3); G=np.concatenate([[np.stack([0*tg,1.6+tg,0*tg],-1)],GT]).astype(np.float32); glen=np.linalg.norm(np.diff(G,axis=1),axis=-1).sum(1)
other=cKDTree(LC).query(LC,k=2)[1][:,1]; gi=np.zeros((N,2),int); w=np.ones(N); span=np.zeros((N,2)); gi[nh:,0]=lock+1; gi[nh:,1]=other[lock]+1; w[nh:]=.86; span[nh:]=np.minimum(ln[:,None]/glen[gi[nh:]],1)
# ---- 7
order=rng.permutation(N); lo,hi=allp.min(0)-.02,allp.max(0)+.02; X,ao,kind,lk,wp,gi,w,span=X[order],ao[order],kind[order],lk[order],wp[order],gi[order],w[order],span[order]; Tn=unit(np.gradient(X,axis=1)); oc=Tn/np.abs(Tn).sum(-1,keepdims=True); e=oc[...,:2].copy(); neg=oc[...,2]<0; e[neg]=(1-np.abs(oc[...,[1,0]][neg]))*np.where(oc[...,:2][neg]>=0,1,-1)
A=np.zeros((N,NP,4),'<u2'); A[...,:3]=np.round((X-lo)/(hi-lo)*65535); A[...,3]=np.round(ao*65535); Bx=np.round(e*127).astype('i1'); tab=np.random.default_rng(3).random(20000); I=np.zeros(N,np.dtype([('g','<u2',2),('s','<f4',2),('w','<f4'),('l','<f4'),('c','u1',4)])); I['g']=gi; I['s']=span; I['w']=w; I['l']=Lh(X)[:,-1]; I['c'][:,0]=tab[lk]*255; I['c'][:,1]=tab[wp+5000]*255; I['c'][:,2]=rng.integers(0,255,N); I['c'][:,3]=kind
pad=lambda b: b+b'\0'*(-len(b)%4); Dq=np.clip(np.round(D*200),-32768,32767).astype('<i2'); parts=[pad(x.tobytes()) for x in (A,Bx,I,G.astype('<f4'),Dq)]; open(HAIR+'hair.bin','wb').write(b''.join(parts)); offs=np.cumsum([0]+[len(b) for b in parts]).tolist()
r=.045; ax=[np.arange(LO[i]+.4,HI[i]-.2,r) for i in range(3)]; vol=bust(np.stack(np.meshgrid(*ax,indexing='ij'),-1)); V,Fc,_,_=marching_cubes(vol,0,spacing=(r,)*3); V=V+np.array([a[0] for a in ax]); Nn=unit(np.stack([bust(V+np.eye(3)[k]*.01)-bust(V-np.eye(3)[k]*.01) for k in range(3)],-1)); a,b,c=[V[Fc[:,k]] for k in range(3)]; fl=((np.cross(b-a,c-a))*Nn[Fc[:,0]]).sum(1)<0; Fc[fl]=Fc[fl][:,::-1]; HS=ss(-.10,.12,V[:,1]-hairline(V))*(V[:,1]>.36)*(f0(V)<.03)*(np.abs(head(V)-f0(V))<.02)
open(OUT+'stand.bin','wb').write(V.astype('<f4').tobytes()+Nn.astype('<f4').tobytes()+HS.astype('<f4').tobytes()+Fc.astype('<u4').tobytes())
json.dump(dict(hairs=N,points=NP,pace=1,off=offs,lo=lo.round(5).tolist(),hi=hi.round(5).tolist(),guides=len(G),joints=MG,grid=dict(lo=LO.tolist(),hi=HI.tolist(),n=NG.tolist(),k=1/200),middle=C.tolist(),tie=K.tolist(),stand=dict(verts=len(V),index=int(Fc.size))),open(HAIR+'hair.json','w'),separators=(',',':')); print('hair.bin %.2f MB, stand %.2f MB'%(offs[-1]/1e6,(len(V)*28+Fc.size*4)/1e6))
