import numpy as np,cv2,subprocess,glob
O='/home/claude/playback/assets/originals/'; P={'A':glob.glob(O+'50/503a*.mp4')[0],'B':glob.glob(O+'be/be4f*.mkv')[0]}
def lines(k,t0,t1,y0,y1):
    fps=30 if k=='A' else 30000/1001
    r=subprocess.run(['ffmpeg','-loglevel','error','-ss',str(t0),'-i',P[k],'-t',str(t1-t0),'-an','-vf',f'scale=1600:900,crop=900:{y1-y0}:350:{y0}','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout; g=np.frombuffer(r,np.uint8).reshape(-1,y1-y0,900,3); T=((g.min(-1)>(205 if k=='A' else 185))&(g.max(-1)-g.min(-1)<(25 if k=='A' else 40))).astype(np.uint8); out=[]; cur=None; ref=None; rows=[]
    for i,m in enumerate(T):
        s=int(m.sum()); on=s>(250 if k=='A' else 140)
        same=on and ref is not None and (np.logical_and(m,ref).sum()/max(1,min(m.sum(),ref.sum())))>.45
        if cur and not same: out.append((cur[0],round(t0+i/fps,2),cur[1])); cur=None; ref=None
        if on and not cur: cur=[round(t0+i/fps,2),s]; ref=m; rows.append(g[min(i+4,len(g)-1)])
    if cur: out.append((cur[0],round(t0+len(T)/fps,2),cur[1]))
    return [(a,b,c,q) for (a,b,c),q in zip(out,rows) if b-a>.25]
im=[]
for k,a,b,y0,y1 in (('B',422.8,459.4,785,840),('B',462.5,478,785,840)):
    L=lines(k,a,b,y0,y1); print(k,[(x[0],x[1]) for x in L])
    for x in L: q=x[3].copy(); cv2.putText(q,f'{k} {x[0]}-{x[1]}',(4,14),0,.5,(255,255,0),1); im.append(q)
cv2.imwrite('subs.png',np.vstack(im)[...,::-1])
