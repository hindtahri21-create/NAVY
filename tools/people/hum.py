import sys;sys.path.insert(0,'/tmp/cine')
import bpy,gzip,json,os
from human import *
D=os.path.expanduser('~/.config/blender/5.3/extensions/user_default/mpfb/data/targets/')
def target(p,n):
    d=np.zeros((n,3))
    for l in gzip.open(D+p,'rt'):
        q=l.split()
        if len(q)==4 and q[0].isdigit():
            i=int(q[0]);x,y,z=map(float,q[1:]);d[i]=(x*.1,-z*.1,y*.1)
    return d
def human(male,race=None,age=.45,weight=.48,muscle=None,rig=False):
    d=TargetService.get_default_macro_info_dict();d.update(gender=float(male),age=age,muscle=muscle or(.88 if male else .60),weight=weight,proportions=1.,height=.56 if male else .53,cupsize=.45,firmness=.75)
    d['race']={k:(1. if k==race else 0.) if race else 1/3 for k in('asian','caucasian','african')}
    b=HumanService.create_human(macro_detail_dict=d);TargetService.bake_targets(b)
    X=[('torso/torso-vshape-incr',.35 if male else .12),('torso/torso-muscle-pectoral-incr',.35 if male else 0),('torso/torso-muscle-dorsi-incr',.4 if male else .1),('stomach/stomach-tone-incr',.6 if male else .5),('stomach/stomach-pregnant-decr',.15)]
    for q in 'lr':X+=[(f'arms/{q}-upperarm-muscle-incr',.45 if male else .15),(f'arms/{q}-upperarm-shoulder-muscle-incr',.45 if male else 0),(f'arms/{q}-lowerarm-muscle-incr',.35 if male else .1),(f'legs/{q}-upperleg-muscle-incr',.2),(f'legs/{q}-lowerleg-muscle-incr',.2)]
    E=np.zeros((len(b.data.vertices),3))
    for p,k in X:
        if os.path.exists(D+p+'.target.gz'):E+=target(p+'.target.gz',len(E))*k
        else:print('no target',p)
    for i,x in enumerate(b.data.vertices):x.co=Vector(x.co)+Vector(E[i])
    if rig:r=HumanService.add_builtin_rig(b,'game_engine');return b,r
    v=np.array([x.co[:] for x in b.data.vertices]);bpy.data.objects.remove(b);return v
