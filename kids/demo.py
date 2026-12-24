"""demo.py PART PARTS: a short clip that shows actions and faces in motion -> cat/clip/"""
from acts import *
os.makedirs('cat/clip',exist_ok=True); a,b=int(sys.argv[1]),int(sys.argv[2]); F_=12; N=int(15*F_)
sc=setup(360,450,7); park(); sc.render.use_persistent_data=True; sc.cycles.max_bounces=3; sc.cycles.diffuse_bounces=1; sc.render.image_settings.color_mode='RGB'
P=friend('sheru'); Q=friend('chintu'); cam((0,-9.8,1.75),(0,0,1.45),50,4); Z=zzz((-1.55,-.5,1.1),0)
ZL=[c for o in bpy.data.objects if o.name.startswith('letter') and o.type=='EMPTY' for c in o.children]
def up(t):
    A=(-.85,-.1,0); B=(.85,-.1,0)
    if t<2: l,rz,on_=go((-3.2,-.1,0),A,t,0,1.9); act(P,'walk' if on_ else 'stand',t,l,rz,bl=blink(t,1))
    elif t<3.4: act(P,'wave',t-2,A,.15,bl=blink(t,1),op=.6)
    elif t<5: act(P,'jump',t-3.4,A,.15,op=.8)
    elif t<7: act(P,'dance',t-5,A,.1,op=.5,bl=blink(t,1))
    elif t<8.5: act(P,'laugh',t-7,A,.2)
    elif t<10: act(P,'eat',t-8.5,A,.1,bl=blink(t,1))
    elif t<12.2: act(P,'yawn',t-10,A,.1)
    else: act(P,'sleep',t-12.2,(-.3,-.35,0))
    if t<2.4: setk(Q,(5,0,-9))
    elif t<3.8: l,rz,on_=go((3.6,-.1,0),B,t,2.4,3.6); act(Q,'run' if on_ else 'stand',t,l,rz,op=.5)
    elif t<5: act(Q,'clap',t-3.8,B,-.15,op=.4)
    elif t<7: act(Q,'dance',t-4.75,B,-.1,op=.5,bl=blink(t,.4))
    elif t<8.5: act(Q,'stand',t,B,-.2,face='surprised',bl=blink(t,.4))
    elif t<10: act(Q,'think',t-8.5,B,-.1,bl=blink(t,.4))
    elif t<12.2: act(Q,'point',t-10,B,-.2,armR=(.5,-.15,.95),armL=(-.8,-.4,1.35),head=(0,0,-.35),bl=blink(t,.4))
    else: act(Q,'sit',t-12.2,(1.15,.2,0),-.35,face='happy',bl=blink(t,.4),head=(.1,0,-.2))
    Z(t)
    for q in ZL: q.hide_render=t<12.6
for n in range(a,N,b): up(n/F_); shot(os.path.abspath(f'cat/clip/{n:03d}.png')); print('F',n,flush=True)
