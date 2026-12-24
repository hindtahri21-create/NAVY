# tileable surface textures: albedo, and nx ny roughness
import numpy as np,cv2
N=1024;OUT='/home/claude/navy/docs/office/map/'
def noise(beta,seed,sx=1,sy=1,lo=1,n=N):
    r=np.random.default_rng(seed);fx=np.fft.fftfreq(n)*n/sx;fy=np.fft.fftfreq(n)[:,None]*n/sy;f=np.hypot(fx,fy);f[f<lo]=np.inf
    a=np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))*f**(-beta)).real;a-=a.mean();return a/a.std()
g=lambda a,s:cv2.GaussianBlur(np.pad(a,64,mode='wrap'),(0,0),s)[64:-64,64:-64]
def save(name,rgb,h,rough,k=1.,q=84):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k;l=np.sqrt(dx*dx+dy*dy+1)
    nr=np.stack([.5-.5*dx/l,.5+.5*dy/l,np.clip(rough,0,1)],-1);cv2.imwrite(OUT+name+'.jpg',(np.clip(rgb,0,1)[...,::-1]*255).astype('u1'),[1,q]);cv2.imwrite(OUT+name+'_n.jpg',(np.clip(nr,0,1)[...,::-1]*255).astype('u1'),[1,q-6])
C=lambda *c:np.array(c)[None,None]
Y,X=np.mgrid[0:N,0:N]
# oak floor: 8 staggered boards, 2 m tile
rgb=np.zeros((N,N,3));h=np.zeros((N,N));ro=np.zeros((N,N));B=N//8;r=np.random.default_rng(3);grain=noise(1.1,1,1,22);fine=noise(.55,2,1,60,8);rings=noise(1.7,4,1,9)
for b in range(8):
    off=[0,410,190,640,330,820,90,560][b]
    for p in range(2):
        x0=off+p*512;xs=np.arange(x0,x0+512)%N;ys=slice(b*B,(b+1)*B);sh=r.integers(0,N);G=np.roll(grain,(sh,sh*3),(0,1))[ys][:,xs];F=np.roll(fine,(sh,sh),(0,1))[ys][:,xs];R=np.roll(rings,(sh*5,sh),(0,1))[ys][:,xs]
        t=.5+.16*G+.13*np.sin(R*5.2)+.07*F;base=C(.40,.272,.170)*r.uniform(.82,1.12)*np.array([1,r.uniform(.96,1.03),r.uniform(.90,1.05)]);col=base*(.62+.72*np.clip(t,0,1)[...,None])
        e=np.minimum(np.minimum(np.arange(B),B-1-np.arange(B))[:,None],np.minimum(np.arange(512),511-np.arange(512))[None]);gap=np.clip(e/2.2,0,1);rgb[ys][:,xs]=0;rgb[np.ix_(np.arange(b*B,(b+1)*B),xs)]=col*(.25+.75*gap[...,None]);h[np.ix_(np.arange(b*B,(b+1)*B),xs)]=gap*2.2+F*.10+G*.08;ro[np.ix_(np.arange(b*B,(b+1)*B),xs)]=.40+.07*F-.05*G+(1-gap)*.4
save('oak',rgb,h,ro,.55)
# walnut veneer
G=noise(1.25,7,1,30);F=noise(.5,8,1,80,8);R=noise(1.8,9,1,7);t=np.clip(.48+.15*G+.17*np.sin(R*6)+.06*F,0,1)[...,None];save('walnut',C(.088,.056,.036)*(1-t)+C(.265,.175,.112)*t,F*.08+G*.05,.42+.05*F,.5)
# concrete panels
a=noise(1.5,11);b=noise(.8,12,1,1,6);p=np.random.default_rng(5);pits=np.zeros((N,N))
for _ in range(420):cv2.circle(pits,(int(p.integers(N)),int(p.integers(N))),int(p.integers(1,4)),1.,-1)
pits=g(pits,.8);t=(.42+.014*a+.016*b-.09*pits)[...,None];save('concrete',t*C(1,.985,.96),b*.10+a*.2-pits*1.6,.72+.05*b,.6)
# carpet: loops with a soft tone change
lp=np.sin(X*2*np.pi*128/N+np.sin(Y*2*np.pi*64/N)*.8)*np.sin(Y*2*np.pi*128/N);n=noise(.35,14,1,1,30);t=(.092+.018*n+.028*lp+.004*noise(1.4,15))[...,None];save('carpet',t*C(.95,1.02,1.16),lp*1.1+n*.7,.96+0*n,.8)
# terrazzo
t=np.ones((N,N,3))*C(.60,.585,.555);hh=np.zeros((N,N));r=np.random.default_rng(6);pal=[(.32,.30,.29),(.74,.70,.64),(.46,.33,.26),(.20,.25,.25),(.66,.55,.43)]
for i in range(2600):
    c=r.integers(0,N,2);s=r.uniform(3,15);k=r.integers(4,8);an=np.sort(r.uniform(0,6.283,k));P=np.stack([c[0]+np.cos(an)*s*r.uniform(.6,1.1,k),c[1]+np.sin(an)*s*r.uniform(.6,1.1,k)],1);col=np.array(pal[r.integers(5)])*r.uniform(.8,1.15)
    for ox in(-N,0,N):
        for oy in(-N,0,N):
            if -20<c[0]+ox<N+20 and -20<c[1]+oy<N+20:cv2.fillPoly(t,[(P+[ox,oy]).astype('i4')],col.tolist(),cv2.LINE_AA)
save('terrazzo',t*(1+.03*noise(.8,17)[...,None]),noise(.8,18)*.02,.20+.03*noise(.9,19),.3)
# glazed tiles
W,H=N//8,N//16;rgb=np.zeros((N,N,3));h=np.zeros((N,N));ro=np.zeros((N,N));r=np.random.default_rng(7);wv=noise(1.8,21,1,1,3)
for j in range(16):
    for i in range(8):
        xs=(np.arange(i*W,(i+1)*W)+(j%2)*W//2)%N;ys=np.arange(j*H,(j+1)*H);e=np.minimum(np.minimum(np.arange(H),H-1-np.arange(H))[:,None],np.minimum(np.arange(W),W-1-np.arange(W))[None]);m=np.clip((e-1.5)/3.5,0,1);c=C(.045,.150,.132)*r.uniform(.72,1.3)+r.normal(0,.004,3);I=np.ix_(ys,xs);rgb[I]=c*m[...,None]+(1-m[...,None])*C(.30,.30,.28);h[I]=np.sqrt(m)*3+wv[I]*.35*m+r.uniform(-.02,.02)*np.arange(W)[None];ro[I]=.10+(1-m)*.7
save('tile',rgb,h,ro,.6)
# plaster, fabric, leather, brushed metal
a=noise(1.2,23,1,1,3);b=noise(.4,24,1,1,20);save('plaster',(.5+.012*a+.010*b)[...,None]*C(1,1,1),b*.22+a*.12,.86+.03*b,.6)
w=np.sin(X*2*np.pi*128/N)*np.where((Y*128//N)%2==0,1,-1);n=noise(.4,25,1,1,20);save('fabric',(.5+.05*w+.06*n)[...,None]*C(1,1,1),w*.8+n*.5,.93+0*n,.8)
v=noise(.9,26,1,1,24);c=np.abs(v);cr=np.clip(c*1.6,0,1);save('leather',(.42+.12*cr+.02*noise(1.3,27))[...,None]*C(1,1,1),g(cr,1.2)*2.2,.42+.16*(1-cr),.6)
b=noise(.5,28,40,1,8);save('metal',(.5+.035*b)[...,None]*C(1,1,1),b*.10,.34+.05*b,.4)
