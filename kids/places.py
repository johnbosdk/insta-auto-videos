"""Ready places with their own colours and light. Call one, e.g. beach(), before adding characters. Centre stage: x -1.9..1.9, y about 0, floor z 0."""
from cast import *
import cast
def lamp(k,loc,p,col,size=4,look=(0,0,1)):
    l=bpy.data.lights.new('l',k); l.energy=p; l.color=lin(col); o=bpy.data.objects.new('l',l); cast.C.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if k=='SUN': l.angle=.12
    else: l.size=size
def sky(low,mid,top,s=.75):
    w=bpy.data.worlds.new('w'); cast.C.scene.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs['Z'],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs['Color']); e=r.color_ramp.elements; e[0].position=0; e[0].color=(*lin(low),1); e[1].position=.5; e[1].color=(*lin(top),1); x=e.new(.16); x.color=(*lin(mid),1); bg.inputs['Strength'].default_value=s
def light(sun='#FFEBCB',p=3.0,rim='#FFDCE6',fill='#FFF3D0',k=1): lamp('SUN',(-4,-5,7),p,sun); lamp('AREA',(4,-5,3),130*k,rim); lamp('AREA',(1.5,5,5),260*k,fill,3)
def ground(c,hills=()):
    ell(M(c,.9),(0,1,-20.0),(34,34,20),seg=160)
    for (x,y,s),h in zip(((-9,20,9),(8,24,11),(-1,32,14)),hills): ell(M(h,.95),(x,y,-3.2),(s,s*.7,5.2+s*.12))
def gz(x,y): return -20+20*math.sqrt(max(0,1-(x/34)**2-((y-1)/34)**2))
def box(m,loc,s,rot=(0,0,0),bev=.06,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=2,location=loc,rotation=rot); o=cast.C.object; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    b=o.modifiers.new('b','BEVEL'); b.width=min(bev,min(s)*.9); b.segments=4; o=fin(o,m,parent); [setattr(q,'use_smooth',False) for q in o.data.polygons] if bev==0 else None; b.harden_normals=False; return o
def cloud(x,y,z,s=1,c='#FFFFFF'): return blob(M(c,1),[((x,y,z),(1.1*s,.6*s,.55*s)),((x-.9*s,y,z-.15*s),(.7*s,.5*s,.4*s)),((x+.95*s,y,z-.12*s),(.75*s,.5*s,.42*s)),((x+.25*s,y,z+.35*s),(.6*s,.45*s,.5*s))],None,.12,6)
def star(x,y,z,s=.1,c='#FFE98A'):
    v=[];n=10
    for i in range(n): a=math.pi/2+i/n*TP; r=s if i%2==0 else s*.48; v.append((x+r*math.cos(a),y,z+r*math.sin(a)))
    me=bpy.data.meshes.new('s'); me.from_pydata(v+[(q[0],q[1]+s*.3,q[2]) for q in v],[],[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]); o=bpy.data.objects.new('s',me); cast.C.collection.objects.link(o); me.materials.append(glow(c)); return o
TP=2*math.pi
def tree(x,y,s=1,cols=('#3FA64B','#4DB84A','#58C355'),trunk='#8A5A36',seed=1):
    T=empty('tree',(x,y,gz(x,y))); r=random.Random(seed); T.scale=(s,)*3; tube(M(trunk,.9),[(0,0,-.3),(.05,0,1.2),(-.05,0,2.4),(.1,0,3.4)],[.5,.34,.3,.25],T)
    for i,(a,b,c,q) in enumerate(((0,0,4.2,1.5),(-1.2,.1,3.8,1.1),(1.25,-.1,3.7,1.15),(.5,-.3,5.1,1.1))): blob(M(cols[i%len(cols)],.9),[((a+r.uniform(-.7,.7)*q,b+r.uniform(-.6,.1)*q,c+r.uniform(-.5,.6)*q),q*r.uniform(.34,.5)) for _ in range(12)]+[((a,b,c),q*.8)],T,.1,5)
    return T
def pine(x,y,s=1,c='#2F8F6B',snow=None):
    T=empty('pine',(x,y,gz(x,y))); T.scale=(s,)*3; tube(M('#7A4E32',.9),[(0,0,-.2),(0,0,.8)],[.2,.17],T)
    for z,r in((.6,1.0),(1.35,.8),(2.05,.58)):
        lathe(M(c,.85),[(0,z+1.1),(.08,z+1.05),(r,z+.05),(r*.92,z-.06),(0,z+.05)],T,28)
        if snow: lathe(M(snow,.8),[(0,z+1.15),(.1,z+1.1),(r*.62,z+.5),(r*.55,z+.42),(0,z+.6)],T,28)
    return T
def room(wall,floor,skirt,stripe=None):
    sky('#FFFFFF','#FFFFFF','#FFFFFF',.55); light('#FFF0DC',2.2,'#FFE4EC','#FFF6E0',.8)
    box(M(wall,.95),(0,3.7,4),(9,.1,5),bev=.01); box(M(floor,.6,.15),(0,-1,-.1),(9,5,.1),bev=.01); box(M(skirt,.7),(0,3.55,.14),(9,.06,.16),bev=.03)
    if stripe: [box(M(stripe,.95),(x,3.585,4),(.22,.02,5),bev=.005) for x in(-4,-3.1,-2.2,-1.3,-.4,.5,1.4,2.3,3.2,4.1)]
def window(x,z,view='#8FD3FF',frame='#FFFFFF',cur=None,night=False):
    box(M(frame,.6),(x,3.55,z),(.92,.09,1.05)); box(glow(view),(x,3.5,z),(.78,.08,.9),bev=.02); box(M(frame,.6),(x,3.41,z),(.03,.03,.9),bev=.01); box(M(frame,.6),(x,3.41,z),(.78,.03,.03),bev=.01)
    if night: ell(glow('#FFF3C4'),(x+.35,3.4,z+.45),(.2,.03,.2)); [star(x+a,3.38,z+b,.06) for a,b in((-.45,.55),(-.2,.2),(-.5,-.3),(.4,-.4))]
    if cur: [tube(M(cur,.8),[(x+s*(.85+k*.13),3.35,z+1.2),(x+s*(.9+k*.15),3.3,z),(x+s*(.98+k*.17),3.35,z-1.25)],[.09,.1,.12]) for s in(-1,1) for k in(0,1,2)]; tube(M('#B9803F',.5),[(x-1.5,3.3,z+1.25),(x+1.5,3.3,z+1.25)],[.035]*2)
def meadow(): world()
def beach():
    sky('#FFF0D6','#8FE3EE','#27A8E8'); light('#FFF0CC',3.3); ground('#F8DCA0'); box(M('#1FB6CF',.12,.6),(0,27,-1.35),(40,18.5,.1),bev=.01); tube(M('#FFFFFF',.9),[(-14,8.6,-1.2),(-5,8.2,-1.05),(0,8.7,-1.1),(6,8.2,-1.1),(14,8.7,-1.2)],[.16]*5)
    for x,y,s,l in((-3.2,4.5,1,.5),(3.7,7.5,1.05,-.5)):
        T=empty('palm',(x,y,gz(x,y))); T.scale=(s,)*3; tube(M('#B07A48',.9),[(0,0,-.2),(l*.5,0,1.6),(l*.9,0,3.1),(l*1.7,0,4.6)],[.27,.2,.18,.16],T); q=(l*1.7,0,4.65)
        for i in range(8): a=i/8*TP; tube(M('#2FA85A' if i%2 else '#46BF5F',.8),[q,(q[0]+.8*math.cos(a),.8*math.sin(a),5.05),(q[0]+1.6*math.cos(a),1.6*math.sin(a),4.4)],[.08,.2,.02],T).scale=(1,1,1)
        [ell(M('#7A4A28',.7),(q[0]+.2*math.cos(a),-.1+.2*math.sin(a),4.45),.16,parent=T) for a in(0,2,4)]
    for x,z in((2.35,.0),(2.95,0)): lathe(M('#EDBE72',.95),[(0,.75),(.3,.75),(.34,0),(0,0)],None,28).location=(x,2.4,gz(x,2.4)); 
    lathe(M('#EDBE72',.95),[(0,1.25),(.3,1.25),(.36,0),(0,0)],None,28).location=(2.65,2.8,gz(2.65,2.8)); lathe(M('#F0592B',.6),[(0,.35),(.3,.0),(0,0)],None,20).location=(2.65,2.8,1.2)
    for i,c in enumerate(('#F0432F','#FFFFFF','#FFC21F','#FFFFFF','#2F8FE0','#FFFFFF')): pass
    ell(M('#FF5A5F',.4,.5),(-2.05,1.2,.32),.36); [tube(M('#FFFFFF',.4,.5),[(-2.05+.365*math.cos(a)*math.sin(b),1.2-.365*math.sin(a)*math.sin(b),.32+.365*math.cos(b)) for b in(.05,.8,1.57,2.3,3.09)],[.03]*5) for a in(.5,1.6,2.7)]
    cloud(-1.8,19,7.4,1); cloud(3.4,20,8.8,1.2); ell(glow('#FFE680'),(.8,34,16),1.6)
def snow():
    sky('#FFF5FA','#D9D6F7','#8FA8EE',.7); light('#FFE9DC',2.6,'#E4DCFF','#DCEBFF'); ground('#F1F5FF',('#E0E8FF','#D2DDFB','#C7D5F8'))
    for i,(x,y,s) in enumerate(((-2.9,4.5,1.5),(3.1,6,1.7),(-4.6,9,1.9),(1.7,12,1.6),(4.9,11,2))): pine(x,y,s,'#2F8F7B',"#FFFFFF")
    q=M('#FFFFFF',.8); [ell(q,(2.15,2.2,z),r) for z,r in((.45,.55),(1.2,.4),(1.78,.3))]; tube(M('#F58A2B',.5),[(2.1,1.92,1.78),(2.02,1.62,1.75)],[.06,.012]); [ell(M('#2A2A33',.4),(2.12+a,1.93,1.88),.04) for a in(-.1,.1)]; tube(M('#E0407A',.7),[(2.15+.3*math.cos(a),2.2+.3*math.sin(a),1.52) for a in [i/12*TP for i in range(13)]],[.07]*13); lathe(M('#3D5FC4',.7),[(0,.42),(.2,.4),(.22,.05),(.36,.03),(.36,0),(0,0)],None,28).location=(2.15,2.2,2.0)
    r=random.Random(5); [ell(glow('#FFFFFF'),(r.uniform(-3,3),r.uniform(-1.5,5),r.uniform(.8,6)),r.uniform(.025,.05),seg=8) for _ in range(70)]
def night():
    sky('#5A4FB0','#2E2C7E','#141650',.55); light('#B9C4FF',1.9,'#FFD9A8','#9FB4FF',1.1); ground('#2F7F86',('#276C7C','#245C78','#2A4E7C'))
    ell(glow('#FFF1B8'),(2.6,24,10.8),1.7); r=random.Random(2); [star(r.uniform(-7,7),23,r.uniform(5.5,15),r.uniform(.07,.17)) for _ in range(34)]
    for x,y,s,c,ro in((-2.9,6,1,'#F2A65A','#8A3B5E'),(3.6,9,1.1,'#E88FB0','#4A3B8E')):
        H=empty('house',(x,y,gz(x,y))); H.scale=(s,)*3; box(M(c,.85),(0,0,1.1),(1.15,.9,1.15),parent=H); o=lathe(M(ro,.8),[(0,1.5),(.1,1.45),(1.75,.05),(1.65,-.08),(0,0)],H,4); o.location=(0,0,2.2); o.rotation_euler=(0,0,math.pi/4)
        [box(glow('#FFD873'),(a,-.9,1.45),(.25,.05,.27),parent=H) for a in(-.55,.55)]; box(M('#6B3A2A',.7),(0,-.9,.5),(.28,.06,.52),parent=H)
    tree(-5.0,10,1.0,('#23665F','#2B7768','#1F5A5C'),'#4A3540',4); r=random.Random(8); [ell(glow('#E9FF8A'),(r.uniform(-2.6,2.6),r.uniform(.5,4),r.uniform(.4,2.8)),.035,seg=8) for _ in range(22)]
def bedroom():
    room('#CDB7F0','#E8B98A','#FFFFFF','#D9C7F6'); window(-1.35,3.6,'#232A6E','#FFFFFF','#FF9FC0',True)
    box(M('#FFFFFF',.5),(1.75,2.2,.35),(1.0,1.2,.2)); box(M('#FF8FB0',.8),(1.75,2.0,.68),(.98,1.05,.2),bev=.17); box(M('#FFFFFF',.85),(1.75,2.95,.95),(.62,.25,.17),bev=.15); box(M('#8E5BD6',.6),(1.75,3.4,1.05),(1.05,.09,.85),bev=.08); [star(1.75+a,.94+.0,.68+b,.11,'#FFE98A') for a,b in((-.55,0),(0,.02),(.55,0))]
    o=ell(M('#7FD6C2',.95),(-.2,.3,.0),(1.9,1.25,.03)); box(M('#FFD98A',.7),(-2.3,3.0,.55),(.42,.35,.55)); lathe(glow('#FFE3A0'),[(0,.5),(.2,.5),(.36,0),(0,0)],None,28).location=(-2.3,3.0,1.45); tube(M('#8E5BD6'),[(-2.3,3,1.1),(-2.3,3,1.5)],[.05,.05])
    for i,c in enumerate(('#F0592B','#35B44A','#2F8FE0')): box(M(c,.6),(-1.9+i*.0+(.0 if i<2 else .18),1.6-(0 if i<2 else 0),.17+(.34*i if i<2 else .68)),(.17,.17,.17),(0,0,i*.4),bev=.04)
    [star(x,3.5,z,.13,'#FFFFFF') for x,z in((.6,5.4),(1.5,4.7),(2.3,5.5),(.9,3.9),(-.1,4.8),(2.2,3.8))]
def bathroom():
    room('#9FE3E0','#F7F3EA','#FFFFFF'); g=M('#C9F1EE',.4,.5)
    for i in range(-6,7): box(M('#FFFFFF',.7),(i*.62,3.585,1.5),(.014,.02,1.5),bev=.004)
    for k in range(6): box(M('#FFFFFF',.7),(0,3.585,.3+k*.55),(4,.02,.014),bev=.004)
    box(M('#FF8A73',.6),(0,3.55,3.12),(5,.05,.09)); box(M('#FFFFFF',.35,.5),(-1.35,2.9,1.45),(.75,.55,.16),bev=.13); ell(M('#D4EEF5',.2,.6),(-1.35,2.7,1.6),(.5,.34,.05)); tube(M('#FFFFFF',.35,.5),[(-1.35,3.1,0),(-1.35,3.1,1.4)],[.24,.2]); tube(M('#C7CED8',.2,.8),[(-1.35,3.3,1.6),(-1.35,3.25,2.0),(-1.35,2.95,2.02),(-1.35,2.85,1.88)],[.05]*4)
    lathe(M('#FFC94A',.5),[(.62,0),(.74,.02),(.74,.1),(.62,.12)],None,48).rotation_euler=(math.pi/2,0,0); cast.C.view_layer.update(); bpy.data.objects[-1] if 0 else None
    o=[x for x in bpy.data.objects if x.name.startswith('l') and x.type=='MESH'][-1]; o.location=(-1.35,3.55,3.75); ell(M('#D9F3FF',.08,1),(-1.35,3.55,3.75),(.64,.04,.64))
    for a,c in((-.12,'#F0432F'),(.1,'#2F8FE0')): tube(M(c,.4,.3),[(-.78+a*.4,2.75,1.66),(-.76+a,2.75,2.08)],[.024,.024])
    lathe(M('#FFFFFF',.3,.5),[(0,.02),(.11,.0),(.13,.26),(.11,.26),(.09,.04)],None,24).location=(-.78,2.75,1.62)
    box(M('#FFFFFF',.3,.5),(1.75,2.4,.5),(1.15,.75,.5),bev=.28); ell(M('#BDEBFA',.3,.4),(1.75,2.35,.98),(.98,.6,.08)); r=random.Random(3); [ell(M('#FFFFFF',.25,.8),(1.75+r.uniform(-.8,.8),2.2+r.uniform(-.35,.35),1.05+r.uniform(0,.22)),r.uniform(.09,.2),seg=16) for _ in range(22)]
    Y=M('#FFD23B',.4,.3); ell(Y,(1.35,1.85,1.2),(.2,.15,.13)); ell(Y,(1.24,1.8,1.4),.12); tube(M('#F58A2B',.5),[(1.18,1.72,1.4),(1.1,1.62,1.39)],[.04,.015]); box(M('#FF9FC0',.9),(1.9,3.5,2.6),(.5,.05,.55),bev=.05); tube(M('#C7CED8',.2,.8),[(1.2,3.45,3.15),(2.6,3.45,3.15)],[.04]*2); ell(M('#FFC9DA',.95),(-.1,.4,.0),(1.6,1.0,.035))
def classroom():
    room('#FFE08A','#D99A63','#F58A4C'); box(M('#9A6238',.7),(-.2,3.5,3.3),(1.85,.07,1.2)); box(M('#2F6B55',.9),(-.2,3.44,3.3),(1.7,.07,1.05),bev=.02)
    ch=M('#FFFFFF',1); [tube(ch,[(-1.5+k*.55+.18*math.cos(a),3.35,3.75+.18*math.sin(a)) for a in [i/12*TP for i in range(13)]],[.02]*13) for k in(0,)]; [tube(ch,q,[.02]*2) for q in([(-.95,3.35,3.57),(-.77,3.35,3.95)],[(-.77,3.35,3.95),(-.6,3.35,3.57)],[(-.6,3.35,3.57),(-.95,3.35,3.57)])]; [tube(ch,p,[.02]*len(p)) for p in([(-.3,3.35,3.57),(-.3,3.35,3.93)],[(-.3,3.35,3.93),(.05,3.35,3.93)],[(.05,3.35,3.93),(.05,3.35,3.57)],[(.05,3.35,3.57),(-.3,3.35,3.57)])]; star(.75,3.34,3.75,.22,'#FFE98A'); [tube(ch,[(-1.6,3.35,z),(1.1,3.35,z)],[.014]*2) for z in(3.1,2.75)]
    for x in(-1.9,2.0): box(M('#46B5A8',.6),(x,2.0,.95),(.72,.45,.07)); [tube(M('#FFFFFF',.5),[(x+a,2.0+b,0),(x+a,2.0+b,.9)],[.045]*2) for a in(-.6,.6) for b in(-.35,.35)]
    for i,c in enumerate(('#F0432F','#2F8FE0','#8E5BD6')): box(M(c,.7),(2.0,2.0,1.08+i*.13),(.36,.25,.06),(0,0,i*.25),bev=.03)
    ell(M('#E8402F',.3,.5),(-1.75,1.9,1.18),(.17,.17,.16)); tube(M('#6B4423'),[(-1.75,1.9,1.3),(-1.72,1.9,1.42)],[.015]*2); ell(M('#3D8FE0',.3,.5),(2.35,3.1,3.1),.42); [ell(M('#4DB84A',.6),(2.35+a,2.78,3.1+b),(.17,.1,.14)) for a,b in((-.1,.12),(.14,-.12))]; tube(M('#C98A3A',.5),[(2.35,3.1,2.66),(2.35,3.1,2.5)],[.05,.2]); box(M('#F58A4C',.7),(2.45,3.3,2.42),(.7,.25,.05)); [box(M(c,.8),(-2.6+i*.0,3.5,5.2-i*.0),(.01,.01,.01)) for i,c in()]; [box(M(c,.8),(-2.4+i*.8,3.52,5.35-.12*math.sin(i*1.05)),(.22,.03,.24),(0,math.pi/4,0),bev=.03) for i,c in enumerate(('#F0592B','#2F8FE0','#35B44A','#E0407A','#8E5BD6','#F0592B','#2F8FE0'))]
def jungle():
    sky('#FFFBE0','#BDEBC6','#3FAE9A',.42); light('#FFF3DC',2.9,'#FFF0E8','#FFF3D6',1.2); ground('#3E9A4E',('#2F8A55','#2A7A58','#256B5A'))
    r=random.Random(6); [tree(x,y,s,('#1F7F4A','#2C9455','#3AA85E'),'#6B4630',i) for i,(x,y,s) in enumerate(((-3.6,5,1.25),(3.9,6.5,1.35),(.4,14,1.5)))]
    for x,y,s in((-2.35,1.8,1),(2.5,2.2,1.1),(-1.8,4.5,1.2),(1.9,5,1.2)):
        for i in range(7): a=i/7*TP+x; tube(M('#57C25A' if i%2 else '#2FA05A',.7),[(x,y,gz(x,y)),(x+.45*s*math.cos(a),y+.3*s*math.sin(a),.75*s),(x+.95*s*math.cos(a),y+.5*s*math.sin(a),.5*s)],[.05,.17,.015])
    for x,y,c,s in((-2.0,.7,'#F0432F',1),(-1.65,1.0,'#F0432F',.65),(2.05,1.0,'#8E5BD6',.85)): tube(M('#FFF3E0',.7),[(x,y,-.02),(x,y,.32*s)],[.1*s,.08*s]); lathe(M(c,.45,.3),[(0,.3),(.16,.26),(.29,.08),(.27,.0),(0,.03)],None,28).location=(x,y,.3*s); [ell(M('#FFFFFF',.6),(x+a,y-.2,.3*s+.14),.035,seg=12) for a in(-.12,.02,.14)]
    for x in(-1.6,.2,1.7): tube(M('#2C8A4A',.8),[(x-1.2,3.5,6.4),(x-.3,3.4,4.9),(x+.3,3.4,4.8),(x+1.2,3.5,6.4)],[.05]*4)
    for x,z,c in((-1.6,3.6,'#FFC21F'),(1.7,4.1,'#FF7FA8')): [ell(M(c,.6),(x+a*.12,2,z),(.12,.02,.15),(0,a*.5,0)) for a in(-1,1)]; tube(M('#3A2A33'),[(x,1.98,z-.12),(x,1.98,z+.12)],[.02,.02])
def farm():
    sky('#FFE9BE','#FFB99A','#E8789E',.5); light('#FFE6C8',2.7,'#FFE4EA','#FFEBD0',1.15); ground('#D9B04A',('#C99A3E','#B8894A','#A87A5A'))
    H=empty('barn',(2.9,8,gz(2.9,8))); box(M('#D9402F',.8),(0,0,1.5),(1.7,1.3,1.5),parent=H); o=lathe(M('#7A2F3A',.8),[(0,1.7),(.1,1.65),(2.6,.1),(2.5,-.08),(0,0)],H,4); o.location=(0,0,2.95); o.rotation_euler=(0,0,math.pi/4); box(M('#FFF3E0',.8),(0,-1.3,1.0),(.75,.05,1.0),parent=H); box(M('#B5301F',.8),(0,-1.35,1.0),(.64,.05,.9),parent=H); [box(M('#FFF3E0',.8),(0,-1.4,1.0),(.05,.03,1.05),(0,a,0),parent=H,bev=.01) for a in(-.62,.62)]
    for k in range(-5,6):
        if abs(k)>0: x=k*.95; box(M('#FFF3E0',.8),(x,3.6,.5),(.09,.05,.55),bev=.04)
    [box(M('#FFF3E0',.8),(0,3.66,z),(5,.03,.07)) for z in(.35,.75)]
    for x,y,s in((-2.4,2.2,1),(-3.4,5,1.3)): o=lathe(M('#F0C24A',1),[(0,.9),(.55,.86),(.62,.5),(.6,.06),(0,0)],None,36); o.location=(x,y,gz(x,y)); o.scale=(s,)*3
    r=random.Random(9)
    for _ in range(46):
        x=r.uniform(-4.5,4.5); y=r.uniform(4.2,7.5); z=gz(x,y); tube(M('#E3A92F',.9),[(x,y,z),(x+.04,y,z+.6)],[.015]*2); ell(M('#F5C84A',.9),(x+.05,y,z+.7),(.05,.05,.15),seg=10)
    ell(glow('#FFF0B0'),(-5.5,34,9.5),2.2); cloud(-.5,20,8.6,1.1,'#FFE0D0'); tree(-5,10,1.1,('#E8963A','#D97A34','#F0B04A'),'#7A4A30',7)
def space():
    sky('#6A3FB5','#3A2390','#140F45',.6); light('#FFE8FF',2.6,'#7FE0FF','#FFB0E8',1.2); ground('#B9A8E0',('#9A88D0','#8674C4','#7262B8'))
    r=random.Random(12); [star(r.uniform(-8,8),26,r.uniform(1.5,17),r.uniform(.05,.17),r.choice(['#FFFFFF','#FFE98A','#A8F0FF'])) for _ in range(55)]; [ell(M('#A08FD0',.95),(x,y,gz(x,y)+.0),(s,s*.75,.07)) for x,y,s in((-1.9,1.6,.45),(2.0,3,.6),(-3.4,5,.9),(.7,6,.6),(1.6,-.6,.28))]
    ell(M('#FF9A5A',.6),(-3.7,20,10.5),1.6); tube(M('#FFE0A0',.6),[(-3.7+2.6*math.cos(a),20+1.2*math.sin(a),10.5+.75*math.cos(a)) for a in [i/20*TP for i in range(21)]],[.16]*21); ell(M('#4FC3D9',.6),(4.4,22,7.4),1.0); [ell(M('#7FE0A0',.6),(4.4+a,21.1,7.4+b),(.4,.2,.25)) for a,b in((-.3,.3),(.35,-.3))]
    T=empty('rocket',(2.65,4.2,gz(2.65,4.2))); lathe(M('#FFFFFF',.35,.4),[(0,3.5),(.12,3.35),(.45,2.6),(.6,1.7),(.5,.7),(.36,.5),(0,.5)],T); lathe(M('#F0432F',.4,.4),[(0,3.55),(.13,3.38),(.42,2.72),(.38,2.7),(0,2.8)],T); lathe(M('#FFC94A',.4),[(.2,0),(.27,.02),(.27,.08),(.2,.1)],T).rotation_euler=(math.pi/2,0,0); o=[x for x in T.children][-1]; o.location=(0,-.55,2.0); ell(M('#3FA9F5',.1,1),(0,-.52,2.0),(.21,.08,.21),parent=T); [tube(M('#F0432F',.4,.4),[(a*.4,b*.4,1.15),(a*.85,b*.8,.6),(a*.95,b*.9,0)],[.14,.13,.08],T) for a,b in((-1,0),(1,0),(0,-1))]
def underwater():
    sky('#0E5FA8','#1C9FD0','#7FE8F0',.8); light('#D8FFFF',2.5,'#8FE8FF','#FFF3C0'); ground('#F0D59A',('#2E8FB8','#2A7FB0','#256FA6'))
    r=random.Random(4)
    for x,y,c in((-2.3,2,'#FF6F8A'),(2.4,2.6,'#FF9A3D'),(-3.2,5,'#B56BE0'),(3.4,6,'#FF5F9A')):
        for i in range(6): a=r.uniform(-.8,.8); h=r.uniform(.7,1.5); tube(M(c,.6),[(x,y,gz(x,y)-.05),(x+a*.5,y,h*.55),(x+a,y+r.uniform(-.2,.2),h)],[.13,.11,.1])
    for x,y in((-1.75,3.4),(-2.8,3.4),(1.7,4),(2.9,4.4)): [tube(M('#2FB07A' if k%2 else '#48C98A',.7),[(x+k*.2,y,-.05),(x+k*.2+.2,y,.9),(x+k*.2-.15,y,1.8),(x+k*.2+.15,y,2.5+.3*k)],[.07,.1,.08,.01]) for k in range(3)]
    for x,y,z,c,s in((-1.6,3,4.1,'#FFC21F',1),(1.7,4,3.7,'#FF6F61',.9),(.3,6,5.6,'#8E5BD6',1)): blob(M(c,.45,.3),[((x,y,z),(.36*s,.17*s,.25*s))],None,.03,3); tube(M(c,.45,.3),[(x+.3*s,y,z),(x+.62*s,y,z+.2*s)],[.05,.12]); tube(M(c,.45,.3),[(x+.3*s,y,z),(x+.62*s,y,z-.2*s)],[.05,.12]); ell(M('#FFFFFF',.3),(x-.2*s,y-.14*s,z+.05),.07*s,seg=16); ell(M('#1A1010',.2),(x-.22*s,y-.2*s,z+.05),.035*s,seg=12); [ell(M('#FFFFFF',.5),(x+b*s,y-.02,z),(.03,.17*s,.23*s)) for b in(.05,)]
    [ell(M('#E8FFFF',.1,1),(r.uniform(-2.8,2.8),r.uniform(.5,4),r.uniform(.6,6)),r.uniform(.04,.13),seg=16) for _ in range(34)]
def rainbow():
    sky('#FFF0F6','#FFD0E4','#B8B0F8',.8); light('#FFF3E0',2.6,'#FFD6EC','#E0E4FF'); ground('#FFF7FB'); r=random.Random(7); [ell(M('#FFFFFF' if i%3 else '#FFE6F1',1),(x,y,gz(x,y)-.12),(s,s*.8,s*.42)) for i,(x,y,s) in enumerate([(r.uniform(-6,6),r.uniform(2.6,11),r.uniform(.6,1.3)) for _ in range(40)]+[(-2.5,1.4,.6),(2.6,1.2,.65)])]
    for i,c in enumerate(('#F0525F','#FF9A3D','#FFD93D','#5CC96B','#3FA9F5','#6A6BE0','#B06BE0')): R_=6.2-i*.42; tube(M(c,.7),[(R_*math.cos(a),15,1.6+R_*math.sin(a)) for a in [k/16*math.pi for k in range(17)]],[.23]*17)
    [star(x,8,z,.16,'#FFE98A') for x,z in((-2.2,5.6),(2.3,6.0),(.2,7.0),(-1.0,4.4),(1.4,4.6))]; cloud(-3.2,13,2.2,1.2); cloud(3.3,13,2.2,1.2)
PLACES=dict(meadow=meadow,beach=beach,snow=snow,night=night,bedroom=bedroom,bathroom=bathroom,classroom=classroom,jungle=jungle,farm=farm,space=space,underwater=underwater,rainbow=rainbow)
