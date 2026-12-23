# Pack the look field for the browser: <id>.core.bin (mesh, motion fields, masks, living loop, small views) and <id>.views.bin (full views)
import sys; sys.path.insert(0,'/tmp/f'); import json,struct,gzip,hashlib,numpy as np,cv2; from warp import *
OUT='/home/claude/playback/web/look/'; Q=80
N=json.load(open('nodes.json'));M=json.load(open('mesh.json'));PR=json.load(open('pruned.json'));D=np.load('edges.npy');VM=np.load('vmask.npy');V9=np.load('v900.npy',mmap_mode='r');V5=np.load('v540.npy',mmap_mode='r');A=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3)
X=np.array([n[:2] for n in N]); eix={tuple(e):k for k,e in enumerate(M['edges'])}
tri=[list(t) for t in PR['tri']]
# the far-left column is a single line of recorded angles: give it width with a second set of corner points showing the same views
col=sorted([k for k,n in enumerate(N) if n[2]=='real' and 576<=n[3]<=650 and X[k][0]<-17 and X[k][1]>-9.5],key=lambda k:-X[k][1])
low=min(PR['used'],key=lambda k:np.hypot(X[k][0]-X[col[-1]][0],X[k][1]+10.7) if X[k][1]<-9.9 else 99); col.append(low)
print('column',[(k,X[k].round(1).tolist()) for k in col])
pts=[]; pid={}
def P(k,dx=0.):
    if (k,dx) not in pid: pid[(k,dx)]=len(pts); pts.append([round(X[k][0]+dx,3),round(X[k][1],3),k])
    return pid[(k,dx)]
T=[[P(a) for a in t] for t in tri]; need={tuple(sorted((t[a],t[b]))) for t in tri for a,b in ((0,1),(1,2),(0,2))}; miss=[]
for a,b in zip(col,col[1:]):
    e=tuple(sorted((a,b))); need.add(e)
    if e not in eix: miss.append(e)
    T.append([P(a),P(b),P(a,-2.5)]); T.append([P(b),P(a,-2.5),P(b,-2.5)])
if miss:                                      # motion field for the few edges that the mesh step did not cover
    sys.path.insert(0,'/tmp/rife'); from rife import flows
    add=[]
    for a,b in miss:
        fl,_=flows(np.array(V5[a]),np.array(V5[b]),.5,.5); d=fl[:2]-fl[2:4]; add.append(np.dstack([cv2.resize(x,(96,54),interpolation=cv2.INTER_AREA) for x in d])); eix[(a,b)]=len(D)+len(add)-1
    D=np.concatenate([D,np.array(add,np.float32)]); print('extra fields',miss)
views=sorted({p[2] for p in pts}); vi={k:i for i,k in enumerate(views)}; edges=sorted(need); pts=[[p[0],p[1],vi[p[2]]] for p in pts]
# Lucia mask: her outline barely moves on screen between neighbouring angles, so neighbours vote out holes
Lm=VM[...,0].astype(np.float32); ML=[]
for k in views:
    d=np.hypot(*(X[views]-X[k]).T); nb=[views[j] for j in np.argsort(d)[:9]]; m=np.maximum(Lm[k],np.where(Lm[nb].mean(0)>95,255,0)); b=cv2.morphologyEx((m>110).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((11,11)))
    b=cv2.copyMakeBorder(b,1,0,1,1,cv2.BORDER_CONSTANT); ff=b.copy(); cv2.floodFill(ff,None,(0,0),1); b=(b|(1-ff))[1:,1:-1]
    body=b.astype(np.uint8); y=VM[k,...,1].copy(); y[cv2.dilate(body,np.ones((7,7)))>0]=0
    ML.append(np.dstack([cv2.GaussianBlur(cv2.dilate(body,np.ones((3,3)))*255,(0,0),3.2),cv2.GaussianBlur(y,(0,0),1.2)]))
ML=np.array([cv2.resize(m,(120,68),interpolation=cv2.INTER_AREA) for m in ML],np.uint8)
# living loop, frames 90-185 of the dwell: 2-frame steps, the tail crossfaded into the head
fr=list(range(90,186,2)); XF=8; L=len(fr)-XF; blend=lambda S:np.array([S[i]*(i/XF)+S[L+i]*(1-i/XF) if i<XF else S[i] for i in range(L)])
raw=np.load('sway_raw.npy')[(np.array(fr)-62)//2]; raw=np.array([cv2.GaussianBlur(f_,(0,0),2.0) for f_ in raw]); raw=np.array([sum(raw[min(max(i+o,0),len(fr)-1)]*w for o,w in ((-1,.25),(0,.5),(1,.25))) for i in range(len(fr))])
S=blend(raw); S-=S.mean(0); S*=cv2.resize(ML[vi[0]][...,0],(48,27),interpolation=cv2.INTER_AREA)[None,...,None]/255.; S*=3.2/np.percentile(np.hypot(S[...,0],S[...,1]).max(0),97); S=np.clip(S,-5,5); print('sway loop',L,'max',np.abs(S).max().round(1)); ss=max(1e-3,np.abs(S).max()/127)
mu=np.zeros((540,960),np.uint8)
for i in fr: mu|=(np.abs(np.array(A[i]).astype(np.int16)-A[120]).mean(-1)>12).astype(np.uint8)
mu[:20]=0;mu[-15:]=0; body=(cv2.resize(ML[vi[0]][...,0],(960,540))>60).astype(np.uint8); c,l,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(mu,cv2.MORPH_OPEN,np.ones((3,3)))|body); big=1+np.argmax(st[1:,4]); ex=cv2.dilate(((l==big)|(body>0)).astype(np.uint8),np.ones((25,25)))
ym=cv2.resize(VM[0,...,1],(960,540)); ym[ex>0]=0; ym[ym<200]=0; ym=cv2.GaussianBlur(cv2.erode(ym,np.ones((9,9))),(0,0),4).astype(np.float32)/255
x0,y0,cw,ch=300,30,320,440; base=np.mean([np.array(A[i],np.float32) for i in fr],0); R_=[]
for i in fr: r=(np.array(A[i]).astype(np.float32)-base)*ym[...,None]; R_.append(cv2.resize(cv2.GaussianBlur(r,(0,0),1.0)[y0:y0+ch,x0:x0+cw],(160,220),interpolation=cv2.INTER_AREA))
R_=blend(np.array(R_)); R_-=R_.mean(0); cols=8; rows=(L+cols-1)//cols; at=np.full((rows*220,cols*160,3),128,np.uint8)
for i in range(L): at[i//cols*220:i//cols*220+220,i%cols*160:i%cols*160+160]=np.clip(128+R_[i]*2,0,255)
cv2.imwrite('atlas.png',at[...,::-1])
# camera rotation of every view, relative to the hub view: carries the yard loop to any angle (the yard is far away)
def Rk(k):
    a,b,t=N[k][3],N[k][4],N[k][5]; Ra,_=camera(a);Rb,_=camera(b); return Ro.from_matrix(Ra)*Ro.from_rotvec((Ro.from_matrix(Ra).inv()*Ro.from_matrix(Rb)).as_rotvec()*t)
R0=Ro.from_matrix(camera(120)[0]); q=np.array([(Rk(k)*R0.inv()).as_rotvec() for k in views]); 
E=np.array([D[eix[e]] for e in edges]); es=np.maximum(np.abs(E).max((1,2,3))/127,1e-4); E8=np.round(E/es[:,None,None,None]).astype(np.int8)
jpg=lambda im,q_:cv2.imencode('.jpg',im[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q_,cv2.IMWRITE_JPEG_OPTIMIZE,1])[1].tobytes()
hi=[jpg(np.array(V9[k]),Q) for k in views]; lo=[jpg(cv2.resize(np.array(V5[k]),(400,225),interpolation=cv2.INTER_AREA),78) for k in views]
def index(bl): 
    o=[0]
    for b in bl: o.append(o[-1]+len(b))
    return o
z=lambda a:gzip.compress(a.tobytes(),9,mtime=0)
seg={'edges':z(E8),'masks':z(ML),'sway':z(np.round(S/ss).astype(np.int8)),'yard':jpg(at,88),'lo':b''.join(lo)}
head={'v':1,'size':[1600,900],'lo_size':[400,225],'pts':pts,'tri':T,'views':len(views),'hub':vi[0],'edges':[[vi[a],vi[b],round(float(s),6)] for (a,b),s in zip(edges,es)],'field':[96,54],'mask':[120,68],
 'rot':q.round(5).tolist(),'focal':float(f)/960,'loop':{'n':L,'fps':15,'sway':[48,27],'sway_scale':float(ss),'yard':{'cols':cols,'rows':rows,'rect':[x0/960,y0/540,cw/960,ch/540],'gain':.5}},
 'lo_index':index(lo),'hi_index':index(hi),'real':[N[k][2]=='real' for k in views],'seg':{}}
o=0
for k,b in seg.items(): head['seg'][k]=[o,len(b)]; o+=len(b)
h=json.dumps(head,separators=(',',':')).encode(); h+=b' '*((-len(h)-4)%4)
files={'core':struct.pack('<I',len(h))+h+b''.join(seg.values()),'views':b''.join(hi)}; man={}
for k,b in files.items(): fn=f'window.{k}.bin'; open(OUT+fn,'wb').write(b); man[k]={'url':'look/'+fn,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}

import shutil
for k,src,fn in (('walk','walk_web.mp4','window.walk.bin'),('sound','walk.m4a','window.sound.bin')): shutil.copy(src,OUT+fn); b=open(src,'rb').read(); man[k]={'url':'look/'+fn,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
au=json.load(open('walk_audio.json'))
json.dump({'id':'window','beat':'window','to':'zoey','start':[-0.2003,-10.7087],'speed':[78,50],'files':man,'walk':{'from':json.load(open('rail.json'))['P0'],'via':[[-16,-10.4,-20.5,-12],[-1.5,-90,0,-9]],'scripted':[[5.07,7.27]],'quiet':au['quiet']}},open('/home/claude/playback/web/data/lookfield.json','w'),indent=1); print({k:len(b)//1024 for k,b in seg.items()},{k:round(len(b)/1048576,1) for k,b in files.items()},'views',len(views),'tris',len(T),'edges',len(edges))
cv2.imwrite('ml.jpg',np.vstack([np.hstack([np.dstack([m[...,1],m[...,1]*0,m[...,0]]) for m in ML[i:i+12]]) for i in range(0,144,12)]))
