# Copper hair pulled back into one thick braid. Strips of hair run over the skull to the braid's root; the braid is three strands woven round each other.
import bpy; import numpy as np,json; from mathutils.bvhtree import BVHTree; from mathutils import Vector
z=np.load('body0.npz'); V,F,w,names=z['V'],z['F'],z['w'],z['names'].tolist(); rng=np.random.default_rng(4)
bv=BVHTree.FromPolygons([tuple(v) for v in V.tolist()],[tuple(f) for f in F.tolist()]); C=np.array([0,1.45,-.15])
sc=np.load('shirt.npz'); bs=BVHTree.FromPolygons([tuple(v) for v in sc['V'].tolist()],[tuple(int(i) for i in f if i>=0) for f in sc['F']])
from scipy.ndimage import grey_opening,gaussian_filter
EG=np.linspace(-.95,1.55,126); AG=np.radians(np.arange(-180,181,2)); RT=np.zeros((len(AG),len(EG)))      # the skull as a table: distance from its middle for every direction, ears taken off
for a,th in enumerate(AG):
    for e,el in enumerate(EG):
        d=np.array([np.sin(th)*np.cos(el),np.sin(el),-np.cos(th)*np.cos(el)]); h=bv.ray_cast(Vector(C),Vector(d),3.); RT[a,e]=min(h[3],1.5) if h[0] else 1.
RO=grey_opening(np.concatenate([RT[:-1]]*3),(19,31))[180:361]; m=np.exp(-((np.abs(np.degrees(AG))-92)/17)**8)[:,None]*(EG<.45)[None]; RT=gaussian_filter(RT*(1-m)+RO*m,(.8,1.),mode='nearest')
def skull_te(th,el): a=np.clip((np.degrees(th)+180)/2,0,179.999); e=np.clip((el-EG[0])/(EG[1]-EG[0]),0,len(EG)-1.001); i,j=int(a),int(e); u,v=a-i,e-j; return (RT[i,j]*(1-u)+RT[i+1,j]*u)*(1-v)+(RT[i,j+1]*(1-u)+RT[i+1,j+1]*u)*v
def skull(d): return skull_te(np.arctan2(d[0],-d[2]),np.arcsin(np.clip(d[1],-1,1)))
TH=[0,12,25,38,48,58,68,78,88,94,98,102,107,115,128,145,165,180]; HL=[1.93,1.99,1.98,1.86,1.66,1.54,1.42,1.18,1.42,1.58,1.25,.98,.80,.68,.56,.46,.38,.35]       # height of the hairline round the head, from the middle of the forehead to the nape (over the ear)
hl=lambda th: np.interp(np.degrees(np.abs(th)),TH,HL)
def onskull(th,y):      # the point of the head's surface at this side angle and height
    th=(th+np.pi)%(2*np.pi)-np.pi; a=np.array([np.sin(th),0,-np.cos(th)]); r=np.array([skull_te(th,e) for e in EG]); yy=C[1]+np.sin(EG)*r; k=np.where(yy<=y)[0]; k=k.max() if len(k) else 0; e=EG[k]
    if k<len(EG)-1: e+=(EG[k+1]-EG[k])*np.clip((y-yy[k])/max(yy[k+1]-yy[k],1e-5),0,1)
    d=a*np.cos(e)+np.array([0,np.sin(e),0]); return C+d*skull_te(th,e)
K=onskull(np.pi,1.08); print('root of the braid',K.round(2)); kd=(K-C)/np.linalg.norm(K-C); VV=[];NN=[];TT=[];UV=[];FF=[];BB=[];AO=[]; nv=0        # BB: place along the braid, -1 = on the head
def ribbon(P,N,W,b=None,ao=None,u0=0.,uw=.25,fade=1.):
    global nv
    P=np.asarray(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; S=np.cross(T,N); S/=np.linalg.norm(S,axis=1)[:,None]; n=len(P); W=np.asarray(W)[:,None]; NN_=np.cross(S,T)
    for sgn,u in((-1,u0),(1,u0+uw)): VV.append(P+S*W*sgn*.5); NN.append(NN_*.9+S*sgn*.45); TT.append(T); UV.append(np.c_[np.full(n,u),np.linspace(0,1,n)]); BB.append(np.full(n,-1.) if b is None else b); AO.append(np.ones(n) if ao is None else ao)
    for i in range(n-1): FF.append([nv+i,nv+i+1,nv+n+i+1,nv+n+i])
    nv+=2*n
def lay(p0,lift,n=10,end=None,spread=.16,wig=.0,stop=1.):       # combed back: from its root up over the side or the top of the head to the braid's root
    d0=(p0-C)/np.linalg.norm(p0-C); th0=np.arctan2(d0[0],-d0[2]); sg=1 if th0>=0 else -1; a0=abs(np.degrees(th0)); ph=rng.random()*6.3; k1=kd+np.array([rng.normal(0,.10),rng.normal(0,.09),0]); k1/=np.linalg.norm(k1)
    yw=np.interp(a0,[0,15,30,45,60,75,88],[2.62,2.52,2.34,2.13,1.95,1.82,1.76])+rng.normal(0,.02); w=onskull(sg*np.radians(92),max(yw,min(p0[1],2.6))); w=(w-C)/np.linalg.norm(w-C)*np.array([np.interp(a0,[0,40],[.15,1.]),1,1]); w/=np.linalg.norm(w)
    q=1-np.clip((a0-84)/22,0,1); q*=np.clip((2.52-p0[1])/.25,0,1); m=d0+k1; m/=max(np.linalg.norm(m),.35); c=2*(w*q+m*(1-q))-.5*(d0+k1)*q-.5*(d0+k1)*(1-q); P=[];N=[]
    for t in np.linspace(0,stop,n):
        d=(1-t)**2*d0+2*t*(1-t)*c+t*t*k1; d/=np.linalg.norm(d); th=np.arctan2(d[0],-d[2]); r=skull(d); y=C[1]+d[1]*r; fl=hl(th)+.03+.05*np.sin(ph)**2
        if y<fl and t<.93: p=onskull(th,fl); d=(p-C)/np.linalg.norm(p-C); r=skull(d)
        d=d+np.array([0,wig*np.sin(t*5+ph)*np.sin(np.pi*t),0]); d/=np.linalg.norm(d); P.append(C+d*(skull(d)+lift*min(1,t/.07+.45)+.03*np.sin(np.pi*min(t*1.05,1)))); N.append(d)
    P=np.array(P)
    for _ in range(2): P[1:-1]=P[1:-1]*.5+(P[:-2]+P[2:])*.25
    return P,np.array(N)
# from the hairline, which is nowhere a straight line
edge=lambda th: .035*np.sin(th*7.3+1.)+.028*np.sin(th*17.1+2.)+.018*np.sin(th*41.)
for layer,(cnt,li) in enumerate(((300,.030),(320,.065),(240,.10))):
    for i in range(cnt+[90,110,70][layer]):
        th=(rng.random()*2-1)*np.pi if i<cnt else rng.uniform(-1,1)*1.15; y=hl(th)+edge(th)+rng.random()*(.16 if layer==2 else .10); p=onskull(th,y); P,N=lay(p,li+rng.random()*.035,wig=.02); n=len(P); t=np.linspace(0,1,n); ribbon(P,N,(.13+.08*rng.random())*np.clip(.75+t*3,0,1)*(1-.35*t),ao=np.clip(.85+.15*t,0,1)*(.80+.08*layer),u0=rng.integers(0,3)*.25)
# from the crown and the sides, further up
cnt=0
while cnt<640:
    d=rng.normal(size=3); d/=np.linalg.norm(d); 
    if d[1]<-.35: continue
    th=np.arctan2(d[0],-d[2]); p=C+d*skull(d)
    if p[1]<hl(th)+.03: continue
    if rng.random()<.35 and d[2]>0: continue
    cnt+=1; P,N=lay(p,.07+rng.random()*.05,wig=.02); n=len(P); t=np.linspace(0,1,n); ribbon(P,N,(.12+.08*rng.random())*np.clip(.45+t*4,0,1)*(1-.35*t),ao=np.full(n,.95),u0=rng.integers(0,3)*.25)
# loose single hairs, and short ones along the forehead and temples
for i in range(130): th=(rng.random()*2-1)*np.pi; p=onskull(th,hl(th)+rng.random()*.9); P,N=lay(p,.115+rng.random()*.05,wig=.05,stop=.75+.25*rng.random()); ribbon(P,N,np.full(len(P),.008),u0=.75,uw=.25)
for i in range(620):
    th=rng.choice([-1,1])*np.radians(rng.random()*92); p=onskull(th,hl(th)+edge(th)-.07+.13*rng.random()**.7); P,N=lay(p,.018+rng.random()*.05,wig=.10,stop=.06+.16*rng.random(),n=6); ribbon(P,N,np.linspace(.0095,.004,len(P))*rng.uniform(.7,1.2),u0=.75,uw=.25)
for s in(-1,1):          # a few loose hairs in front of each ear, along the cheek
    for k in range(18):
        th=np.radians(66+rng.normal(0,3.2)); y0=hl(th)+rng.random()*.09; ln=(.25+.85*rng.random()**1.6); a=1.2+.9*rng.random(); q=[]; n_=[]
        for t in np.linspace(0,1,10): p=onskull(s*(th+.10*np.sin(t*3.3+a)*t-.02*t),y0-ln*t); d=(p-C)/np.linalg.norm(p-C); q.append(p+d*(.035+.05*np.sin(np.pi*min(t*1.1,1))+.02*rng.random())); n_.append(d)
        ribbon(np.array(q),np.array(n_),.0085*np.linspace(1,.35,10),u0=.75,uw=.25)
for k in range(7):          # some that have come loose and hang into her face
    sg=rng.choice([-1,1]); th=np.radians(14+rng.random()*36); y0=hl(th)+.03; ln=.35+.75*rng.random(); a=rng.random()*6.3; q=[]; n_=[]; amp=.12+.16*rng.random()
    for t in np.linspace(0,1,12): p=onskull(sg*(th+amp*np.sin(t*2.6+a)*t+.16*t),y0-ln*t); d=(p-C)/np.linalg.norm(p-C); q.append(p+d*(.05+.10*np.sin(np.pi*min(t*1.05,1)))); n_.append(d)
    ribbon(np.array(q),np.array(n_),.0075*np.linspace(1,.4,12),u0=.75,uw=.25)
head_n=nv
# ---- the braid's middle line: from the back of the head down her back, always clear of neck and shirt
ys=np.linspace(K[1],-3.55,60); zb=[]
for y in ys:
    m=0
    for x in(-.25,0,.25):
        for b in(bv,bs):
            h=b.ray_cast(Vector((x,y,6)),Vector((0,0,-1)),12)
            if h[0]: m=max(m,h[0].z)
    zb.append(m)
r0=lambda s: np.interp(s,[0,.08,.3,.8,1],[.27,.33,.34,.26,.19]); s=np.linspace(0,1,60); need=np.array(zb)+r0(s)*.86; need[0]=K[2]+.20; top=int(np.argmax(need)); zc=need.copy(); i=0
while i<top:              # pulled straight from the head over the highest point of her back
    k=i+1+int(np.argmax((need[i+1:top+1]-need[i])/(np.arange(i+1,top+1)-i))); zc[i:k+1]=np.linspace(need[i],need[k],k-i+1); i=k
for i in range(top+1,60): zc[i]=max(need[i],zc[i-1]-.012)        # and from there it hangs
for _ in range(12): zc[1:-1]=np.maximum(zc[1:-1]*.5+(zc[:-2]+zc[2:])*.25,need[1:-1])
mid=np.c_[np.zeros(60),ys,zc]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(mid,axis=0),axis=1))]; tot=L[-1]; print('braid length',round(tot,2)); 
Cx=lambda q: np.stack([np.interp(q*tot,L,mid[:,k]) for k in range(3)],-1)
M,A=112,8; q=np.linspace(0,.90,M); turns=4.9; bt=0
for k in range(3):
    ph=2*np.pi*turns*q+2*np.pi*k/3; rr=r0(np.clip(q,0,1))*np.interp(q,[0,.05],[.6,1]); c=Cx(np.clip(q,0,1)); T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; X=np.tile([1.,0,0],(M,1)); Z=np.cross(X,T); c=c+X*(rr*.62*np.sin(ph))[:,None]+Z*(rr*.40*np.sin(2*ph))[:,None]; t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; s1=np.cross(t,Z*-1); s1/=np.linalg.norm(s1,axis=1)[:,None]; s2=np.cross(s1,t)
    for a in range(A+1):
        g=2*np.pi*a/A; n=s1*np.cos(g)+s2*np.sin(g); w1,w2=rr*.56,rr*.40; VV.append(c+s1*(w1*np.cos(g))[:,None]+s2*(w2*np.sin(g))[:,None]); nn=s1*(np.cos(g)/1.0)+s2*(np.sin(g)*1.35); NN.append(nn/np.linalg.norm(nn,axis=1)[:,None]); TT.append(t); UV.append(np.c_[np.full(M,a/A*2.2+k*.37),q*tot*.42+k*.31]); BB.append(np.clip(q,0,1)); AO.append(np.clip(.52+.62*np.clip(np.sin(ph)*0+ (n*(c-Cx(np.clip(q,0,1)))).sum(1)/rr*1.1+.30,0,1),.35,1))
    for i in range(M-1):
        for a in range(A): FF.append([nv+a*M+i,nv+a*M+i+1,nv+(a+1)*M+i+1,nv+(a+1)*M+i])
    nv+=M*(A+1)
braid_n=nv
# its end: a band and a brush of hair
c=Cx(np.array(.905)); band0=nv
for i in range(5):
    for a in range(13): g=2*np.pi*a/12; e=np.pi*2*i/4; r=.150+.045*np.cos(e); VV.append(np.array([[c[0]+r*np.cos(g),c[1]+.055*np.sin(e),c[2]+r*.9*np.sin(g)]])); NN.append(np.array([[np.cos(g)*np.cos(e),np.sin(e),np.sin(g)*np.cos(e)]])); TT.append(np.array([[-np.sin(g),0,np.cos(g)]])); UV.append(np.zeros((1,2))); BB.append(np.array([.905])); AO.append(np.array([.9]))
for i in range(4):
    for a in range(12): FF.append([nv+i*13+a,nv+i*13+a+1,nv+(i+1)*13+a+1,nv+(i+1)*13+a])
nv+=65; band1=nv
for i in range(64):
    g=rng.random()*6.283; r=np.sqrt(rng.random()); o=np.array([np.cos(g)*r,0,np.sin(g)*r]); ln=.75+.35*rng.random(); t=np.linspace(0,1,7); f=.10+.17*np.sin(np.pi*np.clip(t*.75,0,1))*(1-.35*t); P=c+np.c_[o[0]*f*1.15,-t*ln,o[2]*f]; n_=np.tile([np.cos(g),0,np.sin(g)],(7,1)); ribbon(P,n_,.13*(1-.55*t),b=np.clip(.905+t*ln/tot,0,1.12),ao=np.full(7,.65+.35*r),u0=rng.integers(0,3)*.25)
for i in range(90):       # stray hairs along the braid
    a=rng.random()*.8; g=rng.random()*6.283; t=np.linspace(0,1,6); q_=a+t*(.05+.06*rng.random()); b_=Cx(np.clip(q_,0,1)); rr=r0(a); o=np.array([np.cos(g),.0,abs(np.sin(g))]); P=b_+o*(rr*(.75+.55*np.sin(np.pi*t)))[:,None]; ribbon(P,np.tile(o,(6,1)),np.full(6,.008),b=np.clip(q_,0,1),u0=.75,uw=.25)
VV=np.concatenate(VV);NN=np.concatenate(NN);NN/=np.linalg.norm(NN,axis=1)[:,None]; mat=np.zeros(nv,np.uint8); mat[band0:band1]=1
np.savez('hair.npz',V=VV,N=NN,T=np.concatenate(TT),UV=np.concatenate(UV),F=np.array(FF),b=np.concatenate(BB),ao=np.concatenate(AO),mat=mat,head_n=head_n,braid_n=braid_n,TH=TH,HL=HL,C=C,mid=Cx(np.linspace(0,1,8))); print('hair',nv,'points',len(FF),'faces')
