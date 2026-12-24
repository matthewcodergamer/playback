import sys,json,asyncio,numpy as np; sys.path.insert(0,'/tmp/h'); import shot
Z=np.load('/tmp/p/inroom.npz'); P=np.load('/tmp/p/placed.npz'); n=P['n'].tolist(); R,t=Z['R'][P['i']],Z['t'][P['i']]; f=Z['f'][P['i']]
pick=[int(i) for i in np.argsort(P['cost']) if P['cost'][i]<3.2]; 
# spread over the room
sel=[]; 
for i in sorted(pick,key=lambda i:P['cost'][i]):
    if all(np.hypot(*(P['p'][i][:2]-P['p'][j][:2]))+3*abs(np.angle(np.exp(1j*(P['p'][i][2]-P['p'][j][2]))))>1.4 for j in sel): sel.append(i)
J=[]
for i in sel:
    F=R[i][2]; C=-R[i].T@t[i]; x,z,h=P['p'][i]; J.append(dict(view=dict(c=[float(v) for v in C],yaw=float(np.degrees(np.arctan2(F[0],-F[2]))),pitch=float(np.degrees(np.arcsin(F[1])))),who=dict(x=float(x+.93),z=float(z-5.24),h=float(np.degrees(h)-16),room=1,far=1),turn=0,time=2))
print(len(sel),[n[i] for i in sel]); asyncio.run(shot.main(J,'/tmp/p/r%03d.jpg',1600,900)); np.savez('/tmp/p/sel.npz',sel=sel,n=[n[i] for i in sel])
