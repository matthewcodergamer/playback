# whole-body Lucia masks at 960x540 for frames 60..735 (every 5), torso dropouts filled from the nearest good frame aligned on her head
import numpy as np, cv2, sys
from rembg import new_session, remove
from PIL import Image
F=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); s=new_session('u2net_human_seg')
ks=sorted(set(list(range(60,190,30))+list(range(190,736,5)))); M={}
for k in ks: M[k]=np.array(remove(Image.fromarray(F[k]),session=s,only_mask=True))
def big(m):
    b=(m>110).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(b); 
    return (l==1+np.argmax(st[1:,4])) if n>1 else b>0
B={k:big(m) for k,m in M.items()}
low={k:B[k][440:535].sum() for k in ks}; med=np.percentile(list(low.values()),70); good=[k for k in ks if low[k]>0.8*med]
print('good',len(good),'of',len(ks))
def head(k):
    r=np.where(B[k][:200].any(1))[0][0]; b=B[k][r:r+110]; xs=np.where(b.any(0))[0]; return np.array([(xs[0]+xs[-1])/2,r])
out={}
for k in ks:
    if k in good: out[k]=B[k]; continue
    g=min(good,key=lambda q:abs(q-k)); dx,dy=np.round(head(k)-head(g)).astype(int)
    out[k]=B[k]|(cv2.warpAffine(B[g].astype(np.uint8),np.float32([[1,0,dx],[0,1,dy]]),(960,540),borderMode=cv2.BORDER_REPLICATE)>0)
np.savez_compressed('lucia.npz',ks=ks,m=np.packbits(np.array([out[k] for k in ks]),axis=None),n=len(ks))
T=[]
for k in (120,215,250,300,345,400,440,480,510,560,620,660,685,715):
    k=min(ks,key=lambda q:abs(q-k)); o=cv2.resize(F[k],(320,180)); m=cv2.resize(out[k].astype(np.uint8),(320,180)); o[m==0]=o[m==0]//4+[0,90,0]; T.append(o)
cv2.imwrite('seg.jpg',np.vstack([np.hstack(T[a:a+7]) for a in (0,7)])[...,::-1])
