# her body below the collar: shirt, sleeves, white undershirt, hands, trousers and shoes. Widths and depths by height come from the outlines of all recorded
# angles (outline2.py), the lower half from the full-length shots in the corridor. A plain clothed body; the print, seams and cloth are laid on from the recording.
import sys,numpy as np,json; from skimage.measure import marching_cubes; from scipy.ndimage import map_coordinates,gaussian_filter
PSI=np.radians(16); AX=np.array([-.93,0,5.24]); c_,s_=np.cos(PSI),np.sin(PSI); h=float(sys.argv[1]) if len(sys.argv)>1 else .085
lo=np.array([-3.0,-16.45,-2.9]); hi=np.array([3.0,-.45,2.4]); n=np.ceil((hi-lo)/h).astype(int); ax=[lo[i]+np.arange(n[i])*h for i in range(3)]; X,Y,Z=[a.astype(np.float32) for a in np.meshgrid(*ax,indexing='ij')]
rng=np.random.default_rng(2); R3=gaussian_filter(rng.standard_normal((40,40,40)),1.2,mode='wrap'); R3/=np.abs(R3).max(); ns=lambda x,y,z,f: map_coordinates(R3,np.array([(x*f)%40,(y*f)%40,(z*f)%40]),order=1,mode='wrap').astype(np.float32)
def smin(a,b,k): t=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-t)+a*t-k*t*(1-t)
def cone(a,b,ra,rb,sx=1.,sz=1.):
    a,b=np.array(a,float),np.array(b,float); d=b-a; px,py,pz=(X-a[0])/sx,Y-a[1],(Z-a[2])/sz; d=d/np.array([sx,1,sz]); t=np.clip((px*d[0]+py*d[1]+pz*d[2])/(d@d),0,1); r=ra+(rb-ra)*t; return np.sqrt((px-t*d[0])**2+(py-t*d[1])**2+(pz-t*d[2])**2)-r
from scipy.interpolate import PchipInterpolator
def column(T,p=2.3):
    T=np.array(T)[::-1]; f=[PchipInterpolator(T[:,0],T[:,i],extrapolate=True)(np.clip(ax[1],T[0,0],T[-1,0])).astype(np.float32)[None,:,None] for i in range(1,5)]; cx,cz,rx,rz=f; q=(np.abs((X-cx)/rx)**p+np.abs((Z-cz)/rz)**p)**(1/p); return (q-1)*np.minimum(rx,rz)
A_=np.arctan2(X,Z)                                        # 0 = middle of her back
# ---- shirt
#            y     cx    cz    half width, half depth
torso=column([(-.74,.12,.72,.62,.44),(-.86,.12,.68,.96,.58),(-1.02,.10,.62,1.24,.66),(-1.24,.08,.50,1.46,.74),(-1.6,.04,.32,1.62,1.0),(-1.9,0,.17,1.66,1.24),(-2.5,0,.06,1.62,1.42),(-3.2,0,.04,1.60,1.43),(-4.1,0,.03,1.60,1.37),(-5.0,0,.08,1.70,1.35),(-5.8,0,.14,1.86,1.42),(-6.6,0,.22,2.00,1.53),(-7.4,0,.23,2.02,1.53)])
dn=np.clip((-Y-2.4)/4.5,0,1); wst=np.exp(-((Y+5.0)/1.1)**2)
fold=-.050*dn*np.sin(A_*5+Y*.30+2.4*ns(X,Y*.45,Z,.45))-.035*dn*np.sin(A_*9-Y*.5+3*ns(X,Y*.4,Z,.7))      # long hanging folds, deeper towards the hem
fold+=-.022*wst*np.sin(Y*3.4+A_*4.2+3.0*ns(X,Y,Z,.5))-.020*np.exp(-((Y+6.4)/.7)**2)*np.sin(Y*4.0-A_*3.4+3*ns(X,Y,Z,.6))-.03*ns(X,Y,Z,1.1)   # cloth gathering at the waist
torso=torso+fold*np.clip((-Y-1.6)/1.2,0,1); torso=np.maximum(torso,Y+.70+.5*np.clip(.3-Z,0,1)); torso=np.maximum(torso,-(Y+7.20+.07*np.sin(A_*2+.6)+.05*np.sin(A_*5))); shirt=torso; AR=[]; HN=[]; SL=np.full_like(X,9.)
J=dict(sh=[1.38,-1.66,.34],el=[1.76,-5.05,.24],wr=[2.08,-7.78,-.52],hip=[.86,-7.9,.0],kn=[.92,-11.6,-.10],an=[.98,-15.5,.10])
for sx in (-1,1):
    P=lambda k: np.array(J[k])*[sx,1,1]
    s0,el,wr=P('sh'),P('el'),P('wr'); e2=s0+(el-s0)*.735; sl=cone(s0,e2,.55,.625,1.,1.12); sl=sl-.035*np.sin(Y*3.0+X*sx*3+2.2*ns(X,Y,Z,.7))*np.clip((-Y-2.0)/1.2,0,1)-.025*ns(X,Y,Z,1.6); axd=(el-s0)/np.linalg.norm(el-s0); cut=((X-e2[0])*axd[0]+(Y-e2[1])*axd[1]+(Z-e2[2])*axd[2]); sl=np.maximum(sl,cut); SL=np.minimum(SL,sl); shirt=smin(shirt,sl,.10)
    a=smin(cone(s0,el,.48,.46),cone(el,wr,.455,.315),.12); crease=.018*np.sin(Y*5.5+X*2+ns(X,Y,Z,.8)*3)*np.exp(-((Y+5.05)/.8)**2)+.010*np.sin(Y*7+ns(X,Y,Z,1.)*3); a=a-crease; a=np.maximum(np.maximum(a,-(Y+7.80)),Y+3.80); AR.append(a)
    p=wr+np.array([-sx*.02,-.62,-.12]); hd=smin(cone(wr+np.array([0,.15,.03]),p,.215,.29,.72,1.22),cone(p,p+np.array([-sx*.05,-.40,-.06]),.29,.26,.62,1.3),.1); q=p+np.array([-sx*.04,-.42,-.07])
    for dz,L in ((-.27,.66),(-.09,.78),(.10,.76),(.27,.60)): 
        m1=q+np.array([-sx*.04,-L*.55,dz-.03]); hd=smin(hd,cone(q+np.array([0,0,dz]),m1,.105,.092),.06); hd=smin(hd,cone(m1,m1+np.array([-sx*.10,-L*.42,-.10]),.092,.066),.04)
    hd=smin(hd,cone(p+np.array([-sx*.08,.12,-.22]),p+np.array([-sx*.18,-.62,-.52]),.12,.08),.08); HN.append(hd)
neck=np.maximum(np.maximum(np.sqrt(((X-.10)/.60)**2+((Z-.62)/.50)**2)*.55-.55+.012*np.sin(np.arctan2(X-.1,Z-.62)*46),Y+.60-.10*Z),-(Y+1.0)); under=np.minimum(np.minimum(*AR),neck); hands=np.minimum(*HN)
# ---- trousers and shoes: loose cotton that breaks over the shoe
hip=column([(-6.0,0,.16,1.78,1.30),(-7.2,0,.20,1.90,1.42),(-8.0,0,.19,1.90,1.42),(-8.8,0,.13,1.84,1.30),(-9.6,0,.08,1.62,1.05),(-10.2,0,.05,1.2,.7)]); hip=np.maximum(np.maximum(hip,Y+6.2),-(Y+9.7+.0*X)); tr=hip; sh=np.full_like(X,9.)
for sx in (-1,1):
    P=lambda k: np.array(J[k])*[sx,1,1]; a_,k_,f_=P('hip')+[0,0,.10],P('kn'),P('an'); lg=smin(cone(a_,k_,1.06,.80,1.,1.12),cone(k_,f_,.83,.74,1.,1.10),.4); at=np.arctan2(X-a_[0],Z-.1)
    fd=.055*np.sin(Y*4.4+2.8*ns(X,Y,Z,.6)+at)*np.clip((-Y-13.2)/1.6,0,1)+.035*np.sin(Y*3.1+at*2)*np.exp(-((Y+11.6)/1.1)**2)+.030*np.sin(at*4+Y*.4+2*ns(X,Y*.4,Z,.5))+.05*ns(X,Y*.5,Z,1.1); lg=np.maximum(lg-fd,-(Y+15.86+.05*np.sin(at*3))); tr=smin(tr,lg,.34)
    c=(sx*1.02,-15.98,-.62); s1=cone((c[0],-16.0,.42),(c[0]+sx*.12,-16.02,-1.42),.46,.52); s1=np.maximum(s1,-(Y+16.36)); s1=np.maximum(s1,Y+15.25+.42*np.clip((-.9-Z)/1.2,0,1)); sh=np.minimum(sh,s1)
parts=[('shirt',shirt),('under',under),('hands',hands),('trousers',tr),('shoes',sh)]; allf=np.minimum.reduce([p[1] for p in parts])
# window light: how the recorded shirt changes colour round her back (as a light, without the colour of the cloth)
S=np.load('/tmp/g/her/shirt.npy'); lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); q=S[S[:,1]<-2.0]; nx=(q[:,0]-AX[0])/2.2**2; nz=(q[:,2]-AX[2])/1.5**2; l=np.hypot(nx,nz); nx/=l; nz/=l; M=np.c_[np.ones(len(q)),nx,np.maximum(nx,0)**2,np.maximum(-nz,0)]; W=np.linalg.lstsq(M,lin(q[:,4:7]),rcond=None)[0]; mid=lin(q[:,4:7]).mean(0); ALB=np.array([.50,.115,.06])
V=[];N=[];Lw=[];AO=[];I=[];KD=[];WT=[];b=0
for kd,(nm,f) in enumerate(parts):
    v,t,_,_=marching_cubes(np.pad(f,1,constant_values=1.),0.); v=(v-1)*h+lo; g=[(v[:,i]-lo[i])/h for i in range(3)]; fs=gaussian_filter(f,.6); G=np.stack([map_coordinates(np.gradient(fs,axis=i),g,order=1,mode='nearest') for i in range(3)],1); no=G/np.maximum(np.linalg.norm(G,axis=1),1e-6)[:,None]; ao=np.ones(len(v))
    for d in (.15,.35,.7,1.2): p=v+no*d; ao-=np.clip(d-map_coordinates(allf,[(p[:,i]-lo[i])/h for i in range(3)],order=1,mode='nearest'),0,d)/d*.17
    ao=ao.clip(.12,1)
    if nm=='hands': ao*=.92
    wt=np.ones(len(v))
    if nm=='shirt': g_=lambda f_: map_coordinates(f_,g,order=1,mode='nearest'); wt=np.clip(.5+(g_(torso)-g_(SL))/.36,0,1)*np.clip((-v[:,1]-1.15)/1.3,0,1); wt=wt*wt*(3-2*wt)
    y_=v[:,1]; S_=lambda a,b: (lambda q:q*q*(3-2*q))(np.clip((y_-a)/(b-a),0,1)); v=v.copy(); v[:,0]*=1+.06*S_(-1.0,-1.9)*(1-S_(-7.4,-9.4) if nm in('trousers','shoes') else 1)      # as wide as she measures in 49 recorded pictures (pipeline/recon3d/v3/fitroom.py)
    w=np.c_[v[:,0]*c_+v[:,2]*s_,v[:,1],-v[:,0]*s_+v[:,2]*c_]+AX; nw=np.c_[no[:,0]*c_+no[:,2]*s_,no[:,1],-no[:,0]*s_+no[:,2]*c_]      # as she stands at the window
    Mx=np.c_[np.ones(len(v)),nw[:,0],np.maximum(nw[:,0],0)**2,np.maximum(-nw[:,2],0)]; L=np.maximum(Mx@W,mid*.25)/ALB; y=v[:,1]; low=np.clip((-y-3.2)/5,0,1)[:,None]; room=np.array([.20,.21,.22])*(.55+.45*np.clip(.5+.5*nw[:,2:3],0,1))*np.clip(1-(-y[:,None]-6)/22,.55,1); L=(L*(1-low*.55)+room*low*.62)*(1.02-.30*low)*np.clip(1-.4*np.clip((-y-14.5)/1.9,0,1),0,1)[:,None]
    V.append(w);N.append(nw);Lw.append(L);AO.append(ao);WT.append(wt);I.append(t+b);KD.append(np.full(len(v),kd));b+=len(v); print(nm,len(v),len(t))
V,N,Lw,AO,I,KD,WT=[np.concatenate(x) for x in (V,N,Lw,AO,I,KD,WT)]; print('light',Lw.min(),Lw.max()); np.savez('/tmp/g/her/body.npz',v=V,n=N,l=Lw,ao=AO,k=KD,i=I,w=WT); json.dump(dict(psi=16,axis=AX.tolist(),joints=J),open('/tmp/g/her/rig.json','w')); print('verts',len(V),'tris',len(I))
