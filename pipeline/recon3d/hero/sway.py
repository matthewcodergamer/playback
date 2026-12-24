# The clothes once more, this time while she walks: every fold the steps make is kept, as a small move of each point at 8 moments of the stride
import bpy,numpy as np,struct,time,sys; from rig import *
K=.09; FPS=36; NB=26; PER=int(round(float(S['T'])*FPS)); N=NB+2*PER+1; z=np.load('body0.npz'); W0=reduce(z['w'],z['names'].tolist()); Q=S['q']; print('stride',PER,'pictures')
def at(ph): x=(ph%1)*32; i=int(x)%32; g=x-int(x); a,b=Q[i],Q[(i+1)%32]; b=b*np.sign((a*b).sum(-1,keepdims=True)); q=a*(1-g)+b*g; return q/np.linalg.norm(q,axis=-1,keepdims=True)
def posed(f):
    ph=(f-NB)/PER; G=globals_(at(ph)); k=np.clip((f-2)/(NB-2),0,1); k=k*k*(3-2*k); G={b:Ro.from_rotvec(r.as_rotvec()*k) for b,r in G.items()}; return pose(G,np.zeros(3))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.gravity=(0,-9.81,0); sc.frame_start=1; sc.frame_end=N; sc.render.fps=FPS
def pc2(name,V,W):
    with open(name,'wb') as f:
        f.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,len(V),1.0,1.0,N))
        for i in range(1,N+1): P,R=posed(i); f.write((skin(V,W,P,R)*K).astype('<f4').tobytes())
def mk(name,V,F): me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in V*K],[],[tuple(int(i) for i in f if i>=0) for f in F]); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def moving(name,V,F,W,fr):
    pc2('/tmp/hero/%s.pc2'%name,V,W); o=mk(name,V,F); m=o.modifiers.new('a','MESH_CACHE'); m.cache_format='PC2'; m.filepath='/tmp/hero/%s.pc2'%name; m.forward_axis='POS_Y'; m.up_axis='POS_Z'; m.frame_start=1; o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=.004; o.collision.thickness_inner=.02; o.collision.cloth_friction=fr; o.collision.damping=.6; return o
hand=sum(z['w'][:,i] for i,n in enumerate(z['names'].tolist()) if n.startswith(('wrist','meta','finger','lowerarm02'))); body=moving('bodym',z['V'],[f for f in z['F'] if hand[f].max()<.5],W0,20)
used=np.unique(z['F']); res={}
def run(name,shirt,pin):
    a=np.load(name+'.npz'); V,F=a['V'],a['F']; W=cloth_weights(V,F,z['V'][used],W0[used],shirt); o=mk(name,V,F)
    p=pin(V); g=o.vertex_groups.new(name='pin'); [g.add([int(i)],float(p[i]),'REPLACE') for i in np.where(p>0)[0]]
    # pinned points follow her body: a cache of the skinned cloth drives them
    pc2('/tmp/hero/%sw.pc2'%name,V,W); m=o.modifiers.new('a','MESH_CACHE'); m.cache_format='PC2'; m.filepath='/tmp/hero/%sw.pc2'%name; m.forward_axis='POS_Y'; m.up_axis='POS_Z'; m.frame_start=1; 
    c=o.modifiers.new('cloth','CLOTH'); s=c.settings; s.quality=6; s.mass=.22; s.tension_stiffness=18; s.compression_stiffness=14; s.shear_stiffness=7; s.bending_stiffness=.45; s.tension_damping=8; s.compression_damping=8; s.shear_damping=6; s.air_damping=2.; s.vertex_group_mass='pin'; s.pin_stiffness=1
    q=c.collision_settings; q.collision_quality=3; q.distance_min=.004; q.use_self_collision=False; c.point_cache.frame_end=N; T=time.time(); D=[]; want={NB+PER+int(round(PER*k/8)):k for k in range(8)}; rec={}
    base=None
    for f in range(1,N+1):
        sc.frame_set(f)
        if f in want or f==2:
            e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); X=np.array([v.co for v in e.vertices])/K
            if f==2: continue
            P,R=posed(f); rec[want[f]]=unskin(X,W,P,R)-V
    D=np.stack([rec[k] for k in range(8)]); print(name,'%.0f s'%(time.time()-T),'moves: median %.3f, 95%% %.3f, most %.2f'%(np.median(np.linalg.norm(D,axis=2)),np.percentile(np.linalg.norm(D,axis=2),95),np.linalg.norm(D,axis=2).max())); np.savez(name+'_move.npz',D=D.astype(np.float32),W=W); return o,V,F,W
o,V,F,W=run('pants',False,lambda v: np.clip((v[:,1]+6.05)/.3,0,1)); mv=np.load('pants_move.npz')['D']; bpy.data.objects.remove(o,do_unlink=True)
sc.frame_set(1); moving('pantsm',V,F,W,8); run('shirt',True,lambda v: np.clip((v[:,1]+1.25)/.35,0,1)*np.clip((1.75-np.abs(v[:,0]))/.3,0,1)*.9)
