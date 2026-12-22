"""Test only: two realistic stills made with Blender (Cycles), everything modelled here, no outside assets."""
import math, random, sys
import bpy
from mathutils import Vector

random.seed(4)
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
def ball():
    sc = reset(96)
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.006, 0.008, 0.012, 1)
    leather = mat("leather", (0.20, 0.004, 0.003), (0.36, 0.015, 0.008), 3.5, 0.30, bump=0.35, bscale=55, coat=0.5)
    thread = mat("thread", (0.72, 0.62, 0.42), rough=0.75, bump=0.4, bscale=200)
    groove = mat("groove", (0.06, 0.002, 0.002), rough=0.55)
    root = bpy.data.objects.new("root", None); bpy.context.collection.objects.link(root)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=160, ring_count=96)
    s = put(bpy.context.object, leather); bpy.ops.object.shade_smooth(); s.parent = root
    for off in (-0.13, -0.045, 0.045, 0.13):
        rr = math.sqrt(1 - off * off)
        bpy.ops.mesh.primitive_torus_add(major_radius=rr + 0.004, minor_radius=0.012, major_segments=200, location=(0, 0, off))
        t = put(bpy.context.object, groove); t.parent = root
        n = 84
        for i in range(n):
            a = 2 * math.pi * i / n + (0.02 if off > 0 else 0)
            p = Vector((math.cos(a) * rr, math.sin(a) * rr, off))
            tang = Vector((-math.sin(a), math.cos(a), 0))
            up = Vector((0, 0, 1)) * (1 if off > 0 else -1)
            d = (tang * 0.8 + up * 0.75).normalized() * 0.033
            o = rod(thread, p * 1.012 - d, p * 1.012 + d, 0.0105); o.parent = root
    root.rotation_euler = (math.radians(-10), math.radians(76), math.radians(20))
    grass = mat("pitch", (0.02, 0.045, 0.008), (0.09, 0.11, 0.02), 14, 0.9, bump=0.8, bscale=40)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -1.03)); put(bpy.context.object, grass)
    for _ in range(2600):
        x, y = random.uniform(-4, 4), random.uniform(-3.2, 6)
        rod(grass, (x, y, -1.03), (x + random.uniform(-.05, .05), y + random.uniform(-.05, .05), -1.03 + random.uniform(.06, .16)), 0.006)
    light("AREA", (-3, -2.5, 3), 190, (1.0, 0.95, 0.88), 2.0)
    light("AREA", (3.2, 1.8, 1.6), 260, (0.45, 0.65, 1.0), 1.2)
    light("AREA", (0.5, 3, 3.5), 200, (1.0, 0.8, 0.55), 1.0)
    camera((0, -9.6, 1.9), (0, 0, -0.02), 75, 0.7)
    render("1-cricket-ball")

# ---------------------------------------------------------------- bridge pillar in a river
def bridge():
    sc = reset(64)
    nt = sc.world.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(14); sky.sun_rotation = math.radians(118); sky.sun_intensity = 0.35
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.12
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    concrete = mat("concrete", (0.22, 0.20, 0.17), (0.46, 0.43, 0.37), 0.7, 0.85, bump=0.5, bscale=5)
    wet = mat("wet", (0.05, 0.055, 0.04), (0.12, 0.11, 0.08), 2, 0.25, bump=0.3, bscale=6)
    steel = mat("steel", (0.16, 0.07, 0.03), (0.33, 0.17, 0.07), 1.6, 0.55, 0.7, bump=0.3, bscale=9)
    yellow = mat("yellow", (0.75, 0.36, 0.01), (0.55, 0.27, 0.02), 3, 0.45, 0.3)
    dark = mat("dark", (0.02, 0.02, 0.022), rough=0.5, metal=0.5)
    water = mat("water", (0.045, 0.075, 0.05), (0.09, 0.095, 0.055), 0.06, 0.07)
    nt_w = water.node_tree; bsdf = nt_w.nodes["Principled BSDF"]
    geo = nt_w.nodes.new("ShaderNodeNewGeometry"); last = None
    for scale, dist in ((0.35, 0.30), (1.6, 0.07)):
        n = nt_w.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 3
        bp = nt_w.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = dist; bp.inputs["Strength"].default_value = 0.8
        nt_w.links.new(geo.outputs["Position"], n.inputs["Vector"]); nt_w.links.new(n.outputs["Fac"], bp.inputs["Height"])
        if last: nt_w.links.new(last.outputs["Normal"], bp.inputs["Normal"])
        last = bp
    nt_w.links.new(last.outputs["Normal"], bsdf.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=1600, location=(0, 0, 0)); put(bpy.context.object, water)
    # open cofferdam: a ring of steel sheet piles with walers, dry floor, and the pier rising inside it
    R = 7.0
    for i in range(96):
        a = 2 * math.pi * i / 96
        r = R + (0.22 if i % 2 else 0)
        box(steel, (0.34, 0.5, 4.2), (r * math.cos(a), r * math.sin(a), 0.9 + random.uniform(-.04, .04)), (0, 0, a), 0.05)
    for z in (1.0, 2.6):
        bpy.ops.mesh.primitive_torus_add(major_radius=R - 0.35, minor_radius=0.14, major_segments=120, location=(0, 0, z))
        put(bpy.context.object, dark)
    cyl(wet, R - 0.2, 0.3, (0, 0, 0.12), v=96)
    cyl(concrete, 4.3, 1.4, (0, 0, 0.95), bevel=0.15)
    for x in (-1.9, 1.9):
        for k in range(9):
            cyl(concrete, 1.25, 1.55, (x, 0, 2.4 + k * 1.57), v=48, bevel=0.07)
    box(concrete, (8.6, 3.4, 1.5), (0, 0, 16.9), bevel=0.3)
    for x in (-3.4, 3.4):
        for y in (-1.0, 1.0):
            for k in range(6):
                rod(dark, (x + k * 0.12 - .3, y, 17.6), (x + k * 0.12 - .3, y, 19.0), 0.045)
    # finished piers and deck far behind
    for k in range(1, 6):
        y = 48 * k
        for x in (-1.9, 1.9): cyl(concrete, 1.25, 17, (x - 2.0 * k, y, 8), bevel=0.1)
        box(concrete, (8.6, 3.4, 1.5), (-2.0 * k, y, 16.9), bevel=0.3)
        if k > 1: box(concrete, (6.5, 48, 2.4), (-2.0 * k + 1, y - 24, 18.9), (0, 0, math.radians(2.4)), 0.3)
    # barge with a crane
    box(dark, (7, 12, 1.4), (13.5, 3, 0.55), bevel=0.3); box(yellow, (7.05, 12.05, 0.18), (13.5, 3, 1.3))
    box(yellow, (2.6, 2.8, 2.0), (14, 6, 2.4), bevel=0.25)
    base, tip = Vector((13.6, 4.6, 3.0)), Vector((2.5, 0.4, 24))
    side = Vector((0.0, 0.55, 0))
    for off in (side, -side): rod(yellow, base + off, tip + off * 0.4, 0.16)
    for i in range(18):
        p, q = base.lerp(tip, i / 18), base.lerp(tip, (i + 1) / 18)
        rod(yellow, p + side * (1 - 0.6 * i / 18), q - side * (1 - 0.6 * (i + 1) / 18), 0.07)
        side_i = side * (1 - 0.6 * i / 18); rod(yellow, p + side_i, p - side_i, 0.07)
    rod(dark, tip, (tip.x, tip.y, 20.4), 0.05); box(concrete, (2.4, 1.6, 0.8), (tip.x, tip.y, 20.0), bevel=0.15)
    # workers, for scale
    vest = mat("vest", (0.85, 0.22, 0.01), rough=0.6); skin = mat("helmet", (0.85, 0.7, 0.05), rough=0.35)
    for a in (3.9, 4.35, 5.1):
        x, y = 5.4 * math.cos(a), 5.4 * math.sin(a)
        for dx in (-.14, .14): cyl(dark, .11, .85, (x + dx, y, .7), v=10, bevel=.03)
        cyl(vest, .27, .75, (x, y, 1.5), v=16, bevel=.12)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.22, location=(x, y, 2.08)); put(bpy.context.object, skin)
    # far bank and trees
    green = mat("green", (0.012, 0.03, 0.008), (0.05, 0.08, 0.02), 0.15, 0.95)
    for _ in range(420):
        x = random.choice((-1, 1)) * random.uniform(75, 150); y = random.uniform(-20, 420); r = random.uniform(2.5, 6)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=(x, y, r * 0.5)); put(bpy.context.object, green)
    camera((19, -33, 17), (1.0, 0, 8.6), 40)
    render("2-bridge-pillar")

ball()
