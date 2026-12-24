import numpy as np,sys
def load(p):
    T=open(p).read().split('\n'); names=[];par=[];off=[];ch=[];st=[];i=0;cur=-1
    for i,l in enumerate(T):
        a=l.split()
        if not a: continue
        if a[0] in('ROOT','JOINT'): names.append(a[1]);par.append(cur);off.append(None);ch.append(None);cur=len(names)-1
        elif a[0]=='End': st.append(cur); names.append('end');par.append(cur);off.append(None);ch.append([]);cur=len(names)-1
        elif a[0]=='OFFSET': off[cur]=list(map(float,a[1:4]))
        elif a[0]=='CHANNELS': ch[cur]=a[2:]
        elif a[0]=='}': cur=par[cur]
        elif a[0]=='MOTION': break
    n=int(T[i+1].split()[1]); dt=float(T[i+2].split()[2]); M=np.array([list(map(float,l.split())) for l in T[i+3:i+3+n]]); off=np.array(off)
    G=np.zeros((n,len(names),3,3)); P=np.zeros((n,len(names),3)); c=0; ax={'X':0,'Y':1,'Z':2}
    for j in range(len(names)):
        L=np.tile(np.eye(3),(n,1,1)); t=np.tile(off[j],(n,1))
        for q in ch[j]:
            v=M[:,c]; c+=1
            if q[1:]=='position': t[:,ax[q[0]]]=v; continue
            a=np.radians(v); C,S=np.cos(a),np.sin(a); R=np.tile(np.eye(3),(n,1,1)); k=ax[q[0]]; u,w=(k+1)%3,(k+2)%3; R[:,u,u]=C;R[:,u,w]=-S;R[:,w,u]=S;R[:,w,w]=C; L=L@R
        if par[j]<0: G[:,j]=L;P[:,j]=t
        else: G[:,j]=G[:,par[j]]@L; P[:,j]=P[:,par[j]]+np.einsum('nij,nj->ni',G[:,par[j]],t)
    return names,par,G,P,dt
if __name__=='__main__':
    for f in sys.argv[1:]:
        nm,par,G,P,dt=load(f); h=P[:,0]; hp=lambda n: P[:,nm.index(n)]; sz=np.linalg.norm(hp('Head')[0]-hp('LeftFoot')[0]); v=np.linalg.norm(np.gradient(h[:,[0,2]],axis=0),axis=1)/dt/sz; y=hp('LeftFoot')[:,1]; print(f,len(h),'dt %.4f'%dt,'size %.1f'%sz,'speed',np.round(v[10::max(1,len(v)//14)],2)); 
