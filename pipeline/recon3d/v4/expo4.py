# expo4.py: how bright and how warm the game shows the room, by where you stand and where you look, read off all pictures at once
import sys; sys.path.insert(0,'/tmp/v4'); from coarse import goodframes; import numpy as np,json
Z=goodframes(); G=np.load('/tmp/v4/coarse.npz')['G']; C=np.array([-R.T@t for R,t in zip(Z['R'],Z['t'])]); F=np.array([R[2] for R in Z['R']]); n=[str(k) for k in Z['n']]; base=np.log(np.array(Z['G'],float)); E=base+G; yaw=np.arctan2(F[:,0],-F[:,2])
print('spread of brightness',np.exp(E.mean(1).min()).round(2),np.exp(E.mean(1).max()).round(2))
xs=[-12,8,28,48,64]; zs=[8,22,36,50,61]; ny=16
def at(c,y,k=None):
    d=((C[:,0]-c[0])/9)**2+((C[:,2]-c[1])/9)**2+(2-2*np.cos(yaw-y))/(.34**2); w=np.exp(-.5*d)+1e-5*np.exp(-.02*d)+1e-9/(1+d)
    if k is not None: w[k]=0
    return (E*w[:,None]).sum(0)/w.sum()
r=[]
for i in range(0,len(E),3): k=np.abs(np.arange(len(E))-i)<6; r.append(at((C[i,0],C[i,2]),yaw[i],k)-E[i])
print('left-out error (log)',np.abs(r).mean(0).round(3),'without any model',np.abs(E-np.median(E,0)).mean(0).round(3))
T=[[[np.exp(at((x,z),2*np.pi*a/ny)).round(3).tolist() for a in range(ny)] for z in zs] for x in xs]; J=json.load(open('/home/claude/playback/web/lab/w3d/scene.json')); J['eye']=dict(x=xs,z=zs,n=ny,v=np.array(T).round(3).ravel().tolist()); json.dump(J,open('/home/claude/playback/web/lab/w3d/scene.json','w'),separators=(',',':'))
for c,y in (((-15,34),87),((30,35),-16),((-9,10),147),((12,52),119),((66,42),-84),((48,61),47)): print(c,y,np.exp(at(c,np.radians(y))).round(2))
