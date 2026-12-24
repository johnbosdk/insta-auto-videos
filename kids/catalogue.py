"""catalogue.py [place..]: one picture of every place with two different friends -> cat/*.png"""
import sys,os; from stage import *
os.makedirs('cat',exist_ok=True); P=list(PLACES); N=NAMES; pick=sys.argv[1:] or P
for n in pick:
    i=P.index(n); setup(360,640,14); PLACES[n](); a=friend(N[(2*i)%len(N)]); b=friend(N[(2*i+1)%len(N)])
    setk(a,(-.82,-.1,0),rz=.12,armL=(-.62,-.1,1.7),armR=(.5,-.25,1.0),op=.8); setk(b,(.82,-.1,0),rz=-.12,op=.8,s=.96)
    cam((0,-9.5,1.75),(0,0,1.62),50,3.5); shot(os.path.abspath(f'cat/{n}.png')); print('OK',n,N[(2*i)%len(N)],N[(2*i+1)%len(N)],flush=True)
