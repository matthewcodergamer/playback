import numpy as np,cv2,subprocess
from scipy.ndimage import uniform_filter1d as uf, median_filter as mf
q=np.load('m.npy'); K=q[:,4:].reshape(-1,17,3); S={}
k=lambda i,c: mf(K[:,i,c],5); sh=np.hypot(k(5,0)-k(6,0),k(5,1)-k(6,1)); hp=np.hypot(k(11,0)-k(12,0),k(11,1)-k(12,1)); U=np.median(sh)/2.72; tor=np.median((k(11,1)+k(12,1)-k(5,1)-k(6,1))/2); print('px per unit from shoulders %.1f; torso %.1f units'%(U,tor/U))
sx,sy=(k(5,0)+k(6,0))/2,(k(5,1)+k(6,1))/2; hx,hy=(k(11,0)+k(12,0))/2,(k(11,1)+k(12,1))/2; ear=k(3,0)
S['hips aside of shoulders']=(hx-sx)/U; S['hip tilt']=np.degrees(np.arctan2(k(12,1)-k(11,1),k(12,0)-k(11,0))); S['shoulder tilt']=np.degrees(np.arctan2(k(6,1)-k(5,1),k(6,0)-k(5,0)))
S['hip breadth']=hp/U; S['shoulder breadth']=sh/U; S['lwrist down']=(k(9,1)-k(5,1))/U; S['rwrist down']=(k(10,1)-k(6,1))/U; S['lwrist out']=(k(9,0)-k(5,0))/U; S['rwrist out']=(k(10,0)-k(6,0))/U; S['lelbow down']=(k(7,1)-k(5,1))/U; S['relbow down']=(k(8,1)-k(6,1))/U; S['lknee aside hips']=(k(13,0)-hx)/U; S['rknee aside hips']=(k(14,0)-hx)/U; S['head y']=(q[:,1])/U; S['shoulder y']=sy/U; S['shoulder x']=sx/U
a,b=36,160; t=np.arange(len(q))/30.
def fit(x,w,H=2):
    y=x[a:b]; T=t[a:b]; P=np.c_[np.ones(len(T)),T-T.mean(),(T-T.mean())**2,(T-T.mean())**3]+0; A=np.c_[P,*[f(2*np.pi*w*h*T) for h in range(1,H+1) for f in (np.cos,np.sin)]]; c,_,_,_=np.linalg.lstsq(A,y,rcond=None); r=y-A@c; base=y-P@np.linalg.lstsq(P,y,rcond=None)[0]; return c,1-r.var()/max(base.var(),1e-9),y.mean()
W=np.arange(.6,1.3,.005); sc=[sum(fit(S[n],w)[1] for n in ('hips aside of shoulders','hip tilt','lwrist down','rwrist down','lknee aside hips','rknee aside hips')) for w in W]; w=W[int(np.argmax(sc))]; print('stride %.3f per second (step every %.2f s)'%(w,.5/w))
ref=None
for n,x in S.items():
    c,e,m=fit(x,w); a1=np.hypot(c[4],c[5]); p1=np.degrees(np.arctan2(c[5],c[4])); a2=np.hypot(c[6],c[7]); p2=np.degrees(np.arctan2(c[7],c[6]))
    if ref is None: ref=p1
    print('%-26s mean %7.2f  once a stride %.3f at %4.0f deg   twice %.3f at %4.0f   explains %.0f%%'%(n,m,a1,(p1-ref)%360,a2,(p2-2*ref)%360,100*e))
np.save('ref.npy',np.array([w,ref]))
