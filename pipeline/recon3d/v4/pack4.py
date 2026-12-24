# pack4.py: mesh and sheets for the browser
import sys; sys.path.insert(0,'/tmp/v4'); import numpy as np,json,os,cv2; from PIL import Image
OUT='/home/claude/playback/web/lab/w3d'; J=json.load(open(OUT+'/scene.json')); m=np.load('/tmp/v4/mesh.npz',allow_pickle=True); pos=m['pos'].copy(); PN=[str(q) for q in m['parts']]; MT=[str(q) for q in m['mats']]; pm=np.zeros(len(PN),int); pm[m['part']]=m['mat']; u16=lambda x: np.clip(np.round(x*65535),0,65535).astype(np.uint16)
for i,n in enumerate(PN):
    if n.endswith(' blanket') or n.endswith(' blanket low'): k=m['part']==i; q=pos[k]; top=1.25 if n.endswith('blanket') else -9.2; q[...,1]+=.2*np.clip((q[...,1]-top+.6)/.5,0,1); pos[k]=q
def stuff(i,n):   # 1 towelling 2 wool 3 painted steel 4 wall 5 floor 6 cloth 7 inner glass 8 end window 9 mirror 10 foil 11 lamp 12 bare steel
    mt=MT[pm[i]]
    if mt=='glass_in': return 7
    if mt=='glass_out': return 8
    if mt=='mirror': return 9
    if mt=='foil': return 10
    if mt=='lamp': return 11
    if n.startswith(('sink','toilet','tap','mirror frame')): return 12
    if n.startswith(('towel','folded towel')): return 1
    if 'blanket' in n and 'mattress' not in n: return 2
    if n=='floor': return 5
    if (n.startswith('table') and not any(w in n for w in('cup','book','paper'))) or n.startswith('stool'): return 13
    if n.startswith(('wall','ceiling')): return 4
    if 'mattress' in n or 'pillow' in n or n.startswith(('curtain','desk cloth','blue shirt')): return 6
    if n.startswith(('b0','b1','b2','table','stool','ledge','door','frame','ew','obs','panel','post','desk','bracket','shelf edge','shelf')) and not any(w in n for w in('cup','book','paper','roll','bottle')) and mt!='linen': return 3
    return 0
HG=[]; hid=np.zeros(len(PN),int)
for b in('10a','10b','11a','11b','12'):
    k0=[PN.index('bag '+b),PN.index('bag %s cord'%b)]; body_=pos[m['part']==k0[0]].reshape(-1,3); c_=pos[m['part']==k0[1]].reshape(-1,3); r_=pos[m['part']==PN.index('bag %s cord b'%b)].reshape(-1,3); HG.append(dict(kind='bag',top=float(c_[:,1].max()),at=[float(body_[:,0].mean()),float(body_[:,1].mean()),float(body_[:,2].mean())],r=float((np.ptp(body_[:,0])+np.ptp(body_[:,2]))/4),scale=1.)); hid[k0]=len(HG); HG.append(dict(kind='tie',of=len(HG)-1,top=float(r_[:,1].max()),scale=float((c_[:,1].max()-r_[:,1].min())/np.ptp(r_[:,1])))); hid[PN.index('bag %s cord b'%b)]=len(HG)
for b in('10','11','12'):
    for s in('ab','cd'): n_=['towel %s %s'%(b,c) for c in s]; q=np.concatenate([pos[m['part']==PN.index(n)].reshape(-1,3) for n in n_]); HG.append(dict(kind='cloth',top=float(q[:,1].max()),at=q.mean(0).tolist(),len=float(np.ptp(q[:,1])))); hid[[PN.index(n) for n in n_]]=len(HG)
J['hang']=[{k:(round(v,3) if isinstance(v,float) else [round(x,3) for x in v] if isinstance(v,list) else v) for k,v in h.items()} for h in HG]; hv=hid[m['part']]
ST=np.array([stuff(i,n) for i,n in enumerate(PN)]); mt=ST[m['part']]; sh=m['sheet']; od=np.argsort((mt==1)*4+(mt==2)*2,kind='stable'); pos=pos[od]; nr=m['nor'][od]; uv=m['uv'][od]/4096.; mt=mt[od]; hv=hv[od]; sh=sh[od]; fz=(int(((mt!=1)&(mt!=2)).sum()*3),int((mt==2).sum()*3),int((mt==1).sum()*3))
V=np.concatenate([pos,nr,uv],2).reshape(-1,8); lo,hi=V[:,:3].min(0),V[:,:3].max(0); q=np.empty(len(V),[('p','<u2',4),('n','i1',4),('u','<u2',2)]); q['p'][:,:3]=u16((V[:,:3]-lo)/(hi-lo)); q['p'][:,3]=np.repeat(mt*2+sh,3)*2048; q['n'][:,:3]=np.clip(np.round(V[:,3:6]*127),-127,127); q['n'][:,3]=np.repeat(hv,3); q['u']=u16(V[:,6:8]); U,inv=np.unique(q,return_inverse=True)
open(OUT+'/cell.bin','wb').write(U.tobytes()+inv.astype('<u4').tobytes()); J['end']=66.35; Y2=json.load(open('/tmp/v4/yard2.json')); J['far']=[Y2['x0'],Y2['y1'],Y2['S'],Y2['D']]; J['cell']=dict(verts=len(U),index=len(inv),lo=lo.tolist(),hi=hi.tolist(),fuzz=fz)
S=json.load(open('/tmp/v4/shell2.json')); J['walls']=[[s['u'][0],s['v'][1] if s['ax']!=1 else s['v'][0],s['S'] if s['ax']!=1 else -s['S'],s['o'][0],s['o'][1]] for s in (S[k] for k in ('left','end','floor','ceiling','win','back'))]
json.dump(J,open(OUT+'/scene.json','w'),separators=(',',':')); print('cell',len(U),'verts',len(inv)//3,'tris',os.path.getsize(OUT+'/cell.bin')//1024,'KB','kinds',np.bincount(mt))
if 'mesh' not in sys.argv:
    for s in (0,1): Image.fromarray(cv2.imread('/tmp/v4/sheet%d.png'%s)[...,::-1]).save(OUT+'/sheet%d.webp'%s,quality=92,method=4); print('sheet',s,os.path.getsize(OUT+'/sheet%d.webp'%s)//1024,'KB')
    Image.fromarray(cv2.imread('/tmp/v4/view.png')[...,::-1]).save(OUT+'/view.webp',quality=92,method=5); print('view',os.path.getsize(OUT+'/view.webp')//1024)
