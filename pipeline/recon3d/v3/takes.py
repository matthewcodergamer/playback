import numpy as np
G='/tmp/g/'; INFO={'a1':(609.5,30.),'a2':(645.,30.),'a3':(669.,30.),'a4':(664.5,30.),'A':(0.,30.),'b':(413.,30000/1001),'s1':(562.,60.),'s2':(569.,60.)}
_m={}
def mm(k,hi):
    if (k,hi) not in _m: h,w=(900,1600) if hi else (540,960); _m[(k,hi)]=np.memmap(f'{G}{k}_{900 if hi else 540}.rgb',np.uint8,'r').reshape(-1,h,w,3)
    return _m[(k,hi)]
def idx(k,t): return int(round((t-INFO[k][0])*INFO[k][1]))
def tm(k,i): return INFO[k][0]+i/INFO[k][1]
def fr(k,i,hi=0): return np.array(mm(k,hi)[min(max(i,0),len(mm(k,hi))-1)])
