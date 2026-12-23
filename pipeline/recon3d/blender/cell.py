# Builds the prison cell around the window in Blender, at the positions measured in the footage.
#   python3 cell.py out_folder
# Room axes: x right along the window wall, y up, z from the glass into the room. 1 unit = 10.3 cm. Everything visible in the footage is
# measured (see measure notes next to it); parts the footage never shows are marked "invented".
import bpy, bmesh, sys, math, random, numpy as np
from mathutils import Vector, Matrix
OUT=sys.argv[1]; random.seed(4); np.random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=sc.collection
b=lambda x,y,z: Vector((x,-z,y))                      # room -> blender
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
# ---------------------------------------------------------------- walls
ZW=1.4; FL=-14.6; CE=11.7; X0,X1=-21.,62.; ZB=36.; WX=[0.,21.8,43.4]; HX,HY=4.75,5.45; DH=(5.1,-5.0,8.0)     # wall face, floor, ceiling, ends, back wall, window centres, half opening
def holed(n,z,m,dens,X0,X1):                         # wall with openings, cut into a grid so that light and colour can vary over it
    xs=sorted(x for x in set([X0,X1]+[w+s*HX for w in WX for s in (-1,1)]+[w+s*DH[0] for w in WX[1:] for s in (-1,1)]+list(np.arange(X0,X1,3.94))) if X0<=x<=X1); ys=sorted(set([FL,-HY,HY,DH[1],DH[2],CE]+list(np.arange(FL,CE,3.94))))
    v=[b(x,y,z) for y in ys for x in xs]; N=len(xs); f=[]
    for j in range(len(ys)-1):
        for i in range(N-1):
            cx,cy=(xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2
            if (abs(cx)<HX and abs(cy)<HY) or (any(abs(cx-w)<DH[0] for w in WX[1:]) and DH[1]<cy<DH[2]): continue
            f.append((j*N+i,j*N+i+1,(j+1)*N+i+1,(j+1)*N+i))
    me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[q for q in bm.verts if not q.link_faces],context='VERTS'); bm.to_mesh(me); return obj(n,me,m,dens)
holed('wall window',ZW,'block',1.7,X0,16.85); holed('wall window far',ZW,'block',.45,16.85,X1)
quad('wall left',[(X0,CE,ZB),(X0,CE,ZW),(X0,FL,ZW),(X0,FL,ZB)],'block',.4)                # invented
quad('wall right',[(X1,CE,ZW),(X1,CE,ZB),(X1,FL,ZB),(X1,FL,ZW)],'block',.25)              # invented
quad('wall back',[(X1,CE,ZB),(X0,CE,ZB),(X0,FL,ZB),(X1,FL,ZB)],'block',.3)                # invented
quad('floor',[(X0,FL,ZW),(X1,FL,ZW),(X1,FL,ZB),(X0,FL,ZB)],'floor',.35)
quad('ceiling',[(X0,CE,ZB),(X1,CE,ZB),(X1,CE,ZW),(X0,CE,ZW)],'ceiling',.25)
# ---------------------------------------------------------------- windows: casing, step, jamb, inner frame (all edges measured at the first one)
def ring(n,hx0,hy0,z0,hx1,hy1,z1,cx,m,dens):         # strip between two rectangles
    A=[(-hx0,-hy0),(hx0,-hy0),(hx0,hy0),(-hx0,hy0)]; B=[(-hx1,-hy1),(hx1,-hy1),(hx1,hy1),(-hx1,hy1)]; v=[b(cx+x,y,z_) for i in range(4) for x,y,z_ in ((*A[i],z0),(*A[(i+1)%4],z0),(*B[(i+1)%4],z1),(*B[i],z1))]; me=bpy.data.meshes.new(n); me.from_pydata(v,[],[(i*4,i*4+1,i*4+2,i*4+3) for i in range(4)]); return obj(n,me,m,dens)
for k,cx in enumerate(WX[:1]):
    d=2.2; pr=[(HX+.02,HY+.05,ZW-.02),(HX,HY,ZW+.12),(4.22,4.92,ZW+.1),(4.16,4.86,ZW-.02),(4.14,4.84,.80),(3.96,4.66,.76),(3.93,4.62,.70),(3.9,4.6,.34),(3.86,4.55,.3),(3.8,4.49,.28),(3.75,4.45,.04),(3.75,4.45,-.35)]
    for i,(p,q) in enumerate(zip(pr,pr[1:])): ring('frame%d_%d'%(k,i),*p,*q,cx,'steel_warm' if i>=7 else 'steel',d)
for k,cx in enumerate(WX[1:],1):                      # the other windows: blue, two by two panes, a deep rail across the middle
    w,y0,y1=DH; N='win%d '%k; d=.5
    for n_,x0,x1,a_,c_ in (('l',cx-w-.45,cx-w+.45,y0-.5,y1+.5),('r',cx+w-.45,cx+w+.45,y0-.5,y1+.5),('b',cx-w,cx+w,y0-.5,y0+.4),('t',cx-w,cx+w,y1-.4,y1+.5)): box(N+n_,x0,x1,a_,c_,.35,ZW+.16,'metal_blue',.05,d)
    box(N+'m',cx-.3,cx+.3,y0,y1,.2,ZW+.02,'metal_blue',.04,d); box(N+'rail',cx-w,cx+w,2.5,4.5,.15,ZW-.1,'metal_blue',.05,d); box(N+'rail in a',cx-w+.8,cx-.7,2.85,4.15,.6,ZW+.0,'metal_blue',.05,d); box(N+'rail in b',cx+.7,cx+w-.8,2.85,4.15,.6,ZW+.0,'metal_blue',.05,d)
# ---------------------------------------------------------------- bunk: posts, boards, rail, mattresses (post x 4.68, board y -.04..-.52, rail y 1.26, measured)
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
def bunk(k,x0,hero):
    w=12.4; x1=x0+w; L=20.6; z0=ZW+.02; d=1.3 if hero else .22; P=.62; N='b%d '%k
    for i,(x,z) in enumerate([(x0,z0),(x1-P,z0),(x0,L-P),(x1-P,L-P)]): box(N+'post%d'%i,x,x+P,FL,1.72,z,z+P,'steel_warm' if hero and i in(0,) else 'steel',.05,d); box(N+'cap%d'%i,x+.18,x+.44,1.7,1.86,z+.18,z+.44,'steel',.03,.5*d)
    for lvl,y in enumerate((-.04,-10.6)):
        box(N+'side%d a'%lvl,x0+.1,x0+.32,y-.5,y,z0+P,L-P,'steel',.04,d); box(N+'side%d b'%lvl,x1-.32,x1-.1,y-.5,y,z0+P,L-P,'steel',.04,.6*d); box(N+'end%d a'%lvl,x0+P,x1-P,y-.5,y,z0+.1,z0+.32,'steel',.04,.6*d); box(N+'end%d b'%lvl,x0+P,x1-P,y-.5,y,L-.32,L-.1,'steel',.04,.5*d); box(N+'plate%d'%lvl,x0+.3,x1-.3,y-.32,y-.22,z0+.3,L-.3,'steel',0,.4*d)
    box(N+'top bar',x0+P,x1-P,1.45,1.68,z0+.2,z0+.42,'steel',.04,d); box(N+'head rail',x0+P,x1-P,-8.45,-8.1,z0+.1,z0+.42,'steel',.04,d)
    bend=[(x0+.22,1.26-1.02*(1-math.sin(a)),3.1+1.02*(1-math.cos(a))) for a in np.linspace(0,math.pi/2,7)]; tube(N+'rail',[(x0+.22,-.1,3.1),(x0+.22,.15,3.1)]+bend+[(x0+.22,1.26,z) for z in np.linspace(5,18.4,8)]+[(x0+.22,.2,19.3),(x0+.22,-.1,19.3)],.17,'steel_warm' if hero else 'steel',16,d)
    top=soft(N+'mattress top',x0+.42,x1-.42,-.2,1.08,z0+.5,L-.5,'mattress',d*.9,seed=k); low=soft(N+'mattress low',x0+.42,x1-.42,-10.8,-9.75,z0+.5,L-.5,'mattress',d*.6,seed=k+3)
    if hero:
        side=[o for o in bpy.data.objects if o.name in (N+'side0 a',N+'rail')]
        pillow(N+'pillow a',(8.9,1.5,4.3),(7.4,4.5),.12,'linen',1.2,.72,0,1); pillow(N+'pillow b',(10.2,2.25,4.2),(7.2,4.4),-.1,'linen',1.2,.66,.1,3)
        blanket(N+'blanket',x0-2.6,x1+.6,7.6,20.2,2.1,'blanket',[top]+side,1.2)
        pillow(N+'pillow low',(10.8,-9.25,5.2),(7.4,4.7),-.35,'linen_stripe',1.2,.68,.1,5); blanket(N+'blanket low',x0+.6,x1+.4,9.2,20.0,-8.9,'blanket',[low],.9,36)
    else:
        for y,l in ((1.75,top),(-9.1,low)): 
            for src in ('b0 pillow a',): o=bpy.data.objects[src].copy(); o.data=o.data.copy(); o.name=N+'pillow %.0f'%y; col.objects.link(o); o.matrix_world=Matrix.Translation(b(x0+4,y-1.75+.0,0)-b(4.62,0,0)); o['dens']=.25; bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world=Matrix.Identity(4)
        for y in (0,-10.6): o=bpy.data.objects['b0 blanket'].copy(); o.data=o.data.copy(); o.name=N+'blanket %.0f'%y; col.objects.link(o); o.data.transform(Matrix.Translation(b(x0-4.62,y,0))); o['dens']=.2
bunk(0,4.62,True); bunk(1,26.6,False); bunk(2,48.2,False)
# ---------------------------------------------------------------- shelf over the lower bunk, with what lies on it
def shelf(N,x0,x1,y,zt,d,tilt=0):
    box(N+'top',x0,x1,y-.14,y,ZW,zt,'metal',.03,d); box(N+'lip',x0,x1,y-.62,y-.1,zt-.12,zt,'metal',.03,d)
    for x in (x0,x1-.12): poly(N+'side%.0f'%x,[(x,y+.02,ZW),(x,y+.02,zt),(x,y-.62,zt),(x,y-3.1,ZW+.1)],.12,0,'metal',.02,d)
shelf('shelf1 ',8.5,16.2,-3.2,3.42,1.4); shelf('shelf2 ',7.6,15.8,6.6,3.5,.9); shelf('shelf3 ',30.2,37.6,6.0,4.2,.5); shelf('shelf4 ',30.2,37.6,-3.2,3.4,.35)
def bin_(n,c,s,h,m,d):                                # open box with a rim, a little wider at the top
    x,y,z=c; w,l=s; bm=bmesh.new(); V=lambda k,yy: [bm.verts.new(b(x+sx*w/2*k,yy,z+sz*l/2*k)) for sx,sz in ((-1,-1),(1,-1),(1,1),(-1,1))]; R=[V(.9,y),V(1,y+h),V(1.06,y+h),V(1.06,y+h+.1),V(.96,y+h+.1),V(.87,y+.08)]
    for p,q in zip(R,R[1:]):
        for i in range(4): bm.faces.new((p[i],p[(i+1)%4],q[(i+1)%4],q[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,d)
bin_('green bin',(9.9,-3.18,2.35),(2.2,1.7),1.15,'green',1.6); lathe('tin a',[(0,0),(.5,0),(.5,1.75),(.46,1.8),(0,1.8)],(9.75,-3.08,2.3),'redcan',24,1.4); lathe('tin b',[(0,0),(.36,0),(.36,1.6),(0,1.62)],(10.6,-3.08,2.2),'redcan',20,1.2); box('snack a',12.2,13.3,-3.18,-2.95,2.2,2.9,'snack',.05,1.2,.4); box('snack b',13.5,14.2,-3.18,-2.9,2.3,2.8,'snack',.05,1.2,-.2)
me_t=[]; 
def towel(n,x,y,z,w,h,m,d,ph):                        # cloth hanging from one corner in folds
    bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=22,y_segments=30,size=.5)
    for v in bm.verts: s,t=v.co.x+.5,.5-v.co.y; k=.18+.82*min(1,t*1.5); fold=math.sin(s*9+ph)*.22*(1-.4*t); v.co=b(x+(s-.35)*w*k+.15*math.sin(t*3+ph),y-t*h*(1-.28*s*(t>.3)),z+fold+.12*t)
    me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,d,True)
towel('towel',8.75,-4.2,3.0,1.7,4.4,'towel',1.4,.4); towel('towel up',11.8,6.1,3.4,2.6,3.0,'towel',.8,2.)
# ---------------------------------------------------------------- tray on the far post, with roll, bottle and cup
poly('tray',[(17.0,-8.15,1.6),(22.6,-8.15,1.9),(22.2,-8.15,4.6),(18.9,-8.15,6.3),(17.0,-8.15,4.4)],-.22,1,'metal_blue',.03,1.2); poly('tray under',[(17.05,-8.36,1.7),(21.6,-8.36,2.),(21.2,-8.36,4.3),(18.8,-8.36,5.9),(17.05,-8.36,4.2)],-.75,1,'metal_blue',.03,.6)
lathe('roll',[(.16,.02),(.5,0),(.52,.05),(.52,1.0),(.5,1.05),(.17,1.03),(.16,.02)],(18.2,-8.14,2.6),'paper_white',28,1.4)
lathe('bottle',[(0,0),(.36,0),(.42,.1),(.42,.55),(.38,.75),(.4,.95),(.42,1.15),(.42,1.65),(.38,1.9),(.24,2.35),(.15,2.6),(.145,2.75)],(20.2,-8.14,3.8),'bottle',28,1.4); lathe('bottle label',[(.425,1.0),(.432,1.02),(.432,1.62),(.425,1.64)],(20.2,-8.14,3.8),'label',28,1.4); lathe('bottle cap',[(0,2.98),(.17,2.98),(.175,2.72),(0,2.72)],(20.2,-8.14,3.8),'paper_white',20,1.)
lathe('cup',[(0,.03),(.31,.03),(.32,0),(.43,1.14),(.47,1.16),(.47,1.2),(.42,1.19),(.31,.1),(0,.09)],(19.0,-8.14,5.1),'cup',28,1.5); box('carton',20.6,22.0,-8.14,-7.6,2.3,3.1,'paper_white',.02,1.2,.15); box('notebook',21.0,22.3,-8.14,-8.0,3.0,4.2,'paper_white',.02,1.,.3)
box('magazine',9.6,12.4,-9.02,-8.95,10.8,12.7,'magazine',0,1.3,.35)
# ---------------------------------------------------------------- paper on the wall (corners measured), pictures come from the footage; the plates lie 3 mm off the wall
zw=ZW+.035
for n_,x0,x1,y0,y1 in [('photo a',5.5,8.05,4.05,7.0),('photo b',6.05,8.0,2.45,3.72),('drawing a',5.45,7.75,-3.3,-.85),('drawing b',6.5,8.35,-4.9,-1.7),('letter',5.4,7.3,-6.5,-4.1),('photo c',5.4,7.4,-8.0,-6.6),('note',7.5,7.95,-7.3,-6.2)]: quad(n_,[(x0,y1,zw+.0),(x1,y1,zw+.02),(x1,y0,zw+.06),(x0,y0,zw+.04)],'papers',3.2)
# ---------------------------------------------------------------- locker on the left (top y -2.8, corner x -10.9, measured), stool and door invented
box('locker',-16.4,-10.9,FL,-2.95,ZW+.05,6.6,'locker',.06,.7); box('locker top',-16.6,-10.75,-2.95,-2.75,ZW+.02,6.8,'locker',.04,.8); box('locker door',-16.1,-11.2,FL+.6,-3.4,6.6,6.72,'locker',.03,.6)
box('door',-9.,1.,FL,7.,ZB-.35,ZB-.05,'steel',.05,.35); box('door frame l',-9.8,-9.,FL,7.8,ZB-.5,ZB,'steel',.05,.2); box('door frame r',1.,1.8,FL,7.8,ZB-.5,ZB,'steel',.05,.2); box('door frame t',-9.8,1.8,7.,7.8,ZB-.5,ZB,'steel',.05,.2); box('door glass',-5.4,-2.6,1.,5.,ZB-.42,ZB-.32,'dark',.02,.2)
for k,x in enumerate((10,34)): box('lamp%d'%k,x,x+12,CE-.5,CE,17.5,19.5,'lamp',.05,.3)
# table and stools in the middle of the cell (the round blue table of the recordings; its place here is approximate)
T=(33.,27.); lathe('table',[(0,-8.1),(6.2,-8.1),(6.35,-7.95),(6.35,-7.7),(6.2,-7.55),(0,-7.55)],(T[0],0,T[1]),'metal_blue',56,.5); lathe('table leg',[(.45,FL),(.45,-8.1)],(T[0],0,T[1]),'metal_blue',16,.2)
for a in (.4,2.,3.6,5.2): cx,cz=T[0]+7.6*math.cos(a),T[1]+7.6*math.sin(a)*.95; lathe('stool%.0f'%(a*10),[(0,-10.5),(1.5,-10.5),(1.55,-10.4),(1.5,-10.2),(0,-10.2)],(cx,0,cz),'metal_blue',28,.3); lathe('stool leg%.0f'%(a*10),[(.2,FL),(.2,-10.5)],(cx,0,cz),'metal_blue',12,.15)
# ---------------------------------------------------------------- one mesh, one texture sheet
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    m=o.modifiers.new('t','TRIANGULATE') if False else None
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type!='MESH': continue
    for m in list(o.modifiers): o.modifiers.remove(m)
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='uv'); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58),island_margin=0,scale_to_bounds=False,correct_aspect=False); bpy.ops.object.mode_set(mode='OBJECT')
    # true size of the texture on the surface, times the wanted density
    me=o.data; A=sum(p.area for p in me.polygons); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); S=0
    for p in me.polygons: q=uv[p.loop_start:p.loop_start+p.loop_total]; x,y=q[:,0],q[:,1]; S+=abs(np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1)))/2
    uv*=math.sqrt(A/max(S,1e-9))*o['dens']*.01; me.uv_layers[0].data.foreach_set('uv',uv.ravel()); at=me.attributes.new('part','INT','FACE'); idx=sorted(q.name for q in bpy.data.objects if q.type=='MESH').index(o.name); at.data.foreach_set('value',np.full(len(me.polygons),idx,np.int32)); o.select_set(False)
names=sorted(q.name for q in bpy.data.objects if q.type=='MESH'); print('parts',len(names),'triangles',sum(sum(p.loop_total-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
for o in bpy.data.objects: o.select_set(o.type=='MESH')
bpy.context.view_layer.objects.active=bpy.data.objects[names[0]]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.name='cell'; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0012,shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
me=o.data; nT=len(me.polygons); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); vi=np.empty(nT*3,np.int32); me.loops.foreach_get('vertex_index',vi); uv=np.empty(nT*6,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); no=np.array([c.vector for c in me.corner_normals],np.float32); mi=np.empty(nT,np.int32); me.polygons.foreach_get('material_index',mi); pa=np.empty(nT,np.int32); me.attributes['part'].data.foreach_get('value',pa)
r=lambda a: np.c_[a[:,0],a[:,2],-a[:,1]]              # blender -> room
np.savez(OUT+'/cell.npz',pos=r(co)[vi].reshape(-1,3,3),nor=r(no).reshape(-1,3,3),uv=uv.reshape(-1,3,2),mat=mi,part=pa,mats=[m.name for m in me.materials],parts=names); bpy.ops.wm.save_as_mainfile(filepath=OUT+'/cell.blend'); print('uv used',float(np.abs(np.cross(uv.reshape(-1,3,2)[:,1]-uv.reshape(-1,3,2)[:,0],uv.reshape(-1,3,2)[:,2]-uv.reshape(-1,3,2)[:,0])).sum()/2) if False else 'ok')
