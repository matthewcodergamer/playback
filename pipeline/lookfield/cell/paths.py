# look-around strips: recorded frames of one camera turn, ordered by angle, with a motion field between neighbours
import sys,json,struct,gzip,hashlib; sys.path[:0]=['/tmp/g','/tmp/f','/tmp/rife']; import numpy as np,cv2; from src import *; from rife import flows; from rembg import new_session,remove
OUT='/home/claude/playback/web/look/'; Yw=np.load('/tmp/g/yaw.npy',allow_pickle=True).item(); ses=new_session('u2net_human_seg')
def pick(k,t0,t1,step,off,x0=None):
    I,y=Yw[k]; m=[(int(i),float(v)) for i,v in zip(I,y) if t0<=tm(k,i)<=t1]; o=[m[0]]
    for i,v in m[1:]:
        if abs(v-o[-1][1])>=step: o.append((i,v))
    if o[-1][0]!=m[-1][0] and abs(m[-1][1]-o[-1][1])>.6: o.append(m[-1])
    return [(k,i,v+off) for i,v in o]
S={'table':pick('s1',565.45,566.80,1.6,43.)+[('s1',idx('s1',568.),0.)]+pick('s1',568.05,568.45,1.6,43.),
   'yolanda':[(k,i,x-1.5) for k,i,x in pick('b',453.75,454.66,1.6,0.)]+[('a4',idx('a4',665.2),0.)]+[(k,i,x+1.) for k,i,x in pick('b',455.6,456.98,1.6,0.)]}
def person(img):
    m=np.array(remove(Image.fromarray(img),session=ses,only_mask=True))>110; c,l,st,ce=cv2.connectedComponentsWithStats(m.astype(np.uint8)); best=None
    for q in range(1,c):
        if st[q][4]>9000 and st[q][0]<330 and (best is None or abs(ce[q][0]-250)+.2*abs(ce[q][1]-400)<best[0]): best=(abs(ce[q][0]-250)+.2*abs(ce[q][1]-400),q)
    L=(l==best[1]) if best else np.zeros_like(m); return L,m&~L
man={}; ALT={'yolanda':('a1',idx('a1',621.97))}      # the same spot a moment earlier, before the talk moved the camera a little
for name,V in S.items():
    V=sorted(V,key=lambda v:v[2]); dd=[V[0]]
    for v in V[1:]:
        if v[2]-dd[-1][2]>.35: dd.append(v)
        elif v[2]==0: dd[-1]=v
    V=dd; ims=[]
    for k,i,x in V: o=F(k,i); ims.append(sub(o.copy()) if k=='b' and tm(k,i)<458.7 else o)
    mid=[v[2] for v in V].index(0.); alt=ALT.get(name)
    if alt: ims.append(F(*alt))
    print(name,'views',len(V),[round(v[2],1) for v in V])
    L=[];N=[]
    for o in ims: a,b=person(lo(o)); L.append(a); N.append(b)
    ML=[]
    for j in range(len(ims)):
        nb=range(max(0,j-2),min(len(V),j+3)) if j<len(V) else [j]; l=(np.mean([L[q] for q in nb],0)>.5)|(L[j]&(np.mean([L[q] for q in nb],0)>.3)); l=cv2.morphologyEx(l.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((21,21))); r=(N[j]&(l==0)).astype(np.uint8)
        ML.append(np.dstack([cv2.resize(cv2.GaussianBlur(cv2.dilate(z,np.ones((9,9)))*255,(0,0),9),(120,68),interpolation=cv2.INTER_AREA) for z in (l,r)]))
    ML=np.array(ML,np.uint8); D=[]
    for a_,b_ in [(j,j+1) for j in range(len(V)-1)]+([(len(V),mid)] if alt else []): fl,_=flows(lo(ims[a_]),lo(ims[b_]),.5,.5); d=fl[:2]-fl[2:4]; D.append(np.dstack([cv2.resize(z,(96,54),interpolation=cv2.INTER_AREA) for z in d]))
    D=np.array(D); es=np.maximum(np.abs(D).max((1,2,3))/127,1e-4); E8=np.round(D/es[:,None,None,None]).astype(np.int8); print('largest shift between neighbours %.0f px'%np.abs(D).max())
    jpg=lambda im,q:cv2.imencode('.jpg',im[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_OPTIMIZE,1])[1].tobytes(); hi=[jpg(o,82) for o in ims]; lw=[jpg(cv2.resize(o,(400,225),interpolation=cv2.INTER_AREA),78) for o in ims]
    def index(bl):
        o=[0]
        for b in bl: o.append(o[-1]+len(b))
        return o
    z=lambda a:gzip.compress(a.tobytes(),9,mtime=0); seg={'edges':z(E8),'masks':z(ML),'lo':b''.join(lw)}
    head={'v':1,'strip':True,'size':[1600,900],'lo_size':[400,225],'x':[round(v[2],3) for v in V],'views':len(ims),'mid':mid,'alt':len(V) if alt else None,'edges':[[j,j+1,round(float(e),6)] for j,e in enumerate(es)],'field':[96,54],'mask':[120,68],'lo_index':index(lw),'hi_index':index(hi),'seg':{}}
    o=0
    for k,b in seg.items(): head['seg'][k]=[o,len(b)]; o+=len(b)
    h=json.dumps(head,separators=(',',':')).encode(); h+=b' '*((-len(h)-4)%4)
    for k,b in (('core',struct.pack('<I',len(h))+h+b''.join(seg.values())),('views',b''.join(hi))): fn=f'cell.{name}.{k}.bin'; open(OUT+fn,'wb').write(b); man[f'{name}_{k}']={'url':'look/'+fn,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
    print({k:round(v['bytes']/1048576,1) for k,v in man.items()})
    T=[cv2.resize(ims[j],(320,180),interpolation=cv2.INTER_AREA)//2+np.dstack([cv2.resize(ML[j][...,0],(320,180))//2,cv2.resize(ML[j][...,1],(320,180))//2,np.zeros((180,320),np.uint8)]) for j in np.linspace(0,len(V)-1,10).astype(int)]
    cv2.imwrite(f'/tmp/g/strip_{name}.jpg',np.vstack([np.hstack(T[:5]),np.hstack(T[5:])])[...,::-1])
json.dump(man,open('/tmp/g/man_paths.json','w'),indent=1)
