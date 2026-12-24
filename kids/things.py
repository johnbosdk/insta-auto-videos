"""Things for any story. Each call returns an empty you can move, turn and scale: home((x,y,0),s=1). Fronts face -Y; vehicles are seen from the side and drive towards +X."""
from places import *
import cast
WH='#FFFFFF'
def G(n,loc,s=1,rz=0): e=empty(n,loc); e.scale=(s,)*3; e.rotation_euler=(0,0,rz); return e
def cyl(m,r,h,loc,par,rot=(0,0,0),r2=None,n=40):
    r2=r if r2 is None else r2; b=min(.03,h*.2,max(r,r2)*.3); o=lathe(m,[(0,0),(r-b,0),(r,b),(r2,h-b),(max(r2-b,.001),h),(0,h)],par,n); o.location=loc; o.rotation_euler=rot; return o
def poly(m,pts,d,par,loc=(0,0,0),rot=(0,0,0)):
    """flat shape from (x,z) points, d thick"""
    n=len(pts); me=bpy.data.meshes.new('p'); me.from_pydata([(x,-d/2,z) for x,z in pts]+[(x,d/2,z) for x,z in pts],[],[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]); o=bpy.data.objects.new('p',me); cast.C.collection.objects.link(o); me.materials.append(m); o.parent=par; o.location=loc; o.rotation_euler=rot; b=o.modifiers.new('b','BEVEL'); b.width=min(.03,d*.3); b.segments=2; return o
def pyramid(m,w,d,h,loc,par): o=lathe(m,[(0,h),(.06,h-.03),(1.414,.06),(1.36,-.08),(0,0)],par,4); o.modifiers.clear(); o.location=loc; o.rotation_euler=(0,0,math.pi/4); o.scale=(1,1,1); q=G('py',loc); q.parent=par; o.parent=q; o.location=(0,0,0); q.scale=(w,d,1); [setattr(p,'use_smooth',False) for p in o.data.polygons]; return o
def gable(m,w,d,h,loc,par): return poly(m,[(-w,0),(w,0),(0,h)],2*d,par,loc)
def win(p,x,y,z,w=.25,h=.3,c='#BDE8FF',fr=WH,lit=False): box(M(fr,.6),(x,y,z),(w+.05,.05,h+.05),parent=p,bev=.03); box(glow('#FFD873') if lit else M(c,.15,.7),(x,y-.03,z),(w,.04,h),parent=p,bev=.02); box(M(fr,.6),(x,y-.07,z),(.02,.02,h),parent=p,bev=.005); box(M(fr,.6),(x,y-.07,z),(w,.02,.02),parent=p,bev=.005)
def door(p,x,y,h=.6,c='#8A4B2F',w=.3): box(M(WH,.6),(x,y,h),(w+.06,.05,h+.06),parent=p,bev=.03); box(M(c,.6),(x,y-.03,h),(w,.05,h),parent=p,bev=.03); ell(M('#FFD23B',.3,.6),(x+w*.65,y-.1,h),.045,parent=p,seg=12)
def bush(p,x,y,z=0,s=.35,c='#4DB84A',fl=None):
    blob(M(c,.9),[((x+a*s,y,z+s*.5+b*s),s*.7) for a,b in((-.7,0),(.7,0),(0,.35),(0,-.1))],p,.05,3)
    if fl: [ell(M(fl,.6),(x+a*s,y-.62*s,z+s*.5+b*s),.05,parent=p,seg=12) for a,b in((-.8,.2),(-.2,.5),(.4,.2),(.9,.3),(.1,-.1))]
# ---------- buildings
def home(loc,s=1,wall='#FFD9A0',roof='#E8573F',dr='#3D8FE0',rz=0,lit=False):
    p=G('home',loc,s,rz); box(M(wall,.85),(0,0,1.0),(1.3,1,1.0),parent=p); gable(M(roof,.75),1.6,1.2,1.05,(0,0,1.95),p); gable(M(wall,.85),1.25,1.02,.82,(0,-.2,1.96),p); box(M('#B5654A',.9),(.8,.2,2.75),(.17,.17,.5),parent=p); door(p,0,-1.0,.55,dr); [win(p,x,-1.0,1.15,lit=lit) for x in(-.8,.8)]; cyl(M(WH,.6),.22,.08,(0,-1.2,2.35),p,(math.pi/2,0,0)); cyl(M('#BDE8FF',.15,.6),.17,.1,(0,-1.2,2.35),p,(math.pi/2,0,0)); box(M('#C9C2B8',.9),(0,-1.2,.05),(.45,.25,.06),parent=p); [bush(p,x,-1.15,0,.28,fl=f) for x,f in((-.85,'#FF7FA8'),(.85,'#FFD23B'))]; return p
def hut(loc,s=1,wall='#D98F5C',roof='#E3B95A',rz=0):
    p=G('hut',loc,s,rz); cyl(M(wall,.95),1.1,1.35,(0,0,0),p); [tube(M(WH,.8),[(1.12*math.cos(a),1.12*math.sin(a),z+.07*(i%2)) for i,a in enumerate([k/28*TP for k in range(29)])],[.025]*29,p) for z in(.28,1.08)]
    [lathe(M(c,1),[(0,1.25-k*.38),(.12,1.2-k*.38),(.75+k*.42,.42-k*.36),(.7+k*.42,.34-k*.36),(0,.5-k*.36)],p,24).__setattr__('location',(0,0,1.75)) for k,c in enumerate((roof,'#D4A846','#C2963A'))]; door(p,0,-1.1,.48,'#7A4A2A',.28); win(p,.68,-.9,.75,.15,.17); return p
def tower(loc,s=1,floors=5,wall='#FF9F8A',trim=WH,cols=3,rz=0,lit=False):
    p=G('tower',loc,s,rz); w=.42*cols; h=floors*.42+.3; box(M(wall,.85),(0,0,h),(w,.8,h),parent=p); box(M(trim,.7),(0,0,2*h+.05),(w+.09,.88,.09),parent=p); door(p,0,-.8,.35,'#5A6A8A',.24)
    for f in range(1,floors):
        for c in range(cols): x=(c-(cols-1)/2)*.82; win(p,x,-.8,.65+f*.84,.2,.23,lit=lit and (f*3+c)%4!=0)
        box(M(trim,.7),(0,-.82,.25+f*.84),(w+.02,.05,.03),parent=p,bev=.01)
    cyl(M('#7FA8D8',.6),.24,.4,(w*.45,0,2*h+.1),p); return p
def shop(loc,s=1,kind='fruit',wall=None,rz=0):
    wl,a1,sg={'fruit':('#FFE3A8','#35B44A','#E8402F'),'toys':('#C9B8F5','#E0407A','#FFD23B'),'sweets':('#FFC9D9','#F0592B','#FFFFFF'),'books':('#BFE3F5','#2F6FE0','#FFC21F'),'flowers':('#D5F0C8','#FF7FA8','#FFFFFF'),'icecream':('#FFF0D6','#4FC7B5','#FF9FC0')}[kind]; p=G('shop',loc,s,rz)
    box(M(wall or wl,.85),(0,.2,1.25),(1.35,.85,1.25),parent=p); box(M('#4A3040',.9),(0,-.66,1.1),(1.1,.03,.55),parent=p,bev=.02)
    for i in range(8): x=-1.3+i*.371+.0; c=a1 if i%2 else WH; box(M(c,.8),(x+.0,-1.0,1.78),(.186,.42,.04),(.42,0,0),parent=p,bev=.01); cyl(M(c,.8),.186,.06,(x,-1.4,1.57),p,(math.pi/2,0,0))
    box(M('#B9803F',.7),(0,-.95,.4),(1.2,.3,.4),parent=p); box(M('#D9A25C',.6),(0,-.95,.82),(1.27,.37,.05),parent=p); box(M(a1,.6),(0,-.72,2.3),(1.0,.08,.27),parent=p,bev=.1); r=random.Random(5)
    xs=[-.95+i*.38 for i in range(6)]
    if kind=='fruit': [[ell(M(c,.35,.4),(x+dx,-1.0+dy,.95+dz),.11,parent=p,seg=18) for dx,dy,dz in((-.1,-.1,0),(.1,-.1,0),(0,.08,.0),(0,-.03,.14))] for x,c in zip((-.85,-.28,.28,.85),('#E8302F','#FF9A2E','#8CC63F','#FFC21F'))]; apple((0,-.84,2.24),.55,p)
    if kind=='toys': ball((-.85,-1.0,1.08),.75,p); [box(M(c,.5,.2),(-.2+dx,-1.0,.97+dz),(.1,.1,.1),(0,0,dx),parent=p,bev=.03) for dx,dz,c in((-.12,0,'#F0432F'),(.12,0,'#2F8FE0'),(0,.21,'#FFC21F'))]; q=car((.65,-1.0,.87),.24); q.parent=p; star(0,-.84,2.3,.18).parent=p
    if kind=='sweets': [[ell(M(c,.5),(x+dx,-1.0+dy,.93+dz),.085,parent=p,seg=16) for dx,dy,dz in((-.09,-.09,0),(.09,-.09,0),(-.09,.09,0),(.09,.09,0),(0,0,.13))] for x,c in zip((-.85,-.28,.28,.85),('#FFB52E','#F7E6D0','#E8702F','#FFC94A'))]; cake((0,-.86,2.12),.3,p)
    if kind=='books': [box(M(c,.7),(x,-1.0,.98),(.045,.14,.17+.03*(i%3)),parent=p,bev=.015) for i,(x,c) in enumerate([(-1.0+k*.115,['#E8402F','#2F8FE0','#35B44A','#FFC21F','#8E5BD6'][k%5]) for k in range(18)])]; book((0,-.84,2.18),.55,p)
    if kind=='flowers': [flower((x,-1.0,.86),.5,c,p,pot=True) for x,c in zip((-.9,-.45,0,.45,.9),('#FF5F8A','#FFC21F','#B98CF0','#FF9A3D','#FFFFFF'))]; flower((0,-.84,2.02),.5,'#FFD23B',p)
    if kind=='icecream': [icecream((x,-1.0,.86),.45,c,p) for x,c in zip((-.85,-.3,.3,.85),('#FF9FC0','#FFF0C9','#8A5A3C','#9FE3C8'))]; icecream((0,-.86,2.05),.5,'#FF9FC0',p)
    return p
def school(loc,s=1,rz=0):
    p=G('school',loc,s,rz); w=M('#FFE08A',.85); box(w,(0,0,1.0),(2.6,.9,1.0),parent=p); box(w,(0,-.15,1.35),(.75,.95,1.35),parent=p); gable(M('#D9503F',.8),.95,1.05,.6,(0,-.15,2.68),p); [box(M('#D9503F',.8),(x,0,2.05),(1.0,1.0,.09),parent=p) for x in(-1.75,1.75)]; door(p,0,-1.1,.6,'#3D8FE0',.36); [win(p,x,-.9,z,.24,.24) for x in(-2.2,-1.5,1.5,2.2) for z in(.6,1.45)]; cyl(M(WH,.6),.26,.08,(0,-1.08,2.05),p,(math.pi/2,0,0)); tube(M('#2A2A33'),[(0,-1.18,2.2),(0,-1.18,2.05),(.12,-1.18,2.0)],[.018]*3,p); tube(M('#C7CED8',.3,.6),[(0,0,3.2),(0,0,4.1)],[.03,.03],p); poly(M('#FF7FA8',.7),[(0,0),(.7,-.2),(0,-.4)],.04,p,(.03,0,4.08)); return p
def clinic(loc,s=1,rz=0):
    p=G('clinic',loc,s,rz); box(M('#F4FAFF',.8),(0,0,1.3),(1.7,.9,1.3),parent=p); box(M('#5FC4D8',.7),(0,0,2.65),(1.8,1.0,.09),parent=p); box(M('#5FC4D8',.7),(0,-1.0,1.15),(.7,.35,.06),parent=p); door(p,0,-.9,.5,'#7FD0E0',.4); [win(p,x,-.9,z,.25,.25) for x in(-1.15,1.15) for z in(.75,1.8)]; heart(p,(0,-.95,1.95),.42); return p
def heart(p,loc,s,c='#FF5F7E'): q=G('h',loc,s); q.parent=p; return blob(M(c,.45,.3),[((-.32,0,.2),(.42,.2,.4)),((.32,0,.2),(.42,.2,.4)),((-.2,0,-.12),(.36,.2,.34)),((.2,0,-.12),(.36,.2,.34)),((0,0,-.42),(.24,.18,.26))],q,.05,6)
def castle(loc,s=1,wall='#E9D8F7',roof='#8E5BD6',rz=0):
    p=G('castle',loc,s,rz); w=M(wall,.85); box(w,(0,0,1.0),(1.5,.7,1.0),parent=p); [box(w,(x,-.5,2.1),(.13,.13,.14),parent=p,bev=.03) for x in(-1.0,-.6,-.2,.2,.6,1.0)]
    for x,y,h,r in((-1.6,-.2,2.6,.5),(1.6,-.2,2.6,.5),(0,.5,3.6,.6)): cyl(w,r,h,(x,y,0),p); lathe(M(roof,.7),[(0,1.3),(.05,1.25),(r+.2,.05),(r+.12,-.05),(0,0)],p,32).location=(x,y,h); tube(M('#FFD23B',.4,.5),[(x,y,h+1.25),(x,y,h+1.7)],[.025]*2,p); poly(M('#FF7FA8',.7),[(0,0),(.45,-.13),(0,-.26)],.03,p,(x+.02,y,h+1.68)); box(M('#6A5A9A',.8),(x,y-r,h*.75),(.12,.05,.2),parent=p,bev=.04)
    cyl(M('#8A5230',.8),.42,.1,(0,-.66,.75),p,(math.pi/2,0,0)); box(M('#8A5230',.8),(0,-.71,.38),(.42,.05,.38),parent=p,bev=.01); return p
def lighthouse(loc,s=1,rz=0):
    p=G('lighthouse',loc,s,rz)
    for i in range(5): r=.72-i*.08; cyl(M('#E8402F' if i%2==0 else WH,.7),r,.72,(0,0,i*.7),p,r2=r-.08)
    cyl(M('#4A5270',.6),.5,.1,(0,0,3.5),p); cyl(glow('#FFE98A'),.26,.45,(0,0,3.6),p); lathe(M('#E8402F',.6),[(0,.5),(.05,.48),(.42,.03),(.36,-.04),(0,0)],p).location=(0,0,4.05); door(p,0,-.68,.35,'#3D8FE0',.2); return p
def windmill(loc,s=1,rz=0,turn=.4):
    p=G('windmill',loc,s,rz); cyl(M('#FFF3E0',.85),.85,2.6,(0,0,0),p,r2=.55); lathe(M('#D9503F',.75),[(0,.8),(.05,.77),(.72,.05),(.65,-.05),(0,0)],p).location=(0,0,2.6); door(p,0,-.84,.42,'#8A5230',.24); win(p,0,-.68,1.7,.16,.18); f=G('sails',(0,-.85,2.5),1); f.parent=p; f.rotation_euler=(0,turn,0); ell(M('#8A5230',.6),(0,0,0),.12,parent=f)
    for k in range(4): q=G('b',(0,0,0)); q.parent=f; q.rotation_euler=(0,k*math.pi/2,0); tube(M('#8A5230',.7),[(0,-.02,0),(0,-.02,1.6)],[.04]*2,q); box(M('#FFE08A',.8),(.2,-.03,1.0),(.17,.02,.55),parent=q,bev=.01)
    return p
def well(loc,s=1,rz=0): p=G('well',loc,s,rz); lathe(M('#B9A89A',.95),[(.5,.0),(.62,0),(.62,.62),(.68,.66),(.5,.68),(.46,.6)],p); cyl(M('#2FA5D8',.1,.6),.48,.03,(0,0,.5),p); [tube(M('#8A5230',.8),[(x,0,.6),(x,0,1.6)],[.05]*2,p) for x in(-.55,.55)]; gable(M('#D9503F',.8),.85,.6,.5,(0,0,1.55),p); tube(M('#8A5230',.8),[(-.55,0,1.35),(.55,0,1.35)],[.04]*2,p); tube(M('#D9B98A'),[(0,0,1.35),(0,0,1.0)],[.015]*2,p); bucket((0,0,.78),.4,'#8A5230',p); return p
def bridge(loc,s=1,c='#B9743F',rz=0):
    p=G('bridge',loc,s,rz); f=lambda x:.75*(1-(x/2.2)**2)
    for i in range(15): x=-2.1+i*.3; box(M(c if i%2 else '#C9844C',.8),(x,0,f(x)),(.14,.7,.05),(0,.68*x/2.2*.75,0),parent=p,bev=.02)
    for y in(-.68,.68): tube(M('#8A5230',.8),[(x,y,f(x)+.55) for x in(-2.1,-1.4,-.7,0,.7,1.4,2.1)],[.05]*7,p); [tube(M('#8A5230',.8),[(x,y,f(x)-.05),(x,y,f(x)+.55)],[.045]*2,p) for x in(-2.1,-1.05,0,1.05,2.1)]
    return p
# ---------- on the water
def hull(p,L,B,H_,c,rim=WH,sheer=.25,inside=None):
    V=[];Fc=[];n=28;m=12
    for i in range(n+1):
        u=-1+2*i/n; w=B*max(0,1-abs(u)**(2.6 if u>0 else 4.5))**.75+.001; top=H_+sheer*u*u*H_
        for j in range(m+1): a=math.pi*j/m; V.append((u*L,-w*math.cos(a),top-(top)*(math.sin(a)**.75)))
    for i in range(n):
        for j in range(m): a=i*(m+1)+j; Fc.append((a,a+1,a+m+2,a+m+1))
    me=bpy.data.meshes.new('hull'); me.from_pydata(V,[],Fc); o=bpy.data.objects.new('hull',me); cast.C.collection.objects.link(o); fin(o,M(c,.55,.2),p); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.05; q.offset=0
    for sd in(0,m): tube(M(rim,.5),[V[i*(m+1)+sd] for i in range(0,n+1,2)],[.045]*(n//2+1),p)
    d=[V[i*(m+1)] for i in range(n+1)]; e=[V[i*(m+1)+m] for i in range(n+1)]; k=n+1; me=bpy.data.meshes.new('deck'); me.from_pydata([(x*.98,y*.96,z-.13) for x,y,z in d+e],[],[(i,i+1,i+1+k,i+k) for i in range(n)]); o=bpy.data.objects.new('deck',me); cast.C.collection.objects.link(o); fin(o,M(inside or '#C98F57',.8),p); return p
def boat(loc,s=1,c='#E8573F',rz=0):
    """rowing boat; friends can sit in it: put them at z about .1 with s .6"""
    p=G('boat',loc,s,rz); hull(p,1.5,.55,.55,c); [box(M('#E0AE72',.8),(x,0,.48),(.12,.48,.03),parent=p,bev=.02) for x in(-.6,.35)]; [tube(M('#B9803F',.7),[(0,y*.55,.62),(-.35,y*1.2,.25)],[.03,.03],p) for y in(-1,1)]; [ell(M('#B9803F',.7),(-.45,y*1.35,.14),(.14,.05,.17),parent=p,seg=16) for y in(-1,1)]; return p
def sailboat(loc,s=1,c='#2F8FE0',sail='#FFFFFF',sail2='#FF9A3D',rz=0): p=G('sailboat',loc,s,rz); hull(p,1.4,.5,.5,c); tube(M('#8A5230',.7),[(0,0,.3),(0,0,3.0)],[.05,.04],p); poly(M(sail,.9),[(.08,0),(1.15,0),(.08,2.2)],.04,p,(0,0,.75)); poly(M(sail2,.9),[(-.08,0),(-.95,0),(-.08,1.8)],.04,p,(0,0,.75)); poly(M('#E8402F',.7),[(0,0),(-.4,-.12),(0,-.24)],.03,p,(0,0,3.05)); return p
def ship(loc,s=1,c='#2C3E78',rz=0):
    p=G('ship',loc,s,rz); hull(p,3.2,.85,1.1,c,WH,.3,'#D9A870'); ell(M('#E8402F',.6),(0,0,.16),(2.5,.5,.2),parent=p)
    for k,(w,z) in enumerate(((1.9,1.35),(1.45,1.85),(.8,2.3))): box(M(WH,.6),(-.2,0,z),(w,.55-.06*k,.25),parent=p); [cyl(M('#7FD0F0',.15,.7),.1,.05,(x,-.55+.06*k,z),p,(math.pi/2,0,0)) for x in [-.2-w+.28+i*.38 for i in range(int((2*w-.3)/.38))]]
    for x in(-.75,.1): cyl(M('#E8402F',.6),.2,.75,(x,0,2.5),p); cyl(M('#2A2A33',.6),.21,.16,(x,0,3.2),p)
    [cyl(M('#FFD23B',.3,.5),.12,.04,(x,-.8+.045*abs(x),.72),p,(math.pi/2,0,0)) for x in(-2,-1.35,-.7,0,.7,1.35,2)]; return p
def pirate(loc,s=1,rz=0):
    """wooden sailing ship with a smiling-sun sail"""
    p=G('galleon',loc,s,rz); hull(p,2.2,.75,.95,'#9A5A34','#FFD23B',.55); box(M('#B5703F',.8),(-1.45,0,1.3),(.55,.55,.35),parent=p); [win(p,x,-.56,1.32,.1,.12,'#FFE08A','#6B3A22') for x in(-1.7,-1.25)]
    for x,h in((-.55,3.4),(.75,3.0)): tube(M('#7A4A2A',.8),[(x,0,.6),(x,0,h+.4)],[.07,.05],p); blob(M('#FFF6E0',.95),[((x+.0+.12*a,-.1,h*.6+b),(.62,.12,.6)) for a,b in((-1,.1),(1,.1),(-1,-.25),(1,-.25))],p,.05,5); poly(M('#E8402F',.7),[(0,0),(-.45,-.13),(0,-.26)],.03,p,(x,0,h+.42))
    ell(M('#FFB52E',.7),(-.55,-.24,2.0),(.26,.04,.26),parent=p); [ell(M('#FFB52E',.7),(-.55+.36*math.cos(a),-.23,2.0+.36*math.sin(a)),.055,parent=p,seg=10) for a in [i/10*TP for i in range(10)]]; return p
def submarine(loc,s=1,c='#FFC21F',rz=0): p=G('sub',loc,s,rz); ell(M(c,.35,.5),(0,0,.8),(1.5,.7,.7),parent=p); box(M(c,.35,.5),(.05,0,1.55),(.45,.3,.3),parent=p,bev=.14); tube(M('#E8402F',.5),[(.1,0,1.8),(.1,0,2.25),(.4,0,2.27)],[.06]*3,p); [(cyl(M('#E8402F',.5),.24,.08,(x,-.6,.88),p,(math.pi/2,0,0)),cyl(M('#A8EBFF',.1,.9),.17,.1,(x,-.62,.88),p,(math.pi/2,0,0))) for x in(-.55,.1,.75)]; [ell(M('#E8402F',.5),(-1.6,0,.8+a),(.08,.09,.28),parent=p,seg=16) for a in(-.26,.26)]; return p
# ---------- on the road, rails and in the air
def wheel(p,x,y,r=.27,c='#FFD23B'): cyl(M('#2A2A33',.8),r,.2,(x,y+.1,r),p,(math.pi/2,0,0)); cyl(M(c,.4,.4),r*.55,.23,(x,y+.1,r),p,(math.pi/2,0,0))
def car(loc,s=1,c='#F0432F',rz=0): p=G('car',loc,s,rz); m=M(c,.3,.6); box(m,(0,0,.55),(1.25,.6,.3),parent=p,bev=.2); box(m,(-.1,0,1.0),(.75,.52,.32),parent=p,bev=.2); [box(M('#BDE8FF',.1,.8),(x,-.5,1.02),(.29,.04,.2),parent=p,bev=.03) for x in(-.44,.23)]; box(M('#BDE8FF',.1,.8),(.62,0,1.0),(.05,.42,.2),(0,-.25,0),parent=p,bev=.02); [wheel(p,x,y) for x in(-.75,.75) for y in(-.56,.56)]; [ell(glow('#FFF3B0'),(1.22,y,.6),.1,parent=p,seg=16) for y in(-.35,.35)]; return p
def bus(loc,s=1,c='#FFB52E',rz=0): p=G('bus',loc,s,rz); box(M(c,.35,.5),(0,0,1.1),(2.0,.7,.8),parent=p,bev=.18); box(M(WH,.4),(0,-.0,.75),(2.02,.71,.05),parent=p,bev=.02); [box(M('#BDE8FF',.1,.8),(x,-.69,1.35),(.24,.04,.26),parent=p,bev=.04) for x in(-1.55,-.95,-.35,.25,.85)]; box(M('#3A4A6A',.4),(1.5,-.69,.95),(.23,.04,.6),parent=p,bev=.03); [wheel(p,x,y,.32,WH) for x in(-1.25,1.15) for y in(-.66,.66)]; [ell(glow('#FFF3B0'),(1.98,y,.65),.1,parent=p,seg=16) for y in(-.45,.45)]; return p
def auto(loc,s=1,rz=0): p=G('auto',loc,s,rz); g=M('#2F9E4F',.4,.4); y=M('#FFD23B',.6); box(g,(-.15,0,.6),(.85,.55,.28),parent=p,bev=.15); ell(g,(.72,0,.62),(.38,.4,.34),parent=p); box(y,(-.2,0,1.62),(.85,.58,.12),parent=p,bev=.11); [tube(M('#2A2A33',.6),[(x,q,.75),(x+k,q,1.6)],[.035]*2,p) for x,k in((-.95,0),(.55,-.1),(-.15,0)) for q in(-.5,.5)]; box(y,(-.93,0,1.15),(.05,.52,.45),parent=p,bev=.03); box(M('#7A4A2A',.7),(-.6,0,.98),(.25,.45,.1),parent=p); [wheel(p,x,q,.23,WH) for x,q in((-.65,-.5),(-.65,.5),(.85,0))]; ell(glow('#FFF3B0'),(1.08,0,.7),.1,parent=p,seg=16); return p
def train(loc,s=1,c='#E8402F',coaches=('#2F8FE0','#FFC21F'),rz=0):
    p=G('train',loc,s,rz); cyl(M(c,.35,.5),.5,1.5,(-.35,0,.95),p,(0,math.pi/2,0)); box(M('#2C3E78',.5),(-.75,0,1.2),(.5,.6,.85),parent=p); box(M(c,.5),(-.75,0,2.1),(.62,.7,.08),parent=p); win(p,-.75,-.6,1.5,.25,.22); cyl(M('#2A2A33',.6),.13,.55,(.8,0,1.35),p,r2=.2); ell(M('#FFD23B',.3,.6),(.25,0,1.5),.17,parent=p); box(M('#2A2A33',.7),(.2,0,.42),(1.4,.45,.12),parent=p); [wheel(p,x,y,.27,'#FFD23B') for x in(-.8,-.05,.6,1.2) for y in(-.45,.45)]; ell(glow('#FFF3B0'),(1.2,0,1.05),.14,parent=p,seg=16)
    for k,q in enumerate(coaches): x=-2.75-k*2.55; box(M(q,.45,.3),(x,0,1.15),(1.1,.6,.7),parent=p,bev=.1); box(M(WH,.5),(x,0,1.9),(1.17,.67,.07),parent=p); [win(p,x+a,-.6,1.35,.2,.22) for a in(-.65,0,.65)]; [wheel(p,x+a,y,.24,WH) for a in(-.65,.65) for y in(-.45,.45)]; box(M('#2A2A33',.7),(x+1.25,0,.55),(.2,.06,.05),parent=p)
    return p
def tractor(loc,s=1,c='#35A84A',rz=0): p=G('tractor',loc,s,rz); box(M(c,.35,.5),(.45,0,.95),(.7,.35,.3),parent=p,bev=.1); box(M(c,.35,.5),(-.45,0,.8),(.45,.45,.25),parent=p,bev=.08); [tube(M('#2A2A33',.6),[(x,y,1.0),(x,y,1.95)],[.035]*2,p) for x in(-.85,-.05) for y in(-.4,.4)]; box(M(c,.4),(-.45,0,2.0),(.55,.5,.06),parent=p); tube(M('#2A2A33',.6),[(.7,0,1.2),(.7,0,1.75)],[.05]*2,p); [wheel(p,-.5,y,.58) for y in(-.62,.62)]; [wheel(p,.85,y,.32) for y in(-.5,.5)]; return p
def plane(loc,s=1,c='#4FB3F0',rz=0): p=G('plane',loc,s,rz); ell(M(WH,.35,.5),(0,0,0),(1.7,.48,.48),parent=p); ell(M(c,.35,.5),(0,0,-.16),(1.62,.47,.36),parent=p); [box(M(c,.4,.4),(-.1,y*1.1,-.05),(.36,.95,.05),(0,0,y*-.3),parent=p,bev=.04) for y in(-1,1)]; poly(M('#F0592B',.5),[(-.35,0),(.3,0),(-.15,.75),(-.45,.75)],.09,p,(-1.3,0,.25)); [ell(M('#3A5A8A',.1,.8),(x,-.42,.14),(.08,.05,.09),parent=p,seg=14) for x in(-.7,-.4,-.1,.2,.5,.8)]; ell(M('#3A5A8A',.1,.8),(1.3,0,.17),(.2,.27,.13),parent=p); return p
def balloon(loc,s=1,cols=('#F0432F','#FFC21F','#35B44A','#2F8FE0'),rz=0):
    p=G('balloon',loc,s,rz); n=8
    for i in range(n): a=i/n*TP; ell(M(cols[i%len(cols)],.6),(.42*math.cos(a),.42*math.sin(a),2.6),(.68,.68,1.15),parent=p)
    cyl(M('#B9743F',.9),.32,.45,(0,0,0),p,r2=.38); [tube(M('#8A5230'),[(x,y,.4),(x*1.6,y*1.6,1.6)],[.018]*2,p) for x in(-.26,.26) for y in(-.26,.26)]; return p
def helicopter(loc,s=1,c='#8E5BD6',rz=0,spin=.4): p=G('heli',loc,s,rz); ell(M(c,.35,.5),(0,0,0),(.85,.6,.62),parent=p); ell(M('#BDE8FF',.08,1),(.4,-.02,.1),(.5,.5,.42),parent=p); tube(M(c,.35,.5),[(-.6,0,.1),(-1.9,0,.3)],[.2,.08],p); poly(M('#FFC21F',.5),[(-.2,0),(.2,0),(0,.5)],.07,p,(-1.9,0,.3)); tube(M('#2A2A33',.5),[(0,0,.55),(0,0,.85)],[.05]*2,p); q=G('rotor',(0,0,.87)); q.parent=p; q.rotation_euler=(0,0,spin); [box(M('#4A5270',.5),(0,0,0),(1.6,.09,.025),(0,0,a),parent=q,bev=.02) for a in(0,math.pi/2)]; [tube(M('#4A5270',.5),[(-.7,y,-.8),(.75,y,-.8)],[.04]*2,p) for y in(-.4,.4)]; [tube(M('#4A5270',.5),[(x,y*.7,-.45),(x,y,-.8)],[.03]*2,p) for x in(-.35,.35) for y in(-.4,.4)]; return p
def kite(loc,s=1,a='#F0432F',b='#FFC21F'): p=G('kite',loc,s); poly(M(a,.8),[(0,.8),(-.6,0),(0,-.8)],.03,p); poly(M(b,.8),[(0,.8),(.6,0),(0,-.8)],.03,p); tube(M('#8E5BD6'),[(0,0,-.8),(.2,0,-1.2),(-.1,0,-1.6),(.15,0,-2.0)],[.015]*4,p); [poly(M('#FF7FA8',.8),[(-.14,.09),(-.14,-.09),(.14,.09),(.14,-.09)],.02,p,(x,0,z)) for x,z in((.12,-1.15),(-.0,-1.6))]; return p
# ---------- play and furniture
def slide(loc,s=1,rz=0): p=G('slide',loc,s,rz); m=M('#FFC21F',.35,.5); f=[(-.55,2.0),(-.2,1.95),(.4,1.3),(1.0,.55),(1.5,.25),(1.9,.22)]; [tube(m,[(x,y,z) for x,z in f],[.06]*6,p) for y in(-.35,.35)]; [box(m,((a[0]+b[0])/2,0,(a[1]+b[1])/2-.05),(math.dist(a,b)/2+.03,.33,.03),(0,-math.atan2(b[1]-a[1],b[0]-a[0]),0),parent=p,bev=.01) for a,b in zip(f,f[1:])]; [tube(M('#E8402F',.4,.4),[(-1.1,y,0),(-.6,y,2.0),(-.6,y,2.6)],[.055]*3,p) for y in(-.35,.35)]; [tube(M('#2F8FE0',.4,.4),[(-1.1+.25*(.42*k),-.35,.42*k),(-1.1+.25*(.42*k),.35,.42*k)],[.04]*2,p) for k in range(1,5)]; return p
def swing(loc,s=1,rz=0,ang=.25):
    p=G('swing',loc,s,rz); [tube(M('#8E5BD6',.4,.4),[(x,y,0),(x*.92,0,2.5)],[.06]*2,p) for x in(-1.2,1.2) for y in(-.55,.55)]; tube(M('#8E5BD6',.4,.4),[(-1.2,0,2.5),(1.2,0,2.5)],[.065]*2,p); q=G('seat',(0,0,2.5)); q.parent=p; q.rotation_euler=(ang,0,0); [tube(M('#C7CED8',.3,.6),[(x,0,0),(x,0,-1.8)],[.025]*2,q) for x in(-.33,.33)]; box(M('#F0592B',.6),(0,0,-1.82),(.42,.2,.05),parent=q); return p
def bench(loc,s=1,c='#C9844C',rz=0): p=G('bench',loc,s,rz); [box(M(c,.8),(0,y,.5),(.95,.09,.04),parent=p,bev=.02) for y in(-.2,0,.2)]; [box(M(c,.8),(0,.32,z),(.95,.03,.08),parent=p,bev=.02) for z in(.78,1.0)]; [box(M('#4A5270',.5),(x,.05,.25),(.05,.28,.25),parent=p,bev=.02) for x in(-.75,.75)]; return p
def table(loc,s=1,c='#E0AE72',cloth=None): p=G('table',loc,s); cyl(M(cloth or c,.7),.85,.08,(0,0,.85),p); [tube(M('#B9803F',.7),[(.5*x,.5*y,.85),(.6*x,.6*y,0)],[.06,.05],p) for x in(-1,1) for y in(-1,1)]; return p
def chair(loc,s=1,c='#F0592B',rz=0): p=G('chair',loc,s,rz); box(M(c,.6),(0,0,.5),(.36,.34,.05),parent=p); box(M(c,.6),(0,.32,1.0),(.36,.04,.4),parent=p,bev=.04); [tube(M('#8A5230',.7),[(x,y,.5),(x*1.1,y*1.1,0)],[.045]*2,p) for x in(-.3,.3) for y in(-.28,.28)]; return p
def sofa(loc,s=1,c='#4FB3A8',rz=0): p=G('sofa',loc,s,rz); m=M(c,.9); box(m,(0,0,.4),(1.25,.5,.25),parent=p,bev=.14); box(m,(0,.42,.85),(1.25,.2,.55),parent=p,bev=.18); [box(m,(x,-.02,.62),(.2,.52,.38),parent=p,bev=.17) for x in(-1.25,1.25)]; [box(M(k,.9),(x,.05,.82),(.27,.12,.25),(.2,.0,x*.3),parent=p,bev=.11) for x,k in((-.65,'#FFC21F'),(.65,'#FF7FA8'))]; return p
def lamp_post(loc,s=1,lit=True): p=G('lamp',loc,s); tube(M('#3A4566',.5),[(0,0,0),(0,0,2.6)],[.06,.045],p); cyl(M('#3A4566',.5),.2,.12,(0,0,0),p); ell(glow('#FFE98A') if lit else M('#FFF6DC',.3),(0,0,2.8),.24,parent=p); return p
def signal(loc,s=1,on=2):
    """traffic light; on: 0 red, 1 yellow, 2 green"""
    p=G('signal',loc,s); tube(M('#3A4566',.5),[(0,0,0),(0,0,1.7)],[.07]*2,p); box(M('#2A3148',.6),(0,0,2.2),(.24,.18,.58),parent=p,bev=.09); [ell(glow(c) if on==i else M(d,.5),(0,-.17,2.56-i*.36),(.14,.07,.14),parent=p) for i,(c,d) in enumerate((('#FF3B30','#5A2A2A'),('#FFC21F','#5A4A20'),('#3BD45A','#1F4A2C')))]; return p
def fence(loc,n=5,s=1,c=WH): p=G('fence',loc,s); [box(M(c,.8),(i*.42-(n-1)*.21,0,.42),(.09,.04,.42),parent=p,bev=.04) for i in range(n)]; [box(M(c,.8),(0,.05,z),(n*.21,.03,.05),parent=p,bev=.01) for z in(.28,.6)]; return p
# ---------- small things to hold or put on a table (parent can be a group; for hands move them each frame)
def small(n,loc,s,par): p=G(n,loc,s); p.parent=par; return p
def apple(loc,s=1,par=None,c='#E8302F'): p=small('apple',loc,s,par); blob(M(c,.25,.6),[((-.07,0,.2),(.17,.19,.19)),((.07,0,.2),(.17,.19,.19))],p,.025,4); tube(M('#6B4423'),[(0,0,.34),(.03,0,.48)],[.018,.014],p); ell(M('#4DB84A',.5),(.11,0,.46),(.1,.035,.045),(0,-.4,0),p,16); return p
def banana(loc,s=1,par=None): p=small('banana',loc,s,par); tube(M('#FFD93D',.45,.2),[(-.3,0,.3),(-.2,0,.08),(.05,0,.0),(.28,0,.1),(.38,0,.3)],[.03,.09,.1,.085,.025],p); [ell(M('#6B4423'),(x,0,z),.032,parent=p,seg=10) for x,z in((-.3,.32),(.385,.32))]; return p
def melon(loc,s=1,par=None): p=small('melon',loc,s,par); n=16; A=[(math.cos(math.pi+math.pi*i/n),math.sin(math.pi+math.pi*i/n)) for i in range(n+1)]; [poly(M(c,.5),[(x*r,z*r+.5) for x,z in A],d,p) for r,c,d in((.5,'#2F9E4F',.16),(.45,'#EAF7C8',.18),(.41,'#F2485A',.2))]; [ell(M('#2A1B1B',.4),(x,-.11,z),(.018,.01,.03),parent=p,seg=8) for x,z in((-.2,.38),(0,.33),(.2,.38),(-.1,.22),(.1,.22))]; return p
def carrot(loc,s=1,par=None): p=small('carrot',loc,s,par); tube(M('#FF8A2E',.5),[(0,0,0),(0,0,.25),(0,0,.5)],[.01,.085,.12],p); [tube(M('#4DB84A',.6),[(0,0,.52),(a*.5,0,.68),(a,0,.78)],[.03,.035,.01],p) for a in(-.13,0,.13)]; return p
def icecream(loc,s=1,c='#FF9FC0',par=None): p=small('ice',loc,s,par); lathe(M('#E3A85A',.8),[(0,0),(.03,.02),(.21,.5),(.0,.5)],p,24); ell(M(c,.5),(0,0,.6),.24,parent=p); ell(M('#FFF6E0',.5),(0,0,.86),.18,parent=p); ell(M('#E8302F',.25,.6),(0,0,1.06),.07,parent=p,seg=14); return p
def cake(loc,s=1,par=None): p=small('cake',loc,s,par); cyl(M('#FFF0D6',.6),.55,.35,(0,0,0),p); cyl(M('#FF9FC0',.5),.57,.12,(0,0,.3),p); cyl(M('#FFF0D6',.6),.36,.28,(0,0,.4),p); cyl(M('#FF9FC0',.5),.38,.1,(0,0,.62),p); [ell(M('#E8302F',.25,.6),(.46*math.cos(a),.46*math.sin(a),.46),.06,parent=p,seg=12) for a in [i/8*TP for i in range(8)]]; [(tube(M(c,.5),[(x,0,.7),(x,0,.98)],[.028]*2,p),ell(glow('#FFD23B'),(x,0,1.04),(.03,.03,.055),parent=p,seg=10)) for x,c in((-.18,'#2F8FE0'),(0,'#35B44A'),(.18,'#8E5BD6'))]; return p
def gift(loc,s=1,c='#8E5BD6',rb='#FFD23B',par=None): p=small('gift',loc,s,par); box(M(c,.5,.2),(0,0,.3),(.35,.35,.3),parent=p); box(M(rb,.4,.3),(0,0,.3),(.07,.36,.31),parent=p,bev=.01); box(M(rb,.4,.3),(0,0,.3),(.36,.07,.31),parent=p,bev=.01); [ell(M(rb,.4,.3),(a*.14,0,.68),(.15,.06,.09),(0,-a*.4,0),p,18) for a in(-1,1)]; return p
def ball(loc,s=1,par=None,a='#F0432F',b='#FFFFFF',c='#2F8FE0'): p=small('ball',loc,s,par); ell(M(b,.35,.5),(0,0,0),.25,parent=p); [ell(M(q,.35,.5),(d[0]*.06,d[1]*.06,d[2]*.06),.205,parent=p) for d,q in(((1,-.6,.6),a),((-1,-.6,.6),c),((0,-.6,-1),'#FFC21F'))]; return p
def book(loc,s=1,par=None,c='#2F6FE0'): p=small('book',loc,s,par); [box(M(c,.6),(x*.22,0,.25),(.22,.03,.28),(0,0,x*.18),parent=p,bev=.015) for x in(-1,1)]; [box(M('#FFFDF5',.9),(x*.2,-.045,.25),(.19,.025,.25),(0,0,x*.18),parent=p,bev=.01) for x in(-1,1)]; return p
def pencil(loc,s=1,par=None,c='#FFC21F'): p=small('pencil',loc,s,par); cyl(M(c,.5,.2),.05,.6,(0,0,.14),p,n=6); lathe(M('#F3D9B0',.8),[(0,0),(.05,.15),(0,.15)],p,12); ell(M('#2A2A33'),(0,0,.015),.018,parent=p,seg=8); cyl(M('#FF7FA8',.7),.052,.1,(0,0,.74),p); return p
def flower(loc,s=1,c='#FF5F8A',par=None,pot=False): p=small('flower',loc,s,par); z=.25 if pot else 0; pot and lathe(M('#C9683F',.8),[(0,0),(.14,0),(.2,.27),(.24,.27),(.24,.34),(0,.32)],p); tube(M('#3E9A3A'),[(0,0,z),(0,0,z+.45)],[.022]*2,p); [ell(M(c,.65),(.13*math.cos(a),0,z+.5+.13*math.sin(a)),(.09,.045,.09),parent=p,seg=16) for a in [i/6*TP for i in range(6)]]; ell(M('#FFD23B' if c!='#FFD23B' else '#F0592B',.6),(0,-.04,z+.5),(.075,.05,.075),parent=p,seg=16); ell(M('#4DB84A',.6),(.1,0,z+.2),(.1,.03,.04),(0,-.5,0),p,14); return p
def umbrella(loc,s=1,c='#F0432F',c2='#FFFFFF',par=None):
    p=small('umbrella',loc,s,par); tube(M('#8A5230',.5),[(0,0,1.75),(0,0,.25),(.0,0,.1),(.08,0,.04),(.15,0,.1)],[.028]*5,p); n=8
    for i in range(n):
        a=i/n*TP; b=(i+1)/n*TP; V=[];F2=[]
        for j in range(7):
            t=j/6*1.35
            for k in range(5): q=a+(b-a)*k/4; V.append((.95*math.sin(t)*math.cos(q),.95*math.sin(t)*math.sin(q),1.15+.6*math.cos(t)))
        for j in range(6):
            for k in range(4): v=j*5+k; F2.append((v,v+5,v+6,v+1))
        me=bpy.data.meshes.new('u'); me.from_pydata(V,[],F2); o=bpy.data.objects.new('u',me); cast.C.collection.objects.link(o); fin(o,M(c if i%2 else c2,.6),p); o.modifiers.new('s','SOLIDIFY').thickness=.02
    return p
def bucket(loc,s=1,c='#2F8FE0',par=None): p=small('bucket',loc,s,par); lathe(M(c,.4,.4),[(0,0),(.24,.0),(.34,.5),(.38,.5),(.38,.55),(.31,.55),(.22,.05),(0,.05)],p); tube(M('#C7CED8',.2,.8),[(-.35,0,.5),(-.25,0,.8),(0,0,.92),(.25,0,.8),(.35,0,.5)],[.02]*5,p); return p
def toothbrush(loc,s=1,c='#2FA7E0',par=None): p=small('brush',loc,s,par); tube(M(c,.3,.5),[(0,0,0),(0,0,.45),(0,0,.95)],[.045,.04,.035],p); box(M(c,.3,.5),(0,0,1.02),(.05,.045,.15),parent=p,bev=.03); box(M(WH,.8),(0,-.09,1.03),(.045,.055,.12),parent=p,bev=.02); ell(M('#9FF0E0',.3,.4),(0,-.16,1.06),(.04,.035,.09),parent=p,seg=14); return p
def soap(loc,s=1,par=None): p=small('soap',loc,s,par); box(M('#FF9FC0',.4,.3),(0,0,.1),(.25,.16,.09),parent=p,bev=.07); [ell(M('#F2FBFF',.1,1),(x,y,z),r,parent=p,seg=16) for x,y,z,r in((-.2,-.1,.25,.09),(.05,-.05,.28,.12),(.25,0,.23,.07),(.12,-.1,.45,.05))]; return p
def bus_stop(loc,s=1): p=G('stop',loc,s); [tube(M('#3A4566',.5),[(x,.3,0),(x,.3,2.2)],[.05]*2,p) for x in(-1,1)]; box(M('#2F8FE0',.5),(0,0,2.25),(1.25,.55,.06),parent=p); box(M('#BDE8FF',.1,.8),(0,.32,1.3),(.95,.03,.7),parent=p,bev=.02); q=bench((0,.0,0),.9); q.parent=p; return p
THINGS={'home':home,'hut':hut,'tower':tower,'fruit shop':lambda l,s=1:shop(l,s,'fruit'),'toy shop':lambda l,s=1:shop(l,s,'toys'),'sweet shop':lambda l,s=1:shop(l,s,'sweets'),'book shop':lambda l,s=1:shop(l,s,'books'),'flower shop':lambda l,s=1:shop(l,s,'flowers'),'ice cream shop':lambda l,s=1:shop(l,s,'icecream'),'school':school,'clinic':clinic,'castle':castle,'lighthouse':lighthouse,'windmill':windmill,'well':well,'bridge':bridge,
 'boat':boat,'sailboat':sailboat,'ship':ship,'galleon':pirate,'submarine':submarine,'car':car,'bus':bus,'auto':auto,'train':train,'tractor':tractor,'plane':plane,'balloon':balloon,'helicopter':helicopter,'kite':kite,'slide':slide,'swing':swing,'bench':bench,'table':table,'chair':chair,'sofa':sofa,'lamp post':lamp_post,'signal':signal,'fence':fence,'bus stop':bus_stop,
 'apple':apple,'banana':banana,'melon':melon,'carrot':carrot,'ice cream':icecream,'cake':cake,'gift':gift,'ball':ball,'book':book,'pencil':pencil,'flower':flower,'umbrella':umbrella,'bucket':bucket,'toothbrush':toothbrush,'soap':soap}
