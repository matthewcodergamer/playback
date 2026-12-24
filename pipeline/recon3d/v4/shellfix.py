# shellfix.py: walls, floor and ceiling made whole: real blocks and real concrete go on where furniture or people hid them, broad light is the measured one
import numpy as np,cv2
def noise(h,w,s,seed): r=np.random.default_rng(seed); a=r.random((int(h/s)+4,int(w/s)+4)).astype(np.float32); return cv2.resize(a,(int(a.shape[1]*s),int(a.shape[0]*s)),interpolation=cv2.INTER_CUBIC)[:h,:w]
def fbm(h,w,s,seed,n=4): return sum(noise(h,w,s/2**i,seed+i)*.5**i for i in range(n))/sum(.5**i for i in range(n))
def grid(n,s,h,w):   # wall coordinates of every pixel
    u=(np.arange(w)+.5)/s['S']+s['u'][0]; v=s['v'][1]-(np.arange(h)+.5)/s['S'] if s['ax']!=1 else (np.arange(h)+.5)/s['S']+s['v'][0]; return np.meshgrid(u.astype(np.float32),v.astype(np.float32))
def box(U,V,b,soft=.4): return np.clip((U-b[0])/soft,0,1)*np.clip((b[1]-U)/soft,0,1)*np.clip((V-b[2])/soft,0,1)*np.clip((b[3]-V)/soft,0,1)
def inside(U,V,*B):
    m=np.zeros(U.shape,bool)
    for b in B: m|=(U>b[0])&(U<b[1])&(V>b[2])&(V<b[3])
    return m
def fillfrom(im,ok,scales):   # carry the colour on into the gaps, finest first
    out=im*ok[...,None].astype(np.float32); k=ok.astype(np.float32); res=out.copy(); have=(k>.5); H,W=k.shape
    for s in scales:
        f=max(1,int(s/3)); a=cv2.resize(out,(max(1,W//f),max(1,H//f)),interpolation=cv2.INTER_AREA); b=cv2.resize(k,(max(1,W//f),max(1,H//f)),interpolation=cv2.INTER_AREA); a=cv2.GaussianBlur(a,(0,0),s/f); b=cv2.GaussianBlur(b,(0,0),s/f); r=cv2.resize(a/np.maximum(b,1e-5)[...,None],(W,H),interpolation=cv2.INTER_LINEAR); q=cv2.resize(b,(W,H),interpolation=cv2.INTER_LINEAR); e=(~have)&(q>.08); res[e]=r[e]; have|=e
    res[~have]=np.median(im[ok>0],0); return res
def blur(a,s):   # wide blurs at a smaller size
    f=max(1,int(s/4))
    if f==1: return cv2.GaussianBlur(a,(0,0),s)
    H,W=a.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(W//f,H//f),interpolation=cv2.INTER_AREA),(0,0),s/f),(W,H),interpolation=cv2.INTER_LINEAR)
def mortar(U,V,y0,p,u0,q):   # joints of the block wall: a thin dark groove with a lighter lower lip
    row=np.floor((V-y0)/p); fy=((V-y0)/p)%1*p; off=(row%2)*q/2; fx=((U-u0-off)/q)%1*q; g=lambda d,w: np.exp(-(d/w)**2); hy=np.minimum(fy,p-fy); hx=np.minimum(fx,q-fx); return 1-.13*g(hy,.045)-.13*g(hx,.045)+.05*g(p-fy-.10,.05)+.04*g(fx-.09,.05),row*97+np.floor((U-u0-off)/q)
GOOD={'back':([(3.9,13.,-14.4,9.8),(29.4,67.8,-14.4,9.8),(-10.4,1.2,-4.6,8.5)],[(1.,10.6,-14.6,3.6)]),'end':([(24.5,64.3,-14.4,12.)],[(28.2,38,-14.6,-8.),(31.7,55.7,-5.9,10.)]),'left':([(30.6,42.6,-6.6,8.)],[]),'win':([],[])}
GRID={'back':(1.09,2.227,0.9,4.5),'end':(1.09,2.227,41.2,4.5),'left':(1.09,2.227,2.,4.5),'win':(1.09,2.227,1.5,4.5)}
HID={'back':[(1.0,10.4,-15,3.3),(-10.7,-5.8,-15,-4.4),(-17.4,-16.4,-15,-2.4),(-8.6,-5.8,-15,-4.4),(-16.6,-8.4,-15,-13.2),(-17.4,-6,6.6,9),(12.8,29.6,-15,10.4),(30.7,44.,-5.9,10.),(-10.2,-6.2,-.5,4.7)],
 'end':[(0,26.5,-15,2.6),(0,21.6,2,9.6),(28.2,38,-15,-8.),(31.4,55.7,-5.9,10.),(55.9,62.8,-2.3,5.8)],
 'left':[(0,16,-15,1.2),(0,5,8.5,15),(15.6,31.4,-15,-4.3),(18.4,30.,-4.4,4.9),(31,38,-15,-6.8),(41.5,64.4,-15,15),(35.5,64.4,4.6,15)],
 'win':[(-17.4,4.6,-15,-2),(4.5,67.9,-15,-9.),(4.5,18.,-4.6,3.2),(27.8,41.6,-4.6,3.2),(51.2,67.9,-9,3.2),(17.8,28.4,-5.4,9.7),(40.6,51.6,-5.4,9.7),(-5.,5.4,-5.4,9.7)]}
def lum(c): return c@np.array([.3,.55,.15],np.float32)
def wall(c,low,U,V,s,n):
    S=s['S']; g=np.zeros(U.shape,np.float32)
    for b in GOOD[n][0]: g=np.maximum(g,box(U,V,b,1.))
    for b in GOOD[n][1]: g=np.minimum(g,1-box(U,V,b,.5))
    ok=(~inside(U,V,*HID[n]))&(cv2.erode(S_['ok'].astype(np.uint8),np.ones((9,9)))>0)
    if n=='win': ok&=(low.max(-1)<.5)
    base=fillfrom(low,cv2.erode(ok.astype(np.uint8),np.ones((5,5))),(S*.6,S*1.5,S*4,S*10,S*25)); base=np.where(ok[...,None],low,base); m=np.clip(blur((~ok).astype(np.float32),S*.4)*1.8,0,1)[...,None]; base=base*(1-m)+blur(base,S*.6)*m
    if n=='left':      # the corner behind the partition was hardly filmed: it is lit like the back wall beside it
        b=np.load('/tmp/v4/f_back.npz'); bl=b['low'].astype(np.float32)/170; q=dict(ax=2,u=(-17.35,67.85),v=(-14.65,14.6),S=30); Ub,Vb=grid('back',q,*bl.shape[:2]); kb=(~inside(Ub,Vb,*HID['back'],(-17.4,-8.3,-5.4,-2.3),(-17.4,-12.,-13.4,-9.)))&(cv2.erode(b['ok'].astype(np.uint8),np.ones((9,9)))>0); bb=blur(fillfrom(bl,kb.astype(np.uint8),(30,90,300)),25); xx=((64.2-U)*30).astype(np.float32); yy=((14.6-V)*30).astype(np.float32); T_=np.clip((U-10)/30,0,1)[...,None]; tp=(np.array([.185,.135,.115],np.float32)*(1-T_)+np.array([.36,.355,.36],np.float32)*T_)*(1.-.74*np.clip((V-5.)/8.,0,1)**1.2)[...,None]; kt=(np.clip((V-4.1)/1.6,0,1)*np.clip((U-12)/6,0,1))[...,None]; base=base*(1-kt)+tp*kt; ok=ok&(kt[...,0]<.05); al=cv2.remap(bb,xx.clip(0,900),yy.clip(0,bl.shape[0]-1),cv2.INTER_LINEAR)*.92; k=np.clip((U-46)/9,0,1)[...,None]; base=base*(1-k)+al*k
    d=np.where(ok[...,None],c/np.maximum(low,.012),1); blk,idn=mortar(U,V,*GRID[n]); tint=1+.055*((np.sin(idn*12.9898)*43758.5453)%1-.5); fake=blk*tint*(1+.10*(fbm(*U.shape,S*1.4,7)-.5)+.07*(fbm(*U.shape,S*.22,17,2)-.5)); g=(g*ok)[...,None]; out=base*(d*g+fake[...,None]*(1-g)); return windows(out,U,V,n)
def windows(out,U,V,n):   # what mirrors and glass see of the windows; from the room the real frames and panes stand in front of it
    if n not in('end','win'): return out
    I=cv2.imread('/tmp/v4/view.png')[...,::-1].astype(np.float32)/255; fr=np.array([.27,.35,.48],np.float32)
    def put(b,uv,frame=.9):
        nonlocal out
        k=inside(U,V,(b[0]-frame,b[1]+frame,b[2]-frame,b[3]+frame)); out[k]=fr; k=inside(U,V,b); x,y=uv(U[k],V[k]); r=(len(x)+999)//1000; mx=np.zeros(r*1000,np.float32); my=mx.copy(); mx[:len(x)]=x; my[:len(y)]=y; out[k]=cv2.remap(I,mx.reshape(r,1000),my.reshape(r,1000),cv2.INTER_LINEAR).reshape(-1,3)[:len(x)]
    if n=='end':
        for b in ((33.1,43.1,-4.5,4.85),(45.2,54.5,-4.5,4.85),(33.1,43.1,6.2,8.55),(45.2,54.5,6.2,8.55)): put(b,lambda z,y: ((38+(z-44)*4.6+240)*4.,(90-(y*4.4))*4.),.6)
    else:
        for i,cx in enumerate((0.,22.93,46.15)):
            for b in ((cx-3.75,cx+3.75,-4.42,4.5),(cx-4.2,cx+4.2,6.15,8.35)): put(b,lambda x,y: (((-55,0,-40)[i]+(x-cx)*4.2+130)*7.4,1030+(75-(y*4.4+2))*7.4),.7)
    return out
FHID=[(-17.4,3.6,-1,17.5),(-17.4,-10.9,-1,44),(3.,19.5,-1,19.4),(26.8,43.5,-1,19.2),(50.6,68,-1,19.),(17.5,27.5,-1,14.2),(43,51,-1,13.5),(5.4,11.4,20.6,25.4),(16.2,19.2,20.2,25),(36.8,41.8,20,24.9),(52.8,58,20,24.9),(-17.4,-11.6,40,64.3),(-10.8,-5.6,55.5,64.3),(1.2,3.4,42.6,64.2),(12.4,16.6,24.6,30.2),(-12,3,17,24.2),(28.2,33.2,33.6,39),(28.2,33.2,49.9,54),(44.2,49,49.3,53.4),(34.6,41,40.4,47.2),(37.,66.6,33.5,48.4),(65.6,68,-1,64.3),(-17.4,68,62.4,64.3),(3.8,8.4,49,64),(27.,30.4,22.4,25.4),(50,52.6,21.8,24.6),(63.6,68,20,25)]
def floor(c,low,U,V,s,n):
    S=s['S']; ok=(~inside(U,V,*FHID))&(lum(low)<.62)&(cv2.erode(S_['ok'].astype(np.uint8),np.ones((9,9)))>0); base=fillfrom(low,cv2.erode(ok.astype(np.uint8),np.ones((7,7))),(S*.8,S*2,S*5,S*12,S*30)); base=np.where(ok[...,None],low,base); m=np.clip(blur((~ok).astype(np.float32),S*.5)*1.6,0,1)[...,None]; base=base*(1-m)+blur(base,S*1.6)*m
    # a clean stretch of the real concrete, laid out again wherever the floor was hidden or only seen at a slant
    x0,x1,z0,z1=13.4,27.4,35.6,49.8; a=lambda v,o: int((v-o)*S); P=c[a(z0,s['v'][0]):a(z1,s['v'][0]),a(x0,s['u'][0]):a(x1,s['u'][0])]; T=np.clip(P/np.maximum(blur(P,S*2.4),.02),.45,1.9); yy,xx=int((40.55-z0)*S),int((18.4-x0)*S); r=int(1.15*S); T[yy-r:yy+r,xx-r:xx+r]=T[yy-r:yy+r,xx-r+3*r:xx+r+3*r]    # without the drain
    th,tw=T.shape[:2]; acc=np.zeros_like(c); wt=np.zeros(U.shape,np.float32); rg=np.random.default_rng(8); st=int(S*5.2); hh,ww=U.shape; pw=int(S*8.5); win=np.outer(np.hanning(pw),np.hanning(pw)).astype(np.float32)**2.2+1e-4
    for y in range(-pw//2,hh,st):
        for x in range(-pw//2,ww,st):
            py,px=rg.integers(0,th-pw),rg.integers(0,tw-pw); q=T[py:py+pw,px:px+pw]; k=int(rg.integers(0,8)); q=np.rot90(q,k%4); q=q[:,::-1] if k>3 else q; Y0,X0=max(0,y),max(0,x); Y1,X1=min(hh,y+pw),min(ww,x+pw)
            if Y1<=Y0 or X1<=X0: continue
            sl=(slice(Y0-y,Y1-y),slice(X0-x,X1-x)); acc[Y0:Y1,X0:X1]+=np.log(q[sl])*win[sl][...,None]; wt[Y0:Y1,X0:X1]+=win[sl]
    syn=np.exp(acc/wt[...,None]*.85); keep=np.zeros(U.shape,np.float32)
    for b in ((13.2,28.,33.,60),(28,48,49.,62.),(27,50,25.4,33.)): keep=np.maximum(keep,box(U,V,b,2.2))
    keep=keep*(1-np.clip(blur((~ok).astype(np.float32),S*.35)*2,0,1)); d=np.clip(c/np.maximum(blur(c,S*2.4),.02),.4,2.); k=keep[...,None]; return blur(base,S*1.3)*(d*k+syn*(1-k))
def ceiling(c,low,U,V,s,n):
    S=s['S']; x=np.abs((U+9.8+11.865)%23.73-11.865); z=np.abs(V-37.8); ok=(lum(low)<.42)&~((x<6.6)&(z<10.4)); base=fillfrom(low,cv2.erode(ok.astype(np.uint8),np.ones((3,3))),(S,S*3,S*8,S*20,S*50)); base=cv2.GaussianBlur(np.where(ok[...,None],low,base),(0,0),S*1.6)
    d=np.hypot(np.maximum(x-4.9,0),np.maximum(z-8.6,0)); return base*(1+.10*(fbm(*U.shape,S*1.2,3)-.5))[...,None]+np.array([.30,.33,.37],np.float32)*(np.exp(-d/1.5)*.42)[...,None]
FIX=dict(back=wall,end=wall,left=wall,win=wall,floor=floor,ceiling=ceiling)
def fix(n,s):
    global S_
    f=np.load('/tmp/v4/f_%s.npz'%n); S_=dict(ok=f['ok'],); c=f['c'].astype(np.float32)/170; low=f['low'].astype(np.float32)/170; h,w=c.shape[:2]
    if n not in FIX: return c
    U,V=grid(n,s,h,w); return FIX[n](c,low,U,V,s,n)

def art(n,s,D):   # the pinned things sit on the finished wall; where no picture of them exists the wall itself goes on
    f=np.load('/tmp/v4/f_%s.npz'%n); c=f['c'].astype(np.float32)/170; h,w=c.shape[:2]; U,V=grid(n,s,h,w); W,q=D[{'artL':'left','artE':'end','artK':'end','artB':'back'}[n]]; x=((U-q['u'][0])*q['S']-.5).astype(np.float32); y=((q['v'][1]-V)*q['S']-.5).astype(np.float32); b=cv2.remap(W.astype(np.float32),x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    k=cv2.erode(f['ok'].astype(np.uint8),np.ones((5,5))).astype(np.float32); S=s['S']
    if n=='artL': k*=((V<4.75-.0*U)&(V>-3.6))
    d=np.minimum(np.minimum(U-U.min(),U.max()-U),np.minimum(V-V.min(),V.max()-V)); k=cv2.GaussianBlur(k,(0,0),S*.12)*np.clip(d/.5,0,1); k=np.clip(k*1.6-.6,0,1)[...,None]
    sm=lambda a,z: cv2.resize(cv2.GaussianBlur(cv2.resize(a,(w//8,h//8),interpolation=cv2.INTER_AREA),(0,0),z*S/8),(w,h),interpolation=cv2.INTER_LINEAR)
    return b*(1-k)+c*k
