# the city seen from the 40th floor, three times of day, half-circle panorama
import bpy,random,math,sys,time,numpy as np
k=sys.argv[1];W=int(sys.argv[2]);S=int(sys.argv[3]);random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';cy=sc.cycles;cy.samples=S;cy.use_denoising=True;cy.max_bounces=2;cy.sample_clamp_indirect=3
def nodes(m):return m.node_tree.nodes,m.node_tree.links
def mat(i):
    m=bpy.data.materials.new('b%d'%i);m.use_nodes=True;n,l=nodes(m);b=n['Principled BSDF'];r=random.Random(i)
    N=lambda t,**kw:(lambda q:([setattr(q,a,v) for a,v in kw.items()],q)[1])(n.new(t))
    geo=N('ShaderNodeNewGeometry');pos=N('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],pos.inputs[0]);nr=N('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],nr.inputs[0])
    def M(op,a,c=None,d=None):
        q=N('ShaderNodeMath',operation=op)
        for j,x in enumerate((a,c,d)):
            if x is None:continue
            if hasattr(x,'links') or hasattr(x,'is_output'):l.new(x,q.inputs[j])
            else:q.inputs[j].default_value=x
        return q.outputs[0]
    ax=M('GREATER_THAN',M('ABSOLUTE',nr.outputs[0]),.5);u=M('ADD',M('MULTIPLY',pos.outputs[1],ax),M('MULTIPLY',pos.outputs[0],M('SUBTRACT',1.,ax)));v=pos.outputs[2];side=M('LESS_THAN',M('ABSOLUTE',nr.outputs[2]),.5)
    du,dv=r.choice([(1.6,3.6),(3.2,3.6),(2.4,3.4),(1.2,3.8),(6.,3.6)]);fu,fv=M('FRACT',M('DIVIDE',u,du)),M('FRACT',M('DIVIDE',v,dv));mu,mv=r.choice([(.08,.12),(.16,.30),(.25,.36),(.06,.22),(.04,.34)])
    win=M('MULTIPLY',M('MULTIPLY',M('GREATER_THAN',fu,mu),M('LESS_THAN',fu,1-mu)),M('MULTIPLY',M('GREATER_THAN',fv,mv),side))
    cell=N('ShaderNodeCombineXYZ');l.new(M('FLOOR',M('DIVIDE',u,du*r.choice([1,2,3]))),cell.inputs[0]);l.new(M('FLOOR',M('DIVIDE',v,dv)),cell.inputs[1]);oi=N('ShaderNodeObjectInfo');l.new(M('MULTIPLY',oi.outputs['Random'],977.),cell.inputs[2]);wn=N('ShaderNodeTexWhiteNoise',noise_dimensions='3D');l.new(cell.outputs[0],wn.inputs['Vector'])
    on=M('GREATER_THAN',wn.outputs['Value'],{'night':.70,'sunset':.80,'morning':.99}[k]);wn2=N('ShaderNodeTexWhiteNoise',noise_dimensions='4D');wn2.inputs['W'].default_value=3;l.new(cell.outputs[0],wn2.inputs['Vector'])
    wall=r.choice([(.30,.28,.26),(.16,.17,.19),(.42,.38,.33),(.09,.10,.12),(.34,.22,.16),(.50,.49,.47)]);mix=N('ShaderNodeMix',data_type='RGBA');l.new(win,mix.inputs[0]);mix.inputs[6].default_value=(*wall,1);mix.inputs[7].default_value=(.03,.045,.06,1);l.new(mix.outputs[2],b.inputs['Base Color'])
    l.new(M('SUBTRACT',.75,M('MULTIPLY',win,.66)),b.inputs['Roughness']);l.new(M('MULTIPLY',win,.55),b.inputs['Metallic'])
    ramp=N('ShaderNodeValToRGB');e=ramp.color_ramp;e.elements[0].color=(1,.52,.20,1);e.elements[1].color=(.75,.86,1,1);e.elements.new(.6).color=(1,.72,.40,1);l.new(wn2.outputs['Value'],ramp.inputs[0]);l.new(ramp.outputs[0],b.inputs['Emission Color'])
    l.new(M('MULTIPLY',M('MULTIPLY',win,on),M('ADD',.25,M('MULTIPLY',wn2.outputs['Value'],{'night':1.2,'sunset':1.1,'morning':.2}[k]))),b.inputs['Emission Strength']);return m
MT=[mat(i) for i in range(14)];cube=bpy.data.meshes.new('c');import bmesh;bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.translate(bm,vec=(0,0,.5),verts=bm.verts);bm.to_mesh(cube);bm.free();CM=[]
for m in MT:c=cube.copy();c.materials.append(m);CM.append(c)
def B(x,y,z,a,b,h,rot,i):o=bpy.data.objects.new('b',CM[i]);bpy.context.collection.objects.link(o);o.location=(x,y,z);o.scale=(a,b,h);o.rotation_euler[2]=rot;return o
H=118.;n=0;red=bpy.data.materials.new('red');red.use_nodes=True;red.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.05,.03,1);red.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0 if k=='morning' else 14;rc=cube.copy();rc.materials.append(red)
step=62
for gx in range(-46,47):
    for gy in range(-6,48):
        x=gx*step+random.uniform(-7,7);y=gy*step+random.uniform(-7,7);d=math.hypot(x,y)
        if d<120 or gy<1 and abs(x)<150 or d>2850 or abs(gx)%9==4 or (gy%8==5):continue
        core=math.exp(-((x-420)/620)**2-((y-900)/520)**2)+.7*math.exp(-((x+900)/420)**2-((y-1200)/420)**2);h=random.uniform(18,62)+core*random.uniform(30,310)*(random.random()**.7)
        if d<330:h=min(h,random.uniform(40,88)) if abs(math.atan2(x,y))<.9 else random.uniform(50,150)
        a,b=random.uniform(26,46),random.uniform(26,46);i=random.randrange(14);B(x,y,0,a,b,h,0,i);n+=1
        if h>85:
            if random.random()<.6:B(x,y,h,a*.72,b*.72,random.uniform(8,34),0,i)
            if random.random()<.5:q=random.uniform(16,46);B(x,y,h,1.1,1.1,q+30,0,3);o=bpy.data.objects.new('r',rc);bpy.context.collection.objects.link(o);o.location=(x,y,h+q+30);o.scale=(2.4,2.4,2.4)
        for _ in range(3):B(x+random.uniform(-.3,.3)*a,y+random.uniform(-.3,.3)*b,h,random.uniform(3,9),random.uniform(3,9),random.uniform(2,5),0,random.choice([1,3,5]))
# ground with roads
g=bpy.data.materials.new('g');g.use_nodes=True;q,l=nodes(g);bs=q['Principled BSDF'];bs.inputs['Base Color'].default_value=(.035,.036,.04,1);bs.inputs['Roughness'].default_value=.8;bpy.ops.mesh.primitive_plane_add(size=16000);bpy.context.object.data.materials.append(g)
car=[]
for nm,c in(('w',(1,.86,.62)),('t',(1,.07,.03)),('s',(1,.60,.26))):
    m=bpy.data.materials.new(nm);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value={'night':16,'sunset':11,'morning':.0}[k];e=cube.copy();e.materials.append(m);car.append(e)
def P(e,x,y,z,s):o=bpy.data.objects.new('p',e);bpy.context.collection.objects.link(o);o.location=(x,y,z);o.scale=(s,s,s*.6)
for gx in range(-46,47):
    X=(gx+.5)*step
    for y in range(-300,2300,46):
        if abs(X)<1900:P(car[2],X+9,y,9,1.5)
        if random.random()<.55 and abs(X)<1300 and y<1500:P(car[0],X-3,y+random.uniform(0,40),1,1.7);P(car[1],X+3,y+random.uniform(0,40),1,1.5)
for gy in range(1,40):
    Y=(gy+.5)*step
    for x in range(-1900,1900,46):
        P(car[2],x,Y+9,9,1.5)
        if random.random()<.5 and Y<1500:P(car[random.randrange(2)],x+random.uniform(0,40),Y+random.choice([-3,3]),1,1.6)
# hills on the horizon
import numpy as np
v=[];f=[];N_=160
for i in range(N_):
    t=math.pi*(i/(N_-1))*1.1-.15;R=6200;h=90+150*(math.sin(t*5.1)+1)*.5+70*math.sin(t*13+1)+35*math.sin(t*31);v+=[(R*math.cos(t),R*math.sin(t),-10),(R*math.cos(t)*1.02,R*math.sin(t)*1.02,h)]
    if i:f.append([2*i-2,2*i,2*i+1,2*i-1])
hm=bpy.data.meshes.new('h');hm.from_pydata(v,[],f);ho=bpy.data.objects.new('h',hm);bpy.context.collection.objects.link(ho);hm.materials.append(g)
# sky by height, with haze that also covers the far city
SK={'sunset':[(0,(1.0,.36,.13)),(.05,(.98,.42,.20)),(.14,(.62,.33,.30)),(.32,(.20,.19,.32)),(1,(.035,.055,.15))],'night':[(0,(.075,.070,.095)),(.08,(.040,.046,.080)),(.35,(.010,.014,.034)),(1,(.003,.005,.014))],'morning':[(0,(.80,.80,.80)),(.08,(.66,.76,.86)),(.35,(.32,.52,.78)),(1,(.10,.26,.58))]}[k]
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;q,l=w.node_tree.nodes,w.node_tree.links;bg=q['Background'];tc=q.new('ShaderNodeTexCoord');sp=q.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sp.inputs[0]);cr=q.new('ShaderNodeValToRGB');l.new(sp.outputs[2],cr.inputs[0]);e=cr.color_ramp
e.elements[0].position,e.elements[0].color=SK[0][0],(*SK[0][1],1);e.elements[1].position,e.elements[1].color=SK[-1][0],(*SK[-1][1],1)
for p,c in SK[1:-1]:e.elements.new(p).color=(*c,1)
nz=q.new('ShaderNodeTexNoise');mp=q.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.4,1.4,11);l.new(tc.outputs['Generated'],mp.inputs[0]);l.new(mp.outputs[0],nz.inputs['Vector']);nz.inputs['Scale'].default_value=1.7;nz.inputs['Detail'].default_value=9;nz.inputs['Roughness'].default_value=.58;c2=q.new('ShaderNodeValToRGB');c2.color_ramp.elements[0].position=.50;c2.color_ramp.elements[1].position=.74;l.new(nz.outputs[0],c2.inputs[0]);mx=q.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[7].default_value={'sunset':(1.0,.40,.26,1),'night':(.040,.042,.062,1),'morning':(.98,.96,.94,1)}[k];ml=q.new('ShaderNodeMath');ml.operation='MULTIPLY';ml.inputs[1].default_value=.62;l.new(c2.outputs[0],ml.inputs[0]);l.new(ml.outputs[0],mx.inputs[0]);l.new(cr.outputs[0],mx.inputs[6]);l.new(mx.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=1
s=bpy.data.lights.new('s','SUN');s.energy={'sunset':3.2,'night':.10,'morning':3.4}[k];s.color={'sunset':(1,.50,.24),'night':(.6,.7,1),'morning':(1,.93,.82)}[k];s.angle=.02;so=bpy.data.objects.new('s',s);bpy.context.collection.objects.link(so);so.rotation_euler=(math.radians(-80 if k=='sunset' else -52),0,math.radians(48))
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(co);sc.camera=co;co.location=(0,0,H);co.rotation_euler=(math.pi/2,0,0);c.type='PANO';c.clip_end=20000
c.panorama_type='EQUIRECTANGULAR';c.longitude_min,c.longitude_max=-math.pi/2,math.pi/2;c.latitude_min,c.latitude_max=math.radians(-34),math.radians(30)
# aerial haze through the distance pass
r=sc.render
for m in bpy.data.materials:
    if m.name=='red':continue
    q,l=nodes(m);o=[x for x in q if x.type=='OUTPUT_MATERIAL'][0];src=o.inputs[0].links[0].from_socket;lp=q.new('ShaderNodeLightPath');a=q.new('ShaderNodeMath');a.operation='MULTIPLY';a.inputs[1].default_value=-1/{'sunset':2300,'night':3600,'morning':2700}[k];b=q.new('ShaderNodeMath');b.operation='EXPONENT';d=q.new('ShaderNodeMath');d.operation='SUBTRACT';d.inputs[0].default_value=1;e=q.new('ShaderNodeEmission');e.inputs[0].default_value=(*{'sunset':(.80,.36,.22),'night':(.045,.045,.068),'morning':(.70,.75,.80)}[k],1);x=q.new('ShaderNodeMixShader')
    l.new(lp.outputs['Ray Length'],a.inputs[0]);l.new(a.outputs[0],b.inputs[0]);l.new(b.outputs[0],d.inputs[1]);l.new(d.outputs[0],x.inputs[0]);l.new(src,x.inputs[1]);l.new(e.outputs[0],x.inputs[2]);l.new(x.outputs[0],o.inputs[0])
r.dither_intensity=0;r.resolution_x=W;r.resolution_y=round(W*64/180);sc.view_settings.view_transform='Standard';r.image_settings.file_format='HDR';r.filepath=f'/tmp/map/city_{k}.hdr';t=time.time();print('objs',len(bpy.data.objects));bpy.ops.render.render(write_still=True);print(k,'render',time.time()-t)
