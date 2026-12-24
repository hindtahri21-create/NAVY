# Every line of dialogue in 16 voices (Kokoro 82M, Apache 2.0), one sound file per voice
import sherpa_onnx,json,numpy as np,subprocess,os,re
from scipy.signal import butter,sosfilt
d='/tmp/snd/kokoro-multi-lang-v1_0/';L=json.load(open('/tmp/snd/lines.json'));O='/tmp/snd/voice';os.makedirs(O,exist_ok=True)
def tts(lex):return sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(model=d+'model.onnx',voices=d+'voices.bin',tokens=d+'tokens.txt',data_dir=d+'espeak-ng-data',dict_dir=d+'dict',lexicon=d+lex+','+d+'lexicon-zh.txt'),num_threads=2)))
V=dict(f=[3,2,9,0,7,5,21,22],m=[16,14,18,13,17,26,25,15]);sr=24000;SAY={"I'm telling the CEO!":"I'm telling the c e o!",'Aaah!':'Ahh!','Aah!':'Ah!'};hp=butter(2,90,'hp',fs=sr,output='sos');meta={};T={}
for k in range(8):
  for g in 'fm':
    sid=V[g][k];lx='lexicon-gb-en.txt' if sid>19 else 'lexicon-us-en.txt';T.setdefault(lx,None) or T.update({lx:tts(lx)});out=[];pos=.1;out.append(np.zeros(int(.1*sr)));off=[]
    for l in L:
        x=np.array(T[lx].generate(SAY.get(l,l),sid=sid,speed=1.16 if '!' in l else 1.04).samples,'f4');x=sosfilt(hp,x);e=np.convolve(np.abs(x),np.ones(240)/240,'same');w=np.where(e>.012*max(1,e.max()/.1))[0];x=x[max(0,w[0]-360):w[-1]+1400] if len(w) else x
        r=np.sqrt(np.mean(x[np.abs(x)>.02]**2)) if (np.abs(x)>.02).any() else .1;x=np.tanh(x*(.17/r))*.92;f=240;x[:f]*=np.linspace(0,1,f);x[-960:]*=np.linspace(1,0,960);off.append([round(pos,3),round(len(x)/sr,3)]);out+=[x,np.zeros(int(.12*sr))];pos+=len(x)/sr+int(.12*sr)/sr
    y=np.concatenate(out).astype('f4');n=f'{g}{k}';subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-b:a','40k',f'{O}/{n}.mp3'],input=y.tobytes(),check=True);meta[n]=off;json.dump(dict(lines=L,v=meta),open(O+'/voices.json','w'),separators=(',',':'));print(n,sid,round(pos),flush=True)
