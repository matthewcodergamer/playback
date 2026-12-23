# sound track and map of the cell -> web/look, web/data/lookfield.json
import json,subprocess,hashlib,shutil,numpy as np,os
G='/tmp/g/'; W='/home/claude/playback/web/'; C=json.load(open(G+'cell.json')); M,SG=C['marks'],C['seg']; ID=json.load(open(G+'idles2.json')); SR=48000
A=lambda t: M['a1@'][0]+t-M['a1@'][1]                                   # walk from Zoey, recorded time -> film time
intro=lambda t: M['intro'][0]+t-M['intro'][1]; bunk=lambda t: M['bunk@'][0]+t-M['bunk@'][1] if t<677.3 else M['talk_guard']+t-677.3 if t<680 else M['guard@'][0]+t-680.
door=lambda t: M['door@'][0]+t-M['door@'][1]; E=lambda u: M['step1']-1/60+(u-1052)/30; wE=lambda u:(16+(u-736)*2)/60; way=lambda s,t0:(lambda t:SG[s][0]+t-t0)
ur,ma,ve=way('uranus',633.9),way('mars',645.6),way('venus',654.3)
# checks: positions computed two ways
print('check bunk12 %.3f %.3f | gdoor %.3f %.3f | guard %.3f %.3f | yol %.3f %.3f | q %.3f'%(bunk(672.3),M['bunk12'],door(467.25),M['gdoor'],bunk(681.05),M['guard'],A(621.97),M['yol'],E(1138)+11/30-M['q9']))
e48=np.load('/tmp/f/a48.npy'); b48=np.fromfile(G+'b.f32',np.float32).reshape(-1,2); n=int((C['frames']/60+1)*SR); T=np.zeros((n,2),np.float32); cues=[]
def lay(src,s0,s1,t,gain=1.,step=None,fade=.03):
    """recorded sound s0..s1 placed at film time t; long walking sound is cut into short pieces at its quietest points"""
    c=src[int(s0*SR):int(s1*SR)]*gain; k=min(len(c)//2,int(fade*SR)); w=np.linspace(0,1,k)[:,None]; c=c.copy(); c[:k]*=w; c[-k:]*=w[::-1]; i=int(t*SR); T[i:i+len(c)]+=c[:max(0,n-i)]
    if step is None: cues.append([round(t,3),round(t+len(c)/SR,3)]); return
    h=2400; r=np.sqrt((c[:len(c)//h*h].reshape(-1,h,2)**2).mean((1,2))); q=[0]; i=int(step/.05)
    while i<len(r)-6: j=i-4+int(np.argmin(r[i-4:i+6])); q.append(j); i=j+int(step/.05)
    q.append(len(c)/h); cues.extend([[round(t+a*.05,3),round(t+b*.05,3)] for a,b in zip(q,q[1:])])
Bt=lambda t:t-413.
w0=wE(736); lay(e48,736/30,977/30,w0,1,.9)                                                                  # turning from the window, the run-in
lay(e48,1040/30,1108.8/30,E(1040),1,.8)                                                                     # table -> Zoey
lay(b48,Bt(419.3),Bt(421.9),A(619.35),1,.8); lay(b48,Bt(419.3),Bt(421.9),SG['zl'][0]+.35,1,.8)              # Zoey -> Yolanda
lay(b48,Bt(414.8),Bt(417.3),SG['d'][0]+.3,1,.8)                                                            # table -> Yolanda
L=lambda a,b,f,t: lay(b48,Bt(a)-.12,Bt(b)+.12,f(t)-.12,1,None,.05)
for a,b,t in ((424.37,426.97,622.67),(427.64,429.81,625.9),(430.11,432.18,628.4)): L(a,b,intro,t)
for a,b,t in ((436.81,438.95,634.5),(439.38,442.92,637.07)): L(a,b,ur,t)
for a,b,t in ((448.49,449.63,654.73),(449.99,454.13,656.23),(454.63,458.77,660.87)): L(a,b,ve,t)
lay(b48,Bt(459.5),Bt(462.2),bunk(669.75),.9,.8); lay(b48,Bt(459.5),Bt(462.2),bunk(672.6),.9,.8)
L(464.44,466.9,bunk,677.53); lay(b48,Bt(467.1),Bt(468.5),bunk(681.1),1,.7); L(468.67,470.74,bunk,683.07); L(470.88,473.94,bunk,685.23)
lay(b48,Bt(459.92),Bt(464.3),door(459.92),1,.8); L(464.44,466.9,door,464.44); lay(b48,Bt(467.05),Bt(468.5),door(467.05),1,.7); lay(b48,Bt(468.6),Bt(476.05),door(468.6),1,None,.08)
cues.sort(); print('cues',len(cues),'peak %.2f'%np.abs(T).max()); assert all(a[1]<=b[0]+.17 for a,b in zip(cues,cues[1:])),[(a,b) for a,b in zip(cues,cues[1:]) if a[1]>b[0]+.17]
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','aac','-b:a','128k','-movflags','+faststart',G+'cell.m4a'],input=np.clip(T,-1,1).astype(np.float32).tobytes(),check=True)
R=lambda x:round(float(x),3); end=lambda s:R(SG[s][1])
ways={'w':{'from':0,'stops':[{'node':'table','t':end('w')}]},
 'tz':{'from':R(SG['tz'][0]),'stops':[{'node':k,'t':R(M[k]),'pass':True} for k in ('step1','step2','step3')]+[{'node':'zoey','t':R(M['q42'])},{'node':'zafter','t':R(A(619.15)),'pass':True},{'node':'yolanda','t':R(M['yol'])},{'node':'answers','t':end('tz')}]},
 'zl':{'from':R(SG['zl'][0]),'stops':[{'node':'yolanda','t':end('zl')}]}, 'd':{'from':R(SG['d'][0]),'stops':[{'node':'yolanda','t':end('d')}]},
 'uranus':{'from':R(SG['uranus'][0]),'stops':[{'node':'answers','t':end('uranus')}]},'mars':{'from':R(SG['mars'][0]),'stops':[{'node':'answers','t':end('mars')}]},'venus':{'from':R(SG['venus'][0]),'stops':[{'node':'yfree','t':end('venus')}]},
 'bunk':{'from':R(SG['bunk'][0]),'stops':[{'node':'bunk12','t':R(M['bunk12']),'pass':True},{'node':'turn','t':R(M['turn']),'pass':True},{'node':'guard','t':R(M['guard'])},{'t':end('bunk'),'end':True}]},
 'door':{'from':R(SG['door'][0]),'stops':[{'node':'dstep','t':R(M['dstep']),'pass':True},{'node':'gdoor','t':R(M['gdoor'])},{'t':R(door(476.6)),'end':True}]}}
go=[{}]; fromY=[{'dir':'left','seg':'bunk','x':0},{'dir':'ahead','seg':'door','x':41.}]
nodes={'table':{'seg':'w','strip':'table','exits':[{'dir':'left','seg':'tz','x':0},{'dir':'ahead','seg':'d','x':0}],'hint':'LOOK: turn the camera · MOVE left: Zoey · MOVE up: Yolanda'},
 **{k:{'seg':'tz','exits':go} for k in ('step1','step2','step3','zafter')},
 'zoey':{'seg':'tz','u':[R(x) for x in ID['zoey']],'talk':{'prompt':'Talk to Zoey'},'exits':[{'seg':'zl'}]},
 'yolanda':{'seg':'tz','strip':'yolanda','alt':True,'talk':{'prompt':'Talk to Yolanda','t':R(intro(622.5))},'exits':fromY},
 'answers':{'seg':'tz','ask':[{'id':'venus','text':'Venus','btn':3,'seg':'venus'},{'id':'mars','text':'Mars','btn':0,'seg':'mars'},{'id':'uranus','text':'Uranus','btn':2,'seg':'uranus'}]},
 'yfree':{'seg':'venus','strip':'yolanda','exits':fromY,'hint':'LOOK: turn the camera · MOVE left: the bunks · MOVE right: the cell door'},
 'bunk12':{'seg':'bunk','exits':go},'turn':{'seg':'bunk','exits':go},'guard':{'seg':'bunk','exits':go,'hint':'MOVE: go with the guard'},'dstep':{'seg':'door','exits':go},'gdoor':{'seg':'door','exits':go,'hint':'MOVE: go with the guard'}}
for s,w in ways.items():
    for q in w['stops']:
        N=nodes.get(q.get('node'))
        if N is not None:
            N['still']=q['node']
            if N['seg']==s: N['t']=q['t']
assert all('t' in N and 'still' in N for N in nodes.values()),nodes
scripted=[[0,end('w')],[R(M['q42'])-2,R(A(618.95))],[R(intro(622.4)),end('tz')]]+[[R(SG[s][0]),end(s)] for s in ('uranus','mars','venus')]+[[R(bunk(675.4)),R(M['guard'])-.05],[R(bunk(682.3)),end('bunk')],[R(door(462.3)),R(M['gdoor'])-.05],[R(door(468.0)),end('door')]]
scripted[1][0]=R(M['q42'])+.02
json.dump({'ways':ways,'nodes':nodes},open(G+'map.json','w'),indent=1)
D=json.load(open(W+'data/lookfield.json')); F={k:v for k,v in D['files'].items() if k in('core','views')}; F.update(json.load(open(G+'man_paths.json')))
for f in os.listdir(W+'look'):
    if f.startswith('window.') and f not in ('window.core.bin','window.views.bin') or f.startswith('cell.') and not any(x in f for x in ('.core.','.views.')): os.remove(W+'look/'+f)
SRC={'cell':'cell_web.mp4','sound':'cell.m4a',**{'idle_'+N['still']:f"idle_{N['still']}.mp4" for N in nodes.values()}}
for k,f in SRC.items():
    p=G+f if os.path.exists(G+f) else '/tmp/f/'+f; fn=f'cell.{k}.bin'; shutil.copy(p,W+'look/'+fn); b=open(p,'rb').read(); F[k]={'url':'look/'+fn,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
D.pop('to',None); wk=D['walk']; D={**D,'to':'zoey','files':F,'walk':{'from':wk['from'],'via':wk['via']},'cell':{'first':'w','strips':['table','yolanda'],'ways':ways,'nodes':nodes,'scripted':scripted,'cues':cues}}
json.dump(D,open(W+'data/lookfield.json','w'),indent=1); print('total %.1f MB'%(sum(v['bytes'] for v in F.values())/1048576),{k:round(v['bytes']/1048576,1) for k,v in F.items()})
