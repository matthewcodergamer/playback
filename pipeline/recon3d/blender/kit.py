# Building kit for the cell: boxes, plates, tubes, turned parts, cloth. Used by cell.py through exec.
import bpy, bmesh, sys, math, random, numpy as np
from mathutils import Vector, Matrix
random.seed(4); np.random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=sc.collection
AX=np.load(sys.argv[1]+'/true.npz')['N']; OLD=False     # OLD: numbers measured in the first, slightly turned axes
def b(x,y,z):                                         # room -> blender. The window wall leans in by a few cm from left to right, as measured
    if OLD: x,y,z=AX@np.array([x,y,z],float)
    elif z<9: z=z-.06*max(-9,min(9,x))*max(0,min(1,(9-z)/6))
    return Vector((x,-z,y))
MAT={}
def mat(n):
    if n not in MAT: MAT[n]=bpy.data.materials.new(n)
    return MAT[n]
def obj(n,me,m,dens=1.,smooth=False):
    o=bpy.data.objects.new(n,me); col.objects.link(o); me.materials.clear(); me.materials.append(mat(m)); o['dens']=dens
    for p in me.polygons: p.use_smooth=smooth
    return o
def box(n,x0,x1,y0,y1,z0,z1,m,bev=.06,dens=1.,rot=0,about=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
    for v in bm.verts: v.co=b(x0+(v.co.x+.5)*(x1-x0),y0+(v.co.z+.5)*(y1-y0),z0+(v.co.y+.5)*(z1-z0))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES',profile=.6)
    if rot: c=b(*(about or ((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))); bmesh.ops.rotate(bm,verts=bm.verts,cent=c,matrix=Matrix.Rotation(rot,3,'Z'))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,dens,True)
def poly(n,pts,th,ax,m,bev=.04,dens=1.):              # flat plate: outline points, pushed along an axis
    bm=bmesh.new(); vs=[bm.verts.new(b(*p)) for p in pts]; f=bm.faces.new(vs); e=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,verts=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)],vec=b(*[th*(i==ax) for i in range(3)]))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=1,affect='EDGES')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,dens,False)
def tube(n,pts,r,m,seg=10,dens=1.):
    cu=bpy.data.curves.new(n,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=seg//4; s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,p in enumerate(pts): s.points[i].co=(*b(*p),1)
    cu.use_fill_caps=True; o=bpy.data.objects.new(n,cu); col.objects.link(o); me=bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); return obj(n,me,m,dens,True)
def lathe(n,prof,c,m,seg=28,dens=1.):                 # turned part: (radius, height) pairs round an upright axis
    bm=bmesh.new(); R=[[bm.verts.new(b(c[0]+r*math.cos(a),c[1]+h,c[2]+r*math.sin(a))) for a in [2*math.pi*i/seg for i in range(seg)]] for r,h in prof]
    for p,q in zip(R,R[1:]):
        for i in range(seg): bm.faces.new((p[i],p[(i+1)%seg],q[(i+1)%seg],q[i]))
    for r in (R[0],R[-1]):
        if len(set(v.co.to_tuple(3) for v in r))>2: bm.faces.new(r)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,dens,True)
def quad(n,p,m,dens=1.):                              # p: top left, top right, bottom right, bottom left seen from the room
    me=bpy.data.meshes.new(n); me.from_pydata([b(*q) for q in (p[3],p[2],p[1],p[0])],[],[(0,1,2,3)]); return obj(n,me,m,dens)
ZW=.8
def soft(n,x0,x1,y0,y1,z0,z1,m,dens,sag=.12,seed=0):  # mattress: rounded box with a little sag and wrinkles
    o=box(n,x0,x1,y0,y1,z0,z1,m,.28,dens); me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>1.2],cuts=14,use_grid_fill=True)
    for v in bm.verts: X,Z,Y=v.co.x,-v.co.y,v.co.z; w=math.sin(X*1.7+Z*.9+seed)*math.sin(Z*1.1-X*.6+seed*2); v.co.z+=w*sag*.4*(Y>(y0+y1)/2); v.co.x+=.07*math.sin(Z*2.1+Y*3+seed)*(abs(X-x0)<.4)
    bm.to_mesh(me)
    for p in me.polygons: p.use_smooth=True
    return o
def cloth_drop(o,coll,frames,quality=6,pressure=0,pin=None,stiff=8,mass=.25):
    for c in coll:
        if not any(m.type=='COLLISION' for m in c.modifiers): c.modifiers.new('c','COLLISION'); c.collision.thickness_outer=.03; c.collision.cloth_friction=12
    m=o.modifiers.new('cloth','CLOTH'); s=m.settings; s.quality=quality; s.mass=mass; s.tension_stiffness=stiff; s.compression_stiffness=stiff; s.shear_stiffness=stiff*.5; s.bending_stiffness=.35; s.air_damping=2
    if pressure: s.use_pressure=True; s.uniform_pressure_force=pressure
    m.collision_settings.distance_min=.03; m.collision_settings.use_self_collision=True; m.collision_settings.self_distance_min=.03; m.point_cache.frame_start=1; m.point_cache.frame_end=frames+1; sc.frame_end=frames+1
    for f in range(1,frames+1): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; sc.frame_set(1)
    for p in me.polygons: p.use_smooth=True
def pillow(n,c,size,yaw,m,dens,th=.7,tilt=0.,seed=0):  # sculpted: full in the middle, pinched corners, creases running in from the edges
    w,l=size; bm=bmesh.new(); nu,nv=44,30; g={}
    for s_ in (1,-1):
        for i in range(nu+1):
            for j in range(nv+1):
                u,v=2*i/nu-1,2*j/nv-1; edge=i in(0,nu) or j in(0,nv); key=(i,j,0 if edge else s_)
                if key in g: continue
                e=(max(0,1-abs(u)**2.4)*max(0,1-abs(v)**2.4))**.45; pin=1-.07*(u*u*(1-v*v)+v*v*(1-u*u)); a_=math.atan2(v,u); cr=.10*math.sin(a_*9+seed+2*math.sin(a_*3+seed))*max(0,(u*u+v*v)-.25)*e+.05*math.sin(u*3+seed)*math.sin(v*2.5+seed*2)*e
                g[key]=bm.verts.new(Vector((u*w/2*pin,v*l/2*pin,s_*th*e*(1 if s_>0 else .55)+cr-.10*(u*u+v*v))))
        f=lambda i,j: g.get((i,j,s_)) or g[(i,j,0)]
        for i in range(nu):
            for j in range(nv): q=(f(i,j),f(i+1,j),f(i+1,j+1),f(i,j+1)); bm.faces.new(q if s_>0 else q[::-1])
    M=Matrix.Translation(b(*c))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(tilt,4,'X'); bmesh.ops.transform(bm,matrix=M,verts=bm.verts); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,dens,True)
def blanket(n,x0,x1,z0,z1,y,m,coll,dens,fr=46):
    nx,nz=int((x1-x0)*3.2),int((z1-z0)*3.2); bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=nx,y_segments=nz,size=.5)
    for v in bm.verts: X=x0+(v.co.x+.5)*(x1-x0); Z=z0+(v.co.y+.5)*(z1-z0); v.co=b(X,y+.12*math.sin(X*.9+Z*1.3)+.1*math.sin(Z*2.3)+random.random()*.03,Z+.5*math.sin(X*.7)*(abs(v.co.y+.5)<.05))
    me=bpy.data.meshes.new(n); bm.to_mesh(me); o=obj(n,me,m,dens,True); cloth_drop(o,coll,fr,stiff=5,mass=.35); return o
sc.gravity=(0,0,-9.8)
def shelf(N,x0,x1,y,zt,d,tilt=0):
    box(N+'top',x0,x1,y-.14,y,ZW,zt,'metal',.03,d); box(N+'lip',x0,x1,y-.62,y-.1,zt-.12,zt,'metal',.03,d)
    for x in (x0,x1-.12): poly(N+'side%.0f'%x,[(x,y+.02,ZW),(x,y+.02,zt),(x,y-.62,zt),(x,y-3.1,ZW+.1)],.12,0,'metal',.02,d)
def bin_(n,c,s,h,m,d):                                # open box with a rim, a little wider at the top
    x,y,z=c; w,l=s; bm=bmesh.new(); V=lambda k,yy: [bm.verts.new(b(x+sx*w/2*k,yy,z+sz*l/2*k)) for sx,sz in ((-1,-1),(1,-1),(1,1),(-1,1))]; R=[V(.9,y),V(1,y+h),V(1.06,y+h),V(1.06,y+h+.1),V(.96,y+h+.1),V(.87,y+.08)]
    for p,q in zip(R,R[1:]):
        for i in range(4): bm.faces.new((p[i],p[(i+1)%4],q[(i+1)%4],q[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,d)
def towel(n,x,y,z,w,h,m,d,ph):                        # cloth hanging from one corner in folds
    bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=22,y_segments=30,size=.5)
    for v in bm.verts: s,t=v.co.x+.5,.5-v.co.y; k=.18+.82*min(1,t*1.5); fold=math.sin(s*9+ph)*.22*(1-.4*t); v.co=b(x+(s-.35)*w*k+.15*math.sin(t*3+ph),y-t*h*(1-.28*s*(t>.3)),z+fold+.12*t)
    me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,d,True)
