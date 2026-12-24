import sys; sys.path.insert(0,'/tmp/v4'); from meas import *
def ovl(out,items,parts,s=1920,gain=1.7,cols=2):
    m=np.load('/tmp/v4/geo.npz',allow_pickle=True); PN=[str(q) for q in m['parts']]; T=[]; C=[(0,255,255),(0,255,0),(255,0,255),(255,255,0),(0,128,255),(255,255,255),(0,0,255)]
    for k,(x0,y0,x1,y1) in items:
        R,t,f,p=CAM[k]; I=img(k); h,w=I.shape[:2]; I=cv2.convertScaleAbs(cv2.resize(I,(s,s*9//16),interpolation=cv2.INTER_AREA),alpha=gain); C0=-R.T@t
        for j,n in enumerate(parts):
            q=m['pos'][np.isin(m['part'],[i for i,z in enumerate(PN) if z.startswith(n)])].astype(float); nn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); c=q@R.T+t; ok=(c[...,2]>1).all(1); uv=c[...,:2]/c[...,2:]*f*s+[s/2,s*9/32]
            # only outlines: edges between faces that turn towards and away, or sharp edges
            K=np.round(q*200).astype(np.int64); E={}
            nr=nn/(np.linalg.norm(nn,axis=1,keepdims=True)+1e-9)
            for a in np.flatnonzero(ok):
                for e in ((0,1),(1,2),(2,0)):
                    i,l=tuple(K[a,e[0]]),tuple(K[a,e[1]]); E.setdefault((i,l) if i<l else (l,i),[]).append((a,e))
            for v in E.values():
                a,e=v[0]
                if len(v)>1 and abs(nr[v[0][0]]@nr[v[1][0]])>.93: continue
                cv2.line(I,tuple(np.round(uv[a,e[0]]*8).astype(int).tolist()),tuple(np.round(uv[a,e[1]]*8).astype(int).tolist()),C[j%7],1,cv2.LINE_AA,3)
        J=I[y0:y1,x0:x1]; T.append(J)
    H=max(t.shape[0] for t in T); T=[cv2.copyMakeBorder(t,0,H-t.shape[0],0,0,cv2.BORDER_CONSTANT) for t in T]
    cv2.imwrite(out,np.hstack(T),[1,88])
