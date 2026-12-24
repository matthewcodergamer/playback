# her true width and depth at each height: an ellipse that touches the outline rays of all angles
import sys; sys.path.insert(0,'/tmp/g'); from her2 import *; import pickle; from scipy.optimize import least_squares
IMu=pickle.load(open('/tmp/g/her/im.pkl','rb')); res={}
Cw=[-R[k].T@t[k] for k in K]; toT=lambda X: ((X-O)@B.T)@NT.T; CT=[toT(c) for c in Cw]
def ray(n,x,y): p=np.array([(OR[n][0]+x-800)/F9,(OR[n][1]+y-450)/F9,1.]); d=R[K[n]].T@p; d=toT(Cw[n]+d)-CT[n]; return d/np.linalg.norm(d)
Y=[-.75,-.9,-1.05,-1.2,-1.35,-1.5,-1.8,-2.1,-2.4,-2.7,-3.0,-3.3]; out=[]; LL={}
for y in Y:
    L=[]
    for n in range(len(M)):
        a=IMu[n][...,3]>127; h,w=a.shape
        # row where a point of her middle at this height appears
        k=K[n]; X=np.linalg.inv(NT)@np.array([-.97,y,5.6]); q=(X@B+O)@R[k].T+t[k]; r=q[1]/q[2]*F9+450-OR[n][1]
        if not 0<=r<h-3: continue
        xs=np.flatnonzero(a[int(r)]); 
        if len(xs)<50: continue
        for x,sd in ((xs[0],-1),(xs[-1],1)):
            if 3<x<w-4: L.append((n,sd,CT[n],ray(n,x,r)))
    if len(L)<10: continue
    LL[y]=L

import itertools
def fit(psi,verbose=False,p_=2.4):
    tot=0; res=[]
    c_,s_=np.cos(np.radians(psi)),np.sin(np.radians(psi))
    for y,L in LL.items():
        def f(p):
            cx,cz,rx,rz=p; e=[]
            for n,sd,c,d in L:
                ln=np.hypot(d[0],d[2]); nx,nz=-d[2]/ln,d[0]/ln; s=(c[0]-cx)*nx+(c[2]-cz)*nz; a=nx*c_-nz*s_; b=nx*s_+nz*c_
                q=p_/(p_-1); h=((abs(rx*a))**q+(abs(rz*b))**q)**(1/q); e.append(abs(s)-h)          # support width of a squarish oval, turned by psi
            return np.array(e+[(rz-1.35)*.15])
        r=least_squares(f,[-.97,5.35,2.3,1.3],loss='soft_l1',f_scale=.05); tot+=2*r.cost/len(L); res.append((y,*r.x,np.median(np.abs(r.fun[:-1])),len(L)))
    return tot,res
for psi in range(-24,26,4): print(psi,round(fit(psi)[0],4))
best=min(range(-24,26,2),key=lambda q: fit(q)[0]); print('best',best)
for r in fit(best)[1]: print(('%.2f  '*6+'%d')%r)
