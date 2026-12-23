import numpy as np, cv2, pycolmap, shutil, time, os
from pathlib import Path
F=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3)
R=Path('/tmp/f/sfm'); shutil.rmtree(R,ignore_errors=True); (R/'im').mkdir(parents=True); (R/'mk').mkdir()
L=np.load('lucia.npz'); lk=list(L['ks']); LM=np.unpackbits(L['m'])[:len(lk)*540*960].reshape(-1,540,960)
keys=sorted(set(list(range(60,190,30))+list(range(190,736,5))))
for k in keys:
    cv2.imwrite(str(R/'im'/f'{k:04d}.png'),F[k][...,::-1])
    m=np.full((540,960),255,np.uint8); m[:6]=0; m[505:]=0; m[150:192,8:172]=0
    # Lucia: she stays near this screen area; generous blob (head + torso)
    lu=cv2.dilate(LM[lk.index(k)],cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25))); m[lu>0]=0
    cv2.imwrite(str(R/'mk'/f'{k:04d}.png.png'),m)
t=time.time(); db=R/'db.db'
cam=pycolmap.ImageReaderOptions(); cam.mask_path=str(R/'mk'); cam.camera_model='SIMPLE_RADIAL'
eo=pycolmap.FeatureExtractionOptions(); eo.use_gpu=False; eo.sift.max_num_features=4000; eo.sift.peak_threshold=0.002
pycolmap.extract_features(db,R/'im',camera_mode=pycolmap.CameraMode.SINGLE,reader_options=cam,extraction_options=eo,device=pycolmap.Device.cpu)
print('feat',time.time()-t,flush=True)
pycolmap.match_exhaustive(db,device=pycolmap.Device.cpu); print('match',time.time()-t,flush=True)
(R/'out').mkdir(); recs=pycolmap.incremental_mapping(db,R/'im',R/'out')
for i,r in recs.items(): print(i,r.summary())
print('total',time.time()-t)
