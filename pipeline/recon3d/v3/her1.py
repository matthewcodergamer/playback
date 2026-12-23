# her cut-outs: clean hair edges (matting), light evened out, and depth, each with the camera it was seen from
import sys; sys.path[:0]=['/tmp/h','/tmp/f']; from yardlib import *; from rend import model; import json,os
from pymatting import estimate_alpha_cf, estimate_foreground_ml
os.chdir('/tmp/f'); from hud4 import bridge
a=np.load('/tmp/h/w/axes.npz'); B,O=a['B'],a['O']; HH=np.array([-1.8,1.15,4.7]); c=(C-O)@B.T; v=c-HH; AZ=np.degrees(np.arctan2(v[:,0],v[:,2])); _,e=model('/tmp/h/w/room_b.out'); ID=np.load('/tmp/h/w/inv.npy',mmap_mode='r'); os.makedirs('/tmp/g/her',exist_ok=True)
sw=[k for k in range(115) if 335<=ids[k]<=525]; want=np.arange(-33,46.5,3.7); pick=sorted({min(sw,key=lambda k: abs(AZ[k]-w_)+(.0 if ids[k]%5==0 else 0)) for w_ in want}); print([(int(ids[k]),round(float(AZ[k]))) for k in pick])
zz=np.load('/tmp/f/lucia.npz'); KS=zz['ks']; MO=np.unpackbits(zz['m'])[:len(KS)*540*960].reshape(-1,540,960)
# pieces of glass and frame marked by hand as "not her" (origin, scale, points)
PB={5:(320,240,2.625,[(75,50),(160,40),(230,180),(205,180),(155,158),(135,148),(110,112),(80,80)]),6:(300,240,2.625,[(112,58),(200,40),(310,195),(285,193),(225,172),(180,150),(165,130),(140,95)]),7:(300,240,2.625,[(95,52),(180,40),(290,195),(262,186),(205,165),(170,148),(150,122),(125,92)]),8:(290,240,2.625,[(105,60),(190,40),(310,190),(290,188),(235,168),(195,152),(165,140),(130,115),(105,90)]),
9:(100,170,2.,[(0,0),(35,0),(45,60),(60,105),(85,140),(130,178),(158,208),(205,218),(220,235),(222,280),(200,305),(150,325),(105,343),(55,360),(0,380)]),10:(80,170,2.,[(0,0),(70,0),(85,60),(100,110),(130,145),(165,185),(195,208),(240,215),(262,235),(262,275),(235,300),(190,322),(120,350),(60,365),(0,380)]),
11:(90,90,1.448,[(0,0),(40,0),(33,60),(40,110),(58,160),(75,190),(98,222),(125,258),(165,270),(176,280),(172,310),(155,335),(130,352),(90,372),(40,385),(0,400)]),12:(80,130,1.68,[(0,0),(65,0),(70,60),(85,110),(105,155),(135,190),(165,228),(200,245),(228,250),(215,290),(195,330),(160,348),(125,362),(80,380),(0,410)]),
13:(80,60,1.3125,[(0,0),(62,0),(52,100),(62,175),(82,232),(110,262),(145,272),(166,280),(160,300),(140,335),(125,352),(90,372),(40,392),(0,405)]),14:(70,60,1.3125,[(0,0),(80,0),(70,80),(72,170),(85,222),(110,248),(135,268),(165,283),(155,305),(130,345),(118,362),(95,372),(40,398),(0,410)]),
18:(270,120,1.909,[(200,0),(160,0),(140,80),(140,140),(133,200),(126,250),(112,277),(68,284),(64,300),(66,370),(110,395),(150,420),(200,420)]),19:(270,120,1.909,[(190,0),(125,0),(128,50),(134,100),(130,170),(122,230),(110,268),(70,288),(58,305),(60,365),(80,385),(120,398),(190,420)]),21:(270,60,1.5,[(170,0),(100,0),(105,70),(116,130),(112,170),(106,230),(103,290),(88,325),(52,348),(50,420),(170,420)]),2:(0,0,.7,[(0,50),(150,50),(165,180),(140,262),(105,290),(95,308),(45,412),(0,412)])}
META=[]; GW,GH=64,72
import subprocess
CL='/home/claude/src_extract/c31b7b2a-01_LUCIA_WINDOW_3/lucia_window_char_stationary_cam_slight_lookup_center_to_up_4k_60fps.mp4'; SH=[int(ids[k]) for k in pick if 359<=ids[k]<479]; subprocess.run(['ffmpeg','-y','-v','error','-i',CL,'-vf',"select='%s',scale=1600:900:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24"%'+'.join('eq(n,%d)'%(i-359) for i in SH),'-vsync','0','-f','rawvideo','/tmp/g/her/hi.rgb'],check=True); HI=np.fromfile('/tmp/g/her/hi.rgb',np.uint8).reshape(-1,900,1600,3); print('from 4K',len(HI),len(SH)); print('same moment?',[round(float(np.abs(HI[q][::4,::4].astype(float)-A9[i][::4,::4]).mean()),1) for q,i in enumerate(SH)])
def frame(i): return HI[SH.index(i)].copy() if i in SH else np.array(A9[i])
for n_,k in enumerate(pick):
    i=int(ids[k]); im=frame(i); 
    if 350<=i<=600: im=bridge(im)
    m=cv2.resize(WHO[k].astype(np.float32),(1600,900),interpolation=cv2.INTER_CUBIC); m=(cv2.GaussianBlur(m,(0,0),1.5)>.5).astype(np.uint8); ys,xs=np.nonzero(m); x0,x1,y0=max(xs.min()-44,0),min(xs.max()+44,1600),max(ys.min()-44,0); x0-=x0%2; x1-=(x1-x0)%2; y1=900
    M=m[y0:y1,x0:x1]; I=im[y0:y1,x0:x1]; _y,_x=np.mgrid[y0:y1,x0:x1]; _r=((_x-800)/800)**2*.76+((_y-450)/450)**2*.24; VV=np.exp(-.061*_r+.439*_r*_r)[...,None]; el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); fg=cv2.erode(M,el(9),borderValue=1); bg=1-cv2.dilate(M,el(15))
    gq=Q@R[k].T+t[k]; gq=gq[:,:2]/gq[:,2:]*f/.6+[800,450]; gl=np.zeros((900,1600),np.uint8); cv2.fillPoly(gl,[np.int32(np.round(gq))],1); gl=gl[y0:y1,x0:x1]; M0=cv2.resize(MO[list(KS).index(i)],(1600,900),interpolation=cv2.INTER_NEAREST)[y0:y1,x0:x1]; lum=cv2.GaussianBlur((((I/255.-e[k][3:])/e[k][:3]).mean(-1)).astype(np.float32),(0,0),3); add=(cv2.dilate(M0,el(3))==0)&(gl>0); fg[(cv2.dilate(add.astype(np.uint8),el(6))>0)&(n_<15)]=0; bg[add&(lum>.33)&(n_<15)]=1; hb=np.zeros_like(bg)
    if n_ in PB: X_,Y_,S_,p_=PB[n_]; cv2.fillPoly(hb,[np.int32([((X_+q[0]/S_)/.75,(Y_+q[1]/S_)/.75) for q in p_])],1); bg[hb>0]=1; fg[cv2.dilate(hb,el(9))>0]=0
    tri=np.full(M.shape,.5); tri[fg>0]=1; tri[bg>0]=0
    s=1.; hs=(int(M.shape[1]*s),int(M.shape[0]*s)); Is=cv2.resize(I,hs,interpolation=cv2.INTER_AREA).astype(np.float64)/255; ts=cv2.resize(tri,hs,interpolation=cv2.INTER_NEAREST); al=estimate_alpha_cf(Is,ts,laplacian_kwargs=dict(epsilon=1e-5)); al=np.clip((al-.04)/.92,0,1); F=estimate_foreground_ml(Is,al); col=np.clip((F-e[k][3:])/e[k][:3]*cv2.resize(VV,hs)[...,None],0,1)
    out=np.dstack([col,al]); out=(out*255+.5).astype(np.uint8); cv2.imwrite('/tmp/g/her/%02d.png'%n_,out[...,[2,1,0,3]])
    # depth: head at the distance found from the rays; outside the figure the edge depth is carried on
    d=np.array(ID[k]); hc=R[k]@np.array([-6.84,-.73,2.4])+t[k]; hu=(hc[:2]/hc[2]*f+[480,270]).astype(int); d*=(1/(hc[2]-1.05))/np.median(d[hu[1]-25:hu[1]+25,hu[0]-25:hu[0]+25]); w_=cv2.erode(WHO[k],el(4),borderValue=1).astype(np.float32); acc=d*w_; ww=w_.copy(); g=np.where(w_>0,d,0)
    for r in (3,6,12,24,48): b_=cv2.GaussianBlur(ww,(0,0),r); q=cv2.GaussianBlur(acc,(0,0),r)/np.maximum(b_,1e-4); g=np.where((g==0)&(b_>.02),q,g)
    g=np.where(g==0,1/(hc[2]-1),g).astype(np.float32); g=cv2.GaussianBlur(cv2.medianBlur(g,5),(0,0),9); gx=(x0+(np.arange(GW+1)/GW)*(x1-x0))*.6; gy=(y0+(np.arange(GH+1)/GH)*(y1-y0))*.6; mx,my=np.meshgrid(gx,gy); D=1/cv2.remap(g,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); X=np.dstack([(mx-480)/f*D,(my-270)/f*D,D]); W_=(X-t[k])@R[k]; Rm=(W_-O)@B.T
    META.append(dict(i=i,az=float(AZ[k]),cam=c[k].tolist(),size=[int(hs[0]),int(hs[1])],pos=Rm.reshape(-1,3))); print(i,'%.0f'%AZ[k],hs,'z %.1f..%.1f'%(Rm[...,2].min(),Rm[...,2].max()),flush=True)
np.save('/tmp/g/her/meta.npy',META,allow_pickle=True)
T=[]
for n_ in (0,4,8,12,16,21): q=cv2.imread('/tmp/g/her/%02d.png'%n_,-1).astype(np.float32); al=q[...,3:]/255; q=q[...,:3]*al+np.array([120,150,90])*(1-al); T.append(cv2.resize(q,(620,int(620*q.shape[0]/q.shape[1])),interpolation=cv2.INTER_AREA)[:700])
h=min(q.shape[0] for q in T); cv2.imwrite('/tmp/t/cut.jpg',np.vstack([np.hstack([q[:h] for q in T[:3]]),np.hstack([q[:h] for q in T[3:]])]),[1,92])
