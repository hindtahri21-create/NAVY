import bpy,bmesh,math,random,json,sys,time,numpy as np
from mathutils import Vector,Matrix
random.seed(4);bpy.ops.wm.read_factory_settings(use_empty=True)
MEAN=dict(oak=(.40,.27,.17),walnut=(.17,.112,.072),concrete=(.40,.395,.385),carpet=(.09,.093,.105),terrazzo=(.6,.58,.55),tile=(.05,.14,.125),plaster=(.5,.5,.5),fabric=(.5,.5,.5),leather=(.42,.42,.42),metal=(.5,.5,.5),strip=(1,1,1),bulb=(1,1,1),led=(1,1,1),screen=(.1,.1,.1))
SCALE=dict(oak=1.7,walnut=1.3,concrete=3.2,carpet=.9,terrazzo=1.5,tile=1.05,plaster=1.6,fabric=.35,leather=.6,metal=.8)
P=[] # verts, faces, material, colour rgba
def add(v,f,m,c=(1,1,1),r=1.,smooth=0):P.append((np.asarray(v,float),f,m,(*c,r),smooth))
def box(m,x,y,z,a,b,c,col=(1,1,1),r=1.,bev=0,ry=0,seg=1):
    """centre and size, y up like the game"""
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=(a,c,b),verts=bm.verts)
    if bev:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,a*.45,b*.45,c*.45),segments=seg,profile=.6,affect='EDGES')
    fin(bm,m,x,y,z,col,r,ry,seg>1)
def fin(bm,m,x,y,z,col,r,ry=0,smooth=0,rx=0):
    M=Matrix.Translation((x,-z,y))@Matrix.Rotation(ry,4,'Z')@Matrix.Rotation(rx,4,'X');bm.verts.index_update();add([M@v.co for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],m,col,r,smooth);bm.free()
def cyl(m,x,y,z,r1,h,col=(1,1,1),r=1.,n=24,r2=None,ax='y',cap=True):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=cap,segments=n,radius1=r1,radius2=r1 if r2 is None else r2,depth=h)
    R={'y':Matrix.Identity(4),'x':Matrix.Rotation(math.pi/2,4,'Y'),'z':Matrix.Rotation(math.pi/2,4,'X')}[ax];bmesh.ops.transform(bm,matrix=R,verts=bm.verts);fin(bm,m,x,y,z,col,r,0,1)
def lathe(m,x,y,z,pts,col=(1,1,1),r=1.,n=28):
    v=[];f=[]
    for a in range(n):
        t=a/n*2*math.pi
        for q,h in pts:v.append((x+q*math.cos(t),-z+q*math.sin(t),y+h))
    k=len(pts)
    for a in range(n):
        for j in range(k-1):b=(a+1)%n;f.append([a*k+j,b*k+j,b*k+j+1,a*k+j+1])
    add(v,f,m,col,r,1)
def cushion(m,x,y,z,a,b,c,col,ry=0):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=9,use_grid_fill=True)
    R=min(a,b,c)*.42;h=(a/2,c/2,b/2)
    for v in bm.verts:
        p=Vector((v.co.x*a,v.co.y*c,v.co.z*b));q=Vector([max(-h[i]+R,min(h[i]-R,p[i])) for i in range(3)]);d=p-q
        if d.length>1e-6:p=q+d.normalized()*R*min(1,d.length/R*1.4) if d.length>R*.2 else p
        k=(1-(2*v.co.x)**2)*(1-(2*v.co.y)**2);k3=(1-(2*v.co.x)**2)*(1-(2*v.co.z)**2);p.z+=math.copysign(1,p.z)*k*min(.03,b*.12) if abs(v.co.z)>.45 else 0;p.y+=math.copysign(1,p.y)*k3*min(.03,c*.12) if abs(v.co.y)>.45 else 0;v.co=p
    fin(bm,m,x,y,z,col,1.,ry,1)
def frame(m,x,y,z,w,h,t,d,col=(1,1,1),r=1.):
    """a rectangular frame facing z"""
    for s in(-1,1):box(m,x+s*(w/2-t/2),y,z,t,h,d,col,r);box(m,x,y+s*(h/2-t/2),z,w-2*t,t,d,col,r)
def text(s,x,y,z,size,m,col,r=1.,ry=0,d=.025):
    c=bpy.data.curves.new('t','FONT');c.body=s;c.size=size;c.extrude=d;c.bevel_depth=.003;c.align_x='CENTER';c.align_y='CENTER';c.space_character=1.25;c.resolution_u=4;o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();M=Matrix.Translation((x,-z,y))@Matrix.Rotation(ry,4,'Z')@Matrix.Rotation(math.pi/2,4,'X');add([M@v.co for v in e.vertices],[list(p.vertices) for p in e.polygons],m,col,r);bpy.data.objects.remove(o)
W=(1,1,1);BLK=(.05,.052,.06);DK=(.12,.125,.14);BR=(1.30,.88,.42);ST=(1.15,1.18,1.22)
# --- shell
box('oak',0,-.05,3,31.4,.1,20.2);box('carpet',0,.004,1.25,16.7,.012,7.4);box('metal',0,.006,4.97,16.76,.014,.03,BR,.8)
for q in(-1,1):box('metal',q*8.37,.006,1.25,.03,.014,7.4,BR,.8)
box('plaster',0,4.72,3,31.4,.1,20.2,(.16,.17,.19))
for q in(-1,1):
    box('concrete',q*15.72,2.35,3,.2,4.7,20.2)
    for i in range(8):box('plaster',q*15.615,2.35,-5.4+i*2.55,.012,4.7,.018,(.12,.12,.12))
    box('plaster',q*15.60,.06,3,.03,.12,20,BLK,.6)
box('plaster',0,2.35,13.12,31.4,4.7,.2,(.42,.43,.45));box('plaster',0,.06,13.0,31.2,.12,.03,BLK,.6)
# acoustic baffles, ducts, track
for i in range(31):
    x=-9+i*.6
    box('walnut',x,4.38,-.2,.045,.24,12.8,(.9,.85,.8),1.1)
for q in(-1,1):
    cyl('metal',q*11.9,4.30,3,.21,19.6,(.55,.57,.6),1.2,24,ax='z')
    for i in range(9):cyl('metal',q*11.9,4.30,-6+i*2.3,.225,.05,(.4,.42,.45),1.,24,ax='z')
    for i in range(4):box('metal',q*11.9,4.06,-4.2+i*4.6,.36,.05,.16,(.25,.26,.28))
# window wall
for i in range(-7,8):
    x=i*2.2
    if abs(x)<15.6:box('metal',x,2.35,-7.02,.07,4.7,.20,BLK,1.1);box('metal',x,2.35,-6.90,.03,4.7,.05,(.2,.2,.22))
for y,h in((3.55,.07),(4.62,.16)):box('metal',0,y,-7.02,31.2,h,.17,BLK,1.1)
box('plaster',0,.22,-7.0,31.2,.44,.30,(.30,.31,.33));box('concrete',0,.455,-6.95,31.2,.03,.44,(1.5,1.5,1.5),.6)
for i in range(13):box('metal',-14.3+i*2.2,.24,-6.84,1.5,.16,.02,(.18,.18,.2))
# raised platform with steps
box('walnut',0,.19,-4.55,17.5,.38,3.9,(1.0,.95,.9));box('carpet',0,.392,-4.55,17.5,.016,3.9,(1.15,1.15,1.2));box('metal',0,.39,-2.60,17.5,.026,.03,BR,.8);box('led',0,.035,-2.585,17.3,.018,.012)
for q in(-1,1):box('oak',q*8.96,.13,-4.55,.44,.26,3.9);box('oak',q*9.34,.065,-4.55,.40,.13,3.9);box('led',q*8.76,.30,-4.55,.012,.012,3.8);box('metal',q*9.17,.262,-4.55,.02,.01,3.9,BR,.8)
# --- desks
SEATS=json.load(open('seats.json'))
def desk(x,y,z,ry,w,kind):
    def L(a,b,c):return x+math.cos(ry)*a+math.sin(ry)*c,y+b,z-math.sin(ry)*a+math.cos(ry)*c
    def B(m,a,b,c,sa,sb,sc,col=W,r=1.,bev=0,seg=1):X=L(a,b,c);box(m,*X,sa,sb,sc,col,r,bev,ry,seg)
    d=.72;B('walnut',0,.7255,d,w,.038,.74,(1.05,1,.95),.9,.006,2);B('metal',0,.700,d,w-.10,.018,.62,BLK)
    if kind=='exec':
        B('walnut',0,.37,d+.30,w-.10,.67,.034,(.8,.76,.72));B('metal',0,.09,d+.320,w-.1,.012,.006,BR,.7);B('metal',0,.62,d+.320,w-.1,.006,.006,BR,.7)
        for s in(-1,1):
            B('walnut',s*(w/2-.24),.37,d-.02,.40,.67,.60,(.8,.76,.72),1,.004)
            for k in range(3):B('plaster',s*(w/2-.24),.15+k*.215,d-.324,.36,.004,.006,BLK);B('metal',s*(w/2-.24),.235+k*.215,d-.33,.12,.010,.014,BR,.7)
    else:
        B('fabric',0,.80,d+.355,w-.04,.30,.026,(.17,.21,.27),1,.006);B('metal',0,.955,d+.355,w-.04,.008,.030,BLK)
        for s in(-1,1):
            for k in(-.31,.31):B('metal',s*(w/2-.07),.35,d+k,.045,.70,.045,BLK,1,.004)
            B('metal',s*(w/2-.07),.022,d,.055,.035,.70,BLK,1,.004)
        B('metal',0,.62,d+.20,w-.3,.09,.10,(.09,.09,.10));B('plaster',w/2-.33,.33,d+.02,.36,.56,.52,(.20,.21,.23),.6,.008,2)
        for k in range(3):B('plaster',w/2-.33,.155+k*.18,d-.243,.33,.004,.004,BLK);B('metal',w/2-.33,.225+k*.18,d-.246,.10,.008,.010,ST)
for k,(x,z,ry,y) in SEATS.items():desk(x,y,z,ry,2.1 if k=='ceo' else 1.55,'exec' if k=='ceo' else 'staff')
# founder's desk: its own material so the finish can change
def bd(a,b,c,sa,sb,sc,bev=.006):box('boss',-a,b,7.35-c,sa,sb,sc,W,.9,bev,0,2)
bd(0,.725,.80,2.4,.05,.92);bd(0,.37,1.18,2.2,.66,.035);box('metal',0,.10,7.35-1.202,2.2,.014,.008,BR,.7)
for q in(-1,1):
    bd(q*1.02,.36,.82,.34,.68,.76)
    for k in range(3):box('plaster',-q*1.02,.16+k*.21,7.35-.437,.32,.004,.004,BLK);box('metal',-q*1.02,.24+k*.21,7.35-.432,.11,.010,.014,BR,.7)
box('fabric',0,.012,8.2,4.4,.018,3.3,(.20,.17,.15));box('fabric',0,.016,8.2,4.1,.014,3.0,(.42,.36,.30))
# --- cafeteria
kx=-12.95;box('terrazzo',kx,.006,.9,5.35,.016,7.6);box('metal',-10.27,.008,.9,.02,.018,7.6,BR,.8)
box('plaster',kx,2.35,-3.0,5.42,4.7,.16,(.30,.36,.36));box('tile',kx,1.52,-2.912,5.36,1.12,.02)
for i in range(6):box('walnut',-14.80+i*.745,.50,-2.545,.735,.76,.60,(1,.96,.9),1,.003);box('metal',-14.80+i*.745,.80,-2.236,.30,.012,.018,BR,.7)
box('plaster',-12.94,.06,-2.56,4.47,.12,.56,BLK);box('led',-12.94,.112,-2.262,4.4,.010,.010);box('terrazzo',-12.94,.925,-2.545,4.54,.045,.68,(1.2,1.18,1.14),1.1,.006,0,2)
box('metal',-11.0,.945,-2.52,.44,.012,.36,(.75,.77,.8));box('metal',-11.0,.949,-2.52,.36,.008,.28,(.18,.19,.2));cyl('metal',-11.0,1.08,-2.74,.012,.26,BR,.6);cyl('metal',-11.0,1.21,-2.66,.010,.16,BR,.6,ax='z')
for y in(2.12,2.56):box('walnut',-13.45,y,-2.78,3.3,.036,.27,W,1,.004);[box('metal',-14.8+i*1.35,y-.05,-2.82,.012,.10,.20,BR,.7) for i in range(3)]
box('led',-13.45,2.098,-2.70,3.2,.008,.012)
for i in range(2):
    for y in range(2):pass
box('metal',-10.72,1.0,-2.5,.78,2.0,.72,(.9,.92,.95),1.05,.012,0,2);box('plaster',-10.72,.74,-2.138,.775,.008,.006,BLK);box('metal',-11.03,1.3,-2.115,.022,.62,.03,(.4,.41,.43));box('metal',-11.03,.42,-2.115,.022,.4,.03,(.4,.41,.43))
cyl('walnut',-12.75,1.04,1.35,.62,.042,W,.9,56);cyl('metal',-12.75,.52,1.35,.035,1.0,BLK);lathe('metal',-12.75,.0,1.35,[(0,.03),(.10,.03),(.33,.018),(.34,0)],BLK)
box('plaster',-15.55,1.9,.6,.03,1.2,1.9,(.92,.92,.90),.35);frame('metal',0,0,0,0,0,0,0) if 0 else None
for i,(t,c) in enumerate(((1.35,(.1,.16,.4)),(1.05,(.5,.12,.1)),(1.5,(.1,.3,.2)))):box('plaster',-15.53,2.2-i*.2,.55-(1.6-t)/2,.004,.02,t*.9,c)
# --- bathrooms
wc=(.46,.52,.60)
for x,w in((10.45,.70),(12.315,1.13),(14.72,1.80)):box('plaster',x,2.35,-2.8,w,4.7,.16,wc)
for x in(11.28,13.35):
    box('plaster',x,3.43,-2.8,.96,2.54,.16,wc);box('metal',x-.475,1.08,-2.8,.03,2.16,.20,BLK);box('metal',x+.475,1.08,-2.8,.03,2.16,.20,BLK);box('metal',x,2.155,-2.8,.98,.03,.20,BLK)
for i in range(27):
    x=10.18+i*.205
    if abs(x-11.28)>.55 and abs(x-13.35)>.55 and abs(x-12.31)>.36:box('walnut',x,2.35,-2.690,.055,4.7,.06)
box('plaster',10.18,2.35,-4.9,.16,4.7,4.2,wc)
for x in(11.28,13.35):
    box('terrazzo',x,.01,-4.0,1.5,.02,2.25)
    for s in(-1,1):box('tile',x+s*.76,1.2,-4.0,.04,2.4,2.3,(2.2,1.5,1.5));box('tile',x,1.2,-5.12,1.5,2.4,.04,(2.2,1.5,1.5))
    box('plaster',x,2.42,-4.0,1.56,.04,2.3,(.9,.9,.9));box('strip2',x,2.39,-3.9,.5,.012,.12)
    lathe('plaster',x+.30,.02,-4.72,[(0,0),(.13,0),(.12,.12),(.17,.30),(.20,.38),(.20,.40),(.13,.40),(.10,.30),(0,.26)],(1.0,1.02,1.05),.22);box('plaster',x+.30,.62,-5.0,.38,.40,.17,(1.0,1.02,1.05),.22,.03,0,3);cyl('metal',x+.30,.832,-5.0,.03,.012,ST)
    box('plaster',x-.42,.84,-4.86,.52,.12,.40,(1.0,1.02,1.05),.22,.03,0,3);box('metal',x-.42,.903,-4.84,.36,.006,.24,(.5,.52,.55));cyl('metal',x-.42,.98,-5.0,.012,.16,ST);cyl('metal',x-.42,1.055,-4.94,.010,.13,ST,ax='z');box('mirror',x-.42,1.55,-5.095,.5,.7,.01)
# switch panel for the lights
box('plaster',12.31,1.32,-2.71,.30,.24,.012,(.06,.06,.065),.5,.004)
# --- lounge
box('fabric',12.95,.012,2.1,4.3,.020,5.4,(.30,.33,.38));box('fabric',12.95,.017,2.1,4.05,.014,5.15,(.52,.50,.47))
sf=(.24,.32,.42)
def sofa(x,z,w,ry,col):
    c,s=math.cos(ry),math.sin(ry)
    def B(a,b,d,sa,sb,sd,m='fabric',co=col):cushion(m,x+c*a+s*d,b,z-s*a+c*d,sa,sb,sd,co,ry)
    B(0,.21,0,w,.20,.86);B(0,.50,-.37,w,.56,.20)
    for q in(-1,1):B(q*(w/2-.09),.38,.0,.19,.48,.86)
    n=max(1,round(w/.8))
    for i in range(n):k=(w-.42)/n;B(-w/2+.21+k*(i+.5),.38,.06,k-.012,.17,.72);B(-w/2+.21+k*(i+.5),.62,-.21,k-.02,.42,.17)
    for a in(-1,1):
        for b in(-1,1):X=x+c*a*(w/2-.1)+s*b*.36;Z=z-s*a*(w/2-.1)+c*b*.36;cyl('metal',X,.055,Z,.014,.11,BR,.7,10)
sofa(14.35,2.1,2.5,-math.pi/2,sf);sofa(12.7,4.15,1.05,math.pi,(.55,.33,.20));sofa(12.7,.05,1.05,0,(.55,.33,.20))
cushion('fabric',14.10,.66,1.3,.40,.38,.13,(.85,.45,.25),-1.35);cushion('fabric',14.10,.66,2.95,.40,.38,.13,(.65,.63,.58),-1.75)
cyl('walnut',12.75,.36,2.1,.52,.035,W,.9,48);cyl('metal',12.75,.18,2.1,.40,.34,BLK,1,40,cap=False);cyl('walnut',12.05,.46,2.75,.27,.03,W,.9,36);cyl('metal',12.05,.23,2.75,.018,.46,BLK);cyl('metal',12.05,.01,2.75,.17,.02,BLK)
# library
for y in range(6):box('walnut',15.38,.12+y*.66,2.1,.36,.034,5.0,(.75,.7,.66))
for i in range(6):box('walnut',15.38,1.78,-.4+i*1.0,.36,3.35,.034,(.75,.7,.66))
cols=[(.32,.08,.09),(.10,.16,.34),(.12,.27,.20),(.58,.48,.34),(.70,.68,.62),(.10,.11,.13),(.62,.38,.18),(.36,.20,.30),(.20,.35,.42)]
for y in range(5):
    for b in range(5):
        z=-.36+b*1.0;end=z+.93
        if random.random()<.18:
            lathe('terrazzo',15.36,.137+y*.66,z+.4,[(0,0),(.06,0),(.10,.10),(.05,.22),(.06,.26)],(1.2,.9,.7));z+=.65
        while z<end-.06:
            w=random.uniform(.022,.055)
            if random.random()<.9:h=random.uniform(.26,.46);box('plaster',15.36+random.uniform(-.02,.02),.137+y*.66+h/2,z+w/2,random.uniform(.18,.25),h,w*.93,tuple(v*1.6 for v in random.choice(cols)),.8)
            else:w=.13
            z+=w
box('led',15.53,3.42,2.1,.012,.012,4.8)
lathe('metal',11.0,.0,4.9,[(0,.025),(.15,.02),(.155,0)],BLK);cyl('metal',11.0,.85,4.9,.012,1.66,BR,.7);lathe('fabric',11.0,1.60,4.9,[(.20,0),(.13,.28)],(1.6,1.45,1.2));cyl('bulb',11.0,1.72,4.9,.05,.10)
# --- glass meeting room, front right
for x in(9.65,10.15,11.25,12.7,14.15,15.58):box('metal',x,1.4,6.4,.05,2.8,.07,BLK,1.1)
box('metal',12.62,2.80,6.4,5.98,.06,.07,BLK,1.1);box('metal',13.42,.03,6.4,4.36,.06,.07,BLK);box('metal',9.9,.03,6.4,.5,.06,.07,BLK)
for z in(8.0,9.7,11.4,13.0):box('metal',9.65,1.4,z,.07,2.8,.05,BLK,1.1)
box('metal',9.65,2.80,9.7,.07,.06,6.6,BLK,1.1);box('metal',9.65,.03,9.7,.07,.06,6.6,BLK);box('carpet',12.62,.006,9.72,5.9,.014,6.5,(1.6,1.3,1.1))
box('walnut',12.7,.735,9.7,1.25,.045,3.5,W,.9,.012,0,2)
for z in(8.6,10.8):box('metal',12.7,.36,z,.70,.70,.06,BLK,1,.006);box('metal',12.7,.015,z,.85,.03,.30,BLK)
def seat(x,z,ry,col=(.35,.36,.38)):
    c,s=math.cos(ry),math.sin(ry);B=lambda a,b,d,sa,sb,sd:cushion('leather',x+c*a+s*d,b,z-s*a+c*d,sa,sb,sd,col,ry)
    B(0,.46,0,.48,.08,.46);B(0,.78,-.22,.46,.56,.07);cyl('metal',x,.24,z,.025,.36,ST);[box('metal',x+math.sin(k*1.2566)*.13,.05,z+math.cos(k*1.2566)*.13,.03,.03,.28,ST,1,0,k*1.2566) for k in range(5)]
for z in(8.55,9.7,10.85):seat(11.65,z,math.pi/2);seat(13.75,z,-math.pi/2)
box('metal',15.56,1.75,9.7,.05,1.32,2.3,BLK,.7);box('screen',15.53,1.75,9.7,.01,1.24,2.2)
box('led',12.7,2.92,9.7,.05,.03,2.9);[box('metal',12.7,3.8,z,.008,1.75,.008,BLK) for z in(8.4,11.0)]
box('metal',12.7,1.65,12.98,2.9,1.35,.04,(.8,.8,.82));box('plaster',12.7,1.65,12.955,2.8,1.25,.01,(1.75,1.75,1.75),.3)
for i,(a,b,w,c) in enumerate(((-1.0,.35,.55,(.1,.2,.6)),(-1.05,.18,.4,(.1,.2,.6)),(-1.0,.02,.5,(.1,.2,.6)),(.1,.3,.5,(.6,.1,.1)),(.75,.3,.5,(.1,.45,.2)),(.42,-.2,.5,(.1,.2,.6)))):
    if i<3:box('plaster',12.7-a,1.65+b,12.948,w,.018,.003,c)
    else:frame('plaster',12.7-a,1.65+b,12.948,w,.26,.016,.003,c)
for x,z in((12.4,8.8),(13.0,10.0),(12.35,10.7)):box('plaster',x,.763,z,.21,.012,.29,(1.5,1.5,1.45),1,0,.2*x)
# print station
box('walnut',-15.2,.40,5.35,.62,.80,.95,(.9,.85,.8),1,.004);box('plaster',-15.2,.95,5.35,.50,.30,.52,(1.2,1.2,1.2),.6,.02,0,3);box('plaster',-15.2,1.12,5.35,.46,.05,.48,BLK,.5,.01,0,2);box('plaster',-14.93,.92,5.35,.10,.012,.36,(1.7,1.7,1.7))
# --- game corner, front left
box('fabric',-12.6,.012,9.4,5.2,.018,5.6,(.16,.20,.24));box('plaster',-12.6,.755,9.4,1.45,.022,2.62,(.10,.34,.42),.7,.004)
for s in(-1,1):box('plaster',-12.6+s*.715,.7675,9.4,.02,.002,2.62,(1.7,1.7,1.7));box('plaster',-12.6,.7675,9.4+s*1.30,1.45,.002,.02,(1.7,1.7,1.7));[box('metal',-12.6+s*.55,.37,9.4+q*.95,.05,.74,.05,BLK) for q in(-1,1)]
box('plaster',-12.6,.7675,9.4,.012,.002,2.62,(1.7,1.7,1.7));box('fabric',-12.6,.84,9.4,1.66,.145,.006,(.12,.12,.13));box('plaster',-12.6,.918,9.4,1.66,.012,.010,(1.7,1.7,1.7))
for x,z,c in((-14.7,6.6,(.75,.36,.2)),(-14.75,12.0,(.2,.36,.42))):
    lathe('leather',x,0,z,[(0,.0),(.36,.0),(.46,.13),(.44,.30),(.30,.52),(.12,.66),(0,.68)],tuple(v*1.6 for v in c))
for i,(y,z,h,w,c) in enumerate(((2.3,7.4,1.5,1.05,(.85,.42,.26)),(2.3,8.9,1.5,1.05,(.16,.36,.44)),(2.3,10.4,1.5,1.05,(.92,.76,.42)))):
    box('metal',-15.58,y,z,.035,h,w,BLK);box('plaster',-15.555,y,z,.012,h-.10,w-.10,(1.6,1.55,1.45));box('plaster',-15.546,y-.05+i*.12,z,.006,h*.44,w*.5,tuple(v*1.5 for v in c));box('plaster',-15.544,y+.28-i*.1,z+.10,.006,.26,.26,(.2,.2,.24))
# --- front wall: brand panel and lifts
for i in range(38):box('walnut',-3.0+i*.162,2.35,12.985,.07,4.7,.06)
box('plaster',0,2.35,13.01,6.2,4.7,.02,BLK);text('NAVY',0,2.55,12.935,1.05,'metal',BR,.65,math.pi,.03);box('led',0,.14,12.93,5.9,.014,.012)
for x in(-6.6,-4.6):
    frame('metal',x,1.18,12.99,1.42,2.44,.09,.08,ST,1);[box('metal',x+s*.305,1.12,13.0,.60,2.20,.03,(.75,.78,.82),1.) for s in(-1,1)];box('plaster',x,1.12,12.982,.006,2.2,.01,BLK);box('screen',x,2.56,12.98,.24,.10,.01)
box('metal',-5.6,1.12,12.985,.09,.24,.015,ST);cyl('bulb',-5.6,1.16,12.975,.012,.008,ax='z');cyl('metal',-5.6,1.08,12.975,.012,.008,(.4,.4,.4),ax='z')
for i,c in enumerate(((.20,.34,.46),(.86,.50,.32),(.24,.36,.28))):
    x=4.6+i*1.55;box('metal',x,2.0,12.995,1.15,1.5,.035,BLK);box('plaster',x,2.0,12.972,1.04,1.39,.01,(1.65,1.6,1.5));lathe('plaster',x,0,0,[(0,0)],c) if 0 else None;cyl('plaster',x-.12+.12*i,2.18-.1*i,12.963,.27,.008,tuple(v*1.6 for v in c),1,40,ax='z');box('plaster',x,1.62,12.963,.72,.20,.008,tuple(v*.9 for v in c))
for q in(-1,1):cyl('concrete',q*7.3,2.35,9.2,.27,4.7,(1.05,1.05,1.05),1,40);cyl('metal',q*7.3,.03,9.2,.285,.06,BLK,1,40)
# round planters
for x,z,s in((-10.4,4.3,1),(10.0,-1.7,.85),(-10.35,-4.6,1.05),(8.55,6.0,1),(-8.6,6.0,1),(-8.9,12.3,1.1),(8.9,12.3,1.1),(15.0,5.6,.9),(-9.9,-6.2,1)):
    y=0;lathe('concrete',x,y,z,[(0,.02),(.19*s,0),(.25*s,.10*s),(.27*s,.42*s),(.255*s,.44*s),(.235*s,.42*s),(.23*s,.36*s),(0,.36*s)],(1.15,1.12,1.08))
# pendants
PEND=[(-4.2,2.75,1),(0,2.75,1.35),(4.2,2.75,1),(-4.3,3.05,-3.3),(0,3.05,-3.4),(4.3,3.05,-3.3),(-13.6,2.55,.9),(-12,2.55,.9)]
for x,y,z in PEND:lathe('metal',x,y,z,[(.17,0),(.165,.012),(.06,.14),(.03,.17),(.012,.18)],BLK,1.);lathe('metal',x,y,z,[(.166,.003),(.16,.012),(.055,.135)],BR,.8);cyl('bulb',x,y+.045,z,.042,.05,n=16);cyl('metal',x,(y+4.65)/2,z,.004,4.65-y,BLK,1,8)
STR=[(x,z) for z in(-3.9,-.2,3.4) for x in(-5,0,5)]+[(-6,8.4),(0,8.4),(6,8.4)]
for x,z in STR:box('metal',x,4.215,z,3.4,.07,.09,BLK);box('strip',x,4.176,z,3.3,.012,.055);[box('metal',x+s*1.5,4.42,z,.006,.36,.006,BLK) for s in(-1,1)]
# ---------- join, uv, attributes
mats=sorted({p[2] for p in P});V=[];F=[];FM=[];FC=[];FS=[];n=0
for v,f,m,c,s in P:
    k=[]
    for x in f:
        q=v[x].mean(0)
        if abs(q[0])>15.75 or q[2]<-.03 or q[2]>4.73 or q[1]<-13.1:continue
        k.append([i+n for i in x])
    V.append(v);F+=k;FM+=[mats.index(m)]*len(k);FC+=[c]*len(k);FS+=[bool(s)]*len(k);n+=len(v)
V=np.vstack(V);me=bpy.data.meshes.new('map');me.from_pydata(V.tolist(),[],F);me.update();o=bpy.data.objects.new('map',me);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
me.polygons.foreach_set('material_index',FM);me.polygons.foreach_set('use_smooth',FS)
for m in mats:
    q=bpy.data.materials.new(m);q.use_nodes=True;me.materials.append(q);N_=q.node_tree.nodes;L_=q.node_tree.links;b=N_['Principled BSDF'];b.inputs['Roughness'].default_value=.7;b.inputs['Specular IOR Level'].default_value=.2
    a=N_.new('ShaderNodeVertexColor');a.layer_name='col';mx=N_.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[6].default_value=(*MEAN.get(m,(.3,.2,.13)),1);L_.new(a.outputs[0],mx.inputs[7]);L_.new(mx.outputs[2],b.inputs['Base Color'])
ca=me.color_attributes.new('col','FLOAT_COLOR','CORNER');u0=me.uv_layers.new(name='uv');u1=me.uv_layers.new(name='lm')
lc=np.zeros((len(me.loops),4));uv=np.zeros((len(me.loops),2));lv=np.zeros(len(me.loops),int);me.loops.foreach_get('vertex_index',lv)
for p in me.polygons:
    c=FC[p.index];nx,ny,nz=map(abs,p.normal);m=mats[p.material_index];s=SCALE.get(m,1.3)
    for li in p.loop_indices:
        lc[li]=c;x,y,z=V[lv[li]]
        a=(x,y) if nz>=max(nx,ny) else (y,z) if nx>=ny else (x,z)
        if m=='walnut' or m=='boss' or m=='metal':
            e=V[p.vertices].max(0)-V[p.vertices].min(0);k=(0,1) if nz>=max(nx,ny) else (1,2) if nx>=ny else (0,2)
            if e[k[1]]>e[k[0]]:a=(a[1],a[0])
            if m!='metal':a=(a[0]+p.vertices[0]*.137%1.3,a[1]+p.vertices[0]*.077%1.3)
        uv[li]=(a[0]/s,a[1]/s)
ca.data.foreach_set('color',lc.astype('f').ravel());u0.data.foreach_set('uv',uv.astype('f').ravel());me.uv_layers.active=u1
print('tris',sum(len(f)-2 for f in F),'faces',len(F),mats)
t=time.time();bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=.0006,area_weight=0,correct_aspect=False,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT');print('uv',time.time()-t)
sc=bpy.context.scene;sc['pend']=json.dumps(PEND);sc['str']=json.dumps(STR);bpy.ops.wm.save_as_mainfile(filepath='/tmp/map/map.blend')
# ---------- export
L=np.zeros((len(me.loops),2),'f');me.uv_layers['lm'].data.foreach_get('uv',L.ravel()) if 0 else None
q=np.zeros(len(me.loops)*2,'f');me.uv_layers['lm'].data.foreach_get('uv',q);L=q.reshape(-1,2);print('lm used',L.min(0),L.max(0))
cn=np.zeros(len(me.loops)*3,'f');me.corner_normals.foreach_get('vector',cn);cn=cn.reshape(-1,3)
me.calc_loop_triangles();tl=np.zeros(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('loops',tl);tp=np.zeros(len(me.loop_triangles),int);me.loop_triangles.foreach_get('polygon_index',tp);tl=tl.reshape(-1,3);FM=np.array(FM)
blob=bytearray();head=dict(parts={})
def put(a):
    while len(blob)%4:blob.append(0)
    k=len(blob);blob.extend(np.ascontiguousarray(a).tobytes());return [k,int(a.size)]
for i,m in enumerate(mats):
    tt=tl[FM[tp]==i].ravel();pos=V[lv[tt]];nn=cn[tt];cc=np.clip(lc[tt]/2,0,1)
    K=np.hstack([np.round(pos*2000),np.round(nn*100),np.round(uv[tt]*2000),np.round(L[tt]*65535),np.round(cc*255)]).astype(np.int64);un,ix,inv=np.unique(K,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
    Q=pos[ix][:,[0,2,1]]*np.array([1,1,-1]);Nn=nn[ix][:,[0,2,1]]*np.array([1,1,-1])
    head['parts'][m]=dict(n=len(ix),pos=put(Q.astype('<f4')),nor=put(np.round(np.hstack([Nn,np.zeros((len(ix),1))])*127).astype('i1')),uv=put(uv[tt][ix].astype('<f4')),lm=put(np.round(L[tt][ix]*65535).astype('<u2')),col=put(np.round(cc[ix]*255).astype('u1')),idx=put(inv.astype('<u4')))
open('/home/claude/navy/docs/office/map/map.bin','wb').write(blob);json.dump(head,open('/home/claude/navy/docs/office/map/map.json','w'),separators=(',',':'));print('MB',len(blob)/1e6)
