"""timing_check.py STORY: stop if timeline.json (from the drawn scenes) does not belong to lines.json"""
import json,sys
L=json.load(open(f'stories/{sys.argv[1]}/lines.json',encoding='utf-8'))['scenes']; T=json.load(open('timeline.json'))
assert len(L)==len(T) and all([k for k,_ in a['lines']]==list(b['cues']) and abs(a['lead']-list(b['cues'].values())[0][0])<.002 for a,b in zip(L,T)),'timeline.json does not match lines.json: draw the changed scenes again'
