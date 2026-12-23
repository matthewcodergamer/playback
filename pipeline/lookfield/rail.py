import sys,subprocess; sys.path[:0]=['/tmp/f','/tmp/rife']
import numpy as np,cv2,json; from rife import synth; import recon
A9=np.memmap('ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3); A5=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3)
import subprocess as sp
Z=json.load(open('/home/claude/playback/web/data/manifest.json'))['assets']['pb_5235399553']['variants']['v1080']['url']
dec=lambda w,h: np.frombuffer(sp.run(['ffmpeg','-loglevel','error','-i','/home/claude/playback/web/'+Z,'-vf',f'scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(-1,h,w,3)
Z9=dec(1600,900)[30:]; Z5=dec(960,540)[30:]
class Cat:
    def __init__(s,a,b): s.a,s.b=a,b
    def __getitem__(s,i): return s.a[i] if i<=1108 else s.b[i-1109]
A9=Cat(A9,Z9); A5=Cat(A5,Z5)
V9=np.load('v900.npy',mmap_mode='r'); P0=np.array([20.5,-2.6]); S=736; E=1108+30
gx,gy=np.meshgrid(np.arange(1600,dtype=np.float32),np.arange(900,dtype=np.float32))
s,w=recon.bary(P0); out=np.zeros((900,1600,3),np.float32)
for a in range(3):
    d=np.zeros((540,960,2),np.float32)
    for b in range(3):
        if b!=a: d+=float(w[b])*recon.field(s[a],s[b])
    d=cv2.resize(d,(1600,900))*(1600/960); out+=w[a]*cv2.remap(np.array(V9[s[a]]),gx+d[...,0],gy+d[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
F0=np.clip(out,0,255).astype(np.uint8); f0=cv2.resize(F0,(960,540),interpolation=cv2.INTER_AREA)
enc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','20','-g','30','-bf','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','rail.mp4'],stdin=subprocess.PIPE)
n=0
def put(x):
    global n; enc.stdin.write(np.ascontiguousarray(x).tobytes()); n+=1
put(F0); B=16; T=[f0]
for k in range(1,B):
    t=k/B; t=t*t*(3-2*t); x=synth(F0,np.array(A9[S]),f0,np.array(A5[S]),t,0.5); put(x)
    if k%5==0: T.append(cv2.resize(x,(960,540)))
start=n
for i in range(S,E+1):
    put(A9[i])
    if i<E: put(synth(np.array(A9[i]),np.array(A9[i+1]),np.array(A5[i]),np.array(A5[i+1]),.5,0.5))
enc.stdin.close(); enc.wait(); T.append(np.array(A5[S])); cv2.imwrite('bridge.jpg',np.hstack([cv2.resize(x,(480,270)) for x in T])[...,::-1])
json.dump({'fps':60,'frames':n,'bridge':B,'src_start':S,'P0':P0.tolist()},open('rail.json','w')); print('frames',n)
