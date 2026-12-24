# pick.py: soft things (towels, blankets, net bags, shoes, stools) straight from the few pictures that show them best, laid over one another in order; -> picks.npz (which texels, colour, how sure)
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; from coarse import goodframes,scene
t=np.load('/tmp/v4/tex.npz'); m,pos=scene(); PN=[str(a) for a in m['parts']]; q=np.load('/tmp/v4/coarse.npz'); Z=goodframes(); names=[str(a) for a in Z['n']]; part=m['part'][t['T']]; P,Nn,sz=t['P'],t['N'],t['sz']; zb=np.zeros(1920*1080,np.float32); tc=q['tc']; ref=np.exp(np.nan_to_num(q['ref'][:len(tc)],nan=-9))-.012
PROMPT=(.008,.258,.172,.324)
JOB={
 'towel 10':(['1095','1107','c_0007','1099','b_0005','0975','0787'],'pale',False),'towel 11':(['1095','1091','m_0111','1087','1079','1103'],'pale',False),'towel 12':(['m_0290','m_0291','m_0289','m_0293','m_0206'],'pale',False),
 'b0 blanket':(['b_0009','m_0152','m_0116','b_0011','0787','0783','a_0010'],'any',False),'b1 blanket':(['m_0152','b_0009','c_0010','m_0150','m_0156','m_0148','m_0113','1095','m_0100'],'wool',False),'b2 blanket':(['m_0100','m_0096','1087','m_0159','m_0170','m_0290'],'wool',False),
 'b0 blanket low':(['m_0150','m_0152','m_0141','b_0009','0783','0787','1083'],'wool',False),'b1 blanket low':(['b_0012','b_0009','1099','1087','m_0100','m_0159'],'wool',False),'b2 blanket low':(['1087','m_0100','m_0096','1079','m_0206'],'wool',False),
 'bag 10a':(['1099','b_0005','1103','0975','m_0111'],'any',True),'bag 10b':(['b_0011','b_0009','m_0158','m_0102'],'any',True),'bag 11a':(['1095','1087','1079','m_0158'],'any',True),'bag 11b':(['1091','1087','1079','m_0100'],'any',True),'bag 12':(['m_0206','m_0290','m_0285','1083'],'any',True),
 'folded towel':(['b_0009','m_0116','a_0010','0787'],'any',False),'clog 11':(['1087','1079','m_0159'],'any',False),'stool0':(['1079','m_0186','m_0162','m_0089'],'blue',False)}
OWN={'b0 blanket':{'b_0009':[(.21,.25,.37,1.01)],'m_0152':[(.25,.27,.40,1.01),(.55,0,1.01,1.01)],'b_0011':[(.18,.25,.33,1.01)]},'folded towel':{}}    # who stands where, where the people mask would also take out sunlit cloth
_im={}
def picture(k):
    if k not in _im:
        if len(_im)>5: _im.pop(next(iter(_im)))
        i=names.index(k); _im[k]=np.ascontiguousarray(cv2.imread(str(Z['p'][i]))[...,::-1])
    return _im[k]
def usable(a,k,kind):    # 0..1 over the picture: free of people, prompts and the wrong colours, soft towards the edge
    i=names.index(k); I=cv2.resize(picture(k),(960,540),interpolation=cv2.INTER_AREA).astype(np.float32); g=np.array(Z['G'][i]*np.exp(q['G'][i]),np.float32); c=I/255/g; ok=np.ones((540,960),np.uint8)
    if a in OWN and k in OWN[a]:
        for x0,y0,x1,y1 in OWN[a][k]: ok[int(y0*540):int(y1*540),int(x0*960):int(x1*960)]=0
    elif kind!='pale' and (kind!='any' or not a.startswith('bag')): ok&=(Z['m'][i]>90).astype(np.uint8)
    x0,y0,x1,y1=PROMPT
    B=cv2.GaussianBlur(I,(0,0),2); box=B[int(.26*540):int(.32*540),int(.02*960):int(.16*960)]
    if k[0]!='m' or box.mean()<60: ok[int(y0*540):int(y1*540),int(x0*960):int(x1*960)]=0
    if k in('0975','a_0010','0979','0971','d_0011','a_0009'): ok[int(.245*540):int(.375*540),:int(.27*960)]=0
    C=cv2.GaussianBlur(c,(0,0),1.6); l=C.mean(-1); r=C[...,0]/np.maximum(C[...,2],.02)
    if kind=='wool': ok&=((r<1.75)&(r>.80)&(l<.44)).astype(np.uint8)
    if kind=='pale': ok&=((r<1.8)&(r>.74)&(l>.085)&~(C[...,2]>C[...,0]*1.28)).astype(np.uint8)
    if kind=='blue': ok&=(C[...,2]>C[...,0]*1.02).astype(np.uint8)
    if a.startswith('bag'): ok&=((~((C[...,0]>C[...,2]*2.6)&(l>.33)))).astype(np.uint8)
    e_=7 if kind=='pale' or a.startswith('bag') else 13; ok=cv2.erode(cv2.morphologyEx(ok,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(e_,e_))); d=cv2.distanceTransform(np.pad(ok,1),cv2.DIST_L2,3)[1:-1,1:-1]; return np.clip(d/(6 if e_<9 else 12),0,1)
def take(ix,k,pp,nn,img=None,hide=True):
    i=names.index(k); im=picture(k) if img is None else img; H,W=im.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W,W/2,H/2].astype(np.float32); one=np.full((540,960),255,np.uint8); g=np.ascontiguousarray(np.array(Z['G'][i]*np.exp(q['G'][i]),np.float32)) if img is None else np.full(3,1.,np.float32); o=np.array(Z['O'][i],np.float32) if img is None else np.zeros(3,np.float32); w=np.zeros(len(ix),np.float32); c=np.zeros((len(ix),3),np.uint8)
    L.look(ctypes.c_long(len(ix)),fp(np.ascontiguousarray(pp,np.float32)),fp(np.ascontiguousarray(nn,np.float32)),fp(np.ascontiguousarray(sz[ix])),fp(cam),W,H,fp(im),fp(one),fp(zb),1920,1080,fp(g),fp(o),1,fp(w),fp(c)); return w,c.astype(np.float32)/170
def depth(k,ps):
    i=names.index(k); f=float(Z['f'][i]); cz=np.r_[Z['R'][i].ravel(),Z['t'][i],f*1920,960,540].astype(np.float32); L.depth(len(ps),fp(ps),fp(cz),1920,1080,fp(zb),None)
if __name__=='__main__':
    OX,OC,OA=[],[],[]
    for a,(fr,kind,mir) in JOB.items():
        low=a.endswith('low'); ids=[i for i,n in enumerate(PN) if n.startswith(a) and (low or 'blanket' not in a or 'low' not in n) and 'cord' not in n and not(a.startswith('stool') and 'post' in n)]; ix=np.flatnonzero(np.isin(part,ids)); 
        if not len(ix): print('none',a); continue
        C=np.zeros((len(ix),3),np.float32); A=np.zeros(len(ix),np.float32); fr=[k for k in fr if k in names]; pi=P[ix]; ni=Nn[ix]; base=ref[t['near'][ix]] if 'near' in t.files else None
        for r,k in enumerate(fr):
            depth(k,pos); us=usable(a,k,kind); ui=np.ascontiguousarray(np.repeat((us*170/255*255).astype(np.uint8)[...,None],3,2)); w,c=take(ix,k,pi,ni); _,u=take(ix,k,pi,ni,img=ui); w0=w>1e-4; u=np.clip(u[:,0]*255/170*1.0,0,1)*w0
            cam=-Z['R'][names.index(k)].T@Z['t'][names.index(k)]; d=cam-pi; d/=np.linalg.norm(d,axis=1)[:,None]; fz=np.clip(((d*ni).sum(1)-.10)/.22,0,1); u=u*fz
            both=(A>.5)&(u>.5)
            if both.sum()>300: g=np.exp(np.clip(np.median(np.log(np.maximum(C[both]/np.maximum(A[both],1e-3)[:,None],.01))-np.log(np.maximum(c[both],.01)),0),-.45,.45)); c=c*g
            n_=(1-A)*u; C+=c*n_[:,None]; A+=n_
        if mir and (A<.6).any():      # the far side of a bag: the near side turned round
            k=fr[0]; i=names.index(k); cam=-Z['R'][i].T@Z['t'][i]
            for p_ in ids:
                s=np.flatnonzero(part[ix]==p_); ctr=(pi[s].min(0)+pi[s].max(0))/2; h=(cam-ctr)*[1,0,1]; h/=np.linalg.norm(h); s=s[A[s]<.98]; pp=pi[s]-2*((pi[s]-ctr)@h)[:,None]*h; nn=ni[s]-2*(ni[s]@h)[:,None]*h; zb[:]=0; w,c=take(ix[s],k,pp,nn); us=usable(a,k,kind); ui=np.ascontiguousarray(np.repeat((us*170).astype(np.uint8)[...,None],3,2)); _,u=take(ix[s],k,pp,nn,img=ui); u=np.clip(u[:,0]*255/170,0,1)*(w>1e-4); n_=(1-A[s])*u; C[s]+=c*.8*n_[:,None]; A[s]+=n_
        C/=np.maximum(A,1e-3)[:,None]
        if 'blanket' in a:      # shadows of people that stood there
            l=C.mean(1); md=np.median(l[A>.5]); s=np.clip((l/md-.30)/.25,0,1); A*=np.where(A>1e-3,s,1)
        if mir:                 # what no picture shows takes the netting next to it
            from scipy.spatial import cKDTree as KD
            for p_ in ids:
                s=np.flatnonzero(part[ix]==p_); g=s[A[s]>.8]; b=s[A[s]<=.8]
                if len(g)>500 and len(b): dd,j=KD(pi[g]).query(pi[b],k=1,workers=-1); C[b]=C[b]*A[b][:,None]+C[g[j]]*.85*(1-A[b])[:,None]; A[b]=1
        print(a,len(ix),fr,'covered %.2f'%(A>.5).mean(),np.median(C[A>.5],0).round(3),flush=True); OX.append(ix); OC.append(np.clip(C,0,1.45).astype(np.float16)); OA.append(A.astype(np.float16))
    np.savez('/tmp/v4/picks.npz',ix=np.concatenate(OX),c=np.concatenate(OC),a=np.concatenate(OA))
