"""Sea, garden, sky and make-believe friends, same use as the others: friend('machhli'), setk(...). Those without arms ignore armL/armR."""
from friends import *
import friends as _f
EYES.update(machhli=('round',.15,.24,.75),octo=('almond',.15,.21,1.15),whalu=('dot',.1,.42,.75),kekda=('round',.15,.27,1.3),titli=('dot',.09,.13,1.32),bhanwra=('round',.12,.18,1.25),lali=('dot',.1,.17,.62),ghongha=('round',.12,.17,1.22),kachhua=('dot',.095,.17,1.0),illi=('tall',.12,.17,1.0),
 suraj=('almond',.15,.24,1.2),chanda=('sleepy',.13,.2,1.2),badal=('dot',.1,.24,1.05),robo=('round',.14,.21,1.72),aalu=('tall',.17,.0,1.72),jinni=('almond',.13,.2,1.6),taara=('tall',.12,.17,1.12),boond=('dot',.11,.18,.85))
def mk(R,H,E,c,s,z,w,arms=None,col='#6A2A33'):
    MG=empty('mouth',(0,0,0),H); AG=empty('arms',(0,0,0),R); p=dict(R=R,H=H,eyes=E,mouth=MG,arms=AG,mspec=(c,s,z-.02,w)); p['mouthf']=lambda op,mood:(clear(MG),grin(MG,c,s,z if mood>0 else z+.03,w,op*.75 if op>.1 else 0,col,mood))
    p['armf']=(lambda l,r:(clear(AG),limbs(AG,l,r,*arms))) if arms else (lambda l,r:None); p['armf']((-.6,-.15,.95),(.6,-.15,.95)); p['mouthf'](.8,1); return p
def eyes(H,n,c,s,yaw,iris,skin,xs=(-1,1)):
    k,r,x,z=EYES[n]; return [eye2(H,n,sx,on(c,s,x*sx,z)[1]-.02,yaw,iris,skin) for sx in xs]
def star_pts(r1,r2,n=5): return [((r1 if i%2==0 else r2)*math.cos(math.pi/2+i*math.pi/n),(r1 if i%2==0 else r2)*math.sin(math.pi/2+i*math.pi/n)) for i in range(2*n)]
def machhli(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); c,s=(0,0,.75),(.62,.5,.55); ell(M('#35C4B5',.4,.4),c,s,parent=H); [ell(M('#FFE27A',.45,.3),on(c,s,x,z,-.02),(.07,.03,.07),parent=H,seg=14) for x,z in((-.4,1.0),(.42,.98),(-.12,1.18),(.16,1.2))]
    for sx in(-1,1): ell(M('#FF8FC0',.5,.3),(sx*.72,.05,.7),(.26,.05,.17),(0,sx*.4,0),H)
    blob(M('#FF8FC0',.5,.3),[((0,.1,1.32),(.28,.06,.2)),((.1,.25,1.25),(.2,.06,.15))],H,.03,4); [ell(M('#FF8FC0',.5,.3),(0,.75,.75+q*.22),(.07,.25,.24),(q*.6,0,0),H) for q in(-1,1)]; return mk(R,H,eyes(H,n,c,s,.3,'#2F6FB0','#35C4B5'),c,s,.52,.18)
def octo(n):
    R=empty(n); m=M('#A66BE0',.5,.3); [tube(m,[(.25*math.cos(a),.22*math.sin(a),.6),(.62*math.cos(a),.5*math.sin(a),.28),(.85*math.cos(a),.7*math.sin(a),.1),(1.05*math.cos(a),.85*math.sin(a),.22)],[.19,.15,.11,.05],R) for a in [i/8*2*math.pi+.2 for i in range(8)]]; H=empty(n+'H',(0,0,0),R); c,s=(0,0,1.05),(.62,.55,.62); ell(m,c,s,parent=H); [ell(M('#C99BF2',.5),on(c,s,x,z,-.01),(.07,.03,.06),parent=H,seg=14) for x,z in((-.2,1.5),(.1,1.56),(.32,1.42))]; return mk(R,H,eyes(H,n,c,s,.3,'#3A2A6A','#A66BE0'),c,s,.88,.17)
def whalu(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); c,s=(0,0,.75),(.95,.95,.72); ell(M('#4F8FD8',.4,.3),c,s,parent=H); b=(0,-.04,.62),(.9,.94,.6); ell(M('#EAF6FF',.5),*b,parent=H); [ell(M('#3F7BC4',.4,.3),(sx*.98,-.1,.5),(.32,.16,.08),(0,sx*.5,0),H) for sx in(-1,1)]; tube(M('#4F8FD8',.4,.3),[(0,.7,.7),(0,1.3,1.0),(0,1.5,1.6)],[.4,.2,.12],H); [ell(M('#4F8FD8',.4,.3),(sx*.28,1.5,1.72),(.32,.12,.14),(0,-sx*.4,0),H) for sx in(-1,1)]; [tube(M('#BDE8FF',.1,.8),[(0,0,1.45),(a*.12,0,1.75),(a*.4,0,1.85),(a*.48,0,1.68)],[.04,.05,.05,.03],H) for a in(-1,0,1)]; return mk(R,H,eyes(H,n,c,s,.42,'#2A2A33','#4F8FD8'),b[0],b[1],.52,.34)
def kekda(n):
    R=empty(n); m=M('#F0533A',.4,.4); H=empty(n+'H',(0,0,0),R); c,s=(0,0,.55),(.75,.5,.42); ell(m,c,s,parent=H); [tube(m,[(sx*.6,y,.42),(sx*(.95),y*1.3,.35),(sx*1.05,y*1.4,.02)],[.07,.06,.03],R) for sx in(-1,1) for y in(-.2,.08,.32)]
    for sx in(-1,1): tube(m,[(sx*.65,-.15,.65),(sx*1.0,-.25,.9),(sx*.98,-.3,1.25)],[.09,.09,.07],R); ell(m,(sx*.98,-.32,1.42),(.2,.12,.22),parent=R); tube(M('#D93F2A',.4,.4),[(sx*.98,-.34,1.5),(sx*.84,-.34,1.78)],[.1,.01],R); tube(m,[(sx*1.0,-.34,1.5),(sx*1.13,-.34,1.76)],[.1,.01],R); tube(m,[(sx*.24,-.15,.85),(sx*.27,-.16,1.22)],[.05,.05],H)
    k,r,x,z=EYES[n]; return mk(R,H,[eye2(H,n,sx,-.2,.12,'#2A6A5A','#F0533A') for sx in(-1,1)],c,s,.5,.22)
def titli(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); a_,b_=M('#FF8A3D',.6),M('#8E5BD6',.6)
    for sx in(-1,1): ell(b_,(sx*.68,.12,1.25),(.58,.05,.5),(0,-sx*.45,0),R); ell(a_,(sx*.7,.06,1.27),(.4,.04,.33),(0,-sx*.45,0),R); ell(M('#FFE98A',.6),(sx*.76,.02,1.3),(.17,.03,.14),parent=R); ell(b_,(sx*.5,.12,.62),(.38,.05,.36),(0,sx*.5,0),R); ell(M('#FF9FC0',.6),(sx*.5,.07,.62),(.23,.04,.22),(0,sx*.5,0),R); tube(M('#3A2A44'),[(sx*.08,-.05,1.55),(sx*.18,-.08,1.8),(sx*.34,-.1,1.9)],[.02,.018,.018],H); ell(a_,(sx*.35,-.1,1.92),.05,parent=H,seg=12)
    blob(M('#5A3F7A',.7),[((0,0,.85),(.13,.13,.3)),((0,0,.5),(.1,.1,.25))],R,.025,4); c,s=(0,0,1.27),(.32,.3,.31); ell(M('#F0C9A0',.6),c,s,parent=H); return mk(R,H,eyes(H,n,c,s,.3,'#3A2A6A','#F0C9A0'),c,s,1.17,.1)
def bhanwra(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); y,k=M('#FFC92E',.6),M('#2F2630',.7); ell(y,(0,.08,.62),(.4,.42,.46),parent=R); [ell(k,(0,.08,z),(r,r*1.05,.075),parent=R) for z,r in((.48,.4),(.72,.405))]; tube(k,[(0,.45,.4),(0,.62,.3)],[.06,.005],R); [ell(M('#E6F7FF',.08,.9),(sx*.52,.25,1.0),(.36,.05,.2),(0,-sx*.6,0),R) for sx in(-1,1)]; [(tube(k,[(sx*.1,-.05,1.55),(sx*.16,-.12,1.78)],[.022]*2,H),ell(y,(sx*.17,-.13,1.8),.055,parent=H,seg=12)) for sx in(-1,1)]; c,s=(0,0,1.2),(.42,.38,.4); ell(y,c,s,parent=H); return mk(R,H,eyes(H,n,c,s,.3,'#5A3A15','#FFC92E'),c,s,1.05,.13)
def lali(n):
    R=empty(n); r_,k=M('#E8332F',.3,.6),M('#2A2329',.6); ell(r_,(0,.3,.55),(.68,.65,.55),parent=R); [ell(k,on((0,.3,.55),(.68,.65,.55),x,z,-.02),(.11,.05,.1),parent=R,seg=16) for x,z in((-.42,.85),(.42,.85),(-.15,1.0),(.17,.98))]; tube(k,[(0,-.18,.98),(0,.1,1.1),(0,.5,1.08)],[.02]*3,R); [tube(k,[(sx*.45,y,.2),(sx*.72,y,.03)],[.06,.05],R) for sx in(-1,1) for y in(0,.35)]; H=empty(n+'H',(0,-.35,0),R); c,s=(0,0,.58),(.4,.33,.38); ell(k,c,s,parent=H); f=(0,-.04,.55),(.34,.32,.32); ell(M('#F3CDA0',.6),*f,parent=H); [(tube(k,[(sx*.12,0,.92),(sx*.2,-.05,1.15)],[.02]*2,H),ell(r_,(sx*.21,-.06,1.18),.06,parent=H,seg=12)) for sx in(-1,1)]; return mk(R,H,eyes(H,n,f[0],f[1],.3,'#2A1712','#F3CDA0'),f[0],f[1],.45,.12)
def ghongha(n):
    R=empty(n); b=M('#F2C98A',.6); tube(b,[(.95,.1,.1),(.4,0,.16),(-.1,-.05,.18),(-.25,-.12,.5),(-.25,-.15,.85)],[.03,.17,.2,.18,.2],R); m=M('#E8705F',.45,.3); ell(m,(.42,.1,.72),(.55,.36,.55),parent=R); tube(M('#FFE0B8',.5),[(.42+(.46-.027*i)*math.cos(i*.62),-.27-.004*i,.72+(.46-.027*i)*math.sin(i*.62)) for i in range(17)],[.045]*17,R)
    H=empty(n+'H',(-.25,-.15,0),R); c,s=(0,0,.95),(.3,.28,.27); ell(b,c,s,parent=H); [tube(b,[(sx*.13,0,1.1),(sx*.17,-.02,1.25)],[.045,.045],H) for sx in(-1,1)]; k,r,x,z=EYES[n]; return mk(R,H,[eye2(H,n,sx,-.05,.15,'#4A6A2A','#F2C98A') for sx in(-1,1)],c,s,.9,.11)
def kachhua(n):
    R=empty(n); g=M('#7CC46A',.65); [ell(g,(sx*.42,y,.17),(.2,.22,.18),parent=R) for sx in(-1,1) for y in(-.15,.5)]; lathe(M('#4F9A5A',.55,.2),[(0,1.12),(.3,1.05),(.62,.78),(.76,.4),(.78,.3),(.0,.28)],R).location=(0,.2,0); lathe(M('#E8C97A',.7),[(.0,.24),(.8,.25),(.86,.32),(.78,.38),(0,.3)],R).location=(0,.2,0); [ell(M('#6DB86A',.55,.2),on((0,.2,.35),(.76,.76,.77),x,z,-.02),(.14,.05,.12),parent=R,seg=8) for x,z in((-.42,.72),(.42,.72),(0,.98))]; H=empty(n+'H',(0,-.55,-.05),R); tube(g,[(0,.3,.5),(0,.05,.68)],[.17,.15],H); c,s=(0,0,.92),(.34,.32,.31); ell(g,c,s,parent=H); return mk(R,H,eyes(H,n,c,s,.3,'#2A1712','#7CC46A'),c,s,.8,.14)
def illi(n):
    R=empty(n); cs=('#8CD04A','#B5E35A'); [(ell(M(cs[i%2],.6),(.0+.42*i,.12*i,.34+(.12 if i%2 else 0)),.32,parent=R),[tube(M('#FF8A3D',.6),[(.42*i+a,.12*i-.15,.12),(.42*i+a,.12*i-.2,.02)],[.05,.05],R) for a in(-.1,.1)]) for i in range(5)]; H=empty(n+'H',(-.15,-.12,0),R); c,s=(0,0,.88),(.4,.37,.38); ell(M('#8CD04A',.6),c,s,parent=H); [(tube(M('#3A5A2A'),[(sx*.12,0,1.2),(sx*.2,-.04,1.45)],[.02]*2,H),ell(M('#E0407A',.5),(sx*.21,-.05,1.48),.06,parent=H,seg=12)) for sx in(-1,1)]; return mk(R,H,eyes(H,n,c,s,.3,'#4A2A6A','#8CD04A'),c,s,.72,.14)
def sky_face(n,col,iris,extra):
    R=empty(n); H=empty(n+'H',(0,0,0),R); c,s=(0,0,1.1),(.72,.45,.7); extra(H); ell(M(col,.55,.1),c,s,parent=H); return mk(R,H,eyes(H,n,c,s,.22,iris,col),c,s,.9,.2)
def suraj(n): return sky_face(n,'#FFC92E','#8A4A12',lambda H:[tube(M('#FF9A2E' if i%2 else '#FFB52E',.6),[(.7*math.cos(a),.05,1.1+.7*math.sin(a)),((1.12 if i%2 else 1.0)*math.cos(a),.05,1.1+(1.12 if i%2 else 1.0)*math.sin(a))],[.17,.02],H) for i,a in enumerate([k/14*2*math.pi for k in range(14)])])
def chanda(n): return sky_face(n,'#FFF0B8','#4A4A8A',lambda H:[ell(M('#EBD894',.8),(x,-.34,z),(q,.09,q),parent=H,seg=18) for x,z,q in((-.42,1.45,.1),(.45,1.4,.07),(.5,.85,.09))]+[tube(M('#5B6BC9',.8),[(-.6,.0,1.55),(0,-.1,1.92),(.6,0,1.55)],[.16,.3,.14],H),tube(M('#5B6BC9',.8),[(.3,0,1.85),(.8,.05,1.8),(1.0,.0,1.4)],[.2,.12,.05],H),ell(M('#FFFFFF',.9),(1.0,0,1.35),.12,parent=H)])
def badal(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); blob(M('#FFFFFF',.95),[((0,0,1.0),(.72,.42,.52)),((-.68,.05,.85),(.42,.32,.34)),((.7,.05,.88),(.46,.34,.37)),((-.3,.06,1.35),(.4,.3,.33)),((.32,.06,1.42),(.46,.33,.36))],H,.05,5); c,s=(0,0,1.0),(.72,.45,.54); return mk(R,H,eyes(H,n,c,s,.2,'#2A3A6A','#FFFFFF'),c,s,.88,.16)
def taara(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); m=M('#FFD23B',.4,.4); blob(m,[((0,0,1.1),(.52,.3,.5))]+[((q*math.cos(a),0,1.1+q*math.sin(a)),(w,.2*w/.3,w)) for a in [math.pi/2+i*2*math.pi/5 for i in range(5)] for q,w in((.45,.3),(.66,.22),(.84,.14))],H,.04,7); c,s=(0,0,1.08),(.5,.29,.5); return mk(R,H,eyes(H,n,c,s,.12,'#7A4A12','#FFD23B'),c,s,.95,.14)
def boond(n):
    R=empty(n); H=empty(n+'H',(0,0,0),R); lathe(M('#4FB8F0',.12,.9),[(0,1.75),(.05,1.65),(.22,1.35),(.5,.95),(.58,.65),(.45,.3),(.2,.12),(0,.1)],H); c,s=(0,0,.68),(.58,.58,.58); return mk(R,H,eyes(H,n,c,s,.3,'#1F3A6A','#4FB8F0'),c,s,.6,.15)
def box_(m,loc,s,par,bev=.06):
    from places import box; return box(m,loc,s,parent=par,bev=bev)
def robo(n):
    R=empty(n); a,b=M('#7FC4E8',.3,.6),M('#FF9A3D',.35,.5); box_(a,(0,0,.85),(.38,.3,.38),R,.1); box_(M('#2C3E60',.5),(0,-.3,.9),(.24,.03,.18),R,.03); [ell(glow(c),(x,-.34,.98),.045,parent=R,seg=12) for x,c in((-.12,'#FF5F5F'),(0,'#FFD23B'),(.12,'#5FE08A'))]; [(tube(M('#8A94A8',.3,.7),[(sx*.2,0,.5),(sx*.2,0,.15)],[.08]*2,R),box_(b,(sx*.2,-.06,.08),(.15,.2,.08),R,.05)) for sx in(-1,1)]; H=empty(n+'H',(0,0,0),R); box_(a,(0,0,1.65),(.52,.38,.4),H,.13); box_(M('#EAF6FF',.4),(0,-.37,1.65),(.43,.03,.31),H,.05); tube(M('#8A94A8',.3,.7),[(0,0,2.0),(0,0,2.35)],[.03]*2,H); ell(glow('#FF5F5F'),(0,0,2.4),.08,parent=H); [ell(b,(sx*.56,0,1.65),(.07,.14,.14),parent=H) for sx in(-1,1)]
    c,s=(0,3,1.6),(4,3.42,4); return mk(R,H,[eye2(H,n,sx,-.4,.0,'#2F6FE0','#EAF6FF') for sx in(-1,1)],c,s,1.5,.16,(M('#8A94A8',.3,.7),a,b))
def aalu(n):
    R=empty(n); g=M('#FF9F7A',.5,.2); shoes(R,g,'#2FA7A0',.15,.5,False); lathe(M('#2FA7A0',.6),[(0,1.32),(.17,1.3),(.3,1.0),(.34,.6),(.3,.45),(0,.5)],R); H=empty(n+'H',(0,0,0),R); c,s=(0,0,1.7),(.55,.48,.48); ell(g,c,s,parent=H); [(tube(g,[(sx*.2,0,2.1),(sx*.3,-.03,2.4)],[.035]*2,H),ell(M('#FF7FA8',.4,.3),(sx*.31,-.03,2.45),.09,parent=H,seg=16)) for sx in(-1,1)]; E=[eye2(H,n,0,on(c,s,0,1.8)[1]-.02,0,'#7A3AC9','#FF9F7A')]; return mk(R,H,E,c,s,1.5,.17,(g,M('#2FA7A0',.6)))
def jinni(n):
    R=empty(n); sk=M('#C9A6F2',.55); tube(M('#A884E0',.6),[(0,0,1.0),(.2,.05,.65),(-.15,0,.35),(.1,0,.05)],[.33,.26,.15,.02],R); ell(sk,(0,0,1.1),(.33,.27,.3),parent=R); lathe(M('#FFC21F',.4,.4),[(.27,.78),(.36,.8),(.35,.92),(.28,.95)],R); H=empty(n+'H',(0,0,0),R); c,s=(0,0,1.6),(.5,.44,.44); ell(sk,c,s,parent=H); lathe(M('#FF8A3D',.7),[(0,2.35),(.12,2.3),(.42,2.05),(.5,1.88),(.44,1.8),(0,1.85)],H); ell(M('#FFD23B',.3,.6),(0,-.44,1.98),.08,parent=H,seg=16); [ell(sk,(sx*.52,0,1.55),(.12,.07,.14),parent=H) for sx in(-1,1)]; return mk(R,H,eyes(H,n,c,s,.3,'#3A2A6A','#C9A6F2'),c,s,1.42,.15,(sk,M('#FF8A3D',.7)))
CREATURES=['machhli','octo','whalu','kekda','titli','bhanwra','lali','ghongha','kachhua','illi','suraj','chanda','badal','taara','boond','robo','aalu','jinni']
_f.MORE.update({k:globals()[k] for k in CREATURES}); NAMES+=CREATURES
# ---------- costumes: wear(friend, 'crown') puts it on the head or back and it moves with them
def wear(p,what,c=None):
    H,R=p['H'],p['R']; t=1.16; G=empty('wear',(0,0,0),H)
    if what in('cap','helmet'): G.scale=(1.2,1.2,1.0); G.location=(0,-.02,.17)
    if what=='crown': G.location=(0,0,.1)
    if what=='flowers': G.scale=(1.2,1.2,1); G.location=(0,0,-.04)
    if what=='crown': lathe(M(c or '#FFD23B',.25,.7),[(.36,t-.02),(.4,t),(.42,t+.18),(.38,t+.18)],G); [(tube(M(c or '#FFD23B',.25,.7),[(.4*math.cos(a),.4*math.sin(a),t+.15),(.43*math.cos(a),.43*math.sin(a),t+.38)],[.07,.01],G),ell(M('#E8302F' if i%2 else '#2F8FE0',.15,.9),(.43*math.cos(a),.43*math.sin(a),t+.4),.05,parent=G,seg=12)) for i,a in enumerate([k/8*2*math.pi for k in range(8)])]
    if what=='party': lathe(M(c or '#E0407A',.6),[(0,t+.75),(.03,t+.7),(.33,t),(0,t+.02)],G); ell(M('#FFD23B',.8),(0,0,t+.77),.1,parent=G,seg=16); [ell(M('#FFFFFF',.6),(.33*q*math.cos(a),.33*q*math.sin(a),t+.72*(1-q)),.045,parent=G,seg=12) for q,a in((.75,-1.2),(.8,-2.0),(.5,-1.6),(.55,-.7))]
    if what=='cap': lathe(M(c or '#2F8FE0',.7),[(0,t+.16),(.35,t+.08),(.58,t-.18),(.6,t-.27),(0,t-.2)],G); ell(M(c or '#2F8FE0',.7),(0,-.62,t-.24),(.36,.3,.035),parent=G)
    if what=='helmet': lathe(M(c or '#FFC21F',.3,.6),[(0,t+.2),(.35,t+.12),(.62,t-.18),(.68,t-.27),(.6,t-.27),(0,t-.2)],G); ell(M('#FFFFFF',.4),(0,0,t+.05),(.09,.6,.17),parent=G)
    if what=='witch' or what=='magic': lathe(M(c or '#4A3FB0',.7),[(0,t+1.0),(.05,t+.9),(.36,t+.05),(.78,t-.04),(.76,t-.09),(0,t-.02)],G); lathe(M('#FFD23B',.5,.3),[(.35,t+.04),(.39,t+.05),(.37,t+.16),(.33,t+.17)],G)
    if what=='muffler': G.parent=R; tube(M(c or '#E8402F',.9),[(.3*math.cos(a),.28*math.sin(a),1.36) for a in [i/14*2*math.pi for i in range(15)]],[.1]*15,G); tube(M(c or '#E8402F',.9),[(.15,-.33,1.3),(.2,-.4,1.05),(.18,-.42,.85)],[.09,.1,.09],G)
    if what=='bag': G.parent=R; ell(M(c or '#F0592B',.7),(0,.42,.98),(.34,.2,.38),parent=G); [tube(M(c or '#F0592B',.7),[(sx*.2,.3,1.3),(sx*.24,-.1,1.42),(sx*.24,-.32,1.15),(sx*.27,.1,.75)],[.04]*4,G) for sx in(-1,1)]
    if what=='wings': G.parent=R; [(ell(M(c or '#FFFFFF',.5,.3),(sx*.6,.35,1.25),(.45,.04,.3),(0,-sx*.6,0),G),ell(M(c or '#FFFFFF',.5,.3),(sx*.5,.35,.85),(.32,.04,.2),(0,sx*.4,0),G)) for sx in(-1,1)]
    if what=='cape':
        G.parent=R; V=[];F2=[];n=18; P=((.25,1.4),(.36,1.2),(.46,.85),(.56,.5),(.64,.22))
        for q,z in P: V+=[((q+.02*math.sin(k*2.1))*math.cos(a),(q+.02*math.sin(k*2.1))*math.sin(a)+.04,z) for k,a in enumerate([math.pi*(-.04+1.08*i/n) for i in range(n+1)])]
        for u in range(len(P)-1):
            for k in range(n): v=u*(n+1)+k; F2.append((v,v+1,v+n+2,v+n+1))
        me=bpy.data.meshes.new('cape'); me.from_pydata(V,[],F2); o=bpy.data.objects.new('cape',me); _f.cast.C.collection.objects.link(o); fin(o,M(c or '#E8302F',.7),G); o.modifiers.new('s','SOLIDIFY').thickness=.03; q=o.modifiers.new('b','SUBSURF'); q.levels=q.render_levels=1
        tube(M('#FFD23B',.3,.6),[(-.2,-.17,1.4),(0,-.3,1.36),(.2,-.17,1.4)],[.03]*3,G)
    if what=='flowers': [ell(M(['#FF7FA8','#FFD23B','#FFFFFF','#B98CF0'][i%4],.6),(.5*math.cos(a),.46*math.sin(a)-.02,t-.1),.1,parent=G,seg=14) for i,a in enumerate([k/13*2*math.pi for k in range(13)])]
    if what=='headphones': tube(M(c or '#2F8FE0',.4,.4),[(-.62,.02,.7),(-.55,.02,t),(0,.02,t+.17),(.55,.02,t),(.62,.02,.7)],[.05]*5,G); [ell(M(c or '#2F8FE0',.4,.4),(sx*.64,.02,.62),(.1,.17,.19),parent=G) for sx in(-1,1)]
    return G
COSTUMES=['crown','party','cap','helmet','magic','muffler','bag','wings','cape','flowers','headphones']
