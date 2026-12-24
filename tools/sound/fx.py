# Recorded sound effects (all CC0) cut to start exactly at the hit, joined in one file
import subprocess,glob,json,numpy as np,sys
from scipy.signal import butter,sosfilt
R='/tmp/snd/raw/';sr=44100;OUT=sys.argv[1]
def rd(f):return np.frombuffer(subprocess.run(['ffmpeg','-v','quiet','-i',f,'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True).stdout,'f4').copy()
def G(*p):return sorted(sum([glob.glob(R+x) for x in p],[]))
lp=lambda x,f:sosfilt(butter(2,f,'lp',fs=sr,output='sos'),x);hp=lambda x,f:sosfilt(butter(2,f,'hp',fs=sr,output='sos'),x)
def cut(x,a=0,d=None,th=.10,pk=.9,lead=.003,fade=.03,on=True):
    x=x[int(a*sr):];p=np.abs(x).max()
    if on:x=x[max(0,int(np.argmax(np.abs(x)>th*p)-lead*sr)):]
    if d:x=x[:int(d*sr)]
    t=np.abs(x)>.012*p
    if on and t.any():x=x[:len(x)-int(np.argmax(t[::-1]))+int(.02*sr)]
    x=x/np.abs(x).max()*pk;f=min(int(fade*sr),len(x)//3);x[-f:]*=np.linspace(1,0,f);return x
def mix(*l):
    n=max(len(a)+int(o*sr) for a,o,_ in l);y=np.zeros(n)
    for a,o,g in l:i=int(o*sr);y[i:i+len(a)]+=a*g
    return y/max(1e-6,np.abs(y).max())*.9
S={}
def add(n,L,**k):S[n]=[cut(rd(f),**k) for f in L]
slap=cut(rd(R+'lv_17_Slap.wav'),th=.35);clap=cut(rd(R+'lv_39_HandClap.wav'),th=.35)
pn=[cut(rd(f)) for f in G('FGHTImpt_PunchRegular*')]
S['slap']=[mix((slap,0,1),(lp(p,900),0,g)) for p,g in zip(pn[:4],(.35,.5,.25,.42))]
S['clap']=[clap,mix((clap,0,1),(slap,0,.35))]
add('kick',G('FGHTImpt_Kick*'),d=.6);add('fall',G('ki_impact_soft_heavy*'));S['fall']=[mix((a,0,1),(lp(p,500),0,.8)) for a,p in zip(S['fall'],pn)]
add('soft',G('ki_impact_soft_medium*'));add('wood',G('ki_impact_wood_light*','ki_impact_generic_light*'));add('ceramic',G('ki_impact_plate_light*','CERMImpt*'),d=.6);add('book',G('kr_book_place*'));add('metal',G('METLImpt_MetalObjDrop_OS_01*'),d=.6);add('plastic',G('PLAS*'));add('paper',G('lv_paper*'),th=.2)
add('stepwood',G('FEETHmn_ShoeWoodWalk*'));add('runwood',G('FEETHmn_ShoeWoodRun*'));add('stepcarpet',G('ki_footstep_carpet*'));add('steptile',G('FEETHmn_ShoeConcreteWalk*'),d=.3);add('runtile',G('FEETHmn_ShoeConcreteRun*'));add('land',G('FEETHmn_ShoeWoodLand*'))
add('whoosh',G('WHSH*'),th=.15);add('throw',G('SWSH_Swoosh_OS_0[1346]*'),th=.2,d=.5)
add('bell',[R+'lv_bell_01.ogg']);add('knock',G('DOORKnck*'));add('switch',G('MECHSwtch*'),d=.4);add('dooropen',G('DOORHdwr_OfficeDoorKnob*'));add('doorclose',G('DOORWood*'))
S['dooropen']=[mix((S['dooropen'][0],0,.7),(cut(rd(f)),.32,.35)) for f in G('kr_creak_[12]*')]
add('roll',G('lv_Chair_Roll_[123]*'),a=.4,d=.95,fade=.25);add('creak',G('kr_creak*','kr_drop_leather*'));add('cloth',G('kr_cloth_[1234]*','CLOTHMvmt*'),th=.2)
add('eat',G('lv_eat*'));add('cough',G('lv_cough*'));add('breath',G('lv_breath*'))
for g,w in(('f','Fem'),('m','Male')):
    F='Female' if g=='f' else 'Male';add('hurt_'+g,G(f'VOX{w}_{F}*Hurt*'),th=.08);add('laugh_'+g,G(f'VOXLaff_{F}*'),th=.06);add('gasp_'+g,G(f'VOXEfrt_{F}*'),th=.08)
add('boo_f',G('me_f*'));add('boo_m',G('me_m*'))
add('pillow',G('ki_impact_soft_medium*'));S['pillow']=[mix((lp(a,1800),0,1),(b,0,.6)) for a,b in zip(S['pillow'],S['cloth'])]
add('squeak',[R+'sq_1.wav'],d=.7);S['squeak']+=[cut(np.interp(np.arange(0,len(S['squeak'][0]),k),np.arange(len(S['squeak'][0])),S['squeak'][0])) for k in(1.25,1.5)]
add('boing',G('toon_*'),d=.9);S['boing']=[mix((b,.01,.8),(p,0,.7)) for b,p in zip(S['boing'],S['soft'])]
add('papersl',G('lv_paper_0[124]*'),th=.3,d=.35);S['papersl']=[mix((slap,0,.8),(hp(a,900),0,.7)) for a in S['papersl']]
S['foam']=[mix((lp(a,2600),0,1),(hp(slap,1200),0,.25)) for a in S['soft'][:4]]
add('ding',G('lv_bell_02*'));add('lift',G('DOORHdwr_OfficeDoorLock*'))
w=rd(R+'WATRPlmb_FaucetWaterRun_LOOP_01.ogg');m=rd(R+'MACHMisc_MachineGeneric_LOOP_02.ogg')
def env(x,a,b):x=x.copy();i,j=int(a*sr),int(b*sr);x[:i]*=np.linspace(0,1,i);x[-j:]*=np.linspace(1,0,j);return x
pour=env(lp(w[sr*3:sr*3+int(2.0*sr)],2600),.12,.25);mach=env(m[sr*5:sr*5+int(2.6*sr)],.15,.5);S['brew']=[mix((mach/np.abs(mach).max(),0,.55),(pour/np.abs(pour).max(),.35,.8))]
S['wash']=[mix((cut(rd(R+'WATRPlmb_FaucetOn_OS_01.ogg')),0,.7),(env(w[sr*8:sr*8+int(2.2*sr)],.3,.2),.5,.6),(cut(rd(R+'WATRPlmb_FaucetOff_OS_01.ogg')),2.4,.7))]
S['flush']=[cut(rd(R+'WATRPlmb_ToiletFlushAmerican_OS_01.ogg'),d=8.5,fade=2.5)]
k=rd(R+'UIClick_KeyboardTyping_OS_01.ogg');S['type']=[cut(k,a=a,d=2.4,fade=.1) for a in(.3,3.2,6.4,9.8,13)]+[cut(rd(R+f),d=3) for f in('fs_fs-447909-keyboard-typing.ogg','fs_fs-79388-keyboard-typing-wav.ogg')]
pos=.1;Y=[np.zeros(int(.1*sr))];J={}
for n,L in S.items():
    J[n]=[]
    for x in L:J[n].append([round(pos,3),round(len(x)/sr,3)]);pad=int(.12*sr);Y+=[x,np.zeros(pad)];pos+=(len(x)+pad)/sr
    assert L,n
enc=lambda y,f,b,c=1:subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac',str(c),'-i','-','-b:a',b,f],input=y.astype('<f4').tobytes(),check=True)
enc(np.concatenate(Y),OUT+'/fx.mp3','96k')
# the room itself: air, ventilation and far away voices, 24 s without a seam
def loop(x,T=24,X=3):n,q=int(T*sr),int(X*sr);y=x[:n+q].copy();w_=np.linspace(0,1,q);y[:q]=y[:q]*np.sqrt(w_)+y[n:n+q]*np.sqrt(1-w_);return y[:n]
nz=lambda x:x/np.sqrt((x**2).mean())
a=nz(loop(rd(R+'AMBHome_RoomTone_LOOP_01.ogg')));h=rd(R+'MACHHvac_HVAC_LOOP_01.ogg');h=nz(loop(lp(np.concatenate([h,h]),700)));c=nz(loop(lp(rd(R+'CRWDConv_Restaurant_LOOP_01.ogg'),1500)))
y=.5*a+.5*h+.32*c;y=y/np.abs(y).max()*.8;y=np.concatenate([y[-int(.1*sr):],y,y[:int(.2*sr)]]);enc(y,OUT+'/room.mp3','64k');J['_room']=[.1,24]
def tune(f,n):
    x=rd('/tmp/snd/r2/'+f);x=x/np.abs(x).max()*.8;d=len(x)/sr;y=np.concatenate([x[-int(.1*sr):],x,x[:int(.2*sr)]]);enc(y,OUT+'/'+n+'.mp3','96k');J['_'+n]=[.1,round(d,4)]
tune('lounge.wav','red')
json.dump(J,open(OUT+'/fx.json','w'),separators=(',',':'));print(round(pos),'s',{n:len(L) for n,L in S.items()})
