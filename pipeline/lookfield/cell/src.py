# frames of the prison cell from four playthroughs, with the recorded button prompts taken out
import sys; sys.path[:0]=['/tmp/g','/tmp/f']; import numpy as np,cv2,subprocess,glob; from takes import mm,idx,tm,INFO; from PIL import Image,ImageDraw,ImageFont
O='/home/claude/playback/assets/originals/'; A_=glob.glob(O+'50/503a*.mp4')[0]; B_=glob.glob(O+'be/be4f*.mkv')[0]
E9=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3); z9=np.load('/tmp/f/z900.npy',mmap_mode='r'); q9=np.load('/tmp/f/q900.npy',mmap_mode='r')
FONT=None
def font(s):
    import os
    for p in ('/tmp/g/kumbh.ttf','/usr/share/fonts/truetype/lato/Lato-Regular.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if p and os.path.exists(p): return ImageFont.truetype(p,s)
def textmask(c,thr=150,sat=60,grow=3):
    mx=c.max(-1).astype(int); mn=c.min(-1).astype(int); return cv2.dilate((((mn>thr)&(mx-mn<sat))).astype(np.uint8),np.ones((2*grow+1,2*grow+1)))
def fill(o,x0,y0,x1,y1,m,r=4):
    P=24; a,b,c,d=max(0,x0-P),max(0,y0-P),min(1600,x1+P),min(900,y1+P); M=np.zeros((d-b,c-a),np.uint8); M[y0-b:y1-b,x0-a:x1-a]=m; o[b:d,a:c]=cv2.inpaint(o[b:d,a:c],M,r,cv2.INPAINT_TELEA); return o
_tag=None
def box(o):
    """'Hold L2 to interact.' -> same box, wording without a PlayStation button"""
    global _tag
    x0,y0,x1,y1=29,242,261,282; c=o[y0:y1,x0:x1]; g=cv2.cvtColor(c,cv2.COLOR_RGB2GRAY); 
    if (g>170).sum()<350: return o                                # box not up (or still fading)
    col=np.median(c.reshape(-1,3)[g.ravel()<70],0) if (g<70).sum()>1500 else None
    if col is None: return o
    m=cv2.dilate((g>col.mean()+16).astype(np.uint8),np.ones((5,5))); c[m>0]=col; c[:]=np.where(m[...,None]>0,col,cv2.GaussianBlur(c,(0,0),1.2)).astype(np.uint8)
    if _tag is None:
        im=Image.new('L',(x1-x0,y1-y0),0); ImageDraw.Draw(im).text((13,(y1-y0)/2+1),'Interact to talk.',255,font(24),anchor='lm'); _tag=np.array(im,np.float32)[...,None]/255
    o[y0:y1,x0:x1]=(c*(1-_tag)+np.array([235,235,235])*_tag).astype(np.uint8); return o
_Z=None
def zoeytag(o):
    global _Z
    if _Z is None: c=q9[5][760:900,1400:1600]; _Z=cv2.dilate((c.min(-1)>120).astype(np.uint8),np.ones((9,9))); _Z[69:80,0:178]=1
    return fill(fill(o,1400,760,1600,900,_Z,5),1330,826,1402,842,np.ones((16,72),np.uint8)*(np.abs(np.arange(16)-8)<4)[:,None].astype(np.uint8),3)
_Y=None
def plate():
    global _Y
    if _Y is None:
        g=lambda t,n:np.median(np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-ss',str(t),'-i',A_,'-frames:v',str(n),'-vf','scale=1600:900','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(-1,900,1600,3),0).astype(np.uint8)
        P,R=g(664.75,12),g(640.,9); k=np.zeros((900,1600),np.uint8); k[600:900,850:1600]=255; k[690:900,1430:1600]=0; gr=lambda x:cv2.cvtColor(x,cv2.COLOR_RGB2GRAY)
        p0=cv2.goodFeaturesToTrack(gr(R),400,.005,7,mask=k); p,st,_=cv2.calcOpticalFlowPyrLK(gr(R),gr(P),p0,None,winSize=(41,41),maxLevel=5); ok=st.ravel()>0; H,inl=cv2.findHomography(p[ok],p0[ok],cv2.RANSAC,1.5); print('plate: points',int(inl.sum()),'of',int(ok.sum()))
        _Y=cv2.warpPerspective(P,H,(1600,900),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return _Y
YR=(1370,640,1600,900); _ya=None
_lt={}
def lettering(ts=(622.3,632.,644.5,653.2)):
    if ts in _lt: return _lt[ts]
    m=np.zeros((260,230),np.uint8)
    for t in ts:                      # every wording the corner ever shows
        c=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-ss',str(t),'-i',A_,'-frames:v','1','-vf','scale=1600:900','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(900,1600,3)[640:900,1370:1600]; mn=c.min(-1).astype(int); m|=((mn>205)&(c.max(-1)-mn<28)).astype(np.uint8)
    m[:60]=0; m[190:200]|=0; m[191:199,60:205]=1; m[:200]=m[:200] if len(ts)>1 else m[:200]; m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((13,13))); _lt[ts]=cv2.GaussianBlur(cv2.dilate(m,np.ones((13,13))).astype(np.float32),(0,0),2); return _lt[ts]
def yolandatag(o):
    """the camera never moves during this talk, so the corner without text comes from the end of it"""
    global _ya
    x0,y0,x1,y1=YR; p=plate()[y0:y1,x0:x1].astype(np.float32); c=o[y0:y1,x0:x1]
    if _ya is None: _ya=np.zeros((y1-y0,x1-x0),np.float32); _ya=lettering()[...,None]
    X0,Y0=1200,540; C=o[Y0:900,X0:1600].astype(np.float32); Q=plate()[Y0:900,X0:1600].astype(np.float32); v=np.ones(C.shape[:2],np.float32); v[690-Y0:896-Y0,1440-X0:1596-X0]=0; v=v[...,None]; B=lambda z:cv2.GaussianBlur(z,(0,0),48)
    L=lambda z:z.mean(-1,keepdims=True); ok=(v[...,0]>0)&(L(Q)[...,0]>90); hue=np.median(C[ok]/L(C)[ok]/np.maximum(Q[ok]/L(Q)[ok],.05),0)
    gain=(np.clip(B(L(C)*v)[...,None]/(B(L(Q)*v)[...,None]+1e-3),.3,1.8)*hue)[y0-Y0:y1-Y0,x0-X0:x1-X0]
    c[:]=np.clip(c*(1-_ya)+p*gain*_ya,0,255).astype(np.uint8); return o
def sub(o):
    x0,y0,x1,y1=520,775,1080,850; return fill(o,x0,y0,x1,y1,textmask(o[y0:y1,x0:x1],165,45,3),4)
def guardtag(o):
    x0,y0,x1,y1=1400,820,1600,900; c=o[y0:y1,x0:x1]; m=textmask(c,205,60,4); pk=((c[...,0]>200)&(c[...,1]<150)&(c[...,2]>120)).astype(np.uint8); m|=cv2.dilate(pk,np.ones((9,9)))
    if m.sum()<300: return o
    yy,xx=np.ogrid[:y1-y0,:x1-x0]; m[(xx-155)**2+(yy-60.5 if False else yy-52)**2<21**2]=1; return fill(o,x0,y0,x1,y1,m,4)
def clean(k,i,o):
    t=i if k in('E','z','q') else tm(k,i)
    if k=='E' and t>=1080 or k=='z' or k=='q' and t<52: o=box(o)
    if k=='z' and t>=40 or k=='q' or k in('a1','A') and t<617.3: o=zoeytag(o)
    if k in('a1','a2','A') and t>621.2: o=yolandatag(o) if 621.85<t<663.75 else fill(o,*YR,(lettering((621.95,622.3))>.3).astype(np.uint8),4) if t<664.3 else o
    if k=='s2' and t>571.2: o=box(o)
    if k in('a3',) and 676.2<t<682.4: o=guardtag(o)
    return o
_c={}
def F(k,i,raw=False):
    if (k,i) in _c: return _c[(k,i)]
    a=E9[i] if k=='E' else z9[i] if k=='z' else q9[i] if k=='q' else mm(k,1)[i]; o=np.ascontiguousarray(a).copy(); o=o if raw else clean(k,i,o)
    if len(_c)>40: _c.pop(next(iter(_c)))
    _c[(k,i)]=o; return o
lo=lambda o: cv2.resize(o,(960,540),interpolation=cv2.INTER_AREA)
def stream(k,t0,t1):
    """recorded 30 fps frames straight from the file (long still stretches)"""
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-ss',f'{t0:.4f}','-i',A_ if k=='A' else B_,'-t',f'{t1-t0:.4f}','-an','-vf','scale=1600:900','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE); n=0
    while True:
        b=p.stdout.read(4320000)
        if len(b)<4320000: break
        o=np.frombuffer(b,np.uint8).reshape(900,1600,3).copy(); t=t0+n/30.
        if t<617.3: o=zoeytag(o)
        elif 621.85<t<663.75: o=yolandatag(o)
        elif t<664.3 and t>663: o=fill(o,*YR,(lettering((621.95,622.3))>.3).astype(np.uint8),4)
        elif 676.2<t<682.4: o=guardtag(o)
        n+=1; yield o
if __name__=='__main__':
    INFO['A']=(0,30.); T=[('E',1096),('q',5),('q',55),('s2',162),('a1',372),('a1',362),('a1',75),('a2',9),('a3',258),('a3',288)]; im=[]
    for k,i in T: o=F(k,i); im.append(np.hstack([o[200:330,0:330],o[640:900,1200:1600][-130:]]))
    n=next(stream('A',632.,632.1)); im.append(np.hstack([n[200:330,0:330],n[640:900,1200:1600][:130]])); im.append(np.hstack([mm('a2',1)[9][200:330,0:330],mm('a2',1)[9][640:900,1200:1600][:130]])); im.append(np.hstack([n[200:330,0:330],n[640:900,1200:1600][-130:]]))
    for t in (454.64,455.6,456.84): o=sub(np.array(mm('b',1)[idx('b',t)])); im.append(o[745:875,500:1230])
    cv2.imwrite('/tmp/g/clean.png',np.vstack([np.pad(x,((0,4),(0,0),(0,0))) for x in im])[...,::-1])
