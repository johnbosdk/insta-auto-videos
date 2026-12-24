"""thing_sheet.py [name,name]: a small picture of any thing, friend or costume, framed to fit -> cat/things.jpg"""
from stage import *; import sys,os; from PIL import Image
os.makedirs('cat',exist_ok=True); L=sys.argv[1].split(',') if len(sys.argv)>1 else list(THINGS); Z=int((sys.argv+['','',''])[2] or 200); BG=['#FFD9A0','#BFE8D8','#CFE0FF','#FFD0DC','#E4D4FF']; ims=[]
for k,n in enumerate(L):
    try:
        setup(Z,Z,12); sky(*[BG[k%5]]*3,.9); light(p=2.4); (dress(*n.split(':')) if ':' in n else friend(n) if n in NAMES else (lambda q:wear(q,n))(friend('chintu')) if n in COSTUMES else THINGS[n]((0,0,0))); cast.C.view_layer.update(); dg=cast.C.evaluated_depsgraph_get(); P=[o.matrix_world@Vector(c) for o in bpy.data.objects if o.type in('MESH','CURVE') and not o.hide_render for c in o.evaluated_get(dg).bound_box]
        lo=[min(p[i] for p in P) for i in range(3)]; hi=[max(p[i] for p in P) for i in range(3)]; c=[(a+b)/2 for a,b in zip(lo,hi)]; w=max(hi[0]-lo[0],hi[2]-lo[2])*1.18+(hi[1]-lo[1])*.15; d=w*50/36*1.0+(hi[1]-lo[1])/2; cam((c[0]+d*(.2 if not n.startswith(('letter','pair')) else .1),c[1]-d,c[2]+d*(.16 if not n.startswith(('letter','pair')) else .06)),c,50); f=os.path.abspath('cat/t.png'); shot(f); ims.append(Image.open(f).convert('RGB').copy())
    except Exception as e: print('ERR',n,repr(e),flush=True); ims.append(Image.new('RGB',(Z,Z),'red'))
C_=2000//Z; S=Image.new('RGB',(C_*Z,-(-len(ims)//C_)*Z),'#FFF7E8'); [S.paste(i,(k%C_*Z,k//C_*Z)) for k,i in enumerate(ims)]; S.save('cat/things.jpg',quality=92); print('done',len(ims))
