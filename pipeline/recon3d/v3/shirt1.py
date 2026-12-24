# her shirt laid out flat: every 4K cut-out is unrolled round her back; what the ponytail hides in one angle is taken from another
import sys; sys.path.insert(0,'/tmp/g'); from her2 import *; import json
J=json.load(open('/home/claude/playback/web/lab/w3d/scene.json')); f=J['figure']; nx,ny=f['grid']; n=len(f['views']); b=np.fromfile('/home/claude/playback/web/lab/w3d/figure.bin','<u2'); T=b[:n*nx*ny*3].reshape(n,ny,nx,3)/65535.*(np.array(f['hi'])-f['lo'])+f['lo']
CX,CZ=-.95,5.23; H,Wd=700,1200; Y0,Y1=-.6,-4.1; A0,A1=-110,110        # rows by height, columns by angle round her
out=[]; 
for i in range(n):
    im=IM[i]; h,w=im.shape[:2]; t=cv2.resize(T[i].astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR)
    ang=np.degrees(np.arctan2((t[...,0]-CX)/1.35,(t[...,2]-CZ)/1.0)); u=(ang-A0)/(A1-A0)*Wd; v=(t[...,1]-Y0)/(Y1-Y0)*H
    # inverse map by splatting the pixel coordinates
    mx=np.full((H,Wd),-1,np.float32); my=mx.copy(); g=4; tr=[]
    gu,gv=u[::g,::g],v[::g,::g]; yy,xx=np.mgrid[0:h:g,0:w:g]
    from scipy.interpolate import griddata
    ok=(gu>-50)&(gu<Wd+50)&(gv>-50)&(gv<H+50)&(im[::g,::g,3]>.5)
    if ok.sum()<50: continue
    q=np.mgrid[0:H:4,0:Wd:4]; P_=griddata(np.c_[gv[ok],gu[ok]],np.c_[yy[ok],xx[ok]].astype(float),(q[0],q[1]),method='linear'); 
    my=cv2.resize(P_[...,0].astype(np.float32),(Wd,H)); mx=cv2.resize(P_[...,1].astype(np.float32),(Wd,H)); r=cv2.remap(im.astype(np.float32),np.nan_to_num(mx,nan=-9),np.nan_to_num(my,nan=-9),cv2.INTER_LINEAR,borderValue=0); r[~np.isfinite(mx)]=0; out.append(r); print(i,f['views'][i]['az'],(r[...,3]>.5).mean().round(2),im.shape)
np.save('/tmp/g/her/unroll.npy',np.array(out,np.float16))
S=[(o[...,:3]*255)[:,:,::-1].astype(np.uint8) for o in out]; cv2.imwrite('/tmp/k/a.jpg',np.vstack([np.hstack([cv2.resize(x,(600,350)) for x in S[k:k+3]]) for k in (0,4,8,12,16,19)]))
