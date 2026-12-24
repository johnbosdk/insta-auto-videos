"""Full outfits for the children and grown-ups: p=dress('chintu','king'). Works with every person in KIDS and is posed with setk() like any friend. Colours can be changed: dress('tara','saree',top='#2F8FE0')."""
from creatures import *
from things import box,star,poly,cyl,heart,G as grp
W_='#FFFFFF'
def hat_soft(H,c,band,brim=None): lathe(M(c,.75),[(0,1.46),(.38,1.42),(.67,1.22),(.77,1.0),(.73,.92),(0,1.0)],H); lathe(M(band,.6),[(.74,.91),(.795,.92),(.79,1.03),(.74,1.04)],H); brim and ell(M(brim,.5,.3),(0,-.74,.96),(.42,.28,.035),(.18,0,0),H)
def peaked(H,c,badge='#FFD23B',peak='#1F2433'): lathe(M(c,.7),[(0,1.5),(.5,1.5),(.82,1.36),(.8,1.26),(.68,1.14),(.68,.96),(0,1.0)],H); lathe(M(peak,.5,.3),[(.675,.95),(.7,.95),(.7,1.1),(.675,1.1)],H); ell(M(peak,.3,.6),(0,-.62,.98),(.42,.28,.03),(.25,0,0),H); ell(M(badge,.3,.6),(0,-.75,1.26),(.1,.05,.11),parent=H,seg=16)
def turban(H,c,trim): [tube(M(c if k%2 else trim,.8),[(q*math.cos(a),q*.92*math.sin(a),z+.1*math.sin(a+k)) for a in [i/18*2*math.pi for i in range(19)]],[.13]*19,H) for k,(q,z) in enumerate(((.58,1.02),(.56,1.14),(.48,1.27),(.34,1.38)))]; ell(M(c,.8),(0,0,1.33),(.42,.4,.2),parent=H); ell(M('#E8302F',.1,1),(0,-.66,1.14),(.08,.05,.1),parent=H,seg=16); tube(M(trim,.7),[(0,-.62,1.2),(.03,-.6,1.45),(.12,-.58,1.62)],[.05,.07,.01],H)
def belt(R,c,z=.86,q=.325,buckle='#FFD23B'): lathe(M(c,.5,.2),[(q-.01,z-.05),(q+.025,z-.05),(q+.025,z+.05),(q-.01,z+.05)],R); box(M(buckle,.3,.6),(0,-q-.02,z),(.07,.025,.05),parent=R,bev=.015)
def tie(R,c): tube(M(c,.6),[(0,-.24,1.38),(0,-.33,1.2),(0,-.345,1.0)],[.035,.05,.065],R); ell(M(c,.6),(0,-.25,1.39),.05,parent=R,seg=12)
def bow(R,c): [ell(M(c,.6),(x*.09,-.25,1.38),(.09,.05,.065),(0,x*.3,0),R,16) for x in(-1,1)]; ell(M(c,.6),(0,-.28,1.38),.035,parent=R,seg=10)
def buttons(R,c,n=3,y=-.325): [ell(M(c,.3,.6),(0,y,1.2-.15*k),.03,parent=R,seg=12) for k in range(n)]
def pads(R,c): [box(M(c,.4,.4),(x*.26,0,1.44),(.12,.12,.025),(0,x*.45,0),parent=R,bev=.02) for x in(-1,1)]
def badge(R,x=.16,c='#FFD23B'): star(x,-.32,1.18,.075,c).parent=R
def beads(R,c='#FFD23B',q=.23,z=1.36): [ell(M(c,.25,.7),(q*math.cos(a),q*math.sin(a)-.03,z-.08*max(0,-math.sin(a))),.032,parent=R,seg=8) for a in [k/16*2*math.pi for k in range(16)]]
def boots(R,c): [(cyl(M(c,.4,.4),.158,.3,(x,0,.05),R),ell(M(c,.4,.4),(x,-.1,.09),(.15,.22,.1),parent=R)) for x in(-.18,.18)]
def king(p): beads(p['R'],z=1.4); wear(p,'cape','#C9203F'); wear(p,'crown')
def queen(p): beads(p['R']); wear(p,'crown')
def groom(p): turban(p['H'],'#E0407A','#FFD23B'); beads(p['R'],'#F4F0E6'); buttons(p['R'],'#FFD23B')
def school_(p): tie(p['R'],'#C9203F'); wear(p,'bag','#F0592B')
def police_(p): peaked(p['H'],'#B98F55'); belt(p['R'],'#6B3A22'); badge(p['R']); pads(p['R'],'#C9203F'); buttons(p['R'],'#FFD23B')
def fire(p): lathe(M('#E8302F',.3,.6),[(0,1.5),(.3,1.45),(.6,1.24),(.7,1.02),(.92,.93),(.9,.88),(0,.98)],p['H']); ell(M('#FFD23B',.3,.6),(0,-.6,1.24),(.13,.07,.15),parent=p['H'],seg=16); [lathe(M('#E9F56B',.5),[(.325,z-.035),(.35,z-.03),(.35,z+.03),(.325,z+.035)],p['R']) for z in(.82,1.05)]; boots(p['R'],'#2A2A33')
def astro(p):
    H,R=p['H'],p['R']; g=M('#E8F6FF',.02,1).copy(); g.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.05; ell(g,(0,0,.62),(.86,.82,.8),parent=H,seg=48); lathe(M('#FF9A3D',.4,.4),[(.4,1.36),(.52,1.38),(.52,1.47),(.4,1.48)],R); box(M('#DCE3EE',.5),(0,.42,1.0),(.3,.16,.36),parent=R,bev=.08); box(M('#3A4566',.5),(0,-.33,1.08),(.17,.03,.11),parent=R,bev=.02); [ell(glow(c),(x,-.37,1.1),.028,parent=R,seg=10) for x,c in((-.09,'#FF5F5F'),(0,'#FFD23B'),(.09,'#5FE08A'))]; belt(R,'#FF9A3D',.8,.33,'#DCE3EE'); boots(R,'#DCE3EE')
def chef(p): H,R=p['H'],p['R']; lathe(M(W_,.8),[(.62,.95),(.67,.96),(.67,1.2),(.6,1.22),(0,1.2)],H); blob(M(W_,.85),[((.36*math.cos(a),.34*math.sin(a),1.42),(.32,.3,.24)) for a in [k/6*2*math.pi for k in range(6)]]+[((0,0,1.5),(.4,.38,.24))],H,.045,5); [ell(M('#3A3A4A',.4,.3),(x,-.31,z),.03,parent=R,seg=10) for x in(-.09,.09) for z in(1.22,1.06,.9)]; tube(M('#E8402F',.8),[(.2*math.cos(a),.18*math.sin(a)-.03,1.43) for a in [k/12*2*math.pi for k in range(13)]],[.06]*13,R)
def farmer(p): H=p['H']; lathe(M('#E9C46A',.9),[(0,1.5),(.35,1.46),(.55,1.2),(1.0,1.0),(1.0,.95),(.5,1.0),(0,1.05)],H); lathe(M('#E8402F',.8),[(.6,1.13),(.64,1.12),(.6,1.24),(.56,1.24)],H); tube(M('#E8402F',.9),[(.22*math.cos(a),.2*math.sin(a),1.42) for a in [k/12*2*math.pi for k in range(13)]],[.065]*13,p['R'])
def hero(p): R=p['R']; wear(p,'cape','#FF8A2E'); star(0,-.335,1.1,.15,'#FFE05A').parent=R; belt(R,'#FF8A2E',.8,.325); boots(R,'#FF8A2E')
def pilot(p): peaked(p['H'],'#26335F'); tie(p['R'],'#1A2242'); pads(p['R'],'#FFD23B'); [ell(M('#FFD23B',.3,.6),(.15+x*.06,-.32,1.16),(.07,.02,.025),(0,-x*.3,0),p['R'],12) for x in(-1,1)]
def rain(p): H,R=p['H'],p['R']; hat_soft(H,'#FFD23B','#F0B81F','#FFD23B'); buttons(R,'#2F6FE0',4,-.34); boots(R,'#2F6FE0')
def winter(p): H,R=p['H'],p['R']; hat_soft(H,'#2FA7A0','#FFFFFF'); ell(M(W_,.95),(0,0,1.54),.15,parent=H); [lathe(M('#E8573F',.6,.2),[(.3,z-.1),(.38,z-.05),(.39,z+.04),(.3,z+.1)],R) for z in(.8,.98,1.16)]; wear(p,'muffler','#FFD23B'); boots(R,'#7A4A2A')
def night_(p): H=p['H']; tube(M('#5B8DEF',.85),[(0,0,.98),(.05,.05,1.38),(.45,.1,1.62),(.85,.05,1.3)],[.7,.52,.25,.08],H); ell(M(W_,.95),(.88,.05,1.18),.13,parent=H); lathe(M(W_,.9),[(.64,.93),(.73,.95),(.72,1.07),(.63,1.08)],H); buttons(p['R'],W_)
def cricket(p): hat_soft(p['H'],'#2F6FE0','#1F4FB0','#1F4FB0'); q=letter_('7',p['R'],(0,-.33,.93),.28,W_)
def letter_(t,R,loc,s,c):
    from things2 import letter; return letter(t,loc,s,c,.04,R)
def santa(p): H,R=p['H'],p['R']; q_=(tube(M('#E0302F',.85),[(0,0,.98),(.0,.05,1.38),(.38,.1,1.66),(.8,.05,1.4)],[.7,.52,.25,.08],H),ell(M(W_,.95),(.84,.05,1.28),.15,parent=H),ell(M('#E0302F',.85),(0,.02,1.1),(.70,.70,.2),parent=H)); [setattr(o,'visible_shadow',False) for o in q_]; lathe(M(W_,.95),[(.63,.9),(.77,.93),(.76,1.08),(.63,1.1)],H); [lathe(M(W_,.95),[(q-.03,z-.05),(q+.05,z-.04),(q+.05,z+.04),(q-.03,z+.05)],R) for q,z in((.33,.68),(.2,1.42))]; belt(R,'#2A2A33',.88); boots(R,'#2A2A33')
def fairy(p): wear(p,'wings','#E6D8FF'); wear(p,'flowers'); star(0,-.29,1.2,.08).parent=p['R']
def magician(p): H,R=p['H'],p['R']; lathe(M('#2A2340',.5,.3),[(0,1.72),(.5,1.72),(.52,1.68),(.5,1.08),(.88,1.04),(.88,.98),(0,1.0)],H); lathe(M('#E0407A',.5),[(.505,1.08),(.53,1.08),(.535,1.2),(.51,1.2)],H); bow(R,'#E0407A'); wear(p,'cape','#4A2F8A'); buttons(R,'#FFD23B')
def dancer(p): H,R=p['H'],p['R']; beads(R); beads(R,q=.28,z=1.26); wear(p,'flowers'); belt(R,'#FFD23B',1.02,.27); [poly(M(c,.6),[(0,0),(q*math.sin(-.75),-q*math.cos(.75)),(q*math.sin(-.35),-q*math.cos(.35)),(0,-q),(q*math.sin(.35),-q*math.cos(.35)),(q*math.sin(.75),-q*math.cos(.75))],.03,R,(0,-.33-.1*k,1.0),(.42,0,0)) for k,(q,c) in enumerate(((.78,'#FFD23B'),(.7,'#E8402F')))]; ell(M('#FFD23B',.25,.7),(0,-.56,.98),(.05,.03,.06),parent=H,seg=12)
def sailor(p): H,R=p['H'],p['R']; lathe(M(W_,.8),[(0,1.32),(.5,1.32),(.55,1.12),(.68,1.24),(.72,1.22),(.66,.96),(0,1.0)],H); lathe(M('#2F5FC4',.7),[(.68,1.0),(.7,1.0),(.715,1.08),(.695,1.08)],H); [poly(M('#2F5FC4',.7),[(0,0),(x*.27,.06),(x*.06,-.2)],.03,R,(0,-.29,1.36)) for x in(-1,1)]; bow(R,'#E8402F')
def lionsuit(p):
    H,R=p['H'],p['R']; [ell(M('#D9822B' if k%2 else '#C46A1E',.9),(.72*math.cos(a),.12,.62+.7*math.sin(a)),(.2,.18,.2),parent=H,seg=18) for k,a in enumerate([k/15*2*math.pi for k in range(15)])]; ell(M('#F6B13C',.9),(0,.2,.72),(.72,.55,.7),parent=H); [ell(M('#F6B13C',.9),(x*.45,.0,1.3),.17,parent=H,seg=18) for x in(-1,1)]; ell(M('#FFE9B8',.9),(0,-.2,1.0),(.2,.14,.26),parent=R); tube(M('#F6B13C',.9),[(0,.3,.7),(.4,.5,.6),(.6,.45,1.0)],[.05]*3,R); ell(M('#C46A1E',.9),(.6,.45,1.08),.1,parent=R)
def artist(p): H,R=p['H'],p['R']; ell(M('#C9203F',.85),(.1,0,1.24),(.78,.72,.2),(0,.15,0),H); ell(M('#C9203F',.85),(.13,0,1.45),.05,parent=H,seg=10); lathe(M('#FFF3E0',.85),[(.33,.62),(.36,.64),(.34,1.0),(.31,1.02)],R); [ell(M(c,.6),(x,-.345,z),(.05,.02,.045),parent=R,seg=12) for x,z,c in((-.15,.9,'#E8402F'),(.1,.82,'#2F8FE0'),(-.05,.74,'#FFC21F'),(.17,.93,'#35B44A'))]
def doc(p): R=p['R']; tube(M('#3A4A5A',.4),[(-.16,-.2,1.42),(-.17,-.33,1.2),(0,-.36,1.02),(.17,-.33,1.2),(.16,-.2,1.42)],[.022]*5,R); ell(M('#C7CED8',.2,.8),(0,-.38,.99),(.06,.03,.06),parent=R,seg=16); [box(M('#E3EAF2',.8),(x*.17,-.32,.82),(.07,.02,.07),parent=R,bev=.01) for x in(-1,1)]
#  name: (cut, top, bottom, trim, shoes, extras, covers the hair on top?)
OUTFITS={'king':('kurta','#8E2F8A','#FFF0D0','#FFD23B','#C98A1E',king,1),'queen':('lehenga','#E0407A','#C9205F','#FFD23B','#FFD23B',queen,1),'kurta':('kurta','#FFB52E','#FFFFFF','#E8573F','#8A4B2F',None,0),'sherwani':('kurta','#FFF3DC','#E0407A','#FFD23B','#C98A1E',groom,1),
 'lehenga':('lehenga','#35B48A','#FF7FA8','#FFD23B','#FFD23B',lambda p:beads(p['R']),0),'saree':('gown','#2F6FE0','#2F6FE0','#FFC21F','#C98A1E',lambda p:beads(p['R']),0),'school':('shorts','#FFFFFF','#26407F','#D8E6F8','#2A2A33',school_,0),'school frock':('frock','#26407F','#26407F','#FFFFFF','#2A2A33',school_,0),
 'doctor':('kurta','#FFFFFF','#5FA8D8','#E3EEF8','#FFFFFF',doc,0),'police':('pants','#C9A063','#A8804A','#C9A063','#4B2C1B',police_,1),'firefighter':('pants','#F0922E','#F0922E','#F0922E','#2A2A33',fire,1),'astronaut':('pants','#F4F7FC','#F4F7FC','#F4F7FC','#DCE3EE',astro,0),
 'chef':('pants','#FFFFFF','#5A6478','#FFFFFF','#2A2A33',chef,1),'farmer':('kurta','#8FC26A','#FFF6E6','#FFF6E6','#7A4A2A',farmer,1),'superhero':('pants','#5A3FC0','#5A3FC0','#5A3FC0','#FF8A2E',hero,0),'pilot':('pants','#F4F7FC','#26335F','#F4F7FC','#1F2433',pilot,1),
 'raincoat':('frock','#FFD23B','#FFD23B','#F0B81F','#2F6FE0',rain,1),'winter':('pants','#E8573F','#4A5F9A','#E8573F','#7A4A2A',winter,1),'pyjamas':('pants','#8FC0FA','#8FC0FA','#FFFFFF','#FF9FC0',night_,1),'cricketer':('pants','#2F8FE0','#2F8FE0','#2F8FE0','#FFFFFF',cricket,1),
 'santa':('pants','#E0302F','#E0302F','#E0302F','#2A2A33',santa,1),'fairy':('frock','#C9A6F2','#C9A6F2','#FFF0FA','#FFD23B',fairy,0),'magician':('pants','#3A2F5A','#2A2340','#3A2F5A','#1F1A30',magician,1),'dancer':('lehenga','#E8402F','#2F9E6A','#FFD23B','#FFD23B',dancer,0),
 'sailor':('shorts','#FFFFFF','#2F5FC4','#2F5FC4','#FFFFFF',sailor,1),'lion suit':('pants','#F6B13C','#F6B13C','#F6B13C','#C46A1E',lionsuit,1),'artist':('pants','#4FB3A8','#4A5F9A','#4FB3A8','#8A5230',artist,1)}
LONG_=('king','sherwani','kurta','doctor','police','firefighter','astronaut','chef','superhero','pilot','raincoat','winter','pyjamas','santa','magician','lion suit')
def dress(name,outfit,**new):
    assert name in KIDS,'outfits are for people; animals can wear() hats, capes and scarves'
    cut_,top,bot,tr,sh,fx,cover=OUTFITS[outfit]; k=dict(top=top,bottom=bot,trim=tr,shoes=sh,outfit=cut_); st=KIDS[name][2]
    if cover: k['style']='flat' if st in('short','curly','bald') else 'long'
    k.update(new); LONG[0]=outfit in LONG_
    try: p=friend(name,**k)
    finally: LONG[0]=False
    fx and fx(p); return p
