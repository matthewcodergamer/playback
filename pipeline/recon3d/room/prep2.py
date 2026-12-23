# depth, masks and cameras for the whole cell, in true room axes
import sys,numpy as np,cv2,pycolmap,onnxruntime as ort
from scipy.interpolate import RBFInterpolator
d=np.load('/tmp/c/room.npz'); N=np.load('/tmp/c/true.npz')['N']; K=[int(k) for k in d['id']]; R=np.array([r@N.T for r in d['R']]); t=d['t']; fo=d['f']; rec=pycolmap.Reconstruction('/tmp/c/out3/0'); G,s,sh=d['G'],float(d['s']),d['sh']; F=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); z=np.load('/tmp/c/people.npz'); PM={int(k):m for k,m in zip(z['k'],np.unpackbits(z['m'])[:len(z['k'])*540*960].reshape(-1,540,960))}
P3={k:((G@p.xyz)*s+sh)@N.T for k,p in rec.points3D.items()}; TL={k:p.track.length() for k,p in rec.points3D.items()}; ims={int(i.name[:4]):i for i in rec.images.values()}
w=np.load('/tmp/h/w/window.npz'); a=np.load('/tmp/h/w/axes.npz'); QT=((w['Q']-a['O'])@a['B'].T)@N.T; HT=N@np.array([-1.8,1.15,4.7]); np.savez('/tmp/c/win.npz',Q=QT,H=HT); print('head',HT.round(2)); S=ort.InferenceSession('/tmp/h/depth_anything_v2_vits.onnx',providers=['CPUExecutionProvider']); rng=np.random.default_rng(0); ID=[];OK=[];GL=[];E=[]; el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); WH=np.unpackbits(np.load('/tmp/h/w/who.npy'))[:115*540*960].reshape(115,540,960); wi=list(np.load('/tmp/h/w/prep.npz')['id'])
for j,k in enumerate(K):
    img=np.array(F[k]); f=fo[j]; x=cv2.resize(img,(518,518),interpolation=cv2.INTER_AREA).astype(np.float32)/255; o=S.run(None,{'l_x_':((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)})[0].squeeze(); D=cv2.resize(o,(960,540),interpolation=cv2.INTER_CUBIC)
    who=PM[k].copy()
    if k in wi and k<700: who|=cv2.dilate(WH[wi.index(k)],el(7))
    q=(R[j]@QT.T).T+t[j]; gl=np.zeros((540,960),np.uint8)
    if (q[:,2]>.5).all(): cv2.fillPoly(gl,[np.int32(np.round((q[:,:2]/q[:,2:]*f+[480,270])*16))],1,cv2.LINE_8,4)
    ok=1-np.clip(who,0,1); 
    if 350<=k<=600: ok[134:194,6:172]=0
    if 735<=k<=940: ok[430:462,250:720]=0
    if k>=984: ok[108:166,0:236]=0
    pts=[(p.xy,P3[p.point3D_id]) for p in ims[k].points2D if p.has_point3D() and TL[p.point3D_id]>=4]; uv=np.array([u for u,_ in pts]); X=(R[j]@np.array([v for _,v in pts]).T).T+t[j]; bad=cv2.dilate(gl,el(4)); ui=np.clip(uv.astype(int),0,[959,539]); g=(X[:,2]>.5)&(ok[ui[:,1],ui[:,0]]>0)&(bad[ui[:,1],ui[:,0]]==0); uv,X=uv[g],X[g]; y=1/X[:,2]; v=cv2.remap(D,uv[:,0].astype(np.float32)[None],uv[:,1].astype(np.float32)[None],cv2.INTER_LINEAR)[0]; hold=rng.random(len(y))<.2
    vv,yy=v[~hold],y[~hold]; bw=1+2*(vv>np.median(vv)+1)
    if k<=735: hx=R[j]@HT+t[j]; hu=(hx[:2]/hx[2]*f+[480,270]).astype(int); n=int(len(vv)*.35); vv=np.r_[vv,np.full(n,np.median(D[max(0,hu[1]-25):hu[1]+25,hu[0]-25:hu[0]+25]))]; yy=np.r_[yy,np.full(n,1/(hx[2]-1.05))]; bw=np.r_[bw,np.ones(n)]
    A=np.c_[vv,np.ones(len(vv))]; W=np.ones(len(vv))
    for _ in range(40): c=np.linalg.lstsq(A*(W*bw)[:,None],yy*W*bw,rcond=None)[0]; r=np.abs(A@c-yy); W=1/np.sqrt(1+(r/(1.5*max(np.median(r),.0015)))**2)
    r=y-(c[0]*v+c[1]); gd=~hold&(np.abs(r)<max(5*np.median(np.abs(r)),.01)); rb=RBFInterpolator(uv[gd]/540,r[gd],smoothing=.2,kernel='thin_plate_spline',neighbors=60); gx,gy=np.meshgrid(np.linspace(0,959,33),np.linspace(0,539,19)); lim=max(3.5*np.median(np.abs(r[gd])),.003); C=np.clip(rb(np.c_[gx.ravel(),gy.ravel()]/540).reshape(19,33).astype(np.float32),-lim,lim); inv=c[0]*D+c[1]+cv2.resize(C,(960,540),interpolation=cv2.INTER_CUBIC); inv=np.clip(inv,1/110,1/1.2)
    e=np.abs(1/cv2.remap(inv.astype(np.float32),uv[:,0].astype(np.float32)[None],uv[:,1].astype(np.float32)[None],cv2.INTER_LINEAR)[0]/X[:,2]-1)[hold]; E+=list(e); ID.append(inv.astype(np.float32)); OK.append(ok.astype(np.uint8)); GL.append(gl)
print('kept-out depth error median %.1f%%, 90%% within %.1f%%'%(np.median(E)*100,np.percentile(E,90)*100)); np.save('/tmp/c/inv.npy',np.array(ID)); np.save('/tmp/c/ok.npy',np.array(OK)); np.save('/tmp/c/gl.npy',np.array(GL)); np.savez('/tmp/c/cams.npz',id=K,R=R,t=t,f=fo)
