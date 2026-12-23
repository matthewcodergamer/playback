import sqlite3,shutil,numpy as np,pycolmap,time
from pathlib import Path
shutil.copy('/tmp/c/sfm/db.db','/tmp/c/db3.db'); c=sqlite3.connect('/tmp/c/db3.db'); row=c.execute('select camera_id,model,width,height,params,prior_focal_length from cameras').fetchone(); print(row[:4],np.frombuffer(row[4]),[r[0] for r in c.execute("select name from sqlite_master where type='table'")])
print(c.execute('select * from rigs limit 3').fetchall() if c.execute("select name from sqlite_master where name='rigs'").fetchone() else None, c.execute('select * from frames limit 2').fetchall() if c.execute("select name from sqlite_master where name='frames'").fetchone() else None, c.execute('select * from frame_data limit 2').fetchall() if c.execute("select name from sqlite_master where name='frame_data'").fetchone() else None)
ids={n:i for i,n in c.execute('select image_id,name from images')}
def cut(k): return 1 if k<=735 else 2 if k<=797 else 3
for q in (2,3): c.execute('insert into cameras(camera_id,model,width,height,params,prior_focal_length) values(?,?,?,?,?,?)',(q,2,960,540,np.array([600.,480,270,0]).tobytes(),0)); c.execute('insert into rigs(rig_id,ref_sensor_id,ref_sensor_type) values(?,?,0)',(q,q))
fr={d:f for f,d in c.execute('select frame_id,data_id from frame_data')}
for n,i in ids.items():
    q=cut(int(n[:4])); 
    if q>1: c.execute('update images set camera_id=? where image_id=?',(q,i)); c.execute('update frames set rig_id=? where frame_id=?',(q,fr[i])); c.execute('update frame_data set sensor_id=? where frame_id=?',(q,fr[i]))
c.commit(); c.close(); out=Path('/tmp/c/out3'); shutil.rmtree(out,ignore_errors=True); out.mkdir(); t=time.time(); recs=pycolmap.incremental_mapping('/tmp/c/db3.db','/tmp/c/sfm/im',out)
for i,r in recs.items(): print(i,r.summary()); print({k:q.params.round(4).tolist() for k,q in r.cameras.items()})
print('%.0fs'%(time.time()-t))
