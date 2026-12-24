# her head, hair and collar without the window's light: the strands and shapes of the recorded pictures, the colours she has under the ceiling lamps
import sys; sys.path.insert(0,'/tmp/g'); from her2 import *; import json; from PIL import Image; from scipy.ndimage import label
OUT='/home/claude/playback/web/lab/w3d'; J=json.load(open(OUT+'/scene.json')); f=J['figure']; nx,ny=f['grid']; n=len(f['views']); b_=np.fromfile(OUT+'/figure.bin','<u2'); T=b_[:n*nx*ny*3].reshape(n,ny,nx,3)/65535.*(np.array(f['hi'])-f['lo'])+f['lo']
rig=json.load(open('/tmp/g/her/rig.json')); ps=np.radians(rig['psi']); c_,s_=np.cos(ps),np.sin(ps); AX=np.array(rig['axis']); SH=np.array(Image.open(OUT+'/shirt.webp'))[...,0].astype(np.float32)/255
lin=lambda c: np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); srgb=lambda c: np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055); G=lambda x,s: cv2.GaussianBlur(x.astype(np.float32),(0,0),s)
hairC,skinC,colC=[lin(np.array(c)/255.) for c in ((60,53,45),(172,118,90),(210,208,202))]; show=[]
# where hair, skin and collar lie, marked by hand in six angles (800 x 1000) and carried to the others by the point matches between neighbouring angles
MK={0:dict(p=[(470,455),(560,445),(640,480),(690,530),(735,555),(728,590),(712,610),(715,690),(722,740),(705,780),(690,830),(668,890),(650,920),(580,928),(545,880),(510,800),(495,730),(470,680),(462,600),(470,520)],s=[[(205,335),(235,370),(275,405),(310,440),(325,480),(332,552),(400,532),(470,517),(470,472),(440,455),(380,445),(330,430),(290,400),(250,360),(215,325)]],c=[(320,563),(345,548),(400,528),(470,513),(475,575),(400,586),(335,590)]),
4:dict(p=[(440,460),(510,440),(560,450),(610,480),(640,520),(695,565),(680,600),(668,660),(690,720),(697,760),(680,810),(655,850),(640,900),(620,938),(530,940),(500,900),(478,830),(465,740),(440,680),(430,600),(445,540),(455,500)],s=[[(215,325),(225,350),(250,390),(290,425),(335,440),(345,480),(350,545),(400,535),(450,527),(455,490),(445,460),(400,450),(350,435),(300,410),(255,370),(228,330)]],c=[(305,573),(350,545),(400,533),(450,525),(437,574),(380,578),(330,577)]),
9:dict(p=[(350,470),(390,445),(435,455),(455,500),(482,530),(500,560),(520,600),(542,610),(520,690),(535,740),(545,800),(530,870),(520,930),(490,990),(340,970),(310,880),(295,800),(285,720),(275,640),(300,570),(330,520)],s=[[(290,450),(310,480),(315,520),(298,552),(330,532),(352,500),(355,470),(330,460)],[(455,415),(470,460),(490,500),(528,522),(500,532),(470,508),(450,470),(445,430)]],c=[(255,573),(300,548),(328,540),(306,590),(285,582)]),
14:dict(p=[(280,460),(350,450),(390,460),(410,500),(420,550),(425,610),(445,665),(430,682),(415,735),(435,760),(440,830),(445,900),(420,960),(350,1000),(210,965),(200,900),(210,850),(195,780),(165,730),(190,690),(200,640),(230,560),(255,500)],s=[[(470,345),(492,355),(490,385),(472,412),(462,432),(462,480),(472,520),(503,546),(420,548),(418,510),(410,482),(430,452),(453,402)]],c=[(420,545),(500,543),(510,552),(462,576),(420,582)]),
18:dict(p=[(250,460),(310,455),(345,465),(355,500),(352,560),(345,640),(345,690),(320,710),(300,740),(345,740),(360,790),(358,860),(350,930),(310,1000),(180,990),(110,930),(95,840),(110,800),(90,740),(110,640),(140,600),(150,520),(190,480)],s=[[(440,320),(480,330),(506,360),(502,410),(487,442),(457,457),(454,500),(462,536),(487,552),(355,547),(355,500),(380,480),(400,450),(430,410),(440,380)]],c=[(352,545),(420,545),(490,552),(440,582),(352,590)]),
21:dict(p=[(200,490),(250,480),(300,485),(325,540),(330,610),(312,650),(292,745),(300,775),(312,790),(322,860),(326,950),(310,1000),(100,1000),(55,900),(70,700),(85,640),(90,560),(140,520)],s=[[(435,300),(500,300),(518,340),(518,410),(503,452),(482,482),(464,492),(460,540),(470,602),(400,597),(330,592),(335,540),(325,505),(355,480),(390,440),(420,410),(435,385)]],c=[(328,590),(400,590),(485,602),(410,637),(328,637)])}
UV=np.load('/tmp/g/her/uv.npy').astype(np.float64); gu,gv=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny)); ID_=np.dstack([gu,gv])
def samp(g,uv): return np.dstack([cv2.remap(g[...,c].astype(np.float32),(uv[...,0]*(nx-1)).astype(np.float32),(uv[...,1]*(ny-1)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for c in range(g.shape[2])])
BK=[]
for i in range(n-1):
    q=ID_.copy()
    for _ in range(12): q=q-(samp(UV[i],q)-ID_)
    BK.append(q)
def draw(m): 
    o=np.zeros((1000,800,3),np.float32)
    for k,pl in enumerate(([m['p']],m['s'],[m['c']])):
        t_=np.zeros((1000,800),np.uint8); [cv2.fillPoly(t_,[np.int32(p)],255) for p in pl]; o[...,k]=t_/255.
    return o
def carry(m,uv): U=cv2.resize(uv.astype(np.float32),(800,1000)); return cv2.remap(m,U[...,0]*799,U[...,1]*999,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
KY=sorted(MK); MM=[None]*n
for a_,b_2 in zip(KY,KY[1:]):
    f_={a_:draw(MK[a_])}; r_={b_2:draw(MK[b_2])}
    for i in range(a_+1,b_2+1): f_[i]=carry(f_[i-1],BK[i-1])
    for i in range(b_2-1,a_-1,-1): r_[i]=carry(r_[i+1],UV[i])
    for i in range(a_,b_2+1): w_=(i-a_)/(b_2-a_); w_=w_*w_*(3-2*w_); MM[i]=f_[i]*(1-w_)+r_[i]*w_
for i in range(n):
    im=IM[i].astype(np.float32); h,w=im.shape[:2]; a=im[...,3]; t=cv2.resize(T[i].astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR); y=t[...,1]; d=t-AX; lx,lz=d[...,0]*c_-d[...,2]*s_,d[...,0]*s_+d[...,2]*c_
    pr=cv2.remap(SH,((np.arctan2(lx,lz)+np.pi)/(2*np.pi)*2048).astype(np.float32),((y+.5)/-7.6*1024).astype(np.float32),cv2.INTER_LINEAR); pr=cv2.dilate(pr,np.ones((9,9)))>.3
    hsv=cv2.cvtColor(im[...,:3],cv2.COLOR_RGB2HSV); hu,sa,va=hsv[...,0],hsv[...,1],hsv[...,2]; L=lin(im[...,:3])@np.array([.3,.55,.15]); solid=a>.5
    orange=solid&((hu<24.5)|(hu>345))&(sa>.60)&(va>.24)&(y<-.42); orange|=solid&(y<-1.0)&(hu<29)&(sa>.62)&(va>.55)&(lx>.9)                                         # shirt, also where the sun lies on her shoulder
    orange=cv2.morphologyEx(orange.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3)))>0
    white=solid&(sa<.42)&(va>.33)&(y<-.05)&(y>-1.15)
    mk=cv2.resize(MM[i],(w,h),interpolation=cv2.INTER_LINEAR); P_,S_,C_=[G(mk[...,k],2.5) for k in range(3)]; er=lambda m,r: cv2.erode((m>.5).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))>0; di=lambda m,r: cv2.dilate((m>.5).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))>0
    core=er(P_,13); wide=di(P_,12); head=solid&(y>-.35)&(S_<.5)&(C_<.5)&~core; near=G((~orange&~pr&wide),4)/np.maximum(G((~pr).astype(np.float32),4),1e-3); hair=solid&(core|(wide&~orange&(~pr|(P_>.5)))|((y>-.5)&(S_<.5)&(C_<.5)&~orange)); hair&=~((C_>.5)&~core&(va>.25)&(sa<.75)); lab,m=label(hair); sz=np.bincount(lab.ravel()); sz[0]=0; hair=(lab==sz.argmax())|(core&solid)
    skin=(S_>.5)&solid&~core; white=(C_>.5)&solid&~core&~hair&~skin
    keep=hair|skin; m=(solid&keep).astype(np.float32); reg=lambda k_,s_2: G(L*k_,s_2)/np.maximum(G(k_.astype(np.float32),s_2),1e-3)
    dh=np.clip((L+.002)/(reg(hair&solid,20)+.002),.12,2.9); ds=np.clip((L+.004)/(reg(skin,16)+.004),.4,1.8); dc=np.clip((L+.01)/(reg(white,10)+.01),.5,1.4)
    ks=np.clip(G(S_>.5,3.0)*1.0,0,1)[...,None]*(~core)[...,None]; dark=np.clip((.55-ds)/.25,0,1)[...,None]; kw=np.clip(G(white,1.4)*0,0,1)[...,None]
    c=hairC*(dh[...,None]**1.45); c=c*(1-ks)+(skinC*ds[...,None]**.55*(1-dark*.6))*ks; c=c*(1-kw)+colC*dc[...,None]**.7*kw
    al=np.where((y>-.25)&~orange,a,a*np.clip(G(keep,1.0)*1.5-.25,0,1)); rx=np.random.default_rng(5); xs=np.arange(w)/w; nz=lambda f: np.interp(xs,np.linspace(0,1,f),rx.random(f)); tip=.015+.085*nz(9)+.055*nz(26)+.035*nz(70)*(.4+nz(9)); row=(h-np.arange(h))[:,None]/h; lean=np.clip((np.arange(h)[:,None]/h-.8)/.2,0,1)*18; tipm=cv2.remap(np.repeat(tip[None].astype(np.float32),h,0),(np.arange(w)[None]+lean).astype(np.float32),np.repeat(np.arange(h,dtype=np.float32)[:,None],w,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); al*=np.clip((row-tipm)/.03,0,1)      # where the recorded picture ends in the middle of her ponytail it runs out in strands
    q=np.dstack([srgb(c).clip(0,1),al]); wgt=(al>.4).astype(np.float32)[...,None]; rgb=q[...,:3]*wgt; 
    for r in (2,5,12): g_=np.dstack([G(rgb[...,k],r) for k in range(3)]); z=G(wgt[...,0],r)[...,None]; mm=(wgt<=0)&(z>1e-3); rgb=np.where(mm,g_/np.maximum(z,1e-4),rgb); wgt=np.where(mm,1.,wgt).astype(np.float32); rgb=rgb.astype(np.float32)
    out=(np.dstack([rgb.clip(0,1),al.clip(0,1)])*255+.5).astype(np.uint8); Image.fromarray(out).save(OUT+'/g%02d.webp'%i,quality=86,alpha_quality=90,method=5)
    if i in (0,3,7,10,13,16,19,21): e=out[...,:3]/255.*(out[...,3:]/255.)+np.array([.75,.42,.2])*(1-out[...,3:]/255.); show.append(cv2.resize((e[...,::-1]*255).astype(np.uint8),(480,620)))
cv2.imwrite('/tmp/k/a.jpg',np.vstack([np.hstack(show[:4]),np.hstack(show[4:])])); import os; print(sum(os.path.getsize(OUT+'/g%02d.webp'%i) for i in range(n))//1024,'KB')
