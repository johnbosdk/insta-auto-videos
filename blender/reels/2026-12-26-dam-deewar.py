"""26 Dec 2026 (18:00) reel: why is a dam wall thick at the bottom? (water pushes harder the deeper it is; a gravity
dam holds the lake back with its own weight, so its section is a triangle, wide where the push is biggest)
One scene per run:  python blender/reels/2026-12-26-dam-deewar.py SCENE stills|full OUTDIR
Thirteen scenes (run order at the bottom). Everything is modelled here: a concrete gravity dam of Bhakra's size
(226 m high, 9 m wide at the crest, 190 m at the base) in a Himalayan valley with its lake, powerhouse, penstocks,
river, power lines and a staff colony; the same valley cut open through the dam's middle (water, concrete, rock);
the dam's face under water with a depth gauge and a sinking bottle; a three-storey house with a roof tank and a tap
on every floor. No outside assets. Units: 1 = 1 m."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *
from mathutils import noise as mn

TAU = 2 * math.pi
H, WC, WB, WL = 226.0, 9.1, 190.0, 216.0   # crest height, crest width, base width, lake level
KNEE = H - 14.0                             # downstream face: vertical down to here, then a straight slope to the toe
DX = 310.0                                  # the dam runs across the valley from -DX to DX (its ends are in the hills)
SUN = Vector((0.55, 0.45, 0.70)).normalized()
WARM = (1.0, 0.92, 0.80)
PUSH = (1.0, 0.40, 0.06)                    # water's push (arrows)
WEIGHT = (0.25, 0.75, 1.0)                  # the dam's weight and the rock's grip
HAZE = (0.60, 0.70, 0.84)
XA = 3.0                                    # arrows and labels stand just in front of the cut (x = 0)
FACE_K = (WB - WC) / KNEE                   # metres of base per metre of height on the downstream slope
CH0 = WB + 30                               # where the river's channel starts (right below the wall for the thin one)


# ------------------------------------------------------------------ helpers

def link(o):
    bpy.context.collection.objects.link(o); return o


def lamp(kind, loc, power, color=(1, 1, 1), size=1.0, look=None, radius=0.05):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color
    if kind == "AREA": l.size = size
    if kind == "SUN": l.angle = math.radians(size)
    if kind in ("POINT", "SPOT"): l.shadow_soft_size = radius
    o = link(bpy.data.objects.new("l", l)); o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def cam(loc, look, lens, fstop=None):
    camera(loc, look, lens, fstop)
    bpy.context.scene.camera.data.clip_end = 9000


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def mesh(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if m: me.materials.append(m)
    return o


def ball(m, r, loc, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=sub, location=loc)
    o = put(bpy.context.object, m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def tube(m, a, b, r, v=24, shadow=True):
    """A smooth round bar from a to b."""
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(m, r, d.length, (a + b) / 2, v=v, bevel=0); o.visible_shadow = shadow
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    for p in o.data.polygons: p.use_smooth = True
    return o


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def math_node(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for k, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[k].default_value = v
        else: nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def hazed(m, k=2600.0, amount=0.7, power=0.5):
    """Aerial perspective: far surfaces fade into the bluish air."""
    nt = m.node_tree; L = nt.links.new
    out = nt.nodes["Material Output"]; b = nt.nodes["Principled BSDF"]
    cd = nt.nodes.new("ShaderNodeCameraData")
    e = math_node(nt, "EXPONENT", math_node(nt, "DIVIDE", cd.outputs["View Distance"], -k))
    fac = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, e), amount)
    em = node(nt, "ShaderNodeEmission", Color=(*HAZE, 1), Strength=power)
    mx = nt.nodes.new("ShaderNodeMixShader")
    L(fac, mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m


def label(text, loc, size, m, rot=(math.pi / 2, 0, math.pi / 2)):
    """Flat text; the default rotation stands it in the cut plane, facing +x (the section cameras)."""
    c = bpy.data.curves.new("txt", "FONT"); c.body = text; c.size = size; c.extrude = size * 0.03
    c.align_x = "CENTER"; c.align_y = "CENTER"
    o = link(bpy.data.objects.new("txt", c)); o.location = loc; o.rotation_euler = rot; o.visible_shadow = False
    c.materials.append(m)
    return o


class Arrow:
    """A glowing arrow whose tip is at `tip`, pointing along u; grow(k) draws it out from the tip backwards."""
    def __init__(self, m, tip, u, length, r, hl=None):
        u = Vector(u).normalized(); hl = hl or r * 3.2; q = u.to_track_quat("Z", "Y")
        base = Vector(tip) - u * hl
        self.parts = []
        for kind in ("shaft", "head"):
            bm = bmesh.new()
            if kind == "shaft":
                bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=length)
                bmesh.ops.translate(bm, vec=(0, 0, -length / 2 + hl * 0.1), verts=bm.verts)
            else:
                bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r * 2.3, radius2=0, depth=hl)
                bmesh.ops.translate(bm, vec=(0, 0, hl / 2), verts=bm.verts)
            me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free()
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(m)
            o = link(bpy.data.objects.new(kind, me)); o.location = base; o.visible_shadow = False
            o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
            self.parts.append(o)
        self.grow(1.0)

    def grow(self, k):
        shaft, head = self.parts
        on = k > 0.01
        shaft.hide_render = head.hide_render = not on
        shaft.scale = (1, 1, max(0.01, k)); head.scale = (1, 1, 1) if on else (0.01, 0.01, 0.01)


# ------------------------------------------------------------------ materials

def mats():
    land = bpy.data.materials.new("land"); land.use_nodes = True
    nt = land.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = 0.92
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = node(nt, "ShaderNodeTexNoise", Scale=0.02, Detail=10.0, Roughness=0.62)
    L(geo.outputs["Position"], nz.inputs["Vector"])
    fine = node(nt, "ShaderNodeTexNoise", Scale=0.35, Detail=6.0)
    L(geo.outputs["Position"], fine.inputs["Vector"])
    grass = nt.nodes.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], grass.inputs["Fac"])
    grass.color_ramp.elements[0].color = (0.055, 0.075, 0.025, 1); grass.color_ramp.elements[1].color = (0.20, 0.17, 0.08, 1)
    grass.color_ramp.elements[0].position, grass.color_ramp.elements[1].position = 0.35, 0.7
    rock = nt.nodes.new("ShaderNodeValToRGB"); L(fine.outputs["Fac"], rock.inputs["Fac"])
    rock.color_ramp.elements[0].color = (0.12, 0.11, 0.095, 1); rock.color_ramp.elements[1].color = (0.36, 0.33, 0.28, 1)
    sw = nt.nodes.new("ShaderNodeTexWave"); sw.wave_type = "BANDS"; sw.bands_direction = "Z"
    sw.inputs["Scale"].default_value = 0.05; sw.inputs["Distortion"].default_value = 7; sw.inputs["Detail"].default_value = 4
    L(geo.outputs["Position"], sw.inputs["Vector"])
    rk = nt.nodes.new("ShaderNodeMix"); rk.data_type = "RGBA"; rk.blend_type = "MULTIPLY"; rk.inputs["Factor"].default_value = 0.5
    L(rock.outputs["Color"], rk.inputs[6]); L(sw.outputs["Color"], rk.inputs[7])
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sp.inputs[0])
    steep = math_node(nt, "ADD", sp.outputs["Z"], math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", nz.outputs["Fac"], 0.5), 0.35))
    mr = nt.nodes.new("ShaderNodeMapRange"); L(steep, mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.72, 0.86
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L(mr.outputs["Result"], mx.inputs["Factor"]); L(rk.outputs[2], mx.inputs[6]); L(grass.outputs["Color"], mx.inputs[7])
    L(mx.outputs[2], b.inputs["Base Color"])
    big = node(nt, "ShaderNodeTexNoise", Scale=0.06, Detail=8.0, Roughness=0.7)
    L(geo.outputs["Position"], big.inputs["Vector"])
    bp0 = node(nt, "ShaderNodeBump", Strength=0.6, Distance=4.0)
    L(big.outputs["Fac"], bp0.inputs["Height"])
    bp = node(nt, "ShaderNodeBump", Strength=0.9, Distance=1.0)
    L(fine.outputs["Fac"], bp.inputs["Height"]); L(bp0.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    hazed(land)

    dam = mat("dam", (0.47, 0.45, 0.41), (0.36, 0.345, 0.31), 0.03, 0.85, bump=0.2, bscale=0.6)
    nt = dam.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    geo = [n for n in nt.nodes if n.bl_idname == "ShaderNodeNewGeometry"][0]
    ramp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeValToRGB"][0]
    col = ramp.outputs["Color"]
    for direction, period, dark in (("Z", 7.5, 0.72), ("X", 18.0, 0.8)):   # lift lines and block joints
        w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = direction; w.wave_profile = "SAW"
        w.inputs["Scale"].default_value = TAU / (10 * period); L(geo.outputs["Position"], w.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; L(w.outputs["Fac"], r.inputs["Fac"])
        r.color_ramp.elements[0].color = (dark, dark, dark, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1)
        r.color_ramp.elements[1].position = 0.03
        m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"
        m2.inputs["Factor"].default_value = 1.0; L(col, m2.inputs[6]); L(r.outputs["Color"], m2.inputs[7]); col = m2.outputs[2]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.25, 0.25, 0.015)
    L(geo.outputs["Position"], mp.inputs["Vector"])
    st = node(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=4.0); L(mp.outputs[0], st.inputs["Vector"])
    sr = nt.nodes.new("ShaderNodeValToRGB"); L(st.outputs["Fac"], sr.inputs["Fac"])
    sr.color_ramp.elements[0].color = (0.70, 0.68, 0.64, 1); sr.color_ramp.elements[1].color = (1, 1, 1, 1)
    sr.color_ramp.elements[0].position, sr.color_ramp.elements[1].position = 0.35, 0.6
    m3 = nt.nodes.new("ShaderNodeMix"); m3.data_type = "RGBA"; m3.blend_type = "MULTIPLY"
    m3.inputs["Factor"].default_value = 1.0; L(col, m3.inputs[6]); L(sr.outputs["Color"], m3.inputs[7])
    L(m3.outputs[2], b.inputs["Base Color"])
    hazed(dam, 3500, 0.7)

    cut = mat("cut", (0.50, 0.48, 0.44), (0.38, 0.37, 0.34), 0.5, 0.9, bump=0.15, bscale=3)
    strata = mat("strata", (0.11, 0.09, 0.075), (0.27, 0.23, 0.19), 0.03, 0.85, bump=0.3, bscale=0.8)
    nt = strata.node_tree; b = nt.nodes["Principled BSDF"]
    geo = [n for n in nt.nodes if n.bl_idname == "ShaderNodeNewGeometry"][0]
    ramp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeValToRGB"][0]
    w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 0.02; w.inputs["Distortion"].default_value = 9; w.inputs["Detail"].default_value = 4
    nt.links.new(geo.outputs["Position"], w.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
    nt.links.new(ramp.outputs["Color"], mx.inputs[6]); nt.links.new(w.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])

    lake = bpy.data.materials.new("lake"); lake.use_nodes = True
    nt = lake.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.045, 0.048, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["IOR"].default_value = 1.33
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    wv = node(nt, "ShaderNodeTexNoise", Scale=0.08, Detail=6.0); nt.links.new(mp.outputs[0], wv.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", Strength=0.25, Distance=0.6)
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    hazed(lake, 3000, 0.75)

    river = mat("river", (0.03, 0.10, 0.09), (0.55, 0.62, 0.62), 0.05, 0.08)
    nt = river.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["IOR"].default_value = 1.33
    ramp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeValToRGB"][0]
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.55, 0.85
    rn = [n for n in nt.nodes if n.bl_idname == "ShaderNodeTexNoise"][0]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 0.25, 1.0)
    geo = [n for n in nt.nodes if n.bl_idname == "ShaderNodeNewGeometry"][0]
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], rn.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", Strength=0.35, Distance=0.4)
    nt.links.new(rn.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    hazed(river, 3000, 0.75)

    leaf = mat("leaf", (0.025, 0.055, 0.02), (0.07, 0.11, 0.035), 0.08, 0.7, bump=0.8, bscale=0.6)
    hazed(leaf)
    return dict(
        land=land, dam=dam, cut=cut, strata=strata, lake=lake, river=river, leaf=leaf,
        road=hazed(mat("road", (0.05, 0.05, 0.052), (0.09, 0.09, 0.09), 2, 0.6, bump=0.2, bscale=8)),
        rail=hazed(mat("rail", (0.78, 0.76, 0.70), (0.62, 0.60, 0.55), 1, 0.7)),
        steel=hazed(mat("steel", (0.36, 0.37, 0.38), (0.26, 0.27, 0.28), 2, 0.45, 0.8)),
        pipe=hazed(mat("pipe", (0.26, 0.30, 0.33), (0.18, 0.21, 0.23), 0.2, 0.4, 0.6)),
        house=[hazed(mat(f"h{k}", c, tuple(x * 0.8 for x in c), 0.5, 0.8)) for k, c in enumerate(
            [(0.75, 0.70, 0.58), (0.62, 0.55, 0.45), (0.70, 0.62, 0.62), (0.60, 0.66, 0.60), (0.80, 0.78, 0.72)])],
        roof=hazed(mat("roofs", (0.36, 0.12, 0.08), (0.25, 0.09, 0.06), 1, 0.7)),
        glass=hazed(mat("win", (0.03, 0.04, 0.05), rough=0.08, metal=0.2)),
        push=glow(PUSH, 3.2), weight=glow(WEIGHT, 3.2), white=glow((1.0, 0.97, 0.92), 2.5),
        ghost=ghost_mat(),
    )


def ghost_mat():
    """See-through orange for concrete that would be wasted (its strength is set per frame)."""
    m = bpy.data.materials.new("ghost"); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes["Material Output"]; nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = node(nt, "ShaderNodeEmission", Color=(1.0, 0.42, 0.04, 1), Strength=3.0)
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.name = "mix"; mx.inputs[0].default_value = 0.45
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def water_volume(density=0.009, glow_k=0.0012, tint=(0.18, 0.60, 0.62), surface=0.08):
    """Water as a coloured volume with a faint glossy skin; shadow rays pass through the skin."""
    m = bpy.data.materials.new("water"); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes["Material Output"]; nt.nodes.remove(nt.nodes["Principled BSDF"]); L = nt.links.new
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = node(nt, "ShaderNodeBsdfGlossy", Roughness=0.06)
    lw = node(nt, "ShaderNodeLayerWeight", Blend=0.3)
    f = math_node(nt, "MULTIPLY", lw.outputs["Fresnel"], surface * 4)
    mx = nt.nodes.new("ShaderNodeMixShader"); L(f, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx2 = nt.nodes.new("ShaderNodeMixShader"); L(lp.outputs["Is Shadow Ray"], mx2.inputs[0])
    L(mx.outputs[0], mx2.inputs[1]); L(tr.outputs[0], mx2.inputs[2]); L(mx2.outputs[0], out.inputs["Surface"])
    ab = node(nt, "ShaderNodeVolumeAbsorption", Color=(*tint, 1), Density=density)
    em = node(nt, "ShaderNodeEmission", Color=(0.16, 0.45, 0.50, 1), Strength=glow_k)
    ad = nt.nodes.new("ShaderNodeAddShader"); L(ab.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], out.inputs["Volume"])
    return m


# ------------------------------------------------------------------ the valley

def xc(y):
    """Centre line of the valley: straight at the dam, winding further away."""
    return 140 * math.sin(y / 800) * smooth(700, 1500, abs(y))


def ground(x, y):
    w0 = 42 + 90 * smooth(WB + 60, 650, y) + 30 * smooth(100, 900, -y)
    d = max(0.0, abs(x - xc(y)) - w0)
    z = 540 * (1 - math.exp(-d / 420))
    p = Vector((x, y, 0))
    n = mn.noise(p / 260 + Vector((0, 0, 0.3))) * 40 + mn.noise(p / 70 + Vector((0, 0, 1.7))) * 10 \
        + mn.noise(p / 18 + Vector((0, 0, 4.1))) * 2.5
    z += n * smooth(0, 70, d) + mn.noise(p / 40 + Vector((0, 0, 7.3))) * 0.6
    if y > CH0:                                         # the river's channel below the powerhouse
        a = abs(x - xc(y) - 10 * smooth(CH0, 600, y))
        z -= 5 * (1 - smooth(16, 30, a)) * smooth(CH0, CH0 + 60, y)
    if y < -5:                                          # the lake bed
        z -= 6 * (1 - smooth(0, 60, d))
    return z


def axis(n, half, power, lo=-1.0, hi=1.0):
    return [math.copysign(abs(u) ** power, u) * half for u in [lo + (hi - lo) * k / n for k in range(n + 1)]]


def terrain(M, cut=False):
    xs = axis(170, 2300, 1.7, -1.0, 0.0) if cut else axis(300, 2300, 1.7)
    ys = axis(300, 2700, 1.6)
    nx = len(xs)
    verts = [(x, y, ground(x, y)) for y in ys for x in xs]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(len(ys) - 1) for i in range(nx - 1)]
    mesh("land", verts, faces, M["land"], smooth=True)
    if cut:                                             # the cut face of the valley, down into the rock
        top = [(0.0, y, ground(0.0, y)) for y in ys]
        verts = top + [(0.0, y, -1800.0) for y in ys]; n = len(ys)
        verts = [(-0.05, y, z) for _, y, z in verts[:n]] + [(-0.05, y, -1800.0) for _, y, _ in verts[n:]]
        mesh("skirt", verts, [(j, n + j, n + j + 1, j + 1) for j in range(n - 1)], M["strata"])


def slope(x, y):
    return math.hypot(ground(x + 4, y) - ground(x - 4, y), ground(x, y + 4) - ground(x, y - 4)) / 8


def trees(M, n, cut=False, seed=3):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=2, location=(0, 0, -999))
    tmp = bpy.context.object; me = tmp.data; me.materials.append(M["leaf"])
    for p in me.polygons: p.use_smooth = True
    bpy.data.objects.remove(tmp)
    rng = random.Random(seed); k = tries = 0
    while k < n and tries < n * 8:
        tries += 1
        x, y = rng.uniform(-1700, -6 if cut else 1700), rng.uniform(-2200, 2400)
        z = ground(x, y)
        if (y < 30 and z < WL + 4) or z < 5 or z > 480 or slope(x, y) > 1.6:
            continue
        if -30 < y < WB + 80 and abs(x) < DX + 30:
            continue
        for _ in range(rng.randint(1, 3)):
            s = rng.uniform(4.5, 8.5)
            px, py = x + rng.uniform(-9, 9), y + rng.uniform(-9, 9)
            if cut and px > -s: continue
            o = link(bpy.data.objects.new("t", me)); o.location = (px, py, ground(px, py) + s * 0.55)
            o.scale = (s, s, s * rng.uniform(0.9, 1.35))
        k += 1


def boulders(M, n, y0, y1, cut=False, seed=12):
    rock = hazed(mat("boulder", (0.20, 0.19, 0.17), (0.40, 0.37, 0.33), 0.6, 0.85, bump=1.0, bscale=1.5))
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=2, location=(0, 0, -999))
    tmp = bpy.context.object; me = tmp.data; me.materials.append(rock)
    rng = random.Random(seed)
    for v in me.vertices: v.co *= rng.uniform(0.75, 1.2)
    bpy.data.objects.remove(tmp)
    k = 0
    while k < n:
        x, y = rng.uniform(-150, -4 if cut else 150), rng.uniform(y0, y1)
        z = ground(x, y)
        if z > 60 or (0 < y < WB + 45 and abs(x) < 250): continue
        s = rng.uniform(1.2, 4.5) * (1 + z / 40)
        o = link(bpy.data.objects.new("rock", me)); o.location = (x, y, z + s * 0.2)
        o.scale = (s * rng.uniform(0.8, 1.4), s * rng.uniform(0.8, 1.4), s * rng.uniform(0.4, 0.8))
        o.rotation_euler = (0, 0, rng.uniform(0, TAU)); k += 1


def profile(thin=False):
    if thin:
        return [(0.0, -8.0), (0.0, H), (WC, H), (WC, -8.0)]
    return [(0.0, -8.0), (0.0, H), (WC, H), (WC, KNEE), (WB, 0.0), (WB, -8.0)]


def prism(name, prof, x0, x1, m, cap=None):
    n = len(prof)
    verts = [(x0, y, z) for y, z in prof] + [(x1, y, z) for y, z in prof]
    faces = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    faces += [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    o = mesh(name, verts, faces, m)
    if cap is not None:
        o.data.materials.append(cap); o.data.polygons[-1].material_index = 1
    return o


def face_y(z):
    """y of the downstream face at height z."""
    return WC if z >= KNEE else WC + (KNEE - z) * FACE_K


def dam(M, cut=False, thin=False):
    x1 = 0.0 if cut else DX
    o = prism("dam", profile(thin), -DX, x1, M["dam"], M["cut"] if cut else None)
    # crest road, parapets, lamp posts, two gate houses
    ln = x1 + DX; cx = (x1 - DX) / 2
    box(M["road"], (ln, WC - 0.8, 0.3), (cx, WC / 2, H + 0.15), bevel=0)
    for y in (0.25, WC - 0.25):
        box(M["rail"], (ln, 0.5, 1.2), (cx, y, H + 0.6), bevel=0.05)
    x = -DX + 15
    while x < x1 - 3:
        cyl(M["steel"], 0.14, 9, (x, WC - 0.3, H + 4.5), v=10, bevel=0)
        box(M["steel"], (0.3, 1.6, 0.25), (x, WC - 1.0, H + 9), bevel=0.02)
        x += 32
    for gx in (-150.0, 120.0):
        if gx + 9 > x1: continue
        box(M["house"][4], (18, 14, 12), (gx, 5.5, H + 6), bevel=0.2)
        box(M["roof"], (19, 15, 0.6), (gx, 5.5, H + 12.3), bevel=0.1)
        for k in range(4):
            box(M["glass"], (2.2, 0.2, 2.6), (gx - 6 + 4 * k, 12.5, H + 7), bevel=0)
    if not cut:
        for gx in (-160.0, 110.0):                         # intake towers in the lake against the upstream face
            cyl(M["dam"], 11, H + 4, (gx, -11, (H + 4) / 2), v=48, bevel=0.3)
            cyl(M["rail"], 11.6, 1.4, (gx, -11, H + 4.7), v=48, bevel=0.1)
    return o


def powerhouse(M):
    y0, y1 = WB + 4, WB + 40
    box(M["rail"], (420, 30, 2), (-30, WB + 12, -0.6), bevel=0)                    # apron
    box(M["house"][4], (200, y1 - y0, 30), (-40, (y0 + y1) / 2, 15), bevel=0.3)
    box(M["roof"], (202, y1 - y0 + 2, 1.2), (-40, (y0 + y1) / 2, 30.6), bevel=0.2)
    for k in range(18):
        box(M["glass"], (6.5, 0.3, 9), (-130 + 10.6 * k, y1 + 0.05, 19), bevel=0)
        box(M["glass"], (4.5, 0.3, 4), (-130 + 10.6 * k, y1 + 0.05, 6), bevel=0)
    for k, x in enumerate((-120, -80, -40, 0)):                                   # penstocks down the face
        n = Vector((0, KNEE, WB - WC)).normalized() * 5.2
        a = Vector((x, face_y(130), 130)) + n
        b = Vector((x, face_y(28), 28)) + n
        tube(M["pipe"], a, b, 4.2, v=32); tube(M["pipe"], b, (x, y0, 16), 4.2, v=32)
        box(M["dam"], (13, 9, 13), tuple(a - n * 0.3), bevel=0.3)
        box(M["rail"], (12, 12, 10), tuple(b - n * 0.4), bevel=0.3)
        for kk in range(1, 8):
            p = a.lerp(b, kk / 8)
            bpy.ops.mesh.primitive_torus_add(major_radius=4.25, minor_radius=0.35, location=p)
            o = put(bpy.context.object, M["steel"]); o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")


def tower(M, x, y, h=42.0):
    """A lattice power tower on the hillside."""
    z0 = ground(x, y) - 1; b, top = 5.0, 1.4
    def c(i, z):
        hw = b + (top - b) * (z - z0) / h; sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i]
        return (x + sx * hw, y + sy * hw, z)
    for i in range(4):
        rod(M["steel"], c(i, z0), c(i, z0 + h), 0.25)
    for k in range(7):
        z = z0 + h * k / 6
        for i in range(4):
            rod(M["steel"], c(i, z), c((i + 1) % 4, z), 0.12)
            if k < 6: rod(M["steel"], c(i, z), c((i + 1) % 4, z + h / 6), 0.1)
    for zz, w in ((z0 + h - 6, 11), (z0 + h - 13, 9)):
        box(M["steel"], (2 * w, 0.8, 0.6), (x, y, zz), bevel=0)
    return [(x + s * w, y, zz - 2.5) for zz, w in ((z0 + h - 6, 11), (z0 + h - 13, 9)) for s in (-1, 1)]


def wire(M, a, b, sag=6.0, n=10):
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, k / n) - Vector((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        rod(M["steel"], p, q, 0.22)


def colony(M, seed=9, cut=False):
    rng = random.Random(seed)
    for k in range(18):
        x = rng.choice((-1, 1)) * rng.uniform(40, 125); y = rng.uniform(560, 900)
        z = ground(x, y)
        if z > 12 or (cut and x > -12) or (-140 < x < -35 and y < 900): continue
        w, d, h = rng.uniform(9, 16), rng.uniform(8, 12), rng.uniform(4, 8)
        box(rng.choice(M["house"]), (w, d, h), (x, y, z + h / 2 - 0.5), (0, 0, rng.uniform(-0.2, 0.2)), bevel=0.15)
        box(M["roof"], (w + 0.6, d + 0.6, 0.4), (x, y, z + h), (0, 0, 0), bevel=0.1)


def valley(M, thin=False):
    """The full valley: lake, dam, powerhouse, river, power lines, colony, trees."""
    terrain(M)
    o = dam(M, thin=thin)
    box(M["lake"], (4600, 2700, 0.2), (0, -1350 + 0.3, WL - 0.1), bevel=0)
    riv = box(M["river"], (900, 2600, 0.2), (0, CH0 + 10 + 1300, -1.2), bevel=0)
    if not thin:
        powerhouse(M)
        arms = [tower(M, x, y) for x, y in ((150, 330), (250, 520), (330, 760))]
        for p in arms[0]: wire(M, (60, WB + 30, 31), p, 3)
        for a, b in zip(arms, arms[1:]):
            for p, q in zip(a, b): wire(M, p, q)
    colony(M)
    trees(M, 800)
    boulders(M, 260, 20 if thin else WB + 40, 1100)
    return riv, o


def world():
    sc = bpy.context.scene
    nt = sc.world.node_tree
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"; s.sun_disc = False
    s.sun_elevation = math.asin(SUN.z); s.sun_rotation = math.atan2(SUN.x, -SUN.y) % TAU
    s.air_density, s.dust_density = 1.3, 1.0
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.28
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    sun = lamp("SUN", SUN * 100, 3.6, WARM, 0.6, look=(0, 0, 0))
    sc.view_settings.exposure = -0.4
    sc.use_nodes = True; ct = sc.node_tree
    for n in list(ct.nodes): ct.nodes.remove(n)
    rl = ct.nodes.new("CompositorNodeRLayers"); out = ct.nodes.new("CompositorNodeComposite")
    g = ct.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.quality = "HIGH"; g.threshold = 1.6; g.size = 7
    ct.links.new(rl.outputs["Image"], g.inputs["Image"]); ct.links.new(g.outputs["Image"], out.inputs["Image"])


def flow(riv, t, speed=60.0):
    """Moves the river's ripples downstream."""
    nt = riv.data.materials[0].node_tree
    nt.nodes["Mapping"].inputs["Location"].default_value = (0, -speed * t, 0)


# ------------------------------------------------------------------ the cut-open valley

def section(M, length=2650.0, top=False):
    terrain(M, cut=True)
    dam(M, cut=True)
    me = bpy.data.meshes.new("water")
    v = [(x, y, z) for x in (-2300.0, -0.6) for y in (-1.0, 0.0) for z in (-6.0, WL)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(water_volume(surface=0.0))
    if top:
        me.materials.append(M["lake"]); me.polygons[5].material_index = 1
    w = link(bpy.data.objects.new("water", me)); w.location = (0, -0.3, 0); w.scale = (1, length, 1)
    hole = mat("gallery", (0.02, 0.02, 0.022), rough=0.9)
    for y, z in ((14, 12), (12, 70), (8, 140), (6, 196), (60, 12), (120, 12)):
        box(hole, (0.4, 3.2, 4.0), (-0.05, y, z), bevel=0)
    for y, z0, z1 in ((10.5, 12, 196),):
        box(hole, (0.4, 0.5, z1 - z0), (-0.05, y, (z0 + z1) / 2), bevel=0)
    trees(M, 450, cut=True)
    boulders(M, 120, WB + 40, 1100, cut=True)
    colony(M, cut=True)
    return w


def tail_y(d, r=1.7):
    return -1.5 - r * 3.2 - 0.62 * d


def pressure(M, step=18.0, r=1.7, envelope=True):
    """The water's push on the upstream face: arrows that grow with depth, and their triangle."""
    out = []
    d = step / 2
    while d < WL:
        out.append((d, Arrow(M["push"], (XA, -1.5, WL - d), (0, 1, 0), max(1.0, 0.62 * d), r)))
        d += step
    env = []
    if envelope:
        env.append(tube(M["push"], (XA, -1.5, WL), (XA, tail_y(WL, r), 0), 0.6, v=12, shadow=False))
        env.append(tube(M["push"], (XA, -1.5, WL), (XA, -1.5, 0), 0.6, v=12, shadow=False))
    return out, env


def show_pressure(arrows, env, t, a=0.0, b=0.8):
    """Arrows come in from the top down between t=a and t=b."""
    for d, ar in arrows:
        k0 = a + (b - a) * d / WL
        ar.grow(smooth(k0, k0 + 0.12, t))
    for e in env:
        e.hide_render = t < b


# ------------------------------------------------------------------ the scenes

def s0():                       # hook: what if the wall were thin and straight? the lake bulges it and bursts through
    global CH0
    CH0 = WC + 10
    M = mats(); riv, wall = valley(M, thin=True)
    me = wall.data
    for pick, cuts in ((lambda e: abs(e.verts[0].co.x - e.verts[1].co.x) > 1, 70),
                       (lambda e: abs(e.verts[0].co.z - e.verts[1].co.z) > 10, 34)):
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if pick(e)], cuts=cuts)
        bm.to_mesh(me); bm.free()
    base = [v.co.copy() for v in me.vertices]
    rng = random.Random(7)
    foam = glow((0.86, 0.92, 0.95), 0.8)
    spray = mat("spray", (0.85, 0.9, 0.92), rough=0.3)
    dark = mat("crack", (0.015, 0.015, 0.015), rough=0.9)
    mist = bpy.data.materials.new("mist"); mist.use_nodes = True
    nt = mist.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.3
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
    nt.links.new(node(nt, "ShaderNodeEmission", Color=(0.9, 0.94, 0.96, 1), Strength=0.9).outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])

    def bulge(x, z):
        return max(0.0, 1 - (x / 250) ** 2) * max(0.0, 1 - z / H) ** 1.2

    jets, cracks = [], []
    for k, (x0, z0) in enumerate(((-70, 38), (-18, 60), (35, 44), (82, 70), (-120, 52))):
        rig = link(bpy.data.objects.new("jet", None))
        vy, vz = rng.uniform(34, 44), rng.uniform(2, 7)
        T = (vz + math.sqrt(vz * vz + 2 * 9.81 * z0)) / 9.81
        pts = [Vector((x0 + rng.uniform(-1, 1), WC + vy * T * j / 16, z0 + vz * T * j / 16 - 4.9 * (T * j / 16) ** 2))
               for j in range(17)]
        segs = []
        for j, (p, q) in enumerate(zip(pts, pts[1:])):
            o = tube(foam, p, q, 2.2 + j * 0.3, v=12); o.parent = rig; segs.append((o, j / 16))
        drops = []
        for _ in range(60):
            o = ball(spray, rng.uniform(0.6, 1.8), (0, 0, -999), 1); drops.append(o)
        for _ in range(5):
            o = ball(mist, rng.uniform(7, 13), pts[-1] + Vector((rng.uniform(-10, 10), rng.uniform(-8, 8), 2)), 2)
            o.scale.z = 0.6; o.parent = rig; segs.append((o, 1.0))
        jets.append((x0, z0, rig, segs, drops, rng.uniform(0, 1), pts))
        p = Vector((x0, 0, z0 - 4))
        for j in range(8):                                  # a jagged crack running up from the leak
            q = p + Vector((rng.uniform(-10, 10), 0, rng.uniform(6, 15)))
            mid = (p + q) / 2
            o = tube(dark, (p.x, WC + 0.9, p.z), (q.x, WC + 0.9, q.z), 1.2 - 0.08 * j, v=6)
            cracks.append((o, mid, j / 8 * 0.7 + 0.15 * k / 5)); p = q

    def up(t):
        bb = 14 * smooth(0.05, 1.0, t)
        me.vertices.foreach_set("co", [c for v in base for c in (v.x, v.y + bb * bulge(v.x, v.z), v.z)])
        me.update()
        for o, mid, f in cracks:
            o.hide_render = f > smooth(0.1, 0.55, t)
            o.location = (mid.x, WC + 0.9 + bb * bulge(mid.x, mid.z), mid.z)
        for x0, z0, rig, segs, drops, ph, pts in jets:
            reach = smooth(0.3 + ph * 0.15, 0.8 + ph * 0.1, t)
            rig.location.y = bb * bulge(x0, z0)
            for o, f in segs: o.hide_render = f > reach
            r = random.Random(int(t * 47) * 31 + int(x0))
            for d in drops:
                f = r.uniform(0, max(0.01, reach)); p = pts[min(16, int(f * 16))]
                d.location = (p.x + r.uniform(-9, 9), p.y + r.uniform(-6, 10) + rig.location.y, p.z + r.uniform(-5, 7))
                d.hide_render = reach < 0.05
        flow(riv, t)
        k = smooth(0, 1, t)
        cam((40 - 10 * k, 340 - 40 * k, 48 - 6 * k), (0, 0, 96 - 6 * k), 20)
    return up


def s1():                       # Bhakra: 9 m at the top, 190 m at the base
    M = mats(); section(M)
    top = Arrow(M["white"], (XA, WC, H + 14), (0, 1, 0), WC / 2 - 2.6, 0.6, 2.4)
    top2 = Arrow(M["white"], (XA, 0, H + 14), (0, -1, 0), WC / 2 - 2.6, 0.6, 2.4)
    bot = Arrow(M["white"], (XA, WB, -16), (0, 1, 0), WB / 2 - 9, 1.6, 9)
    bot2 = Arrow(M["white"], (XA, 0, -16), (0, -1, 0), WB / 2 - 9, 1.6, 9)
    ticks = [tube(M["white"], (XA, y, H + 8), (XA, y, H + 20), 0.5, v=8, shadow=False) for y in (0, WC)]
    ticks += [tube(M["white"], (XA, y, -28), (XA, y, -4), 1.0, v=8, shadow=False) for y in (0, WB)]
    t9 = label("9 m", (XA, WC / 2, H + 34), 18, M["white"])
    t190 = label("190 m", (XA, WB / 2, -44), 30, M["white"])

    def up(t):
        for a in (top, top2): a.grow(smooth(0.05, 0.3, t))
        for a in (bot, bot2): a.grow(smooth(0.45, 0.75, t))
        t9.hide_render = t < 0.22; t190.hide_render = t < 0.62
        for o in ticks[:2]: o.hide_render = t < 0.05
        for o in ticks[2:]: o.hide_render = t < 0.45
        k = smooth(0, 1, t)
        cam(lerp((210, 30, 250), (520, 70, 120), k), lerp((0, 8, 228), (0, 60, 30), k), 35)
    return up


def s2():                       # these dams water the fields and light our homes
    M = mats(); riv, _ = valley(M)
    canal = hazed(mat("canal", (0.55, 0.53, 0.48), (0.45, 0.43, 0.40), 0.2, 0.8))
    pts = [Vector((-30 - 3.0 * k, 300 + 40 * k, 1.6)) for k in range(16)]
    for p, q in zip(pts, pts[1:]):
        rot = (0, 0, math.atan2(-(q - p).x, (q - p).y)); mid = tuple((p + q) / 2)
        box(canal, (14, (q - p).length + 0.6, 3.2), mid, rot, bevel=0.1)
        box(M["river"], (10, (q - p).length + 0.7, 0.2), (mid[0], mid[1], mid[2] + 1.45), rot, bevel=0)
    rng = random.Random(4)
    fields = [hazed(mat(f"f{k}", c, tuple(x * 0.75 for x in c), 0.3, 0.9)) for k, c in enumerate(
        [(0.16, 0.24, 0.06), (0.25, 0.30, 0.08), (0.30, 0.26, 0.12), (0.12, 0.20, 0.05)])]
    for j in range(6):
        for i in range(3):
            x, y = -62 - 3.0 * j - 25 * i, 500 + 66 * j
            if ground(x - 12, y) > 3 or ground(x + 12, y) > 3: continue
            box(rng.choice(fields), (23, 64, 0.5), (x, y, ground(x, y) + 0.1), bevel=0.2)
    foam = glow((0.8, 0.88, 0.9), 0.8)
    boil = [ball(foam, rng.uniform(2, 4.5), (rng.uniform(-130, 50), rng.uniform(WB + 44, WB + 75), -1.2), 1)
            for _ in range(40)]
    for o in boil: o.scale.z = 0.25

    def up(t):
        flow(riv, t, 90)
        r = random.Random(int(t * 47))
        for o in boil: o.scale.x = o.scale.y = r.uniform(0.7, 1.2)
        k = smooth(0, 1, t)
        cam(lerp((70, 820, 150), (60, 760, 130), k), lerp((-25, 260, 70), (-35, 270, 60), k), 24)
    return up


def s3():                       # the water pushes on the wall, harder the deeper it goes
    M = mats(); section(M)
    arrows, env = pressure(M)

    def up(t):
        show_pressure(arrows, env, t, 0.05, 0.7)
        k = smooth(0, 1, t)
        cam(lerp((330, -120, 230), (480, -60, 130), k), lerp((0, -70, 150), (0, -60, 78), k), 30)
    return up


def bottle_profile():
    return [(0.0, 0.0), (0.0, 0.034), (0.006, 0.046), (0.02, 0.05), (0.07, 0.05), (0.09, 0.0505), (0.18, 0.0505),
            (0.2, 0.05), (0.25, 0.05), (0.285, 0.044), (0.31, 0.03), (0.325, 0.017), (0.333, 0.0145), (0.335, 0.0)]


def s4():                       # ten metres down, a closed empty bottle is squashed by the water above it
    M = mats()
    wall = mat("wet", (0.34, 0.36, 0.33), (0.20, 0.25, 0.21), 0.9, 0.75, bump=0.6, bscale=4)
    box(wall, (40, 2, 44), (0, 1.0, -18), bevel=0)
    jm = mat("joint", (0.08, 0.09, 0.08), rough=0.9)
    for z in [-0.25 - 1.5 * k for k in range(26)]:
        box(jm, (40, 0.04, 0.05), (0, -0.01, z), bevel=0)
    paint = mat("paint", (0.85, 0.85, 0.80), (0.70, 0.72, 0.66), 3, 0.6)
    box(paint, (0.16, 0.03, 15), (0.17, -0.02, -7), bevel=0)
    tick = mat("tick", (0.03, 0.03, 0.03), rough=0.7)
    ink = mat("ink", (0.9, 0.9, 0.86), rough=0.6)
    ink.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.95, 0.9, 1)
    ink.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.35
    for d in range(0, 15):
        box(tick, (0.14 if d % 5 == 0 else 0.08, 0.04, 0.03), (0.17 - (0.0 if d % 5 == 0 else 0.03), -0.03, -d), bevel=0)
        for h in (0.25, 0.5, 0.75):
            box(tick, (0.04, 0.04, 0.012), (0.11, -0.03, -d - h), bevel=0)
        if d and d % 2 == 0:
            label(f"{d} m", (0.36, -0.015, -d), 0.12, ink, rot=(math.pi / 2, 0, 0))
    vol = bpy.data.meshes.new("uw")
    v = [(x, y, z) for x in (-30.0, 30.0) for y in (-40.0, -0.06) for z in (-40.0, 0.0)]
    vol.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    vol.materials.append(water_volume(0.09, 0.0025, (0.30, 0.78, 0.74), 0.0))
    lamp("SUN", (10, -30, 60), 5.0, (1.0, 0.97, 0.9), 3, look=(0, 0, 0))
    for k in range(3):                                   # rippling light from the surface
        lamp("SPOT", (0.6 * k - 0.6, -1.2, 1.5), 300, (0.85, 1.0, 0.95), look=(0.2, 0, -6), radius=0.3).spot_size = 0.9
    link(bpy.data.objects.new("uw", vol))
    # the bottle: a lathe with rings close enough to dent it
    prof = bottle_profile(); seg = 40
    ring = []
    for z, r in prof:
        ring.append([(r * math.cos(TAU * s / seg), r * math.sin(TAU * s / seg), z) for s in range(seg)])
    verts = [p for rr in ring for p in rr]
    faces = [(j * seg + s, j * seg + (s + 1) % seg, (j + 1) * seg + (s + 1) % seg, (j + 1) * seg + s)
             for j in range(len(ring) - 1) for s in range(seg)]
    pet = bpy.data.materials.new("pet"); pet.use_nodes = True
    b = pet.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1); b.inputs["Roughness"].default_value = 0.08
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.2
    band = mat("band", (0.10, 0.35, 0.75), (0.85, 0.88, 0.92), 30, 0.5)
    bot = mesh("bottle", verts, faces, pet, smooth=True)
    bot.data.materials.append(band)
    for p in bot.data.polygons:
        if 5 <= p.index // seg < 6: p.material_index = 1
    base = [Vector(c) for c in verts]
    cap = cyl(mat("cap", (0.05, 0.25, 0.65), rough=0.4), 0.0165, 0.02, (0, 0, 0.343), v=24, bevel=0.003)
    rope = mat("rope", (0.55, 0.45, 0.28), (0.35, 0.28, 0.17), 60, 0.9)
    line = cyl(rope, 0.003, 6, (0, 0, 0.35 + 3), v=8, bevel=0)
    rig = link(bpy.data.objects.new("rig", None))
    for o in (bot, cap, line): o.parent = rig
    rng = random.Random(3)
    speck = mat("speck", (0.7, 0.75, 0.7), rough=0.6)
    for _ in range(160):
        ball(speck, rng.uniform(0.003, 0.009), (rng.uniform(-1.5, 2.5), rng.uniform(-2.2, -0.1), rng.uniform(-13, 1)), 1)
    silt = mat("silt", (0.18, 0.2, 0.16), (0.28, 0.3, 0.24), 2, 0.8, bump=0.6, bscale=6)
    box(silt, (40, 40, 1), (0, -20, -38), bevel=0)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.06

    def up(t):
        d = 1.5 + 8.5 * smooth(0.0, 0.92, t)
        c = 0.62 * smooth(1.5, 11, d) ** 1.1
        co = []
        for p in base:
            if 0.02 < p.z < 0.29:
                a = math.atan2(p.y, p.x)
                dent = 0.4 + 0.6 * math.sin(3 * a + 18 * p.z) ** 2
                s = 1 - c * dent * smooth(0.02, 0.06, p.z) * (1 - smooth(0.25, 0.29, p.z))
                co += (p.x * s, p.y * s, p.z * (1 - 0.06 * c))
            else:
                co += (p.x, p.y, p.z * (1 - 0.06 * c) if p.z < 0.3 else p.z - 0.29 * 0.06 * c)
        bot.data.vertices.foreach_set("co", co); bot.data.update()
        rig.location = (-0.05, -0.3, -d - 0.17)
        rig.rotation_euler = (0.05 * math.sin(6 * t), 0.08 * math.sin(4 * t + 1), 0.4 * t)
        cam((-0.06, -0.95, -d + 0.1), (0.12, -0.22, -d - 0.02), 26, 3.2)
    return up


def s5():                       # every 10 m deeper, each square metre of wall gets 10 tonnes more push
    M = mats(); section(M)
    arrows, env = pressure(M)
    tags = []
    for d in (50, 100, 150, 200):
        z = WL - d; y = tail_y(d)
        tags.append((d, label(f"{d} m = {d} t", (XA + 1, y - 62, z), 14, M["white"]),
                     tube(M["white"], (XA, y - 13, z), (XA, y - 3, z), 0.4, v=8, shadow=False)))

    def up(t):
        show_pressure(arrows, env, 1.0)
        for d, o, ln in tags: o.hide_render = ln.hide_render = t < 0.08 + 0.55 * d / 200
        k = smooth(0, 1, t)
        cam(lerp((420, -140, 200), (470, -150, 110), k), lerp((0, -150, 150), (0, -140, 75), k), 30)
    return up


def s6():                       # surprise: a long lake or a short one, the push is the same
    M = mats(); w = section(M, top=True)
    arrows, env = pressure(M, 22.0, 2.4)

    def up(t):
        show_pressure(arrows, env, 1.0)
        f = smooth(0.15, 0.8, t)
        w.scale.y = 2650 * (1 - f) + 45 * f
        k = smooth(0, 1, t)
        cam(lerp((1150, -1200, 900), (820, -600, 330), k), lerp((-250, -650, 40), (-60, -130, 70), k), 28)
    return up


def s7():                       # not a pillar or a cable: the dam's own weight holds the lake
    M = mats(); section(M)
    arrows, env = pressure(M, 22.0, 2.0)
    wt = Arrow(M["weight"], (XA, 62, 6), (0, 0, -1), 105, 3.4, 15)
    push = Arrow(M["push"], (XA, -2, WL / 3), (0, 1, 0), 150, 4.2, 18)

    def up(t):
        show_pressure(arrows, env, 1.0)
        for d, a in arrows:
            for o in a.parts: o.hide_render = t > 0.25
        for e in env: e.hide_render = t > 0.25
        push.grow(smooth(0.2, 0.45, t)); wt.grow(smooth(0.45, 0.8, t))
        k = smooth(0, 1, t)
        cam(lerp((560, 160, 200), (500, 40, 120), k), lerp((0, 40, 100), (0, 30, 75), k), 30)
    return up


def s8():                       # the weight presses it onto the rock: it can neither slide nor tip over
    M = mats(); section(M)
    push = Arrow(M["push"], (XA, -2, WL / 3), (0, 1, 0), 150, 4.2, 18)
    grip = [Arrow(M["weight"], (XA, y, -8), (0, -1, 0), 26, 2.0, 7) for y in (45, 85, 125, 165)]
    press = [Arrow(M["weight"], (XA, y, 2), (0, 0, -1), 22, 1.6, 7) for y in (22, 60, 98, 136, 174)]
    seam = tube(M["weight"], (XA - 1.5, 0, -0.5), (XA - 1.5, WB, -0.5), 1.0, v=12, shadow=False)
    for k in range(7):                                    # grout holes into the rock below the heel
        tube(M["steel"], (0.6, 6 + 2.2 * k, -8), (0.6, 6 + 2.2 * k, -70 - 9 * (k % 3)), 0.35, v=8)

    def up(t):
        push.grow(smooth(0.0, 0.25, t))
        for j, a in enumerate(press): a.grow(smooth(0.2 + 0.06 * j, 0.45 + 0.06 * j, t))
        seam.hide_render = t < 0.35
        for j, a in enumerate(grip): a.grow(smooth(0.5 + 0.06 * j, 0.75 + 0.06 * j, t))
        k = smooth(0, 1, t)
        cam(lerp((300, 40, 70), (300, 150, 60), k), lerp((0, 40, 22), (0, 130, 25), k), 28)
    return up


def s9():                       # so it is a triangle: most concrete where the push is biggest
    M = mats(); section(M)
    arrows, env = pressure(M)
    me = bpy.data.meshes.new("waste")
    prof = [(WC, H), (WB, H), (WB, 0.0), (WC, KNEE)]
    v = [(x, y, z) for x in (-1.0, XA - 1.2) for y, z in prof]
    me.from_pydata(v, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    me.materials.append(M["ghost"])
    waste = link(bpy.data.objects.new("waste", me))
    mix = M["ghost"].node_tree.nodes["mix"]
    edge = [tube(M["white"], (XA, a[0], a[1]), (XA, b[0], b[1]), 0.6, v=8, shadow=False) for a, b in
            (((WC, H), (WB, H)), ((WB, H), (WB, 0.0)))]

    def up(t):
        show_pressure(arrows, env, 1.0)
        f = 1 - smooth(0.35, 0.75, t)
        mix.inputs[0].default_value = 0.6 * f
        waste.location.z = 60 * smooth(0.35, 0.8, t); waste.hide_render = f < 0.02
        for o in edge: o.hide_render = t > 0.35
        k = smooth(0, 1, t)
        cam(lerp((560, 20, 230), (600, 10, 130), k), lerp((0, 30, 80), (0, 20, 62), k), 30)
    return up


# ---- the house with a roof tank

FL = [0.45, 3.45, 6.45]          # floor levels
ROOF = 9.45
TANKZ = ROOF + 0.15 + 0.5        # tank bottom
SPEED = [2.55, 1.75, 0.95]       # jet speed at each floor's tap (lower floor, more water above it)


def jet_points(p0, v, ang=0.42, floor=0.0, n=16):
    pts = []
    vy, vz = -v * math.cos(ang), -v * math.sin(ang)
    for k in range(n + 1):
        tt = 0.45 * k / n
        p = Vector((p0[0], p0[1] + vy * tt, p0[2] + vz * tt - 4.9 * tt * tt))
        if p.z < floor:
            pts.append(p); break
        pts.append(p)
    return pts


def house(M):
    tiles_w = tiles((0.78, 0.84, 0.86), (0.70, 0.78, 0.80), 0.3, (0.55, 0.57, 0.56))
    tiles_f = tiles((0.55, 0.50, 0.44), (0.50, 0.45, 0.40), 0.4, (0.35, 0.33, 0.30), wall=False)
    paint = mat("paint", (0.86, 0.80, 0.66), (0.78, 0.72, 0.58), 2, 0.8, bump=0.05, bscale=40)
    outside = mat("outside", (0.78, 0.62, 0.42), (0.66, 0.52, 0.36), 1.5, 0.85, bump=0.2, bscale=20)
    slab = mat("slab", (0.55, 0.54, 0.52), (0.45, 0.44, 0.42), 3, 0.9, bump=0.3, bscale=20)
    gi = mat("gi", (0.58, 0.59, 0.60), (0.45, 0.46, 0.47), 20, 0.35, 0.9)
    brass = mat("brass", (0.75, 0.55, 0.22), rough=0.25, metal=1.0)
    W0, W1, D1 = -2.0, 2.0, 1.6
    for k, z in enumerate(FL + [ROOF]):
        box(slab, (W1 - W0 + 0.5, D1 + 1.8, 0.15 if k < 3 else 0.15), (0, D1 - (D1 + 1.8) / 2 + 0.25, z - 0.075), bevel=0)
        if k < 3:
            box(tiles_f, (W1 - W0, D1 + 1.2, 0.02), (0, D1 - (D1 + 1.2) / 2, z + 0.01), bevel=0)
    box(slab, (W1 - W0 + 0.5, D1 + 1.8, 0.45), (0, D1 - (D1 + 1.8) / 2 + 0.25, 0.225), bevel=0)    # plinth
    box(outside, (W1 - W0 + 0.5, 0.25, ROOF), (0, D1 + 0.125, ROOF / 2), bevel=0)                  # back wall
    for x in (W0 - 0.125, W1 + 0.125):
        box(outside, (0.25, D1 + 1.6, ROOF + 0.9), (x, D1 - (D1 + 1.6) / 2 + 0.25, (ROOF + 0.9) / 2), bevel=0)
    box(outside, (W1 - W0 + 0.5, 0.2, 0.9), (0, D1 + 0.15, ROOF + 0.45), bevel=0)                  # roof parapet
    for z in FL:
        box(tiles_w, (W1 - W0, 0.02, 1.8), (0, D1 - 0.01, z + 0.9), bevel=0)
        box(paint, (W1 - W0, 0.02, 3.0 - 1.95), (0, D1 - 0.005, z + 1.8 + (3.0 - 1.95) / 2), bevel=0)
        for x in (W0, W1):
            box(paint, (0.02, D1 + 1.2, 2.85), (x + (0.01 if x < 0 else -0.01), D1 - (D1 + 1.2) / 2, z + 1.42), bevel=0)
        box(M["glass"], (0.04, 0.7, 0.6), (W0 + 0.02, 0.6, z + 2.1), bevel=0)
        box(gi, (0.05, 0.78, 0.04), (W0 + 0.03, 0.6, z + 2.42), bevel=0)
        cyl(glow((0.95, 0.97, 1.0), 4), 0.016, 0.9, (W1 - 0.05, 0.3, z + 2.55), rot=(math.pi / 2, 0, 0), v=12, bevel=0)
        lamp("AREA", (W1 - 0.4, 0.3, z + 2.5), 12, (0.95, 0.97, 1.0), 0.8, look=(0, 0.8, z + 0.5))
        stool = mat(f"stool{z}", (0.75, 0.12, 0.08) if z > 3 else (0.95, 0.65, 0.1), rough=0.35)
        box(stool, (0.32, 0.32, 0.03), (-0.9, 0.55, z + 0.25), bevel=0.01)
        for sx in (-0.13, 0.13):
            for sy in (-0.13, 0.13):
                box(stool, (0.03, 0.03, 0.24), (-0.9 + sx, 0.55 + sy, z + 0.12), bevel=0.005)
        box(M["rail"], (0.6, 0.14, 0.025), (-1.2, 1.52, z + 1.45), bevel=0.005)
        for j, c in enumerate(((0.9, 0.9, 0.95), (0.2, 0.55, 0.8), (0.85, 0.35, 0.5))):
            cyl(mat(f"bt{z}{j}", c, rough=0.3), 0.03, 0.17, (-1.4 + 0.17 * j, 1.52, z + 1.55), v=16, bevel=0.01)
        box(mat(f"towel{z}", (0.85, 0.75, 0.45), (0.7, 0.6, 0.35), 40, 0.95), (0.4, 0.03, 0.6), (-0.3, 1.565, z + 1.35), bevel=0.01)
    # tank on its stand, pipe down the back wall, a tap on every floor
    box(slab, (1.6, 1.4, 0.5), (1.0, 0.75, ROOF + 0.4), bevel=0.02)
    tank = mat("tank", (0.02, 0.02, 0.022), (0.05, 0.05, 0.05), 6, 0.35, coat=0.5)
    cyl(tank, 0.62, 1.35, (1.0, 0.75, TANKZ + 0.675), v=48, bevel=0.06)
    for z in (0.3, 0.65, 1.0):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.625, minor_radius=0.02, location=(1.0, 0.75, TANKZ + z))
        put(bpy.context.object, tank)
    cyl(tank, 0.22, 0.08, (1.0, 0.75, TANKZ + 1.38), v=32, bevel=0.02)
    tube(gi, (1.0, 1.36, TANKZ + 0.12), (1.0, 1.42, TANKZ + 0.12), 0.025, v=12)
    tube(gi, (1.0, 1.42, TANKZ + 0.12), (1.0, 1.42, FL[0] + 0.75), 0.025, v=12)
    taps = []
    for k, z in enumerate(FL):
        zt = z + 0.75
        tube(gi, (1.0, 1.42, zt), (0.4, 1.42, zt), 0.022, v=12)
        tube(brass, (0.4, 1.42, zt), (0.4, 1.36, zt), 0.02, v=12)
        tube(brass, (0.4, 1.36, zt), (0.4, 1.33, zt - 0.03), 0.016, v=12)
        handle = box(brass, (0.08, 0.012, 0.012), (0.4, 1.38, zt + 0.045), bevel=0.003)
        cyl(brass, 0.008, 0.04, (0.4, 1.38, zt + 0.025), v=8, bevel=0)
        taps.append((Vector((0.4, 1.33, zt - 0.035)), handle))
    return taps


def tiles(c1, c2, size=0.6, mortar=(0.5, 0.49, 0.46), gloss=0.2, wall=True):
    m = bpy.data.materials.new("tiles"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = gloss; b.inputs["Coat Weight"].default_value = 0.2
    co = nt.nodes.new("ShaderNodeNewGeometry")
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
    br.inputs["Scale"].default_value = 1 / size
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.02; br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (math.pi / 2 if wall else 0, 0, 0)
    L(co.outputs["Position"], mp.inputs["Vector"]); L(mp.outputs[0], br.inputs["Vector"])
    L(br.outputs["Color"], b.inputs["Base Color"])
    return m


def street(M):
    pave = mat("pave", (0.30, 0.29, 0.27), (0.22, 0.21, 0.20), 3, 0.85, bump=0.4, bscale=12)
    box(pave, (200, 200, 0.1), (0, 0, -0.05), bevel=0)
    rng = random.Random(5)
    for x0, w in ((-12.5, 8), (12.5, 8), (-21.5, 9), (21.5, 9)):
        h = rng.uniform(7, 13)
        box(rng.choice(M["house"]), (w, 9, h), (x0, 2.5, h / 2), bevel=0.05)
        for z in [1.6 + 3 * k for k in range(int(h // 3))]:
            for xx in (x0 - w / 4, x0 + w / 4):
                box(M["glass"], (1.2, 0.1, 1.2), (xx, -2.02, z), bevel=0)
                box(M["rail"], (1.6, 0.4, 0.08), (xx, -2.2, z + 0.75), bevel=0.01)
    box(M["house"][1], (60, 10, 16), (0, 22, 8), bevel=0.05)
    for x in (-6.0, 5.5):
        cyl(mat("bark", (0.10, 0.07, 0.05), rough=0.9), 0.15, 3.5, (x, -4.0, 1.75), v=12, bevel=0)
        r = random.Random(int(x * 10))
        for _ in range(6):
            ball(M["leaf"], r.uniform(0.9, 1.5), (x + r.uniform(-1, 1), -4 + r.uniform(-1, 1), 3.8 + r.uniform(0, 1.2)))


def sweep(me, pts, radii, seg=14):
    """Fills mesh `me` with one smooth tube through pts (a stream of water)."""
    verts, faces, n = [], [], len(pts)
    for i, p in enumerate(pts):
        q = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).to_track_quat("Z", "Y")
        verts += [p + q @ Vector((math.cos(TAU * s / seg) * radii[i], math.sin(TAU * s / seg) * radii[i], 0))
                  for s in range(seg)]
    faces = [(i * seg + s, i * seg + (s + 1) % seg, (i + 1) * seg + (s + 1) % seg, (i + 1) * seg + s)
             for i in range(n - 1) for s in range(seg)]
    me.clear_geometry(); me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()


def pool_mat():
    m = bpy.data.materials.new("pool"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.8, 0.9, 1.0, 1); b.inputs["Roughness"].default_value = 0.03
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.33
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    wv = node(nt, "ShaderNodeTexWave", Scale=40.0, Distortion=3.0, Detail=2.0)
    wv.wave_type = "RINGS"; nt.links.new(mp.outputs[0], wv.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", Strength=0.4, Distance=0.01)
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def water_mat():
    m = bpy.data.materials.new("jet"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.93, 1.0, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.33
    b.inputs["Emission Color"].default_value = (0.75, 0.88, 1.0, 1); b.inputs["Emission Strength"].default_value = 0.15
    return m


def bucket(m, loc, r=0.17, h=0.3):
    x, y, z = loc
    bpy.ops.mesh.primitive_cone_add(radius1=r * 0.82, radius2=r, depth=h, vertices=40, location=(x, y, z + h / 2))
    o = put(bpy.context.object, m); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.006
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9], context="FACES")
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.008, location=(x, y, z + h))
    put(bpy.context.object, m)
    return z + h * 0.72


def taps_scene(M, open_k=None):
    taps = house(M); street(M)
    jm = water_mat(); pool = pool_mat(); foam = glow((0.92, 0.96, 1.0), 0.6)
    colors = [mat(f"b{k}", c, tuple(x * 0.85 for x in c), 4, 0.35) for k, c in enumerate(
        [(0.05, 0.25, 0.65), (0.65, 0.08, 0.06), (0.10, 0.45, 0.15)])]
    out = []
    for k, (p0, handle) in enumerate(taps):
        v = SPEED[k]
        pts = jet_points(p0, v, floor=FL[k] + 0.25)
        land = pts[-1]
        top = bucket(colors[k], (land.x, land.y, FL[k] + 0.02))
        pts = jet_points(p0, v, floor=top, n=36)
        r = 0.004 + 0.0065 * v
        me = bpy.data.meshes.new("jet"); me.materials.append(jm)
        stream = link(bpy.data.objects.new("jet", me))
        surf = cyl(pool, 0.135 + 0.01 * k, 0.01, (pts[-1].x, pts[-1].y, top), v=48, bevel=0)
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 2.2, minor_radius=r * 0.9, location=(pts[-1].x, pts[-1].y, top + 0.004))
        put(bpy.context.object, foam)
        drops = [ball(jm, 0.005 + 0.003 * v, (0, 0, -99), 2) for _ in range(int(6 + 8 * v))]
        segs = (stream, r)
        mug = mat(f"mug{k}", (0.9, 0.55, 0.1), rough=0.3)
        cyl(mug, 0.05, 0.1, (p0.x - 0.42, pts[-1].y + 0.1, FL[k] + 0.07), v=24, bevel=0.005)
        out.append((pts, segs, drops, v, handle, top))
    return out


def splash(jets, t, open_k=1.0):
    r = random.Random(int(t * 47) + 5)
    for pts, segs, drops, v, handle, top in jets:
        end = pts[-1]
        on = open_k > 0.05
        stream, rad = segs
        cnt = int(len(pts) * min(1.0, open_k * 1.2))
        stream.hide_render = not on or cnt < 2
        if cnt >= 2:
            ph = r.uniform(0, TAU)
            sweep(stream.data, pts[:cnt], [rad * (1 + 0.25 * j / len(pts)) * (1 + 0.07 * math.sin(1.7 * j + ph))
                                            for j in range(cnt)])
        for d in drops:
            a = r.uniform(0, TAU); rr = r.uniform(0.01, 0.03 + 0.03 * v)
            d.location = (end.x + rr * math.cos(a), end.y + rr * math.sin(a), top + r.uniform(0.0, 0.04 + 0.05 * v))
            d.hide_render = not on or open_k < 0.9
        handle.rotation_euler = (0, 0, open_k * 1.4)


def s10():                      # at home too: the lower the tap below the tank, the stronger the flow
    M = mats(); jets = taps_scene(M)

    def up(t):
        splash(jets, t)
        k = smooth(0, 1, t)
        k = 0.75 * t + 0.25 * smooth(0, 1, t)
        cam(lerp((0.75, -1.75, 10.6), (0.55, -1.75, 1.45), k), lerp((0.7, 1.0, 9.7), (0.4, 1.0, 0.62), k), 32)
    return up


def s11():                      # at the bottom the push is about 200 tonnes per square metre, so the wall is widest there
    M = mats(); riv, _ = valley(M)

    def up(t):
        flow(riv, t)
        k = smooth(0, 1, t)
        cam(lerp((40, 420, 200), (30, 330, 16), k), lerp((0, 60, 170), (0, 120, 60), k), 24)
    return up


def s12():                      # today: is the top tap or the bottom tap stronger in your home?
    M = mats(); jets = taps_scene(M)
    pts = jets[0][0]

    def up(t):
        splash(jets, t, smooth(0.12, 0.45, t))
        k = smooth(0, 1, t)
        cam(lerp((0.05, 0.05, 1.35), (0.0, -0.25, 1.45), k), lerp((0.4, 1.2, 0.74), (0.35, 1.05, 0.7), k), 26, 2.4)
    return up


run([s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12], world=world)
