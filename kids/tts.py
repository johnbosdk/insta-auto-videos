"""tts.py STORY: record every line with Amazon Polly, give each character its pitch, then listen back. Writes out/*.wav and out/report.txt"""
import json,os,subprocess,sys,wave,numpy as np,boto3
from faster_whisper import WhisperModel
# who: Polly voice, pitch up in semitones, speed
V={'n':('Kiara',0,.95),'p':('Kajal',2.5,.97),'g':('Arjun',5,.97),'m':('Kajal',4,.97)}
L=json.load(open(f'stories/{sys.argv[1]}/lines.json',encoding='utf-8'))['lines']; os.makedirs('out',exist_ok=True)
p=boto3.client('polly',region_name='us-east-1'); m=WhisperModel('large-v3-turbo',device='cpu',compute_type='int8'); R=[]
for k,l in L.items():
    v,s,t=V[l['who']]
    open('/tmp/a.mp3','wb').write(p.synthesize_speech(Text=l['say'],VoiceId=v,Engine='generative',OutputFormat='mp3',SampleRate='24000',LanguageCode='hi-IN')['AudioStream'].read())
    q='silenceremove=start_periods=1:start_threshold=-45dB'
    subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/a.mp3','-af',f'rubberband=pitch={2**(s/12)}:tempo={t}:formant=shifted,{q},areverse,{q},areverse,loudnorm=I=-16:TP=-2','-ar','48000','-ac','1',f'out/{k}.wav'],check=True)
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'out/{k}.wav','-ar','16000','-f','f32le','-'],capture_output=True).stdout,np.float32)
    R.append(f"{k} {len(a)/16000:.2f}s\n  wrote: {l['say']}\n  heard: {' '.join(x.text for x in m.transcribe(a,language='hi',beam_size=5)[0])}")
open('out/report.txt','w',encoding='utf-8').write('\n'.join(R)); print('\n'.join(R))
