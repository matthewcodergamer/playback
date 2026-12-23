import sqlite3,numpy as np,time
from pathlib import Path
t=time.time(); R=Path('/tmp/g/sfm'); c=sqlite3.connect(R/'db.db'); ids=dict(c.execute('select name,image_id from images')); D={}
keep=[n for n in ids if n[0]=='m' or (n[0] in 'bc' and int(n[2:6])>=5) or (n[0].isdigit() and int(n[:4])>=735 and int(n[:4])%8==7) or n[:4] in('0330','0540','0435')]
for n in keep:
    r=c.execute('select rows,cols,data from descriptors where image_id=?',(ids[n],)).fetchone(); k=c.execute('select rows,cols,data from keypoints where image_id=?',(ids[n],)).fetchone()
    if not r or not r[0]: continue
    d=np.frombuffer(r[2],np.uint8).reshape(r[0],r[1]).astype(np.float32); kp=np.frombuffer(k[2],np.float32).reshape(k[0],k[1]); sc=np.hypot(kp[:,2],kp[:,3]); o=np.argsort(-sc)[:1100]; d=d[o]; D[n]=d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1)
q=[r[0] for r in c.execute('select pair_id from two_view_geometries where rows>=0')]; done={(p//2147483647,p%2147483647) for p in q}; print('already',len(done),'images',len(D)); NM=sorted(D); P=[]
for i,a in enumerate(NM):
    A=D[a]
    for b in NM[i+1:]:
        if a[0].isdigit() and b[0].isdigit(): continue
        if a[0]=='m' and b[0]=='m':
            g=abs(int(a[2:6])-int(b[2:6]))
            if g<=5: P.append((a,b)); continue
            if int(a[2:6])%3 or int(b[2:6])%3: continue
        s=A@D[b].T; q=np.partition(s,-2,axis=1)[:,-2:]; n=int(((2-2*q[:,1])<.6*(2-2*q[:,0])).sum())
        if n>=14: P.append((a,b))
P=[p for p in P if tuple(sorted((ids[p[0]],ids[p[1]]))) not in done]; print('pairs to do',len(P),'%.0fs'%(time.time()-t)); (R/'pairs.txt').write_text('\n'.join(a+' '+b for a,b in P))
