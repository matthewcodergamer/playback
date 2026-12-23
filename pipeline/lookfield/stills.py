# in-between stops: the frame she stops on, with her own idle motion and the nearby inmates still moving.
# Each inmate's movement is taken from the frames around the stop, lined up to the stop's camera by the furniture next to them.
import sys,json; sys.path[:0]=['/tmp/f']; import numpy as np,cv2; from rembg import new_session,remove; from PIL import Image
from idles import F,enc
S=np.load('sway2.npy'); K=1600/960
STOPS={ # name: (frame, Lucia's column x at 960 wide, [inmates: (box at 960 wide), (first,last source frame)])
 'step1':(1052,250,[((405,165,560,360),(1045,1059)),((0,0,205,170),(1044,1058))]),
 'step2':(1080,250,[((790,120,960,380),(1074,1086)),((430,0,800,75),(1075,1086))]),
 'step3':(1108,230,[((410,150,540,400),(1099,1115)),((720,0,960,110),(1101,1116))])}
sess=new_session('u2net_human_seg')
def align(src,ref,box,lum):
    x0,y0,x1,y1=box; P=70; k=np.zeros((540,960),np.uint8); k[max(0,y0-P):y1+P,max(0,x0-P):x1+P]=255; k[lum>0]=0
    ga,gb=(cv2.cvtColor(v,cv2.COLOR_RGB2GRAY) for v in (ref,src)); p0=cv2.goodFeaturesToTrack(ga,400,.005,5,mask=k)
    H0=np.eye(3); p,s,_=cv2.calcOpticalFlowPyrLK(ga,gb,p0,None,winSize=(31,31),maxLevel=5); b,s2,_=cv2.calcOpticalFlowPyrLK(gb,ga,p,None,winSize=(31,31),maxLevel=5)
    ok=(s.ravel()>0)&(s2.ravel()>0)&(np.hypot(*(b-p0).reshape(-1,2).T)<1); 
    if ok.sum()<12: return None
    H,inl=cv2.findHomography(p[ok],p0[ok],cv2.RANSAC,1.5); return None if H is None or inl.sum()<10 else (H,int(inl.sum()),float(inl.mean()))
if __name__=='__main__':
    prev=[]; out={}
    for name,(n,lx,npcs) in STOPS.items():
        B,b=F(n,1),F(n,0); m=np.array(remove(Image.fromarray(b),session=sess,only_mask=True))>110; c,l,st,cen=cv2.connectedComponentsWithStats(m.astype(np.uint8)); lab=l[min(420,539),lx] or 1+np.argmax(st[1:,4]); body=cv2.morphologyEx((l==lab).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15)))
        # the prompt box is HUD: never warped
        hud=np.zeros((540,960),np.uint8); hud[130:195,0:215]=1; soft=cv2.GaussianBlur(cv2.dilate(body,np.ones((9,9)))*255,(0,0),7).astype(np.float32)/255*(1-cv2.GaussianBlur(cv2.dilate(hud,np.ones((5,5))).astype(np.float32),(0,0),2)); lum=cv2.dilate(body,np.ones((15,15)))
        L=2*len(S); patches=[]
        for box,(u0,u1) in npcs:
            seq=[]
            for u in range(u0,u1+1):
                r=align(F(u,0),b,box,lum); 
                if r is None: continue
                H,cnt,inl=r; T_=np.diag([K,K,1]); w=cv2.warpPerspective(F(u,1),T_@H@np.linalg.inv(T_),(1600,900),flags=cv2.INTER_CUBIC); cover=cv2.warpPerspective(np.ones((900,1600),np.uint8),T_@H@np.linalg.inv(T_),(1600,900)); x0,y0,x1,y1=[int(v*K) for v in box]
                sm=cv2.dilate(cv2.warpPerspective(lum,H,(960,540)),np.ones((3,3)))   # Lucia's own position in that frame must stay out
                if cover[y0:y1,x0:x1].mean()<.97: continue
                ring=np.abs(cv2.resize(w,(960,540)).astype(np.int16)-b).mean(-1); seq.append((u,w,cnt,inl))
            if not seq: print(name,box,'no usable frames'); continue
            f=cv2.resize(np.pad(np.ones((box[3]-box[1]-24,box[2]-box[0]-24),np.float32),12),(box[2]-box[0],box[3]-box[1])); full=np.zeros((540,960),np.float32); full[box[1]:box[3],box[0]:box[2]]=f
            if box[0]==0: full[box[1]+14:box[3]-14,0:14]=1
            if box[1]==0: full[0:14,box[0]+(0 if box[0]==0 else 14):box[2]-14]=1
            if box[2]==960: full[box[1]+(0 if box[1]==0 else 14):box[3]-14,-14:]=1
            a=cv2.GaussianBlur(full,(0,0),5)*(1-soft)*(1-hud); a=cv2.resize(a,(1600,900)); us=[q[0] for q in seq]; i0=int(np.argmin(np.abs(np.array(us)-n))); d=[np.abs(q[1].astype(np.int16)-B).mean(-1)[a>.9].mean() for q in seq]
            print(name,box,'frames',us[0],us[-1],'points',min(q[2] for q in seq),'difference to the stop frame',np.round(d,1).tolist()); patches.append((np.array([q[1] for q in seq]),a,i0))
        gx,gy=np.meshgrid(np.arange(1600,dtype=np.float32),np.arange(900,dtype=np.float32)); so=cv2.resize(soft,(1600,900)); e=enc(f'idle_{name}.mp4'); keep=[]
        S0=S-S[0]
        for t in range(L):
            o=B.astype(np.float32)
            for q,(Q,a,i0) in enumerate(patches):
                # wander over the frames at about a third of real pace, starting on the stop frame
                nq=len(Q)-1; cyc=max(1,round(L/(nq*2*2.6))); ph0=np.arccos(np.clip(1-2*i0/max(nq,1),-1,1)); pos=(1-np.cos(ph0+2*np.pi*cyc*t/L))/2*nq; i=int(min(pos,nq-1)) if nq else 0; k=pos-i
                p_=cv2.addWeighted(Q[i],1-k,Q[min(i+1,nq)],k,0) if nq else Q[0]; o+=a[...,None]*(p_-o)
            j=t/2; s=S0[int(j)%len(S)]*(1-j%1)+S0[(int(j)+1)%len(S)]*(j%1); s=cv2.resize(s.astype(np.float32),(1600,900),interpolation=cv2.INTER_CUBIC)*K*.7*so[...,None]
            o=cv2.remap(np.clip(o,0,255).astype(np.uint8),gx-s[...,0],gy-s[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); e.stdin.write(o.tobytes())
            if t in (0,38,76,114): keep.append(cv2.resize(o,(480,270),interpolation=cv2.INTER_AREA))
        e.stdin.close(); e.wait(); x=np.abs(keep[1].astype(np.int16)-keep[3]).max(-1); prev.append(np.hstack(keep+[np.clip(x*4,0,255).astype(np.uint8)[...,None].repeat(3,2)]))
    cv2.imwrite('stl.jpg',np.vstack(prev)[...,::-1])
