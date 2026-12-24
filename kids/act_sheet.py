"""act_sheet.py stills | act_sheet.py faces | act_sheet.py clip : check actions and faces -> cat/acts.jpg, cat/looks.jpg, cat/clip/"""
from acts import *; from PIL import Image
os.makedirs('cat/clip',exist_ok=True); BG=['#FFD9A0','#BFE8D8','#CFE0FF','#FFD0DC','#E4D4FF']; mode=sys.argv[1]
def scene(k,n,who,z=1.3,lens=62,sx=1,q=250):
    setup(q,q,12); sky(*[BG[k%5]]*3,.9); light(p=2.4); flat(BG[k%5]); p=friend(who); cam((0,-9,z+.25),(0,0,z),lens); return p
if mode=='stills':
    W_=['sheru','chintu','tara','golu','chunmun','kabir','moti','zoya']; ims=[]
    for k,a in enumerate(ACTIONS):
        p=scene(k,a,W_[k%8]); t={'walk':.17,'run':.1,'march':.17,'jump':.37,'dance':.25,'namaste':.4,'give':.7,'pick':.75,'yawn':1.1,'eat':.28,'swim':.2,'drink':.8,'sit':.5}.get(a,.35); act(p,a,t,(1.1 if a=='sleep' else 0,0,0),rz=.9 if a in('walk','run','march','tiptoe') else -.9 if a in('pick','swim','fly') else 0); f=os.path.abspath('cat/t.png'); shot(f); ims.append(Image.open(f).convert('RGB').copy())
else:
    ims=[]; W_=['chintu','sheru','tara','golu']
    for k,a in enumerate(FACES*2): p=scene(k,a,W_[(k//3)%4] if k<12 else ['mini','dadi','totu','bholu'][(k//3)%4],2.0,125); setk(p,(0,0,0),face=a,ft=.4); f=os.path.abspath('cat/t.png'); shot(f); ims.append(Image.open(f).convert('RGB').copy())
S=Image.new('RGB',(2000,-(-len(ims)//8)*250),'#FFF7E8'); [S.paste(i,(k%8*250,k//8*250)) for k,i in enumerate(ims)]; S.save('cat/'+('acts' if mode=='stills' else 'looks')+'.jpg',quality=92); print('done',len(ims))
