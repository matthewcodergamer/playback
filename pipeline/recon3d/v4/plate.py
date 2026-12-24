import sys; sys.path.insert(0,'/tmp/v4'); from meas import *
panes=[(33.1,43.1,-4.5,4.85),(45.2,54.5,-4.5,4.85),(33.1,43.1,6.2,8.55),(45.2,54.5,6.2,8.55)]
def view(k,D,z0,z1,y0,y1,S):   # the picture laid onto the far plane x=66.35+D, only where the ray goes through a pane
    J,_,_=rect_(k,0,66.35+D,z0,z1,y0,y1,S); R,t,f,p=CAM[k]; C=-R.T@t; z=np.arange(z0,z1,1/S)+.5/S; y=np.arange(y1,y0,-1/S)-.5/S; Z,Y=np.meshgrid(z,y); s=(66.35-C[0])/(66.35+D-C[0]); zz=C[2]+(Z-C[2])*s; yy=C[1]+(Y-C[1])*s; m=np.zeros(Z.shape,bool)
    for a,b,c,d in panes: m|=(zz>a+.15)&(zz<b-.15)&(yy>c+.2)&(yy<d-.15)
    return J,m&(J!=np.array([60,0,60])).any(-1)
def rng(D): c=43.+D*.05; h=20+D*.5; return c-h,c+h,-3-D*.25,3+D*.25
if __name__=='__main__':
    ks=['1011','0979','0963','0947','0931','d_0012','m_0186','m_0189','m_0192','m_0165']; ks=[k for k in ks if k in CAM]
    for k in ks: R,t,f,p=CAM[k]; print(k,(-R.T@t).round(1))
    best_=[]
    for D in (160,220,300,400,550,800,1500,4000):
        sc=[]
        for a,b in (('1011','0947'),('0979','0947'),('1011','0963'),('m_0186','m_0189'),('m_0186','m_0165')):
            if a not in CAM or b not in CAM: continue
            A,ma=view(a,D,*rng(D),160/D); B,mb=view(b,D,*rng(D),160/D); m=ma&mb
            if m.sum()<300: sc.append(np.nan); continue
            g=lambda I: cv2.GaussianBlur(cv2.cvtColor(I,cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),1.); x,y=g(A)[m],g(B)[m]; sc.append(np.corrcoef(x,y)[0,1])
        print(D,np.round(sc,2))
