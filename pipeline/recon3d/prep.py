# depth for every solved frame: AI depth (relative) fitted to the solved 3D points of that frame, tested on points left out of the fit
import sys; sys.path[:0]=['/tmp/f']; import numpy as np,cv2,pycolmap,onnxruntime as ort,json
from scipy.interpolate import RBFInterpolator
rec=pycolmap.Reconstruction('/tmp/f/sfm/out/0'); A=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); z=np.load('/tmp/f/lucia.npz'); ks=z['ks']; M=np.unpackbits(z['m'])[:len(ks)*540*960].reshape(-1,540,960); S=ort.InferenceSession('/tmp/h/depth_anything_v2_vits.onnx',providers=['CPUExecutionProvider']); cam=list(rec.cameras.values())[0]; f,cx,cy,k1=cam.params
w=np.load('/tmp/h/w/window.npz'); Q=w['Q']; n=w['n']; d=float(w['d'])
P3={k:p.xyz for k,p in rec.points3D.items()}; TL={k:p.track.length() for k,p in rec.points3D.items()}; rng=np.random.default_rng(0); HC=np.array([-6.84,-.73,2.4]); out={'id':[],'R':[],'t':[]}; ID=[];VA=[];IM=[];WN=[];E0=[];E1=[]
for im in sorted(rec.images.values(),key=lambda i:i.name)[::1]:
    i=int(im.name[:4]); T=im.cam_from_world; T=T() if callable(T) else T; R,t=T.rotation.matrix(),np.array(T.translation); img=np.array(A[i]); m=M[list(ks).index(i)]
    x=cv2.resize(img,(518,518),interpolation=cv2.INTER_AREA).astype(np.float32)/255; o=S.run(None,{'l_x_':((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)})[0].squeeze(); D=cv2.resize(o,(960,540),interpolation=cv2.INTER_CUBIC)
    # window opening in this picture
    p=(R@Q.T).T+t; poly=np.zeros((540,960),np.uint8); u=p[:,:2]/p[:,2:]*f+[cx,cy]; cv2.fillPoly(poly,[np.int32(u)],1)
    pts=[(q.xy,P3[q.point3D_id]) for q in im.points2D if q.has_point3D() and TL[q.point3D_id]>=4]; uv=np.array([a for a,_ in pts]); X=(R@np.array([b for _,b in pts]).T).T+t; inside=poly[np.clip(uv[:,1].astype(int),0,539),np.clip(uv[:,0].astype(int),0,959)]>0; ok=(X[:,2]>.5)&~cv2.dilate(m,np.ones((9,9))).astype(bool)[np.clip(uv[:,1].astype(int),0,539),np.clip(uv[:,0].astype(int),0,959)]&~cv2.dilate(poly,np.ones((9,9))).astype(bool)[np.clip(uv[:,1].astype(int),0,539),np.clip(uv[:,0].astype(int),0,959)]
    uv,X=uv[ok],X[ok]; y=1/X[:,2]; v=cv2.remap(D,uv[:,0].astype(np.float32)[None],uv[:,1].astype(np.float32)[None],cv2.INTER_LINEAR)[0]; hold=rng.random(len(y))<.2
    # her head, whose distance is known from where the camera's rays to it cross, holds the near end of the fit
    hx=(R@HC+t); hu=hx[:2]/hx[2]*f+[480,270]; hv=np.median(D[max(0,int(hu[1])-25):int(hu[1])+25,int(hu[0])-25:int(hu[0])+25]); hy=1/(hx[2]-1.05)
    def fit(sel):
        q=int(sel.sum()*.35); vv=np.r_[v[sel],np.full(q,hv)]; yy=np.r_[y[sel],np.full(q,hy)]; bw=np.r_[1+3*(v[sel]>np.median(v)+1),np.ones(q)]; B=np.c_[vv,np.ones(len(vv))]; W=np.ones(len(vv))
        for _ in range(40): c=np.linalg.lstsq(B*(W*bw)[:,None],yy*W*bw,rcond=None)[0]; r=np.abs(B@c-yy); W=1/np.sqrt(1+(r/(1.5*max(np.median(r),.002)))**2)
        return c
    c=fit(~hold); r=y-(c[0]*v+c[1]); good=~hold&(np.abs(r)<4*np.median(np.abs(r[~hold]))+1e-4)
    good&=np.abs(r)<.02; ha=np.array([[hu[0]+a,hu[1]+b] for a in (-40,0,40) for b in (-40,0,40)]); print(i,'fit',c.round(4),'res %.4f'%np.median(np.abs(r)),'head off %.2f units'%(1/(c[0]*hv+c[1])-1/hy)) if len(IM)%6==0 else 0
    rb=RBFInterpolator(np.r_[uv[good],ha]/540,np.r_[r[good],np.full(9,hy-(c[0]*hv+c[1]))],smoothing=3e-1,kernel='thin_plate_spline',neighbors=60); gx,gy=np.meshgrid(np.linspace(0,959,33),np.linspace(0,539,19)); G=rb(np.c_[gx.ravel(),gy.ravel()]/540).reshape(19,33).astype(np.float32); lim=max(3*np.median(np.abs(r[good])),.004); G=np.clip(G,-lim,lim); inv=c[0]*D+c[1]+cv2.resize(G,(960,540),interpolation=cv2.INTER_CUBIC)
    pv=lambda a: cv2.remap(a.astype(np.float32),uv[:,0].astype(np.float32)[None],uv[:,1].astype(np.float32)[None],cv2.INTER_LINEAR)[0]
    e0=np.abs((1/np.maximum(c[0]*v+c[1],1e-3))/X[:,2]-1)[hold]; e1=np.abs((1/np.maximum(pv(inv),1e-3))/X[:,2]-1)[hold]; E0+=list(e0); E1+=list(e1)
    va=(cv2.dilate(m,np.ones((13,13)))==0).astype(np.uint8)
    if 350<=i<=600: va[134:194,6:172]=0                                  # help box
    out['id'].append(i); out['R'].append(R); out['t'].append(t); ID.append(np.clip(inv,1/40,1/1.5).astype(np.float32)); VA.append(va); IM.append(img); WN.append(poly)
E0,E1=np.array(E0),np.array(E1); print('frames',len(IM),'held-out points',len(E1)); print('depth error, one fit per frame: median %.1f%%, 90%% within %.1f%%'%(np.median(E0)*100,np.percentile(E0,90)*100)); print('depth error, with local correction: median %.1f%%, 90%% within %.1f%%'%(np.median(E1)*100,np.percentile(E1,90)*100))
np.savez('/tmp/h/w/prep.npz',id=out['id'],R=np.array(out['R']),t=np.array(out['t']),f=f,Q=Q,n=n,d=d); np.save('/tmp/h/w/inv.npy',np.array(ID)); np.save('/tmp/h/w/va.npy',np.packbits(np.array(VA))); np.save('/tmp/h/w/win.npy',np.packbits(np.array(WN))); np.save('/tmp/h/w/im.npy',np.array(IM))
T=[]
for k in (10,40,70,100): q=(255*np.clip((ID[k]-1/16)/(1/4-1/16),0,1)).astype(np.uint8); T.append(np.hstack([cv2.resize(IM[k]*VA[k][...,None],(480,270))[...,::-1],cv2.applyColorMap(cv2.resize(q,(480,270)),cv2.COLORMAP_TURBO)]))
cv2.imwrite('/tmp/h/prep.jpg',np.vstack([np.hstack(T[:2]),np.hstack(T[2:])]))
