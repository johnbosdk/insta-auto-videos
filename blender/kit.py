"""Shared tools for the realistic (Blender) reels. A reel file defines 7 scenes and calls run()."""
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

def smooth(a, b, t):
    x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)

def glow(color, power=5.0):
    m = bpy.data.materials.new("g"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = power
    return m

def sky(sun=24, strength=0.11):
    nt = bpy.context.scene.world.node_tree
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"
    s.sun_elevation = math.radians(sun); s.sun_rotation = math.radians(130); s.sun_intensity = 0.4
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = strength
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    light("AREA", (-2.5, -2.0, 3.0), 70, (1.0, 0.93, 0.82), 2.0)

def run(scenes, world=sky):
    """scenes: 7 functions, each builds its set and returns update(t) (t 0..1) which places a new camera."""
    i, mode = int(sys.argv[-3]), sys.argv[-2]
    random.seed(11)
    sc = reset(20 if mode == "full" else 24)
    sc.render.use_persistent_data = True
    sc.view_settings.exposure = 1.05
    sc.cycles.use_adaptive_sampling = True
    world()
    up = scenes[i]()
    for n, t in enumerate([0.55, 0.95] if mode == "stills" else [k / 47 for k in range(48)]):
        old = sc.camera
        up(t)
        if old: bpy.data.objects.remove(old)
        render(f"s{i}-{n:03d}")
