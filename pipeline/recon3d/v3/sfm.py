# adds the full walk and the 4K clips to the solve of the cell; the solved frames stay where they are
import numpy as np,cv2,pycolmap,time,shutil,glob,os,sqlite3,onnxruntime as ort
from pathlib import Path
R=Path('/tmp/g/sfm'); shutil.rmtree(R,ignore_errors=True); (R/'im').mkdir(parents=True); (R/'mk').mkdir(); t=time.time(); el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); S=ort.InferenceSession('/root/.u2net/u2net_human_seg.onnx',providers=['CPUExecutionProvider']); nm=S.get_inputs()[0].name; L=sorted(glob.glob('/tmp/g/im/m_*.jpg'))+sorted(glob.glob('/tmp/g/hi/*.jpg')); MK=[];N=[]
for f in L:
    b=os.path.basename(f)[:-4]; im=cv2.resize(cv2.imread(f),(1600,900),interpolation=cv2.INTER_AREA); s=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA); x=cv2.resize(s[...,::-1],(320,320),interpolation=cv2.INTER_AREA).astype(np.float32); x/=max(x.max(),1); x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32); a=S.run(None,{nm:x})[0][0,0]; a=(a-a.min())/(a.max()-a.min()+1e-6); p=cv2.dilate((cv2.resize(a,(960,540))>.35).astype(np.uint8),el(9)); h=cv2.cvtColor(s,cv2.COLOR_BGR2HSV); o=(((h[...,0]<13)|(h[...,0]>174))&(h[...,1]>135)&(h[...,2]>45)).astype(np.uint8); o=cv2.morphologyEx(o,cv2.MORPH_OPEN,el(3)); p|=cv2.dilate(o,el(6))
    m=np.where(p>0,0,255).astype(np.uint8); m[:5]=0; m[466:]=0; m[130:215,0:250]=0; cv2.imwrite(str(R/'im'/(b+'.png')),im); cv2.imwrite(str(R/'mk'/(b+'.png.png')),cv2.resize(m,(1600,900),interpolation=cv2.INTER_NEAREST)); MK.append(p); N.append(b)
np.savez_compressed('/tmp/g/people.npz',n=N,m=np.packbits(np.array(MK))); print('masks',len(N),'%.0fs'%(time.time()-t),flush=True)
for f in glob.glob('/tmp/c/sfm/im/*.png'): shutil.copy(f,R/'im')
db=R/'db.db'; shutil.copy('/tmp/c/db3.db',db)
new=[n+'.png' for n in N]; grp={}
for n in new: grp.setdefault(n[0],[]).append(n)
for g,L_ in grp.items():
    cam=pycolmap.ImageReaderOptions(); cam.mask_path=str(R/'mk'); cam.camera_model='SIMPLE_RADIAL'; cam.camera_params='983.5,800,450,0'; eo=pycolmap.FeatureExtractionOptions(); eo.use_gpu=False; eo.sift.max_num_features=4000; eo.sift.peak_threshold=.0018; eo.num_threads=2; pycolmap.extract_features(db,R/'im',image_names=L_,camera_mode=pycolmap.CameraMode.SINGLE,reader_options=cam,extraction_options=eo,device=pycolmap.Device.cpu)
print('features %.0fs'%(time.time()-t),flush=True)
c=sqlite3.connect(db); ids=dict(c.execute('select name,image_id from images')); D={}
for n,i in ids.items():
    r=c.execute('select rows,cols,data from descriptors where image_id=?',(i,)).fetchone(); k=c.execute('select rows,cols,data from keypoints where image_id=?',(i,)).fetchone()
    if not r or not r[0]: continue
    d=np.frombuffer(r[2],np.uint8).reshape(r[0],r[1]).astype(np.float32); kp=np.frombuffer(k[2],np.float32).reshape(k[0],k[1]); sc=np.hypot(kp[:,2],kp[:,3]) if kp.shape[1]>=4 else kp[:,2]; o=np.argsort(-sc)[:900]; d=np.sqrt(d[o]/np.maximum(d[o].sum(1,keepdims=True),1)); D[n]=d
have=set(c.execute('select pair_id from two_view_geometries')); c.close(); NM=sorted(D); P=[]; 
for i,a in enumerate(NM):
    A=D[a]
    for b in NM[i+1:]:
        if a not in new and b not in new: continue
        if a[0]=='m' and b[0]=='m' and abs(int(a[2:6])-int(b[2:6]))<=4: P.append((a,b)); continue
        if a[0]=='m' and b[0]=='m' and (int(a[2:6])%2 or int(b[2:6])%2): continue
        s=A@D[b].T; q=np.partition(s,-2,axis=1)[:,-2:]; n=int(((2-2*q[:,1])<.7*(2-2*q[:,0])).sum())
        if n>=9: P.append((a,b))
print('pairs',len(P),'%.0fs'%(time.time()-t),flush=True); (R/'pairs.txt').write_text('\n'.join(a+' '+b for a,b in P))
pycolmap.match_image_pairs(db,R/'pairs.txt') if hasattr(pycolmap,'match_image_pairs') else print([k for k in dir(pycolmap) if 'match' in k]); print('match %.0fs'%(time.time()-t),flush=True)
