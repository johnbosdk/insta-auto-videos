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
 'chatur':('slit',.115,.235,.67),'gauri':('dot',.115,.285,.68),'rui':('sleepy',.125,.225,.66),'bholu':('dot',.09,.2,.67),
 'aarav':('round',.13,.23,.63),'zoya':('almond',.145,.24,.63),'kabir':('dot',.1,.22,.63),'maa':('almond',.13,.225,.63),'papa':('tall',.105,.2,.62),'dada':('dot',.075,.22,.61),'teacher':('round',.11,.225,.62),
 'doctor':('almond',.115,.22,.62),'kisan':('dot',.09,.215,.62),'halwai':('round',.105,.215,.62),'moti':('dot',.115,.23,.69),'bagha':('slit',.13,.235,.68),'chuhu':('dot',.11,.2,.68),'zebu':('tall',.11,.23,.7),'pinku':('round',.105,.24,.7),
 'koko':('dot',.085,.25,.7),'hiru':('almond',.14,.27,.68),'gilly':('dot',.12,.22,.68),'hippo':('round',.1,.22,.76),'jirafi':('almond',.13,.24,.68),'ghodu':('tall',.105,.23,.74),'bakri':('slit',.11,.25,.7),'dino':('round',.135,.23,.7),'dragu':('slit',.13,.235,.7),'pari':('almond',.145,.245,.68),'totu':('round',.15,.27,1.08),'pipu':('round',.095,.19,.68),'batku':('dot',.09,.22,.7),'ullu':('round',.19,.21,.66),'murgi':('dot',.075,.2,.7),'kaua':('round',.1,.2,.7),'chidiya':('dot',.095,.21,.7),'mor':('almond',.11,.21,.7),'gulabo':('tall',.09,.2,.7)}
def eye2(H,name,sx,y,yaw,iris,skin):
    k,r,x,z=EYES[name]; g=empty('eye',(sx*x,y,z),H); g.rotation_euler=(0,0,sx*yaw); W=glow('#FFFFFF'); blk=M('#1A1010',.15,1)
    if k=='dot':
        ell(M('#2A1712' if name!='gauri' else '#3A2018',.12,1),(0,0,0),(r,r*.5,r*1.2),parent=g); ell(W,(-r*.3,-r*.42,r*.42),(r*.3,r*.12,r*.34),parent=g,seg=16); ell(W,(r*.3,-r*.42,-r*.4),(r*.13,r*.08,r*.14),parent=g,seg=16)
    else:
        a,b=dict(round=(1,1.1),tall=(.86,1.4),almond=(1.1,.92),slit=(1.08,1),sleepy=(1.05,1.05))[k]; q={'tall':(.68,.95),'slit':(.86,.88),'almond':(.7,.76)}.get(k,(.68,.74)); pu={'slit':(.2,.66),'tall':(.46,.66)}.get(k,(.46,.5))
        ell(M('#FFFFFF',.25,.6),(0,0,0),(r*a,r*.42,r*b),parent=g); ell(M(iris,.25,.8),(0,-r*.2,-r*.03),(r*q[0],r*.32,r*q[1]),parent=g); ell(blk,(0,-r*.3,-r*.03),(r*pu[0],r*.27,r*pu[1]),parent=g)
        ell(W,(-r*.24,-r*.53,r*.27),(r*.2,r*.08,r*.23),parent=g,seg=16); ell(W,(r*.22,-r*.52,-r*.27),(r*.09,r*.05,r*.1),parent=g,seg=16)
        if k=='sleepy': ell(M(skin,.7),(0,-r*.06,r*.62),(r*1.12,r*.56,r*.62),parent=g)
    if name in('riya','gauri','zoya','maa','hiru'):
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
 'aarav':('#D9A273','#2B1A16','short','#E8402F','#3A4A7A','#FFD23B','shorts',0,'#FFFFFF'),
 'zoya':('#EBBE97','#6B3A20','long','#4FC7B5','#4FC7B5','#FFFFFF','frock',0,'#E0407A'),
 'kabir':('#7E4E33','#17110F','curly','#FF9A3D','#2F6FB0','#FFFFFF','shorts',0,'#35B44A'),
 'maa':('#C98A5B','#1E1614','bun','#1FA39A','#1FA39A','#FF7FA8','gown',0,'#C98A3A'),
 'papa':('#B97A4E','#1E1614','short','#5B8DEF','#4A4F63','#FFFFFF','pants',0,'#4B2C1B'),
 'dada':('#C98F66','#EDEBEE','bald','#F7EFDC','#F7EFDC','#C98A3A','gown',1,'#7A4A2A'),
 'teacher':('#A86F48','#2B1A16','long','#E0567A','#4A3F8C','#FFE9A8','gown',1,'#3A2A55'),
 'doctor':('#D9A273','#2B1A16','short','#FFFFFF','#5FA8D8','#D8EEF8','pants',1,'#FFFFFF'),
 'kisan':('#9A623E','#2B1A16','short','#F3E3BE','#6FA0C8','#FFFFFF','pants',0,'#7A4A2A'),
 'halwai':('#C98A5B','#1E1614','short','#C0392B','#5A4636','#FFFFFF','pants',0,'#4B2C1B'),
 'dadi':('#C08A60','#E4E2E6','bun','#B5305E','#B5305E','#FFC94A','gown',1,'#7A4A2A'),
}
def kid(name):
    sk,hc,style,top,bot,tr,fit,gl,sh=KIDS[name]; R=empty(name); skin=M(sk,.55); hair=M(hc,.45,.2); t=M(top,.7); b=M(bot,.7); trim=M(tr,.65); E=[]
    if fit in('kurta','lehenga'):
        if fit=='kurta':
            for q in(-.17,.17): tube(b,[(q,0,.7),(q*1.05,0,.4),(q*1.05,0,.12)],[.15,.14,.12],R); ell(M(sh,.45,.2),(q,-.07,.07),(.135,.21,.09),parent=R)
            lathe(t,[(0,1.43),(.18,1.42),(.27,1.33),(.3,1.12),(.32,.85),(.38,.5),(.36,.47),(0,.5)],R); lathe(trim,[(.365,.46),(.4,.48),(.385,.56),(.36,.56)],R); tube(trim,[(0,-.2,1.42),(0,-.31,1.2),(0,-.325,.95)],[.045]*3,R); lathe(trim,[(.15,1.4),(.2,1.41),(.2,1.47),(.15,1.47)],R)
        else:
            for q in(-.17,.17): ell(M(sh,.45,.2),(q,-.2,.06),(.12,.2,.08),parent=R)
            lathe(t,[(0,1.42),(.17,1.42),(.24,1.33),(.26,1.18),(.27,1.02),(0,1.0)],R); lathe(b,[(0,1.05),(.27,1.03),(.4,.8),(.56,.45),(.66,.1),(.62,.07),(0,.1)],R); [lathe(trim,[(q-.015,z-.03),(q+.02,z-.025),(q+.005,z+.03),(q-.025,z+.03)],R) for q,z in((.652,.13),(.625,.25),(.29,1.0))]; [ell(trim,(q*math.cos(a),q*math.sin(a),.52),.03,parent=R,seg=8) for q in(.545,) for a in [k/14*TAU_ for k in range(14)]]
            tube(trim,[(.18,-.16,1.38),(.02,-.3,1.2),(-.2,-.24,1.02),(-.3,.05,.98)],[.05,.065,.06,.04],R)
    elif fit=='pants':
        for q in(-.17,.17): tube(b,[(q,0,.8),(q*1.05,0,.45),(q*1.05,0,.12)],[.17,.15,.135],R); ell(M(sh,.45,.2),(q,-.07,.07),(.135,.21,.09),parent=R)
        lathe(t,[(0,1.43),(.18,1.42),(.27,1.33),(.3,1.15),(.32,.9),(.33,.7),(.3,.68),(0,.72)],R); [ell(trim,(0,-.31,z),.025,parent=R,seg=12) for z in(1.18,1.02,.86)]
    elif fit=='frock':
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
    blob(skin,[(c,s),((-.27,-.17,.42),(.3,.3,.25)),((.27,-.17,.42),(.3,.3,.25)),((0,-.12,.25),(.24,.26,.17)),*[((sx*(.53 if style in('bob','long') else .6),.02,.55),(.09,.07,.13)) for sx in(-1,1)]],H)
    cap=blob(hair,[((0,.11,.72),(.67,.57,.6)),((0,.28,.48),(.58,.38,.42))]+([((sx*.5,.08,.42),(.2,.36,.36)) for sx in(-1,1)] if style in('bob','long') else [])+([((0,.33,.2),(.52,.24,.62))] if style=='long' else []),H,.03,20)
    cut=ell(hair,(0,-.62,.40 if style not in('short','flat') else .44),(.6,.62,.53 if style not in('short','flat') else .56),parent=H); bo=cap.modifiers.new('b','BOOLEAN'); bo.object=cut; bo.operation='DIFFERENCE'; cut.hide_render=True; cut.display_type='WIRE'
    if name=='kisan' or style=='flat': pass
    elif style=='short':
        for x,z,r in((-.34,1.13,.3),(-.12,1.22,.1),(.1,1.24,-.1),(.32,1.15,-.3)): tube(hair,[(x*.9,-.3,z-.06),(x,-.5,z-.04),(x+.12,-.56,z-.17)],[.13,.1,.02],H)
        tube(hair,[(0,.05,1.28),(.05,.03,1.42),(.16,-.02,1.46)],[.07,.05,.012],H)
    elif style=='curly': [ell(hair,(.6*math.cos(a)*q,-.34+.3*k,.98+.3*math.sin(a)*q+.1*k),.17,parent=H,seg=18) for k,q in((0,.92),(1,.95),(2,.9)) for a in [i/7*math.pi for i in range(8)]]
    elif style=='bald': cap.hide_render=True; [ell(hair,(sx*.56,.1,.62+z),(.12,.2,.13),parent=H,seg=20) for sx in(-1,1) for z in(-.08,.1)]
    else:
        for sx in(-1,1): tube(hair,[(sx*.02,-.47,1.17),(sx*.2,-.6,1.06),(sx*.42,-.5,.9),(sx*.6,-.25,.7),(sx*.63,-.1,.52)],[.05,.115,.12,.09,.03],H)
    if style=='bun': ell(hair,(0,.1,1.42),(.26,.25,.22),parent=H); lathe(trim,[(.17,1.24),(.215,1.255),(.215,1.29),(.17,1.3)],H).location=(0,.1,0)
    if style=='bob': ell(trim,(.5,-.3,.98),(.1,.08,.1),parent=H); [ell(trim,(.5+a*.11,-.31,1.0),(.085,.05,.075),(0,a*.5,0),H) for a in(-1,1)]
    for sx in(-1,1):
        E.append(eye2(H,name,sx,-.535,.32,'#6B3A1E' if name!='tara' else '#4A3324',sk))
        tube(hair if name!='dadi' else M('#BDB9C2',.6),[(sx*.14,-.585,.86),(sx*.23,-.6,.905),(sx*.34,-.53,.845)],[.012,.022,.01],H).name='brow'; blush(H,(sx*.37,-.435,.43),(.15,.035,.11),(0,0,sx*.62),{'tara':'#B5533F','dadi':'#C9654F'}.get(name,'#E0785A'),.3)
        if gl: gm=M('#3A2A55',.3,.5); g_=tube(gm,[(sx*.23+.19*math.cos(a),-.69-.0*math.sin(a)+.11*abs(math.cos(a))*(1 if sx*math.cos(a)>0 else .3),.63+.185*math.sin(a)) for a in [i/18*TAU_ for i in range(19)]],[.018]*19,H); g_.visible_shadow=False
    if gl: tube(gm,[(-.05,-.68,.66),(0,-.7,.69),(.05,-.68,.66)],[.016]*3,H)
    ell(M('#B97850',.5) if sk<'#D' else M('#D08C5E',.5),(0,-.575,.5),(.052,.045,.04),parent=H)
    if name in('papa','dada','kisan','halwai'): [tube(hair,[(0,-.575,.455),(sx*.1,-.575,.45),(sx*.21,-.535,.475 if name!='kisan' else .43)],[.03,.036,.008],H) for sx in(-1,1)]
    if name=='kisan' and style!='flat': lathe(M('#E9C46A',.9),[(0,1.5),(.3,1.46),(.42,1.12),(.95,1.0),(.95,.95),(.4,1.0),(0,1.05)],H); lathe(M('#E8402F',.8),[(.4,1.13),(.44,1.12),(.45,1.22),(.4,1.24)],H)
    if name=='halwai' and style!='flat': lathe(M('#FFFFFF',.8),[(0,1.62),(.4,1.6),(.52,1.45),(.46,1.3),(.44,1.05),(0,1.05)],H); lathe(M('#FFFFFF',.8),[(.33,.62),(.36,.64),(.34,1.0),(.31,1.02)],R)
    if name=='doctor' and style!='flat': tube(M('#3A4A5A',.4),[(-.16,-.2,1.42),(-.17,-.32,1.2),(0,-.35,1.02),(.17,-.32,1.2),(.16,-.2,1.42)],[.022]*5,R); ell(M('#C7CED8',.2,.8),(0,-.37,.99),(.06,.03,.06),parent=R,seg=16)
    return pack(R,H,E,t if LONG[0] else skin,t,lambda g,op,mood:grin(g,(0,-.05,.42),(.5,.52,.4),.36 if mood>0 else .39,.17 if mood>0 else .12,op if op>.1 else 0,mood=mood),skin)
TAU_=2*math.pi
SIZE=dict(dadi=1.12,dada=1.14,maa=1.2,papa=1.25,teacher=1.2,doctor=1.22,kisan=1.22,halwai=1.2,chuhu=.72,pipu=.85,batku=.7,murgi=.75,ullu=.8,totu=.8,mini=.9,chunmun=.9)   # use as s= in setk
ANIMALS={ # fur, light, dark, ears, iris, clothes(colour of a scarf/bow), extra
 'sheru':('#F6B13C','#FFE9B8','#C4571E','round','#7A4A12','#2FA7E0','mane'),
 'chunmun':('#F4EEF2','#FFFFFF','#F7A6BC','long','#C2497A','#7A6BE0','fluff'),
 'mini':('#F58B4C','#FFF1DC','#C75A20','point','#3E9A5A','#E0407A','stripes'),
 'golu':('#FAFAF7','#FFFFFF','#2A2A33','round','#5A3A22','#F0592B','panda'),
 'natkhat':('#8A5A3C','#F3CDA0','#5E3A26','side','#5A3015','#FFC21F','monkey'),
 'chatur':('#E8622C','#FFF3E2','#3A2320','point','#8A5A12','#2FA77A','fox'),
 'gauri':('#FFF6EA','#FFD9CF','#8A5A3C','cow','#5A3A22','#3D7BE0','cow'),
 'rui':('#6B5A66','#C9B4BE','#FFF8EE','side','#3A2A44','#F25C8A','wool'),
 'moti':('#E0A867','#FFF3E0','#8A5230','flop','#5A3015','#E8402F','dog'),
 'bagha':('#F7922E','#FFF3E0','#33201A','round','#4A7A2A','#2F6FE0','tiger'),
 'chuhu':('#AEB4C2','#F6C6CF','#7E8494','big','#2A2A33','#FFC21F','mouse'),
 'zebu':('#FBFBFB','#E9E6EA','#2A2A33','point','#5A3A22','#35B44A','tiger'),
 'pinku':('#F6A5B6','#FBC9D3','#D96F88','tiny','#5A3A6A','#5B8DEF','pig'),
 'koko':('#98A2B3','#E6EAF0','#5E6675','fluffy','#5A3A22','#35B4A0','koala'),
 'hiru':('#C68647','#FFF0D8','#FFF6E6','cow','#4A2A15','#B05BD0','deer'),
 'totu':('#63BF45','#DDF2A0','#3E8F2E','none','#C98A12','#FF7043','frog'),
 'gilly':('#B5673A','#FFE9CF','#8A4726','round','#3A2416','#8E5BD6','squirrel'),
 'hippo':('#9C8FB8','#C9BEDC','#7A6D98','round','#3A2A44','#FFC21F','hippo'),
 'jirafi':('#FFCB4F','#FFF0C9','#B5673A','cow','#4A2A15','#2FA7E0','giraffe'),
 'ghodu':('#B9733F','#F0CDA0','#4B2C1B','point','#3A2416','#E8402F','horse'),
 'bakri':('#EDE6DC','#FFFFFF','#8A7A6A','cow','#A8741A','#35B44A','goat'),
 'dino':('#5CC9A0','#E3F7C0','#FF9A3D','none','#7A3A12','#FFFFFF','dino'),
 'dragu':('#E8607A','#FFE0B0','#FFC21F','none','#2F7A4A','#5B8DEF','dragon'),
 'pari':('#FFF7FC','#FFE3F0','#FFD23B','point','#7A4AC9','#FF8FC0','unicorn'),
 'bholu':('#7B4B2E','#E9C08F','#4B2C1B','round','#3A2416','#35B44A','bear'),
}
def animal(name):
    fc,lc,dc,ears,iris,scarf,ex=ANIMALS[name]; R=empty(name); f=M(fc,.75); l=M(lc,.75); d=M(dc,.7); E=[]; pk=M('#F5A0B0',.65)
    limb=d if ex in('panda','fox') else f
    if ex=='wool':
        rnd=random.Random(3); blob(d,[((0,0,.78),(.42,.38,.45))]+[((.4*math.cos(a)*math.cos(b),.36*math.sin(a)*math.cos(b),.8+.42*math.sin(b)),.15) for b in(-.7,-.2,.3,.8) for a in [i/9*TAU_+b for i in range(9)]],R,.035,3)
    else: blob(f,[((0,0,.72),(.4,.36,.44)),((0,0,1.12),(.3,.28,.32))],R); ell(l,(0,-.12,.74),(.29,.285,.38),parent=R)
    for sx in(-1,1): tube(limb,[(sx*.19,0,.5),(sx*.2,-.01,.25),(sx*.2,-.02,.1)],[.17,.155,.14],R); ell(limb,(sx*.2,-.08,.08),(.16,.22,.09),parent=R)
    T={'mane':[(0,.33,.5),(.25,.6,.5),(.45,.62,.8)],'monkey':[(0,.3,.45),(.4,.6,.35),(.62,.55,.75),(.45,.5,.98)],'fox':[(0,.3,.45),(.35,.6,.5),(.6,.55,.95)],'stripes':[(0,.3,.45),(.35,.55,.5),(.55,.5,1.0)],'cow':[(0,.33,.6),(.3,.5,.6),(.42,.48,.3)],'dog':[(0,.3,.5),(.25,.55,.7),(.4,.5,1.0)],'tiger':[(0,.3,.45),(.35,.55,.5),(.55,.5,1.0)],'mouse':[(0,.33,.35),(.45,.6,.2),(.8,.5,.55),(.72,.45,.9)],'pig':[(0,.36,.6),(.12,.5,.72),(.0,.54,.8)]}.get(ex)
    if T: tube(f,T,([.08,.15,.2] if ex=='fox' else ([.06,.035,.025,.012] if ex=='mouse' else [.055]*len(T))),R); ell(l if ex=='fox' else d,T[-1],(.14,.13,.19) if ex=='fox' else (.09,.09,.12),parent=R) if ex in('mane','fox','cow') else None
    else: ell(l if ex=='fluff' else (d if ex in('panda','wool') else f),(0,.4,.5),.13 if ex!='frog' else .02,parent=R)
    sc=M(scarf,.6); tube(sc,[(.27*math.cos(a),.25*math.sin(a),1.33) for a in [i/14*TAU_ for i in range(15)]],[.06]*15,R); [ell(sc,(a*.11,-.31,1.29),(.11,.05,.075),(0,a*.35,0),R) for a in(-1,1)]; ell(sc,(0,-.34,1.29),.045,parent=R,seg=16)
    H=empty(name+'Head',(0,0,1.36),R)
    if ex=='mane':
        for r_,n,y in((.62,15,.12),(.56,13,-.08)):
            for i in range(n): a=i/n*TAU_; ell(d if y>0 else M('#DB7426',.75),(r_*math.cos(a),y,.6+r_*.94*math.sin(a)),(.2,.17,.2),parent=H,seg=20)
    if ex=='wool': blob(d,[((.42*math.cos(a),.12,.72+.34*math.sin(a)),.2) for a in [i/8*TAU_ for i in range(8)]]+[((x,-.12,1.08),.2) for x in(-.26,0,.26)]+[((0,.2,.7),.5)],H,.035,3)
    blob(f,[((0,0,.6),(.58,.52,.52)),((-.25,-.15,.42),(.28,.28,.24)),((.25,-.15,.42),(.28,.28,.24))],H)
    mc,ms=(0,-.33,.4),(.3,.28,.2)
    if ex=='monkey': blob(l,[((-.2,-.34,.66),(.24,.19,.23)),((.2,-.34,.66),(.24,.19,.23)),(mc,(.36,.27,.23))],H,.03,6)
    elif ex in('hippo','horse'): mc,ms=(0,-.34,.38),((.42,.33,.27) if ex=='hippo' else (.32,.34,.25)); ell(l,mc,ms,parent=H)
    elif ex=='frog': mc,ms=(0,-.2,.42),(.46,.36,.26); ell(l,mc,ms,parent=H)
    else: ell(l,mc,ms,parent=H)
    for sx in(-1,1):
        if ears=='round': ell(d if ex=='panda' else f,(sx*.44,.02,1.03),(.19,.11,.19),parent=H); ell(d if ex=='panda' else l,(sx*.44,-.06,1.02),(.115,.06,.115),parent=H)
        if ears=='side': ell(f,(sx*.64,.02,.66),(.17,.08,.17) if ex!='wool' else (.22,.07,.1),(0,sx*(.3 if ex=='wool' else 0),0),H); ell(l if ex!='wool' else pk,(sx*.65,-.05,.66),(.11,.05,.11) if ex!='wool' else (.14,.04,.055),(0,sx*(.3 if ex=='wool' else 0),0),H)
        if ears=='flop': tube(d,[(sx*.4,.0,1.05),(sx*.62,-.04,.95),(sx*.68,-.08,.6),(sx*.64,-.1,.38)],[.09,.15,.17,.1],H)
        if ears=='big': ell(f,(sx*.56,.06,1.08),(.34,.09,.34),parent=H); ell(l,(sx*.56,-.015,1.07),(.24,.05,.24),parent=H)
        if ears=='fluffy': blob(f,[((sx*(.62+.12*math.cos(a)),.04,.92+.14*math.sin(a)),.17) for a in [i/6*TAU_ for i in range(6)]],H,.03,3); ell(l,(sx*.63,-.13,.9),(.14,.06,.14),parent=H)
        if ears=='tiny': tube(f,[(sx*.3,-.05,1.05),(sx*.42,-.14,1.22),(sx*.45,-.3,1.1)],[.13,.11,.02],H)
        if ex=='frog': ell(f,(sx*.27,-.2,1.06),(.21,.2,.21),parent=H)
        if ex=='deer': [tube(M('#8A5A3C',.6),q,[.045,.035,.015],H) for q in([(sx*.2,.02,1.08),(sx*.3,.02,1.35),(sx*.24,0,1.62)],[(sx*.28,.02,1.3),(sx*.42,.0,1.42),(sx*.46,-.02,1.56)])]; ell(d,(sx*.24,.27,1.05),.05,parent=R,seg=12); ell(d,(sx*.33,.16,.8),.05,parent=R,seg=12)
        if ears=='long': tube(f,[(sx*.2,.02,1.0),(sx*.27,.02,1.35),(sx*.36,-.02,1.68)],[.1,.15,.07],H); tube(pk,[(sx*.215,-.08,1.12),(sx*.27,-.105,1.36),(sx*.335,-.08,1.58)],[.04,.075,.03],H)
        if ears=='point':
            for m_,s_,y in((f,1,0),(l,.6,-.075)):
                o=lathe(m_,[(0,.34*s_),(.035,.32*s_),(.19*s_,.0),(.15*s_,-.06),(0,-.06)],H,24); o.location=(sx*.36,.02+y,1.0); o.rotation_euler=(0,sx*.32,0); o.scale=(1,.55,1)
            if ex=='fox': ell(d,(sx*.465,.02,1.3),(.05,.05,.07),parent=H)
        if ears=='cow': ell(f,(sx*.62,.02,.78),(.22,.07,.11),(0,-sx*.15,0),H); ell(pk,(sx*.64,-.045,.78),(.14,.04,.06),(0,-sx*.15,0),H); tube(M('#F2DDB0',.4),[(sx*.25,.02,1.05),(sx*.34,.0,1.2),(sx*.29,-.02,1.33)],[.08,.06,.02],H)
        if ex=='panda': ell(d,(sx*.23,-.43,.66),(.18,.1,.2),(0,-sx*.35,sx*.3),H)
        E.append(eye2(H,name,sx,-.36 if ex=='frog' else -.485 if ex not in('panda','monkey') else -.525,.34 if ex!='frog' else .2,iris,fc))
        if ex!='frog': tube(d if ex not in('panda','wool','deer','tiger') else M('#3A2A33',.6),[(sx*.14,-.5,.9),(sx*.23,-.52,.945),(sx*.34,-.44,.89)],[.012,.022,.01],H).name='brow'
        if ex in('stripes','fluff','sheru'): [tube(M('#FFFFFF' if ex=='stripes' else '#C9BFC8',.5),[(sx*.26,-.5,.42+k*.05),(sx*.6,-.5,.44+k*.12)],[.009,.005],H) for k in(-1,0,1)]
    if ex=='stripes': [tube(d,[(x,-.36+abs(x)*.25,1.0+.02),(x*.9,-.45+abs(x)*.2,.9)],[.035,.015],H) for x in(-.17,0,.17)]
    if ex=='tiger':
        for x in(-.17,0,.17): tube(d,[(x,-.34+abs(x)*.25,1.03),(x*.9,-.46+abs(x)*.2,.92)],[.035,.012],H)
        for sx in(-1,1):
            for z in(.5,.68): tube(d,[(sx*.57,-.12,z+.03),(sx*.47,-.35,z)],[.035,.01],H)
            for z in(.6,.8,1.0): tube(d,[(sx*(.4-.12*(z-.6)),.0,z+.02),(sx*(.33-.1*(z-.6)),-.22,z)],[.035,.01],R)
    if ex=='cow': ell(d,(.3,-.2,.93),(.24,.24,.2),parent=H); ell(d,(-.22,-.2,1.0),(.16,.14,.12),parent=R)
    if ex=='squirrel': blob(f,[((.2,.42,.45),(.2,.18,.25)),((.55,.5,.75),(.27,.22,.33)),((.8,.48,1.2),(.3,.22,.36)),((.72,.42,1.62),(.22,.18,.22))],R,.04,5)
    if ex=='giraffe':
        for sx in(-1,1): tube(f,[(sx*.17,.02,1.05),(sx*.19,.02,1.35)],[.05,.045],H); ell(d,(sx*.19,.02,1.4),.08,parent=H,seg=16)
        for x,z in((.36,.95),(-.4,.85),(.1,1.08),(-.15,1.06)): ell(d,(x,-.42+abs(x)*.45,z),(.09,.04,.075),parent=H,seg=16)
        for x,z in((.33,.95),(-.34,.7),(.36,.55),(-.27,1.12)): ell(d,(x,-.13,z),(.07,.09,.08),parent=R,seg=16)
    if ex in('horse','unicorn'):
        cs=['#FF7FA8','#FFC94A','#6FD0B0','#6FA8F5','#B08CF0'] if ex=='unicorn' else [dc]*5
        for k,cc in enumerate(cs): tube(M(cc,.6,.2),[(0,-.42+.17*k,1.1),(.12-.24*(k%2),-.46+.2*k,1.24-.02*k),(.3-.6*(k%2),-.42+.22*k,1.02-.05*k)],[.09,.11,.02],H); tube(M(cc,.6,.2),[(-.1+.05*k,.33,.6),(-.05+.06*k,.62,.55),(.0+.08*k,.66,.15)],[.05,.07,.015],R)
        if ex=='unicorn': tube(M('#FFD23B',.3,.6),[(0,-.4,1.08),(0,-.5,1.34),(0,-.57,1.58)],[.085,.05,.008],H)
    if ex=='goat': tube(M('#FFFFFF',.8),[(0,-.5,.24),(0,-.52,.08),(0,-.48,-.06)],[.09,.06,.01],H)
    if ex in('dino','dragon'):
        for k in range(5): a=.25+k*.42; tube(d,[(0,.02+.5*math.sin(a-.25)*.9,.62+.5*math.cos(a-.25)),(0,.04+.78*math.sin(a-.25)*.9,.62+.74*math.cos(a-.25))],[.12,.01],H)
        for z in(1.1,.8,.5): tube(d,[(0,.3,z),(0,.56,z+.06)],[.11,.01],R)
        tube(f,[(0,.25,.45),(.25,.55,.25),(.6,.6,.15),(.85,.45,.25)],[.22,.17,.1,.02],R)
        if ex=='dragon':
            for sx in(-1,1): ell(M('#FFB03D',.6),(sx*.62,.3,1.05),(.4,.05,.26),(0,-sx*.5,0),R); tube(M('#FFF3D0',.4),[(sx*.24,-.05,1.05),(sx*.34,.0,1.25),(sx*.38,.03,1.42)],[.08,.05,.01],H)
    if ex=='hippo': [ell(d,(a*.1,-.62,.55),(.03,.02,.035),parent=H,seg=10) for a in(-1,1)]
    if ex=='pig': ell(M('#E8849A',.6),(0,-.6,.52),(.17,.08,.13),parent=H); [ell(M('#A84A62',.6),(a*.06,-.68,.52),(.026,.02,.045),parent=H,seg=12) for a in(-1,1)]
    elif ex in('hippo','dino','dragon'): [ell(M(dc if ex=='hippo' else '#3A5A4A' if ex=='dino' else '#8A2A44',.6),(a*.08,-.6,.52),.022,parent=H,seg=10) for a in(-1,1)]
    elif ex=='koala': ell(M('#2A2A33',.35,.5),(0,-.6,.58),(.11,.08,.17),parent=H)
    elif ex=='frog': [ell(M('#3E8F2E',.6),(a*.06,-.555,.62),.018,parent=H,seg=10) for a in(-1,1)]
    else: ell(M('#F27C97',.35,.4) if ex in('fluff','stripes','cow','mouse') else M('#2A1B1B',.3,.6),(0,-.6,.525),(.085,.055,.06),parent=H)
    p=pack(R,H,E,limb,None,lambda g,op,mood:grin(g,mc,ms,.385 if mood>0 else .4,.15 if ex!='frog' else .26,(op*.75 if op>.1 else 0),'#5A2A28',mood),limb)
    p['mspec']=(mc,ms,.36,.15 if ex!='frog' else .24); return p
LONG=[False]   # dress() turns this on for outfits with long sleeves
MORE={}   # filled by creatures.py
BIRDS={ # body, front, wing, beak, comb/tuft, iris
 'pipu':('#2C3550','#FFFFFF','#2C3550','#FF9A2E','#FFD23B','#3A2A1A'),'batku':('#FFD84A','#FFF0A8','#FFC21F','#FF8A2E','#FFB01F','#2A1712'),
 'ullu':('#9A6B4A','#F3D9B0','#7A5038','#F2A93B','#7A5038','#E8A81E'),'murgi':('#FFFFFF','#FFF3E0','#F3E3D0','#FFB02E','#E8402F','#2A1712'),
 'kaua':('#33343F','#5A5C6C','#25262F','#FFB02E','#33343F','#2A1712'),'chidiya':('#5FB8F0','#FFF3E0','#3A8FD0','#FFA02E','#FFD23B','#2A1712'),'mor':('#1F86C9','#5FD0C0','#17699F','#E8B04A','#3FD08A','#2A1712'),'gulabo':('#FF9FBE','#FFD0DE','#FF7FA8','#3A3A44','#FF7FA8','#2A1712')}
def bird(name):
    b,fr,wg,bk,tf,iris=BIRDS[name]; R=empty(name); B=M(b,.75); F_=M(fr,.75); W=M(wg,.75); K=M(bk,.4,.3); E=[]
    blob(B,[((0,0,.72),(.44,.4,.52)),((0,.05,1.15),(.32,.3,.3))],R); ell(F_,(0,-.13,.72),(.35,.31,.44),parent=R)
    for sx in(-1,1):
        tube(K,[(sx*.18,0,.3),(sx*.18,-.02,.08)],[.06,.055],R); [ell(K,(sx*.18+.1*math.sin(a),-.1-.08*math.cos(a),.045),(.05,.12,.045),(0,0,a),R,16) for a in(-.55,0,.55)]
    for a in(-.12,0,.12): tube(W,[(a,.3,.55),(a*1.8,.52,.62),(a*2.6,.64,.8)],[.1,.09,.02],R)
    H=empty(name+'Head',(0,0,1.3),R); blob(B,[((0,0,.6),(.54,.49,.5))],H,.03,3)
    if name=='pipu': [ell(F_,(sx*.19,-.2,.6),(.27,.32,.33),parent=H) for sx in(-1,1)]
    elif name=='ullu': [ell(F_,(sx*.21,-.3,.66),(.27,.21,.28),parent=H) for sx in(-1,1)]; [tube(W,[(sx*.25,-.1,1.0),(sx*.42,-.12,1.2),(sx*.5,-.1,1.38)],[.12,.09,.01],H) for sx in(-1,1)]
    elif name=='murgi': [ell(M(tf,.5,.2),(0,y,z),(.07,.13,.13),parent=H) for y,z in((-.22,1.08),(-.02,1.16),(.16,1.1))]; ell(M(tf,.5,.2),(0,-.5,.28),(.07,.05,.12),parent=H)
    if name=='mor':
        for k in range(11): a=math.pi*(.08+.84*k/10); x,z=1.45*math.cos(a),.75+1.6*math.sin(a); tube(M('#2FA88A',.7),[(0,.3,.8),(x*.6,.42,.8+(z-.8)*.6),(x,.45,z)],[.05,.08,.09],R); ell(M('#35C98A',.6),(x,.42,z),(.19,.05,.19),parent=R,seg=20); ell(M('#FFC94A',.5),(x,.37,z),(.13,.04,.13),parent=R,seg=16); ell(M('#2438A8',.4,.3),(x,.33,z),(.075,.04,.075),parent=R,seg=14)
    if name in('pipu','batku','chidiya','mor','kaua','gulabo'): [tube(M(tf,.7),[(0,-.02,1.07),(a,-.04,1.2),(a*2.2,-.1,1.25)],[.04,.035,.01],H) for a in(-.08,0,.08)]
    w=.17 if name=='batku' else .1; ell(K,(0,-.56,.53),(w,.17,.065),(.15,0,0),H)
    for sx in(-1,1): E.append(eye2(H,name,sx,-.5 if name!='ullu' else -.52,.3,iris,b))
    def beak(g,op,mood): ell(K,(0,-.53,.475-.07*op),(w*.85,.13,.045),(.15+.5*op,0,0),g); op>.15 and ell(M('#8A2A30',.6),(0,-.52,.5-.03*op),(w*.6,.1,.03+.03*op),parent=g)
    return pack(R,H,E,W,None,beak,W)
def _friend(name,**new):
    """friend('chintu',top='#E8402F',bottom='#2F6FB0',hair=..,skin=..,trim=..,shoes=..) or friend('sheru',fur=..,light=..,dark=..,scarf=..) gives the same friend new colours"""
    T,ks=(KIDS,('skin','hair','style','top','bottom','trim','outfit','glasses','shoes')) if name in KIDS else (ANIMALS,('fur','light','dark','ears','iris','scarf','extra')) if name in ANIMALS else (None,())
    if new and T:
        old=T[name]; T[name]=tuple(new.get(k,v) for k,v in zip(ks,old))
        try: return _friend(name)
        finally: T[name]=old
    if name in MORE: return MORE[name](name)
    return kid(name) if name in KIDS else bird(name) if name in BIRDS else animal(name)
FACE_SKIN={'golu':'#2A2A33','natkhat':'#F3CDA0','pipu':'#FFFFFF','ullu':'#F3D9B0','robo':'#EAF6FF','titli':'#F0C9A0','lali':'#F3CDA0','ghongha':'#F2C98A','suraj':'#FFC92E','chanda':'#FFF0B8','badal':'#FFFFFF','taara':'#FFD23B','boond':'#4FB8F0','aalu':'#FF9F7A','jinni':'#C9A6F2',
 'machhli':'#35C4B5','octo':'#A66BE0','whalu':'#4F8FD8','kekda':'#F0533A','bhanwra':'#FFC92E','kachhua':'#7CC46A','illi':'#8CD04A','pihu':'#D99A6C'}
def friend(name,**new):
    """any friend by name; children, grown-ups and four-legged animals also take new colours: top, bottom, trim, shoes, hair, skin / fur, light, dark, scarf"""
    p=_friend(name,**new); p['name']=name; p['skin']=new.get('skin') or new.get('fur') or FACE_SKIN.get(name) or (KIDS.get(name) or ANIMALS.get(name) or BIRDS.get(name) or ['#FFFFFF'])[0]
    if 'mspec' not in p: p['mspec']=((0,-.05,.42),(.5,.52,.4),.36,.17) if name in KIDS or name=='pihu' else None
    return p
def _pihu(n):
    p=pihu(); p['armf']=lambda l,r:(clear(p['arms']),pihu_arms(p['arms'],l,r)); p['mouthf']=lambda op,mood:(clear(p['mouth']),grin(p['mouth'],(0,-.05,.42),(.5,.52,.4),.36 if mood>0 else .39,.17 if mood>0 else .12,op if op>.1 else 0,mood=mood)); return p
MORE['pihu']=_pihu
NAMES=list(KIDS)+list(ANIMALS)+list(BIRDS)
