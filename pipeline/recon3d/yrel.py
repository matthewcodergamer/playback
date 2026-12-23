# yard relief: distance for every direction (ground, people and tables standing on it, building, tower, side wall) and brightness match to the room
import sys; sys.path.insert(0,'/tmp/h'); from yardlib import *; from rend import model
a=np.load('/tmp/h/w/axes.npz'); B,O=a['B'],a['O']; y=np.load('/tmp/h/w/yardtex.npz'); u0,u1,v0,v1=[float(y[k]) for k in ('u0','u1','v0','v1')]; E=B@(C0-O); print('eye',E.round(2),'tex',u0,u1,v0,v1)
Y=cv2.imread('/tmp/h/w/yard.jpg')[...,::-1]; gx,gy=np.meshgrid(np.linspace(u0,u1,Y.shape[1]),np.linspace(v0,v1,Y.shape[0])); 
P0=B@(Q[0]-O); UU=B@U; VV=B@V
# colour match: yard texture against evened-out frames through the glass
_,e=model('/tmp/h/w/room_b.out'); g=[]
for k in range(0,115,6):
    if ids[k]>700: continue
    im,m=view(int(ids[k])); 
    X=np.interp(np.linspace(u0,u1,Y.shape[1]),X0+(np.arange(TW)+.5)/PX,np.arange(TW)).astype(np.float32); Yy=np.interp(np.linspace(v0,v1,Y.shape[0]),Y0+(np.arange(TH)+.5)/PX,np.arange(TH)).astype(np.float32); mx,my=np.meshgrid(X,Yy); I=cv2.remap(im,mx,my,cv2.INTER_LINEAR)/255.; M=cv2.remap(m,mx,my,cv2.INTER_LINEAR)>250; I=(I-e[k][3:])/e[k][:3]; g.append([np.median(I[M][:,c])/np.median(Y[M][:,c]/255.) for c in range(3)]); print(ids[k],np.round(g[-1],2))
print('gain',np.median(g,0)); np.savez('/tmp/h/w/yardrel.npz',E=E,P0=P0,U=UU,V=VV,u0=u0,u1=u1,v0=v0,v1=v1,gain=np.median(g,0))
