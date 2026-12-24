"""More original characters. All share one rig: friend('sheru') -> dict; pose it with sets/stage setk(). Face -Y, feet at z 0."""
from cast import *
import cast
def limbs(G,armL,armR,skin,sleeve=None,hand=None):
    for sx,h in((-1,armL),(1,armR)):
        sh=(sx*.24,0,1.3); mid=((sh[0]+h[0])/2+sx*.05,(sh[1]+h[1])/2+.02,(sh[2]+h[2])/2-.03)
        tube(skin,[sh,mid,h],[.095,.085,.075],G)
        if sleeve: ell(sleeve,(sx*.26,0,1.31),(.15,.145,.14),parent=G)
        hv=Vector(h); d=(hv-Vector(mid)).normalized(); ell(hand or skin,hv+d*.05,(.105,.095,.105),parent=G); ell(hand or skin,hv+d*.05+Vector((-sx*.07,-.05,.03)),(.042,.042,.055),parent=G)
EYES={ # kind, size, how far apart, height
 'chintu':('tall',.125,.205,.63),'tara':('round',.115,.23,.63),'riya':('almond',.14,.235,.62),'dadi':('dot',.085,.225,.62),
 'sheru':('almond',.14,.235,.68),'chunmun':('tall',.125,.24,.68),'mini':('slit',.135,.24,.68),'golu':('round',.1,.225,.67),'natkhat':('round',.105,.165,.68),
 'chatur':('slit',.115,.235,.67),'gauri':('dot',.115,.285,.68),'rui':('sleepy',.125,.225,.66),'bholu':('dot',.09,.2,.67)}
def eye2(H,name,sx,y,yaw,iris,skin):
    k,r,x,z=EYES[name]; g=empty('eye',(sx*x,y,z),H); g.rotation_euler=(0,0,sx*yaw); W=glow('#FFFFFF'); blk=M('#1A1010',.15,1)
    if k=='dot':
        ell(M('#2A1712' if name!='gauri' else '#3A2018',.12,1),(0,0,0),(r,r*.5,r*1.2),parent=g); ell(W,(-r*.3,-r*.42,r*.42),(r*.3,r*.12,r*.34),parent=g,seg=16); ell(W,(r*.3,-r*.42,-r*.4),(r*.13,r*.08,r*.14),parent=g,seg=16)
    else:
        a,b=dict(round=(1,1.1),tall=(.86,1.4),almond=(1.1,.92),slit=(1.08,1),sleepy=(1.05,1.05))[k]; q={'tall':(.68,.95),'slit':(.86,.88),'almond':(.7,.76)}.get(k,(.68,.74)); pu={'slit':(.2,.66),'tall':(.46,.66)}.get(k,(.46,.5))
        ell(M('#FFFFFF',.25,.6),(0,0,0),(r*a,r*.42,r*b),parent=g); ell(M(iris,.25,.8),(0,-r*.2,-r*.03),(r*q[0],r*.32,r*q[1]),parent=g); ell(blk,(0,-r*.3,-r*.03),(r*pu[0],r*.27,r*pu[1]),parent=g)
        ell(W,(-r*.24,-r*.53,r*.27),(r*.2,r*.08,r*.23),parent=g,seg=16); ell(W,(r*.22,-r*.52,-r*.27),(r*.09,r*.05,r*.1),parent=g,seg=16)
        if k=='sleepy': ell(M(skin,.7),(0,-r*.06,r*.62),(r*1.12,r*.56,r*.62),parent=g)
    if name in('riya','gauri'):
        for i in range(3): tube(M('#2B1A16',.42,.25),[(sx*r*(.7+.12*i),-r*.28,r*(.72-.26*i)),(sx*r*(1.2+.06*i),-r*.3,r*(1.02-.3*i))],[r*.09,r*.03],g)
    return g
def pack(R,H,E,skin,sleeve,mouth,hand=None):
    AG=empty('arms',(0,0,0),R); MG=empty('mouth',(0,0,0),H); p=dict(R=R,H=H,arms=AG,mouth=MG,eyes=E)
    p['armf']=lambda l,r:(clear(AG),limbs(AG,l,r,skin,sleeve,hand)); p['mouthf']=lambda op,mood:(clear(MG),mouth(MG,op,mood))
    p['armf']((-.55,-.15,.95),(.55,-.15,.95)); p['mouthf'](.8,1); return p
def shoes(R,skin,col,x=.17,top=.7,sock=True):
    for s in(-x,x):
        tube(skin,[(s,0,top),(s,0,.4),(s,0,.14)],[.1,.09,.085],R)
        if sock: ell(M('#FFFFFF',.7),(s,0,.17),(.105,.105,.07),parent=R)
        ell(M(col,.45,.2),(s,-.06,.08),(.13,.2,.095),parent=R)
KIDS={ # skin, hair, style, top, bottom, trim, outfit, glasses, shoes
 'chintu':('#C98A5B','#241A18','short','#2F8FE0','#3DB36B','#FFFFFF','shorts',0,'#F0592B'),
 'tara':('#A86F48','#1E1614','bob','#8E5BD6','#8E5BD6','#FF9FC7','frock',1,'#FFC21F'),
 'riya':('#E3AE84','#5A3018','bun','#FF6F61','#FF6F61','#FFF0C9','frock',0,'#2FA7A0'),
 'dadi':('#C08A60','#E4E2E6','bun','#B5305E','#B5305E','#FFC94A','gown',1,'#7A4A2A'),
}
def kid(name):
    sk,hc,style,top,bot,tr,fit,gl,sh=KIDS[name]; R=empty(name); skin=M(sk,.55); hair=M(hc,.45,.2); t=M(top,.7); b=M(bot,.7); trim=M(tr,.65); E=[]
    if fit=='frock':
        shoes(R,skin,sh); lathe(t,[(0,1.42),(.17,1.42),(.23,1.33),(.25,1.18),(.27,1.05),(.36,.85),(.47,.64),(.5,.56),(.47,.54),(0,.58)],R); lathe(trim,[(.49,.55),(.525,.58),(.5,.66),(.465,.66)],R); lathe(trim,[(.262,1.0),(.29,1.03),(.29,1.09),(.258,1.12)],R); ell(trim,(0,-.27,1.27),.045,parent=R,seg=16)
    elif fit=='gown':
        for s in(-.17,.17): ell(M(sh,.5),(s,-.16,.06),(.13,.2,.08),parent=R)
        lathe(t,[(0,1.42),(.2,1.42),(.28,1.3),(.31,1.05),(.36,.8),(.43,.4),(.48,.08),(.45,.05),(0,.08)],R); lathe(trim,[(.47,.07),(.5,.1),(.48,.2),(.455,.2)],R)
        tube(trim,[(-.3,-.12,1.32),(-.12,-.31,1.18),(.12,-.33,.98),(.3,-.24,.78),(.4,-.02,.66)],[.06,.075,.075,.07,.05],R)
    else:
        shoes(R,skin,sh); lathe(t,[(0,1.43),(.18,1.42),(.26,1.33),(.29,1.15),(.31,.9),(.31,.78),(.28,.76),(0,.8)],R)
        for y in(1.18,1.0): lathe(trim,[(.292+(1.18-y)*.05,y-.03),(.312+(1.18-y)*.05,y-.02),(.312+(1.18-y)*.05,y+.02),(.29+(1.18-y)*.05,y+.03)],R)
        ell(b,(0,0,.74),(.31,.29,.15),parent=R)
        for s in(-.17,.17): tube(b,[(s,0,.74),(s*1.05,0,.6),(s*1.08,0,.46)],[.15,.155,.16],R)
    tube(skin,[(0,0,1.36),(0,0,1.6)],[.13,.13],R)
    H=empty(name+'Head',(0,0,1.42),R); c=(0,0,.62); s=(.6,.53,.56)
    blob(skin,[(c,s),((-.27,-.17,.42),(.3,.3,.25)),((.27,-.17,.42),(.3,.3,.25)),((0,-.12,.25),(.24,.26,.17)),((-.6,.02,.55),(.09,.07,.13)),((.6,.02,.55),(.09,.07,.13))],H)
    cap=blob(hair,[((0,.11,.72),(.67,.57,.6)),((0,.28,.48),(.58,.38,.42))]+([((sx*.5,.08,.42),(.2,.36,.36)) for sx in(-1,1)] if style=='bob' else []),H,.03,20)
    cut=ell(hair,(0,-.62,.40 if style!='short' else .44),(.6,.62,.53 if style!='short' else .56),parent=H); bo=cap.modifiers.new('b','BOOLEAN'); bo.object=cut; bo.operation='DIFFERENCE'; cut.hide_render=True; cut.display_type='WIRE'
    if style=='short':
        for x,z,r in((-.34,1.13,.3),(-.12,1.22,.1),(.1,1.24,-.1),(.32,1.15,-.3)): tube(hair,[(x*.9,-.3,z-.06),(x,-.5,z-.04),(x+.12,-.56,z-.17)],[.13,.1,.02],H)
        tube(hair,[(0,.05,1.28),(.05,.03,1.42),(.16,-.02,1.46)],[.07,.05,.012],H)
    else:
        for sx in(-1,1): tube(hair,[(sx*.02,-.47,1.17),(sx*.2,-.6,1.06),(sx*.42,-.5,.9),(sx*.6,-.25,.7),(sx*.63,-.1,.52)],[.05,.115,.12,.09,.03],H)
    if style=='bun': ell(hair,(0,.1,1.42),(.26,.25,.22),parent=H); lathe(trim,[(.17,1.24),(.215,1.255),(.215,1.29),(.17,1.3)],H).location=(0,.1,0)
    if style=='bob': ell(trim,(.5,-.3,.98),(.1,.08,.1),parent=H); [ell(trim,(.5+a*.11,-.31,1.0),(.085,.05,.075),(0,a*.5,0),H) for a in(-1,1)]
    for sx in(-1,1):
        E.append(eye2(H,name,sx,-.535,.32,'#6B3A1E' if name!='tara' else '#4A3324',sk))
        tube(hair if name!='dadi' else M('#BDB9C2',.6),[(sx*.14,-.585,.86),(sx*.23,-.6,.905),(sx*.34,-.53,.845)],[.012,.022,.01],H); blush(H,(sx*.37,-.435,.43),(.15,.035,.11),(0,0,sx*.62),{'tara':'#B5533F','dadi':'#C9654F'}.get(name,'#E0785A'),.3)
        if gl: gm=M('#3A2A55',.3,.5); tube(gm,[(sx*.23+.19*math.cos(a),-.69-.0*math.sin(a)+.11*abs(math.cos(a))*(1 if sx*math.cos(a)>0 else .3),.63+.185*math.sin(a)) for a in [i/18*TAU_ for i in range(19)]],[.018]*19,H)
    if gl: tube(gm,[(-.05,-.68,.66),(0,-.7,.69),(.05,-.68,.66)],[.016]*3,H)
    ell(M('#B97850',.5) if sk<'#D' else M('#D08C5E',.5),(0,-.575,.5),(.052,.045,.04),parent=H)
    return pack(R,H,E,skin,t,lambda g,op,mood:grin(g,(0,-.05,.42),(.5,.52,.4),.36 if mood>0 else .39,.17 if mood>0 else .12,op if op>.1 else 0,mood=mood))
TAU_=2*math.pi
ANIMALS={ # fur, light, dark, ears, iris, clothes(colour of a scarf/bow), extra
 'sheru':('#F6B13C','#FFE9B8','#C4571E','round','#7A4A12','#2FA7E0','mane'),
 'chunmun':('#F4EEF2','#FFFFFF','#F7A6BC','long','#C2497A','#7A6BE0','fluff'),
 'mini':('#F58B4C','#FFF1DC','#C75A20','point','#3E9A5A','#E0407A','stripes'),
 'golu':('#FAFAF7','#FFFFFF','#2A2A33','round','#5A3A22','#F0592B','panda'),
 'natkhat':('#8A5A3C','#F3CDA0','#5E3A26','side','#5A3015','#FFC21F','monkey'),
 'chatur':('#E8622C','#FFF3E2','#3A2320','point','#8A5A12','#2FA77A','fox'),
 'gauri':('#FFF6EA','#FFD9CF','#8A5A3C','cow','#5A3A22','#3D7BE0','cow'),
 'rui':('#6B5A66','#C9B4BE','#FFF8EE','side','#3A2A44','#F25C8A','wool'),
 'bholu':('#7B4B2E','#E9C08F','#4B2C1B','round','#3A2416','#35B44A','bear'),
}
def animal(name):
    fc,lc,dc,ears,iris,scarf,ex=ANIMALS[name]; R=empty(name); f=M(fc,.75); l=M(lc,.75); d=M(dc,.7); E=[]; pk=M('#F5A0B0',.65)
    limb=d if ex in('panda','fox') else f
    if ex=='wool':
        rnd=random.Random(3); blob(d,[((0,0,.78),(.42,.38,.45))]+[((.4*math.cos(a)*math.cos(b),.36*math.sin(a)*math.cos(b),.8+.42*math.sin(b)),.15) for b in(-.7,-.2,.3,.8) for a in [i/9*TAU_+b for i in range(9)]],R,.035,3)
    else: blob(f,[((0,0,.72),(.4,.36,.44)),((0,0,1.12),(.3,.28,.32))],R); ell(l,(0,-.12,.74),(.29,.285,.38),parent=R)
    for sx in(-1,1): tube(limb,[(sx*.19,0,.5),(sx*.2,-.01,.25),(sx*.2,-.02,.1)],[.17,.155,.14],R); ell(limb,(sx*.2,-.08,.08),(.16,.22,.09),parent=R)
    T={'mane':[(0,.33,.5),(.25,.6,.5),(.45,.62,.8)],'monkey':[(0,.3,.45),(.4,.6,.35),(.62,.55,.75),(.45,.5,.98)],'fox':[(0,.3,.45),(.35,.6,.5),(.6,.55,.95)],'stripes':[(0,.3,.45),(.35,.55,.5),(.55,.5,1.0)],'cow':[(0,.33,.6),(.3,.5,.6),(.42,.48,.3)]}.get(ex)
    if T: tube(f,T,([.08,.15,.2] if ex=='fox' else [.055]*len(T)),R); ell(l if ex=='fox' else d,T[-1],(.14,.13,.19) if ex=='fox' else (.09,.09,.12),parent=R) if ex in('mane','fox','cow') else None
    else: ell(l if ex=='fluff' else (d if ex in('panda','wool') else f),(0,.4,.5),.13,parent=R)
    sc=M(scarf,.6); tube(sc,[(.27*math.cos(a),.25*math.sin(a),1.33) for a in [i/14*TAU_ for i in range(15)]],[.06]*15,R); [ell(sc,(a*.11,-.31,1.29),(.11,.05,.075),(0,a*.35,0),R) for a in(-1,1)]; ell(sc,(0,-.34,1.29),.045,parent=R,seg=16)
    H=empty(name+'Head',(0,0,1.36),R)
    if ex=='mane':
        for r_,n,y in((.62,15,.12),(.56,13,-.08)):
            for i in range(n): a=i/n*TAU_; ell(d if y>0 else M('#DB7426',.75),(r_*math.cos(a),y,.6+r_*.94*math.sin(a)),(.2,.17,.2),parent=H,seg=20)
    if ex=='wool': blob(d,[((.42*math.cos(a),.12,.72+.34*math.sin(a)),.2) for a in [i/8*TAU_ for i in range(8)]]+[((x,-.12,1.08),.2) for x in(-.26,0,.26)]+[((0,.2,.7),.5)],H,.035,3)
    blob(f,[((0,0,.6),(.58,.52,.52)),((-.25,-.15,.42),(.28,.28,.24)),((.25,-.15,.42),(.28,.28,.24))],H)
    mc,ms=(0,-.33,.4),(.3,.28,.2)
    if ex=='monkey': blob(l,[((-.2,-.34,.66),(.24,.19,.23)),((.2,-.34,.66),(.24,.19,.23)),(mc,(.36,.27,.23))],H,.03,6)
    else: ell(l if ex!='wool' else l,mc,ms,parent=H)
    for sx in(-1,1):
        if ears=='round': ell(d if ex=='panda' else f,(sx*.44,.02,1.03),(.19,.11,.19),parent=H); ell(d if ex=='panda' else l,(sx*.44,-.06,1.02),(.115,.06,.115),parent=H)
        if ears=='side': ell(f,(sx*.64,.02,.66),(.17,.08,.17) if ex!='wool' else (.22,.07,.1),(0,sx*(.3 if ex=='wool' else 0),0),H); ell(l if ex!='wool' else pk,(sx*.65,-.05,.66),(.11,.05,.11) if ex!='wool' else (.14,.04,.055),(0,sx*(.3 if ex=='wool' else 0),0),H)
        if ears=='long': tube(f,[(sx*.2,.02,1.0),(sx*.27,.02,1.35),(sx*.36,-.02,1.68)],[.1,.15,.07],H); tube(pk,[(sx*.215,-.08,1.12),(sx*.27,-.105,1.36),(sx*.335,-.08,1.58)],[.04,.075,.03],H)
        if ears=='point':
            for m_,s_,y in((f,1,0),(l,.6,-.075)):
                o=lathe(m_,[(0,.34*s_),(.035,.32*s_),(.19*s_,.0),(.15*s_,-.06),(0,-.06)],H,24); o.location=(sx*.36,.02+y,1.0); o.rotation_euler=(0,sx*.32,0); o.scale=(1,.55,1)
            if ex=='fox': ell(d,(sx*.465,.02,1.3),(.05,.05,.07),parent=H)
        if ears=='cow': ell(f,(sx*.62,.02,.78),(.22,.07,.11),(0,-sx*.15,0),H); ell(pk,(sx*.64,-.045,.78),(.14,.04,.06),(0,-sx*.15,0),H); tube(M('#F2DDB0',.4),[(sx*.25,.02,1.05),(sx*.34,.0,1.2),(sx*.29,-.02,1.33)],[.08,.06,.02],H)
        if ex=='panda': ell(d,(sx*.23,-.43,.66),(.18,.1,.2),(0,-sx*.35,sx*.3),H)
        E.append(eye2(H,name,sx,-.485 if ex not in('panda','monkey') else -.525,.34,iris,fc))
        tube(d if ex not in('panda','wool') else M('#3A2A33',.6),[(sx*.14,-.5,.9),(sx*.23,-.52,.945),(sx*.34,-.44,.89)],[.012,.022,.01],H)
        if ex in('stripes','fluff','sheru'): [tube(M('#FFFFFF' if ex=='stripes' else '#C9BFC8',.5),[(sx*.26,-.5,.42+k*.05),(sx*.6,-.5,.44+k*.12)],[.009,.005],H) for k in(-1,0,1)]
    if ex=='stripes': [tube(d,[(x,-.36+abs(x)*.25,1.0+.02),(x*.9,-.45+abs(x)*.2,.9)],[.035,.015],H) for x in(-.17,0,.17)]
    if ex=='cow': ell(d,(.3,-.2,.93),(.24,.24,.2),parent=H); ell(d,(-.22,-.2,1.0),(.16,.14,.12),parent=R)
    ell(M('#F27C97',.35,.4) if ex in('fluff','stripes','cow') else M('#2A1B1B',.3,.6),(0,-.6,.525),(.085,.055,.06),parent=H)
    return pack(R,H,E,limb,None,lambda g,op,mood:grin(g,mc,ms,.385 if mood>0 else .4,.15,(op*.75 if op>.1 else 0),'#5A2A28',mood),limb)
def friend(name): return kid(name) if name in KIDS else animal(name)
NAMES=list(KIDS)+list(ANIMALS)
