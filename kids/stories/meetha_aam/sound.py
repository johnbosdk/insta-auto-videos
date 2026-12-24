def sounds(add,tone,bell,flap,st,TL):
    # add(sound, start second in the whole film, loudness); st[i] = start of scene i
    add(tone(1300,480,.5,1.2,.05),.08,.10)                         # mango falling
    add(tone(240,130,.22,5),.6,.45)                                 # soft catch
    for j,f in enumerate((784,988,1175)): add(bell(f),st[0]+TL[0]['cues']['1p'][0]-.2+.08*j,.10)
    c=TL[2]['cues']['3n'][0]; add(tone(500,900,.25,2,.1),st[2]+c-.3,.12)
    for j in range(5): add(flap(),st[4]+.02+.12*j,.5)
    add(tone(300,520,.16,4),st[4]+.6,.25)
    g=TL[5]['cues']; add(tone(420,840,.14,4),st[5]+g['6p'][0]+1.3,.28)
    for j,f in enumerate((523,659,784,1047)): add(bell(f),st[5]+g['6n'][0]-.1+.09*j,.12)
    for j,f in enumerate((523,659,784,1047,1319)): add(bell(f,1.0),st[6]+TL[6]['cues']['7n'][0]+TL[6]['cues']['7n'][1]+.05+.09*j,.12)
