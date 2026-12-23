# her true width and depth at each height: an ellipse that touches the outline rays of all angles
import sys; sys.path.insert(0,'/tmp/g'); from her2 import *; import pickle; from scipy.optimize import least_squares
IMu=pickle.load(open('/tmp/g/her/im.pkl','rb')); res={}
Cw=[-R[k].T@t[k] for k in K]; toT=lambda X: ((X-O)@B.T)@NT.T; CT=[toT(c) for c in Cw]
def ray(n,x,y): p=np.array([(OR[n][0]+x-800)/F9,(OR[n][1]+y-450)/F9,1.]); d=R[K[n]].T@p; d=toT(Cw[n]+d)-CT[n]; return d/np.linalg.norm(d)
Y=[-.9,-1.2,-1.5,-1.8,-2.1,-2.4,-2.7,-3.0]; out=[]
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
    def f(p):
        cx,cz,rx,rz=p; e=[]
        for n,sd,c,d in L:
            ln=np.hypot(d[0],d[2]); nx,nz=-d[2]/ln,d[0]/ln      # normal of the ray in plan
            s=(c[0]-cx)*nx+(c[2]-cz)*nz; e.append(abs(s)-np.sqrt((rx*nx)**2+(rz*nz)**2))
        return np.array(e+[(cz-5.35)*.15,(rz-1.15)*.1])
    s=least_squares(f,[-.97,5.35,2.3,1.1],loss='soft_l1',f_scale=.05); out.append((y,*s.x)); print('y %.1f'%y,'centre %.2f %.2f half width %.2f half depth %.2f'%tuple(s.x),'miss %.3f'%np.median(np.abs(s.fun[:-2])),len(L))
np.save('/tmp/g/her/outline.npy',np.array(out)); print('lowest row',[round(float(toT(W3[n])[-1,GW//2,1]),2) for n in range(len(M))])

# how far each angle sits beside that common body, smoothed over the angles
E=np.array(out); acc=[[] for _ in M]; wd=[[] for _ in M]
for y,cx,cz,rx,rz in E[2:]:
    for n in range(len(M)):
        a=IMu[n][...,3]>127; h,w=a.shape; k=K[n]; X=np.linalg.inv(NT)@np.array([-.97,y,5.6]); q=(X@B+O)@R[k].T+t[k]; r=q[1]/q[2]*F9+450-OR[n][1]
        if not 0<=r<h-3: continue
        xs=np.flatnonzero(a[int(r)]); s2=[]
        for x,sd in ((xs[0],-1),(xs[-1],1)):
            if not 3<x<w-4: continue
            d=ray(n,x,r); ln=np.hypot(d[0],d[2]); rgt=np.array([-d[2],0,d[0]])/ln; rgt*=np.sign(rgt@(NT@(R[k][0]@B.T))); c=CT[n]; off=np.array([cx,0,cz])-c; s2.append((sd,-(off@rgt)-sd*np.sqrt((rx*rgt[0])**2+(rz*rgt[2])**2) ))
        if len(s2)==2: acc[n].append(.5*(s2[0][1]+s2[1][1])); wd[n].append(.5*(s2[1][1]-s2[0][1]))
m_=np.array([np.median(a) if a else np.nan for a in acc]); w_=np.array([np.median(a) if a else np.nan for a in wd]); ii=np.arange(len(m_)); g=np.isfinite(m_); m_=np.interp(ii,ii[g],m_[g]); ks=np.exp(-((ii[:,None]-ii[None])/1.8)**2); sm=(ks@m_)/ks.sum(1); print('beside',m_.round(2),'smooth',sm.round(2)); print('wider',w_.round(2)); np.save('/tmp/g/her/shift.npy',sm)
