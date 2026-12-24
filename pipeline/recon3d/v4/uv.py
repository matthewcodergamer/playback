# uv.py: two sheets of 4096. B holds the four walls, floor and ceiling laid flat; A (and what is left of B) everything else, sharp where the recordings are sharp
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; import subprocess
m=dict(np.load('/tmp/v4/geo.npz',allow_pickle=True)); P=m['pos'].astype(np.float64); nor=m['nor']; uv=m['uv'].astype(np.float64).copy(); part=m['part']; PN=[str(q) for q in m['parts']]; old=m['old']; piece=m['piece']; T=len(P); FN=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); A=np.linalg.norm(FN,axis=1)/2; FN/=2*A[:,None]+1e-12
SHELL={'back':dict(ax=2,parts=('wall back',),o=(0,0),S=30,u=(-17.35,67.85),v=(-14.65,14.6)),'win':dict(ax=2,parts=('wall window','wall window b','wall window c'),o=(0,878),S=28,u=(-17.35,67.85),v=(-14.65,14.6)),'left':dict(ax=0,parts=('wall left',),o=(0,1698),S=30,u=(0.,64.3),v=(-14.65,14.6)),'end':dict(ax=0,parts=('wall end',),o=(1932,1698),S=30,u=(0.,64.3),v=(-14.65,14.6)),'floor':dict(ax=1,parts=('floor',),o=(0,2577),S=23.7,u=(-17.35,67.85),v=(.2,64.25)),'ceiling':dict(ax=1,parts=('ceiling',),o=(2560,0),S=10,u=(-17.35,67.85),v=(.2,64.25)),'artL':dict(ax=0,parts=('art left',),o=(2024,2580),S=64,u=(15.86,30.64),v=(-4.34,6.34)),'artE':dict(ax=0,parts=('art end',),o=(2974,2580),S=54,u=(56.20,62.56),v=(-2.08,5.58)),'artK':dict(ax=0,parts=('art bunk',),o=(3412,4),S=44,u=(6.36,21.18),v=(2.14,11.08)),'artB':dict(ax=2,parts=('art back',),o=(3322,2580),S=40,u=(46.26,65.44),v=(-4.24,4.04))}
import cards; CS={n:dict(ax=2,parts=(n,),o=c['o'],S=c['S'],u=c['box'][:2],v=c['box'][2:]) for n,c in cards.CARD.items()}; ALL={**SHELL,**CS}
N=4096; out=np.zeros((T,3,2)); sheet=np.full(T,-1); shell=np.full(T,-1)
for si,(n,s) in enumerate(ALL.items()):
    k=np.isin(part,[PN.index(q) for q in s['parts']])&(np.abs(FN[:,s['ax']])>.75); ua,va=(0,1) if s['ax']==2 else (2,1) if s['ax']==0 else (0,2); q=P[k]; out[k]=np.dstack([(q[...,ua]-s['u'][0])*s['S']+s['o'][0],((s['v'][1]-q[...,va]) if s['ax']!=1 else (q[...,va]-s['v'][0]))*s['S']+s['o'][1]]); sheet[k]=1; shell[k]=si; s['box']=[s['o'][0],s['o'][1],s['o'][0]+(s['u'][1]-s['u'][0])*s['S'],s['o'][1]+(s['v'][1]-s['v'][0])*s['S']]; print(n,int(k.sum()),np.round(s['box']))
rest=sheet<0
# islands among the rest
key=np.round(uv*np.where(old,2e5,2e3)[:,None,None]).astype(np.int64); grp=np.where(old,part,10000+piece); vid=np.unique(np.c_[np.repeat(grp,3),key.reshape(-1,2)],axis=0,return_inverse=True)[1].reshape(-1,3)
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
e=np.concatenate([vid[:,[0,1]],vid[:,[1,2]]]); _,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(vid.max()+1,)*2),directed=False); isl=np.unique(lab[vid[:,0]],return_inverse=True)[1]; nI=isl.max()+1
# what can ever be seen while walking, and how sharply each piece was filmed
f=open('/tmp/v4/vm.bin','wb'); np.array([T],np.int32).tofile(f); np.concatenate([P,nor,uv],2).astype(np.float32).tofile(f); part.astype(np.int32).tofile(f); f.close()
def run(C,o): F=open('/tmp/v4/vc.bin','wb'); np.array([len(C)],np.int32).tofile(F); np.array(C,np.float32).tofile(F); F.close(); subprocess.run(['/tmp/g/vis','/tmp/v4/vm.bin','/tmp/v4/vc.bin',o],check=True); return np.fromfile(o,np.float32).reshape(-1,2)
import os
if not os.path.exists('/tmp/v4/vis.npz') or np.load('/tmp/v4/vis.npz')['n']!=T:
    Z=frames(); rec=run([np.r_[Z['R'][i].ravel(),Z['t'][i],Z['f'][i]*960,960,540] for i in range(len(Z['n']))],'/tmp/v4/vr.f32')[:,0]*(1600/960); rng=np.random.default_rng(3); solid=[[3.7,18.5,0,25.6],[27.4,41.9,0,25.6],[51.1,65.6,0,25.6],[-17.3,-9.9,12.8,31],[1,3.4,42.8,64.3],[-9.8,-4.6,57,64.3],[30,45.8,36,51.8]]; C=[]
    while len(C)<150*6:
        x,y,z=rng.uniform(-15.6,66),rng.choice([1.8,1.8,-6,6.,11,-10]),rng.uniform(2.5,62.8)
        if any(a<x<b and c<z<d for a,b,c,d in solid): continue
        for F_,U in (((0,0,-1),(0,1,0)),((0,0,1),(0,1,0)),((1,0,0),(0,1,0)),((-1,0,0),(0,1,0)),((0,1,0),(0,0,1)),((0,-1,0),(0,0,1))): F_=np.array(F_,float); U=np.array(U,float); r=np.cross(F_,U); R=np.stack([r,-U,F_]); C.append(np.r_[R.ravel(),-R@[x,y,z],400.,800,800])
    pl=run(C,'/tmp/v4/vp.f32')[:,1]; np.savez('/tmp/v4/vis.npz',rec=rec,pl=pl,n=T)
v=np.load('/tmp/v4/vis.npz'); rec,pl=v['rec'],v['pl']
aI=np.bincount(isl,A,nI); npv=np.zeros(nI); np.maximum.at(npv,isl,pl); vp=np.bincount(isl,A*(pl>0),nI)/np.maximum(aI,1e-9); seen=np.bincount(isl,A*(rec>4),nI)/np.maximum(aI,1e-9); srt=np.lexsort((rec,isl)); b=np.searchsorted(isl[srt],np.arange(nI)); q=np.searchsorted(isl[srt],np.arange(nI),side='right'); res=np.array([np.quantile(rec[srt[x:y]],.85) if y>x else 0 for x,y in zip(b,q)]); pI=np.zeros(nI,int); pI[isl]=part; nm=np.array(PN)[pI]; isR=np.zeros(nI,bool); isR[isl[rest]]=True
hid=(npv<1)&isR; drop=hid[isl]&rest; print('islands',isR.sum(),'never seen',hid.sum(),'triangles dropped',drop.sum())
boost=np.ones(nI)
for w,k in (('base',.55),('storage',.6),('lamp',.35),('ceiling vent',.5),('b0 mattress',.7),('b1 mattress',.6),('b2 mattress',.6),('glass',.1),('end pane',.02),('yard',.02),('obs glass',.02),('door glass',.05),('mirror',.4),('curtain back',.6),('panel far',3.2),('clog',1.2),('photo',1.3),('drawing',1.3),('letter',1.3),('poster',1.3),('notes',1.3),('note',1.3),('crossword',1.4),('table',1.15),('bag',.9),('towel',1.),('book',1.2)): boost[np.char.startswith(nm.astype(str),w)]=k
D=np.where(seen>.02,np.clip(res,14,72)*(.55+.45*np.minimum(1,seen*1.5)),17.)*boost; D=np.where(vp<.06,np.minimum(D,8),D); 
g=np.argsort(isl,kind='stable'); st=np.searchsorted(isl[g],np.arange(nI+1)); U=np.zeros_like(uv); box=np.zeros((nI,2)); cr=lambda a,b: a[:,0]*b[:,1]-a[:,1]*b[:,0]; aU=np.abs(cr(uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]))/2; aUI=np.bincount(isl,aU,nI); use=np.flatnonzero(isR&~hid)
for i in use:
    t=g[st[i]:st[i+1]]; p=uv[t].reshape(-1,2); s=np.sqrt(aI[i]/max(aUI[i],1e-14)); p=(p-p.mean(0))*s; (_,(w,h),an)=cv2.minAreaRect(p.astype(np.float32)); a=np.radians(an); R=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]); p=p@R.T
    if np.ptp(p[:,0])<np.ptp(p[:,1]): p=np.c_[-p[:,1],p[:,0]]
    p-=p.min(0); U[t]=p.reshape(-1,3,2); box[i]=p.max(0)
M=3; FREE=[(0,0,0,4096,4096),(1,2560,646,820,228),(1,2390,878,1706,820),(1,2024,3268,2072,612),(1,3584,3884,508,210)]   # sheet, x, y, w, h
def pack(k):
    B=np.ceil(box[use]*(D[use]*k)[:,None])+2*M; o=np.lexsort((-B[:,0],-B[:,1])); pos=np.zeros((len(use),3)); ok=True; left=[ [f,[],0] for f in FREE]
    for i in o:
        w,h=B[i]; done=False
        for f,sh,_ in left:
            for s in sh[-90:]:
                if f[3]-s[1]>=w and s[2]>=h: pos[i]=(f[0],f[1]+s[1],f[2]+s[0]); s[1]+=w; done=True; break
            if done: break
        if not done:
            for L_ in left:
                f,sh,y=L_
                if y+h<=f[4] and w<=f[3]: sh.append([y,w,h]); pos[i]=(f[0],f[1],f[2]+y); L_[2]=y+h; done=True; break
        if not done: return None
    return pos
lo,hi=.2,4.
for _ in range(15):
    k=(lo+hi)/2; r=pack(k)
    if r is not None: lo,best=k,r
    else: hi=k
sc=np.zeros(nI); sc[use]=D[use]*lo; ps=np.zeros((nI,3)); ps[use]=best; r=rest&~drop; out[r]=(U*sc[isl][:,None,None]+ps[isl][:,None,1:]+M)[r]; sheet[r]=ps[isl][r,0].astype(int)
keep=~drop; S1=np.zeros(T); S1[r]=1/sc[isl][r]
for si,s in enumerate(ALL.values()): S1[shell==si]=1/s['S']
np.savez('/tmp/v4/mesh.npz',pos=m['pos'][keep],nor=nor[keep],uv=out[keep].astype(np.float32),olduv=np.where(old[:,None,None],m['uv'],-1)[keep].astype(np.float32),sheet=sheet[keep],shell=shell[keep],part=part[keep],parts=PN,mat=m['mat'][keep],mats=m['mats'],isl=isl[keep],sz=S1[keep].astype(np.float32))
import json; json.dump({k:{a:(list(v) if isinstance(v,tuple) else v) for a,v in s.items()} for k,s in SHELL.items()},open('/tmp/v4/shell.json','w'))
print('scale %.2f'%lo,'kept',keep.sum()); 
for w in ('towel 11 a','table','b1 front top','b1 blanket','desk top','desk side','stool0','clog 11a','door leaf','curtain','panel','panel far','bracket','sink body','toilet','book red','b0 post3','crossword','ew left','obs l'): i=np.flatnonzero((nm==w)&isR); print(w,[(round(float(sc[j]),1),round(float(res[j])),round(float(seen[j]),2)) for j in i[np.argsort(-aI[i])][:2]])
