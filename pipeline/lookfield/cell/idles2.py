import sys,json; sys.path[:0]=['/tmp/g','/tmp/f','/tmp/rife']; import numpy as np,cv2; from src import *; from rife import synth; from idles import enc,wander; from stills import align; from rembg import new_session,remove
M=json.load(open('/tmp/g/cell.json'))['marks']; R=json.load(open('/tmp/g/idles2.json')) if len(sys.argv)>1 else {}; prev=[]; ONLY=set(sys.argv[1:])
def note(name,fr): prev.append(np.hstack([cv2.resize(fr[int(len(fr)*q)],(400,225)) for q in (0,.25,.5,.75)]+[np.clip(np.max([np.abs(fr[int(len(fr)*q)][::4,::4].astype(int)-fr[0][::4,::4]).max(-1) for q in np.linspace(.05,.95,12)],0)*4,0,255).astype(np.uint8)[...,None].repeat(3,2).repeat(4,0)[:225].repeat(4,1)[:,:400]])); print(name,'done',flush=True)
def loop(name,fr,n,t0=None,per=None,hud=None):
    if ONLY and name not in ONLY: return
    """a recorded standing stretch at a wandering, slowed pace"""
    p=wander(0,len(fr)-1,n); e=enc(f'/tmp/g/idle_{name}.mp4'); k=[]
    for u in p:
        i=int(np.floor(u)); t=u-i; o=fr[i] if t<.05 else fr[min(i+1,len(fr)-1)] if t>.95 else synth(fr[i],fr[i+1],lo(fr[i]),lo(fr[i+1]),float(t),.5)
        if hud: x0,y0,x1,y1=hud; o=np.array(o); o[y0:y1,x0:x1]=fr[-1][y0:y1,x0:x1]          # help text stays perfectly still
        e.stdin.write(np.ascontiguousarray(o).tobytes()); k.append(cv2.resize(o,(400,225)))
    e.stdin.close(); e.wait(); note(name,k)
    if t0 is not None: R[name]=[round(t0+float(x)*per,3) for x in p]
loop('table',[F('s1',i,) for i in range(idx('s1',566.95),idx('s1',568.)+1,2)],240,hud=(22,236,392,316))
loop('zoey',[F('q',i) for i in range(9,43)],210,M['q9'],1/30,hud=(24,238,266,286))
loop('yolanda',[F('a1',idx('a1',621.97))]+list(stream('A',622.0,622.52)),180)
loop('answers',list(stream('A',630.95,633.75)),300)
loop('yfree',[F('a4',i) for i in range(idx('a4',665.1),idx('a4',665.6))],210)
S=np.load('/tmp/f/sway2.npy'); K=1600/960; ses=new_session('u2net_human_seg')
ST={'zafter':('a1',619.15,290,.9,[((370,190,500,392),618.75,619.25),((440,0,720,110),618.7,619.25)]),'step3':('E',1108,230,1.,[((410,150,540,400),1099,1108),((720,0,960,110),1101,1108)]),
 'bunk12':('a3',672.3,150,.9,[((330,0,960,80),672.13,672.5)]),'turn':('a3',674.15,266,1.,[]),'guard':('a3',681.05,260,.7,[((330,110,480,420),680.9,681.35)]),'dstep':('b',461.35,288,.8,[]),'gdoor':('b',467.25,276,.8,[((40,60,235,500),466.95,467.6)])}
for name,(k,t,lx,gain,npc) in ST.items():
    if ONLY and name not in ONLY: continue
    n=t if k=='E' else idx(k,t); B=F(k,n); b=lo(B); m=np.array(remove(Image.fromarray(b),session=ses,only_mask=True))>110; c,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8)); lab=l[420,lx] or l[330,lx] or 1+np.argmax(st[1:,4]); body=cv2.morphologyEx((l==lab).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15)))
    hud=np.zeros((540,960),np.uint8); hud[138:176,10:164]=1 if k=='E' else 0; soft=cv2.GaussianBlur(cv2.dilate(body,np.ones((9,9)))*255,(0,0),7).astype(np.float32)/255*(1-cv2.GaussianBlur(cv2.dilate(hud,np.ones((5,5))).astype(np.float32),(0,0),2)); lum=cv2.dilate(body,np.ones((15,15))); L=2*len(S); P=[]
    for box_,u0,u1 in npc:
        I=range(u0,u1+1) if k=='E' else range(idx(k,u0),idx(k,u1)+1); Q=[]; ii=[]
        for u in I:
            r=align(lo(F(k,u)),b,box_,lum)
            if r is None: continue
            T_=np.diag([K,K,1]); H=T_@r[0]@np.linalg.inv(T_); Q.append(cv2.warpPerspective(F(k,u),H,(1600,900),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)); ii.append(u)
        if len(Q)<2: print(name,box_,'skipped'); continue
        x0,y0,x1,y1=box_; f=np.zeros((540,960),np.float32); f[y0+(0 if y0==0 else 12):y1-12,x0+(0 if x0==0 else 12):x1-(0 if x1==960 else 12)]=1; a=cv2.GaussianBlur(f,(0,0),5)*(1-soft)*(1-hud); P.append((np.array(Q),cv2.resize(a,(1600,900)),int(np.argmin(np.abs(np.array(ii)-n)))))
    gx,gy=np.meshgrid(np.arange(1600,dtype=np.float32),np.arange(900,dtype=np.float32)); so=cv2.resize(soft,(1600,900)); e=enc(f'/tmp/g/idle_{name}.mp4'); kk=[]; S0=S-S[0]
    for q in range(L):
        o=B
        for Q,a,i0 in P:
            nq=len(Q)-1; cyc=max(1,round(L/(nq*2*2.6))); ph=np.arccos(np.clip(1-2*i0/nq,-1,1)); pos=(1-np.cos(ph+2*np.pi*cyc*q/L))/2*nq; i=int(min(pos,nq-1)); w=pos-i; o=(o+a[...,None]*(cv2.addWeighted(Q[i],1-w,Q[i+1],w,0).astype(np.float32)-o)).astype(np.float32)
        j=q/2; s=S0[int(j)%len(S)]*(1-j%1)+S0[(int(j)+1)%len(S)]*(j%1); s=cv2.resize(s.astype(np.float32),(1600,900),interpolation=cv2.INTER_CUBIC)*K*.7*gain*so[...,None]
        o=cv2.remap(np.clip(o,0,255).astype(np.uint8),gx-s[...,0],gy-s[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); e.stdin.write(o.tobytes()); kk.append(cv2.resize(o,(400,225)))
    e.stdin.close(); e.wait(); note(name,kk)
json.dump(R,open('/tmp/g/idles2.json','w')); cv2.imwrite('/tmp/g/idles2.jpg',np.vstack([p[:, :] if p.shape[1]==1700 else cv2.resize(p,(1700,225)) for p in prev])[...,::-1])
