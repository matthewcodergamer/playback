import json,subprocess,glob,numpy as np,cv2
R='/home/claude/playback/'; m=json.load(open(R+'web/data/manifest.json'))
S={'75':(6.98,6.0),'3b':(0.,6.8),'d4':(4.0,3.6),'ea':(2.07,4.1),'53':(22.4,9.2),'7a':(10.,6.8)}
src={k:(glob.glob(R+f'assets/originals/{k}/*')[0],a,b) for k,(a,b) in S.items()}; src['pb4']=(R+'web/'+m['assets']['pb_4dc7e3a981']['variants']['v1080']['url'],0,4); src['pbc']=(R+'web/'+m['assets']['pb_c8ab169df2']['variants']['v1080']['url'],0,6)
ref=np.array(np.memmap('ea540.rgb',np.uint8,'r').reshape(-1,540,960,3)[120]); T=[]
for k,(f,a,d) in src.items():
    r=subprocess.run(['ffmpeg','-loglevel','error','-ss',str(a),'-i',f,'-t',str(d),'-vf','scale=960:540','-r','30','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True); F=np.frombuffer(r.stdout,np.uint8).reshape(-1,540,960,3); np.save(f'dw_{k}.npy',F)
    mid=F[len(F)//2]; g0=cv2.cvtColor(mid,cv2.COLOR_RGB2GRAY); msk=np.zeros((540,960),np.uint8); msk[30:510,560:]=255; msk[30:510,:110]=255
    p0=cv2.goodFeaturesToTrack(g0,400,.01,8,mask=msk); E=np.zeros((540,960),np.float32); n=0; drift=[]; pv=None
    for i in range(0,len(F),3):
        g=cv2.cvtColor(F[i],cv2.COLOR_RGB2GRAY); p,st,_=cv2.calcOpticalFlowPyrLK(g0,g,p0,None,winSize=(25,25)); H,_=cv2.findHomography(p[st>0].reshape(-1,2),p0[st>0].reshape(-1,2),cv2.RANSAC,1.5); drift.append(np.abs((p-p0)[st>0]).max())
        w=cv2.GaussianBlur(cv2.warpPerspective(F[i],H,(960,540)),(0,0),1.5).astype(np.float32)
        if pv is not None: E+=np.abs(w-pv).mean(-1); n+=1
        pv=w
    E/=n; print(k,len(F),'drift px %.1f'%max(drift),'yard energy %.2f'%E[150:430,390:560].mean(),'p99 %.1f'%np.percentile(E[150:430,390:560],99),'lucia %.2f'%E[100:520,130:330].mean(),flush=True)
    o=cv2.resize(mid,(480,270)); e=cv2.applyColorMap(np.clip(cv2.resize(E,(480,270))*18,0,255).astype(np.uint8),cv2.COLORMAP_INFERNO)[...,::-1]; cv2.putText(o,k,(8,24),0,.8,(255,255,0),2); T.append(np.hstack([o,e]))
if len(T)%2: T.append(T[0]*0)
cv2.imwrite('dw.jpg',np.vstack([np.hstack(T[i:i+2]) for i in range(0,len(T),2)])[...,::-1])
