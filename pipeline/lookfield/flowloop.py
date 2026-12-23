# living loop from the static dwell (frames 62-185): Lucia's own sway as a low-res motion field, and the yard's motion as a residual atlas
import sys; sys.path.insert(0,'/tmp/f'); import numpy as np,cv2,json; from warp import *
A=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); VM=np.load('vmask.npy'); z=np.load('lucia.npz'); print({k:z[k].shape for k in z})
fr=list(range(62,186,2)); X=8; L=len(fr)-X      # loop length, last X samples crossfade into the first
ref=np.array(A[120]); g0=cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY); dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); LM=cv2.resize(VM[0,...,0],(960,540))
Fl=[];mu=np.zeros((540,960),np.uint8)
for i in fr:
    g=cv2.cvtColor(np.array(A[i]),cv2.COLOR_RGB2GRAY); f_=dis.calc(g0,g,None); w=(LM>128).astype(np.float32); k=(61,61)
    s=np.dstack([cv2.GaussianBlur(f_[...,c]*w,k,14)/(cv2.GaussianBlur(w,k,14)+1e-2) for c in (0,1)]); Fl.append(cv2.resize(s,(48,27),interpolation=cv2.INTER_AREA))
    mu|=(np.abs(np.array(A[i]).astype(np.int16)-ref).mean(-1)>14).astype(np.uint8)
Fl=np.array(Fl); print('sway px@540 max',np.abs(Fl).max(),'mean by t',np.abs(Fl[:, 8:]).mean((1,2,3)).round(1)[::6])
np.save('sway_raw.npy',Fl); cv2.imwrite('mu.png',np.hstack([mu*255,LM,cv2.resize(VM[0,...,1],(960,540))]))
