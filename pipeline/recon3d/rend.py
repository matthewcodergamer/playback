import numpy as np,cv2,subprocess,os
p=np.load('/tmp/h/w/prep.npz'); FO=float(p['f']); IDS=list(p['id']); RR=p['R'];TT=p['t']; IMG=np.load('/tmp/h/w/im.npy',mmap_mode='r')
def model(fn): h=np.fromfile(fn,np.int32,2); v=np.fromfile(fn,np.float32,h[0]*14,offset=8).reshape(-1,14); e=np.fromfile(fn,np.float32,offset=8+h[0]*56).reshape(-1,6); return v,e
def cam(k,W,off=(0,0,0),yaw=0,pitch=0):    # camera of frame index k moved by off (right, down, forward) and turned
    R,t=RR[k],TT[k]; C=-R.T@t+R.T@np.array(off,float); a,b=np.radians([yaw,pitch]); Y=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]); X=np.array([[1,0,0],[0,np.cos(b),np.sin(b)],[0,-np.sin(b),np.cos(b)]]); R=X@Y@R; return np.r_[R.ravel(),-R@C,FO*W/960,W/2,W*270/960,0].astype(np.float32)
def render(fn,cams,W,H):
    F=open('/tmp/h/w/c.bin','wb'); np.array([len(cams)],np.int32).tofile(F); np.array(cams,np.float32).tofile(F); F.close(); subprocess.run(['/tmp/h/splat','render',fn,'/tmp/h/w/c.bin','/tmp/h/w/c.raw',str(W),str(H)],check=True); return np.fromfile('/tmp/h/w/c.raw',np.float32).reshape(-1,H,W,5)
def look(o,e,bg=(0,0,0)): return np.clip((o[...,:3]*e[:3]+e[3:]*(o[...,4:]))*255+(1-o[...,4:])*np.array(bg),0,255).astype(np.uint8)
