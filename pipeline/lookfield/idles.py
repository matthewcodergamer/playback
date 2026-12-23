# living stops on the walk. Position u counts recorded frames of the take: 736..1138, then 1139+i for the clip that follows.
# A stop is the recorded standing-still stretch played at a wandering, slowed pace; every shown frame is a recorded one or a RIFE in-between.
import sys,subprocess,json; sys.path[:0]=['/tmp/f','/tmp/rife']; import numpy as np,cv2; from rife import synth
A9=np.memmap('ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3);A5=np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3);z9,z5,q9,q5=(np.load(f'{k}.npy',mmap_mode='r') for k in ('z900','z540','q900','q540'))
def F(u,hi): return np.array((A9 if hi else A5)[u]) if u<=1108 else np.array((z9 if hi else z5)[u-1109+30]) if u<=1138 else np.array((q9 if hi else q5)[u-1139])
def at(u):
    i=int(np.floor(u)); t=u-i
    if t<.04: return F(i,1)
    if t>.96: return F(i+1,1)
    return synth(F(i,1),F(i+1,1),F(i,0),F(i+1,0),float(t),.5)
def enc(name): return subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','23','-g','30','-bf','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',name],stdin=subprocess.PIPE)
def wander(lo,hi,n):
    """a smooth closed path through [lo,hi] that starts and ends at the forward end, never pausing for long"""
    t=np.linspace(0,2*np.pi,n,endpoint=False); w=.5+.30*np.cos(t)+.14*np.cos(2*t+.0)+.16*np.cos(3*t); w=(w-w.min())/(w.max()-w.min()); w=np.roll(w,-int(np.argmax(w))); return lo+(hi-lo)*w
if __name__!='__main__': wanted=()
else: wanted=(('table',1012,1033,210),('zoey',1139+9,1139+42,210))
R={}
for name,lo,hi,n in wanted:
    p=wander(lo,hi,n); e=enc(f'idle_{name}.mp4')
    for u in p: e.stdin.write(np.ascontiguousarray(at(u)).tobytes())
    e.stdin.close(); e.wait(); R[name]={'u':[round(float(x),2) for x in p],'speed':float(np.abs(np.diff(p)).mean())}; print(name,'mean pace %.2f recorded frames per shown frame'%R[name]['speed'],flush=True)
if wanted: json.dump(R,open('idles.json','w'))
