import sys; sys.path[:0]=['/tmp/rife','/tmp/f']
import numpy as np, cv2, json, time; from rife import synth; from hud4 import clean
z=np.load('campath.npz'); fr=z['fr']; P=z['P']; pose={int(a):b for a,b in zip(fr,P)}
def nearest(rng,yaw=None,pitch=None): 
    k=0 if yaw is not None else 1; v=yaw if yaw is not None else pitch
    return min(rng,key=lambda i:abs(pose[i][k]-v))
B=range(186,322); C=range(346,520); L=range(650,691); I=range(690,723); Fc=range(576,651)
cache={}
def img(i):
    if i not in cache: im=clean(i); cache[i]=(im,cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA))
    return cache[i]
nodes=[]   # (yaw,pitch,kind,a,b,t)
def real(i): 
    if not any(n[2]=='real' and n[3]==i for n in nodes): nodes.append((*pose[i],'real',i,i,0.))
def between(a,b,step=2.9,ends=True):
    n=int(np.ceil(np.hypot(*(pose[a]-pose[b]))/step)); 
    if ends: real(a); real(b)
    for k in range(1,n): t=k/n; nodes.append((*(pose[a]*(1-t)+pose[b]*t),'mid',a,b,t))
real(120)
for y in np.arange(0,53,2.0):              # upper pass over middle pass
    a=120 if y==0 else nearest(B,yaw=y); between(a,nearest(C,yaw=y))
for i in (322,330,338): real(i)            # far right end
for y in np.arange(-25,0,2.0): real(nearest(C,yaw=y))
for p in np.arange(6,-18.1,-2.5):          # left column, real footage top to bottom
    i=nearest(Fc,pitch=p)
    if abs(pose[i][1]+10.7)>1.1: real(i)
for y in (-3.0,-6.0,-9.0): between(120,nearest(C,yaw=y),2.9)
for p,y in ((6.,-15.5),(3.,-13.),(-1.,-13.),(-5.,-15.)): between(nearest(Fc,pitch=p),nearest(C,yaw=y),2.9)
for y in np.arange(-18,16.1,2.2): between(nearest(C,yaw=y),nearest(L,yaw=y),3.0)
for i in (690,694): real(i)
for y in (18.,21.): between(nearest(C,yaw=y),694,3.0)   # lower right edge; later frames of this pass have Lucia in another posture
# thin out near-duplicates
keep=[]
for n in sorted(nodes,key=lambda n:(n[2]!='real')):
    if n[2]=='real' and n[3] in (120,): keep.append(n); continue
    if all(np.hypot((n[0]-m[0])*0.95,n[1]-m[1])>1.15 for m in keep): keep.append(n)
nodes=keep; print('views',len(nodes),'real',sum(n[2]=='real' for n in nodes))
if __name__=='__main__':
    t0=time.time(); N=len(nodes); V9=np.lib.format.open_memmap('v900.npy','w+',np.uint8,(N,900,1600,3)); V5=np.zeros((N,540,960,3),np.uint8)
    for k,(y,p,kind,a,b,t) in enumerate(nodes):
        if kind=='real': V9[k],V5[k]=img(a)
        else:
            A,a5=img(a); Bb,b5=img(b); V9[k]=synth(A,Bb,a5,b5,t,0.5); V5[k]=cv2.resize(V9[k],(960,540),interpolation=cv2.INTER_AREA)
        if len(cache)>60: cache.clear()
    np.save('v540.npy',V5); json.dump([(float(y),float(p),k,int(a),int(b),float(t)) for y,p,k,a,b,t in nodes],open('nodes.json','w')); print('%.0fs'%(time.time()-t0))
    from scipy.spatial import Delaunay
    X=np.array([n[:2] for n in nodes]); tri=Delaunay(X).simplices
    im=np.full((760,1700,3),255,np.uint8); f=lambda q:(int((q[0]+30)*19),int((9-q[1])*21))
    for s in tri: cv2.polylines(im,[np.array([f(X[i]) for i in s])],True,(200,200,200),1,cv2.LINE_AA)
    for k,n in enumerate(nodes): cv2.circle(im,f(n),5,(0,140,0) if n[2]=='real' else (0,120,255),-1); cv2.putText(im,str(k),(f(n)[0]+4,f(n)[1]-4),0,.35,(0,0,0),1)
    cv2.imwrite('nodes.png',im)
