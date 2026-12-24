"""Nanhe Munne Bacche: original characters. Pihu (girl), Gappu (baby elephant), Mithu (parrot). They face -Y."""
import bpy, math, random
from mathutils import Vector, Euler
C=bpy.context
def lin(h):
    h=h.lstrip('#'); v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]
MATS={}
def M(h,rough=.55,coat=0,sss=0):
    k=(h,rough,coat,sss)
    if k in MATS: return MATS[k]
    m=bpy.data.materials.new(h); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*lin(h),1); b.inputs["Roughness"].default_value=rough
    b.inputs["Coat Weight"].default_value=coat; b.inputs["Coat Roughness"].default_value=.08
    MATS[k]=m; return m
def fin(o,m,parent=None):
    for p in o.data.polygons: p.use_smooth=True
    o.data.materials.clear(); o.data.materials.append(m)
    if parent: o.parent=parent
    return o
def ell(m,loc,s,rot=(0,0,0),parent=None,seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=loc,rotation=rot)
    o=C.object; o.scale=s if hasattr(s,'__len__') else (s,)*3; return fin(o,m,parent)
def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None); C.collection.objects.link(o); o.location=loc; o.parent=parent; return o
def tube(m,pts,radii,parent=None,res=10):
    cu=bpy.data.curves.new("t","CURVE"); cu.dimensions="3D"; cu.bevel_depth=1; cu.bevel_resolution=res; cu.use_fill_caps=True; cu.resolution_u=10
    sp=cu.splines.new("NURBS"); sp.points.add(len(pts)-1); sp.use_endpoint_u=True; sp.order_u=min(4,len(pts))
    for p,q,r in zip(sp.points,pts,radii): p.co=(*q,1); p.radius=r
    o=bpy.data.objects.new("t",cu); C.collection.objects.link(o); cu.materials.append(m); o.parent=parent; return o
def blob(m,parts,parent=None,vox=.035,smooth=8):
    """clay: merge ellipsoids (loc,scale,rot) into one soft skin"""
    obs=[]
    for loc,s,*r in parts:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc,rotation=r[0] if r else (0,0,0))
        C.object.scale=s if hasattr(s,'__len__') else (s,)*3; obs.append(C.object)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    C.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=C.object; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    r=o.modifiers.new("r","REMESH"); r.mode="VOXEL"; r.voxel_size=vox; r.use_smooth_shade=True
    s=o.modifiers.new("s","SMOOTH"); s.factor=.5; s.iterations=smooth
    for md in ("r","s"): bpy.ops.object.modifier_apply(modifier=md)
    return fin(o,m,parent)
def on(c,s,x,z,push=0):
    """point on the front (-Y) of an ellipsoid"""
    k=max(0,1-((x-c[0])/s[0])**2-((z-c[2])/s[2])**2); return (x,c[1]-s[1]*math.sqrt(k)-push,z)
def eye(par,p,r,yaw,iris):
    g=empty("eye",p,par); g.rotation_euler=(0,0,yaw)
    ell(M('#FFFFFF',.25,.6),(0,0,0),(r,r*.42,r*1.18),parent=g)
    ell(M(iris,.25,.8),(0,-r*.2,-r*.04),(r*.74,r*.32,r*.86),parent=g)
    ell(M('#1A1010',.15,1),(0,-r*.3,-r*.04),(r*.5,r*.27,r*.6),parent=g)
    W=glow('#FFFFFF')
    ell(W,(-r*.22,-r*.53,r*.28),(r*.19,r*.08,r*.22),parent=g,seg=16); ell(W,(r*.2,-r*.52,-r*.28),(r*.09,r*.05,r*.1),parent=g,seg=16)
    return g
def blush(par,loc,s,rot,col,k=.38):
    """a soft tint that fades out at its edge, not a painted circle"""
    key='blush'+col+str(k)
    if key not in MATS:
        m=bpy.data.materials.new(key); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*lin(col),1); b.inputs["Roughness"].default_value=.7
        tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeVectorMath"); mp.operation="MULTIPLY"; mp.inputs[1].default_value=(1,0,1); ln=nt.nodes.new("ShaderNodeVectorMath"); ln.operation="LENGTH"; r=nt.nodes.new("ShaderNodeMapRange"); r.interpolation_type="SMOOTHSTEP"
        r.inputs["From Min"].default_value=.95; r.inputs["From Max"].default_value=.0; r.inputs["To Min"].default_value=0; r.inputs["To Max"].default_value=k
        nt.links.new(tc.outputs["Object"],mp.inputs[0]); nt.links.new(mp.outputs[0],ln.inputs[0]); nt.links.new(ln.outputs["Value"],r.inputs["Value"]); nt.links.new(r.outputs[0],b.inputs["Alpha"]); MATS[key]=m
    return ell(MATS[key],loc,s,rot,par)
def glow(h):
    if h+'g' in MATS: return MATS[h+'g']
    m=M(h+'',.31).copy(); b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value=(*lin(h),1); b.inputs["Emission Strength"].default_value=.9
    MATS[h+'g']=m; return m
def clear(g):
    for o in list(g.children):
        clear(o); bpy.data.objects.remove(o,do_unlink=True)
def grin(par,c,s,z,w,open_=0,col='#8C2F2B',mood=1):
    """smile: a soft line, or an open mouth with a tongue"""
    if open_:
        def patch(m,top,bot,push,wd):
            N,K=20,8; v=[];f=[]
            for a in range(N+1):
                t=-1+2*a/N
                for b in range(K+1):
                    k=b/K; x=c[0]+wd*t; zz=(1-k)*top(t)+k*bot(t); v.append(on(c,s,x,zz,push+.006*math.sin(math.pi*k)))
            for a in range(N):
                for b in range(K): q=a*(K+1)+b; f.append((q,q+1,q+K+2,q+K+1))
            me=bpy.data.meshes.new("mouth"); me.from_pydata(v,[],f); o=bpy.data.objects.new("mouth",me); C.collection.objects.link(o); fin(o,m,par)
        tp=lambda t: z+w*.34*mood*t*t; dp=w*1.15*open_
        bt=lambda t: tp(t)-dp*math.sqrt(max(0,1-t*t))
        patch(M('#6E1A24',.5),tp,bt,.012,w)
        patch(M('#FFFFFF',.35),lambda t:tp(t*.8)-.004,lambda t:max(bt(t*.8),tp(t*.8)-min(.045,dp*.3)*math.sqrt(max(0,1-t**4))),.02,w*.8)
        if open_>.45: patch(M('#F2808A',.4),lambda t:bt(0)+dp*.36*math.sqrt(max(0,1-t*t))+.008,lambda t:max(bt(0)+.008+dp*.16*t*t,bt(t*.45)+.008),.02,w*.45)
        P=[on(c,s,c[0]+w*t,tp(t),.014) for t in (-1.06,-.6,-.2,.2,.6,1.06)]; tube(M(col,.5),P,[.013]*6,par)
    else:
        P=[on(c,s,c[0]+w*t,z+w*.42*mood*t*t,.004) for t in (-1,-.6,-.2,.2,.6,1)]
        tube(M(col,.5),P,[.012,.021,.024,.024,.021,.012],par)

def pihu_arms(R,armL,armR):
    skin=M('#D99A6C',.55); dress=M('#FFC21F',.7)
    for sx,h in((-1,armL),(1,armR)):
        sh=(sx*.22,0,1.32); mid=((sh[0]+h[0])/2+sx*.05,(sh[1]+h[1])/2+.02,(sh[2]+h[2])/2-.03)
        tube(skin,[sh,mid,h],[.085,.078,.07],R); ell(dress,(sx*.25,0,1.33),(.145,.14,.13),parent=R)
        hv=Vector(h); d=(hv-Vector(mid)).normalized(); ell(skin,hv+d*.05,(.098,.088,.1),parent=R); ell(skin,hv+d*.05+Vector((-sx*.07,-.05,.03)),(.04,.04,.055),parent=R)
def pihu(loc=(0,0,0),open_=0,armL=(-.62,-.12,1.02),armR=(.62,-.12,1.02),head=(0,0,0)):
    R=empty("Pihu",loc); skin=M('#D99A6C',.55); hair=M('#2B1A16',.42,.25); dress=M('#FFC21F',.7); trim=M('#F0592B',.65); pink=M('#EC3F7A',.45,.2)
    # legs, shoes, frock
    for x in(-.17,.17):
        tube(skin,[(x,0,.7),(x,0,.4),(x,0,.14)],[.1,.09,.085],R); ell(M('#FFFFFF',.7),(x,0,.17),(.105,.105,.07),parent=R); ell(pink,(x,-.06,.08),(.13,.2,.095),parent=R)
    pr=[(.0,1.42),(.17,1.42),(.23,1.33),(.25,1.18),(.27,1.05),(.36,.85),(.47,.64),(.5,.56),(.47,.54),(0,.58)]
    lathe(dress,pr,R); 
    n=26
    for i in range(n):
        a=i/n*2*math.pi; ell(trim,(.485*math.cos(a),.485*math.sin(a),.57),(.068,.068,.055),parent=R,seg=16)
    lathe(trim,[(.262,1.0),(.29,1.03),(.29,1.09),(.258,1.12)],R)
    for x,z in((-.2,.8),(.02,.76),(.24,.8),(-.09,.68),(.15,.67)):
        r=.27+(1.05-z)*.43; y=-math.sqrt(max(0,r*r-x*x)); ell(M('#FFF6E0',.6),(x,y,z),.032,parent=R,seg=16)
    AG=empty('arms',(0,0,0),R); pihu_arms(AG,armL,armR)
    tube(skin,[(0,0,1.36),(0,0,1.6)],[.13,.13],R)
    # head
    H=empty("PihuHead",(0,0,1.42),R); H.rotation_euler=head
    c=(0,0,.62); s=(.6,.53,.56)
    blob(skin,[(c,s),((-.27,-.17,.42),(.3,.3,.25)),((.27,-.17,.42),(.3,.3,.25)),((0,-.12,.25),(.24,.26,.17)),((-.6,.02,.55),(.09,.07,.13)),((.6,.02,.55),(.09,.07,.13))],H)
    # hair: cap, parted fringe, two bouncy ponytails
    cap=blob(hair,[((0,.11,.72),(.67,.57,.6)),((0,.28,.48),(.58,.38,.42))],H,.03,24)
    cut=ell(hair,(0,-.62,.40),(.6,.62,.53),parent=H); b=cap.modifiers.new("b","BOOLEAN"); b.object=cut; b.operation="DIFFERENCE"; cut.hide_render=True; cut.display_type="WIRE"
    for sx in(-1,1):
        tube(hair,[(sx*.02,-.47,1.17),(sx*.2,-.6,1.06),(sx*.42,-.5,.9),(sx*.6,-.25,.7),(sx*.63,-.1,.52)],[.05,.115,.12,.09,.03],H)
        ell(pink,(sx*.67,.1,.98),(.11,.11,.11),parent=H)
        for a in(-1,1): ell(pink,(sx*.7,-.02,.98+a*.12),(.07,.075,.125),(0,a*sx*.5,0),H)
        blob(hair,[((sx*.86,.12,.92),(.19,.18,.2)),((sx*.97,.12,.7),(.2,.19,.24)),((sx*.97,.12,.46),(.14,.13,.2)),((sx*.93,.1,.29),(.06,.06,.12))],H)
    E_=[]
    for sx in(-1,1):
        E_.append(eye(H,(sx*.225,-.535,.63),.135,sx*.32,'#6B3A1E'))
        tube(hair,[(sx*.14,-.585,.86),(sx*.23,-.6,.905),(sx*.34,-.53,.845)],[.012,.02,.01],H).name='brow'
        for k,dz in((0,.03),(1,.09)): tube(hair,[(sx*(.33+.01*k),-.515,.68+dz),(sx*(.385+.01*k),-.49,.705+dz*1.2),(sx*(.41+.01*k),-.475,.74+dz*1.2)],[.016,.012,.004],H)
        blush(H,(sx*.37,-.435,.43),(.15,.035,.11),(0,0,sx*.62),'#E0785A')
    ell(M('#D08C5E',.5),(0,-.575,.5),(.052,.045,.04),parent=H)
    MG=empty('mouth',(0,0,0),H); grin(MG,(0,-.05,.42),(.5,.52,.4),.36,.17,open_)
    return dict(R=R,H=H,arms=AG,mouth=MG,eyes=E_)
def lathe(m,pr,parent,n=56):
    v=[];f=[]
    for r,z in pr: v+=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for i in range(n)]
    for j in range(len(pr)-1):
        for i in range(n): a=j*n+i;b=j*n+(i+1)%n; f.append((a,b,b+n,a+n))
    me=bpy.data.meshes.new("l"); me.from_pydata(v,[],f); o=bpy.data.objects.new("l",me); C.collection.objects.link(o)
    s=o.modifiers.new("s","SUBSURF"); s.levels=s.render_levels=1; return fin(o,m,parent)

def gappu_trunk(H,T):
    sk=M('#8FB4DC',.6); inn=M('#F5A9B8',.65); n=len(T); tube(sk,T,[.17-.085*i/(n-1) for i in range(n)],H); ell(inn,Vector(T[-1]),(.06,.06,.03),parent=H,seg=20)
def gappu(loc=(0,0,0),open_=1,trunk=None,ears=0,head=(0,0,0)):
    R=empty("Gappu",loc); sk=M('#8FB4DC',.6); inn=M('#F5A9B8',.65); nail=M('#FFF3E3',.4)
    blob(sk,[((0,.35,.72),(.56,.62,.52)),((0,.0,.72),(.44,.4,.44))]+[((x,y,.3),(.2,.2,.32)) for x in(-.3,.3) for y in(0,.68)],R,.045,6)
    for x in(-.3,.3):
        for y in(0,.68):
            lathe(sk,[(0,.0),(.2,.0),(.23,.04),(.22,.12),(.19,.3)],R).location=(x,y,0)
            for a in(-.5,0,.5): ell(nail,(x+.215*math.sin(a),y-.215*math.cos(a),.06),(.05,.035,.05),(0,0,a),R,16)
    tube(sk,[(0,.93,.9),(0,1.1,.8),(.05,1.18,.58)],[.05,.035,.03],R); ell(M('#5678A8',.7),(.06,1.18,.52),(.06,.05,.1),parent=R)
    H=empty("GappuHead",(0,-.22,.98),R); H.rotation_euler=head
    blob(sk,[((0,0,.3),(.55,.47,.5)),((-.26,-.2,.12),(.27,.25,.23)),((.26,-.2,.12),(.27,.25,.23)),((0,-.02,.62),(.3,.28,.24))],H,.04,8)
    E_=[];EA=[]
    for sx in(-1,1):
        E=empty("ear",(sx*.42,.08,.36),H); E.rotation_euler=(0,0,sx*(-.35+ears)); EA.append(E)
        blob(sk,[((sx*.36,0,.06),(.42,.075,.42)),((sx*.3,0,-.2),(.3,.075,.3))],E,.022,30)
        blob(inn,[((sx*.37,-.055,.05),(.31,.05,.31)),((sx*.31,-.05,-.18),(.2,.05,.21))],E,.018,25)
        E_.append(eye(H,(sx*.235,-.425,.36),.125,sx*.36,'#3E6FB5'))
        tube(M('#5678A8',.6),[(sx*.16,-.415,.6),(sx*.24,-.425,.65),(sx*.34,-.35,.585)],[.012,.024,.012],H)
        blush(H,(sx*.38,-.365,.14),(.14,.035,.1),(0,0,sx*.75),'#C9A0D0')
    T=trunk or [(0,-.38,.24),(0,-.62,.2),(.05,-.82,.1),(.2,-.98,.06),(.42,-1.0,.16),(.5,-.98,.36)]
    TG=empty('trunk',(0,0,0),H); gappu_trunk(TG,T)
    MG=empty('mouth',(0,0,0),H); grin(MG,(0,-.1,.12),(.5,.36,.3),.0,.22,open_*.6,'#5678A8')
    # little curl of hair
    for a in(-.09,0,.09): tube(M('#5678A8',.6),[(a*.5,-.02,.82),(a,-.03,.94),(a*2.1,-.09,.99)],[.03,.022,.008],H)
    return dict(R=R,H=H,trunk=TG,mouth=MG,eyes=E_,ears=EA)

def mithu_beak(H,open_):
    tube(M('#F0432F',.3,.4),[(0,-.22,-.03-.03*open_),(0,-.31,-.055-.1*open_),(0,-.345,-.06-.13*open_)],[.055,.045,.012],H)
    if open_>.15: ell(M('#6E1A24',.5),(0,-.3,-.03-.05*open_),(.05,.05,.02+.04*open_),parent=H,seg=16)
def mithu(loc=(0,0,0),wing=.15,open_=0,head=(0,0,0),s=1):
    R=empty("Mithu",loc); R.scale=(s,)*3; g=M('#35B44A',.6); lg=M('#A9E05A',.65); red=M('#F0432F',.3,.4); bl=M('#1E8FD6',.6); ye=M('#FFD23B',.6)
    blob(g,[((0,.02,.42),(.29,.27,.34)),((0,-.0,.75),(.27,.25,.25))],R,.025,6)
    blob(lg,[((0,-.075,.38),(.21,.21,.26))],R,.025,3)
    E_=[];W_=[]
    H=empty("MithuHead",(0,0,.72),R); H.rotation_euler=head
    ell(g,(0,-.01,.08),(.31,.285,.285),parent=H)
    tube(M('#FF6FA0',.6),[(.275*math.cos(a),-.0+.265*math.sin(a),-.13) for a in [i/14*2*math.pi for i in range(15)]],[.034]*15,H)
    for sx in(-1,1):
        ell(M('#FFFFFF',.6),(sx*.135,-.215,.12),(.115,.06,.125),(0,0,sx*.55),H); E_.append(eye(H,(sx*.14,-.26,.12),.078,sx*.5,'#C96A12'))
    tube(red,[(0,-.24,.06),(0,-.37,.075),(0,-.43,-.01),(0,-.4,-.1)],[.085,.078,.05,.008],H); BG=empty('beak',(0,0,0),H); mithu_beak(BG,open_)
    for a,cx in((-.5,ye),(0,red),(.5,ye)): tube(cx,[(a*.1,.02,.33),(a*.2,.03,.47),(a*.4,.1,.56)],[.035,.04,.008],H)
    for sx in(-1,1):
        W=empty("wing",(sx*.25,.03,.6),R); W.rotation_euler=(0,-sx*wing,0); W_.append(W)
        for m,l,o in((g,.42,0),(bl,.38,.035),(ye,.28,-.03)):
            ell(m,(sx*(.045+max(0,-o)*1.0),.02+o,-l*.42),(.075,.16-abs(o),l*.52),(0.12,0,0),W)
        tube(M('#F39A2B',.5),[(sx*.1,-.02,.13),(sx*.1,-.04,.03)],[.03,.028],R)
        for a in(-.6,0,.6): ell(M('#F39A2B',.5),(sx*.1+.07*math.sin(a),-.04-.07*math.cos(a),.025),(.026,.07,.025),(0,0,a),R,16)
    for x,m in((-.07,bl),(.07,bl),(0,red)): tube(m,[(x,.2,.2),(x*1.5,.42,.05),(x*2,.62,-.02+.06)],[.06,.06,.02],R)
    return dict(R=R,H=H,beak=BG,eyes=E_,wings=W_)

def mango(loc,s=1,parent=None):
    g=empty("mango",loc,parent); g.scale=(s,)*3
    m=M('#FFB01F',.35,.3).copy(); nt=m.node_tree;b=nt.nodes["Principled BSDF"]; tc=nt.nodes.new("ShaderNodeTexCoord"); sp=nt.nodes.new("ShaderNodeSeparateXYZ"); r=nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"],sp.inputs[0]); nt.links.new(sp.outputs["Z"],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs["Base Color"])
    r.color_ramp.elements[0].color=(*lin('#FFC22A'),1); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].color=(*lin('#F2622E'),1); r.color_ramp.elements[1].position=.95
    blob(m,[((0,0,0),(.17,.15,.2)),((.05,0,-.1),(.12,.11,.12))],g,.02,5)
    tube(M('#6B4423'),[(0,0,.18),(.01,0,.25)],[.015,.013],g); l=ell(M('#4DB84A',.5),(.09,0,.25),(.1,.035,.015),(0,-.3,0),g,20); return g

def world(tree=True):
    sc=C.scene; w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes["Background"]
    tc=nt.nodes.new("ShaderNodeTexCoord"); sp=nt.nodes.new("ShaderNodeSeparateXYZ"); r=nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"],sp.inputs[0]); nt.links.new(sp.outputs["Z"],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs["Color"])
    e=r.color_ramp.elements; e[0].position=0; e[0].color=(*lin('#DDF4FF'),1); e[1].position=.55; e[1].color=(*lin('#3FA9F5'),1); x=e.new(.16); x.color=(*lin('#7CCBF7'),1)
    bg.inputs["Strength"].default_value=.75
    def lamp(k,loc,p,col,size,look=(0,0,1)):
        l=bpy.data.lights.new("l",k); l.energy=p; l.color=lin(col); o=bpy.data.objects.new("l",l); C.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
        if k=="SUN": l.angle=.12
        else: l.size=size
    lamp("SUN",(-4,-5,7),3.0,'#FFEBCB',0); lamp("AREA",(4,-5,3),130,'#FFDCE6',4); lamp("AREA",(1.5,5,5),260,'#FFF3D0',3)
    gr=M('#7CCB4E',.9); ell(gr,(0,1,-20.0),(34,34,20),seg=160)
    for x,y,s,h in((-9,20,9,'#8ED75E'),(8,24,11,'#A5E071'),(-1,32,14,'#BCE88B')): ell(M(h,.95),(x,y,-3.2),(s,s*.7,5.2+s*.12))
    random.seed(4)
    for i in range(60):
        x=random.uniform(-4.5,4.5); y=random.uniform(-1.5,7)
        if abs(x)<1.9 and y<1.8: continue
        z=-20+20*math.sqrt(max(0,1-(x/34)**2-((y-1)/34)**2)); h=random.choice(['#FFFFFF','#FF7FA8','#FFD23B','#B98CF0'])
        tube(M('#3E9A3A'),[(x,y,z),(x,y,z+.2)],[.014,.012]); 
        for k in range(5): a=k*1.2566; ell(M(h,.7),(x+.055*math.cos(a),y-.01,z+.22+.055*math.sin(a)),(.036,.018,.036),seg=12)
        ell(M('#FFB01F' if h!='#FFD23B' else '#F0592B'),(x,y-.02,z+.22),.028,seg=12)
    for x,y,z,s in((-3.4,15,7.2,1.1),(3.6,17,9.4,1.3),(5.2,20,5.2,.8)):
        blob(M('#FFFFFF',1),[((x,y,z),(1.1*s,.6*s,.55*s)),((x-.9*s,y,z-.15*s),(.7*s,.5*s,.4*s)),((x+.95*s,y,z-.12*s),(.75*s,.5*s,.42*s)),((x+.25*s,y,z+.35*s),(.6*s,.45*s,.5*s))],None,.12,6)
    if tree:
        T=empty("tree",(-2.9,4.2,0)); tube(M('#8A5A36',.9),[(0,0,-.3),(.05,0,1.2),(-.05,0,2.4),(.1,0,3.4)],[.5,.34,.3,.25],T)
        for i,(x,y,z,s) in enumerate(((0,0,4.2,1.5),(-1.2,.1,3.8,1.1),(1.25,-.1,3.7,1.15),(.5,-.3,5.1,1.1),(-.7,0,4.9,1.0))): blob(M(['#3FA64B','#4DB84A','#58C355'][i%3],.9),[((x+random.uniform(-.7,.7)*s,y+random.uniform(-.6,.1)*s,z+random.uniform(-.5,.6)*s),s*random.uniform(.34,.5)) for _ in range(16)]+[((x,y,z),s*.8)],T,.09,5)
        for x,y,z in((-.9,-1.0,3.0),(.55,-1.25,3.15),(1.7,-1.1,3.0),(0,-1.6,4.0),(1.1,-1.35,4.3)): mango((x,y,z),1.3,T)
def setup(w=720,h=1280,samples=40):
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear(); global C; C=bpy.context
    sc=C.scene; sc.render.engine="CYCLES"; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.use_adaptive_sampling=True
    sc.render.resolution_x,sc.render.resolution_y=w,h; sc.view_settings.view_transform="Khronos PBR Neutral"; sc.view_settings.exposure=.22
    return sc
def cam(loc,look,lens,fstop=None):
    c=bpy.data.cameras.new("c"); c.lens=lens; o=bpy.data.objects.new("c",c); C.collection.objects.link(o); o.location=loc; d=Vector(look)-Vector(loc); o.rotation_euler=d.to_track_quat("-Z","Y").to_euler(); C.scene.camera=o
    if fstop: c.dof.use_dof=True; c.dof.focus_distance=d.length; c.dof.aperture_fstop=fstop
    return o
def shot(p): C.scene.render.image_settings.file_format="PNG"; C.scene.render.filepath=p; bpy.ops.render.render(write_still=True)

def half(loc=(0,0,0)):
    g=mango(loc); g.scale=(1,.55,1); f=blob(M('#FFD75A',.4),[((0,-.1,0),(.145,.07,.17)),((.045,-.09,-.09),(.1,.06,.1))],g,.02,5); return g
