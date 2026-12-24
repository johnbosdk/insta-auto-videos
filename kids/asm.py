import json,subprocess,sys,os,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,features
assert features.check('raqm'); TL=json.load(open('timeline.json')); F='../assets/fonts/NotoSansDevanagari-ExtraBold.ttf'
W,H=1080,1920
LJ=json.load(open(f'stories/{sys.argv[1]}/lines.json',encoding='utf-8')); TX={k:v['caption'] for k,v in LJ['lines'].items()}; WHO={k:v['who'] for k,v in LJ['lines'].items()}; BIG=LJ['big']
PAL=['#FFE14D','#9ED8FF','#B9F56B','#FFB3D1','#FFC38A']; COL={'n':'#FFFFFF','p':'#FFE14D','g':'#9ED8FF','m':'#B9F56B'}
def cap(k):
    sz=104 if k==BIG else 80
    while True:
        f=ImageFont.truetype(F,sz,layout_engine=ImageFont.Layout.RAQM); L=TX[k].split('\n')
        if max(f.getlength(x) for x in L)<880: break
        sz-=4
    im=Image.new('RGBA',(W,420),(0,0,0,0)); d=ImageDraw.Draw(im); h=int(sz*1.42); y=210-h*len(L)//2+h//2
    for l in L:
        d.text((W//2,y+5),l,font=f,anchor='mm',fill=(30,20,60,150),stroke_width=15,stroke_fill=(30,20,60,110)); d.text((W//2,y),l,font=f,anchor='mm',fill=COL.get(WHO[k],PAL[sum(map(ord,WHO[k]))%len(PAL)]) if k!=BIG else '#FFE14D',stroke_width=12,stroke_fill='#3B2470'); y+=h
    return np.array(im)
def brand():
    f=ImageFont.truetype(F,46,layout_engine=ImageFont.Layout.RAQM); im=Image.new('RGBA',(W,90),(0,0,0,0)); d=ImageDraw.Draw(im); d.text((W//2,45),"नन्हे मुन्ने बच्चे",font=f,anchor='mm',fill='#FFFFFF',stroke_width=7,stroke_fill='#EC3F7A'); return np.array(im)
def over(fr,im,cx,cy,s=1):
    if s!=1: im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    h,w=im.shape[:2]; x,y=int(cx-w/2),int(cy-h/2); x0,y0=max(0,x),max(0,y); x1,y1=min(W,x+w),min(H,y+h); im=im[y0-y:y1-y,x0-x:x1-x]; a=im[...,3:].astype(np.float32)/255; r=fr[y0:y1,x0:x1]; r[:]=(r*(1-a)+im[...,2::-1]*a).astype(np.uint8)
def comp(p,pl):
    im=cv2.imread(p,-1).astype(np.float32); a=(im[...,3]>250).astype(np.uint8); a=np.pad(a,20,mode='edge'); a=cv2.GaussianBlur(cv2.erode(a,np.ones((25,25))).astype(np.float32),(0,0),3)[20:-20,20:-20,None]
    ys=np.where((im[...,3]>250).any(1))[0]; xs=np.where((im[...,3]>250).any(0))[0]; D=np.zeros_like(pl)      # light and shade around the friends fade out beyond the drawn part instead of stopping at a line
    if len(ys):
        y0,y1,x0,x1=ys[0],ys[-1],xs[0],xs[-1]; d=im[...,:3]-pl; soft=lambda r:cv2.GaussianBlur(r,(0,0),30,borderType=cv2.BORDER_REPLICATE)
        fall=lambda n:(lambda q:1-q*q*(3-2*q))(np.minimum(1,np.arange(n)/max(120.,min(n,320))))
        if x0>8: e=soft(np.median(d[y0:y1+1,x0+8:x0+28],1)[None])[0]; D[y0:y1+1,:x0+20]=e[:,None]*fall(x0+20)[::-1][None,:,None]
        if x1<W-9: e=soft(np.median(d[y0:y1+1,x1-27:x1-7],1)[None])[0]; D[y0:y1+1,x1-19:]=e[:,None]*fall(W-x1+19)[None,:,None]
        if y1<H-9: e=np.median(d[y1-27:y1-7],0); e[:x0]=e[x0+20]; e[x1+1:]=e[x1-20]; D[y1-19:]=soft(e[None])[0][None]*fall(H-y1+19)[:,None,None]
    return np.clip((pl+D)*(1-a)+im[...,:3]*a+.5,0,255).astype(np.uint8)
RS=np.random.default_rng(7); FL=[(RS.uniform(0,W),RS.uniform(0,H),RS.uniform(.5,1),RS.uniform(0,6.3)) for _ in range(75)]
def snow(fr,t):
    """soft falling flakes over the picture ("snow":1 in lines.json); t counts through the whole film"""
    a=np.zeros((H//2,W//2),np.uint8)
    for x,y,z,p in FL: cv2.circle(a,(int(((x+26*np.sin(t*1.1*z+p)+14*t*z)%W)*4),int(((y+150*z*t)%H)*4)),int(3.4*z*z*8),int(215*z),-1,cv2.LINE_AA,3)
    a=cv2.resize(cv2.GaussianBlur(a,(0,0),.9),(W,H)).astype(np.float32)[...,None]/255*.85; fr[:]=(fr*(1-a)+255*a).astype(np.uint8)
def scene(i):
    N=round(TL[i]['dur']*24); pl=cv2.imread(f'fr/{i}/plate.png')[...,:3].astype(np.float32); C={k:cap(k) for k in TL[i]['cues']}; B=brand(); T=TL[i]['dur']
    o=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','12288',f'sc{i}.tmp.mp4'],stdin=subprocess.PIPE)
    for n in range(N):
        t=n/24; z=1+.06*(t/T if i%2==0 else 1-t/T); f=comp(f'fr/{i}/{n:03d}.png',pl)
        fr=cv2.warpAffine(f,np.float32([[z,0,W/2*(1-z)],[0,z,H*.45*(1-z)]]),(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
        if LJ.get('snow'): snow(fr,t+sum(x['dur'] for x in TL[:i]))
        act=[k for k,(a,d) in TL[i]['cues'].items() if a-.05<=t]
        if act:
            k=act[-1]; q=t-TL[i]['cues'][k][0]+.05; s=min(1,.6+q*3.2) if q<.16 else 1+.08*np.exp(-9*(q-.16)); over(fr,C[k],W/2,1500,s)
        over(fr,B,W/2,205); o.stdin.write(fr.tobytes())
    o.stdin.close(); assert o.wait()==0; os.rename(f'sc{i}.tmp.mp4',f'sc{i}.mp4'); print('scene',i,N,flush=True)
for i in (map(int,sys.argv[2:]) if sys.argv[2:] else range(len(TL))): scene(i)
