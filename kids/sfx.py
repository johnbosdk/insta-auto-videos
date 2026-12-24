"""sfx('jump/spring') -> one sound effect as numbers for add() in a story's sound.py. Free for commercial use, no credit needed. All 922 names: ../assets/sfx-catalogue.txt"""
import subprocess,tempfile,os,numpy as np
SR=48000
def sfx(name,secs=None):
    """peak 0.6; use add(sfx(..),time,.15 to .5). secs cuts a long one short with a soft end"""
    f=os.path.join(tempfile.mkdtemp(),'s.wav'); r=subprocess.run(['earshot','make',name,'-o',f],capture_output=True,text=True)
    if not os.path.exists(f): raise SystemExit(f'no sound {name}: {(r.stdout+r.stderr)[-200:]}')
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,*(['-t',str(secs)] if secs else []),'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True).stdout,np.float32).copy(); a*=.6/max(1e-6,np.abs(a).max()); m=min(len(a),SR//12); a[-m:]*=np.linspace(1,0,m); return a
