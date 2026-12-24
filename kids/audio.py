"""sound.py may set MUSIC='wonder-1009.mp3' and START=seconds.
audio.py STORY: voices + that story's sound effects + quiet music -> mix.wav"""
import sys,importlib
import json,wave,subprocess,numpy as np
SR=48000; TL=json.load(open('timeline.json')); st=np.cumsum([0]+[x['dur'] for x in TL]); T=st[-1]; N=int(T*SR)
def rd(p): 
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True).stdout,np.float32); return a.copy()
v=np.zeros(N); fx=np.zeros(N)
def add(b,a,t,g=1): i=int(t*SR); n=min(len(a),N-i); b[i:i+n]+=a[:n]*g
LV={k:rd(f'stories/{sys.argv[1]}/voice/{k}.wav') for s in TL for k in s['cues']}; lev=lambda a:20*np.log10(np.sqrt(np.mean(a[np.abs(a)>.02]**2))); mid=np.median([lev(a) for a in LV.values()])
for i,s in enumerate(TL):
    for k,(t,d) in s['cues'].items(): add(v,LV[k],st[i]+t,10**(np.clip(mid-lev(LV[k]),-4,4)/20))     # every line equally loud
def tone(f0,f1,d,dec=6,h=.25): t=np.arange(int(d*SR))/SR; ph=2*np.pi*np.cumsum(f0+(f1-f0)*t/d)/SR; return (np.sin(ph)+h*np.sin(2*ph))*np.exp(-dec*t/d)*np.minimum(1,t*200)
bell=lambda f,d=.7: tone(f,f,d,5,.35)
rng=np.random.default_rng(1)
def flap(d=.07): n=int(d*SR); x=np.convolve(rng.normal(size=n),np.ones(40)/40,'same'); return x*np.sin(np.linspace(0,np.pi,n))*2.2
_s=importlib.import_module(f'stories.{sys.argv[1]}.sound'); _s.sounds(lambda a,t,g=1: add(fx,a,t,g),tone,bell,flap,st,TL)
m=rd('../assets/music/'+getattr(_s,'MUSIC','upbeat-1002.mp3'))[int(getattr(_s,'START',0)*SR):]; m=np.tile(m,int(np.ceil(N/len(m))))[:N]; m/=np.sqrt(np.mean(m**2))
e=np.convolve((np.abs(v)>.02).astype(float),np.ones(SR//3)/(SR//3),'same'); duck=1-.45*np.minimum(1,e*2)
vr=np.sqrt(np.mean(v[np.abs(v)>.02]**2)); t=np.arange(N)/SR
m*=vr*10**(-19/20)*duck*np.minimum(1,t/.4)*np.minimum(1,(T-t)/1.2)
mix=v+fx*.8+m; mix/=max(1,np.abs(mix).max()/.95)
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close(); print('T',T)
