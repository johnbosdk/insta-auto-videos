"""catalogue.py [place..]: one picture of every place with one or two friends -> cat/<place>.png"""
from stage import *
CAST=dict(meadow='chintu tara',beach='riya dadi',snow='sheru chunmun',night='mini golu',bedroom='natkhat chatur',bathroom='gauri rui',classroom='teacher kabir',jungle='bagha totu',farm='kisan murgi',space='chunmun mini',underwater='pipu batku',rainbow='chatur gauri',
 village='maa hiru',city='papa aarav',market='halwai zoya',river='dada moti',harbour='pipu koko',park='kabir pinku',station='aarav bholu',desert='zebu chuhu',mountain='ullu moti',kitchen='maa halwai',autumn='hiru ullu',palace='zoya chunmun',rainy='batku totu',living='papa tara',
 reading='teacher ullu',checkup='doctor bholu',playground='kabir jirafi',sunflowers='zoya bhanwra',falls='hiru mor',isle='octo kekda',camp='aarav chatur',mela='riya hippo',polar='pipu golu',candy='pari tara',dinoland='dino dragu',rooftop='chintu chidiya',toyroom='robo mini',stage_show='gulabo ghodu',fairywood='titli jinni',works='papa kachhua')
os.makedirs('cat',exist_ok=True)
for n in (sys.argv[1:] or list(PLACES)):
    a,b=CAST[n].split(); setup(360,640,14); PLACES[n](); A_=friend(a); B_=friend(b); setk(A_,(-.85,-.1,0),rz=.12,armL=(-.62,-.1,1.7),op=.8,s=SIZE.get(a,1)*.92); setk(B_,(.85,-.1,0),rz=-.12,op=.8,s=SIZE.get(b,1)*.92)
    cam((0,-9.8,1.75),(0,0,1.75),50,4); shot(os.path.abspath(f'cat/{n}.png')); print('OK',n,flush=True)
