"""faces.py: a close look at every friend's face, faces.py a,b,c shows only those; a second word = who blinks -> cat/faces.jpg"""
from stage import *; from PIL import Image
os.makedirs('cat',exist_ok=True); L=[x for x in (sys.argv[1].split(',') if len(sys.argv)>1 else ['pihu','gappu']+NAMES)]; BG=['#FFD9A0','#BFE8D8','#CFE0FF','#FFD0DC','#E4D4FF']; ims=[]
for k,n in enumerate(L):
    setup(270,270,14); sky(*[BG[k%5]]*3,.9); light(p=2.4)
    p=pihu(open_=.8) if n=='pihu' else gappu() if n=='gappu' else friend(n); z=1.98 if n!='gappu' else 1.35; y=0
    if n in EYES: setk(p,(0,0,0),op=.8,bl=.12 if n==(sys.argv+['',''])[2] else 1)
    cam((0,-9,z),(0,0,z),105 if n!='gappu' else 85); f=os.path.abspath(f'cat/f{k}.png'); shot(f); ims.append(Image.open(f).convert('RGB')); print('OK',n,flush=True)
S=Image.new('RGB',(6*270,-(-len(ims)//6)*270))
for k,i in enumerate(ims): S.paste(i,(k%6*270,k//6*270))
S.save('cat/faces.jpg',quality=92)
