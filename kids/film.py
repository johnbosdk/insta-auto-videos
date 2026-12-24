"""film.py STORY stills [scene..] | film.py STORY render SCENE PART PARTS (run inside kids/)"""
import importlib
from stage import *
load(sys.argv[1]); _s=importlib.import_module(f'stories.{sys.argv[1]}.story'); SCN=_s.SCN
PLACE=lambda i:PLACES[_s.PLACE[i] if isinstance(getattr(_s,'PLACE','meadow'),(list,tuple)) else getattr(_s,'PLACE','meadow')]()
def build(i,samples):
    sc=setup(W,H_,samples); PLACE(i); base=set(bpy.data.objects); up=SCN[i](); sc.render.use_persistent_data=True
    sc.cycles.max_bounces=3; sc.cycles.diffuse_bounces=1; sc.cycles.denoising_quality="BALANCED"; return sc,base,up
if __name__=="__main__":
    mode=sys.argv[2]
    if mode=="stills":
        for i in (map(int,sys.argv[3:]) if sys.argv[3:] else range(len(TL))):
            sc,_,up=build(i,8); sc.render.resolution_percentage=50
            for n,f in enumerate((.12,.45,.88)): up(TL[i]['dur']*f); shot(f'{HERE}/st/{i}-{n}.png')
    else:
        import time
        i,part,parts=map(int,sys.argv[3:6]); d=f'{HERE}/fr/{i}'; os.makedirs(d,exist_ok=True); N=round(TL[i]['dur']*FPS)
        sc,base,up=build(i,32); up(0); hid=[o for o in bpy.data.objects if o not in base and o.type!="CAMERA"]
        if part==0:
            for o in hid: o.hide_render=True
            shot(f'{d}/plate.png')
        sc,base,up=build(i,getattr(_s,'SAMPLES',8))
        for n in range(part,N,parts):
            t0=time.time(); up(n/FPS); bpy.context.view_layer.update(); xs=[];ys=[]
            for o in bpy.data.objects:
                if o in base or o.type not in("MESH","CURVE") or o.hide_render: continue
                for c in o.bound_box:
                    q=o.matrix_world@Vector(c)
                    for pt in (q,Vector((q.x+.57*max(q.z,0),q.y+.7*max(q.z,0),0))): v=w2c(sc,sc.camera,pt); xs.append(v.x); ys.append(v.y)
            cl=lambda v:min(1,max(0,v)); r=sc.render; r.use_border=True; r.use_crop_to_border=False
            r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=cl(min(xs)-.03),cl(max(xs)+.03),cl(min(ys)-.02),cl(max(ys)+.02)
            r.image_settings.color_mode="RGBA"; shot(f'{d}/{n:03d}.png'); print("F",i,n,N,round(time.time()-t0,1),flush=True)
