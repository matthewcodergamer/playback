# the desk and everything on it, taken from the frames that look down on it; only Lucia (left part of the picture) is kept out
import sys; sys.path.insert(0,"/tmp/g"); O_=sys.stdout; sys.stdout=sys.stderr; from frames2 import CAM,np,cv2
z=np.load('/tmp/g/w/gains.npz'); G=dict(zip(map(str,z['n']),z['G'])); med=np.median(z['G'],0); o=O_.buffer
SET=((('m_0060',.462,1.),('m_0061',.47,.25)) if len(sys.argv)>1 else (('m_0063',.455,.9),('m_0064',.465,1.),('m_0066',.50,1.),('m_0067',.46,1.),('m_0068',.44,1.),('m_0069',.42,.8),('m_0070',.40,.5)))
for k,x,w in SET:
    R,t,f,p=CAM[k]; I=cv2.imread(p)[...,::-1]; H,W=I.shape[:2]; g=G.get(k,med); print(k,k in G,g,file=sys.stderr); m=np.zeros((540,960),np.uint8); m[4:-5,int(x*960):-4]=1; d=cv2.distanceTransform(m,cv2.DIST_L2,5); ok=np.where(m>0,np.clip(18+d*5.5,0,255),0).astype(np.uint8)
    o.write(np.array([W,H],np.int32).tobytes()); o.write(np.r_[R.ravel(),t,f*W,W/2,H/2,w,g,np.zeros(3)].astype(np.float32).tobytes()); o.write(ok.tobytes()); o.write(I.tobytes())
