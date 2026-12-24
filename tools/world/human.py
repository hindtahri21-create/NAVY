import bpy,addon_utils,math,random,numpy as np
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
import logging,io,contextlib
addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

def mat(name,color,rough=.6,sss=0,bump=0,bscale=200,sheen=0,metal=0,emit=0,coat=0,wrink=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if sss:b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=(.012,.004,.002);b.inputs['Subsurface Scale'].default_value=1
    if sheen:b.inputs['Sheen Weight'].default_value=sheen;b.inputs['Sheen Roughness'].default_value=.4
    if coat:b.inputs['Coat Weight'].default_value=coat
    if emit:b.inputs['Emission Color'].default_value=(*color,1);b.inputs['Emission Strength'].default_value=emit
    prev=None
    for sc,st,dist in ((bscale,bump,.001),(9,wrink,.02)):
        if st:
            t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=sc;t.inputs['Detail'].default_value=4
            c=n.new('ShaderNodeTexCoord');l.new(c.outputs['Object'],t.inputs['Vector'])
            u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=st;u.inputs['Distance'].default_value=dist;l.new(t.outputs['Fac'],u.inputs['Height'])
            if prev:l.new(prev.outputs[0],u.inputs['Normal'])
            l.new(u.outputs[0],b.inputs['Normal']);prev=u
    return m

def mesh_obj(name,v,f,m,smooth=True,sub=0,solid=0,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(x) for x in v],[],[tuple(x) for x in f]);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if solid:
        s=o.modifiers.new('s','SOLIDIFY');s.thickness=solid;s.offset=1
    if sub:
        s=o.modifiers.new('ss','SUBSURF');s.levels=sub;s.render_levels=sub
    return o

def sub(v,f,keep):
    """faces whose vertices are all kept, reindexed"""
    fs=[x for x in f if all(keep[i] for i in x)];ids=sorted({i for x in fs for i in x});mp={a:b for b,a in enumerate(ids)}
    return v[ids],[[mp[i] for i in x] for x in fs],ids

def normals(v,f):
    n=np.zeros_like(v)
    for x in f:
        a=np.cross(v[x[1]]-v[x[0]],v[x[-1]]-v[x[0]])
        for i in x:n[i]+=a
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)

def lap(v,f,it,k=.5,fix=None):
    e=set()
    for x in f:
        for a,b in zip(x,list(x[1:])+[x[0]]):e.add((min(a,b),max(a,b)))
    e=np.array(list(e));v=v.copy();c=np.bincount(e.ravel(),minlength=len(v))[:,None]
    for _ in range(it):
        s=np.zeros_like(v);np.add.at(s,e[:,0],v[e[:,1]]);np.add.at(s,e[:,1],v[e[:,0]])
        w=v+k*(s/np.maximum(c,1)-v)
        if fix is not None:w[fix]=v[fix]
        v=w
    return v

SKIN={'light':(.62,.37,.26),'fair':(.68,.43,.32),'olive':(.47,.27,.17),'tan':(.36,.19,.11),'brown':(.19,.09,.05),'dark':(.09,.042,.025)}
HAIR={'black':(.006,.005,.005),'dark':(.018,.010,.006),'brown':(.05,.024,.011),'auburn':(.10,.032,.012),'blond':(.30,.17,.07),'grey':(.25,.25,.26)}

def person(s,loc,rot,hands,seat=.50,lean=.10,look=(0,0),stand=False,seed=0):
    """s: spec dict; loc on floor below the pelvis; hands: two points in local space (x,y,z), facing -Y"""
    rng=random.Random(seed);male=s['g']=='m'
    d=TargetService.get_default_macro_info_dict();r=s.get('race','caucasian')
    d.update(gender=1. if male else 0.,age=s.get('age',.5),muscle=.55 if male else .45,weight=s.get('weight',.45),proportions=.75,height=.55 if male else .5,cupsize=.4,firmness=.6)
    d['race']={k:(.84 if k==r else .08) for k in('asian','caucasian','african')}
    b=HumanService.create_human(macro_detail_dict=d)
    names=['head/head-oval','head/head-square','nose/nose-scale-horiz-decr','nose/nose-scale-horiz-incr','chin/chin-width-decr','chin/chin-width-incr','cheek/l-cheek-bones-incr','mouth/mouth-scale-horiz-incr']
    TargetService.bake_targets(b)
    rig=HumanService.add_builtin_rig(b,'game_engine')
    for m in list(b.modifiers):
        if m.type!='ARMATURE':b.modifiers.remove(m)
    me=b.data;nv=len(me.vertices);v0=np.array([x.co[:] for x in me.vertices]);F=[list(p.vertices) for p in me.polygons]
    gi={g.index:g.name for g in b.vertex_groups};grp={}
    for x in me.vertices:
        for g in x.groups:
            if g.weight>.3:grp.setdefault(gi[g.group],set()).add(x.index)
    has=lambda n:np.array([i in grp.get(n,()) for i in range(nv)])
    J={x.name:np.array(x.head_local) for x in rig.data.bones}
    # pose
    bpy.context.view_layer.objects.active=rig;pb=rig.pose.bones;off=0 if stand else seat+.06-J['pelvis'][2]
    M=Matrix.Translation((loc[0],loc[1],loc[2]))@Matrix.Rotation(rot,4,'Z');rig.matrix_world=M@Matrix.Translation((0,0,off))
    def turn(n,ax,a):
        p=pb[n];R=p.bone.matrix_local.to_3x3();q=(R.inverted()@Matrix.Rotation(a,3,ax)@R).to_quaternion();p.rotation_mode='QUATERNION';p.rotation_quaternion=q@p.rotation_quaternion
    for n in('spine_01','spine_02','spine_03'):turn(n,'X',lean/3+ (0))
    turn('neck_01','X',.10-lean*.5+look[1]*.5);turn('head','X',look[1]*.5);turn('neck_01','Z',look[0]*.5);turn('head','Z',look[0]*.5)
    emp=[]
    def ik(bone,tgt,pole,chain=2,ang=0):
        e=bpy.data.objects.new('t',None);p=bpy.data.objects.new('p',None)
        for o,q in((e,tgt),(p,pole)):bpy.context.collection.objects.link(o);o.location=M@Vector(q);emp.append(o)
        c=pb[bone].constraints.new('IK');c.target=e;c.chain_count=chain;c.iterations=60
        c.pole_target=p;c.pole_angle=ang
        return c
    cs=[]
    for sd,x in(('l',1),('r',-1)):
        h=hands[0 if x>0 else 1];cs.append((ik('lowerarm_'+sd,h,(x*.75,.35,h[2]-.1)),'upperarm_'+sd,Vector((x*.75,.35,h[2]-.1))))
        if not stand:
            cs.append((ik('calf_'+sd,(x*.13,-.42,.09),(x*.16,-1.6,.75)),'thigh_'+sd,Vector((x*.16,-1.6,.75))))
        for fn in('index','middle','ring','pinky'):
            for k,a in(('01',.25),('02',.45),('03',.3)):turn(f'{fn}_{k}_{sd}','X',a*.5)
    # choose the pole angle that really points at the pole
    for c,up,pole in cs:
        best=None
        for a in range(0,360,15):
            c.pole_angle=math.radians(a-180);bpy.context.view_layer.update()
            mid=rig.matrix_world@pb[up].tail;dd=(M.inverted()@mid-pole).length
            if best is None or dd<best[0]:best=(dd,c.pole_angle)
        c.pole_angle=best[1]
    # hands flat
    bpy.context.view_layer.update()
    for sd in'lr':
        p=pb['hand_'+sd];mw=rig.matrix_world@p.matrix;dv=(M.to_3x3()@Vector((-.12 if sd=='l' else .12,-1,-.12))).normalized()
        q=(mw.to_3x3()@Vector((0,1,0))).rotation_difference(dv);R=q.to_matrix().to_4x4();t=mw.translation.copy()
        p.matrix=rig.matrix_world.inverted()@(Matrix.Translation(t)@R@Matrix.Translation(-t)@mw)
    dg=bpy.context.evaluated_depsgraph_get();dg.update();ev=b.evaluated_get(dg).to_mesh();v=np.array([b.matrix_world@x.co for x in ev.vertices]);b.evaluated_get(dg).to_mesh_clear()
    hm=np.array(rig.matrix_world@pb['head'].matrix@pb['head'].bone.matrix_local.inverted())
    toworld=lambda p:(hm[:3,:3]@np.asarray(p).T).T+hm[:3,3]
    body=has('body');tights=has('helper-tights');z=v0[:,2];neck=J['neck_01'][2];waist=J['spine_01'][2];armx=abs(J['hand_l'][0])
    out=[];sk=SKIN[s.get('skin','fair')]
    # skin colour with redness on lips, nose, cheeks, plus brows and beard, painted per vertex
    ly=has('helper-l-eye');ry=has('helper-r-eye');ec=(v0[ly].mean(0)+v0[ry].mean(0))/2;top=v0[body][:,2].max();yf=v0[body&(z>ec[2]-.08)][:,1].min();yb=v0[body&(z>ec[2])][:,1].max()
    keep=body&((z>neck-.02)|(np.abs(v0[:,0])>armx-.035)|(z<.05));bv,bf,ids=sub(v,F,keep)
    skin=mat('skin',sk,.46,sss=.25,bump=.12,bscale=900)
    o=mesh_obj('body',bv,bf,skin,sub=2);out.append(o)
    ca=o.data.color_attributes.new('tint','FLOAT_COLOR','POINT');L0=v0[ids];hc=HAIR[s.get('hair','dark')]
    lipz=ec[2]-.068*(1 if male else .96)
    for i,p in enumerate(L0):
        c=np.array(sk);x,y,zz=p
        if zz>neck:
            fr=max(0,1-(y-yf)/.05)
            lip=math.exp(-((zz-lipz)/.0075)**2-(x/.021)**4)*(1 if y<yf+.035 else 0);c=c*(1-lip)+lip*c*np.array([.95,.5,.5] if not male else [.85,.62,.6])
            ck=math.exp(-(((abs(x)-.042)/.02)**2+((zz-(ec[2]-.035))/.02)**2))*fr*.35;c=c*(1-ck)+ck*c*np.array([1.15,.78,.74])
            if male and s.get('beard'):
                w=min(1,max(0,(ec[2]-.045-zz)/.012))*min(1,max(0,(zz-(ec[2]-.135))/.02))*min(1,max(0,(yf+.115-y)/.02))*(1-lip)
                c=c*(1-w*s['beard'])+np.array(hc)*1.5*w*s['beard']
        ca.data[i].color=(*c,1)
    nt=skin.node_tree;at=nt.nodes.new('ShaderNodeVertexColor');at.layer_name='tint';nt.links.new(at.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    # eyes
    for g in(ly,ry):
        a,f,ids=sub(v,F,g);L=v0[ids];c=(L.max(0)+L.min(0))/2;R=(L[:,2].max()-L[:,2].min())/2
        em=mat('eye',(.75,.72,.68),.06,coat=1);eo=mesh_obj('eye',a,f,em,sub=1);at=eo.data.color_attributes.new('tint','FLOAT_COLOR','POINT')
        # pixel-exact iris from an object-space coordinate attribute
        q=eo.data.attributes.new('e','FLOAT_VECTOR','POINT')
        for i,p in enumerate((L-c)/R):q.data[i].vector=p
        nt=em.node_tree;A=nt.nodes.new('ShaderNodeAttribute');A.attribute_name='e';S=nt.nodes.new('ShaderNodeVectorMath');S.operation='DISTANCE';S.inputs[1].default_value=(0,-1,0)
        cr=nt.nodes.new('ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.0;e[0].color=(.003,.003,.003,1);e[1].position=1;e[1].color=(.62,.57,.53,1)
        for ps,co in((.19,(.003,.003,.003)),(.22,s.get('iris',(.07,.03,.012))),(.44,s.get('iris',(.07,.03,.012))),(.5,(.01,.008,.006)),(.55,(.62,.57,.53))):
            k=e.new(ps);k.color=(*co,1)
        nt.links.new(A.outputs['Vector'],S.inputs[0]);nt.links.new(S.outputs['Value'],cr.inputs[0]);nt.links.new(cr.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']);out.append(eo)
    lm=mat('lash',(.004,.003,.003),.7)
    for g in('helper-l-eyelashes-1','helper-l-eyelashes-2','helper-r-eyelashes-1','helper-r-eyelashes-2'):
        a,f,_=sub(v,F,has(g))
        if len(f):out.append(mesh_obj('lash',a,f,lm))
    # clothes grown from the body-suit helper
    ta,tf,ti=sub(v,F,tights);T0=v0[ti];ax=np.abs(T0[:,0]);tz=T0[:,2]
    def cloth(name,keep,offset,m,smooth=6,solid=.004,flare=None):
        sm=lap(ta,tf,smooth,.5);n=normals(sm,tf);w=sm+n*(offset if flare is None else (offset+flare)[:,None])
        a,f,_=sub(w,tf,keep);
        if len(f):out.append(mesh_obj(name,a,f,m,sub=2,solid=solid))
    front=normals(T0,tf)[:,1]<.25;hz=J['hand_l'][0]
    col=s.get('top',(.02,.03,.06));shirt=s.get('shirt',(.75,.76,.78));fab=mat('jacket',col,.75,bump=.25,bscale=700,sheen=.25,wrink=.55);sm_=mat('shirt',shirt,.6,bump=.1,bscale=900,sheen=.1,wrink=.45)
    cloth('pants',(tz<waist+.03)&(ax<.32),.012,mat('pants',s.get('pants',(.015,.017,.022)),.8,sheen=.2,wrink=.5),4)
    ntop=neck+.035
    if s.get('jacket',True):
        cloth('shirt',(tz>waist-.02)&(ax<hz-.02)&(tz<ntop+.05),.006,sm_,3,.002)
        vee=front&(ax<np.clip((tz-(waist+.12))*.27,0,.085)*(1 if male else 1.05))&(tz>waist+.12)
        cloth('jacket',(tz>J['pelvis'][2]-.06)&(ax<hz-.035)&(tz<neck+.005)&~vee,.017,fab,7,.006,flare=np.where(tz<waist,.008,.0))
    else:
        cloth('top',(tz>J['pelvis'][2]-.03)&(ax<hz-.03)&(tz<ntop+(.03 if s.get('high') else 0)),.012,fab,5,.004)
    bv=BVHTree.FromPolygons([tuple(x) for x in ta],tf)
    # hair
    H=v0[body];hv,hf,hi=sub(v,F,body&(z>neck-.03));h0=v0[hi];bvh=BVHTree.FromPolygons([tuple(x) for x in hv],hf)
    t=(h0[:,2]-ec[2])/(top-ec[2]);sy=(h0[:,1]-yf)/(yb-yf)
    line=np.interp(sy,[0,.22,.36,.45,.52,.60,.72,1],[9,.64,.56,.28,.05,-.30,-.62,-.78]);ear=(np.abs(h0[:,0])>.071)&(t<.12)
    scalp=(t>line)&~ear;st=s.get('style','short')
    fs=[x for x in hf if all(scalp[i] for i in x)];hm_=bpy.data.materials.new('hair');hm_.use_nodes=True;nt=hm_.node_tree;nt.nodes.clear()
    ho=nt.nodes.new('ShaderNodeOutputMaterial');hb=nt.nodes.new('ShaderNodeBsdfHairPrincipled');hb.parametrization='COLOR';hb.inputs['Color'].default_value=(*[min(1,c**.55) for c in hc],1);hb.inputs['Roughness'].default_value=.33;hb.inputs['Radial Roughness'].default_value=.45;[setattr(q,'default_value',.15) for q in hb.inputs if q.name=='Random Roughness'];nt.links.new(hb.outputs[0],ho.inputs[0])
    def curves(P,rad):
        """P: n x k x 3"""
        n,k,_=P.shape;c=bpy.data.hair_curves.new('hair');c.add_curves([k]*n);c.attributes['position'].data.foreach_set('vector',P.astype('f').ravel()) if 'position' in c.attributes else c.points.foreach_set('position',P.astype('f').ravel())
        ra=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT');ra.data.foreach_set('value',np.tile(np.linspace(1,.25,k)*rad,n).astype('f'));c.materials.append(hm_)
        o=bpy.data.objects.new('hair',c);bpy.context.collection.objects.link(o);out.append(o)
    nr=np.random.default_rng(seed)
    if st=='hijab':
        # a scarf: smooth shell around head and neck with an oval opening for the face
        g=has('helper-hair');z0=neck-.045
        face=(h0[:,2]<ec[2]+.052)&(h0[:,2]>ec[2]-.118)&(h0[:,1]<yf+.075)&(((h0[:,0]/.064)**2+((h0[:,2]-ec[2]+.033)/.092)**2)<1)
        sm=lap(hv,hf,14,.5);n=normals(sm,hf);a,f,_=sub(sm+n*.013,hf,~face);out.append(mesh_obj('hijab',a,f,mat('hijab',s.get('scarf',(.3,.2,.17)),.8,bump=.15,bscale=600,sheen=.4,wrink=.9),sub=2,solid=.005))
        kk=(tz>J['spine_03'][2]+.10)&(ax<.155);cloth('scarf',kk,.030,out[-1].data.materials[0],16,.008)
    else:
        n=9000 if st=='short' else 12000;tri=[(x[0],x[i],x[i+1]) for x in fs for i in range(1,len(x)-1)];tri=np.array(tri);A,B,C=hv[tri[:,0]],hv[tri[:,1]],hv[tri[:,2]];ar=np.linalg.norm(np.cross(B-A,C-A),axis=1);ix=nr.choice(len(tri),n,p=ar/ar.sum())
        u=nr.random((n,2));fl=u.sum(1)>1;u[fl]=1-u[fl];R=A[ix]+(B-A)[ix]*u[:,:1]+(C-A)[ix]*u[:,1:];nn=np.cross(B-A,C-A)[ix];nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
        T=tri[ix];r0=h0[T[:,0]]*(1-u.sum(1))[:,None]+h0[T[:,1]]*u[:,:1]+h0[T[:,2]]*u[:,1:];rt=(r0[:,2]-ec[2])/(top-ec[2]);part=.022 if seed%2 else -.022
        Rm=hm[:3,:3];side=np.sign(r0[:,0]-part);side[side==0]=1
        if st=='short':
            k=6;ln=np.interp(rt,[-.7,0,.35,.8,1],[.006,.010,.02,.045,.05])*s.get('len',1)*(1+.25*nr.random(n));back=np.array([0,1,0]);D=np.stack([side*.55,.75*np.ones(n)-(.6*(r0[:,1]<yf+.05)),np.where(rt>.55,.35,-.75)],1)
        else:
            k=16;ln=np.full(n,.36 if st=='long' else .22)*s.get('len',1)*(.85+.3*nr.random(n));D=np.stack([side*.95,.55*np.ones(n),-.25*np.ones(n)],1)
        clump=nr.normal(0,.10,(n,3));D=(Rm@D.T).T+clump;D/=np.linalg.norm(D,axis=1,keepdims=True);P=np.zeros((n,k,3));P[:,0]=R-nn*.001;cur=R.copy();stp=ln/(k-1);lift=(.010 if st=='short' else .013)*(.25+nr.random(n))
        clo=None
        if st!='short':
            sm=lap(ta,tf,7,.5);clo=BVHTree.FromPolygons([tuple(x) for x in sm+normals(sm,tf)*.026],tf)
        bun=st=='bun'
        if bun:
            bc=toworld([0,yb+.022,ec[2]+.02]);ln=np.linalg.norm(R-bc,axis=1)*1.25;stp=ln/(k-1)
        for j in range(1,k):
            if st=='short':dd=D+nn*(.55 if j<3 else 0)
            elif bun:dd=bc-cur;dd/=np.linalg.norm(dd,axis=1,keepdims=True)+1e-9;dd=dd+clump*.3
            else:
                g=min(1,j/5);dd=D*(1-g)+np.array([0,0,-1.])*g+clump*.25
            dd/=np.linalg.norm(dd,axis=1,keepdims=True)+1e-9;cur=cur+dd*stp[:,None]
            for q in range(n):
                p,nm,_,ds=bvh.find_nearest(Vector(cur[q]))
                if p is not None:
                    want=lift[q]*min(1,j/2)
                    inside=(Vector(cur[q])-p).dot(nm)
                    if inside<want and ds<.06:cur[q]=np.array(p+nm*want)
                if clo and j>4:
                    p,nm,_,ds=clo.find_nearest(Vector(cur[q]))
                    if p is not None and ds<.05 and (Vector(cur[q])-p).dot(nm)<.004:cur[q]=np.array(p+nm*(.004+.008*lift[q]/.016))
            P[:,j]=cur
        curves(P,.00016 if st=='short' else .00021)
        cap=normals(hv,hf);cm=mat('cap',tuple(c*.8 for c in hc),.8);a,f,_=sub(hv+cap*.0012,hf,scalp);out.append(mesh_obj('cap',a,f,cm,sub=2))
        if bun:
            bn=2500;q=nr.normal(size=(bn,3));q/=np.linalg.norm(q,axis=1,keepdims=True);ax2=nr.normal([0,1,.4],.35,(bn,3));ax2/=np.linalg.norm(ax2,axis=1,keepdims=True);t1=np.cross(ax2,q);t1/=np.linalg.norm(t1,axis=1,keepdims=True)+1e-9;t2=np.cross(ax2,t1);an=np.linspace(0,2.2,10)
            P=np.stack([bc+(t1*math.cos(a)+t2*math.sin(a))*(.030+.004*nr.random((bn,1)))+ax2*(nr.random((bn,1))-.5)*.02 for a in an],1);curves(P,.0002)
    # brows
    bn=260;PP=[]
    for sg in(1,-1):
        for _ in range(bn):
            a=nr.random();x=.015+a*.036;zz=ec[2]+.0215+.007*math.sin(a*2.3)-.004*a**3+nr.normal(0,.0016*(1.3-a) if male else .001);w=toworld([sg*x,yf-.05,zz]);dv=toworld([sg*x,yf+.05,zz])-w;h=bvh.ray_cast(Vector(w),Vector(dv))
            if h[0] is None:continue
            p=np.array(h[0]);nm=np.array(h[1]);d1=Rm_=hm[:3,:3]@np.array([sg*.9,0,.45*(1-a*1.6)]);PP.append([p,p+nm*.0012+d1*.003,p+nm*.0014+d1*.0065])
    curves(np.array(PP),.00013 if male else .0001)
    if s.get('tie') and s.get('jacket',True):
        inv=M.inverted();pts=[];sm=lap(ta,tf,3,.5);sh=BVHTree.FromPolygons([tuple(x) for x in sm+normals(sm,tf)*.0095],tf);tv=[];tff=[]
        zs=np.linspace(neck+.028,waist+.10,14)
        # follow the shirt front in the posed body: nearest rest-pose centre vertices
        cen=[i for i in range(len(T0)) if ax[i]<.012 and front[i] and waist<tz[i]<neck+.05];cen.sort(key=lambda i:-tz[i]);line=[Vector(ta[i]) for i in cen]
        fwd=M.to_3x3()@Vector((0,-1,0));right=M.to_3x3()@Vector((1,0,0));wd=np.interp(np.linspace(0,1,len(line)),[0,.08,.14,1],[.018,.013,.017,.036])
        for c,wi in zip(line,wd):
            for sx in(-1,0,1):tv.append(c+fwd*(.0155+(.003 if sx==0 else 0))+right*sx*wi)
        for i in range(len(line)-1):
            for k in(0,1):tff.append([i*3+k,i*3+k+1,i*3+k+4,i*3+k+3])
        if len(tff):out.append(mesh_obj('tie',tv,tff,mat('tie',s['tie'],.45,sheen=.3,bump=.2,bscale=900),sub=2,solid=.003))
    for e in emp:bpy.data.objects.remove(e)
    bpy.data.objects.remove(b);bpy.data.objects.remove(rig)
    return out,np.array(toworld([0,yf,ec[2]]))
