# the Zoey talk and "Alright, come on." laid into the main game's walk, from the clean recordings, timed by the subtitles
import soundfile as sf,numpy as np,json,subprocess,hashlib,shutil,scipy.signal as ss
W='/home/claude/playback/web/'; SR=48000
subprocess.run(['ffmpeg','-v','error','-y','-i',W+'look/cell.sound.bin','-c:a','pcm_f32le','/tmp/a/old.wav'],check=True); T,_=sf.read('/tmp/a/old.wav',dtype='float32'); T=T.copy(); m,_=sf.read('/tmp/a/f/m.wav',dtype='float32'); v,_=sf.read('/tmp/a/f/v.wav',dtype='float32')
rms=lambda x: np.sqrt((x**2).mean()); loud=lambda x: np.sqrt(np.percentile((x.mean(1)[:len(x)//2400*2400].reshape(-1,2400)**2).mean(1),85))
ref=np.median([loud(T[int(a*SR):int(b*SR)]) for a,b in ((26.8,29.6),(30.0,32.4),(32.5,34.8),(53.5,57.8))]); print('voices in the walk %.1f dB'%(20*np.log10(ref)))
D=json.load(open(W+'data/lookfield.json')); q=D['cell']['cues']
def gate(x,noise):                                                  # takes the room hum out of a line, measured just before it
    f,t,S=ss.stft(x.T,SR,nperseg=2048,noverlap=1536); _,_,N=ss.stft(noise.T,SR,nperseg=2048,noverlap=1536); n=np.sqrt((np.abs(N)**2).mean(-1,keepdims=True)); g=np.clip(1-(1.7*n/np.maximum(np.abs(S),1e-9))**2,.06,1); g=ss.medfilt(g,(1,3,3)); return ss.istft(S*g,SR,nperseg=2048,noverlap=1536)[1].T[:len(x)].astype(np.float32)
def lay(c,t):
    c=c*(ref/loud(c)); k=int(.03*SR); c=c.copy(); w=np.linspace(0,1,k)[:,None]; c[:k]*=w; c[-k:]*=w[::-1]; i=int(t*SR); assert rms(T[i:i+len(c)])<ref*.25,(t,rms(T[i:i+len(c)])/ref); T[i:i+len(c)]=c; q.append([round(t,3),round(t+len(c)/SR,3)])
cut=lambda x,a,b: x[int(a*SR):int(b*SR)]
O=36.98-.021
for a,b in ((14.02,15.42),(15.62,18.92),(19.32,23.46)): lay(cut(m,a+O,b+O),a)
a=cut(v,64.42,65.72); lay(gate(a,cut(v,65.95,67.2)),75.77-.25)
q.sort(); assert all(x[1]<=y[0]+.17 for x,y in zip(q,q[1:])),q; T/=max(1,np.abs(T).max()/.98)
sf.write('/tmp/a/new.wav',T,SR,subtype='FLOAT'); subprocess.run(['ffmpeg','-y','-v','error','-i','/tmp/a/new.wav','-c:a','aac','-b:a','144k','-movflags','+faststart','-f','ipod','/tmp/a/cell.m4a'],check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/a/cell.m4a','-c:a','pcm_f32le','/tmp/a/chk.wav'],check=True); C,_=sf.read('/tmp/a/chk.wav',dtype='float32'); A,B=T[int(27*SR):int(29*SR),0],C[int(27*SR):int(29*SR),0]; k=np.argmax(ss.correlate(B,A))-len(A)+1; print('shift after packing',k/SR*1000,'ms')
shutil.copy('/tmp/a/cell.m4a',W+'look/cell.sound.bin'); b=open('/tmp/a/cell.m4a','rb').read(); D['files']['sound'].update(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)); json.dump(D,open(W+'data/lookfield.json','w'),indent=1); print('cues',len(q),len(b)//1024,'KB'); sf.write('/tmp/a/chk16.wav',ss.resample_poly(C.mean(1),1,3),16000)
