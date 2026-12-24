# An original person from the CC0 MakeHuman base body: her own build and face, standing with her arms down.
import numpy as np,json,os
D='/tmp/mh/mh/makehuman/data/'; T=D+'targets/'
def obj(p):
    V=[];U=[];F=[];FU=[];G=[];g=''
    for l in open(p):
        a=l.split()
        if not a: continue
        if a[0]=='v': V.append(list(map(float,a[1:4])))
        elif a[0]=='vt': U.append(list(map(float,a[1:3])))
        elif a[0]=='g': g=a[1]
        elif a[0]=='f': q=[b.split('/') for b in a[1:]]; F.append([int(b[0])-1 for b in q]); FU.append([int(b[1])-1 if len(b)>1 and b[1] else 0 for b in q]); G.append(g)
    return np.array(V),np.array(U),F,FU,G
V,U,F,FU,G=obj(D+'3dobjs/base.obj'); print(len(V),len(F))
def add(name,w):
    global V
    p=T+name+'.target'; assert os.path.exists(p),name
    for l in open(p):
        a=l.split()
        if a and a[0][0]!='#': V[int(a[0])]+=w*np.array(list(map(float,a[1:4])))
def both(name,w): add(name.replace('*','l'),w); add(name.replace('*','r'),w)
M='macrodetails/'
for r,w in(('caucasian',.62),('african',.16),('asian',.22)): add(M+r+'-female-young',w)
add(M+'universal-female-young-averagemuscle-averageweight',.80); add(M+'universal-female-young-maxmuscle-averageweight',.20)
add(M+'height/female-young-averagemuscle-averageweight-maxheight',.10); add(M+'proportions/female-young-averagemuscle-averageweight-idealproportions',.35)
add('breast/female-young-averagemuscle-averageweight-mincup-averagefirmness',.35)
FACE=[('head/head-oval',.60),('head/head-scale-horiz-decr',.30),('head/head-fat-decr',.55),('chin/chin-width-decr',.40),('chin/chin-bones-decr',.10),('chin/chin-prominent-incr',.22),('nose/nose-scale-horiz-decr',.30),('nose/nose-point-width-decr',.35),('nose/nose-point-up',.22),('nose/nose-hump-decr',.35),('nose/nose-scale-depth-decr',.15),('mouth/mouth-scale-horiz-incr',.12),('mouth/mouth-upperlip-volume-incr',.18),('mouth/mouth-lowerlip-volume-incr',.22),('mouth/mouth-angles-up',.15),('neck/neck-scale-horiz-decr',.15)]
for n,w in FACE: add(n,w)
for n,w in(('cheek/*-cheek-bones-incr',.65),('cheek/*-cheek-volume-decr',.65),('eyes/*-eye-corner2-up',.35),('eyes/*-eye-scale-incr',.55),('ears/*-ear-scale-decr',.35)): both(n,w)
sk=json.load(open(D+'rigs/default.mhskel')); W=json.load(open(D+'rigs/default_weights.mhw'))['weights']; B=sk['bones']; J={k:V[v].mean(0) for k,v in sk['joints'].items()}
names=list(B); par={n:B[n]['parent'] for n in names}; head={n:J[B[n]['head']] for n in names}; tail={n:J[B[n]['tail']] for n in names}
order=[]; 
def visit(n):
    if n in order: return
    if par[n]: visit(par[n])
    order.append(n)
for n in names: visit(n)
def aa(ax,a): ax=np.asarray(ax,float); ax=ax/np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def between(a,b): a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); c=np.cross(a,b); s=np.linalg.norm(c); return np.eye(3) if s<1e-8 else aa(c,np.arctan2(s,a@b))
R={n:np.eye(3) for n in names}; X={}; D2=np.pi/180          # R: turn of each bone in the body's own axes, on top of its parent
for s,sg in(('L',1),('R',-1)):
    up=tail['upperarm02.'+s]-head['upperarm01.'+s]; fo=tail['lowerarm02.'+s]-head['lowerarm01.'+s]
    clav=aa([0,0,1],-sg*5*D2); R['clavicle.'+s]=clav; u1=clav@up; tgt=np.array([sg*np.sin(12*D2),-np.cos(12*D2),.02]); r=between(u1,tgt); R['upperarm01.'+s]=r@aa(tgt,0) if 0 else r
    G1=r@clav; f1=G1@fo; tf=np.array([sg*.10,-np.cos(19*D2),np.sin(19*D2)]); R['lowerarm01.'+s]=between(f1,tf); G2=R['lowerarm01.'+s]@G1
    # hand hangs with the thumb forward
    palm=np.cross(head['finger2-1.'+s]-head['wrist.'+s],head['finger5-1.'+s]-head['wrist.'+s]); palm=G2@palm*(-1 if s=='L' else 1); hd=G2@(head['finger3-1.'+s]-head['wrist.'+s]); hd/=np.linalg.norm(hd); want=np.array([-sg*1.,0,-.25]); want-=hd*(want@hd); palm-=hd*(palm@hd); print(s,'palm faces',(palm/np.linalg.norm(palm)).round(2)); 
    ang=np.arctan2(np.cross(palm,want)@hd,palm@want); print('  roll',round(ang/D2)); 
    X['roll'+s]=ang; R['lowerarm02.'+s]=aa(tf,ang*.55); R['wrist.'+s]=aa(hd,ang*.45)
for s,sg in(('L',1),('R',-1)): R['upperleg01.'+s]=aa([0,0,1],-sg*4.4*D2); R['foot.'+s]=aa([0,0,1],sg*4.4*D2)@aa([0,1,0],-sg*2*D2)      # feet under her, not astride
def fk(R):
    Gm,Gt={}, {}
    for n in order:
        p=par[n]
        if not p: Gm[n]=R[n]; Gt[n]=head[n]-R[n]@head[n]; continue
        # turn about this joint's place after the parent moved it; R is given in the body's axes as seen after the parent has turned
        c=Gm[p]@head[n]+Gt[p]; Gm[n]=R[n]@Gm[p]; Gt[n]=c-Gm[n]@head[n]
    return Gm,Gt
Gm,Gt=fk(R)
for s,sg in(('L',1),('R',-1)):      # fingers at rest: curled a little, more towards the little finger
    pn=np.cross(Gm['wrist.'+s]@(head['finger2-1.'+s]-head['wrist.'+s]),Gm['wrist.'+s]@(head['finger5-1.'+s]-head['wrist.'+s]))*(-1 if s=='L' else 1)
    for f in range(2,6):
        d=Gm['wrist.'+s]@(tail[f'finger{f}-3.{s}']-head[f'finger{f}-1.{s}']); ax=np.cross(d,pn)
        for k,a in((1,14+4*(f-2)),(2,24+3*(f-2)),(3,16)): R[f'finger{f}-{k}.{s}']=aa(ax,a*D2)
    d=Gm['wrist.'+s]@(tail[f'finger1-3.{s}']-head[f'finger1-1.{s}']); ax=np.cross(d,pn)
    for k,a in((2,10),(3,14)): R[f'finger1-{k}.{s}']=aa(ax,a*D2)
Gm,Gt=fk(R); w=np.zeros((len(V),len(names)),np.float32)
for i,n in enumerate(names):
    for vi,q in W.get(n,[]): w[int(vi),i]=q
s_=w.sum(1); print('unweighted',int((s_[:13380]<.01).sum())); w[s_<1e-6,names.index('root')]=1; w/=w.sum(1,keepdims=True)
P=np.zeros_like(V)
for i,n in enumerate(names):
    q=w[:,i]>0; P[q]+=w[q,i:i+1]*((V[q]@Gm[n].T)+Gt[n])
hd={n:Gm[n]@head[n]+Gt[n] for n in names}; tl={n:Gm[n]@tail[n]+Gt[n] for n in names}
body=[i for i,g in enumerate(G) if g=='body']; used=np.unique([v for i in body for v in F[i]]); lo,hi=P[used,1].min(),P[used,1].max(); print('height',hi-lo,'range',P[used].min(0).round(2),P[used].max(0).round(2))
S=19.05/(hi-lo)             # 1.715 m; one unit is 9 cm
def conv(p): p=np.asarray(p); return np.stack([-p[...,0]*S,(p[...,1]-lo)*S-16.39,-p[...,2]*S],-1)      # x to her right, z out of her back
np.savez('body0.npz',V=conv(P),U=U,F=np.array([F[i] for i in body]),FU=np.array([FU[i] for i in body]),w=w,names=names,scale=S,lo=lo)
json.dump(dict(head={n:conv(hd[n]).tolist() for n in names},tail={n:conv(tl[n]).tolist() for n in names},parent=par),open('bones.json','w'))
for n in('root','spine05','spine04','spine03','spine02','spine01','neck01','head','upperarm01.R','lowerarm01.R','wrist.R','finger3-3.R','upperleg01.R','lowerleg01.R','foot.R','toe1-1.R','eye.R'): print(n,conv(hd[n]).round(2))
