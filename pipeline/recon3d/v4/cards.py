# cards.py: the shelves between the windows: what stands on them, the hooks and hats under them, the photos beside them; each laid flat from the picture that shows it best
import sys; sys.path.insert(0,'/tmp/v4'); import numpy as np,cv2,json
from shellfix import blur,inside,fillfrom
# name: outline in the room (x,y), depth z, texels per unit, picture, plane the picture is read on, what part of that plane (at z=.1) it is
CARD={
 'card items a':dict(z=1.2,S=36,box=(9.45,15.55,7.0,8.34)),
 'card items b':dict(z=1.3,S=44,box=(31.4,37.8,7.05,9.85)),
 'card items c':dict(z=1.2,S=34,box=(55.8,60.75,7.12,8.5)),
 'card hat a':dict(z=1.0,S=60,box=(11.8,14.15,3.75,6.05),poly=[(11.92,3.8),(11.86,4.5),(11.97,5.1),(12.25,5.68),(12.75,5.93),(13.45,5.93),(13.95,5.68),(14.1,5.2),(14.05,4.72),(13.75,4.3),(13.3,3.85)]),
 'card hat b':dict(z=.8,S=56,box=(33.1,36.0,2.5,5.98),poly=[(33.2,2.95),(33.2,3.4),(34.0,4.55),(34.42,5.3),(34.58,5.72),(34.85,5.75),(35.0,5.5),(35.25,4.7),(35.6,3.3),(34.6,2.95)]),
 'card photo 1':dict(z=.33,S=56,box=(28.38,30.42,3.70,4.98),pic=('1087',.3)),
 'card photo 2':dict(z=.33,S=56,box=(28.20,29.92,2.42,3.52),pic=('1087',.3)),
 'card photo 3':dict(z=.33,S=56,box=(38.35,39.85,3.55,4.72),pic=('0959',.1,(37.52,39.22,3.56,4.76))),
 'card photo 4':dict(z=.46,S=40,box=(16.16,17.60,4.80,6.52),pic=('m_0113',.4)),
 'card photo 5':dict(z=.46,S=40,box=(14.10,15.42,2.28,4.08),pic=('m_0113',.4)),
 'card photo 6':dict(z=.46,S=40,box=(15.56,17.46,2.26,3.50),pic=('m_0113',.4))}
OX,OY=2028,3886; x=OX; y=OY
for n,c in CARD.items():
    b=c['box']; w=int(np.ceil((b[1]-b[0])*c['S'])); h=int(np.ceil((b[3]-b[2])*c['S']))
    if x+w+6>4094: raise SystemExit('cards do not fit')
    c['o']=(x,y); x+=w+8
    assert y+h<4094,(n,h)
if __name__=='__main__': print('cards end at',x,'of 4094')
def outline(n): c=CARD[n]; b=c['box']; return c.get('poly') or [(b[0],b[2]),(b[1],b[2]),(b[1],b[3]),(b[0],b[3])]
_Z=None
def pull(k,z,b,S):      # room rectangle b=(x0,x1,y0,y1) on the plane z, read from picture k, evened out
    global _Z
    if _Z is None:
        from coarse import goodframes; q=np.load('/tmp/v4/coarse.npz'); _Z=goodframes(); _Z['g']=np.array(_Z['G'])*np.exp(q['G']); _Z['nn']=[str(a) for a in _Z['n']]; assert _Z['nn']==[str(a) for a in q['names']]
    Z=_Z; i=Z['nn'].index(k); I=cv2.imread(str(Z['p'][i]))[...,::-1]; H,W=I.shape[:2]; w,h=int(np.ceil((b[1]-b[0])*S)),int(np.ceil((b[3]-b[2])*S)); U,V=np.meshgrid(b[0]+(np.arange(w)+.5)/w*(b[1]-b[0]),b[3]-(np.arange(h)+.5)/h*(b[3]-b[2])); X=np.dstack([U,V,np.full(U.shape,z)]); f=float(Z['f'][i]); q=X@Z['R'][i].T+Z['t'][i]; zz=np.maximum(q[...,2],.2); u=q[...,0]/zz*f*W+W/2-.5; v=q[...,1]/zz*f*W+H/2-.5
    J=cv2.remap(I,u.astype(np.float32),v.astype(np.float32),cv2.INTER_CUBIC,borderValue=(0,0,0)).astype(np.float32); ok=(u>4)&(u<W-5)&(v>4)&(v<H-5); return np.maximum((J/255-np.array(Z['O'][i],np.float32))/Z['g'][i].astype(np.float32),0),ok
def like(a,ka,b,kb,lo=.45,hi=2.2):   # a scaled so that its tones at ka are those of b at kb
    r=np.clip(np.median(b[kb],0)/np.maximum(np.median(a[ka],0),.004),lo,hi); return a*r
def paint(win,s,n_='win'):   # win: the wall laid flat; s: its layout
    S=s['S']; H,W=win.shape[:2]; U,V=np.meshgrid(s['u'][0]+(np.arange(W)+.5)/S,s['v'][1]-(np.arange(H)+.5)/S); out=win.copy()
    ix=lambda b: (slice(int(round((s['v'][1]-b[3])*S)),int(round((s['v'][1]-b[2])*S))),slice(int(round((b[0]-s['u'][0])*S)),int(round((b[1]-s['u'][0])*S))))
    def real(b): sy,sx=ix(b); return (s['u'][0]+sx.start/S,s['u'][0]+sx.stop/S,s['v'][1]-sy.stop/S,s['v'][1]-sy.start/S),sy,sx
    def lay(b,k,z,ref=None,keep=None,soft=.25,at=None,gain=None):
        r,sy,sx=real(b); q=r if at is None else (at[0],at[1],at[2],at[3]); p,ok=pull(k,z,q,S); h,w=sy.stop-sy.start,sx.stop-sx.start; p=cv2.resize(p,(w,h),interpolation=cv2.INTER_AREA); ok=cv2.resize(ok.astype(np.uint8),(w,h))>0; u,v=U[sy,sx],V[sy,sx]
        if keep is not None: ok&=keep(u,v)
        d=cv2.distanceTransform(np.pad(ok.astype(np.uint8),1),cv2.DIST_L2,3)[1:-1,1:-1]/S; a=np.clip(d/soft,0,1)[...,None]; o=out[sy,sx]
        if gain is not None: p=p*np.array(gain,np.float32)
        near=cv2.distanceTransform(np.pad(ok.astype(np.uint8),1),cv2.DIST_L2,3)[1:-1,1:-1]/S; ring=(near>0)&(near<.55)&(o.max(-1)<.42)&(o[...,2]<o[...,0]*1.25)&(p.max(-1)>.01)      # tones meet the wall round about
        if ring.sum()>60:
            r=np.clip(np.log(np.maximum(o,.01))-np.log(np.maximum(blur(p.astype(np.float32),8),.01)),-1.1,1.1); r=fillfrom(r+2,ring,(8,20,50,120))-2; r=blur(r.astype(np.float32),16); p=p*np.exp(r)
        out[sy,sx]=o*(1-a)+p*a; return p
    # clean wall first where shelves and hats were smeared over it
    for b in ((8.4,16.2,6.2,8.7),(30.3,41.2,6.3,10.6),(28,41.2,1.9,6.6),(53.,64,2.2,10.4),(4.9,17.9,1.9,8.9)):
        r,sy,sx=real(b); m=np.zeros((H,W),bool); m[sy,sx]=True; M=60; Y0,Y1,X0,X1=max(0,sy.start-M),min(H,sy.stop+M),max(0,sx.start-M),min(W,sx.stop+M); T=out[Y0:Y1,X0:X1]; mm=m[Y0:Y1,X0:X1]; lit=(T.max(-1)>.42)|((T[...,2]>T[...,0]*1.25)&(T.max(-1)>.2)); lit=cv2.dilate(lit.astype(np.uint8),np.ones((13,13)))>0; f=fillfrom(T,(~mm)&(~lit),(10,25,60,140)); f=blur(f.astype(np.float32),14); a=blur(mm.astype(np.float32),5)[...,None]; a=np.where(lit[...,None],0,a); out[Y0:Y1,X0:X1]=T*(1-a)+f*a
    rng=np.random.default_rng(4)
    from shellfix import mortar,GRID,fbm; blk,_=mortar(U.astype(np.float32),V.astype(np.float32),*GRID['win']); up=inside(U,V,(4.9,17.9,1.9,8.9),(28,41.2,1.9,10.6),(53,64,2.2,10.4)); tex=(blk*(1+.10*(fbm(H,W,S*.22,17,2)-.5)))[...,None]; out=np.where(up[...,None],out*tex,out)
    hole=lambda *B: (lambda u,v: ~inside(u,v,*B))
    # first shelf: photos and wall from straight ahead, the plate with its hooks from close by
    lay((5.3,17.8,2.3,8.8),'m_0109',.4,keep=lambda u,v: ~inside(u,v,(6.6,15.6,6.35,8.8),(11.1,14.0,3.4,6.6),(5.3,14.0,2.3,3.95),(5.2,8.6,2.3,7.4)))
    lay((14.,17.8,2.3,6.3),'m_0113',.4)
    r,sy,sx=real((9.15,15.72,4.24,6.9)); lo,ok=pull('m_0113',.4,r,S); lo=cv2.resize(lo,(sx.stop-sx.start,sy.stop-sy.start)); u,v=U[sy,sx],V[sy,sx]; ok=(~inside(u,v,(11.4,13.9,3,6.9)))&(v<6.2); lo=fillfrom(lo,ok,(6,14,34,90)); lo=blur(lo.astype(np.float32),9); d,ok=pull('0759',.4,(9.15,12.75,4.24,6.0),S); D=np.ones((sy.stop-sy.start,int(3.6*S),3),np.float32); d=cv2.resize(d,(D.shape[1],int(1.76*S))); q=np.clip(d/np.maximum(blur(d,11),.004),.2,2.2); D[-q.shape[0]:]=q
    w=sx.stop-sx.start; T=np.ones((D.shape[0],w,3),np.float32); T[:,:D.shape[1]]=D; per=int(1.35*S)
    for c in range(int(3.1*S),w): T[:,c]=T[:,c-per]
    f=np.clip((6.05-v)/.25,0,1)[...,None]; T=1+(T-1)*f; m_=np.median(lo,(0,1)); w_=np.median(out[sy.start-40:sy.start-10,sx],(0,1)); out[sy,sx]=lo*T*np.clip(np.median(out[sy.stop+4:sy.stop+20,sx],(0,1))*.86/m_,.4,1.4)
    # beside the first window: the man's poster and the photo under it have their own sheets; here only the wall
    # second shelf
    lay((27.6,31.3,1.9,6.5),'1087',.3)
    P=lay((30.9,34.0,3.4,6.45),'m_0111',.3,keep=lambda u,v: ~inside(u,v,(27,32.4,1,5.6),(33.7,40,1,6.)))
    lay((37.0,40.9,3.2,8.6),'m_0290',.3,keep=lambda u,v: ~inside(u,v,(36,37.95,6.4,9),(36,38.1,1,6.5),(37,41,1,3.35)))
    # third shelf
    lay((56.,65.6,6.3,10.6),'m_0308',.3,keep=lambda u,v: ~inside(u,v,(50,61.0,6.3,7.25),(50,56.3,6.3,11)))
    lay((58.4,64.5,4.1,6.6),'m_0290',.3,keep=lambda u,v: ~inside(u,v,(50,58.75,3,8)))
    r,sy,sx=real((54.3,58.75,4.3,6.55)); src=out[sy,slice(int(round((58.8-s['u'][0])*S)),int(round((61.2-s['u'][0])*S)))].copy(); w=sx.stop-sx.start; rep=np.concatenate([src[:,::-1] if j%2 else src for j in range(4)],1)[:,-w:]; out[sy,sx]=rep
    return out
def cards(SA,cv):
    def put(n,p): c=CARD[n]; x,y=c['o']; h,w=p.shape[:2]; SA[1,y:y+h,x:x+w]=np.clip(p*255*.8+.5,0,255); cv[1,y:y+h,x:x+w]=1
    for n,c in CARD.items():
        b=c['box']; S=c['S']
        if 'pic' in c: p,_=pull(c['pic'][0],c['pic'][1],c['pic'][2] if len(c['pic'])>2 else b,S); p=cv2.resize(p,(int(np.ceil((b[1]-b[0])*S)),int(np.ceil((b[3]-b[2])*S))),interpolation=cv2.INTER_AREA)
        elif n=='card hat a': p,ok=pull('0759',1.0,b,S); q,_=pull('m_0113',1.0,b,S); Ux=b[0]+(np.arange(p.shape[1])+.5)/S; Vx=b[3]-(np.arange(p.shape[0])+.5)/S; k=(Ux[None]>12.25)&(Ux[None]<13.4)&(Vx[:,None]>4.6)&(Vx[:,None]<5.6); p=like(p,k,q,k,.2,4); V=b[3]-(np.arange(p.shape[0])+.5)/S; t=int((b[3]-4.45)*S); p[t:]=np.median(p[t-14:t-4][:,30:110],(0,1))*(1-.35*np.linspace(0,1,p.shape[0]-t))[:,None,None]*(1+.06*np.sin(np.arange(p.shape[1])*.13))[None,:,None]; p[t-8:t+8]=blur(p[t-20:t+20].astype(np.float32),6)[12:28]
        elif n=='card hat b': p,_=pull('d_0008',.8,b,S)
        elif n=='card items a': p,_=pull('m_0109',1.2,b,S)
        elif n=='card items b': p,_=pull('d_0008',1.3,b,S)
        else: p,_=pull('m_0308',1.2,b,S)
        put(n,p.astype(np.float32))
