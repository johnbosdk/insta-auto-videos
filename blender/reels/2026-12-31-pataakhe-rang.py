"""31 Dec 2026 (18:00): where do firework colours come from? Metal salts in "stars"; heat lifts electrons, the
fall back gives light of a colour set by the element. Strontium red, barium green, sodium yellow, calcium orange,
copper blue (breaks down if too hot), strontium+copper purple (PBS NOVA, APS). No recipes.
Scenes 0-3 are covered by a ready opening clip. Run: python FILE SCENE stills|full OUTDIR"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *
PI = math.pi
RED, GREEN, BLUE, YEL, ORA, PUR = (1, .02, .01), (.03, 1, .08), (.02, .12, 1), (1, .62, .02), (1, .22, 0), (.45, .03, 1)

def M():
    d = dict(ground=mat("ground", (.008, .008, .014), (.02, .02, .032), scale=2, rough=.6),
             dark=mat("dark", (.015, .015, .02), rough=.8), card=mat("card", (.30, .14, .05), rough=.7),
             steel=mat("steel", (.35, .37, .42), rough=.3, metal=1.0), white=glow((1, 1, 1), 1.2),
             star=glow((1, .9, .7), .4), grain=mat("grain", (.10, .08, .09), rough=.8))
    for k, c in (("red", RED), ("green", GREEN), ("blue", BLUE), ("yel", YEL), ("ora", ORA), ("pur", PUR)):
        d[k] = glow(c, 1.1)
    return d

def text(m, body, loc, size=0.3):
    c = bpy.data.curves.new("t", "FONT"); c.body = body; c.size = size; c.extrude = 0.008
    c.align_x = c.align_y = "CENTER"; c.materials.append(m)
    o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (PI / 2, 0, 0); o.visible_shadow = False
    return o

def ball(m, r, loc, seg=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    return put(bpy.context.object, m)

def set_(m):
    """Night: dark ground, a few stars, a low city line."""
    box(m["ground"], (30, 30, .3), (0, 0, -.16))
    for i in range(60):
        ball(m["star"], .018, (8 * math.sin(i * 12.99), 6 + math.sin(i * 3.3), 1.5 + 8 * abs(math.sin(i * 7.77))), 8)
    for i in range(14):
        h = .5 + 1.1 * abs(math.sin(i * 5.1))
        box(m["dark"], (.8, .6, h), (-6 + .9 * i, 5, h / 2))
        for j in range(3):
            if (i + j) % 2: box(m["yel"], (.07, .02, .09), (-6.15 + .9 * i + .15 * j, 4.68, h * .6), bevel=0)
    light("AREA", (-3, -5, 6), 200, (.75, .82, 1.0), 3.0, (0, 0, 2))
    light("AREA", (4, -2, 3), 80, (1.0, .7, .45), 2.0, (0, 0, 2))

def burst(m, key, c, R=1.3, n=70):
    """A shell burst: sparks on a sphere with short tails. Returns update(k 0..1)."""
    parts = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; r = math.sqrt(1 - z * z); a = i * 2.39996
        d = Vector((r * math.cos(a), r * math.sin(a) * .6, z))
        parts.append((ball(m[key], .045, c, 8), rod(m[key], c, Vector(c) + d * .2, .012), d))
    lamp = bpy.data.lights.new("p", "POINT"); lamp.color = {"red": RED, "green": GREEN, "blue": BLUE, "yel": YEL,
                                                           "ora": ORA, "pur": PUR}[key]
    lo = bpy.data.objects.new("p", lamp); bpy.context.collection.objects.link(lo); lo.location = c
    def up(k):
        g = smooth(0, 1, k) ** .6
        for dot, tail, d in parts:
            dot.hide_render = tail.hide_render = k <= 0
            p = Vector(c) + d * (R * g) + Vector((0, 0, -.35 * k * k))
            dot.location = p; tail.location = p - d * .13
        lamp.energy = 120 * smooth(0, .2, k)
    return up

def look(t, a, b, z=2.0, lens=50):
    camera(tuple(p + (q - p) * smooth(0, 1, t) for p, q in zip(a, b)), (0, 0, z), lens)

def opening(key, pull):
    def build():
        m = M(); set_(m); b = burst(m, key, (0, 0, 2.6))
        def up(t): b(.15 + .85 * t); look(t, (0, -10, 2.4), (pull, -9, 2.2), 2.2)
        return up
    return build

def star(m, loc, r=.16, key="grain"):
    ball(m[key], r, loc, 20)

def s_stars():
    m = M(); set_(m)
    cyl(m["card"], 1.25, .25, (0, 0, .15))
    bits = []
    for i in range(34):
        a = i * 2.39996; r = .19 * math.sqrt(i)
        bits.append(ball(m["grain"], .14, (r * math.cos(a), r * math.sin(a) * .8, .42), 16))
    lid = [box(m["card"], (2.5, .12, 1.1), (0, .95, .8))]
    t1 = text(m["white"], "STARS", (0, -.4, 2.6), .6)
    arrow = rod(m["white"], (0, -.4, 2.15), (0, -.5, 1.0), .025)
    def up(t):
        for i, o in enumerate(bits): o.location.z = .42 + .18 * max(0, math.sin(2 * PI * t * 2 - i * .4))
        look(t, (-1.8, -9, 5.0), (1.0, -8, 4.0), 1.3)
    return up

def jar(m, x, key, name, z=0.0):
    for i in range(22):
        a = i * 2.39996; r = .11 * math.sqrt(i % 11)
        ball(m[key], .10, (x + r * math.cos(a), r * math.sin(a), z + .2 + .045 * i), 10)
    for a in (-.52, .52): rod(m["steel"], (x + a, 0, z + .02), (x + a, 0, z + 1.5), .022)
    cyl(m["steel"], .56, .05, (x, 0, z + .03)); cyl(m["steel"], .56, .1, (x, 0, z + 1.53))
    text(m["white"], name, (x, -.62, z + 1.9), .24)

def pair(a, b, pull):
    def build():
        m = M(); set_(m)
        jar(m, -.92, a[0], a[1]); jar(m, .92, b[0], b[1])
        u = burst(m, a[0], (-.92, .4, 3.3), .75, 46); v = burst(m, b[0], (.92, .4, 3.3), .75, 46)
        def up(t):
            u(smooth(.05, .5, t) if t > .05 else 0); v(smooth(.5, .95, t) if t > .5 else 0)
            look(t, (-pull, -10.5, 3.0), (pull, -10, 2.6), 2.1)
        return up
    return build

def atom(m):
    c = Vector((0, 0, 2.1))
    for i in range(9):
        a = i * 2.39996
        ball(m["ora" if i % 2 else "steel"], .17, c + Vector((.15 * math.cos(a) * (i > 0), 0, .15 * math.sin(a) * (i > 0))), 20)
    for R in (.85, 1.55):
        for i in range(64):
            a = 2 * PI * i / 64
            ball(m["steel"], .018, c + Vector((R * math.cos(a), 0, R * math.sin(a))), 8)
    return c, ball(m["blue"], .15, c + Vector((.85, 0, 0)), 20)

def place(e, c, R, a): e.location = c + Vector((R * math.cos(a), -.05, R * math.sin(a)))

def s_jump():
    m = M(); set_(m); c, e = atom(m)
    for i in range(7):
        a = 2 * PI * i / 7
        rod(m["ora"], (1.0 * math.cos(a) * 1.9, .4, .05), (1.0 * math.cos(a) * 1.5, .4, .55), .05)
    heat = text(m["ora"], "GARMI!", (0, -.3, 4.15), .42)
    up_t = text(m["white"], "ELECTRON UPAR!", (0, -.3, 4.15), .3)
    def up(t):
        k = smooth(.4, .55, t); place(e, c, .85 + .7 * k, .3 + 2.2 * t)
        up_t.hide_render = t < .5; heat.hide_render = t >= .5
        look(t, (0, -11, 2.6), (.6, -10, 2.4), 2.2)
    return up

def s_fall():
    m = M(); set_(m); c, e = atom(m)
    rings = [ball(m["red"], .09, c, 10) for _ in range(40)]
    text(m["red"], "ROSHNI!", (0, -.4, 4.15), .45)
    def up(t):
        k = smooth(.3, .42, t); a = 1.9 + 1.2 * t; place(e, c, 1.55 - .7 * k, a)
        g = smooth(.42, 1, t)
        for i, o in enumerate(rings):
            b = 2 * PI * i / 40
            o.hide_render = t < .42
            o.location = c + Vector((2.0 * g * math.cos(b), -.2, 2.0 * g * math.sin(b)))
        look(t, (.6, -10.5, 2.4), (-.5, -10, 2.6), 2.2)
    return up

def s_sign():
    m = M(); set_(m)
    keys = [("red", "Sr"), ("green", "Ba"), ("yel", "Na"), ("ora", "Ca"), ("blue", "Cu")]
    orbs = []
    for i, (k, n) in enumerate(keys):
        x = -1.5 + .75 * i; z = 3.0 if i % 2 else 2.0
        orbs.append(ball(m[k], .3, (x, 0, z), 24)); text(m["white"], n, (x, -.2, z - .6), .28)
    text(m["white"], "PEHCHAAN", (0, -.3, 4.0), .45)
    def up(t):
        for i, o in enumerate(orbs):
            s = 1 + .35 * math.exp(-((t - .12 - .18 * i) / .07) ** 2); o.scale = (s, s, s)
        look(t, (-.8, -11, 2.8), (.8, -10.5, 2.6), 2.4)
    return up

def s_blue():
    m = M(); set_(m); jar(m, 0, "blue", "COPPER (Cu)")
    b = burst(m, "blue", (0, .4, 3.5), 1.2, 60)
    text(m["blue"], "SABSE MUSHKIL", (-.25, -.3, 4.72), .28)
    def up(t): b(.1 + .9 * t); look(t, (1.2, -10.5, 2.6), (-1.0, -10, 2.8), 2.2)
    return up

def s_hot():
    m = M(); set_(m); jar(m, 0, "steel", "")
    b = burst(m, "blue", (0, .4, 3.4), 1.2, 60)
    fade = next(x for x in bpy.data.materials if x.name == m["blue"].name).node_tree.nodes["Principled BSDF"]
    hot = text(m["ora"], "ZYADA GARMI!", (0, -.6, 2.05), .34)
    col = box(m["steel"], (.14, .1, 2.4), (-1.6, 0, 1.6), bevel=.03)
    def up(t):
        k = smooth(.35, .9, t)
        fade.inputs["Emission Strength"].default_value = 1.1 * (1 - .9 * k)
        fade.inputs["Base Color"].default_value = (.02 + .25 * k, .12 + .16 * k, 1 - .7 * k, 1)
        b(.2 + .8 * t)
        h = .2 + 2.1 * smooth(0, .7, t)
        col.scale = (1, 1, h / 2.4); col.location = (-1.6, -.1, .4 + h / 2)
        col.data.materials[0] = m["red"]
        hot.hide_render = t < .3
        look(t, (0, -10.5, 2.8), (.4, -10, 2.6), 2.2)
    return up

def s_mix():
    m = M(); set_(m)
    a = burst(m, "red", (-.9, .2, 3.1), .8, 46); b = burst(m, "blue", (.9, .2, 3.1), .8, 46)
    c = burst(m, "pur", (0, 0, 2.6), 1.5, 90)
    t1 = text(m["white"], "RED + BLUE", (0, -.5, 4.5), .34); t2 = text(m["pur"], "BAINGANI!", (0, -.6, 4.5), .5)
    def up(t):
        a(smooth(0, .4, t) if t < .5 else 0); b(smooth(0, .4, t) if t < .5 else 0)
        c(smooth(.5, 1, t) if t >= .5 else 0)
        t1.hide_render = t >= .5; t2.hide_render = t < .5
        look(t, (-.8, -10.5, 2.4), (.6, -10, 2.6), 2.3)
    return up

def s_end():
    m = M(); set_(m)
    bs = [burst(m, k, (x, y, z), .8, 44) for k, x, y, z in (("red", -1.1, .3, 3.5), ("green", 1.1, .6, 3.0),
          ("yel", -.9, .9, 1.7), ("blue", 1.0, 0, 1.6), ("pur", 0, 1.2, 4.3))]
    def up(t):
        for i, b in enumerate(bs): b(smooth(.1 * i, .1 * i + .5, t) if t > .1 * i else 0)
        look(t, (-1.2, -10, 2.4), (1.0, -11, 2.8), 2.5)
    return up

def night():
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.004, .006, .022, 1); bg.inputs["Strength"].default_value = 1.0
    bpy.context.scene.view_settings.exposure = 0.0

run([opening("red", 0), opening("green", 1.0), opening("blue", -1.0), s_stars,
     pair(("red", "STRONTIUM"), ("green", "BARIUM"), .8), pair(("yel", "SODIUM"), ("ora", "CALCIUM"), -.8),
     s_jump, s_fall, s_sign, s_blue, s_hot, s_mix, s_end], world=night)
