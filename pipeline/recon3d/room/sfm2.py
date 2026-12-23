# one camera solve for the window and the rest of the cell together
import numpy as np,cv2,pycolmap,time,shutil,onnxruntime as ort
from pathlib import Path
F=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); R=Path('/tmp/c/sfm'); shutil.rmtree(R,ignore_errors=True); (R/'im').mkdir(parents=True); (R/'mk').mkdir(); S=ort.InferenceSession('/root/.u2net/u2net_human_seg.onnx',providers=['CPUExecutionProvider']); nm=S.get_inputs()[0].name; t=time.time()
keys=sorted(set(list(range(210,735,15))+list(range(735,1109,4)))); el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); MK=[]
for k in keys:
    im=np.array(F[k]); x=cv2.resize(im,(320,320),interpolation=cv2.INTER_AREA).astype(np.float32); x/=max(x.max(),1); x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32); a=S.run(None,{nm:x})[0][0,0]; a=(a-a.min())/(a.max()-a.min()+1e-6); p=cv2.dilate((cv2.resize(a,(960,540))>.35).astype(np.uint8),el(11))
    hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV); o=((hsv[...,0]<14)&(hsv[...,1]>120)&(hsv[...,2]>50)).astype(np.uint8); o=cv2.morphologyEx(o,cv2.MORPH_OPEN,el(3)); 
    if k>=790: p|=cv2.dilate(o,el(6))
    m=np.where(p>0,0,255).astype(np.uint8); m[:6]=0; m[480:]=0; m[150:225,0:235]=0; cv2.imwrite(str(R/'im'/f'{k:04d}.png'),im[...,::-1]); cv2.imwrite(str(R/'mk'/f'{k:04d}.png.png'),m); MK.append((k,p))
np.savez_compressed('/tmp/c/people.npz',k=[a for a,_ in MK],m=np.packbits(np.array([b for _,b in MK]))); print('masks',len(keys),'%.0fs'%(time.time()-t),flush=True); db=R/'db.db'
cam=pycolmap.ImageReaderOptions(); cam.mask_path=str(R/'mk'); cam.camera_model='SIMPLE_RADIAL'; cam.camera_params='609.45,480,270,0'; eo=pycolmap.FeatureExtractionOptions(); eo.use_gpu=False; eo.sift.max_num_features=4000; eo.sift.peak_threshold=0.0015
pycolmap.extract_features(db,R/'im',camera_mode=pycolmap.CameraMode.SINGLE,reader_options=cam,extraction_options=eo,device=pycolmap.Device.cpu); print('features %.0fs'%(time.time()-t),flush=True); pycolmap.match_exhaustive(db,device=pycolmap.Device.cpu); print('match %.0fs'%(time.time()-t),flush=True); (R/'out').mkdir(); recs=pycolmap.incremental_mapping(db,R/'im',R/'out')
for i,r in recs.items(): print(i,r.summary(),sorted(int(q.name[:4]) for q in r.images.values())[::6]); 
print('done %.0fs'%(time.time()-t))
