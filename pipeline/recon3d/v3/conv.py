import numpy as np,pycolmap,glob
d=np.load('/tmp/c/room.npz'); N=np.load('/tmp/c/true.npz')['N']; G,s,sh=d['G'],float(d['s']),d['sh']; M=N@G; rec=pycolmap.Reconstruction('/tmp/g/sfm/out' if glob.glob('/tmp/g/sfm/out/images.bin') else '/tmp/g/sfm/out/0'); c=np.load('/tmp/c/cams.npz'); I=list(c['id']); n=[];R=[];t=[];f=[]; e=[]
for im in rec.images.values():
    if not im.has_pose: continue
    T=im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world; r=T.rotation.matrix(); C=-r.T@T.translation; Cw=N@(s*G@C+sh); Rw=r@M.T; q=im.name[:-4]; cam=rec.cameras[im.camera_id]
    if q.isdigit():
        if int(q) in I: j=I.index(int(q)); e.append((np.linalg.norm(-c['R'][j].T@c['t'][j]-Cw),np.degrees(np.arccos(np.clip((np.trace(c['R'][j]@Rw.T)-1)/2,-1,1)))))
        continue
    n.append(q);R.append(Rw);t.append(-Rw@Cw);f.append(cam.params[0]/cam.width)
e=np.array(e); print('old frames moved by',np.median(e,0),e.max(0)); o=np.argsort(n); np.savez('/tmp/g/new.npz',n=np.array(n)[o],R=np.array(R)[o],t=np.array(t)[o],f=np.array(f)[o]); print(len(n)); C=np.array([-a.T@b for a,b in zip(R,t)])[o]; nn=np.array(n)[o]
for i in range(0,len(nn),6): F=np.array(R)[o][i][2]; print(nn[i],C[i].round(1),'yaw %.0f pitch %.0f'%(np.degrees(np.arctan2(F[0],-F[2])),np.degrees(np.arcsin(F[1]))))
P=np.array([p.xyz for p in rec.points3D.values()]); L=np.array([p.track.length() for p in rec.points3D.values()]); er=np.array([p.error for p in rec.points3D.values()]); col=np.array([p.color for p in rec.points3D.values()]); g=(L>=4)&(er<1.5); P=(P[g]@G.T*s+sh)@N.T; np.savez('/tmp/g/pts.npz',P=P,c=col[g],L=L[g]); print('points',len(P))
