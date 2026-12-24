"""Festival places. xmas: a snowy blue evening with a big lit tree, warm little houses and a string of lights."""
from places3 import *
def snowhouse(x,y,s,wall,roof,rz=0):
    H=empty('house',(x,y,gz(x,y))); H.scale=(s,)*3; H.rotation_euler=(0,0,rz); box(M(wall,.85),(0,0,1.1),(1.15,.9,1.15),parent=H)
    for c,z,k in((roof,0,1),('#FFFFFF',.12,.93)): o=lathe(M(c,.85),[(0,1.5),(.1,1.45),(1.75*k,.08),(1.68*k,-.08),(0,0)],H,4); o.location=(0,0,2.2+z); o.rotation_euler=(0,0,math.pi/4)
    box(M('#B5543C',.9),(.55,.1,3.1),(.17,.17,.5),parent=H); box(M('#FFFFFF',.9),(.55,.1,3.62),(.22,.22,.08),parent=H)
    [(box(M('#FFFFFF',.6),(a,-.9,1.5),(.31,.04,.33),parent=H),box(glow('#FFCF6B'),(a,-.93,1.5),(.25,.04,.27),parent=H,bev=.02),box(M('#FFFFFF',.6),(a,-.97,1.5),(.025,.02,.27),parent=H,bev=.005),box(M('#FFFFFF',.6),(a,-.97,1.5),(.25,.02,.025),parent=H,bev=.005)) for a in(-.62,.62)]
    box(M('#7A4030',.7),(0,-.9,.55),(.27,.06,.56),parent=H); W=[ell(M('#2F8F5B',.9),(.17*math.cos(a),-.99,.82+.17*math.sin(a)),.055,parent=H,seg=12) for a in [i/10*TP for i in range(10)]]; ell(M('#E0302F',.5),(0,-1.03,.65),.05,parent=H,seg=12)
def xmastree(x,y,s=1):
    T=pine(x,y,s*1.55,'#2C8A62','#FFFFFF'); cs=('#FFD23B','#FF5A5A','#5AC8FF','#FF9FE0','#FFFFFF')
    for z,R,n in((.6,1.0,13),(1.35,.8,11),(2.05,.58,8)):
        for j,h in enumerate((.1,.36)):
            r=R-(R-.08)*(h-.05)+.05; m=n-3*j
            for i in range(m): a=(i+.5*j)/m*TP+z; ell(glow(cs[(i+j+int(z*3))%5]),(r*math.cos(a),r*math.sin(a),z+h),.075,parent=T,seg=14)
    q=star(0,-.05,3.3,.3,'#FFE066'); q.parent=T; return T
def lights(z=5.0,y=3.0,x=4.4,n=17,sag=.75):
    P=[(-x+2*x*i/(n-1),y,z-sag*(1-((i/(n-1))*2-1)**2)) for i in range(n)]; tube(M('#33406E',.8),P,[.018]*n)
    [ell(glow(('#FFD23B','#FF6B6B','#7FE08A','#6FC8FF')[i%4]),(p[0],p[1],p[2]-.1),(.075,.075,.1),seg=14) for i,p in enumerate(P)]
def xmas():
    sky('#F3C6DC','#8E8FE0','#3C48A8',.72); light('#FFE9D6',2.9,'#FFE3D8','#FFE0C2',1.25); ground('#EEF2FF',('#C9D3F7','#AEBBEE','#97A6E2'))
    xmastree(-2.35,4.3,1.0); snowhouse(2.75,6.2,1.0,'#F08A6B','#8A3B5E',-.18); snowhouse(-.7,11.5,.95,'#F2C16B','#4A5AA8',.1)
    [pine(a,b,c,'#3A7F8F','#FFFFFF') for a,b,c in((-5.4,9,1.8),(5.6,10,1.9),(1.2,14,1.6))]; lights()
    r=random.Random(4); [star(r.uniform(-8,8),23,r.uniform(8.5,15),r.uniform(.05,.13)) for _ in range(26)]
    [ell(M('#FFFFFF',.9),(a,b,-.05),(c,c*.7,c*.35)) for a,b,c in((-3.0,1.9,.8),(3.1,2.2,.9),(1.7,3.2,.5))]
PLACES['xmas']=xmas
