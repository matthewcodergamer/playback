# Lets the cut clothes fall on her: trousers first, the shirt over them
import bpy,bmesh,numpy as np,json,time,sys
from mathutils import Vector
K=.09; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.gravity=(0,-9.81,0); sc.frame_start=1; N=int(sys.argv[1]) if len(sys.argv)>1 else 70; sc.frame_end=N
H=json.load(open('bones.json')); hd={k:np.array(v) for k,v in H['head'].items()}
def mk(name,V,F): me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def act(o): bpy.context.view_layer.objects.active=o; o.select_set(True)
z=np.load('body0.npz'); names=z['names'].tolist(); hand=sum(z['w'][:,i] for i,n in enumerate(names) if n.startswith(('wrist','meta','finger','lowerarm02'))); body=mk('body',z['V']*K,[f for f in z['F'] if hand[f].max()<.5]); m=body.modifiers.new('c','COLLISION'); body.collision.thickness_outer=.004; body.collision.thickness_inner=.02; body.collision.cloth_friction=22; body.collision.damping=.6
a=np.load('shoes_solid.npz'); sh=mk('shoes',a['v']*K,a['f']); d=sh.modifiers.new('d','DECIMATE'); d.ratio=.2; act(sh); bpy.ops.object.modifier_apply(modifier='d'); sh.modifiers.new('c','COLLISION'); sh.collision.thickness_outer=.004
def cloth(name,cut,pin,size,caps=None):
    a=np.load(name+'_solid.npz'); o=mk(name,a['v']*K,a['f']); act(o); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=size*K; bpy.ops.object.modifier_apply(modifier='r')
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); v=np.array([x.co for x in bm.verts])/K; kill=cut(v)
    if 'cap' in a: from scipy.spatial import cKDTree; kill=kill|a['cap'][cKDTree(a['v']).query(v)[1]]
    bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.where(kill)[0]],context='VERTS')
    for _ in range(5):          # smooth the cut edges
        P=[(x,sum((e.other_vert(x).co for e in x.link_edges if e.is_boundary),Vector())/2) for x in bm.verts if x.is_boundary and sum(e.is_boundary for e in x.link_edges)==2]
        for x,c in P: x.co=x.co*.4+c*.6
    bm.to_mesh(o.data); bm.free(); v=np.array([x.co for x in o.data.vertices])/K; print(name,len(v),len(o.data.polygons)); c=o.modifiers.new('cloth','CLOTH'); s=c.settings; s.quality=7; s.mass=.22; s.tension_stiffness=18; s.compression_stiffness=14; s.shear_stiffness=7; s.bending_stiffness=.5; s.tension_damping=8; s.compression_damping=8; s.shear_damping=6; s.air_damping=2.5
    q=c.collision_settings; q.collision_quality=3; q.distance_min=.004; q.use_self_collision=True; q.self_distance_min=.003; q.self_friction=5
    p=pin(v)
    if p is not None: g=o.vertex_groups.new(name='pin'); [g.add([int(i)],float(p[i]),'REPLACE') for i in np.where(p>0)[0]]; s.vertex_group_mass='pin'; s.pin_stiffness=1
    c.point_cache.frame_end=N; t=time.time()
    for f in range(1,N+1): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg).to_mesh(); V=np.array([x.co for x in e.vertices]); V=relax(V,e,.35,2); F=[tuple(p.vertices) for p in e.polygons]; F=np.array([f+(-1,) if len(f)==3 else f for f in F]); print('  fell in %.0f s, moved %.2f'%(time.time()-t,np.linalg.norm(V/K-v,axis=1).mean())); np.savez(name+'.npz',V=V/K,F=F,rest=v)
    bpy.data.objects.remove(o,do_unlink=True); sc.frame_set(1); return mk(name,V,[[i for i in f if i>=0] for f in F])
def relax(V,me,k,n):
    E=np.array([tuple(e.vertices) for e in me.edges]); c=np.bincount(E.ravel(),minlength=len(V)); fc={}
    for p in me.polygons:
        for e in p.edge_keys: fc[e]=fc.get(e,0)+1
    B=np.array([e for e,q in fc.items() if q==1]); b=np.zeros(len(V),bool); b[B.ravel()]=True; cb=np.bincount(B.ravel(),minlength=len(V))
    for _ in range(n):
        S=np.zeros_like(V); np.add.at(S,E[:,0],V[E[:,1]]); np.add.at(S,E[:,1],V[E[:,0]]); SB=np.zeros_like(V); np.add.at(SB,B[:,0],V[B[:,1]]); np.add.at(SB,B[:,1],V[B[:,0]]); m=np.where(b[:,None],SB/np.maximum(cb,1)[:,None],S/np.maximum(c,1)[:,None]); V=V+(m-V)*np.where(b[:,None],.55,k)
    return V
def sleeve(v,sg): s='R' if sg>0 else 'L'; a,b=hd['upperarm01.'+s],hd['lowerarm01.'+s]; a=a+np.array([-sg*.25,0,0]); L=np.linalg.norm(b-a); u=(b-a)/L; t=(v-a)@u; return (t>.60*L)&(v[:,0]*sg>1.45)&(np.linalg.norm(v-a-t[:,None]*u,axis=1)<1.3)
if "shirt" in sys.argv: a=np.load("pants.npz"); pants=mk("pants",a["V"]*K,[[i for i in f if i>=0] for f in a["F"]])
else: pants=cloth('pants',lambda v: (v[:,1]>-5.62)|(v[:,1]<-15.95),lambda v: np.clip((v[:,1]+6.05)/.3,0,1),.125)
m=pants.modifiers.new('c','COLLISION'); pants.collision.thickness_outer=.004; pants.collision.cloth_friction=8
def neck(v): x=np.abs(v[:,0]); k=np.clip((v[:,2]+.45)/.6,0,1); return (v[:,1]>(-1.72+x*1.30)*(1-k)+(-.80+.12*x)*k)&(x<1.0)
cloth('shirt',lambda v: neck(v)|(v[:,1]<-8.05),lambda v: None,.115)
V=np.array([x.co for x in sh.data.vertices])/K; np.savez('shoes.npz',V=V,F=np.array([tuple(p.vertices) for p in sh.data.polygons])); print('shoes',len(V))
