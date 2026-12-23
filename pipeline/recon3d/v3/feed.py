import sys; sys.path.insert(0,"/tmp/g"); O_=sys.stdout; sys.stdout=sys.stderr; from frames2 import *
z=np.load('/tmp/g/w/gains.npz'); G=dict(zip(map(str,z['n']),z['G'])); SH=dict(zip(map(str,z['n']),z['sharp'])); RS=dict(zip(map(str,z['n']),z['res'])); h=np.fromfile('/tmp/c/c.out',np.int32,2); e=np.fromfile('/tmp/c/c.out',np.float32,offset=8+h[0]*56).reshape(-1,6); o=O_.buffer; med=np.median(list(SH.values()))
FF=[k for k in FR if RS[k]<.22]; print(len(FF),file=sys.stderr)
for i,k in enumerate(FF):
    R,t,f,p=CAM[k]; I=cv2.imread(p)[...,::-1]; H,W=I.shape[:2]; near=[SH[q] for q in FF[max(0,i-3):i+4]]; sh=min(1.,(SH[k]/max(near))**1.5)/(1+(RS[k]/.14)**2)*2
    g=G[k]; of=np.zeros(3)
    if k.isdigit(): j=IDS.index(int(k)); g=e[j][:3]; of=e[j][3:]
    if k.isdigit() and int(k)<=480: sh=-sh
    o.write(np.array([W,H],np.int32).tobytes()); o.write(np.r_[R.ravel(),t,f*W,W/2,H/2,sh,g,of].astype(np.float32).tobytes()); o.write(usable(k).tobytes()); o.write(I.tobytes())
