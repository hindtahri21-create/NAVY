# Recorded human movement (CMU motion capture database, mocap.cs.cmu.edu) fitted to our skeleton.
from bvh import *;import json,sys
OUT=sys.argv[1];H=json.load(open(OUT+'/people.json'))['m'];BN={b['name']:i for i,b in enumerate(H['bones'])};y3=lambda q:np.array([q[0],q[2],-q[1]]);RH={b['name']:y3(b['head']) for b in H['bones']};PAR={b['name']:H['bones'][b['parent']]['name'] if b['parent']>=0 else None for b in H['bones']}
S={'l':'Left','r':'Right'};MAP=[('pelvis','Hips'),('spine_01','LowerBack'),('spine_02','Spine'),('spine_03','Spine1'),('neck_01','Neck1'),('head','Head')]
for s in 'lr':MAP+=[('clavicle_'+s,S[s]+'Shoulder'),('upperarm_'+s,S[s]+'Arm'),('lowerarm_'+s,S[s]+'ForeArm'),('hand_'+s,S[s]+'Hand'),('thigh_'+s,S[s]+'UpLeg'),('calf_'+s,S[s]+'Leg'),('foot_'+s,S[s]+'Foot'),('ball_'+s,S[s]+'ToeBase')]
MAP=[m for m in MAP if m[0] in BN];NB=[m[0] for m in MAP];print(NB)
def arc(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def ax(v,a):
    v=np.array(v,float);v/=np.linalg.norm(v);K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
CH={'upperarm':'lowerarm','lowerarm':'hand','hand':'middle_01','thigh':'calf','calf':'foot','foot':'ball'};SC={'Arm':'ForeArm','ForeArm':'Hand','Hand':'HandIndex1','UpLeg':'Leg','Leg':'Foot','Foot':'ToeBase'}
def fit(id,a=0,b=None,flat=True):
    """global rotations of our bones, heading taken out, 120 frames a second"""
    B_=B(id);r=slice(int(a*120),None if b is None else int(b*120));R=B_.R[r];P=B_.P[r];A={}
    for m,sn in MAP:
        k=m[:-2] if m[-2]=='_' else m;s=m[-1]
        if k in CH:
            c=CH[k]+'_'+s;d=RH[c]-RH[m];o=S[s]+SC[sn[len(S[s]):]];sd=B_.rest[B_.i[o]]-B_.rest[B_.i[sn]];A[m]=arc(d,sd) if np.linalg.norm(sd)>1e-6 else np.eye(3)
        elif k=='ball':A[m]=A['foot_'+s]
        else:A[m]=np.eye(3)
    fw=R[:,B_.i['Hips']]@np.array([0,0,1.]);sh=P[:,B_.i['LeftArm']]-P[:,B_.i['RightArm']];hp=P[:,B_.i['LeftUpLeg']]-P[:,B_.i['RightUpLeg']];lat=sh*.4+hp;h=np.unwrap(np.arctan2(-lat[:,2],lat[:,0]))
    G=np.stack([R[:,B_.i[sn]]@A[m] for m,sn in MAP],1);leg=np.linalg.norm(B_.rest[B_.i['LeftLeg']]-B_.rest[B_.i['LeftUpLeg']])+np.linalg.norm(B_.rest[B_.i['LeftFoot']]-B_.rest[B_.i['LeftLeg']]);ml=np.linalg.norm(RH['calf_l']-RH['thigh_l'])+np.linalg.norm(RH['foot_l']-RH['calf_l']);k=ml/leg
    foot={s:P[:,B_.i[S[s]+'Foot']]*k for s in 'lr'};return dict(G=G,h=h,P=P[:,0]*k,foot=foot,k=k)
def turn(c,h):
    """turn everything by -h (one angle, or one per frame)"""
    h=np.broadcast_to(h,(len(c['G']),));o_=c['P'].mean(0)*np.array([1,0,1]);c=dict(c);c['P']=c['P']-o_;c['foot']={s_:v-o_ for s_,v in c['foot'].items()};Y=np.moveaxis(np.array([[np.cos(h),0*h,-np.sin(h)],[0*h,1+0*h,0*h],[np.sin(h),0*h,np.cos(h)]]),(0,1),(-2,-1));c=dict(c);c['G']=Y[:,None]@c['G'];c['P']=(Y@c['P'][:,:,None])[:,:,0];c['foot']={s:(Y@v[:,:,None])[:,:,0] for s,v in c['foot'].items()};return c
def fk(G,root):
    ix={n:i for i,n in enumerate(NB)};P={'pelvis':root}
    for n in NB[1:]:
        p=PAR[n]
        while p not in P:p=PAR[p]
        P[n]=P[p]+(G[:,ix[p]]@(RH[n]-RH[p]))
    return P
def ground(G,root):
    """feet flat when they carry weight, lowest point of the body on the floor"""
    ix={n:i for i,n in enumerate(NB)};P=fk(G,root*0)
    for s in 'lr':
        y=P['foot_'+s][:,1]-np.minimum(P['foot_l'][:,1],P['foot_r'][:,1]);f=G[:,ix['foot_'+s]]@(RH['ball_'+s]-RH['foot_'+s]);pit=np.arcsin(np.clip(f[:,1]/np.linalg.norm(f,axis=1),-1,1));r=RH['ball_'+s]-RH['foot_'+s];p0=np.arcsin(r[1]/np.linalg.norm(r));st=(y<.02);q=np.median(pit[st])-p0 if st.any() else 0
        for b in('foot_','ball_'):lat=G[:,ix['pelvis']]@np.array([1.,0,0]);G[:,ix[b+s]]=np.stack([ax(l,q) for l in lat])@G[:,ix[b+s]]
    P=fk(G,root*0);low=np.min(np.stack([P[n][:,1]-RH[n][1] for n in('foot_l','foot_r','ball_l','ball_r')]+[P[n][:,1]-o for n,o in(('calf_l',.055),('calf_r',.055),('pelvis',.12),('spine_03',.12),('head',.10),('hand_l',.03),('hand_r',.03),('lowerarm_l',.045),('lowerarm_r',.045))]),0);root=root.copy();root[:,1]=-low;return G,root
def smooth(x,s):
    k=np.exp(-.5*(np.arange(-3*s,3*s+1)/s)**2);k/=k.sum();return np.apply_along_axis(lambda v:np.convolve(np.pad(v,3*s,mode='edge'),k,'valid'),0,x)
def quat(M):
    t=M[...,0,0]+M[...,1,1]+M[...,2,2];o=np.zeros(M.shape[:-2]+(4,));f=M.reshape(-1,3,3);g=o.reshape(-1,4)
    for i,m in enumerate(f):
        t=np.trace(m)
        if t>0:s=np.sqrt(t+1)*2;g[i]=[(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s,.25*s]
        else:
            j=int(np.argmax(np.diag(m)));k,l=(j+1)%3,(j+2)%3;s=np.sqrt(max(1e-9,1+m[j,j]-m[k,k]-m[l,l]))*2;q=np.zeros(4);q[j]=.25*s;q[k]=(m[k,j]+m[j,k])/s;q[l]=(m[l,j]+m[j,l])/s;q[3]=(m[l,k]-m[k,l])/s;g[i]=q
    q=g.reshape(o.shape)
    for i in range(1,len(q)):sg=np.sign((q[i]*q[i-1]).sum(-1,keepdims=True));sg[sg==0]=1;q[i]*=sg
    return q
def samp(x,t):
    i=np.clip(t.astype(int),0,len(x)-2);f=(t-i).reshape((-1,)+(1,)*(x.ndim-1));y=x[i]*(1-f)+x[i+1]*f;return y
nz=lambda q:q/np.linalg.norm(q,axis=-1,keepdims=True)
CL={}
def gait(name,id,a=0,b=None,pick=1,n=32):
    c=fit(id,a,b);d=c['P'][-1]-c['P'][0];c=turn(c,np.arctan2(d[0],d[2]));f=c['foot']['l'];r=c['foot']['r'];rel=(f-r)[:,2];rel=smooth(rel[:,None],4)[:,0]
    # the left heel lands when that foot is farthest ahead
    pk=[i for i in range(8,len(rel)-8) if rel[i]==rel[i-8:i+9].max() and rel[i]>.15*rel.max()+.1];print(name,id,'strikes',[round(p/120,2) for p in pk]);i0,i1=pk[min(pick,len(pk)-2)],pk[min(pick,len(pk)-2)+1]
    q=quat(c['G']);P=c['P'];dist=P[i1,2]-P[i0,2];T=(i1-i0)/120;m=int(.12*(i1-i0));t=np.linspace(i0,i1,n+1)[:-1];Q=samp(q,t);R=samp(P,t);ph=np.arange(n)/n;R[:,2]-=R[0,2]+dist*ph;dx=P[i1,0]-P[i0,0];R[:,0]-=dx*ph
    e=samp(q,np.array([float(i1)]))[0];e*=np.sign((e*Q[0]).sum(-1,keepdims=True));dl=Q[0]-e
    Q=nz(Q+dl[None]*(ph[:,None,None]-.5)*1.0+dl[None]*.5*0);R[:,1]+=(P[i0,1]-P[i1,1])*ph;R-=R.mean(0)*np.array([1,0,1])
    # rebuild on our own legs
    G=mat(Q);G,R=ground(G,R);CL[name]=dict(Q=quat(G),R=R,loop=1,dist=float(dist),dur=float(T));print('   ',round(dist,2),'m in',round(T,2),'s =',round(dist/T,2),'m/s','height',R[:,1].min().round(3),R[:,1].max().round(3))
def mat(q):
    x,y,z,w=np.moveaxis(nz(q),-1,0);return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def loop(name,id,a,b,fps=20,fade=.9,head=True):
    c=fit(id,a,b);c=turn(c,smooth(c['h'][:,None],60)[:,0] if head else np.median(c['h']));t=np.arange(0,len(c['G'])-1,120/fps);Q=samp(quat(c['G']),t);R=samp(c['P'],t);R=R-smooth(R,20)*np.array([1,0,1])*0;R-=R.mean(0)*np.array([1,0,1]);k=int(fade*fps);w=(np.arange(k)+1)/(k+1);w=(w*w*(3-2*w));A=Q[-k:]*np.sign((Q[-k:]*Q[:k]).sum(-1,keepdims=True));Q[:k]=nz(A*(1-w)[:,None,None]+Q[:k]*w[:,None,None]);R[:k]=R[-k:]*(1-w)[:,None]+R[:k]*w[:,None];Q,R=Q[:-k],R[:-k];G=mat(Q);G,R=ground(G,R);CL[name]=dict(Q=quat(G),R=R,loop=1,fps=fps);print(name,len(Q),'sway',np.ptp(R,0).round(3))
def shot(name,id,a,b,fps=30):
    c=fit(id,a,b);c=turn(c,c['h'][0]);t=np.arange(0,len(c['G'])-1,120/fps);Q=samp(quat(c['G']),t);R=samp(c['P'],t);R-=R[0]*np.array([1,0,1]);G=mat(Q);G,R=ground(G,R);CL[name]=dict(Q=quat(G),R=R,loop=0,fps=fps);print(name,len(Q))
gait('walk0','07_01');gait('walk1','16_15',.6);gait('walk2','35_01',.2);gait('walk3','91_36',1.);gait('run','35_17',0,None,0,24)
loop('idle0','77_02',.2,7.7);loop('idle1','18_08',2.,9.6);loop('idle2','40_11',2.5,9.)
loop('talk','18_08',9.3,16.8,24,.5);loop('argue','80_48',1.,9.,24,.5);loop('laugh','13_14',1.6,9.4,24,.6)
# trip: down fast, lie there, get up again
c=fit('140_01',.9,6.6);hh=c['h'];c=turn(c,smooth(hh[:,None],40)[:,0]);q=quat(c['G']);P=c['P']
n1=int(.95*30);u=np.linspace(0,1,n1);t1=(len(q)-1-60)*(1-u**1.9);n2=26;t2=np.linspace(0,8,n2);n3=int((len(q)-1)/120/1.45*30);t3=np.linspace(8,len(q)-2,n3);t=np.concatenate([t1,t2,t3]);Q=samp(q,t);R=samp(P,t);R-=R[0]*np.array([1,0,1]);e=(R[-1]-R[0])*np.array([1,0,1]);R-=e*np.linspace(0,1,len(R))[:,None]**2;Q=np.concatenate([Q]);G=mat(nz(Q));G,R=ground(G,R);CL['trip']=dict(Q=quat(G),R=R,loop=0,fps=30);print('trip',len(Q)/30,'s, lies',R[:,1].min())
blob=bytearray();head={'bones':NB,'hip':float(RH['pelvis'][1]),'clips':{}}
for n,c in CL.items():
    while len(blob)%4:blob.append(0)
    o=len(blob);blob.extend((nz(c['Q'])*32767).round().astype('<i2').tobytes());
    while len(blob)%4:blob.append(0)
    r=len(blob);blob.extend((c['R']*np.array([1,1,1])).astype('<f4').tobytes());head['clips'][n]=dict(n=len(c['Q']),q=o,r=r,**{k:c[k] for k in('loop','dist','dur','fps') if k in c})
open(OUT+'/moves.bin','wb').write(blob);json.dump(head,open(OUT+'/moves.json','w'),separators=(',',':'));print('KB',len(blob)/1000)
import pickle;pickle.dump((CL,NB),open('/tmp/ppl/cl.pkl','wb'))
