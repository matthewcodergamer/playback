# coarse.py: one pass over all pictures at low sharpness: every picture's brightness, and the middle colour of every place (which takes the people away)
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; from shellpull import allframes,surf; import json,time
AT=dict(back=64.12,win=.42,left=-17.22,end=66.30,floor=-16.34,ceiling=14.42,artL=-17.2,artE=66.27,artK=66.27,artB=64.10); NR=dict(back=(0,0,-1),win=(0,0,1),left=(1,0,0),end=(-1,0,0),floor=(0,1,0),ceiling=(0,-1,0),artL=(1,0,0),artE=(-1,0,0),artK=(-1,0,0),artB=(0,0,-1)); LO=lambda n: 4 if n in('ceiling','floor') else 12 if n.startswith('art') else 6
def goodframes(): Z=allframes(); kp=np.array([not (str(q)[0]=='m' and 207<=int(str(q)[2:])<=278) and str(q) not in ('m_0194','m_0195') for q in Z['n']]); return {k:v[kp] for k,v in Z.items()}
def scene(): m=np.load('/tmp/v4/mesh.npz',allow_pickle=True); PN=list(m['parts']); keep=~np.isin(m['part'],[i for i,n in enumerate(PN) if 'pane' in n or n.startswith('yard')]); return m,np.ascontiguousarray(m['pos'][keep])
if __name__=='__main__':
    t0=time.time(); SH=json.load(open('/tmp/v4/shell.json')); m,pos=scene(); Z=goodframes(); nF=len(Z['n']); names=[str(q) for q in Z['n']]
    # texels of everything else
    uv,sheet=m['uv'],m['sheet'].astype(np.int32); N=4096; TX=[]
    for s in (0,1):
        tri=np.empty(N*N,np.int32); b1=np.empty(N*N,np.float32); b2=np.empty(N*N,np.float32); ins=np.empty(N*N,np.uint8); u=np.ascontiguousarray(uv.reshape(-1,6),np.float32); sh=np.where((sheet==s)&(m['shell']<0),s,-9).astype(np.int32); L.raster(len(u),fp(u),fp(sh),s,N,N,ctypes.c_float(1.5),fp(tri),fp(b1),fp(b2),fp(ins)); id_=np.flatnonzero(tri>=0).astype(np.int32); TX.append((s,id_,tri[id_],b1[id_],b2[id_],ins[id_]))
    S=np.concatenate([np.full(len(q[1]),q[0],np.uint8) for q in TX]); I,Tt,B1,B2,IN=[np.concatenate([q[k] for q in TX]) for k in range(1,6)]; e=1-B1-B2; del tri,b1,b2,ins,TX
    def bary(a): a=a[Tt]; return (a[:,0]*e[:,None]+a[:,1]*B1[:,None]+a[:,2]*B2[:,None]).astype(np.float32)
    P=bary(m['pos']); Nn=bary(m['nor']); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9; ou=bary(m['olduv']); isl=np.unique(m['isl'][Tt],return_inverse=True)[1].astype(np.int32); sz=m['sz'][Tt]; np.savez('/tmp/v4/tex.npz',S=S,I=I,T=Tt,IN=IN,P=P,N=Nn,ou=ou,isl=isl,sz=sz); print('texels',len(I),'%.0fs'%(time.time()-t0),flush=True)
    st=6; x,y=I%N,I//N; tc=np.flatnonzero((x%st==st//2)&(y%st==st//2)&(IN>0)); 
    # tiny pieces: at least one point each
    have=np.zeros(isl.max()+1,bool); have[isl[tc]]=True; first=np.unique(isl,return_index=True)[1]; tc=np.unique(np.r_[tc,first[~have]]); A=[P[tc]]; B=[Nn[tc]]; C=[sz[tc]*st*.8]; off=[len(tc)]; K=['things']
    for n,s in SH.items(): s['at']=AT[n]; X,_,_=surf(s,LO(n)); A.append(X.reshape(-1,3)); B.append(np.broadcast_to(np.array(NR[n],np.float32),(X.shape[0]*X.shape[1],3))); C.append(np.full(X.shape[0]*X.shape[1],1/LO(n),np.float32)); off.append(len(A[-1])); K.append(n); s['lshape']=X.shape[:2]
    del P,Nn,ou,B1,B2,e
    A=np.ascontiguousarray(np.concatenate(A),np.float32); B=np.ascontiguousarray(np.concatenate(B),np.float32); C=np.ascontiguousarray(np.concatenate(C),np.float32); M=len(A); print('coarse points',M,dict(zip(K,off)),flush=True); zb=np.zeros(1920*1080,np.float32); LL=np.zeros((nF,M,3),np.uint8); WW=np.zeros((nF,M),np.float16)
    # things that were moved, knocked or hidden in some pictures only count where they hang still
    R_=lambda a,b,p='m_%04d',st=1: {p%k for k in range(a,b+1,st)}
    desk=R_(59,72); door=R_(66,80)|{'0795','0799','0803','0807','0811','0867','0871','0863'}|R_(184,190)
    ONLY={'bag 10a':set('m_0111 m_0108 m_0206 m_0106 m_0104'.split()),'bag 10b':set('1091 1079 1095 1083 1087 0983 0979'.split()),'bag 11a':set('1091 1087 1083 m_0159 m_0160 m_0158'.split()),'bag 11b':set('1087 1091 1083 m_0100 m_0095 m_0096 m_0160'.split()),'bag 12':set('m_0288 m_0285 m_0289 m_0283 m_0284 1083 1087'.split()),
      'towel 10':{'1063','1067','1071','1075','1079','1083','1087','1091','1095','m_0157','m_0158'},'towel 11':{'1071','1075','1079','1083','1087','1091','1095','m_0159','m_0160','m_0096','m_0097'},'desk':desk,'book red':desk,'book':desk,'books':desk,'towel desk':desk,'door':door,'bracket':door|R_(80,83)}; pt=m['part'][Tt[tc]]; ban=[]; pnm=[str(n) for n in m['parts']]
    for a,b in ONLY.items(): ix=np.flatnonzero(np.isin(pt,[i for i,n in enumerate(pnm) if (n.startswith(a+' ') if a.startswith('towel 1') else n.startswith(a)) and 'cord' not in n and n!='desk bin' and not (a=='book' and not (n=='book' or n.startswith('book ')))])); ban.append((ix,b,a.startswith('bag')))
    one=np.ones(3,np.float32); zero=np.zeros(3,np.float32)
    for i in range(nF):
        im=np.ascontiguousarray(cv2.imread(str(Z['p'][i]))[...,::-1]); H,W=im.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W,W/2,H/2].astype(np.float32); cz=cam.copy(); cz[12:]*=1920/W; L.depth(len(pos),fp(pos),fp(cz),1920,1080,fp(zb),None); ok=np.ascontiguousarray(Z['m'][i]); g=np.array(Z['G'][i],np.float32); o=np.array(Z['O'][i],np.float32); w=np.zeros(M,np.float32); c=np.zeros((M,3),np.uint8); L.look(ctypes.c_long(M),fp(A),fp(B),fp(C),fp(cam),W,H,fp(im),fp(ok),fp(zb),1920,1080,fp(g),fp(o),1,fp(w),fp(c)); LL[i]=c; WW[i]=w
        for ix,al,bag in ban:
            if names[i] not in al: WW[i,ix]=0
            elif bag: q_=c[ix].astype(np.int16); WW[i,ix[(q_[:,2]>q_[:,0]*1.10)&(q_[:,2]>45)]]=0     # a bed post seen past the bag
    print('sampled %.0fs'%(time.time()-t0),flush=True)
    lut=np.log(np.arange(256)/170+.012).astype(np.float32); rng=np.random.default_rng(0); q=rng.permutation(M)[:60000]; D=lut[LL[:,q]]; D[WW[:,q]<=1e-4]=np.nan; first=np.array([k.isdigit() for k in names]); G=np.zeros((nF,3),np.float32)
    for it in range(12): ref=np.nanmedian(D-G[:,None],0); G=np.stack([np.nanmedian(D[...,k]-ref[:,k],1) for k in range(3)],1); G=np.nan_to_num(G); G-=np.median(G[first],0)
    print('gains',[(names[i],np.exp(G[i]).round(2).tolist()) for i in range(0,nF,17)])
    ref=np.full((M,3),np.nan,np.float32); cnt=np.zeros(M,np.int16); dev=np.full((nF,M),9.,np.float16)
    for a in range(0,M,30000):
        z=slice(a,a+30000); E=lut[LL[:,z]]-G[:,None]; E[WW[:,z]<=1e-4]=np.nan; r=np.nanmedian(E,0); ref[z]=r; cnt[z]=np.isfinite(E[...,0]).sum(0); d=np.nanmax(np.abs(E-r),-1); dev[:,z]=np.where(np.isfinite(d),d,9)
    np.savez('/tmp/v4/coarse.npz',G=G,names=names,tc=tc,off=off,K=K,ref=ref,cnt=cnt,sz=C); np.save('/tmp/v4/dev.npy',dev); np.save('/tmp/v4/cw.npy',WW); json.dump(SH,open('/tmp/v4/shell2.json','w')); print('done %.0fs'%(time.time()-t0),'seen',(cnt>0).mean().round(2),(cnt>2).mean().round(2))
