from stage import *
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
