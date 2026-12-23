import json,wave,subprocess,numpy as np
SR=48000; TL=json.load(open('timeline.json')); st=np.cumsum([0]+[x['dur'] for x in TL]); T=st[-1]; N=int(T*SR)
def rd(p): 
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True).stdout,np.float32); return a.copy()
v=np.zeros(N); fx=np.zeros(N)
def add(b,a,t,g=1): i=int(t*SR); n=min(len(a),N-i); b[i:i+n]+=a[:n]*g
for i,s in enumerate(TL):
    for k,(t,d) in s['cues'].items(): add(v,rd(f'voice/{k}.wav'),st[i]+t)
def tone(f0,f1,d,dec=6,h=.25): t=np.arange(int(d*SR))/SR; ph=2*np.pi*np.cumsum(f0+(f1-f0)*t/d)/SR; return (np.sin(ph)+h*np.sin(2*ph))*np.exp(-dec*t/d)*np.minimum(1,t*200)
bell=lambda f,d=.7: tone(f,f,d,5,.35)
rng=np.random.default_rng(1)
def flap(d=.07): n=int(d*SR); x=np.convolve(rng.normal(size=n),np.ones(40)/40,'same'); return x*np.sin(np.linspace(0,np.pi,n))*2.2
add(fx,tone(1300,480,.5,1.2,.05),.08,.10)                         # mango falling
add(fx,tone(240,130,.22,5),.6,.45)                                 # soft catch
for j,f in enumerate((784,988,1175)): add(fx,bell(f),st[0]+TL[0]['cues']['1p'][0]-.2+.08*j,.10)
c=TL[2]['cues']['3n'][0]; add(fx,tone(500,900,.25,2,.1),st[2]+c-.3,.12)
for j,f in enumerate((392,349,311)): add(fx,tone(f,f*.97,.42,3,.15),st[3]+2.2*0+.05+.28*j,.0)
for j in range(5): add(fx,flap(),st[4]+.02+.12*j,.5)
add(fx,tone(300,520,.16,4),st[4]+.6,.25)
g=TL[5]['cues']; add(fx,tone(420,840,.14,4),st[5]+g['6p'][0]+1.3,.28)
for j,f in enumerate((523,659,784,1047)): add(fx,bell(f),st[5]+g['6n'][0]-.1+.09*j,.12)
for j,f in enumerate((523,659,784,1047,1319)): add(fx,bell(f,1.0),st[6]+TL[6]['cues']['7n'][0]+TL[6]['cues']['7n'][1]+.05+.09*j,.12)
m=rd('../assets/music/upbeat-1002.mp3'); m=np.tile(m,int(np.ceil(N/len(m))))[:N]; m/=np.sqrt(np.mean(m**2))
e=np.convolve((np.abs(v)>.02).astype(float),np.ones(SR//3)/(SR//3),'same'); duck=1-.45*np.minimum(1,e*2)
vr=np.sqrt(np.mean(v[np.abs(v)>.02]**2)); t=np.arange(N)/SR
m*=vr*10**(-19/20)*duck*np.minimum(1,t/.4)*np.minimum(1,(T-t)/1.2)
mix=v+fx*.8+m; mix/=max(1,np.abs(mix).max()/.95)
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close(); print('T',T)
