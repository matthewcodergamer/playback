import sys; sys.path.insert(0,'/tmp/v4'); from meas import *
WX=[0.,23.4,46.8]
P_=[(a+c-3.72,a+c+3.72,d,e) for a in WX for c,d,e in ((0,-4.3,4.35),(0,6.2,8.4))]
def view(k,D,x0,x1,y0,y1,S,only=None):
    J,_,_=rect_(k,2,-D,x0,x1,y0,y1,S); R,t,f,p=CAM[k]; C=-R.T@t; x=np.arange(x0,x1,1/S)+.5/S; y=np.arange(y1,y0,-1/S)-.5/S; X,Y=np.meshgrid(x,y); s=(C[2]-.3)/(C[2]+D); xx=C[0]+(X-C[0])*s; yy=C[1]+(Y-C[1])*s; m=np.zeros(X.shape,bool)
    for i,(a,b,c,d) in enumerate(P_):
        if only is None or i//2 in only: m|=(xx>a+.2)&(xx<b-.2)&(yy>c+.2)&(yy<d-.15)
    return J,m&(J!=np.array([60,0,60])).any(-1)
if __name__=='__main__':
    T=[]
    for k in sorted(CAM):
        R,t,f,p=CAM[k]; C=-R.T@t
        if C[2]<14 or (k[0]=='c'): continue
        J,m=view(k,60.,-120,160,-60,80,1.)
        if m.sum()<900: continue
        T.append((k,int(m.sum()),C.round().tolist()))
    print(len(T),T[::4])
