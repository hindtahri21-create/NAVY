import re
s=open('/tmp/snd/say.py').read();s=s[:s.index("V=dict(")];exec(s)
t=tts('lexicon-us-en.txt');sr=24000
for g,sid in(('f',2),('m',16)):
    for i,(w,sp) in enumerate((("Boo!",.9),("Boo!!",.75))):
        x=np.array(t.generate(w,sid=sid,speed=sp).samples,'f4');e=np.abs(x);k=np.where(e>.02)[0];x=x[max(0,k[0]-100):k[-1]+900];x=np.tanh(x/np.abs(x).max()*2.6);print(g,len(x)/sr)
        import soundfile as sf;sf.write(f'/tmp/snd/raw/me_{g}{i}.wav',x,sr)
