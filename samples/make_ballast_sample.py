#!/usr/bin/env python3
"""Builds samples/sample-hinglish.json: an animated, illustrated Hinglish explainer.

Every drawing is original SVG made by this script. Elements that move are top-level
<g id="..."> groups, animated by the scene's "anims" list (see WRITER.md).
"""
import json
import math
import random
from pathlib import Path

random.seed(7)
W, H = 1080, 1920
DEFS = ('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#070d22"/><stop offset="0.55" stop-color="#14224a"/>'
        '<stop offset="1" stop-color="#0d1630"/></linearGradient>'
        '<radialGradient id="lamp"><stop offset="0" stop-color="#fff6c8"/>'
        '<stop offset="0.35" stop-color="#ffd84d" stop-opacity="0.9"/>'
        '<stop offset="1" stop-color="#ffb000" stop-opacity="0"/></radialGradient></defs>')
SKY = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
GREYS = ["#6b7280", "#7c8593", "#8a94a3", "#5b6472", "#9aa3b1"]


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{DEFS}{SKY}{body}</svg>'


def stars(n=40, ymax=560):
    out = []
    for _ in range(n):
        x, y, r = random.uniform(60, 1020), random.uniform(120, ymax), random.uniform(1.5, 3.5)
        cls = ' class="blink"' if random.random() < 0.15 else ""
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#dbe7ff" opacity="0.8"{cls}/>')
    return "".join(out)


def stone(cx, cy, r, shade=GREYS):
    k = random.randint(5, 7)
    pts = []
    for i in range(k):
        a = 2 * math.pi * i / k + random.uniform(-0.3, 0.3)
        rr = r * random.uniform(0.7, 1.15)
        pts.append(f"{cx + rr * math.cos(a):.0f},{cy + rr * 0.75 * math.sin(a):.0f}")
    return f'<polygon points="{" ".join(pts)}" fill="{random.choice(shade)}" stroke="#1f2937" stroke-width="2"/>'


def wheel(cx, cy, r, gid):
    spokes = "".join(f'<line x1="{cx}" y1="{cy}" x2="{cx + r * 0.8 * math.cos(a):.0f}" y2="{cy + r * 0.8 * math.sin(a):.0f}" '
                     f'stroke="#9ca3af" stroke-width="6"/>' for a in [i * math.pi / 3 for i in range(6)])
    return (f'<g id="{gid}"><circle cx="{cx}" cy="{cy}" r="{r}" fill="#1f2937" stroke="#9ca3af" stroke-width="8"/>'
            f'{spokes}<circle cx="{cx}" cy="{cy}" r="{r * 0.25:.0f}" fill="#d1d5db"/></g>')


# ---------------------------------------------------------------- A: track in perspective + approaching train
def track_scene():
    vx, top, bot = 540, 600, 1620
    b = [stars(), '<rect x="0" y="560" width="1080" height="1360" fill="#0f1b2d"/>',
         f'<polygon points="130,{bot + 40} 950,{bot + 40} 572,{top} 508,{top}" fill="#3b4453"/>']
    for _ in range(420):
        y = top + (bot - top) * random.random() ** 0.8
        f = (y - top) / (bot - top)
        b.append(stone(vx + random.uniform(-(32 + f * 410), 32 + f * 410), y, 3 + f * 16))
    for i in range(1, 12):
        y = top + (bot - top) * (i / 11) ** 1.6
        f = (y - top) / (bot - top)
        half, th = 30 + f * 300, 4 + f * 34
        b.append(f'<rect x="{vx - half:.0f}" y="{y - th / 2:.0f}" width="{2 * half:.0f}" height="{th:.0f}" '
                 f'rx="4" fill="#a3adbb" stroke="#4b5563" stroke-width="2"/>')
    for side in (-1, 1):
        b.append(f'<polygon points="{vx + side * 18},{top} {vx + side * 24},{top} '
                 f'{vx + side * 262},{bot + 40} {vx + side * 236},{bot + 40}" fill="#dfe6ee"/>')
    # locomotive seen from the front, drawn at the far end of the track (animated toward us)
    loco = ('<g id="train">'
            '<circle cx="540" cy="560" r="150" fill="url(#lamp)" opacity="0.55"/>'
            '<path d="M430,430 q110,-60 220,0 v180 h-220z" fill="#c2410c" stroke="#1f2937" stroke-width="6"/>'
            '<rect x="455" y="455" width="170" height="70" rx="12" fill="#93c5fd" stroke="#1f2937" stroke-width="5"/>'
            '<rect x="430" y="545" width="220" height="16" fill="#fdba74"/>'
            '<rect x="420" y="605" width="240" height="26" rx="6" fill="#374151"/>'
            '<circle cx="470" cy="580" r="16" fill="#fff6c8" stroke="#1f2937" stroke-width="4"/>'
            '<circle cx="610" cy="580" r="16" fill="#fff6c8" stroke="#1f2937" stroke-width="4"/>'
            '<circle cx="540" cy="420" r="14" fill="#fff6c8" stroke="#1f2937" stroke-width="4"/></g>')
    b.append(loco)
    return svg("".join(b))


# ---------------------------------------------------------------- B: cross-section with load arrows
def section_scene():
    b = [stars(25, 420), '<rect x="0" y="1180" width="1080" height="740" fill="#3a2f25"/>',
         '<polygon points="90,1180 990,1180 860,960 220,960" fill="#3b4453"/>']
    for _ in range(230):
        y = random.uniform(975, 1170)
        t = (y - 960) / 220
        b.append(stone(random.uniform(220 - t * 130, 860 + t * 130), y, random.uniform(9, 16)))
    b.append('<rect x="250" y="905" width="580" height="70" rx="10" fill="#a3adbb" stroke="#4b5563" stroke-width="3"/>')
    for x in (360, 720):
        b.append(f'<rect x="{x - 22}" y="850" width="44" height="58" fill="#dfe6ee"/>'
                 f'<rect x="{x - 36}" y="896" width="72" height="12" fill="#cbd5e1"/>')
    b.append('<g id="wagon"><rect x="160" y="600" width="760" height="170" rx="18" fill="#c2410c" stroke="#1f2937" stroke-width="5"/>'
             '<rect x="160" y="635" width="760" height="16" fill="#fdba74"/>'
             '<rect x="200" y="670" width="140" height="70" rx="10" fill="#7c2d12"/>'
             '<rect x="740" y="670" width="140" height="70" rx="10" fill="#7c2d12"/></g>')
    b.append(wheel(360, 812, 48, "wheel1"))
    b.append(wheel(720, 812, 48, "wheel2"))
    arrows = []
    for x0, x1 in ((360, 250), (360, 400), (720, 680), (720, 830), (540, 540)):
        arrows.append(f'<line x1="{x0}" y1="990" x2="{x1}" y2="1300" stroke="#facc15" stroke-width="10" stroke-linecap="round"/>')
        ang = math.atan2(1300 - 990, x1 - x0)
        p1 = (x1 + 26 * math.cos(ang + 2.6), 1300 + 26 * math.sin(ang + 2.6))
        p2 = (x1 + 26 * math.cos(ang - 2.6), 1300 + 26 * math.sin(ang - 2.6))
        arrows.append(f'<polygon points="{x1},{1308} {p1[0]:.0f},{p1[1]:.0f} {p2[0]:.0f},{p2[1]:.0f}" fill="#facc15"/>')
    b.append(f'<g id="arrows">{"".join(arrows)}</g>')
    grip = []
    for x, d in ((610, 1), (900, -1)):
        grip.append(f'<path d="M{x},{1010} h{40 * d}" stroke="#4ade80" stroke-width="12" stroke-linecap="round"/>'
                    f'<polygon points="{x + 62 * d},1010 {x + 36 * d},992 {x + 36 * d},1028" fill="#4ade80"/>')
    b.append(f'<g id="grip">{"".join(grip)}</g>')
    return svg("".join(b))


# ---------------------------------------------------------------- C: sharp vs round stones
def stones_scene():
    b = [stars(20, 420)]
    for cx, good in ((310, True), (770, False)):
        col = "#4ade80" if good else "#f87171"
        b.append(f'<rect x="{cx - 205}" y="620" width="410" height="560" rx="36" fill="#111c33" stroke="{col}" stroke-width="6"/>'
                 f'<rect x="{cx - 180}" y="1100" width="360" height="20" fill="#3a2f25"/>')
    for _ in range(60):
        b.append(stone(random.uniform(145, 475), random.uniform(840, 1095), random.uniform(20, 30)))
    b.append('<rect x="160" y="805" width="300" height="46" rx="8" fill="#a3adbb"/>')
    pebbles = "".join(f'<circle cx="{610 + (i % 7) * 53 + random.uniform(-5, 5):.0f}" cy="{1070 - (i // 7) * 50}" r="26" '
                      f'fill="{random.choice(GREYS)}" stroke="#1f2937" stroke-width="2"/>' for i in range(14))
    b.append(f'<g id="pebbles">{pebbles}</g>')
    b.append('<g id="plank"><rect x="620" y="960" width="300" height="46" rx="8" fill="#a3adbb"/></g>')
    b.append('<g id="tick"><circle cx="310" cy="700" r="46" fill="#4ade80"/>'
             '<polyline points="288,700 305,718 335,684" fill="none" stroke="#052e16" stroke-width="10" stroke-linecap="round"/></g>')
    b.append('<g id="cross"><circle cx="770" cy="700" r="46" fill="#f87171"/>'
             '<line x1="752" y1="682" x2="788" y2="718" stroke="#450a0a" stroke-width="10" stroke-linecap="round"/>'
             '<line x1="788" y1="682" x2="752" y2="718" stroke="#450a0a" stroke-width="10" stroke-linecap="round"/></g>')
    return svg("".join(b))


# ---------------------------------------------------------------- D: rain draining through
def rain_scene():
    b = ['<rect x="0" y="0" width="1080" height="640" fill="#0a1020"/>']
    for _ in range(9):
        b.append(f'<ellipse cx="{random.uniform(80, 1000):.0f}" cy="{random.uniform(150, 330):.0f}" '
                 f'rx="{random.uniform(110, 170):.0f}" ry="60" fill="#1e293b"/>')
    b.append('<rect x="0" y="1180" width="1080" height="740" fill="#3a2f25"/>'
             '<polygon points="90,1180 990,1180 860,930 220,930" fill="#3b4453"/>')
    for _ in range(220):
        y = random.uniform(945, 1170)
        t = (y - 930) / 250
        b.append(stone(random.uniform(220 - t * 130, 860 + t * 130), y, random.uniform(10, 17)))
    b.append('<rect x="250" y="880" width="580" height="62" rx="10" fill="#a3adbb" stroke="#4b5563" stroke-width="3"/>')
    for x in (360, 720):
        b.append(f'<rect x="{x - 22}" y="826" width="44" height="58" fill="#dfe6ee"/>')
    # rain on a 160 px vertical repeat, so a looping 160 px fall is seamless
    drops = []
    cols = [random.uniform(90, 990) for _ in range(26)]
    for x in cols:
        y0 = random.uniform(0, 160)
        for k in range(6):
            y = 230 + y0 + k * 160
            if y < 860:
                drops.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - 8:.0f}" y2="{y + 38:.0f}" stroke="#7dd3fc" '
                             f'stroke-width="5" stroke-linecap="round"/>')
    b.append(f'<g id="rain">{"".join(drops)}</g>')
    flow = []
    for x in (300, 470, 610, 780):
        flow.append(f'<path d="M{x},960 q-20,60 0,120 q20,60 0,120" fill="none" stroke="#38bdf8" stroke-width="9" stroke-linecap="round"/>'
                    f'<polygon points="{x - 18},1190 {x + 18},1190 {x},1222" fill="#38bdf8"/>')
    b.append(f'<g id="flow">{"".join(flow)}</g>')
    b.append('<ellipse cx="540" cy="1330" rx="380" ry="40" fill="#0ea5e9" opacity="0.35" class="glow"/>')
    return svg("".join(b))


track, section, stones, rain = track_scene(), section_scene(), stones_scene(), rain_scene()

script = {
    "id": "sample-hinglish-railway-stones",
    "lang": "hinglish",
    "style": "illustrated",
    "label": "Jaano Kyun",
    "title": "Railway track par patthar kyun hote hain?",
    "scenes": [
        {"svg": track, "show": "Track pe *patthar* kyun?",
         "anims": [{"id": "train", "from": 0, "to": 4.6, "ease": "in", "scale": [0.18, 1.25], "move": [0, 330],
                    "pivot": [540, 600], "shake": 1.5}],
         "callouts": [{"x": 330, "y": 1330, "title": "Ballast", "text": "kachra nahi, engineering", "at": 1.6}],
         "say": "रेलवे ट्रैक पर ये पत्थर क्यों होते हैं? ये कचरा नहीं, पूरी इंजीनियरिंग है।",
         "say_roman": "Railway track par ye patthar kyun hote hain? Ye kachra nahi, poori engineering hai."},
        {"svg": section, "show": "Train ka *wazan* phailta hai",
         "anims": [{"id": "wagon", "enter": "slide_right", "from": 0},
                   {"id": "wheel1", "enter": "slide_right", "from": 0, "to": 0.6, "rotate": 540, "ease": "out"},
                   {"id": "wheel2", "enter": "slide_right", "from": 0, "to": 0.6, "rotate": 540, "ease": "out"},
                   {"id": "arrows", "enter": "pop", "from": 1.4, "bob": [6, 0.9]},
                   {"id": "grip", "fade": [0, 0]}],
         "callouts": [{"x": 300, "y": 940, "title": "Sleeper", "text": "wazan neeche bhejta hai", "at": 2.2, "side": "up"}],
         "say": "एक मालगाड़ी का वज़न हज़ारों टन होता है। पत्थर ये वज़न ज़मीन पर बराबर फैला देते हैं।",
         "say_roman": "Ek maalgaadi ka wazan hazaaron ton hota hai. Patthar ye wazan zameen par baraabar phaila dete hain."},
        {"same_as": 1, "focus": {"x": 760, "y": 1010, "zoom": 1.55}, "show": "Sleeper *hilte* nahi",
         "anims": [{"id": "grip", "enter": "pop", "from": 0.9, "shake": 3}],
         "callouts": [{"x": 830, "y": 990, "title": "Pakad", "text": "patthar jakad lete hain", "at": 1.4, "side": "up"}],
         "say": "ये पत्थर स्लीपर को चारों तरफ़ से जकड़ लेते हैं, ताकि पटरी अपनी जगह से न खिसके।",
         "say_roman": "Ye patthar sleeper ko chaaron taraf se jakad lete hain, taaki patri apni jagah se na khiske."},
        {"svg": stones, "show": "*Nukeele* patthar hi kyun?",
         "anims": [{"id": "tick", "enter": "pop", "from": 0.5},
                   {"id": "cross", "enter": "pop", "from": 1.2},
                   {"id": "pebbles", "from": 1.6, "to": 3.2, "ease": "in", "move": [230, 60], "rotate": 25, "fade": [1, 0.15]},
                   {"id": "plank", "from": 1.6, "to": 2.6, "ease": "back", "rotate": 12, "move": [20, 70]}],
         "callouts": [{"x": 310, "y": 960, "title": "Nukeele", "text": "ek doosre mein phans jaate", "at": 2.4, "side": "down"},
                      {"x": 770, "y": 1040, "title": "Gol", "text": "ludhak jaate", "at": 1.9, "side": "down"}],
         "say": "गोल पत्थर लुढ़क जाते, इसलिए नुकीले पत्थर डाले जाते हैं जो एक-दूसरे में फँस जाते हैं।",
         "say_roman": "Gol patthar ludhak jaate, isliye nukeele patthar daale jaate hain jo ek doosre mein phans jaate hain."},
        {"svg": rain, "show": "Baarish ka *paani*?",
         "anims": [{"id": "rain", "from": 0, "to": 0.42, "loop": True, "ease": "linear", "move": [-8, 160]},
                   {"id": "flow", "from": 0.8, "to": 1.6, "loop": True, "ease": "linear", "move": [0, 40], "fade": [1, 0.3]}],
         "callouts": [{"x": 470, "y": 1080, "title": "Drainage", "text": "paani neeche nikal jaata", "at": 1.4, "side": "up"}],
         "say": "बारिश का पानी पत्थरों के बीच से नीचे निकल जाता है, और घास-पौधे भी नहीं उग पाते।",
         "say_roman": "Baarish ka paani pattharon ke beech se neeche nikal jaata hai, aur ghaas-paudhe bhi nahi ug paate."},
        {"same_as": 0, "focus": {"x": 520, "y": 1250, "zoom": 1.45}, "show": "Agli baar *dhyaan* dena",
         "anims": [{"id": "train", "from": 0, "to": 2.2, "ease": "in", "scale": [0.18, 3.2], "move": [0, 900],
                    "pivot": [540, 600], "fade": [1, 0]}],
         "say": "तो अगली बार ट्रेन में बैठो, तो याद रखना, ये पत्थर कचरा नहीं, इंजीनियरिंग है।",
         "say_roman": "Toh agli baar train mein baitho, toh yaad rakhna, ye patthar kachra nahi, engineering hai."},
    ],
    "send_prompt": "Ye us dost ko bhejo jo train ka fan hai",
    "caption": "Railway track par patthar kyun hote hain? 🚆 Ye kachra nahi, engineering hai!\n\nKya aapko pata tha? Comment mein batao 👇\nUs dost ko bhejo jo har train journey mein window seat leta hai.",
    "hashtags": ["#indianrailways", "#engineering", "#jaanokyun", "#facts", "#hinglish"],
    "sources": ["https://en.wikipedia.org/wiki/Track_ballast", "https://en.wikipedia.org/wiki/Railroad_tie"],
}

out = Path(__file__).with_name("sample-hinglish.json")
out.write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {out} ({out.stat().st_size // 1024} KB)")
