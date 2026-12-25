from stage import *
from acts import *
from things import toothbrush,apple,carrot,banana
from things2 import teddy
PLACE=['bedroom']*5+['bathroom']*5+['bedroom']; SAMPLES=12
BC,BS='#FF6B5E','#7B4FD0'                                              # Chintu's brush, Sheru's brush
def chintu(): return dress('chintu','pyjamas',top='#FFD45C',bottom='#FFD45C',shoes='#2FA79B')
def sheru(): return friend('sheru',scarf='#E8508F')
def dadi(): return friend('dadi',top='#1F9C8E',bottom='#1F9C8E')
def brush(p,c,s=.8): return toothbrush((0,0,0),s,c,p['R'])
def upright(b,hand,lean=0,s=.8): b.rotation_euler=(0,lean,0); b.location=(hand[0]-S(lean)*.22*s,hand[1]-.07,hand[2]-.22*s)
def mouth(p):
    c,s,z,w=p['mspec']; return Vector(p['H'].location)+Vector(on(c,s,c[0],z,0))
def scrub(p,b,dx,dz,side=1,s=.8):
    """brush head on the teeth, handle out to the side; returns where the hand goes"""
    q=mouth(p); th=1.12*side; b.rotation_euler=(0,th,math.pi); ax=Vector((-S(th),0,math.cos(th))); h=q+Vector((dx,-.20,dz)); b.location=h-ax*1.03*s; g=h-ax*.83*s; return (g.x,g.y+.03,g.z-.02)
def foam(p,seed,n=15,big=1):
    """soap foam round the mouth that grows into a beard"""
    r=random.Random(seed); m=M('#FFFFFF',.55,.2); c,s,z,w=p['mspec']; P=[]
    for i in range(n):
        a=-math.pi*(.02+.96*i/(n-1)); k=.8+.35*r.random(); x=1.25*w*math.cos(a)*k; dz=1.1*w*S(a)*k
        q=on(c,s,c[0]+x,z+dz-.03,.02); P.append((ell(m,q,.001,parent=p['H'],seg=18),r.uniform(.075,.115)*big,r.random()))
    def up(g,t):
        for i,(o,q,u) in enumerate(P): v=max(.001,q*min(1,max(0,g*1.25-u*.25))*(1+.06*S(t*5+u*9))); o.scale=(v,v*.8,v); o.hide_render=v<.004
    return up
def bubbles(n,seed,x0=-1.4,x1=1.4):
    r=random.Random(seed); m=M('#C9F0FF',.05,1); P=[(ell(m,(0,0,-9),r.uniform(.05,.12),seg=20),r.uniform(x0,x1),r.uniform(.4,1.1),r.random(),r.uniform(.28,.45)) for _ in range(n)]
    def up(t,k=1):
        for o,x,y,u,v in P: q=(u+t*v)%1; o.location=(x+.12*S(t*2+u*9),y,.9+3.0*q); o.scale=[max(.001,k*min(1,q*6,(1-q)*6))]*3
    R0=[o.scale.x for o,*_ in P]
    def up2(t,k=1):
        up(t,k)
        for (o,*_),q in zip(P,R0): o.scale=[v*q for v in o.scale]
    return up2
def shine(n,seed,c='#FFF3A0'):
    r=random.Random(seed); P=[(star(0,0,0,.13,c),r.uniform(0,TAU),r.uniform(1.0,1.3),r.random()) for _ in range(n)]
    def up(t,o,k=1):
        for i,(s,a,d,u) in enumerate(P): q=(t*.9+u)%1; s.location=(o[0]+d*math.cos(a+i)*(.8+.3*q),o[1],o[2]+d*S(a+i)*(.8+.3*q)*.85); s.scale=(max(.001,k*S(math.pi*q)),)*3; s.rotation_euler=(0,t*1.5+u*6,0)
    return up
def hugt(td,k=0): td.location=(0,-.58,.62+k); td.rotation_euler=(0,.12,0)
def s1():                                                              # Sheru sneaks off to bed; Chintu holds out the brush
    s=sheru(); k=chintu(); b=brush(k,BS,1.0); td=teddy((0,0,0),.58,par=s['R']); cam((0,-10.1,1.78),(0,0,1.62),50,3)
    def up(t):
        c=TL[0]['cues']['1c']; stop=c[0]+c[1]-.35; loc,rz,on_=go((.60,-.2,0),(.90,-.1,0),t,-.3,stop); w=sm(stop,stop+.2,t); hugt(td)
        y=S(math.pi*min(1,max(0,t+.25)/1.5))
        act(s,'tiptoe' if t<stop else 'stand',t+.2,loc,.62*(1-w)-.30*w,op=.75*max(0,y)*(t<1.2),face='sleepy' if w<.5 else 'surprised',armL=(-.2,-.62,1.1),armR=(.2,-.62,1.1),head=(-.10*y,.04*S(t*4),.12*(1-w)-.15*w),bend=.10*(1-w))
        r=sm(0,.35,t); h=mix((.45,-.55,1.2),(.70,-.50,1.42),r); h=(h[0],h[1],h[2]+.05*S(t*7)); upright(b,h,.12+.14*S(t*7),1.0)
        act(k,'stand',t,(-1.10+.07*r,-.05,.05*abs(S(t*5))),.38,op=talk('1c',0,t),bl=blink(t,.7),armR=h,armL=(-.6,-.25,1.12+.05*S(t*5)),head=(-.04,.06*S(t*3),.18))
    return up
def s2():                                                              # no, no, no! ... and a huge yawn
    s=sheru(); td=teddy((0,0,0),.58,par=s['R']); cam((.0,-7.5,1.72),(0,0,1.52),50,3); old=set(bpy.data.objects); z=zzz((.62,-.1,2.35),0); Z=[o for o in bpy.data.objects if o not in old]
    def up(t):
        c=TL[1]['cues']['2s']; n=1-sm(c[0]+.75,c[0]+1.0,t); y=sm(c[0]+1.7,c[0]+2.1,t); hugt(td,.02*S(t*6)); z(t); [setattr(o,'hide_render',t<c[0]+1.1) for o in Z]
        act(s,'stand',t,(-.05+.10*S(t*2.2)*(1-n),0,.05*abs(S(t*9))*n),.12*S(t*1.8),op=max(talk('2s',1,t),.9*sm(c[0]+c[1]-.02,c[0]+c[1]+.15,t)),face='angry' if n>.9 and 0 else('proud' if n>.5 else 'sleepy'),bl=blink(t,1.3),
            armL=(-.2,-.62,1.1),armR=mix((.2,-.62,1.1),(.72,-.4,1.55+.1*S(t*12)),n*sm(.05,.25,t)),head=(-.14*y,.10*S(t*2.6)*(1-n),.38*S(t*11)*n),tilt=.05*S(t*2.4)*(1-n))
    return up
def s3():                                                              # Dadi comes in, kindly
    d=dadi(); s=sheru(); b=brush(d,'#FFC21F'); td=teddy((0,0,0),.58,par=s['R']); cam((0,-9.6,1.85),(0,0,1.68),50,3)
    def up(t):
        c=TL[2]['cues']['3d']; loc,rz,on_=go((-1.75,.15,0),(-.90,-.05,0),t,-.35,.6); e=c[0]+c[1]; q=sm(.6,.85,t); hugt(td)
        h=mix((.45,-.5,1.1),(.52,-.52,1.34+.05*S(t*6)),q); upright(b,h,.10+.16*S(t*6))
        act(d,'walk' if on_ else 'stand',t,loc,rz if on_ else .32,op=talk('3d',2,t),bl=blink(t,.4),armR=h,armL=mix((-.5,-.15,.95),(-.62,-.35,1.12+.04*S(t*3)),q),head=(.04+.05*S(t*3.2),.05*S(t*2),.15)) if not on_ else act(d,'walk',t,loc,min(.65,rz),bl=1,armR=h)
        g=sm(c[0]+1.1,c[0]+1.4,t); nod=.13*S((t-c[0])*7)*sm(e-.9,e-.7,t)
        act(s,'stand',t,(.92,-.1,.04*abs(S(t*6))*sm(e-.9,e-.7,t)),-.32,face='surprised' if g<.5 else('sad' if t<e-.9 else 'happy'),bl=blink(t,1.2),armL=(-.2,-.62,1.1),armR=mix((.2,-.62,1.1),(.12,-.68,1.42),g*(1-sm(e-1.0,e-.8,t))),head=(nod+.05*g,.05*S(t*2.3),-.12))
    return up
def s4():                                                              # why? food hides between the teeth
    d=dadi(); s=sheru(); td=teddy((0,0,0),.58,par=s['R']); cam((0,-8.9,1.92),(0,0,1.76),50,3); P=[f((0,0,-9),1) for f in(apple,carrot,banana)]
    def up(t):
        C=TL[3]['cues']; a=C['3s']; c=C['3e']; hugt(td); q=sm(c[0]-.3,c[0],t); tl=sm(a[0]-.1,a[0]+.15,t)*(1-sm(c[0],c[0]+.3,t)); e=c[0]+c[1]
        for i,o in enumerate(P):
            z=sm(c[0]+.35+.18*i,c[0]+.6+.18*i,t); g=sm(c[0]+1.15+.2*i,c[0]+1.65+.2*i,t); A=Vector((-.18+.42*i,-.35,2.78+.10*S(t*4+i*2)+.10*(i==1))); M_=Vector((.80,-.85,1.42)); o.location=A.lerp(M_,g); v=.62*z*(1-g); o.scale=(max(.001,v),)*3; o.rotation_euler=(0,.25*S(t*5+i)+2*g,0)
        h=mix((.42,-.5,1.15+.03*S(t*4)),(.40,-.55,1.42+.06*S(t*7)),q)
        act(d,'stand',t,(-.88,-.05,0),.34,op=talk('3e',3,t),bl=blink(t,.9),armR=h,armL=mix((-.5,-.2,1.0),(-.60,-.38,1.25-.05*S(t*7)),q),head=(.04+.05*S(t*3.4)*q,.05*S(t*2.2),.16))
        eat=sm(c[0]+1.2,c[0]+1.5,t); act(s,'stand',t,(.86,-.1,.05*S(math.pi*min(1,max(0,t-a[0])/.3))),-.30,op=max(talk('3s',3,t),.55*eat*(1-sm(e+.1,e+.3,t))),face='think' if t<c[0]+.3 else 'surprised',bl=blink(t,1.7),armL=(-.2,-.62,1.1),armR=mix((.2,-.62,1.1),(.55,-.45,1.38),tl),head=(-.10*q,.20*tl+.05*S(t*2.7),-.12))
    return up
def s5():                                                              # surprise: spinach on his tooth!
    k=chintu(); s=sheru(); cam((0,-8.1,1.72),(0,0,1.60),50,3); lf=empty('leaf',(0,0,0),s['H']); m=M('#3FAF3A',.5); ell(m,(0,0,0),(.062,.018,.045),(0,.5,0),lf,20); ell(m,(.045,0,.035),(.04,.016,.03),(0,-.6,0),lf,16); q0=mouth(s)-Vector(s['H'].location)
    def up(t):
        C=TL[4]['cues']; a,c=C['4a'],C['4s']; pt=sm(.0,.3,t); wo=sm(c[0]-.1,c[0]+.15,t); pop=1+.5*math.exp(-5*max(0,t-a[0]-.9))*S(max(0,t-a[0]-.9)*18)*(t>a[0]+.9)
        lf.location=q0+Vector((.065,-.055,.035)); lf.scale=(pop,)*3; h=mix((.4,-.5,1.1),(.70,-.62,1.52+.03*S(t*9)),pt)
        act(k,'stand',t,(-.98,.05,.09*abs(S(t*7))*(t<a[0]+.5)),.48,op=talk('4a',4,t),bl=blink(t,.8),face='surprised' if t<a[0]+.5 else('laugh' if t>c[0]+c[1]+.1 else 'happy'),armR=h,armL=(-.58,-.3,1.15+.06*S(t*5)),head=(0,.06*S(t*3),.18))
        act(s,'stand',t,(.52,-.15,.12*S(math.pi*min(1,max(0,t-c[0])/.35))),-.10,op=max(.62+.12*S(t*4) if t<c[0]-.05 else .42,talk('4s',4,t)),bl=blink(t,1.9),face='happy' if t<a[0]+a[1]*.8 else 'surprised',armL=mix((-.55,-.2,1.0),(-.60,-.45,1.35),wo),armR=mix((.55,-.2,1.0+.04*S(t*5)),(.62,-.45,1.38+.05*S(t*8)),wo),head=(-.12*(1-wo)+.02,.07*S(t*2.6),-.05+.12*S(t*5)*wo))
    return up
def s6():                                                              # off to the bathroom together
    k=chintu(); s=sheru(); b=brush(k,BC); b2=brush(s,BS); cam((0,-9.5,1.8),(0,0,1.62),50,3); B=bubbles(7,4)
    def up(t):
        B(t); c=TL[5]['cues']['4c']; a=sm(.55,.85,t); m=TAU*1.5*t
        lk,r1,o1=go((-1.55,-.1,0),(-.88,-.1,0),t,-.3,.6); ls,r2,o2=go((.25,.15,0),(.92,-.05,0),t,-.3,.75)
        hp=.16*abs(S((t-.9)*5.2))*sm(.9,1.0,t); hp2=.16*abs(S((t-1.1)*5.2))*sm(1.1,1.2,t)
        h=mix((.45,-.45,1.15),(.55,-.35,1.72+.06*S(t*9)),a); upright(b,h,.15*S(t*9)); act(k,'march' if o1 else 'stand',t,(lk[0],lk[1],hp),min(.6,r1) if o1 else .22,op=talk('4c',5,t),bl=blink(t,.6),face='happy',armR=h,armL=(-.6,-.2,1.2+.15*S(t*5)),head=(-.05,.08*S(t*4),.15*a))
        g=mix((.45,-.45,1.15),(.50,-.38,1.62-.06*S(t*9)),sm(1.0,1.25,t)); upright(b2,g,-.15*S(t*9)); act(s,'march' if o2 else 'stand',t+.2,(ls[0],ls[1],hp2),min(.6,r2) if o2 else -.22,op=.45*sm(1.1,1.3,t),face='happy',bl=blink(t,1.7),armR=g,armL=(-.6,-.2,1.2-.15*S(t*5)),head=(-.05,-.08*S(t*4),-.12))
    return up
def s7():                                                              # up, down, round and round: twice, so that children can copy it
    k=chintu(); s=sheru(); b=brush(k,BC); b2=brush(s,BS); F=foam(k,2,15,1.0); G=foam(s,5,21,1.75); cam((0,-9.4,1.84),(0,0,1.65),50,3); B=bubbles(12,8)
    def up(t):
        C=TL[6]['cues']; a=C['5n'][0]; a2=C['5b'][0]; B(t); ph=t*TAU*1.7; tr=S(ph*2)*.02
        E=[(a,'u'),(a+.75,'d'),(a+1.45,'r'),(a2-.15,'r'),(a2+1.25,'u'),(a2+1.72,'d'),(a2+2.15,'r')]; m,t0=('r',0) if t<a else [(m,q) for q,m in E if q<=t][-1]; w=sm(0,.15,t-t0); hump=S(math.pi*min(1,(t-t0)/.55))
        dx,dz=(tr,.08*hump) if m=='u' else(tr,-.085*hump) if m=='d' else(.075*math.cos(ph)*w,.065*S(ph)*w)
        hd=(-1.0*dz,.35*dx,0); g=sm(a,a2+2.6,t); F(g*.8,t); G(g*.75,t); inv=sm(a2-.1,a2+.2,t)*(1-sm(a2+1.0,a2+1.3,t))
        hk=scrub(k,b,dx,dz); hs=scrub(s,b2,dx,dz)
        act(k,'stand',t,(-.88,-.1,.05*abs(S(t*5.3))),.16,op=.5,bl=blink(t,.6),face='happy',armR=hk,armL=mix((-.55,-.25,1.05+.05*S(t*6)),(-.66,-.4,1.45+.12*S(t*12)),inv),head=hd,tilt=.03*S(t*5))
        act(s,'stand',t,(.86,-.1,.05*abs(S(t*5.3+1))),-.16,op=.5,bl=blink(t,1.6),face='happy',armR=hs,armL=(-.55,-.25,1.05-.05*S(t*6)),head=hd,tilt=-.03*S(t*5))
    return up
def s8():                                                              # a big foam beard: grandpa Sheru
    k=chintu(); s=sheru(); b=brush(k,BC); b2=brush(s,BS); F=foam(k,2,15,1.0); G=foam(s,5,21,1.75); cam((0,-9.0,1.80),(0,0,1.62),50,3); B=bubbles(12,8)
    def up(t):
        C=TL[7]['cues']; c,q=C['5c'],C['5s']; B(t+5); F(.8,t); p=sm(.0,.3,t); G(.75+.6*p,t); pr=sm(q[0]-.1,q[0]+.2,t); la=sm(q[0]+q[1]-.3,q[0]+q[1],t); L=max(1-pr if t>c[0]+c[1] else 0,la)
        hk=(.55,-.5,1.30+.05*S(t*8)); upright(b,hk,.2+.1*S(t*8)); hs=(.60,-.42,1.42+.05*S(t*7)); upright(b2,hs,.1*S(t*7))
        act(k,'stand',t,(-.88,-.1,.07*abs(S(t*8))*L),.36,op=max(talk('5c',7,t),.8*L),bl=blink(t,.6),face='laugh' if L>.4 else 'surprised' if t<c[0]+.4 else 'happy',armR=hk,armL=(-.6,-.3,1.2+.06*S(t*6)),head=(-.05,.07*S(t*7),.2))
        st=S(t*5); act(s,'stand',t,(.80,-.1,.11*S(math.pi*min(1,t/.35))+.06*abs(S(t*8))*la),-.16+.10*S(t*2)*pr,op=max(talk('5s',7,t),.3*(1-pr)),bl=blink(t,1.4) if t>.9 else 1,face='surprised' if t<c[0]+c[1] else 'proud',armR=hs,armL=mix((-.62,-.35,1.35+.05*S(t*6)),(-.20,-.80,1.16+.07*st),pr),head=(-.04*pr,.09*S(t*3),.05))
    return up
def cup(p,c):
    g=empty('cup',(0,0,0),p['R']); lathe(M(c,.3,.5),[(0,.0),(.10,.0),(.135,.27),(.115,.27),(.085,.03),(0,.03)],g,28); ell(M('#BFE9FF',.1,.8),(0,0,.22),(.108,.108,.008),parent=g); return g
def s9():                                                              # rinse with water
    k=chintu(); s=sheru(); F=foam(k,2,15,1.0); G=foam(s,5,21,1.75); a_=cup(k,'#FFC21F'); b_=cup(s,'#35B48A'); cam((0,-9.5,1.80),(0,0,1.62),50,3); B=bubbles(16,6)
    def one(p,g,t,x,rz,o,f):
        d=sm(.75+o,1.05+o,t)*(1-sm(1.65+o,1.9+o,t)); sw=sm(1.9+o,2.05+o,t)*(1-sm(2.95+o,3.1+o,t)); q=mouth(p); low=Vector((.34,-.56,1.12+.03*S(t*6))); hi=q+Vector((.02,-.20,-.17)); l=low.lerp(hi,d); g.location=l; g.rotation_euler=(.65*d,0,0); f(.9*(1-sm(1.1+o,1.6+o,t)),t)
        h=(l.x+.13,l.y+.02,l.z+.10); happy=sm(3.0+o,3.2+o,t)
        act(p,'stand',t,(x,-.1,.03*abs(S(t*18))*sw+.10*abs(S(t*6))*happy),rz,op=.12*0+.6*happy,bl=0 if .95+o<t<1.75+o else blink(t,.4+o),face='happy',armR=h,armL=mix((-.55,-.2,1.05+.05*S(t*5)),(-.42,-.50,1.35),sw),head=(-.16*d,.15*S(t*17)*sw+.05*S(t*3),.12*S(t*8.5)*sw))
    def up(t): B(t,.4+.6*sm(1.8,2.2,t)); one(k,a_,t,-.86,.16,0,F); one(s,b_,t,.84,-.16,.18,G)
    return up
def s10():                                                              # shining teeth
    s=sheru(); b=brush(s,BS); H=shine(10,3); T=[star(0,0,0,.06,'#FFFFFF') for _ in range(2)]; cam((0,-7.3,1.75),(0,0,1.62),50,3); B=bubbles(8,5)
    def up(t):
        B(t); c=TL[9]['cues']['6s']; e=c[0]+c[1]; q=sm(.05,.3,t); f=sm(e,e+.25,t); H(t,(0,.55,1.95),q*1.2)
        q0=mouth(s)
        h=(.66,-.35,1.55+.08*S(t*7)); upright(b,h,.12*S(t*7))
        act(s,'stand',t,(0,0,.12*abs(S(t*5.2))*(q if t<c[0]+.8 or t>e else .4)),.22*S(t*2.1),op=max(talk('6s',9,t),.55*(1-sm(c[0]-.1,c[0],t)),.6*f),face='surprised' if t<c[0]+.6 else('happy' if t<e else 'wink'),bl=1 if t>e-.1 else blink(t,.5),armR=h,armL=mix((-.62,-.3,1.3+.06*S(t*7)),(-.22,-.66,1.32),sm(c[0]+.7,c[0]+1.0,t)*(1-f)),head=(-.08,.10*S(t*3.1),.10*S(t*2.3)))
        for i,(o,dx,dz) in enumerate(zip(T,(-.09,.12),(.02,.0))): v=abs(S((t-c[0]-.5-i*.3)*3.4))*(t>c[0]+.5+i*.3); o.parent=s['H']; o.location=q0-Vector(s['H'].location)+Vector((dx,-.13,dz+.02)); o.scale=(max(.001,v),)*3; o.rotation_euler=(0,t*2,0)
    return up
def s11():                                                              # morning and night! ... then off to bed: back to the first picture
    d=dadi(); k=chintu(); s=sheru(); b=brush(k,BS,.8); b2=brush(s,BS,.8); td=teddy((0,0,0),.58,par=s['R']); H=shine(6,9); cam((0,-10.6,1.95),(0,0,1.78),50,3.4)
    def up(t):
        c=TL[10]['cues']['7n']; e=c[0]+c[1]; z=sm(e+.2,e+.45,t); u=max(0,t-e-.25); H(t,(0,.5,2.3),1-z); be=lambda o:.13*abs(S((t+o)*4.4))*(1-z)
        h=(.55,-.35,1.68+.08*S(t*8.8)) if z<.5 else (.45,-.55,1.2); upright(b,h,.15*S(t*8.8)*(1-z)); act(k,'stand',t,(-1.18,-.15,be(0)),.12+.26*z,op=.6*(1-z),face='happy',bl=blink(t,.6),armR=h,armL=(-.6,-.2,1.3+.3*(1-z)),head=(-.05,.08*S(t*4.4),.18*z))
        act(d,'clap' if z<.5 else 'stand',t,(-.12,.65,be(.2)*.5),.05+.2*z,op=.45*(1-z),face='happy',bl=blink(t,1.5),head=(0,.05*S(t*4.4),.1*z))
        g=(.55,-.35,1.62-.08*S(t*8.8)); b2.hide_render=z>.5; [setattr(o,'hide_render',z>.5) for o in b2.children]; [setattr(o,'hide_render',z<=.5) for o in td.children_recursive]; upright(b2,g,-.15*S(t*8.8)); hugt(td)
        if z<.5: act(s,'stand',t,(1.08,-.2,be(.35)),-.1,op=.6,face='happy',bl=blink(t,2.1),armR=g,armL=(-.6,-.2,1.45+.1*S(t*8.8)),head=(-.05,-.08*S(t*4.4),0))
        else: act(s,'tiptoe',u+.2,(1.05+.12*u,-.22,0),.5*z,op=.8*S(math.pi*min(1,u/1.0)),face='sleepy',armL=(-.2,-.62,1.1),armR=(.2,-.62,1.1),head=(-.12*S(math.pi*min(1,u/1.0)),0,.1),bend=.10)
    return up
SCN=[s1,s2,s3,s4,s5,s6,s7,s8,s9,s10,s11]
