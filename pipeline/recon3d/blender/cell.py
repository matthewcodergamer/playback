# Builds the whole cell in Blender, at the positions measured in the recordings.
#   python3 cell.py folder        (folder holds true.npz and gets cell.npz, cell.blend)
# Axes: x right along the window wall, y up, z from the glass into the room; 1 unit is about 9 cm. Measured unless marked "invented".
import sys,os; OUT=sys.argv[1]; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'kit.py')).read())
FL,CE,X0,X1,ZB=-16.39,15.1,-17.27,67.83,64.21; WX=[0.,22.93,46.15]; HX,HY=4.75,5.45; WC=.05
# ---------------------------------------------------------------- walls, floor, ceiling
def grid(n,o,u,v,nu,nv,m,dens,hole=lambda a,b_:False):  # flat surface from corner o along u and v; hole(a,b) in units along u and v
    lu,lv=np.linalg.norm(u),np.linalg.norm(v); us=sorted(set([0.,lu]+[x for x in nu if 0<x<lu])); vs=sorted(set([0.,lv]+[x for x in nv if 0<x<lv])); o,u,v=np.array(o,float),np.array(u,float)/lu,np.array(v,float)/lv; pts=[b(*(o+u*p+v*q)) for q in vs for p in us]; N=len(us); f=[(j*N+i,j*N+i+1,(j+1)*N+i+1,(j+1)*N+i) for j in range(len(vs)-1) for i in range(N-1) if not hole((us[i]+us[i+1])/2,(vs[j]+vs[j+1])/2)]
    me=bpy.data.meshes.new(n); me.from_pydata(pts,[],f); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[q for q in bm.verts if not q.link_faces],context='VERTS'); bm.to_mesh(me); return obj(n,me,m,dens)
st=lambda a,b_,s: list(np.arange(a,b_,s)); H=CE-FL; yy=[-HY+WC-FL,HY+WC-FL]+st(0,H,4)
for n,a,b_,d in (('wall window',X0,18.,1.5),('wall window b',18.,41.,.7),('wall window c',41.,X1,.45)): grid(n,(a,FL,ZW),(b_-a,0,0),(0,H,0),[w+s*HX-a for w in WX for s in (-1,1)]+st(0,b_-a,3),yy,'block',d,lambda p,q,a=a: any(abs(p+a-w)<HX for w in WX) and abs(q+FL-WC)<HY)
grid('wall left',(X0,FL,ZB),(0,0,ZW-ZB),(0,H,0),st(0,64,4),st(0,H,4),'block',.75)
E0,E1,EY0,EY1=32.3,56.4,-5.4,9.8; grid('wall end',(X1,FL,ZW),(0,0,ZB-ZW),(0,H,0),[E0+.5-ZW,E1-.5-ZW]+st(0,64,4),[EY0+.5-FL,EY1-.5-FL]+st(0,H,4),'block',.7,lambda p,q: E0+.5<p+ZW<E1-.5 and EY0+.5<q+FL<EY1-.5)
grid('wall back',(X1,FL,ZB),(X0-X1,0,0),(0,H,0),st(0,86,4),st(0,H,4),'block',.75); grid('floor',(X0,FL,ZB),(X1-X0,0,0),(0,0,ZW-ZB),st(0,86,4),st(0,64,4),'floor',.75); grid('ceiling',(X0,CE,ZW),(X1-X0,0,0),(0,0,ZB-ZW),st(0,86,8),st(0,64,8),'ceiling',.2)
for n,a in (('base back',(X0,X1,FL,FL+1.75,ZB-.12,ZB)),('base end',(X1-.12,X1,FL,FL+1.75,ZW,ZB)),('base left',(X0,X0+.12,FL,FL+1.75,ZW,ZB)),('base window',(X0,X1,FL,FL+1.75,ZW,ZW+.12))): box(n,*a,'dark',0,.35)
# ---------------------------------------------------------------- the three windows of the bunk wall: casing, step, jamb, inner frame
def ring(n,hx0,hy0,z0,hx1,hy1,z1,cx,m,dens):
    A=[(-hx0,-hy0),(hx0,-hy0),(hx0,hy0),(-hx0,hy0)]; B=[(-hx1,-hy1),(hx1,-hy1),(hx1,hy1),(-hx1,hy1)]; v=[b(cx+x,y+WC,z_) for i in range(4) for x,y,z_ in ((*A[i],z0),(*A[(i+1)%4],z0),(*B[(i+1)%4],z1),(*B[i],z1))]; me=bpy.data.meshes.new(n); me.from_pydata(v,[],[(i*4,i*4+1,i*4+2,i*4+3) for i in range(4)]); return obj(n,me,m,dens)
for k,cx in enumerate(WX):
    d=[2.2,.9,.4][k]; Z=ZW-1.12; pr=[(HX+.02,HY+.05,ZW-.02),(HX,HY,ZW+.1),(4.22,4.92,ZW+.08),(4.16,4.86,ZW-.02),(4.14,4.84,Z+.66),(3.98,4.68,Z+.62),(3.95,4.64,Z+.57),(3.92,4.62,Z+.28),(3.88,4.57,Z+.25),(3.82,4.51,Z+.23),(3.78,4.47,Z+.03),(3.78,4.47,Z-.35)]
    for i,(p,q) in enumerate(zip(pr,pr[1:])): ring('frame%d_%d'%(k,i),*p,*q,cx,'steel_warm' if i>=7 else 'steel',d)
# ---------------------------------------------------------------- end wall: blue double window, trees outside; posters
def bar(n,y0,y1,z0,z1,t=.5,d=.8): box(n,X1-.12,X1+t,y0,y1,z0,z1,'metal_blue',.05,d)
bar('ew left',EY0,EY1,E0,E0+1.); bar('ew right',EY0,EY1,E1-1.,E1); bar('ew top',EY1-.9,EY1,E0+1.,E1-1.); bar('ew low',EY0,EY0+1.,E0+1.,E1-1.); bar('ew rail',5.1,6.3,E0+1.,E1-1.,.4); bar('ew mid',EY0+1.,EY1-.9,43.75,44.75,.35)
quad('trees',[(X1+30,34,6),(X1+30,34,84),(X1+30,-24,84),(X1+30,-24,6)],'papers',.22)
quad('poster sun',[(X1-.03,5.05,56.95),(X1-.03,5.05,63.0),(X1-.03,-1.55,63.0),(X1-.03,-1.55,56.95)],'papers',1.4); quad('poster beach',[(55.7,3.2,ZB-.03),(46.6,3.2,ZB-.03),(46.6,-1.9,ZB-.03),(55.7,-1.9,ZB-.03)],'papers',1.4); quad('notes',[(64.8,3.4,ZB-.03),(57.4,3.4,ZB-.03),(57.4,-1.2,ZB-.03),(64.8,-1.2,ZB-.03)],'papers',1.)
# ---------------------------------------------------------------- back wall: observation window, door, mirror
def fr(N,x0,x1,y0,y1,w,m,d,dep=.35):
    for n,a in (('l',(x1-w,x1,y0,y1)),('r',(x0,x0+w,y0,y1)),('t',(x0+w,x1-w,y1-w,y1)),('b',(x0+w,x1-w,y0,y0+w))): 
        if n!='b' or N!='door': box(N+' '+n,*a,ZB-dep,ZB+.05,m,.05,d)
fr('obs',30.9,43.8,-5.5,10.,1.15,'metal_blue',.8); quad('obs glass',[(42.8,9.,ZB-.06),(32.,9.,ZB-.06),(32.,-4.5,ZB-.06),(42.8,-4.5,ZB-.06)],'dark',.8)
fr('door',13.1,29.4,FL,11.2,1.15,'metal_blue',.8); box('door leaf',14.2,28.3,FL+.1,10.1,ZB-.2,ZB+.05,'metal_blue',.04,.9); quad('door glass',[(23.7,6.1,ZB-.23),(21.5,6.1,ZB-.23),(21.5,-2.,ZB-.23),(23.7,-2.,ZB-.23)],'dark',1.); box('door plate',14.9,16.3,-6.4,-3.4,ZB-.3,ZB-.15,'metal',.04,.8)
box('mirror',-10.15,-6.15,-.15,4.45,ZB-.18,ZB,'metal',.05,1.2)
# sink and toilet: one steel unit
# measured from five camera positions: back panel with the taps, basin, body with bevelled front, bowl with rim
SX,SY,SW=-8.2,-6.42,2.235; box('sink back',SX-SW,SX+SW,SY-.1,-5.24,ZB-.85,ZB,'metal',.05,1.6)
def steel_unit():
    pl=[(-SW,ZB),(-SW,61.5),(-1.18,59.62),(1.18,59.62),(SW,61.5),(SW,ZB)]; bm=bmesh.new()
    lo=[bm.verts.new(b(SX+x,FL,z)) for x,z in pl]; hi=[bm.verts.new(b(SX+x,SY,z)) for x,z in pl]
    for q in range(5): bm.faces.new((lo[q],lo[q+1],hi[q+1],hi[q]))
    n=48; per=[]; seg=[math.dist(pl[q],pl[(q+1)%6]) for q in range(6)]; T=sum(seg)
    for a in range(n):                                              # outline points in the same directions as the basin's rim
        w=2*math.pi*a/n; dx,dz=math.cos(w),math.sin(w); c=(0,61.95); best=None
        for q in range(6):
            (x0,z0),(x1,z1)=pl[q],pl[(q+1)%6]; ex,ez=x1-x0,z1-z0; det=dx*(-ez)+dz*ex
            if abs(det)<1e-9: continue
            t=((x0-c[0])*(-ez)+(z0-c[1])*ex)/det; u=(dx*(z0-c[1])-dz*(x0-c[0]))/det
            if t>0 and -1e-6<=u<=1+1e-6: best=t if best is None else min(best,t)
        per.append((c[0]+dx*best,c[1]+dz*best))
    out=[bm.verts.new(b(SX+x,SY+.06,z)) for x,z in per]; prev=out
    skirt=[bm.verts.new(b(SX+x,SY-.12,z)) for x,z in per]
    for a in range(n): bm.faces.new((skirt[a],skirt[(a+1)%n],out[(a+1)%n],out[a]))
    for rx,rz,y in ((1.74,1.52,SY+.07),(1.66,1.44,SY+.02),(1.56,1.34,SY-.16),(1.36,1.15,SY-.62),(1.0,.82,SY-.98),(.45,.36,SY-1.12),(.14,.12,SY-1.16)):
        ring_=[bm.verts.new(b(SX+rx*math.cos(2*math.pi*a/n),y,61.75+rz*math.sin(2*math.pi*a/n))) for a in range(n)]
        for a in range(n): bm.faces.new((prev[a],prev[(a+1)%n],ring_[(a+1)%n],ring_[a]))
        prev=ring_
    bm.faces.new(prev); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('sink body'); bm.to_mesh(me); return obj('sink body',me,'metal',1.5)
steel_unit()
def steel_bowl():                                                   # toilet: an oval that grows out of the front of the unit
    n=40; bm=bmesh.new(); prev=None; pr=[(1.50,1.75,FL,58.9),(1.46,1.70,-14.7,58.9),(1.62,1.9,-13.6,58.6),(1.92,2.2,-12.5,58.35),(2.05,2.36,-11.85,58.25),(2.06,2.38,-11.55,58.22),(1.98,2.29,-11.42,58.22),(1.62,1.86,-11.46,58.2),(1.50,1.72,-11.75,58.2),(1.30,1.45,-12.7,58.35),(.85,.95,-13.5,58.6),(.42,.5,-13.75,58.75)]
    for rx,rz,y,cz in pr:
        r=[bm.verts.new(b(SX-.1+rx*math.cos(2*math.pi*a/n),y,cz+rz*math.sin(2*math.pi*a/n))) for a in range(n)]
        if prev: 
            for a in range(n): bm.faces.new((prev[a],prev[(a+1)%n],r[(a+1)%n],r[a]))
        prev=r
    bm.faces.new(prev); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('toilet'); bm.to_mesh(me); return obj('toilet',me,'metal',1.7,True)
steel_bowl()
for x in (-1.05,0.,.95): tube('tap%d'%int(x*10),[(SX+x,-5.78,ZB-.86),(SX+x,-5.78,ZB-1.02-(.55 if x==0 else 0)),*([(SX,-6.02,ZB-1.72)] if x==0 else [])],.12 if x==0 else .17,'metal',10,1.4)
# partition: post from floor to ceiling, holed panel, small ledge
box('post',1.85,2.75,FL,CE,43.6,44.5,'metal_blue',.05,1.1); box('post foot',1.5,3.1,FL,FL+.15,43.2,44.9,'metal_blue',.03,.8); box('panel',2.18,2.42,-12.1,2.8,44.5,ZB-1.4,'steel',.03,1.1); poly('panel arm',[(2.3,3.7,ZB-1.5),(2.3,3.7,ZB-.3),(2.3,-1.,ZB-.3),(2.3,-1.,ZB-1.5)],.25,0,'metal_blue',.03,.5); box('ledge',.9,2.2,-5.5,-5.3,49.,54.,'steel',.03,.8)
tube('rope',[(2.3-13.3*t,11.3-1.9*4*t*(1-t)-.6*t,44.-1.5*t) for t in np.linspace(0,1,22)],.15,'linen',8,.8)
def curtain():
    bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=70,y_segments=24,size=.5)
    for v in bm.verts: s,t=v.co.x+.5,.5-v.co.y; x=-17.0+s*(5.2+1.6*(1-t)); v.co=b(x,11.-t*27.,42.6-.4*s+math.sin(s*34)*.55*(.55+.45*t)+.2*math.sin(s*11+t*3))
    me=bpy.data.meshes.new('curtain'); bm.to_mesh(me); return obj('curtain',me,'linen',.8,True)
curtain()
# desk along the left wall, with books, a blue cloth and paper rolls
DY=-4.55; box('desk top',X0+.05,-10.98,DY-.3,DY,13.2,31.35,'metal',.05,1.7); box('desk side',-11.24,-11.0,FL,DY-.04,13.2,31.3,'metal_blue',.03,1.1); box('desk end',X0+.1,-11.05,FL,DY-.1,31.1,31.33,'metal_blue',.03,.8); box('desk front',X0+.1,-11.05,FL,DY-.1,13.2,13.4,'metal_blue',.03,.4)
bin_('desk bin',(-13.5,FL,33.4),(3.,2.2),5.2,'dark',.7)
def slab(n,c,y0,y1,m,d):   # flat thing with four corners
    bm=bmesh.new(); lo=[bm.verts.new(b(x,y0,z)) for x,z in c]; hi=[bm.verts.new(b(x,y1,z)) for x,z in c]; bm.faces.new(hi); bm.faces.new(lo[::-1])
    for i in range(4): bm.faces.new((lo[i],lo[(i+1)%4],hi[(i+1)%4],hi[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,m,d)
slab('book red',[(-12.22,28.94),(-14.10,29.25),(-14.60,26.5),(-12.70,26.2)],DY,-4.12,'redcan',2.4); slab('book',[(-11.25,25.70),(-13.76,26.23),(-14.05,24.6),(-11.6,23.96)],DY,-3.92,'snack',2.4)
slab('books stack a',[(-14.9,18.05),(-14.93,21.83),(-17.15,21.83),(-17.15,18.05)],DY,-3.78,'snack',1.9); slab('books stack b',[(-14.85,18.2),(-14.88,21.45),(-17.1,21.45),(-17.1,18.2)],-3.78,-3.06,'snack',1.9); slab('books stack c',[(-14.44,18.42),(-14.45,20.85),(-16.99,21.06),(-16.8,18.44)],-3.06,-2.35,'dark',2.1)
for i,(z0,z1,h,m_) in enumerate(((16.94,17.82,2.35,'redcan'),(16.38,16.88,2.2,'redcan'),(15.68,16.3,2.25,'metal_blue'),(15.16,15.62,2.05,'green'),(14.5,15.1,2.3,'snack'))): box('books upright%d'%i,X0+.12,-14.92-.05*i,DY,DY+h,z0,z1,m_,.05,1.7)
for i,(x,z,y) in enumerate(((-15.18,24.70,DY),(-16.11,23.62,DY),(-16.20,25.98,DY),(-15.83,24.72,-3.13))): lathe('desk roll%d'%i,[(.2,0),(.60,.02),(.64,.08),(.64,1.32),(.60,1.40),(.2,1.40),(.2,.7)],(x,y,z),'paper_white',30,2.0)
lathe('desk cup',[(0,.04),(.455,.04),(.47,0),(.49,.02),(.60,1.50),(.64,1.55),(.64,1.62),(.59,1.62),(.475,.14),(0,.12)],(-16.2,DY,22.42),'cup',32,2.0)
def desk_towel():                                                   # dark blue towelling: hangs over the edge, folds across the top
    S,T=46,34; V=[]; q=lambda t: (1-t)**2*np.array([-14.29,20.89])+2*t*(1-t)*np.array([-15.9,22.55])+t*t*np.array([-14.16,24.11])
    for i in range(S):
        s_=i/(S-1)
        for k in range(T):
            t=k/(T-1); e=np.array([-10.9,21.1+3.2*t]); hz=20.95+1.6*t+.25*math.sin(t*7)
            if s_<.30: w=s_/.30; x=-10.80-.03*math.sin(t*11); y=DY+.14-(1-w)*(3.0-.9*t); z=hz*(1-w)+e[1]*w; x+=.10*math.sin(t*13+w*3)*(1-w)
            else:
                w=(s_-.30)/.70; p=e*(1-w)+q(t)*w; x,z=p; u=(t-.5); ridge=.42*math.exp(-((u-.10+.30*w)/.13)**2)*math.sin(min(1,w*1.6+.15)*math.pi*.62)+.26*math.exp(-((u+.28-.12*w)/.10)**2)*(.3+w*.7); y=DY+.10+ridge+.05*math.sin(w*9+t*5)
                if w<.1: y+=.03
            V.append((x,y,z))
    me=bpy.data.meshes.new('towel desk'); me.from_pydata([b(*v) for v in V],[],[(i*T+k,i*T+k+1,(i+1)*T+k+1,(i+1)*T+k) for i in range(S-1) for k in range(T-1)]); return obj('towel desk',me,'blanket',2.4,True)
desk_towel()
# ---------------------------------------------------------------- lamps
for i,x in enumerate((4.35,24.15,43.95,63.75)):                      # louvred panels 62 x 160 cm in a dark frame (outer pair of edges measured: 60.1-67.3, 29.0-46.6)
    for n,a in (('l',(x-3.62,x-3.42,28.7,46.9)),('r',(x+3.42,x+3.62,28.7,46.9)),('n',(x-3.42,x+3.42,28.7,28.95)),('f',(x-3.42,x+3.42,46.65,46.9))): box('lamp%d frame %s'%(i,n),a[0],a[1],CE-.62,CE,a[2],a[3],'dark',.03,.3)
    quad('lamp%d light'%i,[(x-3.42,CE-.45,28.95),(x+3.42,CE-.45,28.95),(x+3.42,CE-.45,46.65),(x-3.42,CE-.45,46.65)],'lamp',.7)
for i,(x,z,wx,wz) in enumerate(((9.35,53.8,1.3,2.0),(33.3,10.3,1.45,1.75),(53.2,9.4,1.45,1.75),(9.4,10.0,1.45,1.75))):   # air vents (the last one invented, by the pattern of the others)
    for n,a in (('l',(x-wx,x-wx+.35,z-wz,z+wz)),('r',(x+wx-.35,x+wx,z-wz,z+wz)),('n',(x-wx+.35,x+wx-.35,z-wz,z-wz+.35)),('f',(x-wx+.35,x+wx-.35,z+wz-.35,z+wz))): box('ceiling vent%d %s'%(i,n),a[0],a[1],CE-.16,CE,a[2],a[3],'ceiling',.03,1.)
    quad('ceiling vent%d dark'%i,[(x-wx+.3,CE-.02,z-wz+.3),(x+wx-.3,CE-.02,z-wz+.3),(x+wx-.3,CE-.02,z+wz-.3),(x-wx+.3,CE-.02,z+wz-.3)],'dark',.4)
    for k in range(9): c=z-wz+.35+(2*wz-.7)*(k+.5)/9; box('ceiling vent%d slat%d'%(i,k),x-wx+.35,x+wx-.35,CE-.14,CE-.06,c-.07,c+.05,'metal',0,.6)
for i,(x,z) in enumerate(((34.8,39.3),(13.8,39.3))): lathe('ceiling detector%d'%i,[(0,-.62),(.55,-.6),(.72,-.5),(.78,-.36),(1.02,-.30),(1.08,-.18),(1.08,0)],(x,CE,z),'ceiling',28,1.)
lathe('ceiling post plate',[(.5,-.28),(.62,-.22),(1.05,-.10),(1.10,0)],(2.3,CE,44.05),'metal_blue',26,1.); box('conduit box',X1-.55,X1,10.9,12.0,32.2,33.3,'ceiling',.05,1.); tube('conduit',[(X1-.18,11.45,1.0),(X1-.18,11.45,32.2)],.12,'ceiling',8,.5)
# ---------------------------------------------------------------- round table, stools, drain
T=(37.89,43.82); TY=-7.80
lathe('table',[(0,TY-.56),(7.3,TY-.56),(7.42,TY-.5),(7.42,TY-.16),(7.5,TY-.13),(7.5,TY-.03),(7.46,TY),(0,TY)],(T[0],0,T[1]),'metal_blue',96,1.5)
box('table leg',T[0]-.56,T[0]+.56,FL+.15,TY-.5,T[1]-.56,T[1]+.56,'metal_blue',.05,.9); box('table foot',T[0]-2.4,T[0]+2.4,FL,FL+.16,T[1]-2.45,T[1]+2.45,'metal_blue',.03,.9)
for i,(x,z) in enumerate(((30.14,36.13),(30.2,51.63),(45.99,51.59),(45.99,36.1))):
    Y=-11.3; lathe('stool%d'%i,[(0,Y-.5),(1.88,Y-.5),(1.95,Y-.44),(1.95,Y-.13),(2.0,Y-.1),(2.0,Y-.03),(1.97,Y),(0,Y)],(x,0,z),'metal_blue',56,1.4); box('stool leg%d'%i,x-.39,x+.39,FL+.12,Y-.45,z-.39,z+.39,'metal_blue',.04,.7); box('stool foot%d'%i,x-1.05,x+1.05,FL,FL+.13,z-1.05,z+1.05,'metal_blue',.03,.7)
    for u,v_ in ((-.75,-.75),(.75,-.75),(.75,.75),(-.75,.75)): lathe('stool bolt%d%d%d'%(i,u>0,v_>0),[(.13,FL+.12),(.13,FL+.22),(0,FL+.24)],(x+u,0,z+v_),'metal_blue',6,.3)
for u,v_ in ((-2.,-2.05),(2.,-2.05),(2.,2.05),(-2.,2.05)): lathe('table bolt%d%d'%(u>0,v_>0),[(.17,FL+.15),(.17,FL+.28),(0,FL+.3)],(T[0]+u,0,T[1]+v_),'metal_blue',6,.4)
lathe('table cup',[(0,.04),(.455,.04),(.47,0),(.49,.02),(.585,1.38),(.60,1.40),(.62,1.43),(.62,1.49),(.60,1.51),(.57,1.49),(.475,.14),(0,.12)],(34.25,TY,47.42),'cup',40,2.4)
slab('table book',[(36.4,43.97),(38.1,46.),(35.4,48.42),(33.7,46.36)],TY,TY+.3,'magazine',1.8); slab('table paper',[(35.1,47.6),(38.5,47.05),(38.65,49.3),(35.25,49.65)],TY,TY+.05,'papers',1.4); slab('crossword',[(38.05,39.1),(41.4,43.3),(44.6,40.75),(41.25,36.55)],TY,TY+.06,'papers',1.5)
lathe('drain',[(0,FL+.03),(.95,FL+.03),(1.,FL)],(18.5,0,40.6),'dark',24,.8)
# ---------------------------------------------------------------- bunks 10, 11, 12
def sheet(N,x0,x1,z0,z1,y,edge,drop,seed,d):          # blanket: flat on the mattress, hanging a hand over the near side, ragged lower edge
    nx,nz=26,34; bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=nx,y_segments=nz,size=.5); L=x1-x0+drop
    for v in bm.verts:
        s,t=(v.co.x+.5)*L,v.co.y+.5; Z=z0+t*(z1-z0); dr=drop*(.82+.18*math.sin(Z*1.1+seed)+.1*math.sin(Z*2.7+seed*3)); s=s*(x1-x0+dr)/L; w=(1. if seed==0 and drop>1.5 else .38)*(.10*math.sin(Z*1.3+seed+s*.4)+.05*math.sin(Z*2.4+s*.9+seed*2)+.07*math.sin(s*1.5-Z*.5))
        if s>dr: v.co=b(x0+s-dr,y+.12+w,Z+.35*math.sin(s*.8+seed)*(t<.05))
        else: q=dr-s; v.co=b(x0-.28-.1*min(q,1)-.12*math.sin(Z*2.3+seed)*min(1,q*.6),y+.06-q+w*max(0,1-q),Z+.25*math.sin(q*1.5+seed)*(t<.05))
    bm.normal_update()
    if sum(f.normal.z*f.calc_area() for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    me=bpy.data.meshes.new(N); bm.to_mesh(me); return obj(N,me,'blanket',d,True)
def panel(N,tl,tr,bl,br,z0,z1,m,d,seed,wave=.07,n=2.2,over=0.):   # one hanging layer of a towel: four corners in the plane of the bunk end, soft vertical folds, thick hem
    nx,ny=30,44; bm=bmesh.new(); G=[]
    for j in range(ny+1):
        t=j/ny; R=[]
        for i in range(nx+1):
            s=i/nx; x=(tl[0]*(1-s)+tr[0]*s)*(1-t)+(bl[0]*(1-s)+br[0]*s)*t; y=(tl[1]*(1-s)+tr[1]*s)*(1-t)+(bl[1]*(1-s)+br[1]*s)*t; k=min(1,t*2.2); f=wave*math.sin(s*n*2*math.pi+seed+.6*t)*k+.4*wave*math.sin(s*n*4.3+seed*2-1.2*t)*k; hem=.035*(max(0,1-abs(t-.985)/.03)+max(0,1-min(s,1-s)/.03)*.6); zz=z0*(1-t)+z1*t
            if over and t<.05: q=1-t/.05; y=tl[1]+.10*math.sin(q*math.pi/2); zz=z0-over*q*q
            R.append(bm.verts.new(b(x+.02*math.sin(t*9+seed),y,zz+f+hem)))
        G.append(R)
    K=[[bm.verts.new(v.co+Vector((0,.11,0))) for v in R] for R in G]      # .11 towards the wall
    for j in range(ny):
        for i in range(nx): bm.faces.new((G[j][i],G[j+1][i],G[j+1][i+1],G[j][i+1])); bm.faces.new((K[j][i],K[j][i+1],K[j+1][i+1],K[j+1][i]))
    rim=[(0,i) for i in range(nx)]+[(j,nx) for j in range(ny)]+[(ny,i) for i in range(nx,0,-1)]+[(j,0) for j in range(ny,0,-1)]
    for (j,i),(j2,i2) in zip(rim,rim[1:]+rim[:1]): bm.faces.new((G[j][i],G[j2][i2],K[j2][i2],K[j][i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(N); bm.to_mesh(me); return obj(N,me,m,d,True)
def bag(N,x,y0,y1,z,r,d,seed,hx,px):                  # net bag: full below, gathered at the top
    pr=[(.05,1.),(.16,.95),(.34,.85),(.58,.72),(.82,.55),(.97,.38),(1.,.24),(.9,.11),(.62,.03),(.3,0),(0,-.005)]; o=lathe(N,[(max(.02,p*r),y0+(y1-y0)*h) for p,h in pr][::-1],(x,0,z),'net',36,d)
    for v in o.data.vertices: X,Y,Z=v.co; h=min(1,max(0,(y1-Z)/(y1-y0)*1.6)); k=1+(.07*math.sin(Z*2.3+seed)+.06*math.sin((X+Y)*3+seed)+.05*math.sin(X*5-Z*3+seed*2))*h; v.co.x=x+(X-x)*k+(hx-x)*(1-h)*.35; v.co.y=-z+(Y+z)*k*.82
    tx=x+(hx-x)*.35; tube(N+' cord',[(tx,y1-.15,z),(hx,2.3,24.85),(hx,2.34,24.2)],.045,'linen',6,.5); tube(N+' cord b',[(tx,y1-.1,z),(px,-.35,24.75),(px,-.1,24.3)],.045,'linen',6,.5); return o
def bunk(k,x0,x1,d):
    P=.75; z0=ZW+.12; L=[24.67,24.59,24.47][k]; N='b%d '%k; hero=k==0
    for i,(x,z) in enumerate([(x0,z0),(x1-P,z0),(x0,L-P),(x1-P,L-P)]): box(N+'post%d'%i,x,x+P,FL,2.18 if i<2 else 2.2,z,z+P,'steel_warm' if hero and i==0 else 'metal_blue',.05,d*(1.2 if i in(0,2) else 1.))
    for i,(x,z) in enumerate([(x0,z0),(x1-P,z0),(x0,L-P),(x1-P,L-P)]): box(N+'cap%d'%i,x+.2,x+.55,2.16,2.36,z+.2,z+.55,'metal_blue',.04,.6*d)
    for lvl,(yt,yb) in enumerate(((.46,.02),(-10.78,-11.28))):
        box(N+'side%d a'%lvl,x0+.06,x0+.34,yb,yt,z0+P,L-P,'steel_warm' if hero and lvl==0 else 'metal_blue',.04,d); box(N+'side%d b'%lvl,x1-.34,x1-.06,yb,yt,z0+P,L-P,'metal_blue',.04,.8*d); box(N+'wall end%d'%lvl,x0+P,x1-P,yb,yt,z0+.1,z0+.34,'metal_blue',.04,.5*d); box(N+'plate%d'%lvl,x0+.3,x1-.3,yb+.1,yb+.2,z0+.3,L-.3,'steel',0,.4*d)
    box(N+'front top',x0-.04,x1+.04,1.33,2.25,L-.80,L+.05,'metal_blue',.06,1.5*d)
    for n_,a,c,q in (('front b',.10,.47,.3),('front mid',-8.07,-7.2,.42),('front low',-11.22,-10.82,.3)): box(N+n_,x0+P-.02,x1-P+.02,a,c,L-.16-q,L-.16,'metal_blue',.04,1.1*d)
    box(N+'head rail',x0+P,x1-P,-8.0,-7.6,z0+.1,z0+.42,'metal_blue',.04,d)
    bend=[(x0+.22,1.98-1.1*(1-math.sin(a)),z0+1.0+1.1*(1-math.cos(a))) for a in np.linspace(0,math.pi/2,9)]; tube(N+'rail',[(x0+.22,.3,z0+1.)]+bend+[(x0+.22,1.98,z) for z in np.linspace(z0+3.,12.6,7)]+[(x0+.22,1.98-1.1*(1-math.cos(a)),12.6+1.1*math.sin(a)*1.3) for a in np.linspace(.17,math.pi/2,8)]+[(x0+.22,.3,14.05)],.17,'steel_warm' if hero else 'metal_blue',16,d)
    # ladder: two angle irons with thin round rungs, hung outside the rails
    for q,(z,sg) in enumerate(((17.95,1),(21.4,-1))):
        box(N+'ladder %d a'%q,x0-.58,x0-.50,-11.2,-.75,z,z+.6,'metal_blue',.02,1.1*d); zz=z if sg>0 else z+.52; box(N+'ladder %d b'%q,x0-.58,x0+.02,-11.25,.02,zz,zz+.08,'metal_blue',.02,1.1*d); poly(N+'ladder %d c'%q,[(x0-.58,-.76,z+.6*(q==1)),(x0-.58,-.76,z+.6*(q==0)),(x0-.02,.42,z+.3+.3*(1 if q==0 else -1)),(x0-.02,.42,z+.6*(q==1))],.07,0,'metal_blue',.01,.9*d)
    for i,y in enumerate((-.68,-3.72,-6.6,-9.55)): tube(N+'rung%d'%i,[(x0-.33,y,18.),(x0-.33,y,21.95)],.115,'metal_blue',10,1.*d)
    # bolt heads
    for i,(y) in enumerate((.28,-7.65,-11.05)):
        for x in (x0+.36,x1-.38):
            bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=.2,radius2=.17,depth=.13,matrix=Matrix.Translation(b(x,y,L+.05))@Matrix.Rotation(math.pi/2,4,'X')); me=bpy.data.meshes.new(N+'bolt%d%d'%(i,x>x0+3)); bm.to_mesh(me); obj(N+'bolt%d%d'%(i,x>x0+3),me,'metal_blue',.6*d)
    soft(N+'mattress top',x0+.42,x1-.42,-.1,1.2,z0+.5,L-.6,'mattress',d*.9,seed=k); soft(N+'mattress low',x0+.42,x1-.42,-10.4,-9.3,z0+.5,L-.6,'mattress',d*.6,seed=k+3)
    pillow(N+'pillow a',(x0+4.6,1.62,3.5),(7.4,4.4),.12,'linen',1.2*d,.7,0,1+k); pillow(N+'pillow b',(x0+5.9,2.4,3.4),(7.2,4.4),-.1,'linen',1.2*d,.66,.1,3+k); pillow(N+'pillow low',(x0+6.6,-8.75,4.4),(7.4,4.7),-.35,'linen_stripe',1.2*d,.68,.1,5+k)
    sheet(N+'blanket',x0+.1,x1-.2,6.9 if hero else 5.6,L-.85,1.25 if hero else 1.45,0,1.9 if hero else 1.25,k*1.7,1.4*d); sheet(N+'blanket low',x0+.2,x1-.2,8.6,L-.7,-9.2,0,1.1,k*2.3+1,1.*d)
bunk(0,4.86,18.18,1.25); bunk(1,28.13,41.45,1.1); bunk(2,51.32,64.63,.85)
# towels: folded over the front beam, two layers in front and the longer half behind; corners read off the true-scale views
for n_,a in (('towel 10 a',((8.0,2.3),(12.35,2.3),(7.95,-3.32),(12.2,-3.36),24.86,24.92,'towel_grey',1.9,1.,.07,2.2,.55)),('towel 10 b',((12.2,2.3),(15.78,2.3),(11.75,-3.4),(15.3,-3.6),24.97,25.02,'towel_grey',1.9,2.,.08,1.7,.6)),('towel 10 c',((7.4,1.3),(12.3,1.3),(6.95,-6.5),(12.2,-6.72),23.75,23.85,'towel_grey',1.2,3.,.06,2.,0)),('towel 10 d',((12.1,1.3),(15.9,1.3),(11.9,-6.4),(15.6,-6.5),23.68,23.76,'towel_grey',1.2,4.,.06,2.,0)),
    ('towel 11 a',((33.05,2.33),(36.5,2.33),(33.3,-3.3),(36.35,-3.42),24.9,24.96,'towel_grey',1.9,5.,.05,1.6,.6)),('towel 11 b',((36.2,2.33),(38.42,2.33),(36.1,-3.0),(38.2,-3.03),24.8,24.84,'towel_grey',1.9,6.,.05,1.2,.5)),('towel 11 c',((33.2,1.3),(36.7,1.3),(33.2,-6.35),(36.7,-6.92),23.7,23.78,'towel_grey',1.4,7.,.05,1.6,0)),('towel 11 d',((36.5,1.3),(38.9,1.3),(36.5,-6.4),(38.75,-6.45),23.62,23.7,'towel_grey',1.4,8.,.05,1.2,0)),
    ('towel 12 a',((57.45,2.33),(58.95,2.33),(57.6,-2.66),(58.98,-2.76),24.86,24.92,'towel_grey',1.6,1.5,.13,2.,.6)),('towel 12 b',((58.85,2.33),(61.05,2.33),(59.0,-3.02),(61.1,-3.05),24.8,24.86,'towel_grey',1.6,2.5,.13,2.2,.5)),('towel 12 c',((57.6,1.3),(59.95,1.3),(57.95,-6.45),(59.95,-6.3),23.55,23.62,'towel_grey',1.1,3.5,.12,2.,0)),('towel 12 d',((59.8,1.3),(61.6,1.3),(59.9,-5.75),(61.5,-5.85),23.48,23.56,'towel_grey',1.1,4.5,.12,1.6,0))): panel(n_,*a)
# net bags with their cords: over the beam and round the bolt
for n_,x,y0,y1,z,r,d,seed,hx,px in (('bag 10a',7.1,-12.4,-2.95,25.75,1.95,1.6,1.,5.9,4.95),('bag 10b',17.3,-7.45,-1.3,25.8,1.6,1.7,2.,17.3,18.2),('bag 11a',29.35,-5.65,-.95,25.65,1.35,1.7,3.,28.75,28.1),('bag 11b',38.65,-7.05,-1.25,25.9,1.65,1.7,4.,40.4,41.45),('bag 12',62.95,-10.5,-2.7,25.95,1.5,1.4,5.,63.4,64.65)): bag(n_,x,y0,y1,z,r,d,seed,hx,px)
pillow('folded towel',(9.6,1.75,22.4),(8.6,2.6),0,'linen',1.,.35,0,9)
def clog(n,x,z,rot,d,L=3.35,W=1.36):   # sole, toe cap with holes left to the picture, open heel with strap; toe points to -z
    bm=bmesh.new(); nu,nv=26,18; half=lambda t: (.40+.60*math.sin(min(1,t*1.55)*math.pi/2))*(1-.42*max(0,(t-.78)/.22)**2.2)*(1-.16*math.exp(-((t-.42)/.16)**2)); R=[]
    def row(t,f): return [bm.verts.new(f(t,2*j/nv-1)) for j in range(nv+1)]
    top=lambda t: .42+.62*math.sin(min(1,max(0,(t-.36)/.58))*math.pi)**.55*(t>.36)      # t: heel 0, toe 1
    def outer(t,u): w=W/2*half(t); a_=u*math.pi*.5; h=top(t)+.18*(t<=.36); return Vector((w*math.sin(a_),(t-.5)*L,h*max(0,math.cos(a_))**.55 if t>.36 else (.50 if abs(u)>.72 else .22)*(1 if abs(u)<1 else 0)))
    for i in range(nu+1): R.append(row(i/nu,outer))
    for p_,q_ in zip(R,R[1:]):
        for j in range(nv): bm.faces.new((p_[j],p_[j+1],q_[j+1],q_[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); M=Matrix.Translation(b(x,FL+.02,z))@Matrix.Rotation(rot,4,'Z'); bmesh.ops.transform(bm,matrix=M,verts=bm.verts); me=bpy.data.meshes.new(n); bm.to_mesh(me); return obj(n,me,'paper_white',d,True)
for n_,x,z,r_,d_ in (('clog 11a',38.15,23.05,-.17,1.7),('clog 11b',40.4,23.1,-.10,1.7),('clog 12a',54.75,23.0,-.2,1.3),('clog 12b',56.45,23.05,-.35,1.3),('clog 10a',7.45,24.3,-.75,1.6),('clog 10b',10.45,24.2,-.45,1.6)): clog(n_,x,z,r_,d_)
box('storage box',29.4,37.,FL,-12.2,11.5,18.5,'dark',.12,.6); box('storage box 10',6.,13.,FL,-12.4,12.,19.,'dark',.12,.5); box('storage box 12',53.,60.,FL,-12.2,12.,19.,'dark',.12,.3)
# ---------------------------------------------------------------- around the first bunk: shelf, bin, tray, papers (first measurements, old axes)
OLD=True; ZW_=ZW; ZW=1.4; shelf('shelf1 ',8.5,16.2,-3.2,3.42,1.4); shelf('shelf2 ',7.6,15.8,6.6,3.5,.9)
bin_('green bin',(9.9,-3.18,2.35),(2.2,1.7),1.15,'green',1.6); lathe('tin a',[(0,0),(.5,0),(.5,1.75),(.46,1.8),(0,1.8)],(9.75,-3.08,2.3),'redcan',24,1.4); lathe('tin b',[(0,0),(.36,0),(.36,1.6),(0,1.62)],(10.6,-3.08,2.2),'redcan',20,1.2); box('snack a',12.2,13.3,-3.18,-2.95,2.2,2.9,'snack',.05,1.2,.4); box('snack b',13.5,14.2,-3.18,-2.9,2.3,2.8,'snack',.05,1.2,-.2)
towel('towel',8.75,-4.2,3.0,1.7,4.4,'towel',1.4,.4); towel('towel up',11.8,6.1,3.4,2.6,3.0,'towel',.8,2.)
OLD=False
def bottle(n,x,y,z,k,d):
    q=lambda P: [(r*k,h*k) for r,h in P]; lathe(n,q([(0,0),(.36,0),(.42,.1),(.42,.55),(.385,.75),(.40,.95),(.42,1.15),(.42,1.65),(.39,1.9),(.25,2.35),(.15,2.6),(.145,2.75)]),(x,y,z),'bottle',32,d); lathe(n+' label',q([(.425,1.0),(.432,1.02),(.432,1.62),(.425,1.64)]),(x,y,z),'label',32,d); lathe(n+' cap',q([(0,2.98),(.17,2.98),(.175,2.72),(0,2.72)]),(x,y,z),'paper_white',20,d*.8)
CUPP=[(0,.04),(.455,.04),(.47,0),(.49,.02),(.585,1.38),(.60,1.40),(.62,1.43),(.62,1.49),(.60,1.51),(.57,1.49),(.475,.14),(0,.12)]
for i,x0 in enumerate((18.25,41.52)):   # ledge from bunk to bunk, with a folded front lip
    g=1.3-.5*i; pl=[(x0,ZW_),(x0+9.8,ZW_),(x0+9.8,4.75),(x0+.9,4.75),(x0,3.95)]; poly('ledge%d top'%i,[(x,-8.1,z) for x,z in pl],-.12,1,'metal_blue',.02,1.2*g); poly('ledge%d under'%i,[(x+(.06 if x<x0+5 else -.06),-8.2,z-(.06 if z>1 else 0)) for x,z in pl],-.62,1,'metal_blue',.02,.8*g)
    lathe('ledge%d cup'%i,CUPP,(x0+1.32,-8.1,4.15),'cup',36,1.9*g); lathe('ledge%d roll'%i,[(.2,.02),(.55,0),(.58,.05),(.58,1.25),(.55,1.3),(.2,1.28),(.19,.02)],(x0+2.55,-8.1,1.55),'paper_white',28,1.2*g); bottle('ledge%d bottle'%i,x0+4.42,-8.1,1.95,1.25,1.5*g)
    slab('ledge%d book'%i,[(x0+5.9,.95),(x0+8.7,1.1),(x0+8.6,2.75),(x0+5.8,2.6)],-8.1,-7.72,'papers',1.3*g); slab('ledge%d book b'%i,[(x0+5.6,1.0),(x0+8.2,.95),(x0+8.25,2.3),(x0+5.65,2.4)],-7.72,-7.2,'papers',1.3*g)
OLD=True; ZW=1.4
zw=ZW+.035
for n_,x0,x1,y0,y1 in [('photo a',5.5,8.05,4.05,7.0),('photo b',6.05,8.0,2.45,3.72),('drawing a',5.45,7.75,-3.3,-.85),('drawing b',6.5,8.35,-4.9,-1.7),('letter',5.4,7.3,-6.5,-4.1),('photo c',5.4,7.4,-8.0,-6.6),('note',7.5,7.95,-7.3,-6.2)]: quad(n_,[(x0,y1,zw+.0),(x1,y1,zw+.02),(x1,y0,zw+.06),(x0,y0,zw+.04)],'papers',3.2)

OLD=False; ZW=ZW_
for N,x in (('shelf3 ',31.6),('shelf4 ',55.4)): shelf(N,x,x+7.6,-2.9,ZW+2.,.5); shelf(N+'up ',x-1,x+7.2,6.9,ZW+2.1,.4)
panel('blue shirt',(59.5,-8.0),(61.2,-8.1),(58.75,-9.1),(60.45,-11.6),24.66,24.78,'blueshirt',1.,3.,.08,1.4,0)
# ---------------------------------------------------------------- one mesh, one texture sheet
flipped=0
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=bm.faces); bm.normal_update()
    if all(e.is_manifold for e in bm.edges): bad=bm.calc_volume(signed=True)<0
    elif o.name.startswith(('wall','floor','ceiling','poster','notes','photo','drawing','letter','note','frame','obs','door glass','lamp')): c=Vector((25,-30,0)) if not o.name.startswith('frame') else Vector((o.data.vertices[0].co.x*0+{'0':0.,'1':22.93,'2':46.15}[o.name[5]],-30,0)); bad=sum(f.normal.dot((c-f.calc_center_median()).normalized())*f.calc_area() for f in bm.faces)<0
    else: bad=False
    if bad: bmesh.ops.reverse_faces(bm,faces=bm.faces); flipped+=1
    bm.to_mesh(o.data); bm.free(); o.data.set_sharp_from_angle(angle=math.radians(38))
print('turned the right way out',flipped)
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
