# every usable picture drawn again with our Lucia in it (small list -> /tmp/p/q/*.jpg)
import sys,json,asyncio,numpy as np,os; sys.path.insert(0,'/tmp/h'); import shot
os.makedirs('/tmp/p/q',exist_ok=True); Z=np.load('/tmp/p/inroom.npz'); P=np.load('/tmp/p/placed.npz'); n=P['n'].tolist(); R,t=Z['R'][P['i']],Z['t'][P['i']]; J=[];N=[]
lim=float(sys.argv[1]) if len(sys.argv)>1 else 6; only=sys.argv[2].split(',') if len(sys.argv)>2 else None; last=None
for i in range(len(n)):
    if P['cost'][i]>lim or (only and n[i] not in only): continue
    x,z,h=P['p'][i]
    if not(-17<x<67 and 0<z<64): continue
    if not only and last is not None and np.hypot(x-last[0],z-last[1])<.35 and abs(h-last[2])<.12: continue
    last=(x,z,h); F=R[i][2]; C=-R[i].T@t[i]; J.append(dict(view=dict(c=[float(v) for v in C],yaw=float(np.degrees(np.arctan2(F[0],-F[2]))),pitch=float(np.degrees(np.arcsin(F[1])))),who=dict(x=float(x+.93),z=float(z-5.24),h=float(np.degrees(h)-16),room=1,far=1),turn=0,time=2)); N.append(i)
print(len(J)); np.save('/tmp/p/q/idx.npy',N); asyncio.run(shot.main(J,'/tmp/p/q/%03d.jpg',1600,900))
