import numpy as np,cv2,subprocess,glob,os
F=np.memmap('/tmp/f/ea540.rgb',np.uint8,'r').reshape(-1,540,960,3); n=len(F); E=np.array([cv2.resize(cv2.cvtColor(np.array(F[i]),cv2.COLOR_RGB2GRAY),(96,54),interpolation=cv2.INTER_AREA) for i in range(n)],np.float32); print('ea',n)
S='/home/claude/src_extract'; L=sorted(glob.glob(S+'/*/*4k*.mp4')+glob.glob(S+'/*/*overshoulder*.mp4')+glob.glob(S+'/*/*person_tur.mp4'))
for f in L:
    p=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','scale=96:54:flags=area,format=gray','-f','rawvideo','-'],capture_output=True).stdout; V=np.frombuffer(p,np.uint8).reshape(-1,54,96).astype(np.float32); V=(V-16)*255/219
    if len(V)==0: continue
    o=[]
    for j in np.linspace(0,len(V)-1,6).astype(int): d=np.abs(E-V[j]).mean((1,2)); i=int(d.argmin()); o.append((int(j),i,round(float(d[i]),1)))
    print(os.path.basename(f)[:75],len(V),o)
