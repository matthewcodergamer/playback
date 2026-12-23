# the part of her below the cut-out: shirt, sleeves, trousers, hands and shoes as one soft body, sized to her measured back and lit like her
import sys,numpy as np,json; from skimage.measure import marching_cubes; from scipy.ndimage import map_coordinates,gaussian_filter
S=np.load('/tmp/g/her/shirt.npy'); CX,CZ=-.97,5.2; h=.095
lo=np.array([-4.6,-16.45,2.6]); hi=np.array([2.7,-.9,7.3]); n=np.ceil((hi-lo)/h).astype(int); ax=[lo[i]+np.arange(n[i])*h for i in range(3)]; X,Y,Z=np.meshgrid(*ax,indexing='ij'); X=X.astype(np.float32);Y=Y.astype(np.float32);Z=Z.astype(np.float32); rng=np.random.default_rng(2)
R3=gaussian_filter(rng.standard_normal((40,40,40)),1.2,mode='wrap'); R3/=np.abs(R3).max(); ns=lambda x,y,z,f: map_coordinates(R3,np.array([(x*f)%40,(y*f)%40,(z*f)%40]),order=1,mode='wrap')
def smin(a,b,k): t=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-t)+a*t-k*t*(1-t)
def cone(a,b,ra,rb,sx=1.,sz=1.):       # tapered limb, may be flattened
    a,b=np.array(a,float),np.array(b,float); d=b-a; px,py,pz=(X-a[0])/sx,Y-a[1],(Z-a[2])/sz; d=d/np.array([sx,1,sz]); t=np.clip((px*d[0]+py*d[1]+pz*d[2])/(d@d),0,1); r=ra+(rb-ra)*t; return np.sqrt((px-t*d[0])**2+(py-t*d[1])**2+(pz-t*d[2])**2)-r
def tab(y,T): T=np.array(T)[::-1]; return [np.interp(y,T[:,0],T[:,i]) for i in range(1,T.shape[1])]
def column(T,p=2.4):  # torso-like: centre x, centre z, half width, half depth by height
    cx,cz,rx,rz=tab(Y,T); q=(np.abs((X-cx)/rx)**p+np.abs((Z-cz)/rz)**p)**(1/p); return (q-1)*np.minimum(rx,rz)
fold=lambda a,f,k: a*np.sin(np.arctan2(Z-CZ,X-CX)*f+Y*k)
# shirt
torso=column([(-.9,-.70,5.45,1.05,.95),(-1.3,-.80,5.42,1.55,1.25),(-1.8,-.90,5.34,1.80,1.42),(-2.6,-.94,5.27,1.86,1.48),(-4.0,-.96,5.22,1.78,1.44),(-5.4,-.97,5.2,1.80,1.40),(-6.8,-.97,5.2,1.92,1.46),(-7.7,-.97,5.2,2.0,1.50)])
az_=np.arctan2((Z-CZ)*1.3,X-CX); dn=np.clip((-Y-2.6)/4.5,0,1)
# hanging cloth: long soft folds that deepen towards the hem, a few creases across the small of the back
torso+=-.085*dn*np.sin(az_*6+Y*.35+2.2*ns(X,Y*.5,Z,.45))-.05*dn*np.sin(az_*11-Y*.6+3*ns(X,Y*.4,Z,.7))-.05*np.exp(-((Y+5.1)/.9)**2)*np.sin(Y*5.2+X*1.4+2*ns(X,Y,Z,.6))-.05*ns(X,Y,Z,.9)
torso=np.maximum(torso,-(Y+7.62+.10*np.sin(X*1.7)+.06*np.sin(Z*2.1))); shirt=torso
AR=[]
for sx in (-1,1):
    s0=(-.88+sx*1.65,-1.62,5.30); el=(CX+sx*1.93,-4.75,5.34); wr=(CX+sx*1.88,-7.5,4.70); up=cone(s0,el,.60,.58,1.,1.12)-.03*ns(X,Y,Z,1.4)-.04*np.sin(Y*3.1+X*2+2*ns(X,Y,Z,.7))*np.clip((-Y-2.4),0,1); sl=np.maximum(up,-(Y+4.35+.12*np.sin(Z*2+sx))); shirt=smin(shirt,sl,.28)
    a=smin(cone(s0,el,.47,.43),cone(el,wr,.43,.30),.1)-.022*np.sin(Y*4.4+ns(X,Y,Z,.8)*3)-.01*ns(X,Y,Z,2.); a=np.maximum(np.maximum(a,-(Y+7.45)),Y+4.15); 
    p=(wr[0]-sx*.02,-8.05,4.62); hd=smin(cone((wr[0],-7.3,4.8),p,.22,.30,.75,1.25),cone(p,(p[0]-sx*.05,-8.45,4.55),.30,.27,.62,1.3),.1)
    for i,(dz,L) in enumerate(((-.27,.72),(-.09,.82),(.10,.80),(.27,.66))): hd=smin(hd,cone((p[0]-sx*.03,-8.45,4.55+dz),(p[0]-sx*.14,-8.5-L,4.50+dz*.9),.105,.075),.06)
    hd=smin(hd,cone((p[0]-sx*.1,-7.85,4.35),(p[0]-sx*.2,-8.65,4.12),.12,.085),.08); AR.append((a,hd))
under=np.minimum(AR[0][0],AR[1][0]); hands=np.minimum(AR[0][1],AR[1][1])
# trousers and shoes
hip=column([(-6.4,CX,5.2,1.68,1.2),(-7.4,CX,5.2,1.80,1.32),(-8.2,CX,5.2,1.78,1.3),(-8.9,CX,5.2,1.6,1.1)]); hip=np.maximum(np.maximum(hip,Y+6.5),-(Y+8.6)); tr=hip; sh=np.full_like(X,9.)
for sx in (-1,1):
    a_=(CX+sx*.84,-7.9,5.2); k_=(CX+sx*.88,-11.4,5.05); f_=(CX+sx*.92,-15.55,5.25); lg=smin(cone(a_,k_,.98,.74,1.,1.08),cone(k_,f_,.74,.66,1.,1.12),.35); fd=.045*np.sin(Y*4.6+2.5*ns(X,Y,Z,.6))*np.clip((-Y-13)/2,0,1)+.03*np.sin(Y*3.3+X*2)*np.exp(-((Y+11.4)/1.)**2)+.05*ns(X,Y*.5,Z,1.1); tr=smin(tr,np.maximum(lg-fd,-(Y+15.72)),.22)
    c=(CX+sx*.95,-15.98,4.55); s_=cone((c[0],-16.0,5.55),(c[0]+sx*.10,-16.02,3.75),.46,.52,1.,1.); s_=np.maximum(s_,-(Y+16.36)); s_=np.maximum(s_,(Y+15.25-.42*np.clip((4.3-Z)/1.2,0,1)*-1)); sh=np.minimum(sh,s_)
parts=[('shirt',shirt,(.50,.115,.06)),('under',under,(.52,.50,.49)),('hands',hands,(.20,.10,.06)),('trousers',tr,(.46,.11,.055)),('shoes',sh,(.42,.41,.38))]; allf=np.minimum.reduce([p[1] for p in parts])
# light: how her recorded shirt changes colour round her back
lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); q=S[(S[:,1]<-2.0)]; nx=(q[:,0]-CX)/2.57**2; nz=(q[:,2]-CZ)/1.25**2; l=np.hypot(nx,nz); nx/=l; nz/=l; A=np.c_[np.ones(len(q)),nx,np.maximum(nx,0)**2,np.maximum(-nz,0)]; W=np.linalg.lstsq(A,lin(q[:,4:7]),rcond=None)[0]; print('light round her back\n',W.round(3)); mid=lin(q[:,4:7]).mean(0); print('mean shirt',q[:,4:7].mean(0).round(3))
V=[];N=[];C=[];I=[]; b=0
for nm,f,alb in parts:
    v,t,_,_=marching_cubes(np.pad(f,1,constant_values=1.),0.); v=(v-1)*h+lo; g=[(v[:,i]-lo[i])/h for i in range(3)]; G=np.stack([map_coordinates(np.gradient(f,axis=i),g,order=1,mode='nearest') for i in range(3)],1); no=G/np.maximum(np.linalg.norm(G,axis=1),1e-6)[:,None]
    ao=np.ones(len(v))
    for d in (.15,.35,.7,1.2): p=v+no*d; ao-=np.clip(d-map_coordinates(allf,[(p[:,i]-lo[i])/h for i in range(3)],order=1,mode='nearest'),0,d)/d*.17
    ao*=np.clip(1-.5*np.clip((-v[:,1]-14.5)/1.9,0,1),0,1)
    A=np.c_[np.ones(len(v)),no[:,0],np.maximum(no[:,0],0)**2,np.maximum(-no[:,2],0)]; L=np.maximum(A@W,mid*.25)/np.array([.50,.115,.06])
    # below the sill the window light no longer reaches her directly: cooler and darker
    y=v[:,1]; low=np.clip((-y-3.2)/5,0,1)[:,None]; room=np.array([.20,.21,.22])*(.55+.45*np.clip(.5+.5*no[:,2:3],0,1))*np.clip(1-(-y[:,None]-6)/22,.55,1); L=L*(1-low*.55)+room*low*.62; c=np.array(alb)*L*ao[:,None]*(1.02-.46*low if nm in('shirt','trousers') else np.array([.52,.45,.42]) if nm=='under' else .7)*(1+.10*ns(v[:,0],v[:,1],v[:,2],3.)[:,None]); 
    if nm=='trousers' or nm=='shirt':
        seam=np.exp(-((v[:,0]-CX)/.035)**2)*(v[:,2]>CZ)*(nm=='trousers')*.35; c*=(1-seam)[:,None]
    c=np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055); V.append(v);N.append(no);C.append(c);I.append(t+b); b+=len(v); print(nm,len(v),len(t))
V=np.concatenate(V);N=np.concatenate(N);C=np.concatenate(C);I=np.concatenate(I); kind=np.concatenate([np.full(len(marching_cubes(np.pad(p[1],1,constant_values=1.),0.)[0]),i) for i,p in enumerate(parts)]); ins=1-.09*np.clip((V[:,1]+3.2)/1.2,0,1)[:,None]; V=np.where(True,np.c_[-.93+(V[:,:1]+.93)*ins,V[:,1:2],5.27+(V[:,2:]-5.27)*ins],V); keep=(V[I][:,:,1].max(1)<-1.93); I=I[keep]; u=np.unique(I); mp=np.full(len(V),-1); mp[u]=np.arange(len(u)); np.savez('/tmp/g/her/body.npz',v=V[u],n=N[u],c=C[u],k=kind[u],i=mp[I]); print('verts',len(u),'tris',len(I))
