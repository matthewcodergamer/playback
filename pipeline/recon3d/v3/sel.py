import sys; sys.path.insert(0,'/tmp/g'); from pose import *; import pycolmap
rec=pycolmap.Reconstruction('/tmp/g/sfm/out'); Q={}
for im in rec.images.values():
    n=[p.point3D_id for p in im.points2D if p.has_point3D()]; Q[im.name[:-4]]=(len(n),np.mean([rec.points3D[i].error for i in n]) if n else 9)
o=[]
for k in sorted(CAM):
    a=n=0
    for X in E: s,m=score(k,X,2,12); a+=s; n+=m
    GC.clear(); q=Q.get(k,(0,0)); o.append((k,round(a/max(n,1),2),int(n),q[0],round(q[1],2)))
print([x for x in o if x[0][0] in 'mbc']); np.save('/tmp/g/sel.npy',np.array(o,dtype=object),allow_pickle=True)
