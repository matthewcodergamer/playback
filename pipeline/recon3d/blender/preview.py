# Renders the Blender cell from the solved cameras of the footage, to compare.   python3 preview.py folder out.png frame[,frame..] [samples]
import bpy, sys, numpy as np
from mathutils import Matrix
D,OUT,FR=sys.argv[1],sys.argv[2],[int(x) for x in sys.argv[3].split(',')]; S=int(sys.argv[4]) if len(sys.argv)>4 else 12
bpy.ops.wm.open_mainfile(filepath=D+'/cell.blend'); sc=bpy.context.scene; p=np.load(D+'/prep.npz'); a=np.load(D+'/axes.npz'); B,O=a['B'],a['O']; f=float(p['f'])
def lights(sun=1.,glow=1.,room=1.):
    import math
    G=[]
    for cx in (0,21.6,43.2):
        l=bpy.data.lights.new('glow','AREA'); l.shape='RECTANGLE'; l.size=7.4; l.size_y=8.8; l.energy=900*glow; l.color=(1,.62,.36); o=bpy.data.objects.new('glow',l); o.location=(cx,.0,0); o.rotation_euler=(math.radians(90),0,0); o.rotation_euler=(math.radians(-90),0,0); sc.collection.objects.link(o); G.append(o)
    l=bpy.data.lights.new('sun','SUN'); l.energy=6*sun; l.angle=.02; l.color=(1,.6,.3); o=bpy.data.objects.new('sun',l); az,el=math.radians(35),math.radians(14); from mathutils import Vector; d=Vector((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),-math.sin(el))); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.8,1); w.node_tree.nodes['Background'].inputs[1].default_value=.0
    for k in range(2): l=bpy.data.lights.new('lamp','AREA'); l.shape='RECTANGLE'; l.size=12; l.size_y=2; l.energy=2600*room; l.color=(.75,.88,1); o=bpy.data.objects.new('lamp',l); o.location=((16,40)[k],-18.5,11.1); sc.collection.objects.link(o)
if __name__=='__main__':
    lights(); sc.render.engine='CYCLES'; sc.cycles.samples=S; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.render.resolution_x=800; sc.render.resolution_y=450; sc.view_settings.view_transform='Standard'
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; c.sensor_width=36; c.lens=36*f/960; c.clip_start=.1; c.clip_end=500; RB=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); ids=list(p['id'])
    for i in FR:
        k=int(np.argmin(np.abs(p['id']-i))); R=p['R'][k]@B.T; C=B@(-p['R'][k].T@p['t'][k]-O); M=np.eye(4); M[:3,:3]=RB@R.T@np.diag([1,-1,-1]); M[:3,3]=RB@C; o.matrix_world=Matrix(M.tolist()); sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
