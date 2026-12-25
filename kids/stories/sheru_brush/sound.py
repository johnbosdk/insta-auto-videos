from sfx import sfx
MUSIC='calm-1003.mp3'; START=2.0
def sounds(add,tone,bell,flap,st,TL):
    c=lambda i,k:st[i]+TL[i]['cues'][k][0]; e=lambda i,k:c(i,k)+TL[i]['cues'][k][1]
    [add(sfx('step/tile'),st[0]+.05+j*.42,.10) for j in range(2)]                                # tiptoe
    add(sfx('pop/mouth'),e(0,'1c')+.06,.28)                                                       # caught!
    add(sfx('yawn/person',1.2),e(1,'2s')-.05,.10)
    [add(sfx('pop/mouth'),c(3,'3e')+.4+.18*j,.12) for j in range(3)]                             # food appears
    add(sfx('jump/spring'),e(4,'4a')+.02,.16)                                                     # spinach!
    add(sfx('whoosh/soft'),st[5]+.02,.22); add(sfx('jump/spring'),st[5]+.75,.10)
    q=c(6,'5n'); [add(flap(.11),q-.3+j*.147,.10) for j in range(int((e(6,'5b')-q+.4)/.147))]      # brushing
    add(sfx('pop/mouth'),st[7]+.05,.34); add(sfx('laugh/person',1.0),e(7,'5s')-.05,.10)           # foam beard
    add(sfx('straw/bubbles',1.0),e(8,'5r')+.30,.20)                                               # rinsing
    add(sfx('sparkle/magic',2),e(9,'6s')-.1,.13); [add(bell(f,.6),st[9]+.02+.08*j,.05) for j,f in enumerate((1047,1319,1568))]
    add(sfx('clap/group'),e(10,'7n')+.05,.10); add(sfx('yawn/person',1.3),e(10,'7n')+.40,.10)
