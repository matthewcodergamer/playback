# quick look: view.py out.jpg part.npz[:r,g,b] ... --cams "x,y,z>tx,ty,tz@fov" ...
import bpy,sys,numpy as np,cv2,math
from mathutils import Vector
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=20; sc.cycles.use_denoising=True; sc.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.55,.62,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
    for p,e,c in(((-14,14,-20),2600,(1,.93,.85)),((18,8,14),1500,(.8,.9,1)),((-10,16,18),1500,(1,1,1))):
        l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=6; l.color=c; o=bpy.data.objects.new('l',l); sc.collection.objects.link(o); o.location=p; o.rotation_euler=(Vector((0,-6,0))-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return sc
def mesh(sc,name,V,F,rgb=(.6,.5,.45),col=None,rough=.6,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(int(i) for i in f if i>=0) for f in F]); 
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Base Color'].default_value=(*rgb,1)
    if col is not None:
        a=me.color_attributes.new('c','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel()); n=m.node_tree.nodes.new('ShaderNodeVertexColor'); n.layer_name='c'; m.node_tree.links.new(n.outputs[0],b.inputs['Base Color'])
    me.materials.append(m); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def shoot(sc,cams,out,w=460,h=620):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; T=[]; sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.image_settings.file_format='PNG'
    for (p,t,f) in cams:
        o.location=p; d=Vector(t)-Vector(p); z=-d.normalized(); x=Vector((0,1,0)).cross(z).normalized(); y=z.cross(x)
        from mathutils import Matrix
        o.matrix_world=Matrix(((x.x,y.x,z.x,p[0]),(x.y,y.y,z.y,p[1]),(x.z,y.z,z.z,p[2]),(0,0,0,1))); c.angle=math.radians(f); sc.render.filepath='/tmp/hero/_v.png'; bpy.ops.render.render(write_still=True); T.append(cv2.imread('/tmp/hero/_v.png'))
    cv2.imwrite(out,np.hstack(T),[1,92])
FULL=[((0,-6,-34),(0,-6.8,0),36),((30,-5,-14),(0,-6.8,0),36),((0,-4,34),(0,-6.8,0),36)]; HEADC=[((0,1.4,-9),(0,1.2,0),30),((7,1.6,-6),(0,1.2,0),30),((-8.5,1.8,2),(0,1.2,0),30),((3,2,8.5),(0,1.0,0),32)]
