# a new texture layout: big where the recordings are sharp and the player can look, tiny where nobody ever sees it
import sys; sys.path.insert(0,'/tmp/g'); W_='/tmp/g/w'; import numpy as np,cv2,subprocess,json; from frames2 import CAM,FR; from ov2 import mesh
mesh(); m=dict(np.load(W_+'/cell.npz',allow_pickle=True)); P=m['pos'].astype(np.float64); uv=m['uv'].astype(np.float64); part=m['part']; parts=[str(q) for q in m['parts']]; T=len(P); A=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2
def run(C,o): F=open(W_+'/vc.bin','wb'); np.array([len(C)],np.int32).tofile(F); np.array(C,np.float32).tofile(F); F.close(); subprocess.run(['/tmp/g/vis',W_+'/mesh.bin',W_+'/vc.bin',o],check=True); return np.fromfile(o,np.float32).reshape(-1,2)
rec=run([np.r_[CAM[k][0].ravel(),CAM[k][1],CAM[k][2]*960,960,540] for k in FR],W_+'/vr.f32')[:,0]*(1600/960)
rng=np.random.default_rng(3); solid=[[3.7,18.5,0,25.6],[27.4,41.9,0,25.6],[51.1,65.6,0,25.6],[-17.3,-9.9,12.8,31],[1,3.4,42.8,64.3],[-9.8,-4.6,57,64.3],[30,45.8,36,51.8]]; C=[]
while len(C)<70*6:
    x,y,z=rng.uniform(-15.6,66),rng.choice([1.8,1.8,-6,6.,11]),rng.uniform(3,62.4)
    if any(a<x<b and c<z<d for a,b,c,d in solid): continue
    for F_,U in (((0,0,-1),(0,1,0)),((0,0,1),(0,1,0)),((1,0,0),(0,1,0)),((-1,0,0),(0,1,0)),((0,1,0),(0,0,1)),((0,-1,0),(0,0,1))): F_=np.array(F_,float); U=np.array(U,float); r=np.cross(F_,U); R=np.stack([r,-U,F_]); C.append(np.r_[R.ravel(),-R@[x,y,z],320.,640,640])
pl=run(C,W_+'/vp.f32')[:,1]
# islands: triangles of one part that share an edge on the sheet
key=np.round(uv*2e5).astype(np.int64); vid=np.unique(np.c_[np.repeat(part,3),key.reshape(-1,2)],axis=0,return_inverse=True)[1].reshape(-1,3); par=np.arange(vid.max()+1)
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
e=np.concatenate([vid[:,[0,1]],vid[:,[1,2]]]); _,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(vid.max()+1,)*2),directed=False); isl=lab[vid[:,0]]; nI=isl.max()+1; aI=np.bincount(isl,A,nI)
seen=np.bincount(isl,A*(rec>4),nI)/np.maximum(aI,1e-9); vp=np.bincount(isl,A*(pl>0),nI)/np.maximum(aI,1e-9); npv=np.zeros(nI); np.maximum.at(npv,isl,pl); res=np.zeros(nI); o=np.argsort(rec)
for i in np.argsort(isl): pass
srt=np.lexsort((rec,isl)); b=np.searchsorted(isl[srt],np.arange(nI)); q=np.searchsorted(isl[srt],np.arange(nI),side='right'); res=np.array([np.quantile(rec[srt[x:y]],.85) if y>x else 0 for x,y in zip(b,q)]); pI=np.zeros(nI,int); pI[isl]=part
nm=np.array(parts)[pI]; boost=np.ones(nI)
for w,k in (('towel',1.25),('table',1.15),('stool',1.1),('b0 blanket',1.1),('floor',.8),('ceiling',.25),('trees',.3),('wall',.9),('lamp',.5),('storage',.6),('clog',1.2),('bag',1.2),('photo',1.3),('drawing',1.3),('letter',1.3),('poster',1.2),('curtain',.8),('base',.6),('b0 mattress',.7),('b1 mattress',.6),('b2 mattress',.6)): boost[np.char.startswith(nm.astype(str),w)]*=k
D=np.where((npv<=1)&(vp<.05),3.,np.where(seen>.02,np.clip(res,9,72)*(.55+.45*np.minimum(1,seen*1.5)),13.))*boost; D=np.where((npv<=1)&(vp<.05),2.5,D)
print('islands',nI,'never seen',((npv<=1)&(vp<.05)).sum(),'recorded',(seen>.02).sum(),'wanted texels %.1fM'%((aI*D*D).sum()/1e6))
# turn each island to its narrowest box, scale, pack on shelves
N=4096; M=3; g=np.argsort(isl,kind='stable'); st=np.searchsorted(isl[g],np.arange(nI+1)); U=np.zeros_like(uv); box=np.zeros((nI,2)); cr=lambda a,b: a[:,0]*b[:,1]-a[:,1]*b[:,0]; aU=np.abs(cr(uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]))/2; aUI=np.bincount(isl,aU,nI)
for i in range(nI):
    t=g[st[i]:st[i+1]]; p=uv[t].reshape(-1,2); s=np.sqrt(aI[i]/max(aUI[i],1e-14)); p=(p-p.mean(0))*s; (_,(w,h),an)=cv2.minAreaRect(p.astype(np.float32)); a=np.radians(an); R=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]); p=p@R.T; 
    if np.ptp(p[:,0])<np.ptp(p[:,1]): p=np.c_[-p[:,1],p[:,0]]
    p-=p.min(0); U[t]=p.reshape(-1,3,2); box[i]=p.max(0)
def pack(k):
    B=np.ceil(box*(D*k)[:,None])+2*M; B[:,0]=np.minimum(B[:,0],N); o=np.lexsort((-B[:,0],-B[:,1])); pos=np.zeros((nI,2)); 
    # skyline by shelves; short pieces fill the ends of earlier shelves
    sh=[]; y=0
    for i in o:
        w,h=B[i]; done=False
        for s in sh[-60:]:
            if N-s[1]>=w and s[2]>=h: pos[i]=(s[1],s[0]); s[1]+=w; done=True; break
        if not done: sh.append([y,w,h]); pos[i]=(0,y); y+=h
    return y,pos
lo,hi=.3,3.
for _ in range(16):
    k=(lo+hi)/2; y,pos=pack(k)
    if y<=N: lo=k
    else: hi=k
y,pos=pack(lo); print('scale %.2f'%lo,'height',y); out=np.zeros_like(uv)
sc=D*lo; out=(U*sc[isl][:,None,None]+pos[isl][:,None]+M)/N; 
print('sheet used',float((np.abs(cr(out[:,1]-out[:,0],out[:,2]-out[:,0]))/2).sum())); m['uv']=np.dstack([out[...,0],1-out[...,1]]).astype(np.float32) if False else out.astype(np.float32); np.savez(W_+'/cell.npz',**m); np.save(W_+'/uv.npy',m['uv']); mesh()
for w in ('towel 11 a','table','floor','wall back','b1 front top','b1 blanket','wall window','desk top','stool0','clog 11a'): i=(nm==w); print(w,[(round(float(sc[j]),1),round(float(seen[j]),2)) for j in np.flatnonzero(i)[np.argsort(-aI[i])][:2]])
import textwrap; open(W_+'/setuv.py','w').write(textwrap.dedent('''
import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath='/tmp/g/w/cell.blend'); me=bpy.data.objects['cell'].data; u=np.load('/tmp/g/w/uv.npy').reshape(-1).astype(np.float32); assert len(me.loops)*2==len(u); me.uv_layers[0].data.foreach_set('uv',u); bpy.ops.wm.save_mainfile()
''')); subprocess.run(['python3',W_+'/setuv.py'],check=True,stdout=subprocess.DEVNULL)
