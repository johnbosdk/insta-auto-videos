"""29 Dec 2026 (18:00): why does the year start on 1 January? Old Roman year: ten months from March (so December
= tenth). January and February were added; from 153 BC Roman consuls took office on 1 January; Julius Caesar's
calendar (46 BC had 445 days) kept it; Europe later used other dates; 1582 reform, British India from 1752.
Scenes 0-3 are covered by a ready opening clip. Run: python FILE SCENE stills|full OUTDIR"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *
PI = math.pi

def M():
    return dict(wood=mat("wood", (0.11, 0.045, 0.015), (0.22, 0.10, 0.035), scale=3, rough=0.45, bump=0.2, bscale=30),
                wall=mat("wall", (0.035, 0.02, 0.06), (0.06, 0.035, 0.09), scale=2, rough=0.7),
                marble=mat("marble", (0.55, 0.50, 0.42), (0.78, 0.74, 0.66), scale=3, rough=0.3),
                paper=mat("paper", (0.80, 0.76, 0.66), rough=0.8), ink=mat("ink", (0.02, 0.015, 0.012), rough=0.6),
                red=mat("red", (0.35, 0.02, 0.015), rough=0.45), teal=mat("teal", (0.01, 0.16, 0.19), rough=0.4),
                brass=mat("brass", (0.75, 0.48, 0.12), rough=0.25, metal=1.0),
                sun=glow((1.0, 0.45, 0.03), 2.2), sea=mat("sea", (0.01, 0.10, 0.42), rough=0.35),
                white=glow((1, 1, 1), 1.4), orange=glow((1.0, 0.32, 0.0), 1.1))

def text(m, body, loc, size=0.3, flat=False):
    c = bpy.data.curves.new("t", "FONT"); c.body = body; c.size = size; c.extrude = 0.008
    c.align_x = c.align_y = "CENTER"; c.materials.append(m)
    o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (PI / 2, 0, 0); o.visible_shadow = False
    return o

def column(m, x, y):
    box(m["marble"], (1.0, 1.0, 0.25), (x, y, 0.12))
    cyl(m["marble"], 0.33, 4.4, (x, y, 2.45))
    for i in range(10):
        a = 2 * PI * i / 10
        cyl(m["marble"], 0.05, 4.2, (x + 0.33 * math.cos(a), y + 0.33 * math.sin(a), 2.45))
    box(m["marble"], (1.0, 1.0, 0.25), (x, y, 4.75))

def room(m, pillars=True):
    box(m["wood"], (18, 24, 0.4), (0, -6, -0.2))
    box(m["wall"], (20, 0.2, 14), (0, 4.6, 6))
    if pillars:
        for x in (-3.4, 3.4): column(m, x, 3.0)
    light("AREA", (-3, -4, 6), 260, (1.0, 0.88, 0.72), 3.0, (0, 0, 1))
    light("AREA", (4, -2, 4), 90, (0.7, 0.82, 1.0), 2.0, (0, 0, 1))

def block(m, key, name, x, z, w=0.74, h=0.62, y=0.0):
    """A month stone: a slab with its name on the front. Returns its parts so it can move as one."""
    a = box(m[key], (w, 0.4, h), (x, y, z), bevel=0.06)
    t = text(m["white"], name, (x, y - 0.23, z), 0.26)
    return [a, t]

def lift(parts, z, y=0.0):
    parts[0].location.z = parts[1].location.z = z

def look(t, a, b, z=1.6, lens=50):
    camera(tuple(p + (q - p) * smooth(0, 1, t) for p, q in zip(a, b)), (0, 0, z), lens)

def show(parts, on):
    for o in parts: o.hide_render = not on

OLD = ["MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

def ten(m, z0=0.55):
    """Ten month stones in two rows of five."""
    return [block(m, "teal" if i >= 6 else "red", n, -1.68 + 0.84 * (i % 5), z0 + (1.55 if i < 5 else 0.55))
            for i, n in enumerate(OLD)]

def calendar(m, top, big, z=1.9):
    box(m["paper"], (2.2, 0.3, 2.4), (0, 0, z), bevel=0.05)
    box(m["red"], (2.2, 0.34, 0.6), (0, 0, z + 0.95), bevel=0.05)
    for x in (-0.6, 0.6): cyl(m["brass"], 0.1, 0.45, (x, 0, z + 1.33), rot=(PI / 2, 0, 0))
    return [text(m["white"], top, (0, -0.2, z + 0.95), 0.34), text(m["ink"], big, (0, -0.19, z - 0.2), 1.25)]

def opening(pull):
    def build():
        m = M(); room(m); calendar(m, "DECEMBER", "31")
        def up(t): look(t, (0, -10, 3.4), (pull, -9, 3.0), 1.9)
        return up
    return build

def s_names():
    m = M(); room(m); stones = ten(m)
    text(m["orange"], "DEC = 10", (0, -0.3, 3.3), 0.5)
    def up(t):
        for i, p in enumerate(stones):
            k = smooth(0.1 + 0.07 * i, 0.2 + 0.07 * i, t) if i >= 6 else 0
            p[0].location.y = -0.45 * k; p[1].location.y = -0.45 * k - 0.23
        look(t, (-1.6, -10.5, 3.8), (0.8, -10, 3.2), 1.5)
    return up

def s_added():
    m = M(); room(m); ten(m, 0.0)
    new = [block(m, "brass", n, x, 3.0, 1.2, 0.7) for n, x in (("JAN", -0.75), ("FEB", 0.75))]
    def up(t):
        for i, p in enumerate(new): lift(p, 6.0 - 2.9 * smooth(0.1 + 0.25 * i, 0.45 + 0.25 * i, t))
        look(t, (0, -11, 3.8), (0, -10.5, 3.2), 1.7)
    return up

def chair(m):
    box(m["marble"], (2.6, 2.0, 0.4), (0, 0.2, 0.2))
    box(m["red"], (1.3, 1.1, 0.22), (0, 0.1, 1.35))
    box(m["brass"], (1.3, 0.22, 1.7), (0, 0.65, 2.25))
    for x in (-0.75, 0.75):
        box(m["brass"], (0.2, 1.1, 0.2), (x, 0.1, 1.85))
        for y in (-0.35, 0.55): rod(m["brass"], (x, y, 0.4), (x, y, 1.75), 0.09)

def s_chair():
    m = M(); room(m); chair(m)
    d = text(m["orange"], "1 JAN", (0, -0.6, 3.55), 0.55)
    text(m["white"], "153 BC", (0, -1.1, 0.75), 0.34)
    def up(t):
        d.hide_render = t < 0.35
        look(t, (2.6, -9, 3.6), (-0.6, -9.5, 3.2), 1.8)
    return up

def s_season():
    m = M(); room(m); calendar(m, "JANUARY", "1", 1.6)
    text(m["orange"], "SARKARI DIN", (0, -0.4, 3.75), 0.36)
    def up(t): look(t, (-2.4, -9.5, 3.0), (1.2, -9, 3.4), 1.8)
    return up

def orbit(m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.55, location=(0, 0, 1.9), segments=48, ring_count=24)
    put(bpy.context.object, m["sun"])
    for i in range(72):
        a = 2 * PI * i / 72
        cyl(m["brass"], 0.025, 0.05, (1.75 * math.cos(a), 1.2 * math.sin(a), 1.9))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, location=(1.75, 0, 1.9), segments=32, ring_count=16)
    return put(bpy.context.object, m["sea"])

def s_caesar():
    m = M(); room(m); e = orbit(m)
    text(m["white"], "CAESAR: 46 BC", (0, -1.3, 3.75), 0.34)
    text(m["orange"], "365 DIN", (0, -1.3, 0.35), 0.4)
    def up(t):
        a = -PI / 2 + 2 * PI * t
        e.location = (1.75 * math.cos(a), 1.2 * math.sin(a), 1.9)
        look(t, (0, -11, 4.8), (0, -10.5, 4.0), 1.8)
    return up

def s_long():
    m = M(); room(m)
    pages = [box(m["paper"], (1.9, 1.4, 0.055), (0, 0, 0.1 + 0.068 * i), rot=(0, 0, 0.05 * math.sin(i * 2.4)),
                 bevel=0.01) for i in range(32)]
    n = text(m["orange"], "445 DIN!", (0, -0.9, 3.4), 0.7)
    def up(t):
        for i, p in enumerate(pages): p.hide_render = i > 6 + 26 * smooth(0, 0.6, t)
        n.hide_render = t < 0.45
        look(t, (-2.2, -9, 4.2), (0.6, -9, 3.4), 1.5)
    return up

def s_march():
    m = M(); room(m)
    a = [block(m, k, n, x, 1.6, 1.15, 1.4) for k, n, x in (("red", "1 JAN", -1.3), ("teal", "25 MAR", 0),
                                                           ("sea", "25 DEC", 1.3))]
    text(m["white"], "NAYA SAAL KAB?", (0, -0.4, 3.4), 0.33)
    def up(t):
        for i, p in enumerate(a): lift(p, 1.6 + 0.35 * max(0, math.sin(2 * PI * (1.5 * t - i / 3))))
        look(t, (1.4, -10, 3.4), (-1.0, -10, 3.0), 1.8)
    return up

def s_fix():
    m = M(); room(m); calendar(m, "JANUARY", "1", 1.6)
    a = text(m["orange"], "1582", (0, -0.4, 3.85), 0.55)
    b = text(m["white"], "ENGLAND: 1752", (0, -0.6, 0.15), 0.3)
    def up(t):
        b.hide_render = t < 0.5
        look(t, (1.8, -10, 3.6), (-1.2, -9.5, 3.0), 1.8)
    return up

def s_end():
    m = M(); room(m); calendar(m, "JANUARY", "1")
    bits = []
    for i in range(70):
        x, y = 2.2 * math.sin(i * 12.9), 0.9 * math.sin(i * 7.3) - 0.8
        o = box(m[("sun", "red", "sea", "brass")[i % 4]], (0.09, 0.02, 0.14), (x, y, 4), rot=(i, i * 2, i * 3))
        bits.append((o, 4.2 + 2.5 * abs(math.sin(i * 3.1))))
    def up(t):
        for o, z in bits: o.location.z = max(0.05, z - 3.2 * t)
        look(t, (-1.8, -9.5, 3.2), (1.4, -10, 3.6), 1.8)
    return up

def dim():
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.12, 0.10, 0.16, 1); bg.inputs["Strength"].default_value = 1.0
    bpy.context.scene.view_settings.exposure = 0.0

run([opening(0), opening(1.0), opening(-1.0), opening(0.5), s_names, s_added, s_chair, s_season, s_caesar, s_long,
     s_march, s_fix, s_end], world=dim)
