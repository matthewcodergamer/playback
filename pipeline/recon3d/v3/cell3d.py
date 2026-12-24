# sounds of the 3D cell, all cut from the recordings that have clean game sound
import soundfile as sf,numpy as np,json,subprocess,os
SR=48000; W='/home/claude/playback/web/lab/w3d/'; r=lambda k: sf.read('/tmp/a/f/%s.wav'%k,dtype='float32')[0]; m=r('m')
db=lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9); out=[np.zeros(int(.2*SR),np.float32)]; at={}; pos=lambda: sum(len(o) for o in out)/SR
def put(n,x,lvl,fi=.012,fo=.06):
    x=x*10**((lvl-db(x[np.abs(x)>np.abs(x).max()*.08]))/20); a,b=int(fi*SR),int(fo*SR); x=x.copy(); x[:a]*=np.linspace(0,1,a); x[-b:]*=np.linspace(1,0,b)**1.5; pk=np.abs(x).max(); x=np.tanh(x*1.0) if pk>.9 else x; at[n]=[round(pos(),4),round(len(x)/SR,4)]; out.extend([x.astype(np.float32),np.zeros(int(.25*SR),np.float32)])
c=lambda a,b: m[int((a-.021)*SR):int((b-.021)*SR)].mean(1)
for i,(a,b) in enumerate(((85.36,85.70),(85.89,86.24),(86.40,86.78),(86.95,87.30),(87.47,87.82),(88.02,88.36),(88.50,88.86),(89.03,89.36))): put('step%d'%i,c(a,b),-25)
g=10**(0/20)
def talk(n,a,b): put(n,c(a,b),-17,.03,.15)
talk('window',18.18,26.05); talk('toilet',32.42,39.10)
s=np.concatenate(out); s/=max(1,np.abs(s).max()/.97); sf.write('/tmp/a/s.wav',s,SR,subtype='FLOAT')
# quiet room: four voiceless stretches from four recordings, faded into each other, closing on itself
P=[r('gd')[int(2.6*SR):int(11.4*SR)],r('gd')[int(14.2*SR):int(23.2*SR)],r('g3')[int(5.4*SR):int(9.6*SR)],r('v')[int(14.4*SR):int(21.8*SR)],r('g1')[int(11.0*SR):int(15.8*SR)]]; P=[p*10**((-33-db(p))/20) for p in P]; F=int(1.2*SR); w=np.sin(np.linspace(0,np.pi/2,F))[:,None]; L=P[0]
for p in P[1:]: L=np.concatenate([L[:-F],L[-F:]*w[::-1]+p[:F]*w,p[F:]])
loop=np.concatenate([L[-F:]*w[::-1]+L[:F]*w,L[F:-F]]); n=len(loop); lead=int(.5*SR); bed=np.concatenate([loop[-lead:],loop,loop[:lead]]); sf.write('/tmp/a/b.wav',bed,SR,subtype='FLOAT')
for a,b,k in (('s','sound.m4a','96k'),('b','room.m4a','80k')): subprocess.run(['ffmpeg','-y','-v','error','-i','/tmp/a/%s.wav'%a,'-c:a','aac','-b:a',k,'-movflags','+faststart',W+b],check=True); print(b,os.path.getsize(W+b)//1024,'KB')
J=json.load(open(W+'scene.json')); J['sound']=dict(at=at,loop=[.5,round(.5+n/SR,4)],say=dict(window=[[18.3-18.18,20.5-18.18,'Lu, you staring at that window again?'],[21.4-18.18,22.07-18.18,'Mm-hmm.'],[22.47-18.18,24.33-18.18,'You can look out there all day, girl.'],[24.67-18.18,25.97-18.18,"Ain't nothin' gonna change."]],toilet=[[32.57-32.42,35.2-32.42,'Uhh, sorry about that.'],[35.27-32.42,36.23-32.42,'Really?'],[36.57-32.42,37.47-32.42,"They're late."],[37.47-32.42,39.03-32.42,'Yeah? Damn.']]))
for v in J['sound']['say'].values():
    for q in v: q[0],q[1]=round(q[0],2),round(q[1],2)
json.dump(J,open(W+'scene.json','w'),separators=(',',':')); print(at,'loop %.1f s'%(n/SR))
