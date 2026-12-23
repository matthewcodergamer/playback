import sys; sys.path.insert(0,'/tmp/g'); from rect import *; import subprocess
def mesh(cell='/tmp/g/w/cell.npz',out='/tmp/g/w/mesh.bin'):
    m=np.load(cell,allow_pickle=True); T=len(m['pos']); F=open(out,'wb'); np.array([T],np.int32).tofile(F); np.concatenate([m['pos'],m['nor'],m['uv']],2).astype(np.float32).tofile(F); m['part'].astype(np.int32).tofile(F); F.close()
def lines(ks,W=1600,H=900):
    F=open('/tmp/g/w/ov.bin','wb'); np.array([len(ks)],np.int32).tofile(F); np.array([np.r_[CAM[k][0].ravel(),CAM[k][1],CAM[k][2]*W,W/2,H/2,0] for k in ks],np.float32).tofile(F); F.close(); subprocess.run(['/tmp/c/ov','/tmp/g/w/mesh.bin','/tmp/g/w/ov.bin','/tmp/g/w/ov.raw',str(W),str(H)],check=True)
    for a,k in enumerate(ks):
        n=np.fromfile('/tmp/g/w/ov.raw',np.float32,H*W*3,offset=a*H*W*16).reshape(H,W,3); z=np.fromfile('/tmp/g/w/ov.raw',np.float32,H*W,offset=a*H*W*16+H*W*12).reshape(H,W); lz=np.log(z+1e-3); e=(np.abs(np.diff(n,axis=0,prepend=n[:1])).sum(-1)+np.abs(np.diff(n,axis=1,prepend=n[:,:1])).sum(-1)>.35)|(np.abs(np.diff(lz,axis=0,prepend=lz[:1]))>.03)|(np.abs(np.diff(lz,axis=1,prepend=lz[:,:1]))>.03); yield k,e
if __name__=='__main__':
    mesh(); ks=sys.argv[1].split(','); ks=[k if k in CAM else min([q for q in CAM if q[0]==k[0] and len(q)==len(k)],key=lambda q: abs(int(q[-4:])-int(k[-4:]))) for k in ks]; T=[]; cr=[int(v) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else (0,0,1600,900)
    for k,e in lines(ks): q=cv2.convertScaleAbs(cv2.resize(cv2.imread(CAM[k][3]),(1600,900),interpolation=cv2.INTER_AREA),alpha=1.25,beta=8); q[e]=(0,255,0); cv2.putText(q,k,(20,50),0,1.4,(0,255,255),3); T.append(q[cr[1]:cr[3],cr[0]:cr[2]])
    cv2.imwrite('/tmp/t/ov.jpg',np.vstack([np.hstack(T[i:i+2]) for i in range(0,len(T),2)]),[1,88])
