# small corrections after the build that must not disturb the texture layout
import numpy as np
f='/tmp/c/w/cell.npz'; m=dict(np.load(f,allow_pickle=True)); parts=list(m['parts']); mats=list(m['mats']); t=m['part']==parts.index('trees'); q=m['pos'][t]; X1=67.83
if 'outside' not in mats: mats.append('outside'); y,z=q[...,1],q[...,2]; q[...,0]=X1+6; q[...,1]=np.where(y>0,15.,-11.); q[...,2]=np.where(z>40,66.,23.); m['pos'][t]=q; m['mat'][t]=len(mats)-1; m['mats']=np.array(mats); np.savez(f,**m)
free=[i for i,n in enumerate(parts) if n=='trees' or n.startswith(('photo','drawing','letter','note'))]; open('/tmp/c/w/free','w').write(' '.join(map(str,free))); print(len(parts),free)
