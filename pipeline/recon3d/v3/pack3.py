# packs everything for the browser. Every file is little endian; json lists the pieces
import sys; sys.path.insert(0,'/tmp/h'); import numpy as np,cv2,json,os,subprocess
from rend import model
from PIL import Image
OUT='/home/claude/playback/web/lab/w3d'; NT=np.load('/tmp/c/true.npz')['N']; HD=NT@np.array([-1.8,1.15,4.7]); what=sys.argv[1:] or ['mesh','splat','cut','yard','legs']; J=json.load(open(OUT+'/scene.json')) if os.path.exists(OUT+'/scene.json') else {}
a=np.load('/tmp/h/w/axes.npz'); B,O=a['B'],a['O']; u16=lambda x: np.clip(np.round(x*65535),0,65535).astype(np.uint16)
if 'mesh' in what:
    m=np.load('/tmp/g/w/cell.npz',allow_pickle=True); pos=m['pos'].copy(); PN=list(m['parts'])
    k=m['part']==PN.index('trees'); q=pos[k]; q[...,0]=67.83+1.4; pos[k]=q
    for i,n in enumerate(PN):
        if n.endswith(' blanket') or n.endswith(' blanket low'): k=m['part']==i; q=pos[k]; top=1.25 if n.endswith('blanket') else -9.2; q[...,1]+=.2*np.clip((q[...,1]-top+.6)/.5,0,1); pos[k]=q
    # what each surface is made of: 1 towelling, 2 wool, 3 painted steel, 4 wall, 5 floor, 6 plain cloth; the hairy ones go last so that they can be drawn again as fuzz
    def stuff(n): return 1 if n.startswith(('towel','folded towel')) else 2 if 'blanket' in n and 'mattress' not in n else 5 if n=='floor' else 4 if n.startswith(('wall','ceiling')) else 6 if ('mattress' in n or 'pillow' in n or n.startswith(('curtain','desk cloth','blue shirt'))) else 3 if n.startswith(('b0','b1','b2','table','stool','ledge','door','frame','ew','obs','base','panel','post','desk','sink','toilet','tap')) and not any(w in n for w in('cup','book','paper','roll','bottle')) else 0
    # what hangs from the bunks and can swing: net bags on their cords (the second cord ends at the post, so it bends the other way round) and towels over the rails
    HG=[]; hid=np.zeros(len(PN),int); lowest=lambda names: min(pos[m['part']==PN.index(n)][...,1].min() for n in names)
    for b in('10a','10b','11a','11b','12'):
        k0=[PN.index('bag '+b),PN.index('bag %s cord'%b)]; body_=pos[m['part']==k0[0]].reshape(-1,3); c_=pos[m['part']==k0[1]].reshape(-1,3); r_=pos[m['part']==PN.index('bag %s cord b'%b)].reshape(-1,3); HG.append(dict(kind='bag',top=float(c_[:,1].max()),at=[float(body_[:,0].mean()),float(body_[:,1].mean()),float(body_[:,2].mean())],r=float((np.ptp(body_[:,0])+np.ptp(body_[:,2]))/4),scale=1.)); hid[k0]=len(HG); HG.append(dict(kind='tie',of=len(HG)-1,top=float(r_[:,1].max()),scale=float((c_[:,1].max()-r_[:,1].min())/np.ptp(r_[:,1])))); hid[PN.index('bag %s cord b'%b)]=len(HG)
    for b in('10','11','12'):
        for s in('ab','cd'): n_=['towel %s %s'%(b,c) for c in s]; q=np.concatenate([pos[m['part']==PN.index(n)].reshape(-1,3) for n in n_]); HG.append(dict(kind='cloth',top=float(q[:,1].max()),at=q.mean(0).tolist(),len=float(np.ptp(q[:,1])))); hid[[PN.index(n) for n in n_]]=len(HG)
    J['hang']=[{k:(round(v,3) if isinstance(v,float) else [round(x,3) for x in v] if isinstance(v,list) else v) for k,v in h.items()} for h in HG]; hv=hid[m['part']]
    ST=np.array([stuff(str(n)) for n in PN]); mt=ST[m['part']]; od=np.argsort((mt==1)*2+(mt==2),kind='stable'); pos=pos[od]; nr=m['nor'][od]; uv_=m['uv'][od]; mt=mt[od]; hv=hv[od]; fz=(int(((mt!=1)&(mt!=2)).sum()*3),int((mt==2).sum()*3),int((mt==1).sum()*3)); print('hairy triangles',fz)
    V=np.concatenate([pos,nr,uv_],2).reshape(-1,8); lo,hi=V[:,:3].min(0),V[:,:3].max(0); q=np.empty(len(V),[('p','<u2',4),('n','i1',4),('u','<u2',2)]); q['p'][:,:3]=u16((V[:,:3]-lo)/(hi-lo)); q['p'][:,3]=np.repeat(mt,3)*4096; q['n'][:,:3]=np.clip(np.round(V[:,3:6]*127),-127,127); q['n'][:,3]=np.repeat(hv,3); q['u']=u16(np.c_[V[:,6],1-V[:,7]]); U,inv=np.unique(q,return_inverse=True); 
    # triangles in drawing order that keeps neighbours together
    open(OUT+'/cell.bin','wb').write(U.tobytes()+inv.astype('<u4').tobytes()); J['cell']=dict(verts=len(U),index=len(inv),lo=lo.tolist(),hi=hi.tolist(),fuzz=fz); print('cell',len(U),'verts',len(inv)//3,'tris',os.path.getsize(OUT+'/cell.bin')//1024,'KB')
if 'splat' in what:
    from scipy.spatial.transform import Rotation as Ro
    from scipy.spatial import cKDTree
    c_=np.load('/tmp/c/cams.npz'); CP=-np.einsum('nji,nj->ni',c_['R'],c_['t']); T_=cKDTree(CP)
    def soft(p,S,o,c,tag,cap):
        dn=T_.query(p)[0]; k=dn>1.8; p,S,o,c,dn=p[k],S[k],o[k],c[k],dn[k]; ev=np.sqrt(np.maximum(np.linalg.eigvalsh(S),1e-9)); od=np.argsort(-(o*ev[:,2]*ev[:,1]/np.maximum(dn**2,30)))[:cap]; return p[od],S[od],o[od],c[od],np.full(len(od),tag)
    def common(p,big): X,Y,Z=p.T; return (X>-16.7)&(X<67.1)&(Y>-15.95)&(Y<14.3)&(Z>1.0)&(Z<63.6)&~((X<5.6)&(Z<2.2)&(Y>-10.8))&~((X<9.6)&(Z<1.75)&(Y>-8.8)&(Y<9))&~((X<4.5)&(Z<3))&~((X>-9.5)&(X<3.6)&(Z<9))&~((X>65.6)&(Z>32.8)&(Z<56)&(Y>-4.8)&(Y<9.2))
    # the captured layer of the walk (splat2.cpp) is not packed: next to the finished model it looked worse, see the report
    v,e=model('/tmp/h/w/room_c.out'); M=np.load('/tmp/c/fuse.npy'); L_=M[:3].T; q=(v[:,:3]-O)@B.T@NT.T; p=q@M[:3]+M[3]; o=1/(1+np.exp(-v[:,10])); s=np.exp(v[:,3:6]); R_=L_[None]@(NT@B)[None]@Ro.from_quat(v[:,[7,8,9,6]]).as_matrix(); S=np.einsum('nij,nj,nkj->nik',R_,s*s,R_); c=np.clip(v[:,11:14],0,1); k=(o>.04)&common(p,s.max(1))&(p[:,0]>3.5); A1=soft(p[k],S[k],o[k],c[k],0,60000)
    p,S,o,c,tag=A1; d=np.empty(len(p),[('p','<f4',3),('c','<f2',6),('k','u1',4)]); d['p']=p; d['c']=np.c_[S[:,0,0],S[:,0,1],S[:,0,2],S[:,1,1],S[:,1,2],S[:,2,2]]*64; d['k']=np.round(np.c_[c,o]*255); d.tofile(OUT+'/detail.bin'); J['detail']=dict(count=len(p),scale=64,sets=[len(A1[0])]); print('detail',J['detail'],os.path.getsize(OUT+'/detail.bin')//1024,'KB')
if 'cut' in what:
    M=np.load('/tmp/h/w/cut/meta.npy',allow_pickle=True); L=[]; P=[]
    for n,q in enumerate(M):
        im=cv2.imread('/tmp/h/w/cut/%02d.png'%n,-1); al=im[...,3]; sol=(al>128).astype(np.uint8); nl,lb,st,_=cv2.connectedComponentsWithStats(1-sol); 
        for r in range(1,nl):
            x,y,w,h,A=st[r]
            if x>0 and y>0 and x+w<im.shape[1] and y+h<im.shape[0] and A<2500: im[...,3][lb==r]=255
        nl,lb,st,_=cv2.connectedComponentsWithStats((im[...,3]>40).astype(np.uint8)); big=1+st[1:,4].argmax(); im[...,3][(lb!=big)&(im[...,3]>40)]=0
        near=cv2.dilate((im[...,3]>40).astype(np.uint8),np.ones((9,9),np.uint8)); im[...,3][near==0]=0
        H_=im.shape[0]; rr=np.clip((H_-np.arange(H_))/(H_*.13),0,1)[:,None]; im[...,3]=(im[...,3]*rr).astype(np.uint8); Image.fromarray(im[...,[2,1,0,3]]).save(OUT+'/f%02d.webp'%n,quality=84,alpha_quality=88,method=6); cT=NT@np.array(q['cam']); L.append(dict(az=round(float(np.degrees(np.arctan2(cT[0]-HD[0],cT[2]-HD[2]))),2),f='f%02d.webp'%n)); P.append((q['pos']@NT.T).astype('<f4'))
    # neighbours are brought onto each other: every relief is moved so that the head sits at the same spot
    P=np.array(P); np.array(P,'<f4').tofile(OUT+'/figure.bin'); J['figure']=dict(grid=[57,57],views=L); print('figure',len(L),sum(os.path.getsize(OUT+'/f%02d.webp'%n) for n in range(len(L)))//1024,'KB')
if 'legs' in what:
    # plain shirt hem, trousers and shoes under the cut-out, so that she can be seen from further back; lit like the cut-out: warm rim from the window, dark behind
    V=[];I=[]
    def tube(sec,col,seg=28):   # sections: centre x, y, centre z, radius x, radius z
        b=len(V)
        for (cx,cy,cz,rx,rz) in sec:
            for i in range(seg): a=2*np.pi*i/seg; n=np.array([np.cos(a)/rx,0,np.sin(a)/rz]); n/=np.linalg.norm(n); fold=1+.035*np.sin(a*5+cy*1.3)+.02*np.sin(a*9-cy*2.1); li=.62+.30*max(0,n@np.array([.55,0,-.83]))*2.2+.10*n[2]+.06*np.sin(a*5+cy*1.3); dk=np.clip(1.08+(cy+4)*.052,.45,1.1); V.append([cx+np.cos(a)*rx*fold,cy,cz+np.sin(a)*rz*fold,*(np.clip(np.array(col)*li*dk,0,1))])
        for s_ in range(len(sec)-1):
            for i in range(seg): p=b+s_*seg+i; q=b+s_*seg+(i+1)%seg; I.extend([p,q,p+seg,q,q+seg,p+seg])
    sh=(.44,.165,.115); tr=(.40,.145,.10); dk=(.10,.08,.08)
    tube([(-1.72,-2.6,4.35,2.05,.95),(-1.7,-3.8,4.3,1.95,.98),(-1.65,-5.0,4.25,1.92,1.05),(-1.6,-6.1,4.2,2.0,1.15),(-1.6,-6.7,4.2,2.02,1.18),(-1.6,-6.72,4.2,1.7,.95)],sh)
    for sx in (-1,1): tube([(-1.6+sx*.72,-6.2,4.2,1.12,1.05),(-1.6+sx*.86,-8.0,4.2,1.0,.98),(-1.6+sx*.93,-10.2,4.15,.82,.84),(-1.6+sx*.98,-12.2,4.2,.76,.8),(-1.6+sx*1.0,-13.9,4.2,.74,.82),(-1.6+sx*1.0,-14.05,4.2,.6,.66)],tr); tube([(-1.6+sx*1.03,-13.8,3.95,.44,.8),(-1.6+sx*1.05,-14.2,3.75,.5,1.15),(-1.6+sx*1.05,-14.58,3.75,.52,1.2),(-1.6+sx*1.05,-14.59,3.75,.1,.1)],dk)
    for sx in (-1,1): tube([(-1.72+sx*1.75,-2.3,4.3,.35,.45),(-1.72+sx*1.86,-2.9,4.3,.58,.6),(-1.7+sx*1.98,-4.7,4.15,.55,.58),(-1.68+sx*1.98,-4.72,4.15,.4,.4)],sh); tube([(-1.7+sx*1.98,-4.5,4.12,.40,.42),(-1.66+sx*2.02,-6.0,3.95,.33,.36),(-1.6+sx*2.0,-7.3,3.7,.25,.28)],(.36,.33,.31)); tube([(-1.6+sx*2.0,-7.2,3.7,.22,.26),(-1.6+sx*1.98,-8.0,3.6,.2,.33),(-1.6+sx*1.93,-8.7,3.6,.1,.2),(-1.6+sx*1.93,-8.75,3.6,.02,.05)],(.34,.21,.15))
    V=np.array(V); V[:,1]=np.where(V[:,1]<-5,-5+(V[:,1]+5)*((16.39-5)/(14.59-5)),V[:,1]); V[:,0]+=.44; V[:,2]+=.1; V[:,1]+=.0; V=V.astype('<f4'); I=np.array(I,'<u2'); open(OUT+'/legs.bin','wb').write(V.tobytes()+I.tobytes()); J['legs']=dict(verts=len(V),index=len(I)); print('legs',len(V))
if 'yard' in what:
    y=np.load('/tmp/h/w/yardrel.npz'); E=y['E']; NX,NY=97,69; du=(y['u1']-y['u0'])/72; dv=(y['v1']-y['v0'])/56; ex=lambda n,m,p_: np.concatenate([-(np.arange(m,0,-1)**p_),np.arange(n),n-1+np.arange(1,m+1)**p_]); iu=ex(73,12,2.75); iv=ex(57,6,2.9); u=y['u0']+iu*du; v=y['v0']+iv*dv; U,V=np.meshgrid(u,v); g=y['P0']+U[...,None]*y['U']+V[...,None]*y['V']; r=g-E; gd=np.where(r[...,1]<-1e-3,(-10-E[1])/np.minimum(r[...,1],-1e-3),1e9); D=-(E[2]+r[...,2]*gd); inv=np.where(r[...,1]<-1e-3,1/np.clip(D,9,1e9),0); px=(U-(-4.818))*44; py=(V-(-2.727))*44
    inv=np.maximum(inv,1/170); box=lambda x0,x1,y0,y1,d: np.where((px>x0)&(px<x1)&(py>y0)&(py<y1),1/d,0); inv=np.maximum.reduce([inv,box(60,250,262,400,37.),box(365,540,262,400,37.),box(355,395,195,262,120.)]); wall=np.where((px>465)&(py>240-(px-465)*.31),1/np.interp(px,[465,760],[95,32]),0); inv=np.maximum(inv,wall); inv=cv2.GaussianBlur(inv.astype(np.float32),(0,0),.8,borderType=cv2.BORDER_REPLICATE); D=1/inv; t=(-D-E[2])/r[...,2]; t=np.minimum(t,520/np.linalg.norm(r,axis=-1)); X=(E+r*t[...,None])@NT.T; np.concatenate([X,np.dstack(np.meshgrid(iu/72,iv/56))],2).astype('<f4').tofile(OUT+'/yard.bin'); J['yard']=dict(grid=[NX,NY],gain=[round(float(x),3) for x in y['gain']],eye=(NT@E).round(3).tolist())
    subprocess.run(['cp','/tmp/h/w/yard.mp4','/tmp/h/w/yard.jpg',OUT],check=True); print('yard',os.path.getsize(OUT+'/yard.mp4')//1024,'KB')
CC=np.load('/tmp/c/cams.npz'); PA=-np.einsum('nji,nj->ni',CC['R'],CC['t']); J['sun']=[29.1,3.5]; J['window']=[3.78,4.47]; J['up']=[0,1,0]; J['head']=HD.round(3).tolist(); [J.pop(k_,None) for k_ in('figure','legs','move','rig')]; FW=CC['R'][:,2]; J['path']=[[round(float(q),1) for q in (*PA[i],np.degrees(np.arctan2(FW[i][0],-FW[i][2])))] for i in range(0,len(PA),3)]; json.dump(J,open(OUT+'/scene.json','w'),separators=(',',':'))
