# Bodies, faces, hair and clothes for the browser. Base body, skins, hair and clothes: MakeHuman community, CC0.
import sys;sys.path.insert(0,'/tmp/ppl')
from hum import *
from mhp import *
import cv2,math
OUT=os.environ.get('OUT','/tmp/ppl/out');os.makedirs(OUT+'/look',exist_ok=True)
blob=bytearray();head={'v':3};TX=A+'textures/'
def put(a,t):
    a=np.asarray(a);lim={'i16':32767,'u16':65535,'u8':255,'i8':127}.get(t)
    if lim:a=np.clip(np.round(a),-lim if t[0]=='i' else 0,lim)
    a=np.ascontiguousarray(a.astype({'i16':'<i2','u16':'<u2','u8':'u1','i8':'i1','f32':'<f4','u32':'<u4'}[t]))
    while len(blob)%4:blob.append(0)
    o=len(blob);blob.extend(a.tobytes());return [o,a.size,t]
PS=16000.;MS=16000.
EX=('smile','laugh','open','up','angry','blink')
HAIR=dict(m=dict(short='hair_short02',swept='hair_short01',slick='hair_short04',messy='hair_culturalibre_hair_02'),f=dict(long='hair_culturalibre_hair_01',bob='hair_toigo_curled_under_bob',bangs='hair_toigo_blunt_bob_with_bangs',bun='hair_rehmanpolanski_hair_bun_brown',pony='hair_ponytail01',braid='hair_braid01',pixie='hair_short03'))
FITS=dict(tie='male_elegantsuit01',suit=dict(m='toigo_male_double-breasted_suit',f='toigo_female_double-breasted_suit'),shirt='male_casualsuit01',stripes='male_casualsuit03',tee='male_casualsuit02',tshirt=dict(m='male_casualsuit06',f='female_casualsuit01'),jacket='male_casualsuit05')
def tris(f):return np.array([(x[0],x[i],x[i+1]) for x in f for i in range(1,len(x)-1)])
def split(V,f,fu,UV):
    """one vertex for every (position, uv) pair"""
    mp={};src=[];uv=[];g=[]
    for a,b in zip(f,fu):
        r=[]
        for i,j in zip(a,b):
            k=(i,round(float(UV[j][0]),5),round(float(UV[j][1]),5))
            if k not in mp:mp[k]=len(src);src.append(i);uv.append(UV[j])
            r.append(mp[k])
        g.append(r)
    return np.array(src),np.array(uv,float),g
def top4(w):
    k=np.argsort(-w,1)[:,:4];q=np.take_along_axis(w,k,1);q/=np.maximum(q.sum(1,keepdims=True),1e-9);z=np.round(q*255).astype(int);z[:,0]+=255-z.sum(1);return k,z
def comps(p):
    par=list(range(len(p['refs'])))
    def fd(a):
        while par[a]!=a:par[a]=par[par[a]];a=par[a]
        return a
    for f in p['f']:
        for a in f[1:]:par[fd(a)]=fd(f[0])
    return np.array([fd(i) for i in range(len(par))])
def export(male):
    g='m' if male else 'f';b,rig=human(male,'caucasian',rig=True);bones=list(rig.data.bones);bi={x.name:i for i,x in enumerate(bones)}
    v0=np.array([x.co[:] for x in b.data.vertices]);nv=len(v0);F=[list(p.vertices) for p in b.data.polygons];gn={q.index:q.name for q in b.vertex_groups};W=np.zeros((nv,len(bones)));grp={}
    for x in b.data.vertices:
        for q in x.groups:
            n=gn[q.group]
            if n in bi:W[x.index,bi[n]]=q.weight
            elif q.weight>.3:grp.setdefault(n,set()).add(x.index)
    print('no weights',(W.sum(1)<.01).sum());W/=np.maximum(W.sum(1,keepdims=True),1e-6);has=lambda n:np.array([i in grp.get(n,()) for i in range(nv)])
    uvl=b.data.uv_layers[0].data;FU=[list(p.loop_indices) for p in b.data.polygons];LUV=np.array([q.uv[:] for q in uvl])
    J={x.name:np.array(x.head_local) for x in bones};neck=J['neck_01'][2];waist=J['spine_01'][2];pel=J['pelvis'][2];body=has('body');ly=has('helper-l-eye');ry=has('helper-r-eye');ec=(v0[ly].mean(0)+v0[ry].mean(0))/2;top=v0[body][:,2].max();yf=v0[body&(v0[:,2]>ec[2]-.08)][:,1].min();yb=v0[body&(v0[:,2]>ec[2])][:,1].max()
    hm=np.clip((v0[:,2]-(neck+.015))/.05,0,1);hm=(hm*hm*(3-2*hm))[:,None];morph={}
    for n,a in dict(african=dict(race='african'),asian=dict(race='asian'),older=dict(race='caucasian',age=.78),full=dict(race='caucasian',weight=.85)).items():
        w=human(male,**a);e2=(w[ly].mean(0)+w[ry].mean(0))/2;morph[n]=(w-e2+ec-v0)*hm
    T=lambda *n:sum(target('expression/units/caucasian/'+x+'.target.gz',nv)*k for x,k in n);G=lambda *n:sum(target(x+'.target.gz',nv)*k for x,k in n);lr=lambda x,k:[(f'{x.split("/")[0]}/{q}-{x.split("/")[1]}',k) for q in 'lr']
    morph['smile']=T(('mouth-corner-puller',.9),('eye-left-slit',.3),('eye-right-slit',.3))
    morph['laugh']=T(('mouth-corner-puller',1),('mouth-open',.55),('mouth-upward-retraction',.4),('eye-left-slit',.6),('eye-right-slit',.6))
    morph['open']=T(('mouth-open',.8));morph['up']=T(('eyebrows-left-up',1),('eyebrows-right-up',1),('eye-left-opened-up',.6),('eye-right-opened-up',.6))
    morph['angry']=T(('eyebrows-left-down',1),('eyebrows-right-down',1),('mouth-compression',.6),('mouth-depression',.3),('nose-compression',.5));morph['blink']=T(('eye-left-closure',1),('eye-right-closure',1))
    morph['jaw']=G(('head/head-square',.7),('chin/chin-width-incr',.6),('chin/chin-bones-incr',.7));morph['nose']=G(('nose/nose-scale-horiz-incr',.45),('nose/nose-scale-depth-incr',.5),('nose/nose-hump-incr',.45),('nose/nose-point-width-incr',.3))
    morph['lips']=G(('mouth/mouth-upperlip-volume-incr',.7),('mouth/mouth-lowerlip-volume-incr',.7),('mouth/mouth-upperlip-height-incr',.35),('mouth/mouth-lowerlip-height-incr',.35));morph['ridge']=G(('eyebrows/eyebrows-trans-forward',.7),('forehead/forehead-nubian-decr',.4),*lr('eyes/eye-push1-in',.5))
    morph['cheek']=G(*lr('cheek/cheek-bones-incr',.8),*lr('cheek/cheek-inner-decr',.6),*lr('cheek/cheek-volume-decr',.5));morph['long']=G(('head/head-scale-vert-incr',.45),('chin/chin-height-incr',.5));morph['lines']=G(('mouth/mouth-laugh-lines-in',.8),*lr('eyes/eye-bag-incr',.6),('mouth/mouth-dimples-in',.4));morph['ears']=G(*lr('ears/ear-wing-incr',.7),*lr('ears/ear-scale-incr',.35))
    names=list(morph);MM=np.stack([morph[n]*(1 if n in EX else hm) for n in names]);parts={};base=[];bmap={}
    def ref(i):
        if i not in bmap:bmap[i]=len(base);base.append(i)
        return bmap[i]
    def part(name,V,f,uv,w,refs=None,rw=None,weld=None,at={},N=None):
        V=np.asarray(V);k,z=top4(w);t=tris(f)
        if N is None:
            if weld is None:N=normals(V,f)
            else:
                u,inv=np.unique(weld,return_inverse=True);inv=inv.ravel();P=np.zeros((len(u),3));P[inv]=V;N=normals(P,[[inv[i] for i in x] for x in f])[inv]
        p=dict(n=len(V),pos=put(V*PS,'i16'),nor=put(N*127,'i8'),uv=put(np.clip(uv,0,1)*65535,'u16'),si=put(k,'u8'),sw=put(z,'u8'),idx=put(t.ravel(),'u16' if len(V)<65536 else 'u32'))
        if refs is not None:p['ref']=put(refs,'u16')
        if rw is not None:p['rw']=put(np.asarray(rw)*8192,'i16')
        for a,x in at.items():p['a_'+a]=put(np.clip(x,-1,1)*32767,'i16')
        parts[name]=p;print(g,name,len(V),len(t));return t
    # --- skin: head, neck, collar and arms
    armw=W[:,[bi[n] for n in bi if n.startswith(('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))]].sum(1);keep=body&((v0[:,2]>neck-.13)|(armw>.45))
    sf=[(x,u) for x,u in zip(F,FU) if all(keep[i] for i in x)]
    src,uv,f=split(v0,[x for x,_ in sf],[u for _,u in sf],LUV);L=v0[src];lz=ec[2]
    # uv islands of the used skin go into one small picture
    par=list(range(len(src)))
    def fd(a):
        while par[a]!=a:par[a]=par[par[a]];a=par[a]
        return a
    for x in f:
        for i in x[1:]:par[fd(i)]=fd(x[0])
    isl=np.array([fd(i) for i in range(len(src))]);S=2048;AT=1536;px=np.stack([uv[:,0]*S,(1-uv[:,1])*S],1);q=np.zeros_like(px);place=[]
    for c in np.unique(isl):
        k=isl==c;m,M_=px[k].min(0),px[k].max(0);hd=L[k][:,2].mean()>neck and M_[1]-m[1]>800;mouth=(~hd) and L[k][:,2].mean()>neck+.03;sc=1. if hd else .40 if mouth else .62;sz=(M_-m)*sc;place.append([c,m,sz[::-1] if hd else sz,hd,sc,k.sum()])
    place.sort(key=lambda p:-p[2][1]);x=y=4;rowh=0;pos={}
    for p in place:
        if x+p[2][0]+6>AT:x=4;y+=rowh+8;rowh=0
        pos[p[0]]=(x,y);x+=p[2][0]+8;rowh=max(rowh,p[2][1])
    print(g,'islands',[(int(p[5]),p[2].round().tolist(),bool(p[3])) for p in place],'height',y+rowh)
    H_=int(math.ceil((y+rowh+4)/4)*4);info={}
    for c,m,sz,hd,sc,_ in place:
        k=isl==c;o=pos[c];d=(px[k]-m)*sc
        if hd:d=np.stack([sz[0]-d[:,1],d[:,0]],1) # stand the face upright
        q[k]=d+o;info[c]=(m,sz,hd,sc,o)
    nuv=np.stack([q[:,0]/AT,1-q[:,1]/H_],1)
    mask=np.zeros((H_,AT),'u1')
    for x_ in f:cv2.fillPoly(mask,[np.round(q[x_]).astype('i4')],255)
    mask=cv2.dilate(mask,np.ones((9,9),'u1'))
    def atlas(im,name,qual=86,size=None):
        im=cv2.resize(im,(S,S),interpolation=cv2.INTER_CUBIC) if im.shape[0]!=S else im;o=np.zeros((H_,AT,3),'u1');o[:]=np.median(im[60:300,900:1100].reshape(-1,3),0)
        for m,sz,hd,sc,at_ in info.values():
            w_,h_=int(math.ceil(sz[0]))+8,int(math.ceil(sz[1]))+8
            # destination pixel -> source pixel
            X,Y=np.meshgrid(np.arange(w_)-4.,np.arange(h_)-4.)
            if hd:sx,sy=Y/sc+m[0],(sz[0]-X)/sc+m[1]
            else:sx,sy=X/sc+m[0],Y/sc+m[1]
            r=cv2.remap(im,sx.astype('f4'),sy.astype('f4'),cv2.INTER_AREA if 0 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);x0,y0=int(at_[0])-4,int(at_[1])-4;ox,oy=max(0,-x0),max(0,-y0);r=r[oy:,ox:];x0+=ox;y0+=oy;h2,w2=min(r.shape[0],H_-y0),min(r.shape[1],AT-x0);k=mask[y0:y0+h2,x0:x0+w2]>0;o[y0:y0+h2,x0:x0+w2][k]=r[:h2,:w2][k]
        cv2.imwrite(f'{OUT}/look/{name}.webp',o,[cv2.IMWRITE_WEBP_QUALITY,qual]);return o
    sex='male' if male else 'female'
    for r_ in('caucasian','asian','african'):
        for a_ in('young','middleage','old'):
            im=atlas(cv2.imread(f'{TX}skin_{a_}_{r_}_{sex}.jpg'),f'skin_{g}_{r_}_{a_}')
            if a_=='young':hx=[i for i in range(len(src)) if abs(L[i,0])>.02 and abs(L[i,0])<.045 and abs(L[i,2]-(ec[2]-.035))<.012 and L[i,1]<yf+.05];p_=np.round(q[hx]).astype(int);print(r_,'cheek',[int(v) for v in im[p_[:,1],p_[:,0]].mean(0)[::-1]]);head.setdefault('tone',{})[f'{g}_{r_}']=[round(float(v),1) for v in im[p_[:,1],p_[:,0]].mean(0)[::-1]]
    # painted beard and shaved hair: thousands of short strokes that follow the direction hair grows
    z=L[:,2];nn_=normals(v0,[x for x in F if all(body[i] for i in x)])[src];mv=np.linalg.norm(target('expression/units/caucasian/mouth-eversion.target.gz',nv)[src],axis=1);lc=L[(mv>np.percentile(mv[mv>0],82))];lz=lc[:,2].mean()
    lip=np.exp(-((z-lz)/.0085)**2-(np.abs(L[:,0])/.0235)**4)*(L[:,1]<yf+.04)*(z>neck)
    bd=np.clip((lz+.0205-z)/.010,0,1)*np.clip((z-(ec[2]-.152))/.02,0,1)*np.clip((yf+.125-L[:,1])/.02,0,1);cheekline=np.interp(L[:,1],[yf,yf+.045,yf+.09,yf+.12],[ec[2]-.060,ec[2]-.060,ec[2]-.040,ec[2]-.005]);bd*=np.clip((cheekline-z)/.012+.6,0,1)
    side=np.clip((np.abs(L[:,0])-.052)/.008,0,1)*np.clip((ec[2]+.012-z)/.012,0,1)*np.clip((z-(ec[2]-.13))/.01,0,1)*np.clip((L[:,1]-(yf+.060))/.015,0,1)*np.clip((yf+.115-L[:,1])/.012,0,1);beard=np.maximum(bd*np.clip(1-lip*2.2,0,1),side)*(z>neck+.02)
    t=(z-ec[2])/(top-ec[2]);sy=(L[:,1]-yf)/(yb-yf);line=np.interp(sy,[0,.18,.32,.44,.52,.60,.72,1],[9,.70,.60,.32,.02,-.34,-.64,-.86]);ear=(np.abs(L[:,0])>np.interp(t,[-.5,.15],[.068,.074]))&(t<.10)&(sy<.72);sca=np.clip((t-line)/.22+.25,0,1)*(~ear)*(z>neck)
    TT=tris(f);nr=np.random.default_rng(4);st=[np.zeros((H_,AT),'u1') for _ in range(3)]
    def strokes(im,mk,n,ln,flow,jit,val,th,p=1.):
        A3,B3,C3=L[TT[:,0]],L[TT[:,1]],L[TT[:,2]];ar=np.linalg.norm(np.cross(B3-A3,C3-A3),axis=1)*(mk[TT].max(1)>.03);ix=nr.choice(len(TT),n,p=ar/ar.sum());u=nr.random((n,2));fl=u.sum(1)>1;u[fl]=1-u[fl];w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1);m=(mk[TT[ix]]*w).sum(1);ok=nr.random(n)<m**p;ix,w,m=ix[ok],w[ok],m[ok];P=(L[TT[ix]]*w[:,:,None]).sum(1);Q=(q[TT[ix]]*w[:,:,None]).sum(1);N_=(nn_[TT[ix]]*w[:,:,None]).sum(1);D=flow(P)+nr.normal(0,jit,P.shape);D-=N_*(D*N_).sum(1,keepdims=True);D/=np.linalg.norm(D,axis=1,keepdims=True)+1e-9
        e1,e2=B3[ix]-A3[ix],C3[ix]-A3[ix];g11,g12,g22=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1);d1,d2=(D*e1).sum(1),(D*e2).sum(1);det=g11*g22-g12**2+1e-18;a_,b_=(g22*d1-g12*d2)/det,(g11*d2-g12*d1)/det;dq=(q[TT[ix,1]]-q[TT[ix,0]])*a_[:,None]+(q[TT[ix,2]]-q[TT[ix,0]])*b_[:,None];le=ln*(.6+.8*nr.random(len(ix)))*(.5+.5*m);E_=Q+dq*le[:,None];V_=(val[0]+(val[1]-val[0])*nr.random(len(ix))).astype(int)
        order=np.argsort(V_)
        for i in order:
            if np.linalg.norm(E_[i]-Q[i])<90:cv2.line(im,tuple(np.round(Q[i]*16).astype(int)),tuple(np.round(E_[i]*16).astype(int)),int(V_[i]),th,cv2.LINE_AA,4)
    sgn=lambda P:np.sign(P[:,0:1]);dn=lambda P:np.hstack([sgn(P)*.25,-.05+0*P[:,1:2],-1+0*P[:,2:3]])
    def sf_(P):t_=(P[:,2]-ec[2])/(top-ec[2]);up=np.clip((t_-.5)/.3,0,1)[:,None];return np.hstack([sgn(P)*.2,.9*(1-up)-.55*up,-.7*(1-up)-.1*up])
    if male:strokes(st[0],beard,52000,.0052,dn,.33,(110,255),1);strokes(st[1],np.clip(beard*1.05,0,1),60000,.0011,dn,.5,(90,230),1)
    strokes(st[2],sca,95000,.0040,sf_,.22,(110,255),1,1.4);cv2.imwrite(f'{OUT}/look/strokes_{g}.webp',np.stack(st[::-1],-1),[cv2.IMWRITE_WEBP_QUALITY,80])
    # darkening in the corners: eye sockets, nostrils, behind the ears, under the chin
    bb=BVHTree.FromPolygons([tuple(x) for x in v0[body]],sub(v0,F,body)[1]);g_=np.random.default_rng(1);dirs=g_.normal(size=(64,3));dirs/=np.linalg.norm(dirs,axis=1,keepdims=True);ao=np.ones(len(L));cache={}
    for i,s_ in enumerate(src):
        if s_ in cache:ao[i]=cache[s_];continue
        n_=nn_[i];d=dirs*np.sign(dirs@n_)[:,None];w=d@n_;o=Vector(L[i]+n_*.0010);h=0
        for a_,c in zip(d,w):
            x=bb.ray_cast(o,Vector(a_),.08)
            if x[0] is not None:h+=c*(1-x[3]/.08)
        ao[i]=cache[s_]=1-h/w.sum()
    ear3=(np.abs(L[:,0])>.066)&(np.abs(z-(ec[2]-.02))<.045)&(L[:,1]>yf+.07)&(L[:,1]<yf+.14)
    part('skin',L,f,nuv,W[src],refs=[ref(i) for i in src],weld=src,at=dict(tint=np.stack([lip,ear3*1.,np.clip((yf+.06-L[:,1])/.06,0,1)],1),ao=np.stack([ao,beard,sca],1)))
    print('ao',ao.min().round(2),ao.mean().round(2));skinT=TT
    # --- things that sit on the face follow three points of the skin
    def prox(name,p,w=None,at=None,only=None,tex=None,cls=None,hairw=False,f_=None):
        V=fit(p,v0);ff,fu=p['f'],p['fu']
        if only is not None:k=[i for i,x in enumerate(ff) if only(x,fu[i],V)];ff=[ff[i] for i in k];fu=[fu[i] for i in k]
        s,u,nf=split(V,ff,fu,p['uv']);w_=(W[p['refs'][s]]*p['w'][s][:,:,None]).sum(1);w_=np.maximum(w_,0);w_/=np.maximum(w_.sum(1,keepdims=True),1e-9)
        if hairw:
            g_=np.clip((neck+.02-V[s][:,2])/.13,0,1);w_=np.zeros_like(w_);w_[:,bi['head']]=1-g_;w_[:,bi['spine_03']]=g_
        return V,s,u,nf,w_
    def strand(p,V):
        D=np.zeros_like(V)
        for x,u in zip(p['f'],p['fu']):
            a,b_,c=V[x[0]],V[x[1]],V[x[2]];ua,ub,uc=p['uv'][u[0]],p['uv'][u[1]],p['uv'][u[2]];d1,d2=ub-ua,uc-ua;det=d1[0]*d2[1]-d1[1]*d2[0]
            if abs(det)<1e-12:continue
            t_=((c-a)*d1[0]-(b_-a)*d2[0])/det;l=np.linalg.norm(t_)
            if l<1e-9:continue
            t_/=l
            for i in x:D[i]+=t_*(1 if D[i]@t_>=0 else -1)
        return D/np.maximum(np.linalg.norm(D,axis=1,keepdims=True),1e-9)
    def follow(p,s):return np.array([[ref(int(i)) for i in p['refs'][k]] for k in s]),p['w'][s]
    p=pack('eyes_high-poly');V=fit(p,v0);cc=comps(p);im=None;ALPHA=cv2.imread(TX+'eyes_brown.png',-1)
    al=np.array([ALPHA[min(1023,int((1-p['uv'][j[0]][1])*1024)),min(1023,int(p['uv'][j[0]][0]*1024)),3] for j in p['fu']])
    for n,sg in(('eyeL',1),('eyeR',-1)):
        ok=lambda x,u,V,sg=sg:V[x[0]][0]*sg>0
        ks=[i for i,x in enumerate(p['f']) if V[x[0]][0]*sg>0 and al[i]>60];sel=set(ks);ids={i:0 for i in ks};fx=[p['f'][i] for i in ks];fu=[p['fu'][i] for i in ks];s,u,nf=split(V,fx,fu,p['uv']);P=V[s];c=(P.max(0)+P.min(0))/2;R_=(P[:,2].max()-P[:,2].min())/2;head_eye[n]=c.tolist();w=np.zeros((len(s),len(bones)));w[:,bi['head']]=1;r,rw=follow(p,s);part(n,P,nf,u,w,r,rw,at=dict(iris=(P-c)/R_*.98))
    for n,l in(('brow',[1,2,3,5,9,12] if male else [1,4,6,7,8,10]),):
        for j,k in enumerate(l):q_=pack(f'eyebrows_eyebrow{k:03d}');V,s,u,nf,w=prox('',q_);r,rw=follow(q_,s);N_=normals(V,q_['f'])[s];part(f'brow{j}',V[s]+np.array([0,-.0006,0]),nf,u,w,r,rw);img=cv2.imread(q_['tex'],-1);cv2.imwrite(f'{OUT}/look/brow_{g}{j}.webp',cv2.resize(img[...,3],(256,256),interpolation=3),[cv2.IMWRITE_WEBP_QUALITY,85])
    q_=pack('eyelashes_eyelashes0'+('1' if male else '4'));V,s,u,nf,w=prox('',q_);r,rw=follow(q_,s);part('lash',V[s],nf,u,w,r,rw);cv2.imwrite(f'{OUT}/look/lash_{g}.webp',cv2.imread(q_['tex'],-1)[...,3],[cv2.IMWRITE_WEBP_QUALITY,85])
    q_=pack('teeth_teeth_base');V,s,u,nf,w=prox('',q_);r,rw=follow(q_,s);part('teeth',V[s],nf,u,w,r,rw);head['teeth']=1;cv2.imwrite(f'{OUT}/look/teeth.webp',cv2.resize(cv2.imread(q_['tex'],-1)[...,:3],(512,512),interpolation=3),[cv2.IMWRITE_WEBP_QUALITY,80])
    q_=pack('tongue_tongue01');V,s,u,nf,w=prox('',q_);r,rw=follow(q_,s);part('tongue',V[s],nf,u,w,r,rw)
    # --- hair
    for n,x in HAIR[g].items():
        q_=pack(x) if isinstance(x,str) else mhjson(*x);V,s,u,nf,w=prox('',q_,hairw=True);r,rw=follow(q_,s);N_=normals(V,q_['f']);ce=np.array([0,(yf+yb)/2,ec[2]+.02]);out_=V-ce;out_/=np.linalg.norm(out_,axis=1,keepdims=True);N_*=np.where((N_*out_).sum(1,keepdims=True)<0,-1,1);N_=N_*.75+out_*.25;N_/=np.linalg.norm(N_,axis=1,keepdims=True)
        # inner layers are darker
        z_=np.linalg.norm((V-ce)*np.array([1,1,.9]),axis=1);dp=np.clip((z_-np.percentile(z_[V[:,2]>ec[2]],8))/.03,0,1);part('hair_'+n,V[s],nf,u,w,r,rw,N=N_[s],at=dict(lay=np.stack([dp[s],0*dp[s],0*dp[s]],1),tang=strand(q_,V)[s]))
        dye=q_['tex'].replace('.png','_dye.png');img=cv2.imread(dye if os.path.exists(dye) else q_['tex'],-1);print(n,img.shape,os.path.basename(dye) if os.path.exists(dye) else 'orig')
        if img.shape[2]==3:img=np.dstack([img,np.full(img.shape[:2],255,'u1')])
        gr=cv2.cvtColor(img[...,:3],6).astype('f4');k=img[...,3]>40;m=np.median(gr[k]);gr=np.clip(gr*(150/m) if m<120 else 150+(gr-m)*.75,0,255);n_=1024 if img.shape[0]>=1024 else 512;im=np.dstack([gr.astype('u1')]*3+[img[...,3]]);im=cv2.resize(im,(n_,n_),interpolation=3);blur=cv2.blur(im[...,:3],(31,31));im[...,:3]=np.where(im[...,3:]>4,im[...,:3],blur);cv2.imwrite(f'{OUT}/look/hair_{g}_{n}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,82])
    curls(L,TT,sca,nn_,src,ec,neck,top,part,ref,W,bi,g,male)
    if male:
        for n,x in(('beard',('hair/Full_beard/Full_beard.json','hair/Full_beard/textures/Full_beard_black_diff.png')),('stache',('hair/Moustache/Moustache.json','hair/Moustache/textures/Moustache_black_diff.png'))):
            q_=mhjson(*x);V,s,u,nf,w=prox('',q_);r,rw=follow(q_,s);part(n,V[s],nf,u,w,r,rw,at=dict(lay=np.ones((len(s),3)),tang=strand(q_,V)[s]));img=cv2.imread(q_['tex'],-1);gr=cv2.cvtColor(img[...,:3],6).astype('f4');m=np.median(gr[img[...,3]>60]);im=np.dstack([np.clip(gr*(130/max(m,4)),30,255).astype('u1')]*3+[img[...,3]]);cv2.imwrite(f'{OUT}/look/{n}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,82])
    # --- clothes
    fits={}
    for n,o in FITS.items():
        if n=='tie' and not male:continue
        if isinstance(o,dict):o=o[g]
        q_=pack('outfit_'+o);V,s,u,nf,w=prox('',q_);cl=o.replace('toigo_','').replace('male_','' if not o.startswith('female') else 'male_').replace('-','_');key=n if not isinstance(FITS[n],dict) else n+'_'+g
        part('fit_'+n,V[s],nf,u,w,weld=s);head.setdefault('tex',{})[n+'_'+g]=key;clothtex(o,q_,V,key)
        # which skin faces stay visible with these clothes
        gb=BVHTree.FromPolygons([tuple(x) for x in V],q_['f']);hid=np.zeros(len(src),bool);ch={}
        for i,s_ in enumerate(src):
            if s_ in ch:hid[i]=ch[s_];continue
            a=gb.ray_cast(Vector(L[i]-nn_[i]*.012),Vector(nn_[i]),.075);ch[s_]=hid[i]=a[0] is not None
        ne={}
        for x in f:
            for a in x:ne.setdefault(src[a],set()).update(src[b] for b in x)
        hs={s_ for s_ in ch if ch[s_]};core={s_ for s_ in hs if ne[s_]<=hs};vis=np.array([not all(src[i] in core for i in t_) for t_ in skinT]);fits[n]=dict(skin=put(skinT[vis].ravel(),'u16'));print(g,n,'visible skin',vis.sum(),'of',len(vis))
    for j,o in enumerate(('shoes_shoes03','shoes_shoes05')):q_=pack(o);V,s,u,nf,w=prox('',q_);part(f'shoes{j}',V[s],nf,u,w,weld=s);male and cv2.imwrite(f'{OUT}/look/shoes{j}.webp',cv2.resize(cv2.imread(q_['tex']),(512,512),interpolation=3),[cv2.IMWRITE_WEBP_QUALITY,80])
    # --- headscarf
    if not male:scarf(v0,F,has,W,body,ec,yf,yb,top,neck,J,part,ref,bi)
    B=[dict(name=x.name,parent=bi[x.parent.name] if x.parent else -1,head=[round(float(q),5) for q in x.head_local],tail=[round(float(q),5) for q in x.tail_local]) for x in bones];bs=np.array(base)
    head[g]=dict(bones=B,parts=parts,fits=fits,base=dict(n=len(bs),mo={n:put(MM[i][bs]*MS,'i16') for i,n in enumerate(names) if np.abs(MM[i][bs]).max()>2e-4}),eye=dict(head_eye),ec=ec.tolist(),yf=float(yf),top=float(top),neck=float(neck),pel=float(pel),arm=[J[x].tolist() for x in('upperarm_l','lowerarm_l','hand_l')]);bpy.data.objects.remove(b);bpy.data.objects.remove(rig)
done=set()
def curls(L,TT,sca,nn_,src,ec,neck,top,part,ref,W,bi,g,male):
    nr=np.random.default_rng(7);A3,B3,C3=L[TT[:,0]],L[TT[:,1]],L[TT[:,2]];ar=np.linalg.norm(np.cross(B3-A3,C3-A3),axis=1)*(sca[TT].min(1)>.10);n=2300 if male else 1700;ix=nr.choice(len(TT),n,p=ar/ar.sum());u=nr.random((n,2));fl=u.sum(1)>1;u[fl]=1-u[fl];w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1);P=(L[TT[ix]]*w[:,:,None]).sum(1);N=(nn_[TT[ix]]*w[:,:,None]).sum(1);N/=np.linalg.norm(N,axis=1,keepdims=True);t=np.clip((P[:,2]-ec[2])/(top-ec[2]),-.6,1);ln=np.interp(t,[-.6,-.1,.35,.75,1],[.008,.013,.027,.046,.050] if male else [.050,.062,.078,.092,.098])*(.75+.5*nr.random(n))*np.clip((sca[TT[ix]]*w).sum(1)*1.6,.45,1);K=9 if male else 12;V=[];F_=[];U=[];Nn=[];Tn=[];S_=[];ly=[]
    for i in range(n):
        nn=N[i];a=np.cross(nn,[0,0,1.]);a/=np.linalg.norm(a)+1e-9;b=np.cross(nn,a);ph=nr.random()*6.283;r=(.0042+.0030*nr.random())*min(1,ln[i]/.03)*(1 if male else 1.2);turn=(1.1+.9*nr.random())*(1 if male else 1.5)*(1 if nr.random()<.5 else -1);droop=np.array([0,0,-1.])*((.55 if male else .62)*ln[i]);wd=(.0072 if male else .0105)*(.7+.6*nr.random())*(1 if ln[i]>.02 else .7);cs=[]
        for k in range(K):s=k/(K-1);q=s*turn*6.283+ph;cs.append(P[i]-nn*.002+nn*(ln[i]*s*(1-.25*s) if male else .052*math.sin(min(1,s*2.2)*1.57)*(1-.25*s))+(a*math.cos(q)+b*math.sin(q)-(a*math.cos(ph)+b*math.sin(ph))*(1-s))*r*min(1,s*2.5)+droop*s*s+a*0)
        cs=np.array(cs)
        if ((cs[:,1]<ec[1]+.045)&(np.abs(cs[:,0])<.066)&(cs[:,2]<ec[2]+.062)).any():continue
        tg=np.gradient(cs,axis=0);tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9;b0=len(V);uo=nr.integers(0,4)/4
        for k in range(K):
            s=k/(K-1);q=s*turn*6.283+ph;ou=a*math.cos(q)+b*math.sin(q);sd=np.cross(tg[k],ou);sd/=np.linalg.norm(sd)+1e-9;nm=ou*.55+nn*.6;nm/=np.linalg.norm(nm)
            for e in(-1,1):V.append(cs[k]+sd*wd*.5*e*(1-.5*s**3));U.append((uo+(.245 if e>0 else .005),.01+.98*s));Nn.append(nm);Tn.append(tg[k]);S_.append(int(src[TT[ix[i],0]]));ly.append(min(1,.15+1.1*s))
        for k in range(K-1):c=b0+k*2;F_.append([c,c+1,c+3,c+2])
    V=np.array(V);w=np.zeros((len(V),W.shape[1]));gl=np.clip((neck+.02-V[:,2])/.13,0,1);w[:,bi['head']]=1-gl;w[:,bi['spine_03']]=gl;part('hair_curly',V,F_,np.array(U),w,refs=np.array([[ref(i)]*3 for i in S_]),rw=np.tile([1.,0,0],(len(V),1)),N=np.array(Nn),at=dict(lay=np.stack([ly]*3,1),tang=np.array(Tn)))
    im=np.zeros((512,512,4),'u1');im[...,:3]=120
    for s in range(4):
        for i in range(70):
            x0=s*128+8+nr.random()*112;x1=s*128+64+(x0-s*128-64)*.55+nr.normal(0,8);l_=512*(.72+.28*nr.random());c=int(70+175*nr.random());pts=np.array([[(x0+(x1-x0)*(q/12)**1.5+3*math.sin(q*.9+i)),512-l_*q/12] for q in range(13)]);pts[:,0]=np.clip(pts[:,0],s*128+3,s*128+125);cv2.polylines(im,[np.round(pts*8).astype('i4')],False,(c,c,c,255),2 if i%3 else 3,cv2.LINE_AA,3)
    cv2.imwrite(f'{OUT}/look/hair_{g}_curly.webp',im,[cv2.IMWRITE_WEBP_QUALITY,82])
def clothtex(o,p,V,key):
    """grey detail (r), dyed with the main colour (g), accent (b); what is left keeps its own white or denim"""
    if key in done:return
    done.add(key);im=cv2.imread(p['tex']);N=1024;im=cv2.resize(im,(N,N),interpolation=3);hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);gr=cv2.cvtColor(im,6).astype('f4');cc=comps(p);z=V[:,2];cls=np.zeros((N,N),'u1') # 0 neutral 1 main 2 accent 3 denim or trousers 4 leather
    def fill(sel,c):
        for x,u in zip(p['f'],p['fu']):
            if sel(x):cv2.fillPoly(cls,[np.round(np.array([[p['uv'][j][0]*N,(1-p['uv'][j][1])*N] for j in u])).astype('i4')],c)
    size={c:(cc==c).sum() for c in np.unique(cc)};lum={}
    for c in size:
        uvs=np.array([p['uv'][j] for x,u in zip(p['f'],p['fu']) if cc[x[0]]==c for j in u]);lum[c]=gr[np.clip(((1-uvs[:,1])*N).astype(int),0,N-1),np.clip((uvs[:,0]*N).astype(int),0,N-1)].mean()
    zt={c:z[cc==c].max() for c in size};zb={c:z[cc==c].min() for c in size};suit='suit' in o and 'casual' not in o or 'elegant' in o
    fill(lambda x:True,1)
    if suit:
        if o=='male_elegantsuit01':
            box=np.zeros((N,N),bool);box[0:int(.20*N),int(.33*N):int(.48*N)]=1;tie=((im[...,0].astype(int)-im[...,2])>13)&box;tie=cv2.morphologyEx(tie.astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1'));tie=cv2.morphologyEx(tie,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(19,19)));k=(gr>78)&(tie==0);k=cv2.morphologyEx(k.astype('u1'),cv2.MORPH_CLOSE,np.ones((5,5),'u1'));k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((5,5),'u1'))>0;cls[k]=0;cls[tie>0]=2
        else:fill(lambda x:lum[cc[x[0]]]>180,0);fill(lambda x:size[cc[x[0]]]==480,2)
    elif o=='male_casualsuit01':
        # jeans, belt and shirt in one piece: tell them apart by height and colour
        b_=im[...,0].astype(int);r_=im[...,2].astype(int);fill(lambda x:z[x].mean()<1.045 and abs(V[x][:,0]).max()<.32,3)
    else:
        fill(lambda x:zt[cc[x[0]]]<1.1,3)
        if o=='male_casualsuit05':fill(lambda x:size[cc[x[0]]]==373,0)
    main=cls==1;S_=hsv[...,1]
    if o in('male_casualsuit02','female_casualsuit01','male_casualsuit06'): # take the printed logo and coloured piping off
        md=np.median(im[main],0);bad=(np.abs(im.astype(int)-md).max(2)>(38 if o!='male_casualsuit06' else 20))&main;bad=cv2.dilate(bad.astype('u1'),np.ones((9,9),'u1'));im=cv2.inpaint(im,bad,5,cv2.INPAINT_TELEA);gr=cv2.cvtColor(im,6).astype('f4');fine=np.random.default_rng(2).normal(0,3,(N,N)).astype('f4');gr=gr+cv2.GaussianBlur(fine,(0,0),1.2)*(bad>0)
    seen=np.zeros((N,N),'u1')
    for x,u in zip(p['f'],p['fu']):cv2.fillPoly(seen,[np.round(np.array([[p['uv'][j][0]*N,(1-p['uv'][j][1])*N] for j in u])).astype('i4')],1)
    seen=cv2.erode(seen,np.ones((3,3),'u1'));_,lb=cv2.distanceTransformWithLabels(1-seen,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys,xs=np.where(seen>0);near=np.zeros(lb.max()+1,int);near[lb[ys,xs]]=ys*N+xs
    d=np.zeros((N,N),'f4')
    for c in range(5):
        k=cls==c
        if k.sum()<50:continue
        m=np.median(gr[k]);d[k]=150+(gr[k]-m)*np.clip(95/max(m,30),.6,2.2)
    cls=cls.ravel()[near[lb]].reshape(N,N);
    if key in('tie','suit'):
        sm=[cv2.GaussianBlur((cls==c).astype('f4'),(0,0),3.2 if c!=2 else 1.6) for c in range(5)];cls=np.argmax(np.stack(sm),0)
    d=d.ravel()[near[lb]].reshape(N,N)
    # clear details of the original, such as belt and buttons, stay
    out=np.dstack([np.where(cls==2,255,np.where(cls==3,128,0)),np.where(cls==1,255,0),np.clip(d,8,255)]).astype('u1');cv2.imwrite(f'{OUT}/look/fit_{key}.webp',cv2.cvtColor(np.clip(d,8,255).astype('u1'),8),[cv2.IMWRITE_WEBP_QUALITY,84]);cv2.imwrite(f'{OUT}/look/fit_{key}_c.png',cv2.resize(np.dstack([out[...,0],out[...,1],np.zeros((N,N),'u1')]),(1024,1024),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_PNG_COMPRESSION,9])
    nm=p['tex'].replace('.jpg','_normal.jpg')
    if os.path.exists(nm):cv2.imwrite(f'{OUT}/look/fit_{key}_n.webp',cv2.resize(cv2.imread(nm),(1024,1024),interpolation=3),[cv2.IMWRITE_WEBP_QUALITY,82])
    head.setdefault('norm',{})[key]=os.path.exists(nm)
def scarf(v0,F,has,W,body,ec,yf,yb,top,neck,J,part,ref,bi):
    k0=body&(v0[:,2]>neck-.135+1.6*np.maximum(np.abs(v0[:,0])-.055,0))&(np.abs(v0[:,0])<.125);hv,hf,hi=sub(v0,F,k0);hi=np.array(hi);z=hv[:,2]
    ear=(np.abs(hv[:,0])>.060)&(z>ec[2]-.075)&(z<ec[2]+.05)&(hv[:,1]>yf+.05);q=lap(hv,hf,30,.5);q=np.where((np.abs(hv[:,0])>.055)[:,None]&(z>ec[2]-.09)[:,None]&(z<ec[2]+.06)[:,None],lap(q,hf,60,.5),q);n=normals(q,hf);t=np.clip((z-(neck-.02))/.09,0,1);off=.034*(1-t)+(.015+.008*np.clip((z-ec[2])/.12,0,1))*t+.012*np.clip((ec[2]-.055-z)/.05,0,1)*t
    noear=~((np.abs(hv[:,0])>.055)&(z>ec[2]-.10)&(z<ec[2]+.055))
    for _ in range(5):
        off=off+np.clip(.015-((q+n*off[:,None]-hv)*n).sum(1),0,.03)*(z>ec[2]-.02)*noear;off=lap(np.repeat(off[:,None],3,1),hf,3,.5)[:,0]
    face=(hv[:,1]<yf+.075)&((hv[:,0]/.036)**2+((z-(ec[2]-.030))/.055)**2<1);a,f,i=sub(q+n*off[:,None],hf,~face)
    # one more level of detail, then let it fall
    E={};V=a.tolist();own=[{int(x):1.} for x in hi[i]];g=[]
    def mid(p,q_):
        k=(min(p,q_),max(p,q_))
        if k not in E:E[k]=len(V);V.append(((np.array(V[p])+np.array(V[q_]))/2).tolist());d={}; [d.__setitem__(x,d.get(x,0)+y/2) for o in(own[p],own[q_]) for x,y in o.items()];own.append(d)
        return E[k]
    for x in f:
        c=len(V);V.append(np.mean([V[p] for p in x],0).tolist());d={};[d.__setitem__(p,d.get(p,0)+y/len(x)) for r in x for p,y in own[r].items()];own.append(d);m=[mid(x[j],x[(j+1)%len(x)]) for j in range(len(x))];g+=[[x[j],m[j],c,m[j-1]] for j in range(len(x))]
    V=np.array(V);sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=46;sc.frame_set(1);bv,bf2,_=sub(v0,F,body);bo=mesh_obj('col',bv+normals(bv,bf2)*(.030*np.clip((neck+.02-bv[:,2])/.05,0,1))[:,None],bf2,None);bo.modifiers.new('c','COLLISION');bo.collision.thickness_outer=.005;bo.collision.cloth_friction=25
    o=mesh_obj('g',V,g,None);md=o.modifiers.new('cl','CLOTH');q=md.settings;q.quality=5;q.mass=.18;q.tension_stiffness=12;q.compression_stiffness=8;q.shear_stiffness=3;q.bending_stiffness=.25;q.shrink_min=-.11;q.air_damping=2;md.collision_settings.distance_min=.005;md.point_cache.frame_end=46;pin=(V[:,2]>ec[2]+.035)|((V[:,1]<yf+.085)&((V[:,0]/.062)**2+((V[:,2]-(ec[2]-.030))/.088)**2<1));vg=o.vertex_groups.new(name='pin');vg.add([int(x) for x in np.where(pin)[0]],1.,'REPLACE');q.vertex_group_mass='pin'
    for fr in range(1,47):sc.frame_set(fr)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();P=np.array([x.co[:] for x in e.vertices]);print('neck',neck,'ec',ec[2],'scarf moved',np.abs(P-V).max());P=np.where(np.isfinite(P),P,V);bpy.data.objects.remove(o);bpy.data.objects.remove(bo);P=lap(P,g,4,.45)
    w=np.stack([sum(W[x]*y for x,y in d.items()) for d in own]);R_=[];rw=[]
    for d in own:it=sorted(d.items(),key=lambda x:-x[1])[:3];s_=sum(y for _,y in it);it+=[(it[0][0],0.)]*(3-len(it));R_.append([ref(x) for x,_ in it]);rw.append([y/s_ for _,y in it])
    part('hijab',P,g,np.stack([.5+P[:,0]*2,(P[:,2]-neck+.3)*1.4],1),w,refs=np.array(R_),rw=np.array(rw))
head_eye={}
for c in('brown','darkbrown','blackbrown','green','blue','grey','brownlight'):cv2.imwrite(f'{OUT}/look/eye_{c}.webp',cv2.resize(cv2.imread(TX+f'eyes_{c}.png',-1)[...,:3],(512,512),interpolation=3),[cv2.IMWRITE_WEBP_QUALITY,86])
for q in(True,False):export(q)
head['pos']=1/PS;head['morphScale']=1/MS;open(OUT+'/people.bin','wb').write(blob);head['bytes']=len(blob);json.dump(head,open(OUT+'/people.json','w'),separators=(',',':'));print('MB',len(blob)/1e6)
