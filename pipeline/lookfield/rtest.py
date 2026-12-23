import sys; sys.path.insert(0,'/tmp/f'); from recon import *; from hud4 import clean
z=np.load('/tmp/f/campath.npz'); pose={int(a):b for a,b in zip(z['fr'],z['P'])}; V=np.load('/tmp/f/v540.npy',mmap_mode='r'); used={n[3] for n in N if n[2]=='real'}; T=[]
for i in (202,233,262,372,402,433,466,628,668,685,711):
    j=i
    while j in used: j+=1
    t=cv2.resize(clean(j),(960,540),interpolation=cv2.INTER_AREA); o,s,w=render(pose[j],V); e=np.abs(o-t).mean(-1); n=s[int(np.argmax(w))]; print(j,pose[j].round(1),'w',w.round(2),'MAD %.2f'%e.mean(),'nearest view MAD %.2f'%np.abs(np.asarray(V[n]).astype(float)-t).mean())
    if i in (233,402,433,466,668,711): T.append(np.hstack([cv2.resize(x.astype(np.uint8),(640,360),interpolation=cv2.INTER_AREA) for x in (t,o,np.clip(e*3,0,255)[...,None].repeat(3,2))]))
cv2.imwrite('/tmp/f/rec.jpg',np.vstack(T)[...,::-1])
