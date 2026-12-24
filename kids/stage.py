"""Shared stage for every Nanhe Munne Bacche story: timing from the voices, and poses for Pihu, Gappu, Mithu."""
import sys,json,wave,os,numpy as np
from cast import *
from costumes import *
from places2 import *
from places3 import *
from places4 import *
from bpy_extras.object_utils import world_to_camera_view as w2c
FPS=24; W,H_=1080,1920; HERE=os.getcwd()
DIR=[None]; TL=[]
def ln(k): w=wave.open(f'{DIR[0]}/voice/{k}.wav'); return np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768
A={}
def env(k,t):
    if k not in A:
        a=ln(k); n=2000; A[k]=np.sqrt(np.array([np.mean(a[i:i+n]**2) for i in range(0,len(a),n)])); A[k]/=np.percentile(A[k],90)
    i=int(t*24); return float(np.clip(A[k][i]*1.05-.12,0,1)) if 0<=i<len(A[k]) else 0
D=lambda k: len(ln(k))/48000
def load(story):
    """read stories/<story>/lines.json and its voices, fill TL (one entry a scene) and write timeline.json"""
    DIR[0]=f'stories/{story}'; TL.clear()
    for sc in json.load(open(f'{DIR[0]}/lines.json',encoding='utf-8'))['scenes']:
        t=sc['lead']; c={}
        for k,g in sc['lines']: c[k]=(round(t,3),round(D(k),3)); t+=D(k)+g
        TL.append(dict(dur=round(t*FPS+.5)//1/FPS,cues=c))
    json.dump(TL,open('timeline.json','w'))
sm=lambda a,b,t:(lambda x:x*x*(3-2*x))(min(1,max(0,(t-a)/(b-a))))
S=math.sin; TAU=2*math.pi
def mix(a,b,k): return tuple(x+(y-x)*k for x,y in zip(a,b))
def lid(e,bl):
    if 'arc' not in e:
        r=max(c.scale.x for c in e.children); a=tube(M('#2B1A16',.42,.25),[(r*x,-r*(.52-.3*x*x),-r*.42*(1-x*x)+r*.1) for x in(-.95,-.6,-.2,.2,.6,.95)],[r*.05,r*.1,r*.12,r*.12,r*.1,r*.05],e); e['arc']=a.name
    c=bl<.3; e.scale=(1,1,1 if c else bl)
    for k in e.children: k.hide_render=(k.name==e['arc'])!=c
def blink(t,o): p=(t+o)%2.7; return .12 if p<.15 else 1
def talk(k,i,t): c=TL[i]['cues'].get(k); return env(k,t-c[0]) if c else 0
def setp(p,loc,rz=0,tilt=0,armL=(-.5,-.18,.92),armR=(.5,-.18,.92),head=(0,0,0),op=0,mood=1,bl=1,sq=0):
    p['R'].location=loc; p['R'].rotation_euler=(0,tilt,rz); p['R'].scale=(1-sq*.5,1-sq*.5,1+sq); p['H'].rotation_euler=head
    clear(p['arms']); pihu_arms(p['arms'],armL,armR); clear(p['mouth']); grin(p['mouth'],(0,-.05,.42),(.5,.52,.4),.36 if mood>0 else .39,.17 if mood>0 else .12,op if op>.1 else 0,mood=mood)
    for e in p['eyes']: lid(e,bl)
def setk(p,loc,rz=0,tilt=0,bend=0,face=None,ft=0,armL=(-.55,-.15,.95),armR=(.55,-.15,.95),head=(0,0,0),op=0,mood=1,bl=1,sq=0,s=1):
    """pose any friend('...') from friends.py; s = size (dadi 1.12, small animals .9)"""
    p['R'].location=loc; p['R'].rotation_euler=(bend,tilt,rz); p['R'].scale=(s*(1-sq*.5),s*(1-sq*.5),s*(1+sq)); p['H'].rotation_euler=head
    p['armf'](armL,armR); p['mouthf'](op,mood)
    for e in p['eyes']: lid(e,bl)
    if face or 'faced' in p: from acts import look; look(p,face,op,bl,ft)
REST=[(0,-.38,.24),(0,-.62,.2),(0,-.8,.0),(0,-.9,-.2),(.02,-1.0,-.32),(.05,-1.14,-.28)]
UP=[(0,-.38,.24),(0,-.62,.2),(.05,-.82,.1),(.2,-.98,.06),(.42,-1.0,.16),(.5,-.98,.36)]
SAD=[(0,-.38,.24),(0,-.58,.14),(0,-.68,-.08),(0,-.7,-.3),(0,-.7,-.48),(0,-.72,-.62)]
def setg(g,loc,rz=0,head=(0,0,0),op=0,mood=1,bl=1,ears=0,trunk=REST,sq=0,tilt=0):
    g['R'].location=loc; g['R'].rotation_euler=(0,tilt,rz); g['R'].scale=(1-sq*.5,1-sq*.5,1+sq); g['H'].rotation_euler=head
    for sx,e in zip((-1,1),g['ears']): e.rotation_euler=(0,sx*(.0 if mood>0 else .45),sx*(-.35+ears))
    clear(g['trunk']); gappu_trunk(g['trunk'],trunk); clear(g['mouth']); grin(g['mouth'],(0,-.1,.12),(.5,.36,.3),0 if mood>0 else -.03,.22,op*.6 if op>.1 else 0,'#5678A8',mood)
    for e in g['eyes']: lid(e,bl)
def setm(m,loc,rz=0,head=(0,0,0),op=0,wing=.15,bl=1,s=.82):
    m['R'].location=loc; m['R'].rotation_euler=(0,0,rz); m['R'].scale=(s,)*3; m['H'].rotation_euler=head
    clear(m['beak']); mithu_beak(m['beak'],op)
    for sx,w in zip((-1,1),m['wings']): w.rotation_euler=(0,-sx*wing,0)
    for e in m['eyes']: lid(e,bl)
HL,HR=(-.17,-.52,1.0),(.17,-.52,1.0)     # both hands holding in front
