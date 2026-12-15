#!/usr/bin/env python3
"""Builds samples/sample-hinglish.json: an illustrated Hinglish explainer drawn as original SVG.

It shows how the daily writer can draw scenes with a short script instead of by hand.
"""
import json
import math
import random
from pathlib import Path

random.seed(7)
W, H = 1080, 1920
BG = ('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
      '<stop offset="0" stop-color="#070d22"/><stop offset="0.55" stop-color="#14224a"/>'
      '<stop offset="1" stop-color="#0d1630"/></linearGradient>'
      '<radialGradient id="lamp"><stop offset="0" stop-color="#fff6c8"/>'
      '<stop offset="0.35" stop-color="#ffd84d" stop-opacity="0.9"/>'
      '<stop offset="1" stop-color="#ffb000" stop-opacity="0"/></radialGradient>'
      '<radialGradient id="cyan"><stop offset="0" stop-color="#bff7ff"/>'
      '<stop offset="1" stop-color="#22d3ee" stop-opacity="0"/></radialGradient></defs>'
      f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{BG}{body}</svg>'


def stars(n=40, ymax=560):
    out = []
    for _ in range(n):
        x, y, r = random.uniform(60, 1020), random.uniform(120, ymax), random.uniform(1.5, 3.5)
        cls = ' class="blink"' if random.random() < 0.15 else ""
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#dbe7ff" opacity="0.8"{cls}/>')
    return "".join(out)


def stone(cx, cy, r, shade):
    pts = []
    k = random.randint(5, 7)
    for i in range(k):
        a = 2 * math.pi * i / k + random.uniform(-0.3, 0.3)
        rr = r * random.uniform(0.7, 1.15)
        pts.append(f"{cx + rr * math.cos(a):.0f},{cy + rr * 0.75 * math.sin(a):.0f}")
    c = random.choice(shade)
    return f'<polygon points="{" ".join(pts)}" fill="{c}" stroke="#1f2937" stroke-width="2"/>'


GREYS = ["#6b7280", "#7c8593", "#8a94a3", "#5b6472", "#9aa3b1"]

# ---------------------------------------------------------------- A: track in perspective
def track_scene():
    vx, top, bot = 540, 600, 1620
    b = [stars(), '<rect x="0" y="560" width="1080" height="1360" fill="#0f1b2d"/>']
    b.append(f'<polygon points="130,{bot + 40} 950,{bot + 40} 572,{top} 508,{top}" fill="#3b4453"/>')
    for _ in range(420):                                   # ballast stones, bigger near the viewer
        y = top + (bot - top) * random.random() ** 0.8
        f = (y - top) / (bot - top)
        half = 32 + f * 410
        x = vx + random.uniform(-half, half)
        b.append(stone(x, y, 3 + f * 16, GREYS))
    ys = [top + (bot - top) * (i / 11) ** 1.6 for i in range(1, 12)]
    for y in ys:                                           # concrete sleepers
        f = (y - top) / (bot - top)
        half = 30 + f * 300
        th = 4 + f * 34
        b.append(f'<rect x="{vx - half:.0f}" y="{y - th / 2:.0f}" width="{2 * half:.0f}" height="{th:.0f}" '
                 f'rx="4" fill="#a3adbb" stroke="#4b5563" stroke-width="2"/>')
    for side in (-1, 1):                                   # rails
        b.append(f'<polygon points="{vx + side * 18},{top} {vx + side * 24},{top} '
                 f'{vx + side * 262},{bot + 40} {vx + side * 236},{bot + 40}" fill="#dfe6ee"/>')
    b.append('<circle cx="540" cy="598" r="70" fill="url(#lamp)" class="glow"/>')   # distant headlight
    b.append('<rect x="510" y="560" width="60" height="40" rx="8" fill="#273248"/>')
    b.append('<circle cx="540" cy="580" r="9" fill="#fff6c8"/>')
    return svg("".join(b))

# ---------------------------------------------------------------- B: cross-section with load arrows
def section_scene():
    b = [stars(25, 420)]
    b.append('<rect x="0" y="1180" width="1080" height="740" fill="#3a2f25"/>')          # soil
    b.append('<polygon points="90,1180 990,1180 860,960 220,960" fill="#3b4453"/>')       # ballast bed
    for _ in range(230):
        y = random.uniform(975, 1170)
        t = (y - 960) / 220
        x = random.uniform(220 - t * 130, 860 + t * 130)
        b.append(stone(x, y, random.uniform(9, 16), GREYS))
    b.append('<rect x="250" y="905" width="580" height="70" rx="10" fill="#a3adbb" stroke="#4b5563" stroke-width="3"/>')
    for x in (360, 720):                                                                  # rails
        b.append(f'<rect x="{x - 22}" y="850" width="44" height="58" fill="#dfe6ee"/>')
        b.append(f'<rect x="{x - 36}" y="896" width="72" height="12" fill="#cbd5e1"/>')
    # wheels and a bit of the wagon
    b.append('<rect x="160" y="600" width="760" height="170" rx="18" fill="#c2410c"/>')
    b.append('<rect x="160" y="635" width="760" height="16" fill="#fdba74"/>')
    for x in (360, 720):
        b.append(f'<circle cx="{x}" cy="812" r="48" fill="#1f2937" stroke="#9ca3af" stroke-width="8"/>')
        b.append(f'<circle cx="{x}" cy="812" r="12" fill="#9ca3af"/>')
    # load arrows spreading down (pulsing)
    arrows = []
    for x0, x1 in ((360, 250), (360, 400), (720, 680), (720, 830), (540, 540)):
        arrows.append(f'<line x1="{x0}" y1="990" x2="{x1}" y2="1300" stroke="#facc15" stroke-width="10" '
                      f'stroke-linecap="round"/>')
        ang = math.atan2(1300 - 990, x1 - x0)
        p1 = (x1 + 26 * math.cos(ang + 2.6), 1300 + 26 * math.sin(ang + 2.6))
        p2 = (x1 + 26 * math.cos(ang - 2.6), 1300 + 26 * math.sin(ang - 2.6))
        arrows.append(f'<polygon points="{x1},{1300 + 8} {p1[0]:.0f},{p1[1]:.0f} {p2[0]:.0f},{p2[1]:.0f}" fill="#facc15"/>')
    b.append(f'<g class="glow">{"".join(arrows)}</g>')
    return svg("".join(b))

# ---------------------------------------------------------------- C: sharp vs round stones
def stones_scene():
    b = [stars(20, 420)]
    for cx, good in ((310, True), (770, False)):
        b.append(f'<rect x="{cx - 205}" y="620" width="410" height="560" rx="36" fill="#111c33" '
                 f'stroke="{"#4ade80" if good else "#f87171"}" stroke-width="6"/>')
        b.append(f'<rect x="{cx - 180}" y="1100" width="360" height="20" fill="#3a2f25"/>')
        if good:
            for _ in range(60):
                b.append(stone(random.uniform(cx - 165, cx + 165), random.uniform(840, 1095),
                               random.uniform(20, 30), GREYS))
            b.append(f'<rect x="{cx - 150}" y="805" width="300" height="46" rx="8" fill="#a3adbb"/>')
            b.append(f'<g class="glow"><circle cx="{cx}" cy="700" r="46" fill="#4ade80"/>'
                     f'<polyline points="{cx - 22},{700} {cx - 5},{718} {cx + 25},{684}" fill="none" '
                     f'stroke="#052e16" stroke-width="10" stroke-linecap="round"/></g>')
        else:
            for i in range(14):
                x = cx - 160 + (i % 7) * 53 + random.uniform(-5, 5)
                y = 1070 - (i // 7) * 50
                b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="26" fill="{random.choice(GREYS)}" '
                         f'stroke="#1f2937" stroke-width="2"/>')
            b.append(f'<rect x="{cx - 150}" y="930" width="300" height="46" rx="8" fill="#a3adbb" '
                     f'transform="rotate(-9 {cx} 953)"/>')
            for dx in (-120, 130):
                b.append(f'<path d="M{cx + dx - 30},1000 q30,-40 60,0" fill="none" stroke="#f87171" '
                         f'stroke-width="6" class="blink"/>')
            b.append(f'<g class="glow"><circle cx="{cx}" cy="700" r="46" fill="#f87171"/>'
                     f'<line x1="{cx - 18}" y1="682" x2="{cx + 18}" y2="718" stroke="#450a0a" stroke-width="10" stroke-linecap="round"/>'
                     f'<line x1="{cx + 18}" y1="682" x2="{cx - 18}" y2="718" stroke="#450a0a" stroke-width="10" stroke-linecap="round"/></g>')
    return svg("".join(b))

# ---------------------------------------------------------------- D: rain draining through
def rain_scene():
    b = ['<rect x="0" y="0" width="1080" height="620" fill="#0a1020"/>']
    for _ in range(9):                                                                   # clouds
        x, y = random.uniform(80, 1000), random.uniform(150, 330)
        b.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{random.uniform(110, 170):.0f}" ry="60" fill="#1e293b"/>')
    drops = []
    for _ in range(70):
        x, y = random.uniform(80, 1000), random.uniform(380, 880)
        drops.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - 8:.0f}" y2="{y + 34:.0f}" stroke="#7dd3fc" '
                     f'stroke-width="5" stroke-linecap="round"/>')
    b.append(f'<g class="glow">{"".join(drops)}</g>')
    b.append('<rect x="0" y="1180" width="1080" height="740" fill="#3a2f25"/>')
    b.append('<polygon points="90,1180 990,1180 860,930 220,930" fill="#3b4453"/>')
    for _ in range(220):
        y = random.uniform(945, 1170)
        t = (y - 930) / 250
        b.append(stone(random.uniform(220 - t * 130, 860 + t * 130), y, random.uniform(10, 17), GREYS))
    b.append('<rect x="250" y="880" width="580" height="62" rx="10" fill="#a3adbb" stroke="#4b5563" stroke-width="3"/>')
    for x in (360, 720):
        b.append(f'<rect x="{x - 22}" y="826" width="44" height="58" fill="#dfe6ee"/>')
    flow = []
    for x in (300, 470, 610, 780):
        flow.append(f'<path d="M{x},960 q-20,60 0,120 q20,60 0,120" fill="none" stroke="#38bdf8" '
                    f'stroke-width="9" stroke-linecap="round"/>')
        flow.append(f'<polygon points="{x - 18},1190 {x + 18},1190 {x},1222" fill="#38bdf8"/>')
    b.append(f'<g class="glow">{"".join(flow)}</g>')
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
        {"svg": track, "focus": {"x": 540, "y": 1000, "zoom": 1.0},
         "show": "Track pe *patthar* kyun?",
         "callouts": [{"x": 330, "y": 1330, "title": "Ballast", "text": "kachra nahi, engineering", "at": 0.9}],
         "say": "रेलवे ट्रैक पर ये पत्थर क्यों होते हैं? ये कचरा नहीं, पूरी इंजीनियरिंग है।",
         "say_roman": "Railway track par ye patthar kyun hote hain? Ye kachra nahi, poori engineering hai."},
        {"svg": section, "focus": {"x": 540, "y": 960, "zoom": 1.0},
         "show": "Train ka *wazan* phailta hai",
         "callouts": [{"x": 300, "y": 940, "title": "Sleeper", "text": "wazan neeche bhejta hai", "at": 1.2, "side": "up"}],
         "say": "एक मालगाड़ी का वज़न हज़ारों टन होता है। पत्थर ये वज़न ज़मीन पर बराबर फैला देते हैं।",
         "say_roman": "Ek maalgaadi ka wazan hazaaron ton hota hai. Patthar ye wazan zameen par baraabar phaila dete hain."},
        {"same_as": 1, "focus": {"x": 760, "y": 1010, "zoom": 1.55},
         "show": "Sleeper *hilte* nahi",
         "callouts": [{"x": 830, "y": 990, "title": "Pakad", "text": "patthar jakad lete hain", "at": 0.8, "side": "up"}],
         "say": "ये पत्थर स्लीपर को चारों तरफ़ से जकड़ लेते हैं, ताकि पटरी अपनी जगह से न खिसके।",
         "say_roman": "Ye patthar sleeper ko chaaron taraf se jakad lete hain, taaki patri apni jagah se na khiske."},
        {"svg": stones, "focus": {"x": 540, "y": 900, "zoom": 1.0},
         "show": "*Nukeele* patthar hi kyun?",
         "callouts": [{"x": 310, "y": 960, "title": "Nukeele", "text": "ek doosre mein phans jaate", "at": 1.0, "side": "down"},
                      {"x": 770, "y": 1040, "title": "Gol", "text": "ludhak jaate", "at": 1.8, "side": "down"}],
         "say": "गोल पत्थर लुढ़क जाते, इसलिए नुकीले पत्थर डाले जाते हैं जो एक-दूसरे में फँस जाते हैं।",
         "say_roman": "Gol patthar ludhak jaate, isliye nukeele patthar daale jaate hain jo ek doosre mein phans jaate hain."},
        {"svg": rain, "focus": {"x": 540, "y": 980, "zoom": 1.0},
         "show": "Baarish ka *paani*?",
         "callouts": [{"x": 470, "y": 1080, "title": "Drainage", "text": "paani neeche nikal jaata", "at": 1.0, "side": "up"}],
         "say": "बारिश का पानी पत्थरों के बीच से नीचे निकल जाता है, और घास-पौधे भी नहीं उग पाते।",
         "say_roman": "Baarish ka paani pattharon ke beech se neeche nikal jaata hai, aur ghaas-paudhe bhi nahi ug paate."},
        {"same_as": 0, "focus": {"x": 520, "y": 1250, "zoom": 1.45},
         "show": "Agli baar *dhyaan* dena",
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
