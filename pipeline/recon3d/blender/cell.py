# Builds the whole cell in Blender, at the positions measured in the recordings.
#   python3 cell.py folder        (folder holds true.npz and gets cell.npz, cell.blend)
# Axes: x right along the window wall, y up, z from the glass into the room; 1 unit is about 9 cm. Measured unless marked "invented".
import sys,os; OUT=sys.argv[1]; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'kit.py')).read())
FL,CE,X0,X1,ZB=-16.39,15.1,-17.27,67.83,64.21; WX=[0.,23.4,46.8]; HX,HY=4.75,5.45; WC=.05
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
box('sink back',-9.2,-5.2,-9.,-4.9,ZB-1.2,ZB,'metal',.1,1.); lathe('sink bowl',[(0,-7.6),(1.1,-7.5),(1.75,-6.6),(1.85,-5.9),(1.95,-5.8),(1.9,-5.7),(1.7,-5.9),(1.2,-6.9),(0,-7.1)],(-7.2,0,ZB-2.9),'metal',28,1.); box('sink body',-9.,-5.4,FL,-8.4,ZB-2.6,ZB,'metal',.2,.8); lathe('toilet',[(1.1,FL),(1.2,-14.),(1.75,-12.2),(1.85,-11.4),(1.9,-11.2),(1.35,-11.2),(1.2,-12.),(0,-12.8)],(-7.2,0,ZB-4.6),'metal',28,1.)
# partition: post from floor to ceiling, holed panel, small ledge
box('post',1.85,2.75,FL,CE,43.6,44.5,'metal_blue',.05,1.1); box('post foot',1.5,3.1,FL,FL+.15,43.2,44.9,'metal_blue',.03,.8); box('panel',2.18,2.42,-12.1,2.8,44.5,ZB-1.4,'steel',.03,1.1); poly('panel arm',[(2.3,3.7,ZB-1.5),(2.3,3.7,ZB-.3),(2.3,-1.,ZB-.3),(2.3,-1.,ZB-1.5)],.25,0,'metal_blue',.03,.5); box('ledge',.9,2.2,-5.5,-5.3,49.,54.,'steel',.03,.8)
tube('rope',[(2.3-13.3*t,11.3-1.9*4*t*(1-t)-.6*t,44.-1.5*t) for t in np.linspace(0,1,16)],.09,'linen',6,.4)
def curtain():
    bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=70,y_segments=24,size=.5)
    for v in bm.verts: s,t=v.co.x+.5,.5-v.co.y; x=-17.0+s*(5.2+1.6*(1-t)); v.co=b(x,11.-t*27.,42.6-.4*s+math.sin(s*34)*.55*(.55+.45*t)+.2*math.sin(s*11+t*3))
    me=bpy.data.meshes.new('curtain'); bm.to_mesh(me); return obj('curtain',me,'linen',.8,True)
curtain()
# desk along the left wall, with books, a blue cloth and paper rolls
box('desk top',X0+.1,-10.6,-4.6,-4.2,13.5,33.4,'metal',.05,1.1); box('desk side',-10.95,-10.65,FL,-4.6,14.,33.,'metal_blue',.04,.5); box('desk end',X0+.1,-10.7,FL,-4.6,33.,33.3,'metal_blue',.04,.7); box('desk front',X0+.1,-10.7,FL,-4.6,13.6,13.9,'metal_blue',.04,.4)
box('book red',-15.4,-11.8,-4.2,-3.8,28.6,31.6,'redcan',.04,1.,.25); box('book',-15.,-11.4,-4.2,-3.35,24.6,28.,'snack',.04,1.2,.1); box('book b',-14.8,-11.6,-3.35,-3.2,24.8,27.6,'papers',.02,1.,.16)
for i,(x,z,h) in enumerate(((-16.3,27.6,1.5),(-16.2,25.4,1.4),(-16.3,23.2,1.8))): lathe('desk roll%d'%i,[(.2,-4.2),(.85,-4.15),(.88,-4.2+h*.9),(.8,-4.2+h),(.2,-4.2+h*.95)],(x,0,z),'paper_white',22,.8)
# ---------------------------------------------------------------- lamps
for i,x in enumerate((2.8,22.6,42.4,62.2)): box('lamp%d'%i,x-1.9,x+1.9,CE-.6,CE,28.8,47.5,'steel',.04,.3); quad('lamp%d light'%i,[(x-1.6,CE-.64,29.1),(x+1.6,CE-.64,29.1),(x+1.6,CE-.64,47.2),(x-1.6,CE-.64,47.2)],'lamp',.5)
# ---------------------------------------------------------------- round table, stools, drain
T=(37.3,43.4); lathe('table',[(0,-8.15),(6.6,-8.15),(6.85,-8.),(6.9,-7.75),(6.8,-7.55),(6.6,-7.5),(0,-7.5)],(T[0],0,T[1]),'metal_blue',64,1.); lathe('table leg',[(.8,FL+.15),(.75,-8.15)],(T[0],0,T[1]),'metal_blue',20,.7); box('table foot',T[0]-1.9,T[0]+1.9,FL,FL+.2,T[1]-1.9,T[1]+1.9,'metal_blue',.04,.7)
for i,(x,z) in enumerate(((29.6,36.3),(30.1,51.6),(46.2,51.9),(45.4,35.4))): lathe('stool%d'%i,[(0,-11.25),(1.75,-11.25),(1.85,-11.1),(1.8,-10.85),(1.6,-10.8),(0,-10.8)],(x,0,z),'metal_blue',36,.9); lathe('stool leg%d'%i,[(.38,FL+.1),(.38,-11.25)],(x,0,z),'metal_blue',14,.4); box('stool foot%d'%i,x-1,x+1,FL,FL+.14,z-1,z+1,'metal_blue',.03,.4)
lathe('table cup',[(0,.03),(.5,.03),(.52,0),(.68,1.7),(.74,1.72),(.74,1.78),(.66,1.77),(.5,.12),(0,.1)],(35.2,-7.5,47.7),'cup',28,1.2); box('table book',35.6,38.2,-7.5,-7.2,43.8,47.,'magazine',.04,1.,.12); quad('crossword',[(33.6,-7.46,38.4),(36.6,-7.46,38.8),(36.4,-7.46,42.),(33.4,-7.46,41.6)],'papers',1.4)
lathe('drain',[(0,FL+.03),(.95,FL+.03),(1.,FL)],(18.5,0,40.6),'dark',24,.8)
# ---------------------------------------------------------------- bunks 10, 11, 12
def sheet(N,x0,x1,z0,z1,y,edge,drop,seed,d):          # blanket: flat on the mattress, hanging a hand over the near side, ragged lower edge
    nx,nz=26,34; bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=nx,y_segments=nz,size=.5); L=x1-x0+drop
    for v in bm.verts:
        s,t=(v.co.x+.5)*L,v.co.y+.5; Z=z0+t*(z1-z0); dr=drop*(.82+.18*math.sin(Z*1.1+seed)+.1*math.sin(Z*2.7+seed*3)); s=s*(x1-x0+dr)/L; w=.13*math.sin(Z*1.7+seed+s*.5)+.09*math.sin(Z*3.1+s*1.1+seed*2)+.08*math.sin(s*1.9-Z*.6)
        if s>dr: v.co=b(x0+s-dr,y+.12+w,Z+.35*math.sin(s*.8+seed)*(t<.05))
        else: q=dr-s; v.co=b(x0-.28-.1*min(q,1)-.12*math.sin(Z*2.3+seed)*min(1,q*.6),y+.06-q+w*max(0,1-q),Z+.25*math.sin(q*1.5+seed)*(t<.05))
    me=bpy.data.meshes.new(N); bm.to_mesh(me); return obj(N,me,'blanket',d,True)
def hang(N,x0,x1,ytop,ylow,z,m,d,seed):               # towel over the front bar
    bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=16,y_segments=26,size=.5)
    for v in bm.verts:
        s,t=v.co.x+.5,.5-v.co.y; q=t*(ytop-ylow+2.2)-1.5; x=x0+(x1-x0)*s*(1-.04*t)+.1*math.sin(q+seed); f=.13*math.sin(s*7+seed+q*.25)*min(1,max(0,q)*.4)
        v.co=b(x,ytop-max(0,q-.6)+.12*math.sin(s*3.1),z+.12+f+min(.0,q)) if q>-.0 else b(x,ytop+.05-.25*(-q)*(q<-.7),z+.1+q*.8)
    me=bpy.data.meshes.new(N); bm.to_mesh(me); return obj(N,me,m,d,True)
def bag(N,x,y0,y1,z,r,d,seed):                        # net bag: full below, gathered at the top
    pr=[(.12,1.),(.28,.9),(.55,.75),(.82,.55),(1.,.33),(.95,.15),(.6,.03),(0,0)]; o=lathe(N,[(max(.02,p*r),y0+(y1-y0)*h) for p,h in pr][::-1],(x,0,z),'net',20,d)
    for v in o.data.vertices: X,Y,Z=v.co; k=1+.10*math.sin(Z*2.3+seed)+.08*math.sin((X+Y)*3+seed); v.co.x=x+(X-x)*k; v.co.y=-z+(Y+z)*k*.8
    tube(N+' cord',[(x,y1-.2,z),(x+.1,1.6,z-.1)],.05,'linen',6,.2); return o
def bunk(k,x0,x1,d):
    P=.66; z0=ZW+.12; L=24.75; N='b%d '%k; hero=k==0
    for i,(x,z) in enumerate([(x0,z0),(x1-P,z0),(x0,L-P),(x1-P,L-P)]): box(N+'post%d'%i,x,x+P,FL,1.85 if i<2 else 2.1,z,z+P,'steel_warm' if hero and i==0 else 'metal_blue',.05,d*(1.2 if i in(0,2) else .7))
    for i,(x,z) in enumerate([(x0,z0),(x1-P,z0)]): box(N+'cap%d'%i,x+.2,x+.46,1.83,2.0,z+.2,z+.46,'steel',.03,.5*d)
    for lvl,(yt,yb) in enumerate(((.06,-.44),(-10.2,-10.75))):
        box(N+'side%d a'%lvl,x0+.1,x0+.34,yb,yt,z0+P,L-P,'steel_warm' if hero and lvl==0 else 'metal_blue',.04,d); box(N+'side%d b'%lvl,x1-.34,x1-.1,yb,yt,z0+P,L-P,'metal_blue',.04,.6*d); box(N+'wall end%d'%lvl,x0+P,x1-P,yb,yt,z0+.1,z0+.34,'metal_blue',.04,.5*d); box(N+'plate%d'%lvl,x0+.3,x1-.3,yb+.15,yb+.25,z0+.3,L-.3,'steel',0,.4*d)
    box(N+'front top',x0+.1,x1-.1,1.05,2.05,L-.42,L,'metal_blue',.05,1.2*d)
    for n_,a,c in (('front b',-.3,.2),('front mid',-8.3,-7.5),('front low',-11.7,-10.7)): box(N+n_,x0+P,x1-P,a,c,L-.4,L-.12,'metal_blue',.04,d)
    box(N+'top bar',x0+P,x1-P,1.55,1.78,z0+.2,z0+.42,'steel',.04,.8*d); box(N+'head rail',x0+P,x1-P,-8.35,-7.95,z0+.1,z0+.42,'metal_blue',.04,d)
    bend=[(x0+.22,1.42-1.02*(1-math.sin(a)),2.35+1.02*(1-math.cos(a))) for a in np.linspace(0,math.pi/2,7)]; tube(N+'rail',[(x0+.22,.05,2.35),(x0+.22,.3,2.35)]+bend+[(x0+.22,1.42,z) for z in np.linspace(4.2,12.6,6)]+[(x0+.22,1.1,13.4),(x0+.22,.05,13.5)],.17,'steel_warm' if hero else 'metal_blue',16,d)
    for z in (17.4,21.6): box(N+'ladder %.0f'%z,x0-.55,x0-.2,-11.2,1.5,z,z+.35,'metal_blue',.04,.9*d)
    for i,y in enumerate((.3,-2.1,-4.5,-6.9,-9.3)): box(N+'rung%d'%i,x0-.5,x0-.25,y-.35,y,17.7,21.65,'metal_blue',.03,.8*d)
    soft(N+'mattress top',x0+.42,x1-.42,-.1,1.2,z0+.5,L-.6,'mattress',d*.9,seed=k); soft(N+'mattress low',x0+.42,x1-.42,-10.4,-9.3,z0+.5,L-.6,'mattress',d*.6,seed=k+3)
    pillow(N+'pillow a',(x0+4.6,1.62,3.5),(7.4,4.4),.12,'linen',1.2*d,.7,0,1+k); pillow(N+'pillow b',(x0+5.9,2.4,3.4),(7.2,4.4),-.1,'linen',1.2*d,.66,.1,3+k); pillow(N+'pillow low',(x0+6.6,-8.75,4.4),(7.4,4.7),-.35,'linen_stripe',1.2*d,.68,.1,5+k)
    sheet(N+'blanket',x0+.1,x1-.2,6.9,L-.55,1.25,0,1.9,k*1.7,1.3*d); sheet(N+'blanket low',x0+.2,x1-.2,8.6,L-.7,-9.2,0,1.1,k*2.3+1,1.*d)
bunk(0,4.55,18.05,1.25); bunk(1,28.3,41.45,.85); bunk(2,52.,65.1,.5)
F=24.85
for n_,a in (('towel 10a',(6.6,11.2,2.2,-4.6,F,'towel_grey',1.,1.)),('towel 10b',(11.6,15.7,2.25,-3.6,F+.12,'towel_grey',1.,2.)),('towel 11a',(32.9,36.6,2.25,-7.2,F,'towel_grey',1.,3.)),('towel 11b',(35.6,39.4,2.3,-6.4,F+.12,'towel_grey',1.,4.)),('towel 12',(58.,61.6,2.2,-6.2,F,'towel_grey',.7,5.))): hang(n_,*a)
for n_,a in (('bag 10a',(5.0,-9.2,-1.6,F+.9,2.1,.9,1.)),('bag 10b',(16.9,-8.,-1.2,F+.8,1.9,.9,2.)),('bag 11a',(29.4,-6.8,-1.4,F+.8,1.8,.9,3.)),('bag 11b',(40.6,-7.9,-1.4,F+.8,1.8,.9,4.)),('bag 12',(64.6,-8.4,-1.2,F+.8,1.7,.6,5.))): bag(n_,*a)
pillow('folded towel',(9.6,1.75,22.4),(8.6,2.6),0,'linen',1.,.35,0,9)
for i,(x,z) in enumerate(((36.7,22.2),(38.6,23.),(7.6,27.4),(10.4,28.4),(57.,21.5))):           # rubber shoes under the bunks
    for s in (-.55,.55): pillow('shoe%d%s'%(i,'a' if s<0 else 'b'),(x+s,FL+.35,z),(1.,2.6),.3*i-.4,'paper_white',.6,.42,0,i)
box('storage box',29.4,37.,FL,-12.2,11.5,18.5,'dark',.12,.6); box('storage box 10',6.,13.,FL,-12.4,12.,19.,'dark',.12,.5); box('storage box 12',53.,60.,FL,-12.2,12.,19.,'dark',.12,.3)
# ---------------------------------------------------------------- around the first bunk: shelf, bin, tray, papers (first measurements, old axes)
OLD=True; ZW_=ZW; ZW=1.4; shelf('shelf1 ',8.5,16.2,-3.2,3.42,1.4); shelf('shelf2 ',7.6,15.8,6.6,3.5,.9)
bin_('green bin',(9.9,-3.18,2.35),(2.2,1.7),1.15,'green',1.6); lathe('tin a',[(0,0),(.5,0),(.5,1.75),(.46,1.8),(0,1.8)],(9.75,-3.08,2.3),'redcan',24,1.4); lathe('tin b',[(0,0),(.36,0),(.36,1.6),(0,1.62)],(10.6,-3.08,2.2),'redcan',20,1.2); box('snack a',12.2,13.3,-3.18,-2.95,2.2,2.9,'snack',.05,1.2,.4); box('snack b',13.5,14.2,-3.18,-2.9,2.3,2.8,'snack',.05,1.2,-.2)
towel('towel',8.75,-4.2,3.0,1.7,4.4,'towel',1.4,.4); towel('towel up',11.8,6.1,3.4,2.6,3.0,'towel',.8,2.)
poly('tray',[(17.0,-8.15,1.6),(22.6,-8.15,1.9),(22.2,-8.15,4.6),(18.9,-8.15,6.3),(17.0,-8.15,4.4)],-.22,1,'metal_blue',.03,1.2); poly('tray under',[(17.05,-8.36,1.7),(21.6,-8.36,2.),(21.2,-8.36,4.3),(18.8,-8.36,5.9),(17.05,-8.36,4.2)],-.75,1,'metal_blue',.03,.6)
lathe('roll',[(.16,.02),(.5,0),(.52,.05),(.52,1.0),(.5,1.05),(.17,1.03),(.16,.02)],(18.2,-8.14,2.6),'paper_white',28,1.4)
lathe('bottle',[(0,0),(.36,0),(.42,.1),(.42,.55),(.38,.75),(.4,.95),(.42,1.15),(.42,1.65),(.38,1.9),(.24,2.35),(.15,2.6),(.145,2.75)],(20.2,-8.14,3.8),'bottle',28,1.4); lathe('bottle label',[(.425,1.0),(.432,1.02),(.432,1.62),(.425,1.64)],(20.2,-8.14,3.8),'label',28,1.4); lathe('bottle cap',[(0,2.98),(.17,2.98),(.175,2.72),(0,2.72)],(20.2,-8.14,3.8),'paper_white',20,1.)
lathe('cup',[(0,.03),(.31,.03),(.32,0),(.43,1.14),(.47,1.16),(.47,1.2),(.42,1.19),(.31,.1),(0,.09)],(19.0,-8.14,5.1),'cup',28,1.5); box('carton',20.6,22.0,-8.14,-7.6,2.3,3.1,'paper_white',.02,1.2,.15); box('notebook',21.0,22.3,-8.14,-8.0,3.0,4.2,'paper_white',.02,1.,.3)
zw=ZW+.035
for n_,x0,x1,y0,y1 in [('photo a',5.5,8.05,4.05,7.0),('photo b',6.05,8.0,2.45,3.72),('drawing a',5.45,7.75,-3.3,-.85),('drawing b',6.5,8.35,-4.9,-1.7),('letter',5.4,7.3,-6.5,-4.1),('photo c',5.4,7.4,-8.0,-6.6),('note',7.5,7.95,-7.3,-6.2)]: quad(n_,[(x0,y1,zw+.0),(x1,y1,zw+.02),(x1,y0,zw+.06),(x0,y0,zw+.04)],'papers',3.2)

OLD=False; ZW=ZW_
for N,x in (('shelf3 ',31.6),('shelf4 ',55.4)): shelf(N,x,x+7.6,-2.9,ZW+2.,.5); shelf(N+'up ',x-1,x+7.2,6.9,ZW+2.1,.4)
for i,x in enumerate((40.5,64.3)): poly('tray%d'%i,[(x,-7.65,1.4),(x+5.4,-7.65,1.7),(x+5.,-7.65,4.4),(x+1.8,-7.65,6.),(x,-7.65,4.2)],-.8,1,'metal_blue',.03,.5); lathe('cup%d'%i,[(0,.03),(.31,.03),(.32,0),(.43,1.14),(.47,1.16),(.47,1.2),(.42,1.19),(.31,.1),(0,.09)],(x+1.6,-7.64,4.6),'cup',20,.6); lathe('bottle%d'%i,[(0,0),(.36,0),(.42,.1),(.42,1.65),(.38,1.9),(.24,2.35),(.15,2.6),(.17,2.72),(.17,2.98),(0,2.98)],(x+3.,-7.64,3.4),'bottle',20,.6)
box('magazine',10.4,13.4,-9.05,-8.98,11.6,13.6,'magazine',0,1.3,.35)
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
