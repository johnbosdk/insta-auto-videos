from stage import *
from acts import *
PLACE='xmas'; SAMPLES=12
KA=(-1.12,.12,0); TA=(1.12,.12,0); BG=(0,-.55,0)
def bag(b,t,k,hop=0,loc=BG,f=2.6):
    """k = how hard the bag wriggles, hop = how high it hops"""
    w=TAU*f*t; h=abs(S(w*.5)); q=(1-h)**6
    b.location=(loc[0]+.03*k*S(w*.5),loc[1],loc[2]+hop*h); b.rotation_euler=(0,.085*k*S(w),.05*k*S(w*.7)); z=1+.05*k*S(w*1.3)-.10*q*(hop>0)*min(1,k); b.scale=(1-(z-1)*.6,1-(z-1)*.6,z)
def bunny(c,b,z,t,op=0,arms=0,head=(0,0,0),hide=False,**kw):
    x,y,_=b.location; setk(c,(x,y+.05,-9 if hide else z),armL=mix((-.2,-.14,1.25),(-.62,-.12,1.72),arms),armR=mix((.2,-.14,1.25),(.62,-.12,1.72),arms),head=head,op=op,s=.8,**kw)
def s1():                                                              # the bag jumps about by itself
    k=dress('aarav','santa'); b=sack(); cam((0,-9.3,1.7),(-.03,0,1.56),50,3.2)
    def up(t):
        c=TL[0]['cues']['1k']; bk=sm(.0,.35,t); bag(b,t,1.0,.20,(.60,-.5,0),2.2)
        act(k,'stand',t,(-.80-.10*bk,.1,.10*S(math.pi*min(1,t/.4))*(t<.4)),.42,face='surprised',op=talk('1k',0,t),bl=blink(t,.6),armL=(-.62,-.2,1.28+.03*S(t*9)),armR=(.62,-.35,1.25+.03*S(t*9)),head=(.10,.05*S(t*2.4),.22))
    return up
def s2():                                                              # two long ears; only the viewer sees them
    b=sack(s=1.0); c=friend('chunmun'); k=dress('aarav','santa'); t_=dress('tara','winter'); cam((0,-9.4,1.85),(0,0,1.6),50,2.8)
    def up(t):
        c2=TL[1]['cues']['2n']; e=c2[0]+c2[1]; r=sm(.25,.75,t); dn=sm(e+.95,e+1.2,t); bag(b,t,.25*(1-r)+.12+.5*dn,0,(0,-.55,0))
        z=-1.02+.47*r+.05*S(t*3)*r-.5*dn; bunny(c,b,z,t,head=(0,.13*S(t*3.4),.35*S(t*1.7)),bl=blink(t,1.1))
        act(k,'think',t,(-1.16,.12,0),-.62,bl=blink(t,.3),head=(-.05,.06*S(t*2),-.22),face='think')
        act(t_,'stand',t,(1.16,.12,0),.62,bl=blink(t,1.7),head=(-.05,.05*S(t*2.2),.22),face='think',armL=(-.55,-.3,1.15),armR=(.4,-.5,1.2))
    return up
def s3():                                                              # they turn round: gone!
    b=sack(); k=dress('aarav','santa'); t_=dress('tara','winter'); cam((0,-9.4,1.75),(.02,0,1.58),50,3)
    def up(t):
        tr=sm(0,.35,t); c=TL[2]['cues']['3t']; bag(b,t,.10,0,(0,-.55,0)); o=talk('3t',2,t); sh=S((t-c[0])*7)*sm(c[0]+.5,c[0]+.7,t)*(1-sm(c[0]+c[1],c[0]+c[1]+.3,t))
        act(t_,'stand',t,(1.12,.1,0),.62*(1-tr)-.35*tr,op=o,bl=blink(t,.5),face='surprised' if t<c[0]+.45 else None,armL=mix((-.55,-.15,.95),(-.78,-.42,1.28),tr),armR=mix((.55,-.15,.95),(.78,-.42,1.28),tr),head=(.08,0,.22*sh))
        act(k,'stand',t,KA,-.62*(1-tr)+.45*tr,bl=blink(t,1.4),face='surprised',head=(.22*tr,.05*S(t*2),.1),bend=.10*tr,armR=(.5,-.42,1.12),armL=(-.5,-.3,1.05))
    return up
def s4():                                                              # count together; the bag swells each time
    b=sack(); k=dress('aarav','santa'); t_=dress('tara','winter'); cam((0,-9.7,1.95),(0,0,1.78),50,3.2)
    N=[letter(q,(0,0,-9),1,co) for q,co in(('1','#FFD23B'),('2','#FF7A5C'),('3','#5AC8FF'))]
    def up(t):
        C=TL[3]['cues']; T=[C[q][0] for q in('4a','4b','4c')]; g=sum(.07*(sm(x,x+.12,t)) for x in T); pu=sum(math.exp(-7*(t-x))*S((t-x)*22)*(t>x) for x in T)
        bag(b,t,.15+.35*sm(T[0],T[2],t),0,(0,-.55,0)); b.scale=(1+g+.05*pu,1+g+.05*pu,1+g-.09*pu)
        n=sum(t>=x-.03 for x in T); hop=sum(.09*S(math.pi*min(1,max(0,(t-x)/.3))) for x in T); hand=sm(T[0]-.25,T[0],t); beat=sum(math.exp(-6*(t-x))*(t>x) for x in T)
        for i,q in enumerate(N):
            x=T[i]; a=sm(x-.03,x+.12,t); f=1 if i==2 or t<T[i+1]-.03 else 0; z=max(.001,a*f*(1.0+.25*math.exp(-8*max(0,t-x))*S(max(0,t-x)*16))); q.location=(.15,-.2,2.66+.03*S(t*5)) if a*f>0 else(0,0,-9); q.scale=(z,)*3; q.rotation_euler=(0,.06*S(t*6),0)
        act(k,'stand',t,(KA[0],KA[1],hop),.3,op=max(talk(x,3,t) for x in('4k','4a','4b','4c')),bl=blink(t,.5),face='happy',armL=mix((-.5,-.3,1.05),(-.6,-.15,1.62+.12*beat),hand),armR=mix((.8,-.42,1.3),(.5,-.45,1.35+.1*beat),hand),head=(-.05,.06*S(t*3),0))
        act(t_,'stand',t,(TA[0],TA[1],hop),-.3,op=.75*beat,bl=blink(t,1.6),face='happy',armR=mix((.5,-.3,1.05),(.6,-.15,1.62+.12*beat),hand),armL=mix((-.5,-.3,1.05),(-.5,-.45,1.35+.1*beat),hand),head=(-.05,-.06*S(t*3),0))
    return up
CF=('#FFD23B','#FF5A7A','#5AC8FF','#7FE08A','#FFFFFF','#C38CFF')
def confetti(n,seed,src=(0,-.5,1.5)):
    r=random.Random(seed); P=[(box(M(CF[i%6],.6),(0,0,-9),(.05,.012,.035),bev=.004),r.uniform(-1.75,1.75),r.uniform(-.5,.35),r.uniform(3.2,5.6),r.uniform(0,6),r.uniform(5,11)) for i in range(n)]
    def up(t):
        for o,vx,vy,vz,a,w in P:
            if t<=0: o.location=(0,0,-9); continue
            u=(1-math.exp(-1.6*t))/1.6; z=src[2]+vz*u*1.05-1.35*t*t*.5-.45*t; o.location=(src[0]+vx*u*1.5+.06*S(a+t*4),src[1]+vy*u,max(.03,z)); o.rotation_euler=(a+w*t*(z>.03),a+.7*w*t*(z>.03),a)
    return up
def s5():                                                              # pop!
    b=sack(); c=friend('chunmun'); k=dress('aarav','santa'); t_=dress('tara','winter'); F=confetti(46,3); cam((0,-10.1,1.98),(0,0,1.8),50,3.2)
    def up(t):
        p=.22; j=max(0,t-p); r=sm(p-.05,p+.22,t); over=.42*math.exp(-3.2*j)*S(j*8)*(t>p); cu=TL[4]['cues']['5c']; o=talk('5c',4,t)
        g=.21*(1-sm(p,p+.2,t)); bag(b,t,.7*(1-r)+.12,0,(0,-.55,0)); b.scale=(1+g-.05*math.exp(-6*j)*(t>p),)*2+(1+g+.10*math.exp(-6*j)*S(j*20)*(t>p),)
        bunny(c,b,-1.0+1.45*r+over,t,op=max(o,.55*(t<cu[0]+.1)),arms=sm(p,p+.25,t)*(.85+.15*S(t*9)),head=(-.05,.10*S(t*5),0),bl=blink(t,1.0),hide=t<p-.05)
        F(t-p); rec=.13*S(math.pi*min(1,max(0,(j-.05)/.4))); hp=sm(1.0,1.3,t); bou=.10*abs(S((t-1.2)*6))*hp
        act(k,'stand',t,(KA[0]-.08*r,KA[1],rec+bou),.35,op=.8*hp,bl=blink(t,.9),face='surprised' if hp<.5 else 'happy',armL=(-.6,-.2,1.3+.4*hp+.05*S(t*9)),armR=(.52,-.35,1.3+.3*hp+.05*S(t*9)),head=(-.08,.05*S(t*4)*hp,.2))
        act(t_,'stand',t,(TA[0]+.08*r,TA[1],rec+.10*abs(S((t-1.35)*6))*hp),-.35,op=.8*hp,bl=blink(t,1.9),face='surprised' if hp<.5 else 'happy',armR=(.6,-.2,1.3+.4*hp+.05*S(t*9)),armL=(-.52,-.35,1.3+.3*hp+.05*S(t*9)),head=(-.08,-.05*S(t*4)*hp,-.2))
    return up
def s6():                                                              # dance, then the bag starts again: back to the first picture
    b=sack(); c=friend('chunmun'); k=dress('aarav','santa'); t_=dress('tara','winter'); F=confetti(46,3,(-.3,-.5,1.5)); cam((0,-11.8,1.95),(0,0,1.74),50,3.4)
    K=(-1.42,.1,0); Y=(-.42,-.5,0); T_=(.52,.15,0)
    def up(t):
        C=TL[5]['cues']; st=C['6n'][0]+C['6n'][1]+.12; a=sm(st+.12,st+.34,t); on_=t<st+.2; F(t+2.1)
        q=sm(st,st+.12,t); bag(b,t,.10+.95*q,.22*q,(1.46,-.1,0),2.2); b.scale=[v*.84 for v in b.scale]
        if on_:
            act(k,'dance',t,K,.1,op=.7,bl=blink(t,.9),face='happy'); act(t_,'dance',t,T_,-.1,op=.7,bl=blink(t,1.8),face='happy'); act(c,'dance',t+.25,(Y[0],Y[1],.14*abs(S(TAU*t))),0,op=.7,bl=blink(t,.4),s=.74)
        else:
            u=t-st; h=.11*S(math.pi*min(1,max(0,(u-.2)/.3))); up_=dict(bl=1,face='surprised',armL=(-.6,-.25,1.3),armR=(.6,-.3,1.27))
            act(k,'stand',t,(K[0],K[1],h),.1+.5*a,op=talk('6k',5,t),head=(0,0,.15*a),**up_); act(t_,'stand',t,(T_[0]-.12*a,T_[1],h),-.1+.65*a,head=(0,0,.12*a),**up_); act(c,'stand',t,(Y[0],Y[1],h),.75*a,s=.74,head=(-.05,0,.15*a),**up_)
    return up
SCN=[s1,s2,s3,s4,s5,s6]
