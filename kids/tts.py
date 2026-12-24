"""tts.py STORY: record every line with Amazon Polly, give each character its pitch, then listen back. Writes out/*.wav and out/report.txt"""
import json,os,subprocess,sys,wave,numpy as np,boto3
from faster_whisper import WhisperModel
# who: Polly voice, pitch up in semitones, speed
V={'n':('Kiara',0,.95),'p':('Kajal',2.5,.97),'g':('Arjun',5,.97),'m':('Kajal',4,.97),
 'chintu':('Kajal',3.5,.98),'tara':('Kiara',3,.97),'riya':('Kajal',1.5,.98),'dadi':('Kiara',-1.5,.9),'sheru':('Arjun',4,.97),'chunmun':('Kiara',5,1),'mini':('Kajal',4.5,.97),
 'golu':('Arjun',2,.94),'natkhat':('Arjun',6,1),'chatur':('Kiara',2,.98),'gauri':('Kajal',.5,.94),'rui':('Kiara',4,.95),'bholu':('Arjun',.5,.92),
 'aarav':('Kajal',3,1),'zoya':('Kiara',3.5,1),'kabir':('Arjun',4.5,.99),'maa':('Kajal',0,.96),'papa':('Arjun',-.5,.97),'dada':('Arjun',-1.5,.88),'teacher':('Kiara',.5,.95),'doctor':('Arjun',0,.96),'kisan':('Arjun',-1,.93),'halwai':('Arjun',1,.96),
 'moti':('Arjun',3,1),'bagha':('Arjun',2.5,.95),'chuhu':('Kajal',5,1),'zebu':('Arjun',3.5,.98),'pinku':('Kajal',2,.95),'koko':('Kiara',2.5,.9),'hiru':('Kiara',4.5,.98),'totu':('Arjun',5,.95),'pipu':('Kajal',4,1),'batku':('Kajal',5,1),'ullu':('Kiara',-.5,.9),'murgi':('Kiara',5,1),
 'gilly':('Kajal',5,1),'hippo':('Arjun',-.5,.9),'jirafi':('Kiara',1.5,.95),'ghodu':('Arjun',1.5,1),'bakri':('Kiara',2.5,1),'dino':('Arjun',3.5,.95),'dragu':('Arjun',4.5,1),'pari':('Kiara',4,.97),'kaua':('Arjun',2,1),'chidiya':('Kajal',5.5,1),'mor':('Kiara',1,.95),'gulabo':('Kajal',2.5,.96),
 'machhli':('Kajal',4.5,1),'octo':('Arjun',3,.96),'whalu':('Arjun',-1,.88),'kekda':('Arjun',4.5,1),'titli':('Kiara',5,1),'bhanwra':('Arjun',5.5,1),'lali':('Kajal',4,1),'ghongha':('Kiara',2,.86),'kachhua':('Arjun',.5,.86),'illi':('Kajal',3,.95),
 'suraj':('Arjun',1,.95),'chanda':('Kiara',1,.88),'badal':('Kajal',1,.92),'taara':('Kajal',4.5,1),'boond':('Kiara',5.5,1),'robo':('Arjun',2,.95),'aalu':('Arjun',6,1),'jinni':('Arjun',0,1)}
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
