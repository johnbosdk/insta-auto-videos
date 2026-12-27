"""27 Dec 2026 (20:30) reel: why does hot water crack a glass? Glass conducts heat slowly, so the inner layer
heats and expands while the outer layer is still cold; that stretches the outer layer, and glass is weak in
tension. Thicker walls make a bigger difference. Borosilicate expands about a third as much as soda-lime glass.
Scenes 0-3 are covered by a ready opening clip. Run: python FILE SCENE stills|full OUTDIR"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *
PI = math.pi

def link(o):
    bpy.context.collection.objects.link(o); return o

def lathe(m, prof, a0=0.0, a1=2 * PI, loc=(0, 0, 0), n=72):
    """Revolves a closed (r, z) profile about z; a part turn gets end faces, so a half shows its cut section."""
    full = abs(a1 - a0 - 2 * PI) < 1e-6
    steps = n if full else n + 1
    k = len(prof); vs, fs = [], []
    for i in range(steps):
        a = a0 + (a1 - a0) * i / n
        vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for i in range(n):
        i2 = (i + 1) % steps
        for j in range(k):
            j2 = (j + 1) % k
            fs.append((i * k + j, i2 * k + j, i2 * k + j2, i * k + j2))
    if not full:
        fs += [tuple(range(k))[::-1], tuple((steps - 1) * k + j for j in range(k))]
    me = bpy.data.meshes.new("l"); me.from_pydata(vs, [], fs); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new("l", me)); o.location = loc; me.materials.append(m)
    return o

def clear(tint, rough=0.02, ior=1.45):
    m = bpy.data.materials.new("c"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in (("Base Color", (*tint, 1)), ("Transmission Weight", 1.0), ("Roughness", rough), ("IOR", ior)):
        b.inputs[k].default_value = v
    return m

def M():
    return dict(wood=mat("wood", (0.11, 0.045, 0.015), (0.22, 0.10, 0.035), scale=3, rough=0.45, bump=0.2, bscale=30),
                tile=mat("tile", (0.012, 0.045, 0.075), (0.02, 0.07, 0.11), scale=1, rough=0.35),
                glass=clear((0.93, 0.98, 0.97)), water=clear((0.80, 0.93, 0.98), 0.0, 1.33),
                steel=mat("steel", (0.62, 0.62, 0.64), rough=0.22, metal=1.0),
                dark=mat("dark", (0.02, 0.02, 0.025), rough=0.4),
                hot=glow((0.8, 0.04, 0.0), 0.55), cold=glow((0.0, 0.10, 0.8), 0.55),
                warm=glow((0.75, 0.22, 0.0), 0.28), white=glow((1, 1, 1), 1.6),
                orange=glow((1.0, 0.30, 0.0), 1.1), blue=glow((0.08, 0.50, 1.0), 1.2))

def room(m):
    box(m["wood"], (16, 22, 0.4), (0, -6, -0.2))
    for i in range(-5, 6):
        for k in range(7):
            box(m["tile"], (0.97, 0.1, 0.97), (i, 4.2, 0.5 + k), bevel=0.03)
    light("AREA", (-3, -4, 6), 170, (1.0, 0.90, 0.78), 3.0, (0, 0, 1))
    light("AREA", (4, -2, 3), 60, (0.7, 0.85, 1.0), 2.0, (0, 0, 1))

def label(m, text, loc, size=0.42):
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.size = size; c.extrude = 0.012
    c.align_x = c.align_y = "CENTER"; c.materials.append(m)
    o = link(bpy.data.objects.new("t", c)); o.location = loc; o.rotation_euler = (PI / 2, 0, 0)
    o.visible_shadow = False
    return o

def arrow(m, a, b, r=0.06):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    parts = [rod(m, a, b - d * 0.2, r)]
    bpy.ops.mesh.primitive_cone_add(radius1=r * 2.6, depth=0.3, location=b - d * 0.1)
    c = bpy.context.object; c.rotation_mode = "QUATERNION"; c.rotation_quaternion = d.to_track_quat("Z", "Y")
    parts.append(put(c, m))
    for p in parts: p.visible_shadow = False
    return parts

def wall(r0, r1, h=2.4, z=0.0):
    return [(r0, z), (r1, z), (r1, z + h), (r0, z + h)]

def tumbler(m, x=0.0, t=0.16, r=1.0, a0=0.0, a1=2 * PI):
    lathe(m, [(0, 0.001), (r, 0.001), (r, 2.4), (r - t, 2.4), (r - t, 0.25), (0, 0.25)], a0, a1, (x, 0, 0))

def water(m, r, h, x=0.0, a0=0.0, a1=2 * PI):
    return lathe(m, [(0, 0.26), (r, 0.26), (r, h), (0, h)], a0, a1, (x, 0, 0))

def crack(m, r, x=0.0, z0=2.4, zig=((0, 0), (0.07, -0.3), (-0.05, -0.55), (0.1, -0.9), (0.0, -1.2), (0.16, -1.6), (0.1, -2.0))):
    pts = [(x + r * math.sin(a), -r * math.cos(a) - 0.015, z0 + dz) for a, dz in zig]
    segs = [rod(m["white"], p, q, 0.014) for p, q in zip(pts, pts[1:])]
    segs += [rod(m["white"], pts[i], (pts[i][0] + s * 0.22, pts[i][1] + 0.02, pts[i][2] - 0.2), 0.008)
             for i, s in ((2, -1), (4, 1))]
    return segs

def reveal(objs, k):
    for i, o in enumerate(objs): o.hide_render = i >= k * len(objs)

def look(t, a, b, z=1.3, lens=50):
    cam = tuple(p + (q - p) * smooth(0, 1, t) for p, q in zip(a, b))
    camera(cam, (0, 0, z), lens)

def kettle(m, loc):
    x, y, z = loc
    cyl(m["steel"], 0.7, 0.9, (x, y, z), rot=(0, -0.5, 0), bevel=0.2)
    rod(m["steel"], (x - 0.45, y, z + 0.1), (x - 1.15, y, z + 0.2), 0.11)
    cyl(m["dark"], 0.16, 0.2, (x + 0.27, y, z + 0.52), rot=(0, -0.5, 0))
    return (x - 1.15, y, z + 0.2)

def opening(pull):
    def build():
        m = M(); room(m); tumbler(m["glass"])
        tip = kettle(m, (1.55, 0, 3.5))
        rod(m["water"], tip, (0.15, 0, 0.3), 0.07); water(m["water"], 0.82, 1.3)
        c = crack(m, 1.0)
        def up(t):
            reveal(c, smooth(0.3, 0.9, t)); look(t, (0, -10, 3.4), (pull, -9, 3.0), 1.8)
        return up
    return build

def section(m, x, t, r=1.0, inner="hot", outer="cold", labels=True):
    """Back half of a glass, cut at the front: the wall's inner and outer layers show as two colours."""
    mid = r - t / 2
    a = lathe(m[inner], wall(r - t, mid), 0, PI, (x, 0, 0))
    b = lathe(m[outer], wall(mid, r), 0, PI, (x, 0, 0))
    lathe(m["glass"], [(0, 0.001), (r, 0.001), (r, 0.0), (0, 0.0)], 0, PI, (x, 0, 0))
    box(m["steel"], (2 * r, 0.05, 0.08), (x, 0.02, 0.04))
    return a, b

def s_inner():
    m = M(); room(m); inner, _ = section(m, 0, 0.5, 1.4, outer="glass")
    w = water(m["warm"], 0.89, 2.0, 0, 0, PI)
    ar = [arrow(m["orange"], (s * 0.25, -0.12, z), (s * 0.9, -0.12, z)) for s in (-1, 1) for z in (0.8, 1.6)]
    label(m["orange"], "ANDAR: GARAM", (0, -0.2, 3.1))
    def up(t):
        for p in ar: reveal(p, 1 if t > 0.25 else 0)
        inner.scale = (1 + 0.04 * smooth(0.2, 0.9, t),) * 2 + (1,)
        look(t, (0, -11, 3.6), (0, -9.5, 3.0), 1.5)
    return up

def s_outer():
    m = M(); room(m); section(m, 0, 0.5, 1.4); water(m["warm"], 0.89, 2.0, 0, 0, PI)
    label(m["blue"], "BAHAR: THANDA", (0, -0.2, 3.1))
    def up(t): look(t, (-2.5, -10, 3.2), (0.8, -9.8, 3.4), 1.5)
    return up

def s_push():
    m = M(); room(m); inner, outer = section(m, 0, 0.5, 1.4)
    push = [arrow(m["orange"], (s * 0.2, -0.12, z), (s * 0.88, -0.12, z), 0.08) for s in (-1, 1) for z in (0.7, 1.7)]
    pull = [arrow(m["blue"], (s * 1.27, -0.12, 1.25), (s * 1.27, -0.12, z), 0.06) for s in (-1, 1) for z in (2.75, 0.15)]
    label(m["blue"], "BAHAR WALI KHINCHTI", (0, -0.2, 3.25), 0.34)
    def up(t):
        for p in push: reveal(p, 1 if t > 0.1 else 0)
        for p in pull: reveal(p, 1 if t > 0.45 else 0)
        k = 1 + 0.05 * smooth(0.3, 0.9, t); inner.scale = outer.scale = (k, k, 1)
        look(t, (0, -10, 3.2), (0, -10.5, 2.8), 1.55)
    return up

def s_crack():
    m = M(); room(m); tumbler(m["glass"], t=0.3); water(m["warm"], 0.68, 1.7); c = crack(m, 1.0)
    w = label(m["orange"], "CHATAK!", (0, -0.6, 3.15), 0.62)
    def up(t):
        k = smooth(0.45, 0.7, t); reveal(c, k); w.hide_render = k < 0.5
        look(t, (1.6, -9, 3.0), (0, -7.6, 2.4), 1.55)
    return up

def s_thick():
    m = M(); room(m); section(m, -1.15, 0.5, 0.95); section(m, 1.15, 0.12, 0.95, inner="warm", outer="warm")
    label(m["orange"], "MOTA", (-1.15, -0.2, 2.9)); label(m["white"], "PATLA", (1.15, -0.2, 2.9))
    def up(t): look(t, (-1.2, -11.5, 3.6), (0.6, -11, 3.2), 1.5)
    return up

def s_boro():
    m = M(); room(m); tumbler(m["glass"], -1.15, r=0.8); tumbler(m["glass"], 1.15, r=0.8)
    a = box(m["hot"], (1.5, 0.2, 0.18), (-1.15, -0.9, 3.0)); b = box(m["cold"], (0.5, 0.2, 0.18), (1.15, -0.9, 3.0))
    label(m["white"], "AAM KAANCH", (-1.15, -0.95, 3.45), 0.28); label(m["white"], "BOROSILICATE", (1.15, -0.95, 3.45), 0.28)
    label(m["orange"], "~3x", (-1.15, -0.95, 2.6), 0.32); label(m["blue"], "1x", (1.15, -0.95, 2.6), 0.32)
    def up(t):
        k = max(0.05, smooth(0.1, 0.7, t)); a.scale.x = b.scale.x = k
        look(t, (0, -11.5, 4.0), (0, -10.5, 3.2), 1.7)
    return up

def s_steel():
    m = M(); room(m)
    heat = mat("heat", (0.62, 0.62, 0.64), rough=0.25, metal=1.0)
    lathe(heat, [(0, 0.001), (1.0, 0.001), (1.06, 2.4), (0.98, 2.4), (0.93, 0.15), (0, 0.15)])
    water(m["warm"], 0.9, 2.1)
    b = heat.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (1, 0.2, 0.02, 1)
    label(m["white"], "STEEL: CRACK NAHI", (0, -1.1, 3.2), 0.36)
    def up(t):
        b.inputs["Emission Strength"].default_value = 0.5 * smooth(0.1, 0.8, t)
        look(t, (-2.0, -9, 3.6), (1.5, -9, 3.0), 1.5)
    return up

def s_warm():
    m = M(); room(m); tumbler(m["glass"])
    tip = kettle(m, (1.55, 0, 3.5))
    st = rod(m["water"], tip, (0.15, 0, 0.3), 0.045)
    w = water(m["warm"], 0.82, 1.2)
    label(m["orange"], "PEHLE GUNGUNA", (-0.5, -1.1, 3.35), 0.36)
    def up(t):
        w.scale.z = 0.35 + 0.65 * smooth(0, 1, t)
        look(t, (0.5, -10.5, 3.6), (-0.8, -10, 3.2), 1.8)
    return up

def s_end():
    m = M(); room(m); tumbler(m["glass"], t=0.3); crack(m, 1.0)
    lathe(m["water"], [(0, 0.002), (1.7, 0.002), (1.6, 0.03), (0, 0.05)], loc=(0.3, -0.4, 0))
    def up(t): look(t, (-2.2, -8, 3.2), (2.0, -9.5, 4.0), 1.2)
    return up

def dim():
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.10, 0.13, 0.18, 1); bg.inputs["Strength"].default_value = 1.0
    bpy.context.scene.view_settings.exposure = 0.0

run([opening(0), opening(1.0), opening(-1.0), opening(0.5), s_inner, s_outer, s_push, s_crack, s_thick, s_boro,
     s_steel, s_warm, s_end], world=dim)
