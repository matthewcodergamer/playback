import sys; sys.path.insert(0,'/tmp/v4'); from plate import *
D=300.; Z0,Z1,Y0,Y1,S=-240.,272.,-80.,90.,4.
H,W=int((Y1-Y0)*S),int((Z1-Z0)*S); acc=np.zeros((H,W,3),np.float32); wt=np.zeros((H,W),np.float32)
def person(J): g=cv2.cvtColor(J,cv2.COLOR_BGR2HSV); return (g[...,2]<62)|((g[...,0]>85)&(g[...,0]<150)&(g[...,1]>28))
order=['1011','0995','0979','0963','0947','0931','m_0189','m_0173','m_0186','m_0200','m_0199','m_0201','m_0202']
for k in order:
    if k not in CAM: continue
    J,m=view(k,D,Z0,Z1,Y0,Y1,S); J=J[:H,:W]; m=m[:H,:W]; m=cv2.erode(cv2.copyMakeBorder(m.astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT),np.ones((25,31) if k[0]=='m' else (7,9)))[1:-1,1:-1]>0; dark=cv2.dilate(cv2.morphologyEx((person(J)&m).astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9))),np.ones((21,21)))>0
    if k[0]!='m' : m&=~dark
    else: m&=~(cv2.dilate(cv2.morphologyEx(((cv2.cvtColor(J,cv2.COLOR_BGR2GRAY)<30)&m).astype(np.uint8),cv2.MORPH_OPEN,np.ones((15,15))),np.ones((31,31)))>0)
    F=J.astype(np.float32); a=cv2.distanceTransform((m&1).astype(np.uint8) if m.dtype!=bool else m.astype(np.uint8),cv2.DIST_L2,5); a=np.clip((a-3)/22,0,1)
    ov=(wt>.3)&(a>.3); sh=(0,0); g=np.ones(3)
    if ov.sum()>1500:
        cur=acc/np.maximum(wt,1e-3)[...,None]; x=cv2.GaussianBlur(cv2.cvtColor(np.clip(cur,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),2); y=cv2.GaussianBlur(cv2.cvtColor(J,cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),2); best_s=-9
        R=range(-40,41,4); 
        for dy in range(-16,17,4):
            for dx in R:
                M=np.float32([[1,0,dx],[0,1,dy]]); yy=cv2.warpAffine(y,M,(W,H)); aa=cv2.warpAffine(a,M,(W,H)); o=(wt>.3)&(aa>.3)
                if o.sum()<1200: continue
                c=np.corrcoef(x[o],yy[o])[0,1]-.0006*(abs(dx)+abs(dy))
                if c>best_s: best_s,sh=c,(dx,dy)
        M=np.float32([[1,0,sh[0]],[0,1,sh[1]]]); F=cv2.warpAffine(F,M,(W,H)); a=cv2.warpAffine(a,M,(W,H)); o=(wt>.3)&(a>.3); g=np.full(3,float(np.median(cur[o]/np.maximum(F[o],4),0).clip(.55,1.6).mean()))
        print(k,'shift',sh,'fit %.2f'%best_s,'gain',g.round(2),int(o.sum()))
    else: print(k,'new ground',int(ov.sum()))
    pri=1. if k in('1011','0995','0979') else .45 if k in('0963','0947','0931') else .5; a=a*pri*np.clip(1.15-wt,.02,1)**2; acc+=F*g*a[...,None]; wt+=a
im=acc/np.maximum(wt,1e-4)[...,None]; hole=(wt<.02).astype(np.uint8); cv2.imwrite('/tmp/v4/plate_raw.png',np.clip(im,0,255).astype(np.uint8))
# gaps: carried on sideways from both sides, the sky and the ground keep their level; to the right the yard goes on mirrored
def fill(im,k,scales):
    out=im.copy(); k=k.astype(np.float32)
    for sx,sy in scales:
        b=cv2.GaussianBlur(out*k[...,None],(0,0),sigmaX=sx,sigmaY=sy); w=cv2.GaussianBlur(k,(0,0),sigmaX=sx,sigmaY=sy); f=(k<.02)&(w>.015); out[f]=(b/np.maximum(w,1e-5)[...,None])[f]; k=np.where(f,.05,k).astype(np.float32)
    return out,k
hole[:,:170]=1; k=1.-hole; out,k=fill(im,k,((5,2),(14,4),(34,6)))
E=1462; n_=min(W-E,E-1000); out[:,E:E+n_]=out[:,E-n_:E][:,::-1]; k[:,E:E+n_]=np.minimum(k[:,E-n_:E][:,::-1],.9); E2=E+n_; r_=W-E2
if r_>0: out[:,E2:]=out[:,E2-r_:E2][:,::-1]; k[:,E2:]=k[:,E2-r_:E2][:,::-1]
out,k=fill(out,k,((60,8),(140,14),(300,30),(300,90))); hole=(k<.01)
out[hole>0]=np.median(im[wt>.1],0); out=np.clip(out,0,255).astype(np.uint8); soft=cv2.GaussianBlur(out,(0,0),2); cv2.imwrite('/tmp/v4/plate.png',out); cv2.imwrite('/tmp/v4/plate.jpg',out,[1,90]); print(out.shape)
