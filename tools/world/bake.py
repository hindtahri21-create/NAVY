import bpy,sys,json,math,numpy as np,time
g=sys.argv[1];N=int(sys.argv[2]);S=int(sys.argv[3])
bpy.ops.wm.open_mainfile(filepath='/tmp/map/map.blend');sc=bpy.context.scene;o=bpy.data.objects['map'];sc.render.engine='CYCLES';cy=sc.cycles;cy.samples=S;cy.use_adaptive_sampling=False;cy.max_bounces=5;cy.diffuse_bounces=5;cy.sample_clamp_indirect=4;cy.caustics_reflective=cy.caustics_refractive=False
w=bpy.data.worlds.new('w');sc.world=w;w.color=(0,0,0)
def L(kind,p,e,col=(1,1,1),size=None,rot=None,rad=.05):
    d=bpy.data.lights.new('l',kind);d.energy=e;d.color=col;q=bpy.data.objects.new('l',d);bpy.context.collection.objects.link(q);q.location=(p[0],-p[2],p[1])
    if kind=='AREA':d.shape='RECTANGLE';d.size,d.size_y=size
    elif kind=='POINT':d.shadow_soft_size=rad
    if rot:q.rotation_euler=rot
    return q
P=json.loads(sc['pend']);T=json.loads(sc['str'])
if g=='ceil':
    for x,z in T:L('AREA',(x,4.165,z),62,(1,.93,.84),(3.3,.06))
    L('AREA',(12.7,2.9,9.7),45,(1,.93,.84),(.05,2.9))
    for x in(11.28,13.35):L('AREA',(x,2.37,-3.9),22,(1,.95,.88),(.5,.12))
    for q in(-1,1):
        for z in(-5,0,5,10.4):L('SPOT',(q*13.4,4.5,z),70,(1,.92,.82)).data.spot_size=1.5
    L('AREA',(12.3,4.5,-1.6),40,(1,.94,.86),(4.6,.3),(math.radians(-18),0,0))
elif g=='lamp':
    for x,y,z in P:
        L('POINT',(x,y-.03,z),34,(1,.72,.44),rad=.05)
    L('POINT',(11,1.70,4.9),26,(1,.70,.42))
    L('AREA',(-13.45,2.09,-2.70),9,(1,.72,.44),(3.2,.02));L('AREA',(-12.94,.10,-2.25),3,(1,.72,.44),(4.4,.02))
    L('AREA',(0,.03,-2.57),5,(1,.70,.40),(17.3,.02),(math.pi/2,0,0));L('AREA',(15.50,3.42,2.1),9,(1,.7,.4),(.02,4.8),(0,math.pi/2,0))
    L('AREA',(0,.16,12.9),8,(1,.7,.4),(5.9,.02),(math.pi,0,0))
    for x in(11.28,13.35):
        q=L('SPOT',(x,4.3,-1.5),55,(1,.78,.54));q.data.spot_size=1.1;q.rotation_euler=(math.radians(24),0,0)
    for x in(4.6,6.15,7.7,0,-5.6):
        q=L('SPOT',(x,4.4,11.4),60,(1,.78,.54));q.data.spot_size=1.0;q.rotation_euler=(math.radians(-28),0,0)
    L('AREA',(15.4,1.75,9.7),14,(.5,.7,1),(1.24,2.2),(0,math.pi/2,0))
else:
    L('AREA',(0,2.5,-7.3),1500,(1,1,1),(33,4.6),(-math.pi/2,0,0))
    s=L('SUN',(0,5,-20),5.5,(1,.86,.70));s.data.angle=.03;s.rotation_euler=(math.radians(-68),0,math.radians(24))
im=bpy.data.images.new('b',N,N,alpha=False,float_buffer=True);im.colorspace_settings.name='Non-Color'
for m in o.data.materials:
    n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;m.node_tree.nodes.active=n
    if m.name in('strip','bulb','led','strip2'):pass
o.data.uv_layers.active=o.data.uv_layers['lm'];bpy.context.view_layer.objects.active=o;o.select_set(True)
b=sc.render.bake;b.use_pass_direct=b.use_pass_indirect=True;b.use_pass_color=False;b.margin=6;b.margin_type='EXTEND'
t=time.time();bpy.ops.object.bake(type='DIFFUSE');a=np.array(im.pixels[:],'f').reshape(N,N,4)[...,:3];np.save(f'/tmp/map/{g}.npy',a);print(g,time.time()-t,a.mean(),np.percentile(a,[50,90,99,99.9]))
