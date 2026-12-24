import sys;sys.path.insert(0,'/tmp/cine')
import bpy,gzip,json,os
from human import *
D=os.path.expanduser('~/.config/blender/5.3/extensions/user_default/mpfb/data/targets/')
OUT=os.environ.get('OUT','/tmp/cine/out');os.makedirs(OUT,exist_ok=True)
def target(p,n):
    d=np.zeros((n,3))
    for l in gzip.open(D+p,'rt'):
        q=l.split()
        if len(q)==4 and q[0].isdigit():
            i=int(q[0]);x,y,z=map(float,q[1:]);d[i]=(x*.1,-z*.1,y*.1)
    return d
def human(male,race=None,age=.45,weight=.48,muscle=None,rig=False):
    d=TargetService.get_default_macro_info_dict();d.update(gender=float(male),age=age,muscle=muscle or(.88 if male else .74),weight=weight,proportions=1.,height=.56 if male else .53,cupsize=.45,firmness=.75)
    d['race']={k:(1. if k==race else 0.) if race else 1/3 for k in('asian','caucasian','african')}
    b=HumanService.create_human(macro_detail_dict=d);TargetService.bake_targets(b)
    X=[('torso/torso-vshape-incr',.35 if male else .12),('torso/torso-muscle-pectoral-incr',.35 if male else 0),('torso/torso-muscle-dorsi-incr',.4 if male else .1),('stomach/stomach-tone-incr',.6 if male else .5),('stomach/stomach-pregnant-decr',.15)]
    for q in 'lr':X+=[(f'arms/{q}-upperarm-muscle-incr',.45 if male else .15),(f'arms/{q}-upperarm-shoulder-muscle-incr',.45 if male else .18),(f'arms/{q}-lowerarm-muscle-incr',.35 if male else .1),(f'legs/{q}-upperleg-muscle-incr',.2),(f'legs/{q}-lowerleg-muscle-incr',.2)]
    E=np.zeros((len(b.data.vertices),3))
    for p,k in X:
        if os.path.exists(D+p+'.target.gz'):E+=target(p+'.target.gz',len(E))*k
        else:print('no target',p)
    for i,x in enumerate(b.data.vertices):x.co=Vector(x.co)+Vector(E[i])
    if rig:r=HumanService.add_builtin_rig(b,'game_engine');return b,r
    v=np.array([x.co[:] for x in b.data.vertices]);bpy.data.objects.remove(b);return v
blob=bytearray();head={}
def put(a,t):
    a=np.asarray(a);a=np.ascontiguousarray(a.astype({'i16':'<i2','u16':'<u2','u8':'u1','f32':'<f4'}[t]))
    while len(blob)%4:blob.append(0)
    o=len(blob);blob.extend(a.tobytes());return [o,a.size,t]
MS=4000. # int16 units per metre: 0.25 mm
def export(male):
    b,rig=human(male,'caucasian',rig=True);bones=[x for x in rig.data.bones];bi={x.name:i for i,x in enumerate(bones)}
    v0=np.array([x.co[:] for x in b.data.vertices]);nv=len(v0);F=[list(p.vertices) for p in b.data.polygons];gn={g.index:g.name for g in b.vertex_groups}
    W=np.zeros((nv,len(bones)));grp={}
    for x in b.data.vertices:
        for g in x.groups:
            n=gn[g.group]
            if n in bi:W[x.index,bi[n]]=g.weight
            elif g.weight>.3:grp.setdefault(n,set()).add(x.index)
    W/=np.maximum(W.sum(1,keepdims=True),1e-6)
    # fingers/toes stay; uv
    has=lambda n:np.array([i in grp.get(n,()) for i in range(nv)])
    uvl=b.data.uv_layers[0].data;uv=np.zeros((nv,2))
    for p in b.data.polygons:
        for li,vi in zip(p.loop_indices,p.vertices):uv[vi]=uvl[li].uv[:]
    J={x.name:np.array(x.head_local) for x in bones};neck=J['neck_01'][2];waist=J['spine_01'][2]
    body=has('body');ly=has('helper-l-eye');ry=has('helper-r-eye');ec=(v0[ly].mean(0)+v0[ry].mean(0))/2;top=v0[body][:,2].max()
    yf=v0[body&(v0[:,2]>ec[2]-.08)][:,1].min();yb=v0[body&(v0[:,2]>ec[2])][:,1].max()
    # face-only identity shapes
    hm=np.clip((v0[:,2]-(neck+.015))/.05,0,1);hm=(hm*hm*(3-2*hm))[:,None]
    morph={}
    for n,a in dict(african=dict(race='african'),asian=dict(race='asian'),older=dict(race='caucasian',age=.78),full=dict(race='caucasian',weight=.85)).items():
        w=human(male,**a);e2=(w[ly].mean(0)+w[ry].mean(0))/2;morph[n]=(w-e2+ec-v0)*hm
    T=lambda *n:sum(target(x if '/' in x else 'expression/units/caucasian/'+x+'.target.gz',nv)*k for x,k in n)
    morph['smile']=T(('mouth-corner-puller',.9),('mouth-part-later',.25),('eye-left-slit',.3),('eye-right-slit',.3))
    morph['laugh']=T(('mouth-corner-puller',1),('mouth-open',.55),('mouth-upward-retraction',.4),('eye-left-slit',.6),('eye-right-slit',.6))
    morph['open']=T(('mouth-open',.8));morph['up']=T(('eyebrows-left-up',1),('eyebrows-right-up',1),('eye-left-opened-up',.6),('eye-right-opened-up',.6))
    morph['angry']=T(('eyebrows-left-down',1),('eyebrows-right-down',1),('mouth-compression',.6),('mouth-depression',.3),('nose-compression',.5))
    morph['blink']=T(('eye-left-closure',1),('eye-right-closure',1))
    G=lambda *n:sum(target(x+'.target.gz',nv)*k for x,k in n)
    lr=lambda x,k:[(f'{x.split("/")[0]}/{q}-{x.split("/")[1]}',k) for q in 'lr']
    morph['jaw']=G(('head/head-square',.7),('chin/chin-width-incr',.6),('chin/chin-bones-incr',.7))
    morph['nose']=G(('nose/nose-scale-horiz-incr',.45),('nose/nose-scale-depth-incr',.5),('nose/nose-hump-incr',.45),('nose/nose-point-width-incr',.3))
    morph['lips']=G(('mouth/mouth-upperlip-volume-incr',.7),('mouth/mouth-lowerlip-volume-incr',.7),('mouth/mouth-upperlip-height-incr',.35),('mouth/mouth-lowerlip-height-incr',.35))
    morph['ridge']=G(('eyebrows/eyebrows-trans-forward',.7),('forehead/forehead-nubian-decr',.4),*lr('eyes/eye-push1-in',.5))
    morph['cheek']=G(*lr('cheek/cheek-bones-incr',.8),*lr('cheek/cheek-inner-decr',.6),*lr('cheek/cheek-volume-decr',.5))
    morph['long']=G(('head/head-scale-vert-incr',.45),('chin/chin-height-incr',.5))
    morph['lines']=G(('mouth/mouth-laugh-lines-in',.8),*lr('eyes/eye-bag-incr',.6),('mouth/mouth-dimples-in',.4))
    morph['ears']=G(*lr('ears/ear-wing-incr',.7),*lr('ears/ear-scale-incr',.35))
    # a slightly more defined base face than the neutral average
    names=list(morph);MM=np.stack([morph[n]*(hm if n not in('smile','laugh','open','up','angry','blink') else 1) for n in names]);parts={}
    def part(name,ids,V,f,sub_=0,attrs={},mo=True,fix=None,pre=None):
        """ids: source vertices for weights and morphs"""
        ids=np.asarray(ids);V=np.asarray(V,float);w=W[ids] if pre is None else pre[0];m=MM[:,ids] if mo else None;A={k:np.asarray(x,float) for k,x in attrs.items()};u=uv[ids] if pre is None else pre[1]
        for _ in range(sub_):
            V,f,w,m,A,u=refine(V,f,w,m,A,u)
        k=np.argsort(-w,1)[:,:4];wt=np.take_along_axis(w,k,1);wt/=wt.sum(1,keepdims=True);w8=np.round(wt*255).astype(int);w8[:,0]+=255-w8.sum(1)
        tri=[(x[0],x[i],x[i+1]) for x in f for i in range(1,len(x)-1)];N=normals(V,f)
        p=dict(n=len(V),pos=put(np.round(V*MS*4) if 0 else V,'f32'),nor=put(np.round(N*32767),'i16'),uv=put(u,'f32'),si=put(k,'u8'),sw=put(w8,'u8'),idx=put(np.array(tri).ravel(),'u16'))
        if mo:p['mo']={n:put(np.round(m[i]*MS*4),'i16') for i,n in enumerate(names) if np.abs(m[i]).max()>2e-4}
        for a,x in A.items():p['a_'+a]=put(x,'f32')
        parts[name]=p;print(name,len(V),len(tri))
    def refine(V,f,w,m,A,u):
        """one Catmull-Clark step carrying every attribute"""
        X=[V,w,u]+([m.transpose(1,0,2).reshape(len(V),-1)] if m is not None else [])+[A[k].reshape(len(V),-1) for k in A];sz=[x.shape[1] for x in X];Z=np.hstack(X);n=len(V)
        E={};ef={}
        for fi,x in enumerate(f):
            for a,c in zip(x,x[1:]+x[:1]):
                e=(min(a,c),max(a,c));E.setdefault(e,len(E));ef.setdefault(e,[]).append(fi)
        fp=np.array([Z[x].mean(0) for x in f]);ep=np.zeros((len(E),Z.shape[1]));edge={}
        for e,i in E.items():
            mid=(Z[e[0]]+Z[e[1]])/2
            if len(ef[e])==2:ep[i]=(mid*2+fp[ef[e][0]]+fp[ef[e][1]])/4
            else:
                ep[i]=mid
                for q in e:edge.setdefault(q,[]).append(mid)
        fs=np.zeros_like(Z);es=np.zeros_like(Z);c=np.zeros(n);ce=np.zeros(n)
        for x,p in zip(f,fp):
            for i in x:fs[i]+=p;c[i]+=1
        for e in E:
            mid=(Z[e[0]]+Z[e[1]])/2
            for i in e:es[i]+=mid;ce[i]+=1
        k=np.maximum(c,1)[:,None];Q=(fs/k+2*es/np.maximum(ce,1)[:,None]+(k-3)*Z)/k
        for i,l in edge.items():Q[i]=(Z[i]*2+sum(l))/(2+len(l))
        P=np.vstack([Q,ep,fp]);nf=[]
        for fi,x in enumerate(f):
            for j,a in enumerate(x):
                nx=x[(j+1)%len(x)];pv=x[j-1];nf.append([a,n+E[(min(a,nx),max(a,nx))],n+len(E)+fi,n+E[(min(a,pv),max(a,pv))]])
        o=[];s=0
        for q in sz:o.append(P[:,s:s+q]);s+=q
        V2,w2,u2=o[:3];o=o[3:];m2=None
        if m is not None:m2=o[0].reshape(len(P),MM.shape[0],3).transpose(1,0,2);o=o[1:]
        return V2,nf,w2,m2,{k:x for k,x in zip(A,o)},u2
    z=v0[:,2];armx=abs(J['hand_l'][0])
    armw=W[:,[bi[n] for n in bi if n.startswith(('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))]].sum(1);keep=body&((z>neck-.075)|(armw>.45));_,bf,ids=sub(v0,F,keep);L=v0[ids]
    lz=ec[2]-(.070 if male else .066)
    # find the lips from the mouth target itself: the strongest movers
    mv=np.linalg.norm(target('expression/units/caucasian/mouth-eversion.target.gz',nv)[ids],axis=1);lip=np.clip(mv/np.percentile(mv[mv>0],82),0,1) if (mv>0).any() else np.zeros(len(ids))
    fr=np.clip(1-(L[:,1]-yf)/.05,0,1);lc=L[lip>.7];lz=lc[:,2].mean();print('lip z',lz-ec[2],len(lc),'x',np.abs(lc[:,0]).max())
    lip=np.exp(-((L[:,2]-lz)/.0085)**2-(np.abs(L[:,0])/.0235)**4)*(L[:,1]<yf+.04)*(L[:,2]>neck)
    ck=np.exp(-((np.abs(L[:,0])-.043)/.02)**2-((L[:,2]-(ec[2]-.033))/.02)**2)*fr+.7*np.exp(-(L[:,0]/.016)**2-((L[:,2]-(ec[2]-.038))/.014)**2)*fr
    bd=np.clip((lz+.021-L[:,2])/.012,0,1)*np.clip((L[:,2]-(ec[2]-.150))/.02,0,1)*np.clip((yf+.125-L[:,1])/.02,0,1)
    side=np.clip((np.abs(L[:,0])-.052)/.008,0,1)*np.clip((ec[2]+.012-L[:,2])/.012,0,1)*np.clip((L[:,2]-(ec[2]-.13))/.01,0,1)*np.clip((L[:,1]-(yf+.055))/.015,0,1)*np.clip((yf+.115-L[:,1])/.012,0,1)
    beard=np.maximum(bd*np.clip(1-lip*1.8,0,1),side)*(L[:,2]>neck+.02)
    nn_=normals(L,bf);bb=BVHTree.FromPolygons([tuple(x) for x in v0[body]],sub(v0,F,body)[1]);g_=np.random.default_rng(1);dirs=g_.normal(size=(56,3));dirs/=np.linalg.norm(dirs,axis=1,keepdims=True);ao=np.ones(len(L))
    for i in range(len(L)):
        if L[i,2]<neck-.02:continue
        d=dirs*np.sign(dirs@nn_[i])[:,None];w=d@nn_[i];o=Vector(L[i]+nn_[i]*.0012);h=0
        for q,c in zip(d,w):
            x=bb.ray_cast(o,Vector(q),.07)
            if x[0] is not None:h+=c*(1-x[3]/.07)
        ao[i]=1-h/w.sum()
    ao=lap(np.repeat(ao[:,None],3,1),bf,1,.5)[:,0];print('ao',ao.min(),ao.mean())
    part('skin',ids,L,bf,0,dict(tint=np.stack([lip,ck,beard],1),ao=np.stack([ao,np.clip((yf+.06-L[:,1])/.06,0,1),(L[:,2]-ec[2])*10],1)))
    f=[x for x in bf if max(beard[i] for i in x)>.03];used=sorted({i for x in f for i in x});mp={a:c for c,a in enumerate(used)}
    0 and part('beard',np.array(ids)[used],L[used],[[mp[i] for i in x] for x in f],0,dict(fur=np.stack([beard[used],(ec[2]-L[used][:,2])/.15,np.abs(L[used][:,0])/.07],1)))
    for n,g in(('eyeL',ly),('eyeR',ry)):
        a,f,i=sub(v0,F,g);c=(a.max(0)+a.min(0))/2;R=(a[:,2].max()-a[:,2].min())/2;part(n,i,a,f,1,dict(iris=(a-c)/R));head_eye[n]=c.tolist()
    ids=[];fs=[]
    for g in('helper-l-eyelashes-1','helper-l-eyelashes-2','helper-r-eyelashes-1','helper-r-eyelashes-2'):
        a,f,i=sub(v0,F,has(g));fs+=[[q+len(ids) for q in x] for x in f];ids+=i
    part('lash',ids,v0[ids],fs)
    ids=[];fs=[]
    for g in('helper-upper-teeth','helper-lower-teeth'):
        a,f,i=sub(v0,F,has(g));fs+=[[q+len(ids) for q in x] for x in f];ids+=i
    part('teeth',ids,v0[ids],fs)
    # brows: a small strip laid on the face
    hv,hf,hi=sub(v0,F,body&(z>neck));bvh=BVHTree.FromPolygons([tuple(x) for x in hv],hf);V=[];I=[];A=[];f=[]
    for sg in(1,-1):
        b0=len(V);nx=13
        for k in range(nx):
            a=k/(nx-1);x=.014+a*.035;zc=ec[2]+.0225+.0075*math.sin(min(1,a*1.25)*2.1)-.005*max(0,a-.55)**1.0;h=(.0052 if male else .0036)*(1-.72*a**1.6)
            for q in(-1,0,1):
                r=bvh.ray_cast(Vector((sg*x,yf-.06,zc+q*h)),Vector((0,1,0)));p=np.array(r[0]);j=int(np.argmin(((hv-p)**2).sum(1)));V.append(p+np.array(r[1])*.0011);I.append(hi[j]);A.append((a,(q+1)/2,sg))
        for k in range(nx-1):
            for q in(0,1):
                s=[b0+k*3+q,b0+(k+1)*3+q,b0+(k+1)*3+q+1,b0+k*3+q+1];f.append(s if sg>0 else s[::-1])
    part('brow',I,V,f,0,dict(fur=A))
    ta0,tf0,_=sub(v0,F,has('helper-tights'))
    # scalp with style coordinates
    h0=hv;t=(h0[:,2]-ec[2])/(top-ec[2]);sy=(h0[:,1]-yf)/(yb-yf);line=np.interp(sy,[0,.20,.34,.44,.52,.60,.72,1],[9,.66,.58,.30,.02,-.32,-.62,-.80])
    ear=(np.abs(h0[:,0])>np.interp(t,[-.5,.15],[.068,.074]))&(t<.10)&(sy<.72);m=np.clip((t-line)/.16+.35,0,1)*(~ear);fs=[x for x in hf if max(m[i] for i in x)>.05 and not any(ear[i] for i in x)]
    used=sorted({i for x in fs for i in x});mp={a:c for c,a in enumerate(used)};U=np.array(used)
    part('scalp',np.array(hi)[U],h0[U],[[mp[i] for i in x] for x in fs],1,dict(fur=np.stack([m[U],t[U],sy[U]],1)))
    hairsets={}
    clo_q=lap(ta0,tf0,7,.5);clo=BVHTree.FromPolygons([tuple(x) for x in clo_q+normals(clo_q,tf0)*.031],tf0)
    U0=np.array(used);sv=h0[U0];sf=[[mp[i] for i in x] for x in fs];sm_=m[U0];tri=np.array([(x[0],x[i],x[i+1]) for x in sf for i in range(1,len(x)-1)]);sn=normals(sv,sf)
    def grow(name,n,k,length,flow,lift,seed,grav=0,width=.007,minm=.30,only=None,jitter=.12):
        nr=np.random.default_rng(seed);A,B,C=sv[tri[:,0]],sv[tri[:,1]],sv[tri[:,2]];ar=np.linalg.norm(np.cross(B-A,C-A),axis=1);ix=nr.choice(len(tri),n*4,p=ar/ar.sum());u=nr.random((n*4,2));fl=u.sum(1)>1;u[fl]=1-u[fl];w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1);T=tri[ix]
        R=(sv[T]*w[:,:,None]).sum(1);M_=(sm_[T]*w).sum(1);N_=(sn[T]*w[:,:,None]).sum(1);N_/=np.linalg.norm(N_,axis=1,keepdims=True)
        tt=(R[:,2]-ec[2])/(top-ec[2]);ss=(R[:,1]-yf)/(yb-yf);ok=M_>minm
        if only is not None:ok&=only(R,tt,ss)
        q=np.where(ok)[0][:n];R,N_,tt,ss,M_=R[q],N_[q],tt[q],ss[q],M_[q];n=len(q);L_=length(R,tt,ss)*(.85+.3*nr.random(n))*np.clip((M_-.2)/.35,.35,1);D=flow(R,tt,ss,N_)+nr.normal(0,jitter,(n,3));D/=np.linalg.norm(D,axis=1,keepdims=True)+1e-9
        P=np.zeros((n,k,3));P[:,0]=R-N_*.0015;Nn=np.zeros((n,k,3));Nn[:,0]=N_;cur=R.copy();lf=lift(R,tt,ss)*(.35+.65*nr.random(n))
        for j in range(1,k):
            a=j/(k-1);d=D*(1-grav*min(1,a*1.6))+np.array([0,0,-1.])*grav*min(1,a*1.6)+N_*(.9*(1-a)**3)*(lf[:,None]*18);
            if callable(getattr(flow,'late',None)):d=flow.late(cur,d,a,R)
            d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;cur=cur+d*(L_/(k-1))[:,None]
            for i in range(n):
                c=Vector(cur[i]);p,nm,_,ds=bvh.find_nearest(c)
                if p is not None and ds<.09:
                    want=lf[i]*(math.sin(min(1,a*1.5)*math.pi*.5)*(1-.35*a))+.0015;s_=(c-p).dot(nm)
                    if s_<want:cur[i]=np.array(p+nm*want)
                    elif s_>want*1.25+.001 and cur[i][2]>ec[2]-(.03 if grav else .2):cur[i]=np.array(p+nm*(want*1.25+.001))
                    Nn[i,j]=nm
                else:Nn[i,j]=Nn[i,j-1]
                if cur[i][2]<neck+.05:
                    c=Vector(cur[i]);p,nm,_,ds=clo.find_nearest(c)
                    if p is not None and ds<.09 and (c-p).dot(nm)<.004+lf[i]*.5:cur[i]=np.array(p+nm*(.004+lf[i]*.5))
                    if p is not None:Nn[i,j]=np.array(nm)
            P[:,j]=cur
        Nn/=np.linalg.norm(Nn,axis=2,keepdims=True)+1e-9;near=[int(np.argmin(((L-x)**2).sum(1))) for x in R]
        hairsets[name]=dict(n=n,k=k,w=width,p=put(np.round(P*4000),'i16'),nr=put(np.round(Nn*127).astype(int)+128,'u8'),root=put(near,'u16'),lay=put(np.round(np.clip(lf/.03,0,1)*255),'u8'));print('hair',name,n)
    sd=lambda R,p=0.:np.where(R[:,0]>p,1.,-1.);V3=lambda *a:np.stack(np.broadcast_arrays(*a),1).astype(float);it=np.interp
    if male:
        grow('short',1700,5,lambda R,t,s:it(t,[-.6,0,.4,.8,1],[.010,.013,.022,.040,.045]),lambda R,t,s,N:V3(sd(R)*.35,np.where(t>.55,-.55,.75),np.where(t>.55,-.1,-.8)),lambda R,t,s:it(t,[-.6,.3,.8,1],[.002,.004,.013,.016]),1,width=.0085)
        grow('swept',1900,7,lambda R,t,s:it(t,[-.6,0,.4,.8,1],[.012,.018,.035,.085,.09]),lambda R,t,s,N:V3(np.where(t>.45,np.where(R[:,0]>.022,.9,-.75),sd(R)*.15),np.where(t>.45,.75,.95),np.where(t>.45,.0,-.5)),lambda R,t,s:it(t,[-.6,.3,.7,1],[.002,.004,.013,.017]),2,width=.009)
        grow('slick',1800,7,lambda R,t,s:it(t,[-.6,0,.4,.8,1],[.02,.03,.06,.10,.11]),lambda R,t,s,N:V3(R[:,0]*3,np.ones(len(R)),-.25),lambda R,t,s:it(t,[-.6,.3,.7,1],[.002,.003,.007,.009]),3,width=.009,jitter=.05)
        grow('messy',1900,6,lambda R,t,s:it(t,[-.6,0,.4,.8,1],[.016,.024,.05,.065,.07]),lambda R,t,s,N:V3(sd(R)*.3+np.sin(R[:,1]*140)*.7,np.where(s<.45,-.7,.5)+np.cos(R[:,0]*150)*.5,np.where(t>.6,.25,-.7)),lambda R,t,s:it(t,[-.6,.3,.7,1],[.003,.007,.017,.021]),4,width=.0085,jitter=.32)
    else:
        def lf_(R,t,s,N):return V3(sd(R,.012)*.95,.45,-.15)
        def late(cur,d,a,R):
            # keep the face free: strands from the front go around the cheeks
            f=(cur[:,1]<yf+.085)&(cur[:,2]<ec[2]+.075)&(np.abs(cur[:,0])<.082);d=d.copy();d[f,0]+=np.sign(cur[f,0]+1e-6)*1.6;d[f,1]+=.7;return d
        lf_.late=late
        grow('long',1500,15,lambda R,t,s:it(t,[-.6,.3,1],[.25,.33,.42]),lf_,lambda R,t,s:it(t,[-.6,.3,1],[.008,.013,.017]),5,grav=.95,width=.0115,jitter=.07)
        grow('bob',1500,10,lambda R,t,s:it(t,[-.6,.3,1],[.07,.13,.215]),lf_,lambda R,t,s:it(t,[-.6,.3,1],[.012,.018,.020]),6,grav=.95,width=.011,jitter=.06)
        bc=np.array([0,yb+.012,ec[2]+.055])
        def tie(R,t,s,N):d=bc-R;return d/np.linalg.norm(d,axis=1,keepdims=True)
        tie.late=lambda cur,d,a,R:(bc-cur)/(np.linalg.norm(bc-cur,axis=1,keepdims=True)+1e-9)
        grow('tied',1500,9,lambda R,t,s:np.linalg.norm(R-bc,axis=1)*1.12,tie,lambda R,t,s:it(t,[-.6,.3,1],[.003,.005,.008]),7,width=.010,jitter=.03)
        grow('pixie',1900,6,lambda R,t,s:it(t,[-.6,0,.4,.8,1],[.022,.035,.055,.075,.08]),lambda R,t,s,N:V3(np.where(R[:,0]>-.02,.9,-.6),np.where(s<.4,-.25,.6),-.25),lambda R,t,s:it(t,[-.6,.3,.7,1],[.003,.006,.013,.016]),8,width=.009)
        nr=np.random.default_rng(9);n=420;k=12;P=np.zeros((n,k,3));Nn=np.zeros((n,k,3));an=nr.random(n)*6.283;ra=np.sqrt(nr.random(n))
        for j in range(k):
            a=j/(k-1);w=.012+.020*math.sin(min(1,a*1.7)*math.pi*.55)*(1-.55*a);cx=np.array([0,yb+.014+.060*math.sin(min(1,a*1.4)*1.7),ec[2]+.055+.02*math.sin(a*3.1)*(a<.4)-.30*a**1.25]);o_=np.stack([np.cos(an),np.sin(an)*.8,0*an],1);P[:,j]=cx+o_*(ra*w)[:,None]+nr.normal(0,.0012,(n,3));Nn[:,j]=o_
        hairsets['tail']=dict(n=n,k=k,w=.010,p=put(np.round(P*4000),'i16'),nr=put(np.round(Nn*127).astype(int)+128,'u8'),root=put(np.zeros(n)+int(np.argmin(((L-bc)**2).sum(1))),'u16'),lay=put(np.round(ra*200),'u8'))
    # beard cards
    if male:
        bidx=[i for i in range(len(beard)) if beard[i]>.35];bs=set(bidx);bt=np.array([(x[0],x[i],x[i+1]) for x in bf if all(q in bs for q in x) for i in range(1,len(x)-1)])
        nr=np.random.default_rng(10);A,B,C=L[bt[:,0]],L[bt[:,1]],L[bt[:,2]];ar=np.linalg.norm(np.cross(B-A,C-A),axis=1);n=2300;ix=nr.choice(len(bt),n,p=ar/ar.sum());u=nr.random((n,2));fl=u.sum(1)>1;u[fl]=1-u[fl];R=A[ix]+(B-A)[ix]*u[:,:1]+(C-A)[ix]*u[:,1:];N_=nn_[bt[ix,0]];k=4;P=np.zeros((n,k,3));Nn=np.repeat(N_[:,None],k,1);D=N_*.55+np.array([0,-.05,-1.])+nr.normal(0,.22,(n,3));D[:,0]+=np.sign(R[:,0])*.1;D/=np.linalg.norm(D,axis=1,keepdims=True)
        for j in range(k):a=j/(k-1);P[:,j]=R-N_*.001+D*(a*1.)[...] if 0 else R-N_*.001+D*a
        hairsets['beard']=dict(n=n,k=k,w=.0052,p=put(np.round((R-N_*.0008)*4000),'i16'),d=put(np.round(D*127).astype(int)+128,'u8'),nr=put(np.round(N_*127).astype(int)+128,'u8'),root=put(bt[ix,0],'u16'),lay=put(np.round(255*np.clip((ec[2]-.055-R[:,2])/.06,0,1)),'u8'));print('beard',n)
    # long hair from the hair helper
    # clothes
    ta,tf,ti=sub(v0,F,has('helper-tights'));ti=np.array(ti);ax=np.abs(ta[:,0]);tz=ta[:,2];front=normals(ta,tf)[:,1]<.25;hz=abs(J['hand_l'][0])
    def drape(V,f,frames=42,grow=.05,bend=6,name='',pin=None,inflate=0.,puff=0.):
        """let the garment fall on the body"""
        import time;t0=time.time();sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=frames;sc.frame_set(1)
        bv,bf2,_=sub(v0,F,body);bn=normals(bv,bf2);bv=bv+bn*puff+bn*(inflate*np.clip((waist+.05-bv[:,2])/.03,0,1)*(np.abs(bv[:,0])<.26))[:,None];bo=mesh_obj('col',bv,bf2,None);c=bo.modifiers.new('c','COLLISION');bo.collision.thickness_outer=.004;bo.collision.thickness_inner=.02;bo.collision.cloth_friction=18
        g=mesh_obj('g',V,f,None);m=g.modifiers.new('cl','CLOTH');q=m.settings;q.quality=7;q.mass=.22;q.tension_stiffness=18;q.compression_stiffness=12;q.shear_stiffness=4;q.bending_stiffness=bend*.1;q.shrink_min=-grow;q.air_damping=2;m.collision_settings.distance_min=.004;m.collision_settings.collision_quality=3;m.point_cache.frame_end=frames
        if pin is not None:
            vg=g.vertex_groups.new(name='pin');vg.add([int(i) for i in np.where(V[:,2]>pin)[0]],1.,'REPLACE');q.vertex_group_mass='pin'
        for fr in range(1,frames+1):sc.frame_set(fr)
        e=g.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();P=np.array([x.co[:] for x in e.vertices]);bpy.data.objects.remove(g);bpy.data.objects.remove(bo);print('drape',name,round(time.time()-t0,1),'move',np.abs(P-V).max(),np.linalg.norm(P-V,axis=1).mean());P=np.where(np.isfinite(P),P,V)
        return lap(P,f,1,.35)
    def rim(a,f,i,solid):
        cnt={}
        for x in f:
            for p_,q_ in zip(x,x[1:]+x[:1]):cnt.setdefault((min(p_,q_),max(p_,q_)),[]).append((p_,q_))
        ed=[c[0] for c in cnt.values() if len(c)==1];nn=normals(np.array(a),f);new={};A=[list(x) for x in a];ii=list(i)
        for e in ed:
            for p_ in e:
                if p_ not in new:new[p_]=len(A);A.append(np.array(a[p_])-nn[p_]*solid);ii.append(i[p_])
        return A,f+[[e[1],e[0],new[e[0]],new[e[1]]] for e in ed],ii
    def cloth(name,keep,off,sm=5,solid=None,s=1,at=None,sim=None):
        q=lap(ta,tf,sm,.5);n=normals(q,tf);w=q+n*(off if np.ndim(off)==0 else off[:,None]);a,f,i=sub(w,tf,keep)
        if sim:
            V,f2,w2,_,_,u2=refine(np.asarray(a,float),f,W[ti[i]],None,{},uv[ti[i]]);V=drape(V,f2,name=name,**sim);A,f3,ii=rim(V,f2,list(range(len(V))),solid or .005);part(name,np.zeros(len(A),int),A,f3,0,{},mo=False,pre=(w2[ii],u2[ii]));return V,f2,i
        A,f,ii=rim(a,f,i,solid or .007);part(name,ti[ii],A,f,s,at or {},mo=False)
    pel=J['pelvis'][2];cloth('pants',(tz<waist+.03)&(tz>.045)&(ax<.33),np.interp(tz,[0,.12,.45,.70,.82,.95],[.026,.026,.025,.022,.019,.012]),13,sim=dict(grow=.02,bend=14,frames=30,pin=waist-.03))
    cloth('shirt',(tz>waist-.02)&(ax<hz+.04)&(tz<neck+.075),np.where(tz>neck+.012,.011,.0065),3,.004)
    cloth('tee',(tz>pel-.13)&(ax<hz+.04)&(tz<neck+.03),np.interp(tz,[pel-.13,waist,waist+.1],[.020,.016,.0110]),5,sim=dict(grow=.035,inflate=.019))
    UA=J['upperarm_l'];LA=J['lowerarm_l'];du=(LA-UA)/np.linalg.norm(LA-UA);tu=((np.stack([ax,ta[:,1],tz],1)-UA)@du)/np.linalg.norm(LA-UA)
    cloth('tshort',(tz>pel-.13)&((ax<UA[0]+.01)|(tu<.80))&(tz<neck+.03),np.interp(tz,[pel-.13,waist,waist+.1],[.020,.016,.0100])+np.where(ax>UA[0],.008*np.clip(tu,0,1),0),5,sim=dict(grow=.04,inflate=.019))
    cloth('turtle',(tz>pel-.13)&(ax<hz+.04)&(tz<neck+.085),np.where(tz>neck+.02,.014,np.interp(tz,[pel-.13,waist,waist+.1],[.018,.014,.0095])),5,sim=dict(grow=.025,bend=9,inflate=.019))
    ow=waist+.10;vw=np.clip((tz-ow)*(.30 if male else .33),0,.082);vee=front&(ax<vw-.03)&(tz>ow+.03)
    JV,JF,_=cloth('jacket',(tz>pel-.17)&(ax<hz+.03)&(tz<neck+.012),np.interp(tz,[pel-.17,pel,waist+.05,waist+.15],[.044,.038,.028,.021])+.013*np.exp(-((ax-.155)/.06)**2)*np.clip(normals(ta,tf)[:,2],0,1),7,.008,sim=dict(grow=.012,bend=60,frames=16,inflate=.014,puff=.012))
    # lapels, buttons and tie follow the shirt front
    q=lap(ta,tf,4,.5);n=normals(q,tf);sb=BVHTree.FromPolygons([tuple(x) for x in JV],JF);sb0=BVHTree.FromPolygons([tuple(x) for x in q+n*.022],tf);T=q+n*.0085;tb=BVHTree.FromPolygons([tuple(x) for x in T],tf)
    def on(bv,x,zz,lift):
        r=bv.ray_cast(Vector((x,-1,zz)),Vector((0,1,0)))
        if r[0] is None:return None
        p=np.array(r[0]);return p+np.array([0,-lift,0]),ti[int(np.argmin(((ta-p)**2).sum(1)))]
    V=[];I=[];f=[]
    for sg in(1,-1):
        b0=len(V);K=12
        for k in range(K):
            a=k/(K-1);zz=ow-.005+a*(neck-.03-ow);xi=max(.002,(zz-ow)*(.30 if male else .33)-.006);wd=.008+.042*math.sin(min(1,a*1.12)*1.75)*(1 if a<.93 else .8)
            for u_ in(0,.5,1):
                r=on(sb,sg*min(xi+wd*u_,.13),zz+u_*.012,.005+(.003 if u_==.5 else 0)) or on(sb0,sg*min(xi+wd*u_,.13),zz+u_*.012,.006);V.append(r[0]);I.append(r[1])
        for k in range(K-1):
            for u_ in(0,1):
                s=[b0+k*3+u_,b0+k*3+u_+1,b0+k*3+u_+4,b0+k*3+u_+3];f.append(s if sg>0 else s[::-1])
    part('lapel',I,V,f,1,mo=False)
    V=[];I=[];f=[];K=16
    for k in range(K):
        a=k/(K-1);zz=neck+(.022)-a*(neck+.022-(waist+.09));wd=float(np.interp(a,[0,.07,.12,1],[.017,.012,.014,.034]))
        for u_ in(-1,0,1):
            r=on(tb,u_*wd,zz,.007+(.004 if u_==0 else 0)+(.005 if a<.08 else 0)) or (V[-3],I[-3]);V.append(r[0]);I.append(r[1])
    for k in range(K-1):
        for u_ in(0,1):f.append([k*3+u_,(k+1)*3+u_,(k+1)*3+u_+1,k*3+u_+1])
    part('tie',I,V,f,1,mo=False)
    # headscarf
    face=(h0[:,1]<yf+.070)&((h0[:,0]/.046)**2+((h0[:,2]-(ec[2]-.036))/.066)**2<1);sm=lap(hv,hf,16,.5);n=normals(sm,hf);a,f,i=sub(sm+n*.015,hf,~face)
    part('hijab',np.array(hi)[i],a,f,1);q=lap(ta,tf,18,.5);n=normals(q,tf);a,f,i=sub(q+n*.043,tf,(tz>neck-.20)&(ax<.21));part('scarf',ti[i],a,f,1,mo=False)
    # shoes: the feet, puffed
    import bmesh
    SV=[];SF=[];SI=[];foot=np.where(body&(z<.115))[0]
    for sg in(1,-1):
        fi=foot[v0[foot][:,0]*sg>0];P=v0[fi].copy();c=P.mean(0);P[:,0]=c[0]+(P[:,0]-c[0])*1.10;fy=P[:,1].min();P[:,1]-=np.clip((fy+.05-P[:,1])/.05,0,1)*.022;P[:,1]+=np.clip((P[:,1]-(P[:,1].max()-.03))/.03,0,1)*.010;P[:,2]=P[:,2]*1.04+np.where(P[:,2]>.02,.006,0)
        bm=bmesh.new();vs=[bm.verts.new(p) for p in P];bm.verts.ensure_lookup_table();r=bmesh.ops.convex_hull(bm,input=vs);bmesh.ops.delete(bm,geom=list({e for e in list(r['geom_interior'])+list(r['geom_unused']) if isinstance(e,bmesh.types.BMVert)}),context='VERTS')
        me=bpy.data.meshes.new('s');bm.to_mesh(me);bm.free();o=bpy.data.objects.new('s',me);bpy.context.collection.objects.link(o);m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=.0075;k=o.modifiers.new('k','SMOOTH');k.iterations=7;k.factor=.5
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();n0=len(SV)
        for q in e.vertices:
            p=np.array(q.co);p[2]=max(p[2],0);SV.append(p);SI.append(int(fi[np.argmin(((v0[fi]-p)**2).sum(1))]))
        SF+=[[n0+i for i in q.vertices] for q in e.polygons];bpy.data.objects.remove(o)
    part('shoes',SI,SV,SF,0,mo=False)
    B=[dict(name=x.name,parent=bi[x.parent.name] if x.parent else -1,head=[round(float(q),5) for q in x.head_local],tail=[round(float(q),5) for q in x.tail_local]) for x in bones]
    head['m' if male else 'f']=dict(arm=[J[x].tolist() for x in('upperarm_l','lowerarm_l','hand_l')],bones=B,parts=parts,hair=hairsets,eye=dict(head_eye),ec=ec.tolist(),yf=float(yf),top=float(top),neck=float(neck),pel=float(pel),ow=float(waist+.10),vk=.30 if male else .33)
    bpy.data.objects.remove(b);bpy.data.objects.remove(rig)
head_eye={}
for g in(True,False):export(g)
head['morphScale']=1/(MS*4)
open(OUT+'/people.bin','wb').write(blob);head['bytes']=len(blob);json.dump(head,open(OUT+'/people.json','w'),separators=(',',':'));print('MB',len(blob)/1e6)
