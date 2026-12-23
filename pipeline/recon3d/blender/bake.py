# Bakes the light of the cell in four separate parts (sun, glow of the patterned glass, room lamps, light thrown back by the orange shirt) onto its texture sheet.   python3 bake.py folder size samples
import bpy, sys, math, numpy as np, time
from mathutils import Vector
D,N,S=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); bpy.ops.wm.open_mainfile(filepath=D+'/cell.blend'); sc=bpy.context.scene; o=bpy.data.objects['cell']
ALB=dict(block=(.62,.58,.55),floor=(.22,.21,.19),ceiling=(.6,.6,.58),steel=(.27,.30,.40),steel_warm=(.45,.30,.25),mattress=(.5,.34,.26),linen=(.6,.58,.57),linen_stripe=(.6,.6,.62),blanket=(.12,.13,.09),metal=(.3,.3,.3),metal_blue=(.22,.32,.42),green=(.12,.2,.05),redcan=(.5,.12,.1),snack=(.5,.25,.1),towel=(.55,.4,.2),paper_white=(.7,.7,.68),bottle=(.05,.03,.03),label=(.5,.05,.06),cup=(.6,.2,.05),magazine=(.1,.15,.25),papers=(.5,.45,.4),locker=(.12,.11,.11),dark=(.03,.03,.03),lamp=(.7,.7,.7),towel_grey=(.42,.40,.34),net=(.16,.14,.13),blueshirt=(.12,.17,.45))
im=bpy.data.images.new('bake',N,N,alpha=False,float_buffer=True)
for m in o.data.materials:
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); d=nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*ALB[m.name.split('.')[0]],1); u=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(d.outputs[0],u.inputs[0]); t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; nt.nodes.active=t
sun=math.radians(float(sys.argv[4]) if len(sys.argv)>4 else 29.1),math.radians(float(sys.argv[5]) if len(sys.argv)>5 else 3.5)
# stand-in for the person at the window: two smooth blobs that block the light, and glow orange in the fourth part
P=[]
for c,r in (((-1.3,-4.8,1.0),(1.05,1.15,1.3)),((-.97,-5.2,-4.0),(2.6,1.3,3.9)),((-.97,-5.2,-11.4),(1.8,1.1,5.0))): bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=c); q=bpy.context.object; q.scale=r; P.append(q); mt=bpy.data.materials.new('p'); mt.use_nodes=True; q.data.materials.append(mt)
def glowing(on):
    for i,q in enumerate(P): nt=q.data.materials[0].node_tree; nt.nodes.clear(); u=nt.nodes.new('ShaderNodeOutputMaterial'); d=nt.nodes.new('ShaderNodeEmission' if on and i==1 else 'ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(1,1,1,1) if on and i==1 else (.08,.05,.04,1); nt.links.new(d.outputs[0],u.inputs[0])
def make(k):
    glowing(k=='shirt')
    for q in [q for q in bpy.data.objects if q.type=='LIGHT']: bpy.data.objects.remove(q)
    def add(l,loc=(0,0,0)): q=bpy.data.objects.new('l',l); q.location=loc; sc.collection.objects.link(q); return q
    if k=='sun': l=bpy.data.lights.new('s','SUN'); l.energy=math.pi; l.angle=.035; d=Vector((-math.sin(sun[0])*math.cos(sun[1]),-math.cos(sun[0])*math.cos(sun[1]),-math.sin(sun[1]))); add(l).rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if k=='glow':
        for cx in (0,22.93,46.15): l=bpy.data.lights.new('g','AREA'); l.shape='RECTANGLE'; l.size=7.45; l.size_y=8.85; l.energy=1000; add(l,(cx,.3,.05)).rotation_euler=(math.radians(-90),0,0)
        l=bpy.data.lights.new('e','AREA'); l.shape='RECTANGLE'; l.size=22; l.size_y=12.4; l.energy=1500; add(l,(67.9,-44.3,2.2)).rotation_euler=(math.radians(90),0,math.radians(90))
    if k=='room':
        for x in (2.8,22.6,42.4,62.2): l=bpy.data.lights.new('r','AREA'); l.shape='RECTANGLE'; l.size=3.2; l.size_y=18.; l.energy=3000; add(l,(x,-38.15,14.4))
sc.render.engine='CYCLES'; sc.cycles.samples=S; sc.cycles.max_bounces=5; sc.cycles.diffuse_bounces=5; sc.cycles.use_adaptive_sampling=False; sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True; sc.world.node_tree.nodes['Background'].inputs[1].default_value=0; b=sc.render.bake; b.use_pass_direct=True; b.use_pass_indirect=True; b.use_pass_color=False; b.margin=0; b.use_clear=True
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; R={}
for k in ('sun','glow','room','shirt'):
    t=time.time(); make(k); bpy.ops.object.bake(type='DIFFUSE'); a=np.empty(N*N*4,np.float32); im.pixels.foreach_get(a); R[k]=a.reshape(N,N,4)[::-1,:,:3].astype(np.float16); print(k,'%.0fs'%(time.time()-t),float(R[k].max()),flush=True)
np.savez(D+'/light.npz',**R)
