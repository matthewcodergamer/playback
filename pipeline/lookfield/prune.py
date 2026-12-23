import json,numpy as np
N=json.load(open('nodes.json'));M=json.load(open('mesh.json'));X=np.array([n[:2] for n in N])
bad={k for k,n in enumerate(N) if n[2]=='mid' and (576<=n[3]<=650 or 576<=n[4]<=650)}
print('bad',[(k,round(N[k][0]),round(N[k][1])) for k in sorted(bad)])
tri=[t for t in M['tri'] if not set(t)&bad and max(np.hypot(*(X[a]-X[b])) for a,b in ((t[0],t[1]),(t[1],t[2]),(t[0],t[2])))<9]
for t in M['tri']:
    if t not in tri and not set(t)&bad: print('long',[(X[a].round(0).tolist()) for a in t])
# largest connected component by shared edge
print(len(M['tri']),len(tri)); 
from collections import defaultdict,Counter
E=defaultdict(list)
for i,t in enumerate(tri):
    for a,b in ((0,1),(1,2),(0,2)): E[tuple(sorted((t[a],t[b])))].append(i)
comp=[-1]*len(tri);c=0
for i in range(len(tri)):
    if comp[i]>=0: continue
    st=[i];comp[i]=c
    while st:
        u=st.pop();t=tri[u]
        for a,b in ((0,1),(1,2),(0,2)):
            for v in E[tuple(sorted((t[a],t[b])))]:
                if comp[v]<0: comp[v]=c;st.append(v)
    c+=1
print(Counter(comp)); k=Counter(comp).most_common(1)[0][0]; tri=[t for t,c in zip(tri,comp) if c==k]
used=sorted({a for t in tri for a in t}); bd=[e for e,l in E.items() if len(l)==1]
print('views used',len(used),'edges',len({tuple(sorted((t[a],t[b]))) for t in tri for a,b in ((0,1),(1,2),(0,2))}))
json.dump({'tri':tri,'used':used},open('pruned.json','w'))
import cv2
f=lambda q:(int((q[0]+30)*19),int((9-q[1])*21)); im=np.full((760,1700,3),255,np.uint8)
for t in tri: cv2.fillPoly(im,[np.array([f(X[i]) for i in t])],(235,225,200)); 
for t in tri: cv2.polylines(im,[np.array([f(X[i]) for i in t])],True,(150,150,150),1,cv2.LINE_AA)
cv2.imwrite('pr.png',im)
