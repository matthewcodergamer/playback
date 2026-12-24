# repair.py: things the people-mask took for clothing (a red book, an orange mug, red spines): read straight from one good picture
import sys; sys.path.insert(0,'/tmp/v4'); from proj import *; from coarse import goodframes,scene
t=np.load('/tmp/v4/tex.npz'); m,pos=scene(); PN=[str(a) for a in m['parts']]; q=np.load('/tmp/v4/coarse.npz'); names=[str(a) for a in q['names']]; Z=goodframes(); part=m['part'][t['T']]; zb=np.zeros(1920*1080,np.float32); one=np.full((540,960),255,np.uint8); JOB={'book red':['m_0063','m_0064','m_0068','m_0070'],'desk cup':['m_0063','m_0062','m_0068'],'books':['m_0063','m_0062','m_0060'],'ledge0 cup':['m_0100','m_0159','m_0096'],'ledge0 bottle':['m_0159','m_0096','b_0011'],'table cup':['m_0164','m_0177','m_0186','m_0094'],'tin':['m_0159','m_0096']}; out={}
P,Nn,sz=t['P'],t['N'],t['sz']
for a,fr in JOB.items():
    ix=np.flatnonzero(np.isin(part,[i for i,n in enumerate(PN) if n.startswith(a)])); c=np.zeros((len(ix),3),np.float32); w=np.zeros(len(ix),np.float32)
    for r,k in enumerate(fr):
        if k not in names: print('no',k); continue
        i=names.index(k); im=np.ascontiguousarray(cv2.imread(str(Z['p'][i]))[...,::-1]); H,W=im.shape[:2]; f=float(Z['f'][i]); cam=np.r_[Z['R'][i].ravel(),Z['t'][i],f*W,W/2,H/2].astype(np.float32); cz=cam.copy(); cz[12:]*=1920/W; L.depth(len(pos),fp(pos),fp(cz),1920,1080,fp(zb),None); g=np.ascontiguousarray(np.array(Z['G'][i]*np.exp(q['G'][i]),np.float32)); o=np.array(Z['O'][i],np.float32); ww=np.zeros(len(ix),np.float32); cc=np.zeros((len(ix),3),np.uint8); L.look(ctypes.c_long(len(ix)),fp(np.ascontiguousarray(P[ix])),fp(np.ascontiguousarray(Nn[ix])),fp(np.ascontiguousarray(sz[ix])),fp(cam),W,H,fp(im),fp(one),fp(zb),1920,1080,fp(g),fp(o),1,fp(ww),fp(cc)); ww*=(1.6 if r==0 else 1.); s=ww>w*1.5; w[s]=ww[s]; c[s]=cc[s]/170.
    out[a]=(ix,c,w>1e-3); print(a,len(ix),'seen %.2f'%(w>1e-3).mean(),np.median(c[w>1e-3],0).round(2))
np.savez('/tmp/v4/repair.npz',ix=np.concatenate([o[0][o[2]] for o in out.values()]),c=np.concatenate([o[1][o[2]] for o in out.values()]))
