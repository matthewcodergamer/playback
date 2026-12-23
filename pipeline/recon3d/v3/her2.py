# her surface carried from each recorded angle to the next: where every point of one cut-out lies in the following one
import sys; sys.path[:0]=['/tmp/h','/tmp/f']; from yardlib import *; import os
a=np.load('/tmp/h/w/axes.npz'); B,O=a['B'],a['O']; NT=np.load('/tmp/c/true.npz')['N']; M=np.load('/tmp/g/her/meta.npy',allow_pickle=True); idl=list(ids); GW,GH=64,72; F9=f/.6
IM=[]; 
for n,m in enumerate(M):
    q=cv2.imread('/tmp/g/her/%02d.png'%n,-1).astype(np.float32)/255; al=q[...,3]; c=q[...,2::-1]
    # cloth has a hard edge, hair a soft one
    hsv=cv2.cvtColor(c,cv2.COLOR_RGB2HSV); cloth=cv2.GaussianBlur(((hsv[...,1]>.55)&(hsv[...,2]>.22)&((hsv[...,0]<22)|(hsv[...,0]>345))).astype(np.float32),(0,0),5); H_=al.shape[0]; row=np.arange(H_)[:,None]/H_; k=np.clip((cloth-.45)/.25,0,1)*np.clip((row-.48)/.08,0,1); hard=np.clip((al-.42)/.22,0,1); al=al*(1-k)+hard*k
    sol=(al>.5).astype(np.uint8); nl,lb,st,_=cv2.connectedComponentsWithStats(1-sol)
    for r in range(1,nl):
        x,y,w_,h_,A_=st[r]
        if x>0 and y>0 and x+w_<al.shape[1] and y+h_<al.shape[0] and A_<4000: al[lb==r]=1
    nl,lb,st,_=cv2.connectedComponentsWithStats((al>.15).astype(np.uint8)); big=1+st[1:,4].argmax(); al[(lb!=big)&(al>.15)]=0; near=cv2.dilate((lb==big).astype(np.uint8),np.ones((9,9),np.uint8)); al[near==0]=0; IM.append(np.dstack([c,al]))
W3=[m['pos'].reshape(GH+1,GW+1,3)@B+O for m in M]; K=[idl.index(m['i']) for m in M]
def proj(X,k): q=X@R[k].T+t[k]; return q[...,:2]/q[...,2:]*F9+[800,450],q[...,2]
OR=[proj(W3[n][0,0],K[n])[0] for n in range(len(M))]; print('origins',[o.round(1).tolist() for o in OR[:3]])
def up(g,w,h): x=(np.arange(w)+.5)/w*GW; y=(np.arange(h)+.5)/h*GH; mx,my=np.meshgrid(x.astype(np.float32),y.astype(np.float32)); return np.dstack([cv2.remap(g[...,c].astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for c in range(g.shape[2])])
def look(im):   # picture for the matcher: even background, dark hair opened up
    c=im[...,:3]*im[...,3:]+.42*(1-im[...,3:]); g=np.clip(c@np.array([.45,.45,.1],np.float32),0,1)**.5; g=(g*255).astype(np.uint8); return cv2.createCLAHE(2.5,(8,8)).apply(g)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); dis.setVariationalRefinementIterations(8); dis.setVariationalRefinementAlpha(30.); dis.setPatchSize(10); dis.setPatchStride(3)
def match(i,j):
    A,Bm=IM[i],IM[j]; h,w=A.shape[:2]; X=up(W3[i],w,h); p,z=proj(X,K[j]); m=(p-OR[j]).astype(np.float32); tot=m.copy()
    for it in range(3):
        W_=cv2.remap(Bm,tot[...,0],tot[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); r=dis.calc(look(A),look(W_),None); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); al=np.maximum(A[...,3],W_[...,3])
        # keep it where there is something to see, carry it smoothly outwards, calm it
        wt=cv2.erode((A[...,3]>.3).astype(np.float32),np.ones((3,3)))*1.+1e-4; s=[10,6,4][it]; r=np.dstack([cv2.GaussianBlur(r[...,c]*wt,(0,0),s)/cv2.GaussianBlur(wt,(0,0),s) for c in range(2)]); d=tot-np.dstack([xx,yy]); tot=np.dstack([cv2.remap(d[...,c],xx+r[...,0],yy+r[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)+(xx if c==0 else yy)+r[...,c] for c in range(2)])
    W_=cv2.remap(Bm,tot[...,0],tot[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); mk=(A[...,3]>.9)&(W_[...,3]>.9); e0=np.abs(A[...,:3]-cv2.remap(Bm,m[...,0],m[...,1],cv2.INTER_LINEAR)[...,:3])[mk].mean()*255; e1=np.abs(A[...,:3]-W_[...,:3])[mk].mean()*255; return tot,e0,e1,W_
if __name__=='__main__':
    UV=[]; dbg=[]
    for i in range(len(M)-1):
        tot,e0,e1,W_=match(i,i+1); h,w=IM[i].shape[:2]; h2,w2=IM[i+1].shape[:2]; gx=(np.arange(GW+1)/GW*w-.5).astype(np.float32); gy=(np.arange(GH+1)/GH*h-.5).astype(np.float32); mx,my=np.meshgrid(gx,gy); q=np.dstack([cv2.remap(tot[...,c],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for c in range(2)]); q=(q+.5)/[w2,h2]; UV.append(q); print(M[i]['i'],'->',M[i+1]['i'],'difference before %.1f after %.1f of 255'%(e0,e1),flush=True)
        if i in (3,10,17): dbg+= [IM[i],W_,(IM[i]+W_)/2]
    np.save('/tmp/g/her/uv.npy',np.array(UV,dtype=np.float32)); import pickle; pickle.dump([ (x*255+.5).astype(np.uint8) for x in IM],open('/tmp/g/her/im.pkl','wb'))
    T=[cv2.resize((d[...,2::-1]*d[...,3:]+.45*(1-d[...,3:]))*255,(560,760)) for d in dbg]; cv2.imwrite('/tmp/t/morph.jpg',np.vstack([np.hstack(T[r:r+3]) for r in range(0,9,3)]),[1,90])
