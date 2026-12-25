from sfx import sfx
MUSIC='calm-1003.mp3'; START=2.0
def sounds(add,tone,bell,flap,st,TL):
    c=lambda i,k:st[i]+TL[i]['cues'][k][0]; e=lambda i,k:c(i,k)+TL[i]['cues'][k][1]
    [add(sfx('step/tile'),st[0]+.05+j*.42,.10) for j in range(2)]                                # tiptoe
    add(sfx('pop/mouth'),e(0,'1c')+.06,.28)                                                       # caught!
    add(sfx('yawn/person'),e(1,'2s')-.05,.10)
    add(sfx('whoosh/soft'),st[3]+.02,.22); add(sfx('jump/spring'),st[3]+.75,.10)
    q=c(4,'5n'); [add(flap(.11),q-.3+j*.147,.10) for j in range(20)]                              # brushing
    add(sfx('straw/bubbles'),e(4,'5n')+.10,.14); add(sfx('pop/mouth'),e(4,'5n')+.42,.34); add(sfx('laugh/person'),e(4,'5n')+.75,.12)
    add(sfx('sparkle/magic',2),e(5,'6s')-.1,.13); [add(bell(f,.6),st[5]+.02+.08*j,.05) for j,f in enumerate((1047,1319,1568))]
    add(sfx('clap/group'),e(6,'7n')+.05,.10); add(sfx('yawn/person'),e(6,'7n')+.55,.10)
