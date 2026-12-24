from sfx import sfx
MUSIC='upbeat-1010.mp3'; START=1.0
def sounds(add,tone,bell,flap,st,TL):
    c=lambda i,k:st[i]+TL[i]['cues'][k][0]; e=lambda i,k:c(i,k)+TL[i]['cues'][k][1]
    for j in range(3): add(sfx('jump/spring'),st[0]+.02+j*.909,(.30,.14,.12)[j])                  # the bag hops
    add(sfx('pop/mouth'),st[1]+.38,.38); [add(bell(f),st[1]+.5+.09*j,.07) for j,f in enumerate((1047,1319,1568))]   # ears
    add(tone(900,420,.2,3,.1),e(1,'2n')+.95,.16)                                                  # gone again
    add(sfx('whoosh/soft'),st[2]+.02,.25)
    for k,f in(('4a',523),('4b',659),('4c',784)): add(bell(f,.8),c(3,k)-.02,.07)
    add(tone(300,900,.5,1.0,.1),e(3,'4c')+.0,.07)
    add(sfx('party_popper/pop'),st[4]+.2,.42); add(sfx('jump/spring'),st[4]+.24,.22); add(sfx('sparkle/magic',2),st[4]+.4,.22)
    s6=e(5,'6n')+.12; add(sfx('clap/group'),e(5,'6n')+.06,.12)
    for j in range(2): add(sfx('jump/spring'),s6+.02+j*.909,(.30,.14)[j])
