"""Ready-made movements and faces for every friend with legs.
  act(p,'walk',t,loc,rz)            pose friend p for second t of the action; anything setk takes can be added (op=, face=, bl=, s=)
  loc,rz,on=go(a,b,t,t0,t1)         where a walk from a to b has got to, which way to face, and whether it is still walking
  setk(...,face='sleepy')           faces: happy sad angry surprised laugh cry sleepy think wink scared love proud
"""
from stage import *
import cast
# ---------- legs
def hips(p):
    """give the legs a joint each (once); returns [(side, pivot)] and the leg length"""
    R=p['R']; n=len(R.children)
    if p.get('legn')==n: return p['hips'],p['legL']
    cast.C.view_layer.update(); L={}
    for o in list(R.children):
        if o.type not in('MESH','CURVE') or o.name.startswith('hip'): continue
        B=[o.matrix_local@Vector(c) for c in o.bound_box]; lo=[min(b[i] for b in B) for i in range(3)]; hi=[max(b[i] for b in B) for i in range(3)]; cx,cy=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2
        if hi[2]<=.93 and .08<abs(cx)<.4 and -.26<cy<.2 and hi[0]-lo[0]<.5 and lo[2]<.5: L.setdefault(1 if cx>0 else -1,[]).append((o,hi[2]))
    old=dict(p.get('hips',[])); z=p.get('legL') or max([h for v in L.values() for _,h in v]+[.0])*.92; out=[]
    for sx in(-1,1):
        if sx not in L and sx not in old: continue
        q=old.get(sx) or empty('hip',(sx*.17,0,z),R); r=q.rotation_euler.copy()
        for o,_ in L.get(sx,[]): o.parent=q; o.location=o.location-Vector((sx*.17,0,z))
        out.append((sx,q))
    p['hips']=out; p['legL']=z; p['legn']=len(R.children); return out,z
def step(p,l=0,r=0,spread=0):
    for sx,q in hips(p)[0]: q.rotation_euler=(l if sx<0 else r,-sx*spread,0)
def go(a,b,t,t0,t1,turn=1.15):
    k=min(1,max(0,(t-t0)/(t1-t0))); k=k*k*(3-2*k)*.35+k*.65; on_=t0<t<t1; d=(b[0]-a[0],b[1]-a[1]); th=math.atan2(d[0],-d[1]); th=max(-turn,min(turn,th)) if abs(d[0])>=abs(d[1]) else th
    e=min(1,max(0,(t-t1)/.3)) if t>t1 else 0; return tuple(x+(y-x)*k for x,y in zip(a,b)),th*(1-e),on_
A_=(-.55,-.15,.95); B_=(.55,-.15,.95)
def pose(what,t):
    """what each action does at second t: arms, legs, body"""
    w=TAU*t; d={}; sn=math.sin; ab=abs
    if what=='stand': d=dict(sq=.008*sn(w*.5),armL=(-.55,-.15,.95+.01*sn(w*.5)),armR=(.55,-.15,.95+.01*sn(w*.5)))
    elif what in('walk','tiptoe','march'):
        f,a={'walk':(1.5,.55),'tiptoe':(1.1,.35),'march':(1.5,.8)}[what]; q=sn(w*f); d=dict(l=a*q,r=-a*q,armL=(-.48,-.05+.42*q,.98+.1*ab(q)),armR=(.48,-.05-.42*q,.98+.1*ab(q)),tilt=.035*sn(w*f+1.57),up=.03*ab(sn(w*f+1.57)),head=(0,.04*sn(w*f),0))
        if what=='tiptoe': d.update(armL=(-.3,-.5,1.25+.05*q),armR=(.3,-.5,1.25-.05*q),bend=.18)
    elif what=='run': q=sn(w*2.4); d=dict(l=.95*q,r=-.95*q,armL=(-.42,-.05+.55*q,1.1+.12*q),armR=(.42,-.05-.55*q,1.1-.12*q),bend=.2,up=.14*ab(sn(w*2.4+1.57)),head=(-.12,0,0))
    elif what=='jump': k=(t*1.1)%1; h=4*k*(1-k) if k<.75 else 0; h=max(0,1-((k-.4)/.32)**2); q=.1*max(0,1-ab(k-.92)/.1)+.08*max(0,1-ab(k-.03)/.08); d=dict(up=.6*h,sq=.06*h-q,l=.35*h,r=-.35*h,armL=(-.6,-.12,.95+.75*h),armR=(.6,-.12,.95+.75*h),spread=.2*h)
    elif what=='dance': q=sn(w*1.0); r_=sn(w*2); d=dict(tilt=.13*q,up=.07*ab(r_),armL=(-.62,-.2,1.3+.4*q),armR=(.62,-.2,1.3-.4*q),l=-.3*max(0,q),r=-.3*max(0,-q),spread=.12,head=(0,-.16*q,.15*q),turn=.25*q)
    elif what=='clap': k=ab(sn(w*1.6)); d=dict(armL=(-.05-.3*k,-.55,1.25),armR=(.05+.3*k,-.55,1.25),up=.02*k)
    elif what=='cheer': d=dict(armL=(-.52,-.12,1.75+.08*sn(w*2.5)),armR=(.52,-.12,1.75-.08*sn(w*2.5)),up=.12*ab(sn(w*1.6)),head=(-.1,.05*sn(w*1.6),0))
    elif what=='wave': d=dict(armR=(.8+.12*sn(w*2),-.25,1.7),tilt=-.03,head=(0,.06,0))
    elif what=='namaste': k=min(1,t/.5); b=.22*max(0,sn(min(math.pi,max(0,t-.6)*2.2))); d=dict(armL=(-.045,-.45,1.2*k+.95*(1-k)),armR=(.045,-.45,1.2*k+.95*(1-k)),bend=b,head=(b*.6,0,0))
    elif what=='point': d=dict(armR=(.85,-.45,1.35+.03*sn(w)),head=(0,0,.3))
    elif what=='think': d=dict(armR=(.2,-.62,1.52),armL=(-.12,-.45,1.05),head=(-.08,.1+.03*sn(w*.5),.12))
    elif what=='eat': k=.5+.5*sn(w*.9); d=dict(armR=(.36-.24*k,-.55-.1*k,1.1+.46*k),armL=(-.25,-.48,1.05),chew=k)
    elif what=='drink': k=min(1,t/.6); d=dict(armR=(.3-.2*k,-.58-.08*k,1.1+.48*k),armL=(-.3+.2*k,-.58-.08*k,1.1+.48*k),head=(-.22*k,0,0))
    elif what=='brush': q=sn(w*2.6); d=dict(armR=(.24+.09*q,-.66,1.56),armL=(-.5,-.15,1.0),head=(0,.03*q,-.05*q))
    elif what=='hold': d=dict(armL=(-.17,-.52,1.0+.015*sn(w*.5)),armR=(.17,-.52,1.0+.015*sn(w*.5)))
    elif what=='give': k=min(1,max(0,t)/.6); k=k*k*(3-2*k); d=dict(armL=(-.17,-.5-.18*k,1.0+.12*k),armR=(.17,-.5-.18*k,1.0+.12*k),bend=.08*k)
    elif what=='pick': k=min(1,t/.6)*(1-min(1,max(0,t-.9)/.6)); k=k*k*(3-2*k); d=dict(bend=.75*k,armL=(-.17,-.5,1.0-.5*k),armR=(.17,-.5,1.0-.5*k),head=(-.2*k,0,0))
    elif what=='sit': d=dict(l=-1.42,r=-1.42,spread=.16,down=1,armL=(-.42,-.4,.85),armR=(.42,-.4,.85),sq=.008*sn(w*.5))
    elif what=='sleep': d=dict(tilt=-1.5,lie=1,armL=(-.12,-.45,1.3),armR=(.2,-.45,1.25),l=-.25,r=-.1,sq=.018*sn(w*.35),bl=0)
    elif what=='nod': d=dict(head=(.2*sn(w*1.5),0,0))
    elif what=='shake': d=dict(head=(0,0,.32*sn(w*1.7)),armL=(-.5,-.3,1.05),armR=(.5,-.3,1.05))
    elif what=='laugh': q=ab(sn(w*2.6)); d=dict(armL=(-.18,-.45,.98),armR=(.18,-.45,.98),head=(-.16+.05*q,0,0),up=.03*q,sq=-.02*q)
    elif what=='cry': q=sn(w*2.2); d=dict(armL=(-.3,-.64,1.72+.03*q),armR=(.3,-.64,1.72-.03*q),head=(.18,.02*q,0),up=.01*ab(q))
    elif what=='shiver': q=sn(w*9); d=dict(armL=(-.12,-.42,1.12),armR=(.12,-.42,1.02),tilt=.02*q,head=(.06,.02*q,0))
    elif what=='yawn': k=min(1,t/.7)*(1-min(1,max(0,t-1.6)/.6)); d=dict(armL=(-.6,-.1,1.0+.7*k),armR=(.35-.2*k,-.6,1.05+.5*k),head=(-.22*k,0,0),mouth=k)
    elif what=='spin': d=dict(turn=w*.8,armL=(-.72,-.05,1.2),armR=(.72,-.05,1.2),up=.03*ab(sn(w*1.6)))
    elif what=='fly': q=sn(w*2.2); d=dict(armL=(-.72,.0,1.15+.42*q),armR=(.72,.0,1.15+.42*q),up=.7+.1*sn(w*2.2-1),bend=.3,l=.3,r=.4,head=(-.25,0,0))
    elif what=='swim': q=w*1.1; d=dict(bend=1.05,up=.45+.04*sn(q),armL=(-.4+.1*sn(q),-.2-.3*math.cos(q),1.45+.35*sn(q)),armR=(.4-.1*sn(q),-.2+.3*math.cos(q),1.45-.35*sn(q)),l=.35*sn(w*3),r=-.35*sn(w*3),head=(-.75,0,0))
    elif what=='wash': q=sn(w*2); d=dict(armL=(-.06+.05*q,-.55,1.05+.03*q),armR=(.06+.05*q,-.55,1.05-.03*q),bend=.1,head=(.15,0,0))
    elif what=='write': q=w*1.8; d=dict(armR=(.12+.06*sn(q),-.58,1.0+.03*math.cos(q*1.7)),armL=(-.25,-.5,.98),head=(.22,0,.05))
    else: raise ValueError('no action '+what)
    return d
ACTIONS='stand walk run tiptoe march jump dance clap cheer wave namaste point think eat drink brush hold give pick sit sleep nod shake laugh cry shiver yawn spin fly swim wash write'.split()
AUTO=dict(laugh='laugh',cry='cry',sleep='sleep',think='think',yawn='sleepy',cheer='happy',shiver='scared')
def act(p,what,t,loc=(0,0,0),rz=0,**kw):
    """pose p doing `what`; kw overrides anything (armL, head, op, face, bl, s...)"""
    d=pose(what,t); s=kw.get('s',SIZE.get(p.get('name'),1)); kw['s']=s; l,r=d.pop('l',0),d.pop('r',0); sp=d.pop('spread',0); H_,L=hips(p); dz=d.pop('up',0)*s
    if d.pop('down',0): dz-=(L-.13)*s
    if d.pop('lie',0): dz+=.56*s
    elif what in('walk','run','tiptoe','march'): dz-=L*s*(1-math.cos(max(abs(l),abs(r))))*.8
    if 'chew' in d: k=d.pop('chew'); kw.setdefault('op',.35 if k<.25 else 0)
    if 'mouth' in d: kw['op']=max(kw.get('op',0),d.pop('mouth')*.95)
    rz+=d.pop('turn',0); kw.setdefault('face',AUTO.get(what)); kw.setdefault('ft',t)
    if what=='laugh': kw['op']=max(kw.get('op',0),.55+.35*abs(math.sin(TAU*t*2.6)))
    if what=='sleep': kw['bl']=0
    for k,v in d.items(): kw.setdefault(k,v)
    step(p,l,r,sp); setk(p,(loc[0],loc[1],loc[2]+dz),rz=rz,**kw)
# ---------- faces
FACES='happy sad angry surprised laugh cry sleepy think wink scared love proud'.split()
def _parts(p):
    if 'faced' in p: return p['faced']
    F=[]; n=p.get('name'); sk=M(p.get('skin','#FFFFFF'),.6)
    for k,e in enumerate(p['eyes']):
        ch=[c for c in e.children if c.name!=e.get('arc')]; r=EYES[n][1] if n in EYES else max(c.scale.x for c in ch); big=max(ch,key=lambda c:c.scale.x*c.scale.z); wx,wz,wy=big.scale.x,big.scale.z,big.scale.y; sx=1 if e.location.x>=0 else -1; pu=[(c,c.location.copy()) for c in ch if c!=big]
        lids=empty('lid',(0,0,0),e); cover=ell(sk,(0,0,0),(wx*1.13,max(wy,r*.5)*1.25,wz*.75),parent=lids)
        up=tube(M('#2B1A16',.42,.25),[(r*x,-r*(.55-.3*x*x),r*(.42-.85*x*x)) for x in(-.95,-.6,-.2,.2,.6,.95)],[r*.05,r*.1,r*.12,r*.12,r*.1,r*.05],e); hrt=heart(None,(0,-r*.5,0),r*1.45,'#F0425F').parent; hrt.parent=e
        F.append(dict(e=e,sx=sx,r=r,wz=wz,all=ch,pu=pu,lid=lids,cover=cover,up=up,heart=hrt))
    p['tears']=[ell(M('#8FD8FF',.05,1),(0,0,-9),(.045,.035,.065),parent=p['H'],seg=16) for _ in range(4)]
    cast.C.view_layer.update(); p['brows']=[]
    for o in [c for c in p['H'].children if c.name.startswith('brow')]: B=[Vector(c) for c in o.bound_box]; c=sum(B,Vector())/8; q=empty('bp',c,p['H']); o.parent=q; o.location=-c; p['brows'].append((1 if c.x>0 else -1,q,c))
    p['faced']=F; return F
def look(p,kind,op=0,bl=1,t=0):
    """called by setk"""
    F=_parts(p); k=kind or 'plain'; shut=bl<.3 or k=='laugh'
    lid_,ang,big,px,pz=dict(sad=(.3,.32,1,0,-.1),angry=(.32,-.38,1,0,0),surprised=(0,0,1.17,0,.02),cry=(.35,.35,1,0,-.1),sleepy=(.62,0,1,0,-.2),think=(0,0,1,.3,.3),scared=(0,0,1.12,0,-.12),proud=(.38,0,1,0,-.05)).get(k,(0,0,1,0,0))
    if k=='sleepy': lid_=min(.95,.58+.3*max(0,math.sin(t*1.7)))
    for f in F:
        e=f['e']; closed=shut or(k=='wink' and f['sx']>0); r=f['r']
        for c in f['all']: c.hide_render=closed or k=='love'
        for c,l in f['pu']: c.location=l+Vector((px*r*.8,0,pz*r*.8))
        f['up'].hide_render=not((k=='laugh' and bl>=0) or(k=='wink' and f['sx']>0)); f['heart'].hide_render=k!='love' or bl<.3
        for c in f['heart'].children: c.hide_render=f['heart'].hide_render
        if e.get('arc'): bpy.data.objects[e['arc']].hide_render=not(bl<.3 and k!='laugh')
        f['cover'].hide_render=closed or lid_<=0 or k=='love'; f['lid'].rotation_euler=(0,f['sx']*ang,0); f['cover'].location=(0,-r*.03,f['wz']*(1.78-1.9*lid_*.95)); e.scale=(big,1,big)
    up_,an=dict(sad=(.02,.35),cry=(.03,.4),angry=(-.045,-.45),surprised=(.09,0),scared=(.07,.3),think=(.03,.15),laugh=(.05,0),sleepy=(-.01,.1),proud=(.04,0),love=(.05,0)).get(k,(0,0))
    for sx,q,c in p['brows']: q.location=c+Vector((0,-.01,up_+(.05 if k=='think' and sx>0 else 0))); q.rotation_euler=(0,sx*an,0)
    for i,o in enumerate(p['tears']):
        o.hide_render=k!='cry'; u=(t*.9+i*.5+.25*(i%2))%1; f=F[i%len(F)]; q=f['e'].location; o.location=(q.x+f['sx']*(.06+.05*u),q.y-.06+.10*u*u,q.z-f['wz']*.9-.33*u); o.scale=[v*(.6+.5*min(1,u*3)) for v in(.045,.035,.065)]
    ms=p.get('mspec')
    if ms:
        c,s,z,w=ms
        if k in('surprised','scared') and op<.12: clear(p['mouth']); q=on(c,s,c[0],z-.03,.012); ell(M('#6E1A24',.5),q,(w*(.36 if k=='surprised' else .5),.03,w*(.46 if k=='surprised' else .22)),parent=p['mouth'],seg=20)
        elif k in('sad','cry','angry'): p['mouthf'](max(op,.35 if k=='cry' else 0),-.8)
        elif k in('sleepy','think') and op<.12: clear(p['mouth']); tube(M('#8C2F2B',.5),[on(c,s,c[0]+w*x+(.05 if k=='think' else 0),z+(.012*x if k=='think' else 0),.006) for x in(-.55,-.2,.2,.55)],[.012,.02,.02,.012],p['mouth'])
        elif k in('laugh','love','proud','happy') and op<.12: p['mouthf'](.75 if k=='laugh' else .5 if k=='love' else 0,1)
def zzz(loc,t,c='#FFFFFF'):
    """call once: returns up(t) that floats three Z letters above loc"""
    Z=[letter('Z',(0,0,-9),.2+.08*i,c) for i in range(3)]
    def up(t):
        for i,q in enumerate(Z): u=(t*.4+i/3)%1; q.location=(loc[0]+.25*u+.1*math.sin(u*6+i),loc[1],loc[2]+.9*u); q.scale=(max(.001,(.16+.2*u)*min(1,(1-u)*5)),)*3
    up(t); return up
