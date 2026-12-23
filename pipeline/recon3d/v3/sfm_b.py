import pycolmap,time,shutil,numpy as np
from pathlib import Path
R=Path('/tmp/g/sfm'); t=time.time(); po=pycolmap.ImportedPairingOptions(); po.match_list_path=str(R/'pairs.txt'); mo=pycolmap.FeatureMatchingOptions(); mo.use_gpu=False
print('pairs',len((R/'pairs.txt').read_text().split('\n')),flush=True); pycolmap.match_image_pairs(R/'db.db',matching_options=mo,pairing_options=po,device=pycolmap.Device.cpu); print('match %.0fs'%(time.time()-t),flush=True)
out=R/'out'; shutil.rmtree(out,ignore_errors=True); out.mkdir(); o=pycolmap.IncrementalPipelineOptions(); o.fix_existing_frames=True; print([a for a in dir(o) if 'ba_' in a and a[0]!='_'][:20]); o.ba_refine_focal_length=True; o.ba_refine_extra_params=False; o.multiple_models=False
recs=pycolmap.incremental_mapping(R/'db.db',R/'im',out,options=o,input_path='/tmp/c/out3/0')
for i,r in recs.items(): print(i,r.summary()); print({k:q.params.round(3).tolist() for k,q in r.cameras.items()}); N=sorted(q.name for q in r.images.values() if q.has_pose); print(len(N),[n for n in N if not n[0].isdigit()][::8])
print('done %.0fs'%(time.time()-t))
