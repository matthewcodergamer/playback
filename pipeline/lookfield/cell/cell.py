# every path through the cell as one 60 fps film; moving stretches get computed in-betweens, long still talks keep their recorded frames
import sys,subprocess,json,time; sys.path[:0]=['/tmp/g','/tmp/f','/tmp/rife']; import numpy as np,cv2; from src import *; from rife import synth
OUT='/tmp/g/cell.mp4'; marks={}; n=0; T0=time.time()
enc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','23','-g','20','-keyint_min','20','-sc_threshold','0','-bf','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
def put(o,k=1):
    global n
    for _ in range(k): enc.stdin.write(np.ascontiguousarray(o).tobytes()); n+=1
def key():                                                       # a jump target must be a key frame
    while n%20: put(last[0])
last=[None]
def show(o,k=1): put(o,k); last[0]=o
def mark(name): marks[name]=round(n/60,4); print(name,marks[name],'%.0fs'%(time.time()-T0),flush=True)
def bridge(p,q,m):
    a,b=lo(p),lo(q)
    for i in range(1,m): t=i/m; t=t*t*(3-2*t); show(synth(p,q,a,b,t,.5))
def smooth(k,i0,i1):                                             # recorded frames i0..i1 with one in-between each
    for i in range(i0,i1):
        a,b=F(k,i),F(k,i+1); show(a); show(synth(a,b,lo(a),lo(b),.5,.5))
    show(F(k,i1))
def hold(it):
    for o in it: show(o,2)
rail=subprocess.Popen(['ffmpeg','-loglevel','error','-i','/tmp/f/rail.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE); rn=0
def railto(a,b,cl=False):
    global rn
    while rn<=b:
        x=rail.stdout.read(4320000); o=np.frombuffer(x,np.uint8).reshape(900,1600,3)
        if rn>=a: o=o.copy(); u=736+(rn-16)/2; o=box(o) if cl and u>=1080 else o; o=zoeytag(o) if cl and u>=1118 else o; show(o)
        rn+=1
E=lambda u:16+(u-736)*2; C=F('s1',idx('s1',568.)); Y=F('a1',idx('a1',621.97)); K=lambda k,t:F(k,idx(k,t))
seg={}
def begin(s): key(); seg[s]=[round(n/60,4)]; mark(s)
def end(s): seg[s].append(round((n-1)/60,4))
begin('w'); railto(0,E(977)); bridge(F('E',977),C,16); show(C); end('w')
begin('tz'); show(C); bridge(C,F('E',1040),18); railto(E(1040),E(1052)); mark('step1'); railto(E(1052)+1,E(1080)); mark('step2'); railto(E(1080)+1,E(1108)); mark('step3'); railto(E(1108)+1,E(1138))
a,b=F('z',59),F('q',0); show(synth(a,b,lo(a),lo(b),.5,.5)); smooth('q',0,9); mark('zoey0')                # u=1139+9
marks['q9']=round((n-1)/60,4); hold(F('q',i) for i in range(10,60)); marks['q42']=round(marks['q9']+33/30,4)
d=[np.abs(q9[59][::4,::4].astype(int)-mm('a1',1)[i][::4,::4]).mean() for i in range(6,30)]; j=6+int(np.argmin(d)); print('clip ends on frame',j,round(tm('a1',j),2),[round(x,1) for x in d][:24])
marks['zoey_talk']=round(n/60,4); hold(F('a1',i) for i in range(j+1,idx('a1',617.0))); marks['a1@']=[round(n/60,4),617.0]; smooth('a1',idx('a1',617.0),idx('a1',621.97)); mark('yol')
marks['intro']=[round(n/60,4),622.0]; hold(stream('A',622.0,630.9)); mark('opts'); end('tz')
begin('uranus'); hold(stream('A',633.9,642.95)); end('uranus')
begin('mars'); hold(stream('A',645.6,652.35)); end('mars')
begin('venus'); hold(stream('A',654.3,665.2)); end('venus')
begin('d'); show(C); g=K('s2',569.42); bridge(C,g,16)
for i in range(idx('s2',569.42),idx('s2',571.73)+1): show(F('s2',i))
bridge(K('s2',571.73),Y,18); show(Y); end('d')
begin('zl'); p,q=F('q',40),K('a1',619.2); show(p); bridge(p,q,16); smooth('a1',idx('a1',619.2),idx('a1',621.97)); end('zl')
begin('bunk'); p,q=K('a4',665.2),K('a3',669.6); show(p); bridge(p,q,16); marks['bunk@']=[round(n/60,4),669.6]; i0=idx('a3',669.6)
for name,t in (('bunk12',672.3),('turn',674.15),('talk_guard',677.3)): i1=idx('a3',t); smooth('a3',i0,i1); mark(name); i0=i1+1; x=F('a3',i1); y=F('a3',i0); show(synth(x,y,lo(x),lo(y),.5,.5))
hold(F('a3',i) for i in range(i0,idx('a3',680.0))); marks['guard@']=[round(n/60,4),680.0]; smooth('a3',idx('a3',680.0),idx('a3',681.05)); mark('guard'); smooth('a3',idx('a3',681.05)+1,idx('a3',688.6)); end('bunk')
begin('door'); p,q=sub(np.array(mm('b',1)[idx('b',456.84)])),K('b',459.91); show(p); bridge(p,q,10); marks['door@']=[round(n/60,4),round(tm('b',idx('b',459.91)),3)]
i0=idx('b',459.91)
for name,t in (('dstep',461.35),('dopen',463.2)): i1=idx('b',t); smooth('b',i0,i1); mark(name); i0=i1+1; x=F('b',i1); y=F('b',i0); show(synth(x,y,lo(x),lo(y),.5,.5))
smooth('b',i0,idx('b',467.25)); mark('gdoor'); smooth('b',idx('b',467.25)+1,idx('b',477.3)); end('door')
key(); enc.stdin.close(); enc.wait(); json.dump({'marks':marks,'seg':seg,'frames':n},open('/tmp/g/cell.json','w'),indent=1); print('frames',n,'%.0fs'%(time.time()-T0),'done')
