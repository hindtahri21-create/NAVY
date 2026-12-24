import numpy as np,subprocess,os,re
def rot(ax,a):
    c,s=np.cos(a),np.sin(a);z=np.zeros_like(a);o=np.ones_like(a)
    m={'X':[[o,z,z],[z,c,-s],[z,s,c]],'Y':[[c,z,s],[z,o,z],[-s,z,c]],'Z':[[c,-s,z],[s,c,z],[z,z,o]]}[ax];return np.moveaxis(np.array(m),(0,1),(-2,-1))
class B:
    def __init__(s,id):
        f=f'/tmp/ppl/bvh/{id}.bvh'
        if not os.path.exists(f):open(f,'wb').write(subprocess.run(['git','show',f'HEAD:data/{int(id.split("_")[0]):03d}/{id}.bvh'],cwd='/tmp/src/cmu',capture_output=True).stdout)
        L=open(f).read().split('\n');s.n=[];s.par=[];s.off=[];s.ch=[];st=[];i=0;end=0
        while 'MOTION' not in L[i]:
            t=L[i].split()
            if t and t[0] in('ROOT','JOINT'):s.n.append(t[1]);s.par.append(st[-1] if st else -1);cur=len(s.n)-1;end=0
            elif t and t[0]=='End':end=1
            elif t and t[0]=='{':st.append(cur if not end else -9)
            elif t and t[0]=='}':st.pop();end=0
            elif t and t[0]=='OFFSET' and not end:s.off.append(list(map(float,t[1:4])))
            elif t and t[0]=='CHANNELS':s.ch.append(t[2:])
            i+=1
        D=np.array([list(map(float,x.split())) for x in L[i+3:] if x.strip()])[1:];s.off=np.array(s.off);s.N=len(D);s.R=np.zeros((s.N,len(s.n),3,3));s.P=np.zeros((s.N,len(s.n),3));k=0
        for j in range(len(s.n)):
            m=np.broadcast_to(np.eye(3),(s.N,3,3)).copy();o=np.broadcast_to(s.off[j],(s.N,3)).copy()
            for c in s.ch[j]:
                if c.endswith('position'):o[:,'XYZ'.index(c[0])]=D[:,k]+s.off[j]['XYZ'.index(c[0])]
                else:m=m@rot(c[0],np.radians(D[:,k]))
                k+=1
            p=s.par[j]
            if p<0:s.R[:,j]=m;s.P[:,j]=o
            else:s.R[:,j]=s.R[:,p]@m;s.P[:,j]=s.P[:,p]+(s.R[:,p]@o[:,:,None])[:,:,0]
        s.i={n:k for k,n in enumerate(s.n)};s.rest=np.zeros((len(s.n),3))
        for j in range(len(s.n)):s.rest[j]=s.off[j]+(s.rest[s.par[j]] if s.par[j]>=0 else 0)
        s.sc=.05644 # these files are in inches/.45
        s.P*=s.sc;s.rest*=s.sc
