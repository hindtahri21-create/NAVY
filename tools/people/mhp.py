import sys;sys.path.insert(0,'/tmp/cine')
import gzip,struct,json,os,numpy as np
A='/tmp/src/pk/x_ara3d-data-1.4.0/package/assets/';M='/tmp/src/pk/x_makehuman-data-0.0.2/package/public/data/proxies/'
def pack(p):
    b=gzip.open(A+'proxies/'+p+'.pack').read();n=struct.unpack('<I',b[4:8])[0];h=json.loads(b[8:8+n]);o=8+n;o+=(-o)%8 if False else 0
    # data begins after the header, aligned to 8
    T=dict(Uint32Array='<u4',Float32Array='<f4',Uint8Array='u1',Uint16Array='<u2',Int32Array='<i4')
    base=o
    d={a['name']:np.frombuffer(b,T[a['type']],a['length'],base+a['offset']) for a in h['arrays']};f=[];k=0
    fu=[]
    for s in map(int,d['faceSizes']):f.append(d['faceVerts'][k:k+s].tolist());fu.append(d['faceUVs'][k:k+s].tolist());k+=s
    return dict(meta=h['meta'],refs=d['refs'].reshape(-1,3).astype(int),w=d['weights'].reshape(-1,3),off=d['offsets'].reshape(-1,3),f=f,fu=fu,uv=d['uvs'].reshape(-1,2),tex=A+'textures/'+h['meta'].get('material',{}).get('diffuse',''),scale=h['meta'].get('scale'))
def fit(p,v0):
    """v0 in blender axes (x,-z,y) metres"""
    s=np.ones(3)
    mh=lambda v:np.array([v[0],v[2],-v[1]])*10
    if p['scale']:
        for i,q in enumerate(p['scale']):
            if q:s[i]=abs(mh(v0[int(q[0])])[i]-mh(v0[int(q[1])])[i])/q[2]
    o=p['off']*s*.1;return (v0[p['refs']]*p['w'][:,:,None]).sum(1)+np.stack([o[:,0],-o[:,2],o[:,1]],1)

def mhjson(n,tex):
    """older three.js style files"""
    j=json.load(open(M+n));F=j['faces'];i=0;f=[];fu=[]
    while i<len(F):
        t=F[i];i+=1;q=4 if t&1 else 3;f.append(F[i:i+q]);i+=q
        if t&2:i+=1
        if t&4:i+=1
        if t&8:fu.append(F[i:i+q]);i+=q
        else:fu.append(f[-1])
        if t&16:i+=1
        if t&32:i+=q
        if t&64:i+=1
        if t&128:i+=q
    m=j.get('metadata',{});sc=m.get('scale') if isinstance(m.get('scale'),list) else None
    return dict(meta={},refs=np.array(j['ref_vIdxs']),w=np.array(j['weights'],float),off=np.array(j['offsets'],float),f=f,fu=fu,uv=np.array(j['uvs'][0],float).reshape(-1,2),tex=M+tex,scale=sc)
