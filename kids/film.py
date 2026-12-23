"""Nanhe Munne Bacche: "Meetha Aam". film.py stills [scene..] | film.py render SCENE PART PARTS (run inside kids/)"""
import sys,json,wave,os,numpy as np
from cast import *
from bpy_extras.object_utils import world_to_camera_view as w2c
FPS=24; W,H_=1080,1920; HERE=os.getcwd()
def ln(k): w=wave.open(f'voice/{k}.wav'); return np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768
A={}
def env(k,t):
    if k not in A:
        a=ln(k); n=2000; A[k]=np.sqrt(np.array([np.mean(a[i:i+n]**2) for i in range(0,len(a),n)])); A[k]/=np.percentile(A[k],90)
    i=int(t*24); return float(np.clip(A[k][i]*1.05-.12,0,1)) if 0<=i<len(A[k]) else 0
D=lambda k: len(ln(k))/48000
# scene: lead, [(line, gap after)], tail
SC=[(.95,[('1n',.25),('1p',.55)]),(.35,[('2n',.25),('2g',.7)]),(.25,[('3p',.35),('3n',.5)]),(.3,[('4n',.8)]),(.6,[('5n',.25),('5m',.75)]),(.35,[('6p',.5),('6n',.9)]),(.35,[('7n',1.9)])]
TL=[]
for lead,ls in SC:
    t=lead;c={}
    for k,g in ls: c[k]=(round(t,3),round(D(k),3)); t+=D(k)+g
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
def s1():
    p=pihu(); m=mango((0,0,0),1.25); cam((0,-7.6,1.75),(0,0,1.62),52,3.2)
    def up(t):
        i=0; f=sm(.1,.62,t); c1=TL[0]['cues']['1p'][0]; ex=sm(c1-.25,c1+.05,t); land=math.exp(-6*max(0,t-.6))*S((t-.6)*16)*(t>.6)
        dz=.16*ex+.02*S(t*3); hold=sm(.25,.6,t)
        hl=mix((-.5,-.35,1.35),HL,hold); hr=mix((.5,-.35,1.35),HR,hold); hl=(hl[0],hl[1],hl[2]+dz-.1*land); hr=(hr[0],hr[1],hr[2]+dz-.1*land)
        y=.1*abs(S((t-c1)*7))*ex*(t<c1+1.4)
        setp(p,(0,0,y),head=(-.28*(1-f)+.1*f*(1-ex),.07*S(t*2.2),0),armL=hl,armR=hr,op=max(.55*(1-f),talk('1p',0,t),.35*ex),bl=blink(t,1.2),sq=.04*land)
        q=1-f; m.location=(0,-.66,1.17+dz+y-.1*land+3.0*q*q); m.rotation_euler=(0,.5*q+.08*S(t*2.2),0)
    return up
def s2():
    p=pihu(); g=gappu(); m=mango((0,0,0),1.15); cam((.03,-9.5,1.75),(.03,0,1.5),50,3)
    def up(t):
        lk=sm(1.5,2.1,t)
        setp(p,(-.82,-.1,0),rz=.12,head=(.14*(1-lk),.05*S(t*2),.12+.45*lk),armL=(-.17,-.5,1.0+.02*S(t*3)),armR=(.17,-.5,1.0+.02*S(t*3)),bl=blink(t,.4))
        m.location=Vector((-.82,-.1,0))+Vector((.08,-.64,1.17+.02*S(t*3)))
        o=talk('2g',1,t); setg(g,(.8,.1,0),rz=-.2,head=(-.06-.05*o,.06*S(t*2.4),-.28),op=o,bl=blink(t,1.7),ears=.12*S(t*4),trunk=[mix(a,b,.55+.25*S(t*3)) for a,b in zip(REST,[(x*-1,y,z) for x,y,z in UP])])
    return up
def s3():
    p=pihu(); m=mango((0,0,0),1.15); g=gappu(); cam((.15,-8.2,1.75),(.22,0,1.55),50,3)
    def up(t):
        c=TL[2]['cues']['3p']; no=(c[0]<t<c[0]+c[1]+.15); hd=sm(c[0]+c[1]+.1,c[0]+c[1]+.75,t)
        shake=.34*S((t-c[0])*11)*no
        a=mix((.17,-.5,1.0),(.44,.22,.95),hd); a=(a[0]+.3*S(math.pi*hd),a[1],a[2]); b=mix((-.17,-.5,1.0),(-.42,.25,.95),hd)
        setp(p,(-.35,-.15,0),rz=-.1-.25*hd,head=(0,-.05,shake-.3*hd),armL=b,armR=a,op=talk('3p',2,t),mood=-.75,bl=blink(t,.2))
        q=Vector((-.35,-.15,0)); o=mix((-.17,-.14,.17),(.1,.14,.06),hd); mp=tuple(x+y for x,y in zip(a,o)); rz=-.1-.25*hd; mp=(mp[0]*math.cos(rz)-mp[1]*math.sin(rz),mp[0]*math.sin(rz)+mp[1]*math.cos(rz),mp[2]); m.location=q+Vector(mp)
        setg(g,(1.15,.9,0),rz=-.35,head=(.1+.12*hd,0,-.2),mood=1 if hd<.3 else -.7,bl=blink(t,1.1),trunk=[mix(x,y,hd) for x,y in zip(REST,SAD)])
    return up
def s4():
    p=pihu(); g=gappu(); m=mango((0,0,0),1.15); cam((0,-9.5,1.7),(0,0,1.45),50,3)
    def up(t):
        k=sm(2.2,2.9,t); br=.012*S(t*2.4); lk=sm(3.4,4.0,t)
        setp(p,(-.88,-.1,0),rz=-.18*(1-k),head=(.05+.22*k*(1-.6*lk),.09*k,-.2*(1-k)+.5*lk),armL=(-.17,-.48,.95-.06*k+br),armR=(.17,-.48,.95-.06*k+br),mood=.3-1.0*k,bl=blink(t,.9))
        m.location=Vector((-.88,-.1,0))+Vector((-.04,-.62,1.12-.06*k+br))
        setg(g,(.85,.25,0),rz=.28,head=(.26+.04*S(t*1.5),.05*S(t*1.2),.1),mood=-.8,bl=.55 if blink(t,2)>.5 else .12,ears=-.1,trunk=SAD)
    return up
def s5():
    g=gappu(); b=mithu(); cam((.0,-6.0,2.3),(0,0,2.0),50,2.6)
    def up(t):
        f=sm(0,.62,t); c=TL[4]['cues']['5m'][0]; o=talk('5m',4,t); tk=sm(c-.15,c,t)
        z=1.80+1.3*(1-f)+.03*abs(S(t*8))*tk
        setg(g,(0,.2,0),head=(-.1*f,0,0),mood=-.4+1.2*sm(c+.6,c+1.2,t),bl=blink(t,1.3),trunk=REST,sq=-.02*math.exp(-8*max(0,t-.6))*(t>.6))
        setm(b,(1.2*(1-f),-.02,z),rz=.0,head=(0,.14*S(t*3.1),.12*S(t*2)),op=o,wing=(1.0+.8*S(t*26)) if f<.98 else .2+tk*(.75+.3*S(t*9)),bl=blink(t,.6),s=1.05)
    return up
def s6():
    p=pihu(); g=gappu(); a=half(); b=half(); cam((.03,-9.5,1.75),(.03,0,1.5),50,3)
    def up(t):
        c=TL[5]['cues']; gv=sm(c['6p'][0]+.5,c['6p'][0]+1.2,t); tk=sm(c['6p'][0]+1.3,c['6p'][0]+1.75,t); n0=c['6n'][0]; jy=sm(n0-.1,n0+.3,t); hop=abs(S((t-n0)*5.2))*jy
        base=Vector((-.86,-.1,0)); rh=mix((.25,-.5,1.0),(.8,-.5,1.2),gv); rh=mix(rh,(.5,-.25,1.35),jy)
        lh=mix((-.25,-.5,1.0),(-.45,-.35,1.25),jy)
        setp(p,base+Vector((0,0,.12*hop)),rz=.15,head=(0,.08*S(t*4),.35),armL=lh,armR=rh,op=max(talk('6p',5,t),.7*jy),bl=blink(t,1.0))
        rot=lambda v:Vector(v).copy()
        a.location=base+Vector((lh[0]+.06,lh[1]-.14,lh[2]+.17+.12*hop))
        T0=[(0,-.38,.24),(-.05,-.62,.18),(-.18,-.8,.08),(-.3,-.95,.04),(-.42,-1.0,.08),(-.5,-.98,.18)]
        T1=[(0,-.38,.24),(-.05,-.62,.22),(-.2,-.82,.2),(-.4,-.92,.3),(-.55,-.92,.5),(-.55,-.9,.72)]
        Tn=[mix(mix(x,y,sm(c['6p'][0]+.4,c['6p'][0]+1.2,t)),z,tk) for x,y,z in zip(REST,T0,T1)]
        gl=Vector((.84,.15,.16*hop)); setg(g,gl,rz=-.15+.0*t,head=(-.08*jy,.07*S(t*6)*jy,-.05),op=.9*max(jy,.4*gv),bl=blink(t,1.9),ears=.35*S(t*14)*jy,trunk=Tn,sq=.05*S((t-n0)*10.4)*jy)
        bpy.context.view_layer.update(); tip=g['H'].matrix_world@Vector(Tn[-1])
        hand=base+Vector((rh[0]+.06,rh[1]-.14,rh[2]+.16)); k=sm(c['6p'][0]+1.15,c['6p'][0]+1.4,t); b.location=hand.lerp(tip+Vector((0,-.05,.15)),k)
    return up
def s7():
    p=pihu(); g=gappu(); b=mithu(); h1=half(); h2=half(); h1.scale=h2.scale=(.9,.5,.9); cam((0,-9.8,1.85),(0,0,1.62),50,3)
    def up(t):
        w=t*TAU*1.0; hop=abs(S(w)); hop2=abs(S(w+.9)); s_=S(w)
        lh=(-.62,-.15,1.62+.08*s_); rh=(.45,-.45,1.2)
        setp(p,(-.8,-.1,.13*hop),tilt=.05*s_,head=(0,.1*s_,.08),armL=lh,armR=rh,op=.75+.2*S(t*5),bl=blink(t,.7))
        h1.location=Vector((-.8,-.1,.13*hop))+Vector((rh[0]+.02,rh[1]-.14,rh[2]+.16))
        Tn=[mix(x,y,.9+.1*s_) for x,y in zip(REST,UP)]
        gz=.10*hop2; setg(g,(.82,.18,gz),tilt=-.04*s_,head=(0,-.05*s_,-.06),op=.9,bl=blink(t,1.8),ears=.28*S(w*2),trunk=Tn)
        bpy.context.view_layer.update(); h2.location=g['H'].matrix_world@Vector(Tn[-1])+Vector((0,-.05,.14))
        top=g['H'].matrix_world@Vector((0,.05,.80)); setm(b,(top.x,top.y-.05,top.z+.03),head=(0,.16*s_,0),op=.5+.4*S(t*9),wing=1.0+.55*S(w*2),bl=blink(t,1.2))
    return up
SCN=[s1,s2,s3,s4,s5,s6,s7]
def build(i,samples):
    sc=setup(W,H_,samples); world(); base=set(bpy.data.objects); up=SCN[i](); sc.render.use_persistent_data=True
    sc.cycles.max_bounces=3; sc.cycles.diffuse_bounces=1; sc.cycles.denoising_quality="BALANCED"; return sc,base,up
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="stills":
        for i in (map(int,sys.argv[2:]) if sys.argv[2:] else range(7)):
            sc,_,up=build(i,8); sc.render.resolution_percentage=50
            for n,f in enumerate((.12,.45,.85)): up(TL[i]['dur']*f); shot(f'{HERE}/st/{i}-{n}.png')
    else:
        import time
        i,part,parts=map(int,sys.argv[2:5]); d=f'{HERE}/fr/{i}'; os.makedirs(d,exist_ok=True); N=round(TL[i]['dur']*FPS)
        sc,base,up=build(i,32); up(0); hid=[o for o in bpy.data.objects if o not in base and o.type!="CAMERA"]
        if part==0:
            for o in hid: o.hide_render=True
            shot(f'{d}/plate.png')
        sc,base,up=build(i,8)
        for n in range(part,N,parts):
            t0=time.time(); up(n/FPS); bpy.context.view_layer.update(); xs=[];ys=[]
            for o in bpy.data.objects:
                if o in base or o.type not in("MESH","CURVE") or o.hide_render: continue
                for c in o.bound_box:
                    q=o.matrix_world@Vector(c)
                    for pt in (q,Vector((q.x+.57*max(q.z,0),q.y+.7*max(q.z,0),0))): v=w2c(sc,sc.camera,pt); xs.append(v.x); ys.append(v.y)
            cl=lambda v:min(1,max(0,v)); r=sc.render; r.use_border=True; r.use_crop_to_border=False
            r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=cl(min(xs)-.03),cl(max(xs)+.03),cl(min(ys)-.02),cl(max(ys)+.02)
            r.image_settings.color_mode="RGBA"; shot(f'{d}/{n:03d}.png'); print("F",i,n,N,round(time.time()-t0,1),flush=True)
