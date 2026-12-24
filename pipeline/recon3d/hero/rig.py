# Her skeleton for the page: 21 bones that move her, eyes and lids, a chain for the braid and one point the shirt's hem hangs on. Walk and stance from the capture.
import numpy as np,json; from scipy.spatial.transform import Rotation as Ro
H=json.load(open('/tmp/hero/bones.json')); h={k:np.array(v) for k,v in H['head'].items()}; t={k:np.array(v) for k,v in H['tail'].items()}
BN=['hips','spine','chest','neck','head','clavL','armL','foreL','handL','clavR','armR','foreR','handR','thighL','shinL','footL','toeL','thighR','shinR','footR','toeR','eyeL','eyeR','lidL','lidR']+['braid%d'%i for i in range(7)]+['hem']; IX={b:i for i,b in enumerate(BN)}
PAR=dict(hips=None,spine='hips',chest='spine',neck='chest',head='neck',hem='hips',eyeL='head',eyeR='head',lidL='head',lidR='head',braid0='head',**{'braid%d'%i:'braid%d'%(i-1) for i in range(1,7)})
for s in 'LR': PAR.update({'clav'+s:'chest','arm'+s:'clav'+s,'fore'+s:'arm'+s,'hand'+s:'fore'+s,'thigh'+s:'hips','shin'+s:'thigh'+s,'foot'+s:'shin'+s,'toe'+s:'foot'+s})
def joints():
    J=dict(hips=(h['upperleg01.L']+h['upperleg01.R'])/2,spine=h['spine04'],chest=h['spine02'],neck=h['neck01'],head=h['head'],hem=np.array([0,-6,0.]))
    for s in 'LR':
        J.update({'clav'+s:h['clavicle.'+s],'arm'+s:h['upperarm01.'+s],'fore'+s:h['lowerarm01.'+s],'hand'+s:h['wrist.'+s],'thigh'+s:h['upperleg01.'+s],'shin'+s:h['lowerleg01.'+s],'foot'+s:h['foot.'+s],'toe'+s:np.mean([h['toe%d-1.%s'%(k,s)] for k in range(1,6)],0),'eye'+s:h['eye.'+s],'lid'+s:h['eye.'+s]})
    m=np.load('/tmp/hero/hair.npz')['mid']; J.update({'braid%d'%i:m[i] for i in range(7)}); return J
J=joints()
def between(a,b): a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); c=np.cross(a,b); n=np.linalg.norm(c); return Ro.identity() if n<1e-9 else Ro.from_rotvec(c/n*np.arctan2(n,a@b))
BIND={b:Ro.identity() for b in BN}
for s,sg in(('L',-1),('R',1)):
    x=np.array([sg,0,0.]); a=between(x,J['fore'+s]-J['arm'+s]); f=between(a.apply(x),J['hand'+s]-J['fore'+s])*a; BIND['arm'+s]=a; BIND['fore'+s]=f; BIND['hand'+s]=f; BIND['clav'+s]=Ro.from_rotvec([0,0,-sg*np.radians(5)])
    d=np.array([0,-1.,0]); BIND['thigh'+s]=between(d,J['shin'+s]-J['thigh'+s]); BIND['shin'+s]=between(d,J['foot'+s]-J['shin'+s])
S=np.load('/tmp/hero/stride.npz'); SB=S['B'].tolist()
FIX=dict(chest=5,neck=4,spine=1.5,hips=2.5)      # degrees more upright than the man who was recorded
def globals_(q):         # recorded turns -> turns from her own standing pose, one per bone
    G={}
    for b in BN:
        if b in SB: r=Ro.from_quat(q[SB.index(b)]); r=Ro.from_euler('x',FIX.get(b,0),degrees=True)*r; G[b]=r*BIND[b].inv()
    return G
def pose(G,root=np.zeros(3)):      # places of the joints and turns of all bones
    P={};R={}
    for b in BN:
        p=PAR[b]; R[b]=G[b] if b in G else (R[p] if p else Ro.identity()); P[b]=J[b]+root if p is None else P[p]+R[p].apply(J[b]-J[p])
    return P,R
def skin(V,W,P,R):       # W: points x bones
    O=np.zeros_like(V)
    for i,b in enumerate(BN):
        k=W[:,i]>0
        if k.any(): O[k]+=W[k,i:i+1]*(R[b].apply(V[k]-J[b])+P[b])
    return O
def unskin(V,W,P,R):     # back into the standing pose
    A=np.zeros((len(V),3,3)); b_=np.zeros((len(V),3))
    for i,b in enumerate(BN):
        k=W[:,i]>0; M=R[b].as_matrix(); A[k]+=W[k,i][:,None,None]*M; b_[k]+=W[k,i:i+1]*(P[b]-M@J[b])
    return np.linalg.solve(A,(V-b_)[...,None])[...,0]
MAP=lambda n: ('hips' if n.startswith(('root','pelvis','spine05')) else 'spine' if n.startswith(('spine04','spine03')) else 'chest' if n.startswith(('spine02','spine01','breast')) else 'neck' if n.startswith('neck') else None) or next((v+n[-1] for k,v in (('clavicle','clav'),('shoulder','clav'),('upperarm','arm'),('lowerarm','fore'),('wrist','hand'),('metacarpal','hand'),('finger','hand'),('upperleg','thigh'),('lowerleg','shin'),('foot','foot'),('toe','toe'),('orbicularis03','lid')) if n.startswith(k)),'head')
def reduce(w,names):
    W=np.zeros((len(w),len(BN)),np.float32)
    for i,n in enumerate(names): W[:,IX[MAP(n)]]+=w[:,i]
    return W
def cloth_weights(V,F,body_V,body_W,shirt):
    from scipy.spatial import cKDTree; W=body_W.copy(); 
    if shirt:
        for s in 'LR': W[:,IX['arm'+s]]+=W[:,IX['fore'+s]]+W[:,IX['hand'+s]]; W[:,IX['fore'+s]]=W[:,IX['hand'+s]]=0
        W[:,IX['chest']]+=W[:,IX['neck']]+W[:,IX['head']]; W[:,IX['neck']]=W[:,IX['head']]=0
    else:
        for s in 'LR': W[:,IX['shin'+s]]+=W[:,IX['foot'+s]]+W[:,IX['toe'+s]]; W[:,IX['foot'+s]]=W[:,IX['toe'+s]]=0
        W[:,IX['hips']]+=W[:,IX['spine']]+W[:,IX['chest']]; W[:,IX['spine']]=W[:,IX['chest']]=0
    kd=cKDTree(body_V); d,i=kd.query(V,k=10); k=1/(d+.03)**2
    if not shirt: k*=(np.sign(body_V[i][:,:,0])==np.sign(V[:,None,0]))|(np.abs(V[:,None,0])<.12)|(V[:,None,1]>-7.3)
    else: arm=sum(body_W[:,IX[a+s]] for a in('fore','hand') for s in 'LR'); k*=(arm[i]<.5)+1e-6
    O=(W[i]*k[:,:,None]).sum(1)/k.sum(1)[:,None]; E=np.unique(np.sort(np.concatenate([np.stack([F[:,a],F[:,b]],1) for a,b in((0,1),(1,2),(2,3),(3,0))]),1),axis=0); E=E[(E[:,0]>=0)&(E[:,0]!=E[:,1])]; c=np.bincount(E.ravel(),minlength=len(V))[:,None]
    for _ in range(14 if shirt else 8):
        S_=np.zeros_like(O); np.add.at(S_,E[:,0],O[E[:,1]]); np.add.at(S_,E[:,1],O[E[:,0]]); O=.5*O+.5*S_/np.maximum(c,1)
    return O/O.sum(1,keepdims=True)
