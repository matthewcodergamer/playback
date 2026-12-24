import numpy as np,cv2,subprocess; exec(open('gait.py').read().split("S['hips aside")[0]); w,ref=np.load('ref.npy'); from scipy.ndimage import median_filter as mf
r=subprocess.run(['ffmpeg','-v','error','-ss','101.5','-t','9','-i','/mnt/user-data/uploads/21fcf922-moregamedircetionscontrols_2.mkv','-vf','fps=30,crop=1200:1080:480:0','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE).stdout; F=np.frombuffer(r,np.uint8).reshape(-1,1080,1200,3); n=len(F); R={}
rows={'chest':1.3,'waist':2.9,'hip':4.6,'hem':5.4,'thigh':7.0,'knee':8.6}; out={k:np.full((n,2),np.nan) for k in rows}; pony=np.full((n,2,6),np.nan); hemy=np.full(n,np.nan)
for i in range(n):
    I=F[i]; hsv=cv2.cvtColor(I,cv2.COLOR_BGR2HSV); o=(((hsv[...,0]<13)|(hsv[...,0]>174))&(hsv[...,1]>150)&(hsv[...,2]>50)).astype(np.uint8); o=cv2.morphologyEx(o,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); cx,cy=sx[i],sy[i]
    for nm,d in rows.items():
        y=int(cy+d*U*.93); 
        if y>=1075: continue
        l=o[y-1:y+2].max(0); c=int(hx[i]) if nm in('hip','hem','thigh','knee') else int(cx); lo,hi=c,c; g=0
        x=c
        while x>0 and g<14: g=0 if l[x] else g+1; lo=x if l[x] else lo; x-=1
        x=c;g=0
        while x<1199 and g<14: g=0 if l[x] else g+1; hi=x if l[x] else hi; x+=1
        if hi-lo>40: out[nm][i]=(lo,hi)
    dk=((hsv[...,2]<95)&(hsv[...,1]<140)).astype(np.uint8); top=int(q[i,1])
    for j,d in enumerate((-1.2,-.4,.4,1.1,1.8,2.4)):      # dark hair below the neck, by height
        y=int(cy+d*U); a_,b_=int(cx-2.2*U),int(cx+2.6*U); l=dk[max(0,y-3):y+4,max(0,a_):b_].mean(0)>.5
        if l.sum()>12: xs=np.flatnonzero(l)+max(0,a_); m=np.median(xs); xs=xs[np.abs(xs-m)<1.3*U]; pony[i,0,j]=xs.mean(); pony[i,1,j]=len(xs)
def rep(nm,x):
    x=np.array(x,float); g=np.isfinite(x)
    if g[36:160].mean()<.7: print(nm,'not seen'); return
    x=np.interp(np.arange(n),np.flatnonzero(g),x[g]); c,e,m=fit(mf(x,5),w); a1=np.hypot(c[4],c[5]); p1=np.degrees(np.arctan2(c[5],c[4])); a2=np.hypot(c[6],c[7]); p2=np.degrees(np.arctan2(c[7],c[6])); print('%-26s mean %6.2f  once %.3f at %4.0f   twice %.3f at %4.0f   explains %.0f%%'%(nm,m,a1,(p1-ref)%360,a2,(p2-2*ref)%360,100*e))
exec(open('gait.py').read().split("a,b=36,160;")[1].split("W=np.arange")[0].join(['a,b=36,160;','']))
for nm in rows: L,H=out[nm].T; rep(nm+' middle',((L+H)/2-sx)/U); rep(nm+' width',(H-L)/U)
for j,d in enumerate((-1.2,-.4,.4,1.1,1.8,2.4)): rep('hair %.1f below shoulders'%d,(pony[:,0,j]-sx)/U)
rep('head aside',((q[:,0]+q[:,2])/2-sx)/U); rep('left ear',(k(3,0)-sx)/U)
