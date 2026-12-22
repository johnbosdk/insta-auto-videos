"""Test reel: why manhole covers are often round. One scene per run:  python blender/manhole.py SCENE stills|full OUTDIR"""
import math, random, sys
import bpy  # must come before bmesh
import bmesh
from mathutils import Vector

OUT = sys.argv[-1]

def reset(samples=72):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    return sc

def mat(name, c1, c2=None, scale=8, rough=0.5, metal=0.0, bump=0.0, bscale=60, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Base Color"].default_value = (*c1, 1)
    co = nt.nodes.new("ShaderNodeNewGeometry")
    if c2:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 9
        n.inputs["Roughness"].default_value = 0.65
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.66
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c1, 1), (*c2, 1)
        nt.links.new(co.outputs["Position"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    if bump:
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = bscale; n2.inputs["Detail"].default_value = 5
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.08
        nt.links.new(co.outputs["Position"], n2.inputs["Vector"])
        nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def put(o, m, bevel=0.0):
    o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2
    return o

def box(m, size, loc, rot=(0, 0, 0), bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return put(o, m, bevel)

def cyl(m, r, h, loc, rot=(0, 0, 0), v=48, bevel=0.05):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    return put(bpy.context.object, m, bevel)

def rod(m, a, b, r):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(m, r, d.length, (a + b) / 2, v=10, bevel=0)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o

def camera(loc, look, lens, fstop=None):
    loc = Vector(look) + (Vector(loc) - Vector(look)) * 1.15     # room for the reel's slight zoom
    cam = bpy.data.cameras.new("c"); cam.lens = lens
    o = bpy.data.objects.new("c", cam); bpy.context.collection.objects.link(o)
    o.location = loc; d = Vector(look) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o

def light(kind, loc, power, color=(1, 1, 1), size=1.0, look=(0, 0, 0)):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color
    if kind == "AREA": l.size, l.shape = size, "DISK"
    if kind == "SUN": l.angle = 0.02
    o = bpy.data.objects.new("l", l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def render(name):
    bpy.context.scene.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)

# ---------------------------------------------------------------- cricket ball

R, HOLE, TH = 0.80, 0.74, 0.11          # round cover radius, its opening, thickness
S, SH = 1.60, 1.48                      # square cover side, its opening

def smooth(a, b, t):
    x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)

def ring(n, r, square):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        k = r / max(abs(c), abs(s)) if square else r
        out.append((c * k, s * k))
    return out

def band(m, inner, outer, z0, z1):
    me = bpy.data.meshes.new("m"); bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in inner]; b = [bm.verts.new((x, y, z1)) for x, y in outer]
    n = len(a)
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("o", me); bpy.context.collection.objects.link(o)
    me.materials.append(m); return o

def world():
    nt = bpy.context.scene.world.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(24); sky.sun_rotation = math.radians(130); sky.sun_intensity = 0.4
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.11
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    light("AREA", (-2.5, -2.0, 3.0), 70, (1.0, 0.93, 0.82), 2.0)

def mats():
    return dict(
        tar=mat("tar", (0.025, 0.024, 0.023), (0.085, 0.08, 0.074), 38, 0.86, bump=0.9, bscale=55),
        iron=mat("iron", (0.055, 0.048, 0.042), (0.17, 0.095, 0.05), 3.2, 0.42, 0.9, bump=0.35, bscale=45),
        rim=mat("rim", (0.10, 0.09, 0.08), (0.20, 0.13, 0.08), 5, 0.38, 0.9, bump=0.2, bscale=60),
        concrete=mat("concrete", (0.20, 0.18, 0.15), (0.38, 0.35, 0.30), 2.5, 0.9, bump=0.6, bscale=18),
        pit=mat("pit", (0.05, 0.028, 0.018), (0.13, 0.07, 0.04), 5, 0.95, bump=1.0, bscale=14),
        paint=mat("paint", (0.75, 0.73, 0.66), (0.45, 0.43, 0.38), 14, 0.7, bump=0.5, bscale=60),
        yellow=mat("yellow", (0.8, 0.5, 0.02), (0.45, 0.28, 0.01), 7, 0.65, bump=0.4, bscale=40),
        wall=mat("wall", (0.42, 0.22, 0.12), (0.55, 0.36, 0.22), 0.8, 0.9, bump=0.5, bscale=12),
        wall2=mat("wall2", (0.16, 0.28, 0.30), (0.28, 0.40, 0.40), 0.8, 0.9, bump=0.5, bscale=12),
        dark=mat("dark", (0.012, 0.012, 0.014), rough=0.35, metal=0.2))

def road(M, square):
    n = 128
    op = SH / 2 if square else HOLE
    seat = (S / 2 + 0.015) if square else (R + 0.015)
    band(M["tar"], ring(n, seat + 0.16, square), ring(n, 30, True), 0, 0)
    band(M["concrete"], ring(n, seat, square), ring(n, seat + 0.16, square), 0.002, 0.002)   # frame
    band(M["rim"], ring(n, seat, square), ring(n, seat, square), -TH, 0.002)                 # recess wall
    band(M["rim"], ring(n, op, square), ring(n, seat, square), -TH, -TH)                     # the ledge
    band(M["pit"], ring(n, op, square), ring(n, op, square), -4.0, -TH)                      # shaft
    band(M["dark"], ring(n, 0.02, square), ring(n, op, square), -4.0, -4.0)
    for k in range(9):                                                                       # ladder rungs
        rod(M["rim"], (-0.28, op - 0.09, -0.45 - k * 0.3), (0.28, op - 0.09, -0.45 - k * 0.3), 0.025)
    for y in range(-24, 25, 4):
        box(M["paint"], (0.16, 2.0, 0.006), (-3.1, y, 0.003), bevel=0)
    for y in range(-24, 25, 1):
        box(M["yellow"] if y % 2 else M["paint"], (0.34, 0.98, 0.22), (3.6, y, 0.11), bevel=0.04)
    box(M["concrete"], (2.4, 60, 0.18), (5.0, 0, 0.09))
    for k in range(-6, 8):
        h = random.uniform(2.6, 5.0); m = M["wall"] if k % 2 else M["wall2"]
        box(m, (2.0, 3.9, h), (7.4, k * 4.0, h / 2), bevel=0.06)
        box(M["concrete"], (0.45, 4.0, 0.12), (6.3, k * 4.0, 2.35))
        for dy in (-1.0, 1.0):
            box(M["dark"], (0.06, 0.9, 1.0), (6.38, k * 4.0 + dy, 1.5), bevel=0.02)
    for _ in range(700):                                                                     # grit
        x, y = random.uniform(-4, 3.3), random.uniform(-6, 6)
        if max(abs(x), abs(y)) < seat + 0.2: continue
        bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(.005, .014), subdivisions=1, location=(x, y, .003))
        put(bpy.context.object, M["tar"])

def cover(M, square):
    """The lid with raised pattern; its origin is the middle of its thickness."""
    root = bpy.data.objects.new("cover", None); bpy.context.collection.objects.link(root)
    def own(o): o.parent = root; return o
    if square:
        own(box(M["iron"], (S, S, TH), (0, 0, 0), bevel=0.025))
        for i in range(-5, 6):
            for j in range(-5, 6):
                own(box(M["rim"], (0.075, 0.075, 0.025), (i * 0.125, j * 0.125, TH / 2 + .006), (0, 0, math.pi / 4), 0.012))
        for k in (-1, 1):
            own(box(M["rim"], (S - 0.08, 0.05, 0.03), (0, k * (S / 2 - 0.07), TH / 2 + .008), bevel=0.012))
            own(box(M["rim"], (0.05, S - 0.08, 0.03), (k * (S / 2 - 0.07), 0, TH / 2 + .008), bevel=0.012))
    else:
        own(cyl(M["iron"], R, TH, (0, 0, 0), v=128, bevel=0.022))
        for rr, w in ((R - 0.07, 0.026), (R * 0.66, 0.018), (R * 0.30, 0.018)):
            bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=w, major_segments=128, location=(0, 0, TH / 2))
            own(put(bpy.context.object, M["rim"]))
        for count, rr, ln in ((12, R * 0.48, 0.15), (24, R * 0.79, 0.11)):
            for i in range(count):
                a = 2 * math.pi * i / count
                own(box(M["rim"], (ln, 0.05, 0.026), (rr * math.cos(a), rr * math.sin(a), TH / 2 + .006), (0, 0, a), 0.012))
        for x in (-0.13, 0.13):
            own(cyl(M["dark"], 0.035, 0.012, (x, 0, TH / 2 + .002), v=24, bevel=0))
    return root

def glow(color, power=5.0):
    m = bpy.data.materials.new("g"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = power
    return m

# ---- the seven scenes: build(M) returns update(t) with t from 0 to 1 --------------------------------
def s0(M):
    road(M, False); c = cover(M, False); c.location = (0, 0, -TH / 2 + 0.012)
    def up(t):
        a = math.radians(-100 + 22 * t); d = 5.4 - 1.5 * smooth(0, 1, t)
        camera((d * math.cos(a), d * math.sin(a), 3.3 - 0.7 * t), (0, 0, 0.0), 58, 1.6)
    return up

def s1(M):
    road(M, True); c = cover(M, True)
    def up(t):
        lift, turn, drop = smooth(0.0, 0.35, t), smooth(0.25, 0.6, t), smooth(0.66, 1.0, t)
        c.rotation_euler = (math.radians(90) * turn, 0, math.radians(45) * turn)
        c.location = (0, 0, -TH / 2 + 1.45 * lift - 4.0 * drop * drop)
        camera((-2.6, -4.6, 4.4), (0, 0, 0.35), 48)
    return up

def s2(M):
    road(M, True)
    h = SH / 2
    side = rod(glow((0.02, 0.55, 1.0)), (-h, -h, 0.05), (h, -h, 0.05), 0.04)
    diag = rod(glow((1.0, 0.08, 0.02)), (-h, -h, 0.05), (h, h, 0.05), 0.04)
    ls, ld = SH, SH * math.sqrt(2)
    def up(t):
        for o, a, b, k in ((side, (-h, -h), (h, -h), smooth(0.02, 0.3, t)), (diag, (-h, -h), (h, h), smooth(0.38, 0.75, t))):
            k = max(0.001, k)
            o.scale = (1, 1, k); o.location = (a[0] + (b[0] - a[0]) * k / 2, a[1] + (b[1] - a[1]) * k / 2, 0.05)
        camera((0.0, -2.75 + 0.5 * t, 6.2 - 0.4 * t), (0, -0.75, 0), 55)     # hole sits above the captions
    return up

def s3(M):
    road(M, False); c = cover(M, False); c.location = (0, 0, -TH / 2 + 0.012)
    y = glow((1.0, 0.6, 0.02))
    lines = []
    for i in range(4):
        a = i * math.pi / 4
        lines.append(rod(y, (-R * math.cos(a), -R * math.sin(a), 0.11), (R * math.cos(a), R * math.sin(a), 0.11), 0.024))
    def up(t):
        for i, o in enumerate(lines):
            k = max(0.001, smooth(0.05 + 0.2 * i, 0.2 + 0.2 * i, t)); o.scale = (1, 1, k)
        camera((0.0, -1.6 - 0.3 * t, 4.9 - 0.5 * t), (0, 0, 0), 58)
    return up

def s4(M):
    road(M, False); c = cover(M, False)
    rest = math.sqrt(R * R - HOLE * HOLE)        # an upright disc catches on the opening's two edges
    def up(t):
        lift, turn, fall = smooth(0.0, 0.3, t), smooth(0.12, 0.42, t), smooth(0.5, 0.68, t)
        z = -TH / 2 + 1.6 * lift
        z = z + (rest - 0.0 - z) * fall * fall
        bounce = 0.12 * abs(math.sin((t - 0.68) * 26)) * math.exp(-(t - 0.68) * 9) if t > 0.68 else 0
        c.location = (0, 0, z + bounce)
        c.rotation_euler = (math.radians(90) * turn, 0, math.radians(22) * turn)
        camera((-2.2, -4.4, 3.3), (0, 0, 0.35), 52)
    return up

def s5(M):
    road(M, False); c = cover(M, False)
    bpy.ops.mesh.primitive_plane_add(size=0.01, location=(0, 0, -9))
    lid = cyl(M["iron"], R, TH, (0, 0, -TH / 2 + 0.012), v=128, bevel=0.022)     # the hole stays covered
    def up(t):
        y = -2.2 + 3.8 * t
        c.location = (-1.75, y, R)
        c.rotation_mode = "YXZ"                  # stand it up first, then spin about its axle
        c.rotation_euler = (-y / R, math.radians(-90), 0)
        camera((-6.2, -2.4 + 3.0 * t, 2.1), (-1.2, y * 0.9, 0.65), 46, 2.0)
    return up

def s6(M):
    road(M, False); c = cover(M, False); c.location = (0, 0, -TH / 2 + 0.012)
    def up(t):
        k = smooth(0, 1, t)
        camera((-1.2 - 0.8 * k, -4.0 - 3.0 * k, 2.2 + 2.2 * k), (0.5 * k, 0.8 * k, 0.2), 40)
    return up

def main():
    i, mode, out = int(sys.argv[-3]), sys.argv[-2], sys.argv[-1]
    random.seed(11)
    sc = reset(20 if mode == "full" else 24)
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.render.use_persistent_data = True
    sc.view_settings.exposure = 1.05
    sc.cycles.use_adaptive_sampling = True
    world()
    up = (s0, s1, s2, s3, s4, s5, s6)[i](mats())
    frames = [0.55, 0.95] if mode == "stills" else [k / 47 for k in range(48)]
    for n, t in enumerate(frames):
        old = sc.camera
        up(t)
        if old: bpy.data.objects.remove(old)
        render(f"s{i}-{n:03d}")

main()
