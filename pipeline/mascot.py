"""The channel's own original host character: "Bulbu", a curious little light bulb.

Drawn entirely in code (no outside artwork). render_states() returns BGRA images for
every combination of mouth (0 closed, 1 half, 2 open) and eyes (open / blinking),
so the renderer can lip-sync it to the voice.
"""
import cv2
import numpy as np

SIZE = 400  # drawing units (square)


def _svg(mouth, blink):
    eyes = []
    for ex in (158, 242):
        if blink:
            eyes.append(f'<path d="M{ex - 26},196 q26,16 52,0" fill="none" stroke="#1f2937" '
                        f'stroke-width="9" stroke-linecap="round"/>')
        else:
            eyes.append(f'<ellipse cx="{ex}" cy="190" rx="30" ry="34" fill="#ffffff" stroke="#1f2937" stroke-width="5"/>'
                        f'<circle cx="{ex + 6}" cy="196" r="15" fill="#1f2937"/>'
                        f'<circle cx="{ex + 11}" cy="189" r="5" fill="#ffffff"/>')
    if mouth == 0:
        m = '<path d="M168,262 q32,26 64,0" fill="none" stroke="#1f2937" stroke-width="9" stroke-linecap="round"/>'
    elif mouth == 1:
        m = ('<path d="M170,256 q30,8 60,0 q-4,30 -30,32 q-26,-2 -30,-32z" fill="#7f1d1d" stroke="#1f2937" '
             'stroke-width="6" stroke-linejoin="round"/>')
    else:
        m = ('<path d="M162,250 q38,10 76,0 q-6,52 -38,54 q-32,-2 -38,-54z" fill="#7f1d1d" stroke="#1f2937" '
             'stroke-width="6" stroke-linejoin="round"/><ellipse cx="200" cy="288" rx="20" ry="11" fill="#f87171"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}">
<defs><radialGradient id="g" cx="0.4" cy="0.35" r="0.7"><stop offset="0" stop-color="#fff7c2"/>
<stop offset="0.6" stop-color="#ffd43b"/><stop offset="1" stop-color="#f59f00"/></radialGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#ffe066" stop-opacity="0.55"/>
<stop offset="1" stop-color="#ffe066" stop-opacity="0"/></radialGradient></defs>
<circle cx="200" cy="190" r="190" fill="url(#halo)"/>
<rect x="148" y="318" width="104" height="22" rx="8" fill="#94a3b8" stroke="#1f2937" stroke-width="5"/>
<rect x="152" y="338" width="96" height="20" rx="8" fill="#64748b" stroke="#1f2937" stroke-width="5"/>
<path d="M176,358 h48 l-10,20 h-28z" fill="#334155" stroke="#1f2937" stroke-width="5"/>
<path d="M200,40 C110,40 70,110 78,180 C84,236 128,262 146,318 H254 C272,262 316,236 322,180 C330,110 290,40 200,40z"
 fill="url(#g)" stroke="#1f2937" stroke-width="7"/>
<path d="M118,120 q20,-42 64,-54" fill="none" stroke="#ffffff" stroke-width="12" stroke-linecap="round" opacity="0.7"/>
<ellipse cx="128" cy="244" rx="20" ry="12" fill="#fb923c" opacity="0.55"/>
<ellipse cx="272" cy="244" rx="20" ry="12" fill="#fb923c" opacity="0.55"/>
{"".join(eyes)}{m}
</svg>'''


def render_states(px=200):
    import cairosvg
    out = {}
    for mouth in (0, 1, 2):
        for blink in (False, True):
            png = cairosvg.svg2png(bytestring=_svg(mouth, blink).encode(), output_width=px, output_height=px)
            out[(mouth, blink)] = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
    return out
