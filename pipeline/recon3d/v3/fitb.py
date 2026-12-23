import sys; sys.path.insert(0,'/tmp/g'); from fitc import *
have=lambda L: [k for k in L if k in CAM]
def hl(x0,x1,y,z,n=60): return np.c_[np.linspace(x0,x1,n),np.full(n,y),np.full(n,z)]
def vl(x,y0,y1,z,n=60): return np.c_[np.full(n,x),np.linspace(y0,y1,n),np.full(n,z)]
# parameters: z of the front, left and right outer edge, inner edges, top beam high/low, rail high/low, wide rail high/low, thin low rail high/low
def F(p,tx):
    z,xl,xr,wl,wr,a,b,c,d,e,f_,g,h=p; L=[hl(xl,xr,a,z)]+[hl(xl+.8,t0,b,z) for t0 in tx[:1]]+[hl(tx[1],xr-.7,b,z)]
    for y in (c,d): L+=[hl(xl+wl+.1,tx[0],y,z),hl(tx[1],xr-wr-.1,y,z)]
    for y in (e,f_,g,h): L+=[hl(xl+wl+.1,xr-wr-.1,y,z)]
    for x in (xl,xl+wl,xr-wr,xr): L+=[vl(x,-7,-.2,z),vl(x,-15.5,-8.3,z)]
    return L
B=[([24.85,28.05,41.2,.62,.65,2.05,1.35,.45,.15,-7.15,-7.95,-10.65,-11.1],(32.8,38.8),['1079','1083','1087','1091','1095','m_0092','m_0095','m_0098','m_0100','m_0103','m_0106','m_0109','m_0163','m_0165','m_0174','m_0205','m_0206']),
([24.85,4.9,18.1,.62,.65,2.05,1.35,.45,.15,-7.15,-7.95,-10.65,-11.1],(7.4,15.7),['1015','1079','1083','1087','1091','1095','1099','1103','b_0005','b_0008','b_0011','m_0092','m_0095','m_0098','m_0101','m_0106','m_0109','m_0112','m_0163']),
([24.85,51.2,64.4,.62,.65,2.05,1.35,.45,.15,-7.15,-7.95,-10.65,-11.1],(57.,61.4),['m_0206','m_0279','m_0281','m_0283','m_0285','m_0287','m_0289','m_0290','m_0291','m_0292','m_0205','m_0174','m_0177'])]
import __main__
if __name__!="__main__": B=[]
o=[]
for p,tx,ks in B:
    ks=have(ks); print(len(ks)); o.append(fit(lambda p: F(p,tx),p,ks,sgs=(4,2,1.2),step=.35,cap=10))
if B: np.save("/tmp/g/bunks.npy",np.array(o))
