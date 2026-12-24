import numpy as np,json,sys; from moc import load
from scipy.spatial.transform import Rotation as Ro, Slerp
def cycle(f,verbose=1):
    nm,par,G,P,dt=load(f); I=nm.index; T0=G[0]; D=G@np.transpose(T0,(0,2,1))[None]           # turn of every bone since the T-pose, in the room
    hip=P[:,0]; sz=P[0,I('Hips'),1]-min(P[0,I('LeftFoot'),1],P[0,I('RightFoot'),1]); H=np.zeros(len(hip)); w=int(.6/dt); 
    path=hip[:,[0,2]]; k=np.ones(w)/w; sm=np.c_[np.convolve(np.pad(path[:,0],w,'edge'),k,'same')[w:-w],np.convolve(np.pad(path[:,1],w,'edge'),k,'same')[w:-w]]; vel=np.gradient(sm,axis=0)/dt; sp=np.linalg.norm(vel,axis=1)/sz
    out=[]
    for side in('Right','Left'):
        ft=P[:,I(side+'Foot')]-hip; hd=vel/np.maximum(np.linalg.norm(vel,axis=1),1e-6)[:,None]; fw=ft[:,0]*hd[:,0]+ft[:,2]*hd[:,1]; mv=sp>.35*np.percentile(sp,90)
        pk=[i for i in range(20,len(fw)-20) if mv[i] and fw[i]==fw[i-20:i+21].max() and fw[i]>0]
        out.append(pk)
    if verbose: print(f,'heel strikes R',out[0],'L',out[1],'periods',np.round(np.diff(out[0])*dt,2),'speed',[round(float(sp[a:b].mean()),2) for a,b in zip(out[0],out[0][1:])],'leg %.1f'%sz)
    return nm,G,P,dt,D,out,vel,sz
if __name__=='__main__':
    for f in sys.argv[1:]: cycle(f)
