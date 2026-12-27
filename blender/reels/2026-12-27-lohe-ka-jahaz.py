"""27 Dec 2026 (18:00) reel: why does a heavy iron ship not sink? (iron is about 8 times as heavy as the same amount of
water, so a nail sinks; anything in water pushes water aside, and the water pushes it up with the weight of the water
it pushed aside; a solid 1 tonne iron ball pushes aside only about 127 kg of water and sinks; the same tonne of iron
as a hollow box 2 m x 1 m x 1 m pushes aside 1,000 kg of water when it is half in, and floats; a ship settles until
the water it pushes aside weighs as much as the ship (about 50,000 t here), loading makes it settle deeper (the load
line marks the limit), and if water fills it the air's place is gone and it sinks; a steel katori in a bucket does
the same)
One scene per run:  python blender/reels/2026-12-27-lohe-ka-jahaz.py SCENE stills|full OUTDIR
Thirteen scenes (run order at the bottom). Everything is modelled here: a container port at golden hour (concrete
quay with fenders, bollards and mooring lines, two ship-to-shore gantry cranes, light towers, a container yard,
sheds, a town and hills behind), a 200 m container ship (shaped hull with red bottom, black boot-top and a load-line
mark, bulbous bow, hatch covers, about 400 containers, accommodation block with windows and bridge wings, funnel,
lifeboat, rails), a harbour tug, and on the quay a 3 m glass test tank with a level gauge under a yellow hoist with a
crane scale, a 1 tonne iron ball, a 1 tonne hollow iron box, a beam balance, a nail, a steel bucket with a katori, a
spoon and a brass lota. No outside assets. Units: 1 = 1 m."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *
from mathutils import Matrix

TAU = 2 * math.pi
SUN = Vector((0.30, -0.90, 0.33)).normalized()     # low evening sun from the sea side
WARM = (1.0, 0.80, 0.58)
HAZE = (0.80, 0.72, 0.64)
UP = (0.22, 0.66, 1.0)              # water's push (blue)
DOWN = (1.0, 0.36, 0.04)            # weight (orange)

L, B, D, T = 200.0, 32.0, 18.0, 11.0        # ship: 200 m x 32 m, 18 m deep, 11 m in the water: about 50,000 t
ZQ, QY = 3.5, 17.5                          # quay top and quay face
CUTY = -40.0                                # the cut-open sea's front face (scene 9)
TX, TY = -150.0, 32.0                       # test tank on the quay
ZP = ZQ + 0.12                              # paving of the work area
TF = ZP + 0.26                              # tank floor (inside)
TLX, TWY, TH = 3.0, 1.6, 1.8                # tank inside: length (x), width (y), height
AREA = TLX * TWY                            # 4.8 m2
LEVEL0 = 1.15                               # water depth before anything goes in
RB = 0.312                                  # 1 tonne iron ball (7,870 kg/m3: 0.127 m3)
VB = 0.127                                  # its volume (m3): pushes aside 127 kg of water
BXL, BXW, BXH, PL = 2.0, 1.0, 1.0, 0.016    # 1 tonne hollow box of 16 mm plate: floats 0.5 m deep
BX, BY = TX + 3.1, TY - 2.4                 # bucket
BEAM_Z = TF + 4.35                          # hoist beam
SINK = 0.008                                # water bodies start inside the floor under them


# ------------------------------------------------------------------ helpers

def link(o):
    bpy.context.collection.objects.link(o); return o


# Primitives through the data API (no bpy.ops): with thousands of objects in the scene each operator call is slow.
def _new(name, bm, m, loc, rot=(0, 0, 0), bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if m: me.materials.append(m)
    o = link(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2
    return o


def box(m, size, loc, rot=(0, 0, 0), bevel=0.04):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return _new("box", bm, m, loc, rot, bevel)


def cyl(m, r, h, loc, rot=(0, 0, 0), v=48, bevel=0.05):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=v, radius1=r, radius2=r, depth=h)
    return _new("cyl", bm, m, loc, rot, bevel)


def rod(m, a, b, r):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(m, r, d.length, (a + b) / 2, v=10, bevel=0)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o


def lamp(kind, loc, power, color=(1, 1, 1), size=1.0, look=None, radius=0.05):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color
    if kind == "AREA": l.size = size
    if kind in ("POINT", "SPOT"): l.shadow_soft_size = radius
    if kind == "SUN": l.angle = math.radians(1.2)
    o = link(bpy.data.objects.new("l", l)); o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def cam(loc, look, lens, fstop=None):
    camera(loc, look, lens, fstop)
    c = bpy.context.scene.camera.data; c.clip_start = 0.02; c.clip_end = 12000


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def smoothed(o):
    for p in o.data.polygons: p.use_smooth = True
    return o


def ball(m, r, loc, scale=(1, 1, 1), seg=32):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = _new("ball", bm, m, loc, smooth=True); o.scale = scale
    return o


def tube(m, a, b, r, v=16):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(m, r, d.length, (a + b) / 2, v=v, bevel=0)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return smoothed(o)


def ring(m, R, r, loc, rot=(0, 0, 0), nu=40, nv=10):
    bm = bmesh.new(); vs = []
    for i in range(nu):
        a = TAU * i / nu
        for j in range(nv):
            b = TAU * j / nv; rr = R + r * math.cos(b)
            vs.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
    for i in range(nu):
        for j in range(nv):
            i2, j2 = (i + 1) % nu, (j + 1) % nv
            bm.faces.new((vs[i * nv + j], vs[i2 * nv + j], vs[i2 * nv + j2], vs[i * nv + j2]))
    return _new("ring", bm, m, loc, rot, smooth=True)


def cone(m, r1, r2, h, loc, rot=(0, 0, 0), v=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=v, radius1=r1, radius2=r2, depth=h)
    return _new("cone", bm, m, loc, rot, smooth=True)


def mesh(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if m: me.materials.append(m)
    return o


def unit_box(name, size, m, base=True):
    """A box mesh (outward normals) to share between many objects; its origin is at the bottom centre."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if base: bmesh.ops.translate(bm, vec=(0, 0, size[2] / 2), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    return me


def inst(me, loc, color=None, rot=(0, 0, 0)):
    o = link(bpy.data.objects.new(me.name, me)); o.location = loc; o.rotation_euler = rot
    if color: o.color = (*color, 1)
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


FRONT = (math.pi / 2, 0, 0)          # text facing -y


def label(text, loc, size, m, rot=FRONT):
    c = bpy.data.curves.new("txt", "FONT"); c.body = text; c.size = size; c.extrude = size * 0.03
    c.align_x = "CENTER"; c.align_y = "CENTER"
    o = link(bpy.data.objects.new("txt", c)); o.location = loc; o.rotation_euler = rot; o.visible_shadow = False
    c.materials.append(m)
    return o


class Arrow:
    """A glowing arrow whose tip is at `tip`, pointing along u; grow(k) draws it out from the tip backwards."""
    def __init__(self, m, tip, u, length, r, hl=None):
        u = Vector(u).normalized(); hl = hl or r * 3.2; q = u.to_track_quat("Z", "Y")
        self.u, self.hl = u, hl
        self.parts = []
        for kind in ("shaft", "head"):
            bm = bmesh.new()
            if kind == "shaft":
                bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=length)
                bmesh.ops.translate(bm, vec=(0, 0, -length / 2 + hl * 0.1), verts=bm.verts)
            else:
                bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r * 2.3, radius2=0, depth=hl)
                bmesh.ops.translate(bm, vec=(0, 0, hl / 2), verts=bm.verts)
            me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free()
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(m)
            o = link(bpy.data.objects.new(kind, me)); o.visible_shadow = False
            o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
            self.parts.append(o)
        self.move(tip)
        self.grow(1.0)

    def move(self, tip):
        for o in self.parts: o.location = Vector(tip) - self.u * self.hl

    def grow(self, k):
        shaft, head = self.parts
        on = k > 0.01
        shaft.hide_render = head.hide_render = not on
        shaft.scale = (1, 1, max(0.01, k)); head.scale = (1, 1, 1) if on else (0.01, 0.01, 0.01)


class Rope:
    """A straight cable or chain between two points that move."""
    def __init__(self, m, r, v=10):
        self.o = smoothed(cyl(m, r, 1.0, (0, 0, 0), v=v, bevel=0)); self.o.rotation_mode = "QUATERNION"

    def set(self, a, b):
        a, b = Vector(a), Vector(b); d = b - a
        self.o.location = (a + b) / 2; self.o.scale = (1, 1, max(d.length, 1e-3))
        self.o.rotation_quaternion = d.to_track_quat("Z", "Y")


def bump(x):
    return math.sin(math.pi * x) ** 0.6 if 0 < x < 1 else 0.0


def show(o, k):
    o.hide_render = k < 0.02; o.scale = (max(k, 0.01),) * 3


def adopt(before, root):
    """Parents every top-level object made since `before` to root (root sits at the origin while building)."""
    for o in bpy.data.objects:
        if o.name not in before and o is not root and o.parent is None:
            o.parent = root


# ------------------------------------------------------------------ materials

def hazed(m, k=2600.0, amount=0.7, power=0.5):
    """Aerial perspective: far surfaces fade into the warm evening air."""
    nt = m.node_tree; Lk = nt.links.new
    out = nt.nodes["Material Output"]; b = nt.nodes["Principled BSDF"]
    cd = nt.nodes.new("ShaderNodeCameraData")
    e = math_node(nt, "EXPONENT", math_node(nt, "DIVIDE", cd.outputs["View Distance"], -k))
    fac = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, e), amount)
    em = node(nt, "ShaderNodeEmission", Color=(*HAZE, 1), Strength=power)
    mx = nt.nodes.new("ShaderNodeMixShader")
    Lk(fac, mx.inputs[0]); Lk(b.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs["Surface"])
    return m


def clear(name, tint=(0.9, 0.95, 1.0), rough=0.02, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = rough; b.inputs["IOR"].default_value = ior
    return m


def sea_mat():
    m = bpy.data.materials.new("sea"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; Lk = nt.links.new
    b.inputs["Base Color"].default_value = (0.010, 0.034, 0.038, 1)
    b.inputs["Roughness"].default_value = 0.05; b.inputs["IOR"].default_value = 1.33
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.name = "Mapping"
    Lk(geo.outputs["Position"], mp.inputs["Vector"])
    n1 = node(nt, "ShaderNodeTexNoise", Scale=0.11, Detail=6.0, Roughness=0.6)
    n2 = node(nt, "ShaderNodeTexNoise", Scale=0.7, Detail=3.0, Roughness=0.5)
    wv = node(nt, "ShaderNodeTexWave", Scale=0.04, Distortion=7.0, Detail=3.0)
    for n in (n1, n2, wv): Lk(mp.outputs[0], n.inputs["Vector"])
    h = math_node(nt, "ADD", n1.outputs["Fac"], math_node(nt, "MULTIPLY", n2.outputs["Fac"], 0.35))
    h = math_node(nt, "ADD", h, math_node(nt, "MULTIPLY", wv.outputs["Fac"], 0.45))
    bp = node(nt, "ShaderNodeBump", Strength=0.2, Distance=0.5)
    Lk(h, bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def hull_mat(name, Tm, Dm, bottom, boot, top, ghost=False):
    """Paint by height above the keel (object space): anti-fouling, a black boot-top band, then the topsides.
    With ghost, a value node named 'ghost' makes everything below the real water line glow blue."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; Lk = nt.links.new
    b.inputs["Roughness"].default_value = 0.42; b.inputs["Coat Weight"].default_value = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    Lk(tc.outputs["Object"], sep.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*bottom, 1)
    e[1].position = (Tm + 0.9 * Dm / 18) / Dm; e[1].color = (*top, 1)
    k = e.new((Tm - 0.6 * Dm / 18) / Dm); k.color = (*boot, 1)
    Lk(math_node(nt, "DIVIDE", sep.outputs["Z"], Dm), rp.inputs["Fac"])
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.35, 0.35, 0.03)
    Lk(tc.outputs["Object"], mp.inputs["Vector"])
    nz = node(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=8.0, Roughness=0.62); Lk(mp.outputs[0], nz.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    Lk(math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", nz.outputs["Fac"], 0.42), 0.9), mx.inputs["Factor"])
    Lk(rp.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (0.10, 0.055, 0.03, 1)
    Lk(mx.outputs[2], b.inputs["Base Color"])
    if ghost:
        geo = nt.nodes.new("ShaderNodeNewGeometry"); s2 = nt.nodes.new("ShaderNodeSeparateXYZ")
        Lk(geo.outputs["Position"], s2.inputs[0])
        v = nt.nodes.new("ShaderNodeValue"); v.name = "ghost"; v.outputs[0].default_value = 0.0
        g = math_node(nt, "MULTIPLY", math_node(nt, "LESS_THAN", s2.outputs["Z"], 0.0), v.outputs[0])
        b.inputs["Emission Color"].default_value = (*UP, 1)
        Lk(g, b.inputs["Emission Strength"])
    return m


def container_mat():
    m = bpy.data.materials.new("container"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; Lk = nt.links.new
    b.inputs["Roughness"].default_value = 0.55; b.inputs["Metallic"].default_value = 0.25
    oi = nt.nodes.new("ShaderNodeObjectInfo"); geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = node(nt, "ShaderNodeTexNoise", Scale=1.3, Detail=7.0, Roughness=0.6); Lk(geo.outputs["Position"], nz.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    Lk(math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", nz.outputs["Fac"], 0.45), 1.2), mx.inputs["Factor"])
    Lk(oi.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (0.12, 0.07, 0.045, 1)
    Lk(mx.outputs[2], b.inputs["Base Color"])
    wv = node(nt, "ShaderNodeTexWave", Scale=1.1, Distortion=0.0)
    wv.wave_type = "BANDS"; wv.bands_direction = "X"
    Lk(geo.outputs["Position"], wv.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", Strength=0.35, Distance=0.04)
    Lk(wv.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def water_mat(name="water", tint=(0.86, 0.97, 0.95), absorb=(0.55, 0.86, 0.80), density=0.55):
    """Clear water: glass-like surface (IOR 1.33) and a faint green-blue body; a rings ripple on 'Mapping'."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; Lk = nt.links.new
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = 0.0
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.33
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.name = "Mapping"
    Lk(geo.outputs["Position"], mp.inputs["Vector"])
    wv = node(nt, "ShaderNodeTexWave", Scale=2.6, Distortion=0.6, Detail=1.0); wv.name = "Wave"
    wv.wave_type = "RINGS"; Lk(mp.outputs[0], wv.inputs["Vector"])
    nz = node(nt, "ShaderNodeTexNoise", Scale=6.0, Detail=3.0); Lk(geo.outputs["Position"], nz.inputs["Vector"])
    h = math_node(nt, "ADD", wv.outputs["Fac"], math_node(nt, "MULTIPLY", nz.outputs["Fac"], 0.15))
    bp = node(nt, "ShaderNodeBump", Strength=0.05, Distance=0.01); bp.name = "Ripple"
    Lk(h, bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    ab = node(nt, "ShaderNodeVolumeAbsorption", Color=(*absorb, 1), Density=density)
    Lk(ab.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def water_volume(density=0.022, tint=(0.20, 0.58, 0.58)):
    """Sea water seen through the cut face: a coloured volume behind a fully clear skin."""
    m = bpy.data.materials.new("seavol"); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes["Material Output"]; nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); nt.links.new(tr.outputs[0], out.inputs["Surface"])
    ab = node(nt, "ShaderNodeVolumeAbsorption", Color=(*tint, 1), Density=density)
    em = node(nt, "ShaderNodeEmission", Color=(0.10, 0.32, 0.34, 1), Strength=0.0025)
    ad = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(ab.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs["Volume"])
    return m


def ghost_mat(color=UP, k=0.22, power=1.2):
    """See-through glowing blue: the water an object pushes aside."""
    m = bpy.data.materials.new("ghost"); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes["Material Output"]; nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = node(nt, "ShaderNodeEmission", Color=(*color, 1), Strength=power)
    lw = node(nt, "ShaderNodeLayerWeight", Blend=0.35)
    f = math_node(nt, "ADD", math_node(nt, "MULTIPLY", lw.outputs["Facing"], 0.5), k)
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.name = "mix"
    nt.links.new(f, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def molten_mat():
    m = mat("molten", (0.05, 0.045, 0.045), (0.16, 0.08, 0.04), scale=0.6, rough=0.5, metal=0.6, bump=0.4, bscale=2)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.30, 0.03, 1)
    return m


def mats():
    M = {}
    M["sea"] = sea_mat()
    M["concrete"] = mat("concrete", (0.30, 0.29, 0.27), (0.42, 0.41, 0.38), scale=0.35, rough=0.88, bump=0.25, bscale=4)
    M["slab"] = mat("slab", (0.40, 0.39, 0.36), (0.31, 0.30, 0.28), scale=1.6, rough=0.8, bump=0.35, bscale=9)
    M["wet"] = mat("wet", (0.05, 0.06, 0.045), (0.17, 0.17, 0.14), scale=0.5, rough=0.5, bump=0.4, bscale=4)
    M["kerb"] = mat("kerb", (0.62, 0.44, 0.03), (0.35, 0.30, 0.22), scale=1.8, rough=0.6)
    M["linepaint"] = mat("linepaint", (0.70, 0.52, 0.06), rough=0.7)
    M["rubber"] = mat("rubber", (0.022, 0.022, 0.024), (0.05, 0.05, 0.05), scale=5, rough=0.75, bump=0.3, bscale=25)
    M["bollard"] = mat("bollard", (0.035, 0.035, 0.04), (0.16, 0.08, 0.04), scale=8, rough=0.5, metal=0.6, bump=0.3, bscale=40)
    M["rail"] = mat("rail", (0.30, 0.29, 0.28), rough=0.35, metal=1.0)
    M["rope"] = mat("rope", (0.55, 0.42, 0.22), (0.40, 0.30, 0.15), scale=30, rough=0.85)
    M["hull"] = hull_mat("hull", T, D, (0.30, 0.035, 0.025), (0.012, 0.012, 0.014), (0.018, 0.035, 0.085), ghost=True)
    M["tughull"] = hull_mat("tughull", 3.2, 5.0, (0.22, 0.05, 0.03), (0.012, 0.012, 0.014), (0.30, 0.03, 0.02))
    M["deck"] = mat("deck", (0.16, 0.06, 0.035), (0.11, 0.05, 0.035), scale=0.5, rough=0.6)
    M["super"] = mat("super", (0.78, 0.78, 0.75), (0.64, 0.63, 0.60), scale=0.6, rough=0.45)
    M["window"] = mat("window", (0.012, 0.018, 0.026), rough=0.05, metal=0.3, coat=0.5)
    M["funnel"] = mat("funnel", (0.62, 0.20, 0.025), rough=0.45)
    M["soot"] = mat("soot", (0.02, 0.02, 0.02), rough=0.8)
    M["lifeboat"] = mat("lifeboat", (0.85, 0.26, 0.02), rough=0.35, coat=0.4)
    M["box"] = container_mat()
    M["hatch"] = mat("hatch", (0.17, 0.18, 0.18), (0.11, 0.09, 0.07), scale=0.8, rough=0.6)
    M["crane"] = mat("crane", (0.56, 0.60, 0.62), (0.47, 0.49, 0.50), scale=0.5, rough=0.5)
    M["red"] = mat("red", (0.48, 0.04, 0.03), rough=0.5)
    M["iron"] = mat("iron", (0.045, 0.045, 0.05), (0.19, 0.085, 0.035), scale=14, rough=0.6, metal=0.7, bump=0.5, bscale=90)
    M["primer"] = mat("primer", (0.26, 0.27, 0.28), (0.22, 0.11, 0.045), scale=5, rough=0.55, metal=0.3, bump=0.2, bscale=60)
    M["steel"] = mat("steel", (0.60, 0.60, 0.62), (0.70, 0.70, 0.72), scale=40, rough=0.2, metal=1.0)
    M["frame"] = mat("frame", (0.10, 0.11, 0.12), (0.20, 0.11, 0.05), scale=12, rough=0.45, metal=0.7)
    M["glass"] = clear("glass", (0.90, 0.97, 0.95), 0.01)
    M["tankwater"] = water_mat()
    M["inwater"] = water_mat("inwater")
    M["buckwater"] = water_mat("buckwater", density=1.2)
    M["wood"] = mat("wood", (0.30, 0.17, 0.08), (0.42, 0.26, 0.12), scale=6, rough=0.6, bump=0.3, bscale=40)
    M["brass"] = mat("brass", (0.55, 0.34, 0.09), (0.62, 0.42, 0.14), scale=30, rough=0.28, metal=1.0)
    M["yellow"] = mat("yellow", (0.75, 0.48, 0.02), (0.60, 0.40, 0.05), scale=6, rough=0.45, coat=0.3)
    M["foam"] = mat("foam", (0.86, 0.88, 0.89), rough=0.9)
    M["shed"] = mat("shed", (0.42, 0.44, 0.45), (0.33, 0.34, 0.36), scale=0.2, rough=0.6)
    M["roof"] = mat("roof", (0.30, 0.34, 0.38), (0.24, 0.26, 0.28), scale=0.3, rough=0.5, metal=0.4)
    M["hill"] = hazed(mat("hill", (0.08, 0.10, 0.05), (0.15, 0.13, 0.08), scale=0.004, rough=0.9), 1300, 0.88, 0.6)
    M["city"] = hazed(mat("city", (0.46, 0.42, 0.37), (0.30, 0.28, 0.26), scale=0.03, rough=0.8), 800, 0.8, 0.6)
    M["land"] = hazed(mat("land", (0.17, 0.14, 0.10), (0.24, 0.20, 0.14), scale=0.02, rough=0.9), 1200, 0.85, 0.6)
    M["lamp"] = glow((1.0, 0.86, 0.62), 16)
    M["led"] = glow((1.0, 0.10, 0.03), 8)
    M["lcd"] = mat("lcd", (0.01, 0.012, 0.01), rough=0.2)
    M["up"] = glow(UP, 2.0)
    M["down"] = glow(DOWN, 2.0)
    M["txtw"] = glow((1, 1, 1), 2.4)
    M["txtb"] = glow((0.40, 0.78, 1.0), 2.4)
    M["txto"] = glow((1.0, 0.45, 0.06), 2.4)
    M["txto2"] = glow((1.0, 0.30, 0.02), 0.7)
    M["paintw"] = mat("paintw", (0.86, 0.86, 0.84), rough=0.5)
    M["tankfloor"] = mat("tankfloor", (0.34, 0.35, 0.35), (0.27, 0.28, 0.28), scale=6, rough=0.6, bump=0.15, bscale=40)
    M["gauge"] = mat("gauge", (0.86, 0.86, 0.83), rough=0.4)
    M["ink"] = mat("ink", (0.02, 0.02, 0.022), rough=0.4)
    M["ghost"] = ghost_mat()
    M["molten"] = molten_mat()
    M["soil"] = mat("soil", (0.20, 0.15, 0.10), (0.30, 0.24, 0.16), scale=0.15, rough=0.9, bump=0.4, bscale=1.5)
    M["sand"] = mat("sand", (0.28, 0.24, 0.17), (0.36, 0.31, 0.22), scale=0.3, rough=0.9, bump=0.3, bscale=5)
    M["cone"] = mat("cone", (0.85, 0.20, 0.02), rough=0.5)
    M["balti"] = mat("balti", (0.02, 0.10, 0.42), (0.03, 0.13, 0.50), scale=20, rough=0.35, coat=0.3)
    return M


# ------------------------------------------------------------------ the port

def world():
    sc = bpy.context.scene
    nt = sc.world.node_tree
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"; s.sun_disc = False
    s.sun_elevation = math.asin(SUN.z); s.sun_rotation = math.atan2(SUN.x, -SUN.y) % TAU
    s.air_density, s.dust_density = 1.4, 2.4
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.30
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    lamp("SUN", SUN * 100, 3.4, WARM, look=(0, 0, 0))
    sc.view_settings.exposure = -0.45
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.use_nodes = True; ct = sc.node_tree
    for n in list(ct.nodes): ct.nodes.remove(n)
    rl = ct.nodes.new("CompositorNodeRLayers"); out = ct.nodes.new("CompositorNodeComposite")
    g = ct.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.quality = "HIGH"; g.threshold = 1.5; g.size = 7
    ct.links.new(rl.outputs["Image"], g.inputs["Image"]); ct.links.new(g.outputs["Image"], out.inputs["Image"])


def sea_plane(M):
    return mesh("sea", [(-7000, -7000, 0), (7000, -7000, 0), (7000, 7000, 0), (-7000, 7000, 0)], [(0, 1, 2, 3)], M["sea"])


def wave(M, t):
    M["sea"].node_tree.nodes["Mapping"].inputs["Location"].default_value = (2.5 * t, 1.2 * t, 0)


def quay(M):
    box(M["concrete"], (900, 260, 23.5), (0, QY + 130, ZQ - 11.75), bevel=0)
    box(M["wet"], (900, 0.3, 23.5), (0, QY - 0.1, ZQ - 11.75), bevel=0)               # wet, stained face
    box(M["kerb"], (900, 0.5, 0.25), (0, QY + 0.3, ZQ + 0.12), bevel=0.03)              # yellow edge kerb
    for y in (QY + 3.0, QY + 31.0):                                                     # crane rails
        box(M["rail"], (900, 0.18, 0.12), (0, y, ZQ + 0.06), bevel=0)
    for x in range(-420, 421, 6):                                                       # painted lanes
        box(M["linepaint"], (3.0, 0.18, 0.01), (x, QY + 9.0, ZQ + 0.005), bevel=0)
        box(M["linepaint"], (3.0, 0.18, 0.01), (x, QY + 25.0, ZQ + 0.005), bevel=0)
    for x in range(-400, 401, 20):
        cyl(M["bollard"], 0.32, 0.75, (x, QY + 1.1, ZQ + 0.37), v=24, bevel=0.03)
        cyl(M["bollard"], 0.44, 0.12, (x, QY + 1.1, ZQ + 0.78), v=24, bevel=0.03)
        box(M["rubber"], (2.0, 1.3, 4.6), (x + 10, QY - 0.65, ZQ - 2.0), bevel=0.15)     # cell fenders


def light_tower(M, x, y):
    cyl(M["crane"], 0.45, 36, (x, y, ZQ + 18), v=16, bevel=0)
    box(M["crane"], (7.0, 0.5, 3.4), (x, y, ZQ + 36.5), bevel=0.05)
    for i in range(4):
        for j in range(2):
            box(M["lamp"], (1.2, 0.2, 0.9), (x - 2.4 + i * 1.6, y - 0.35, ZQ + 35.7 + j * 1.5), bevel=0.02)


def yard(M):
    rng = random.Random(4)
    me = unit_box("ctr", (12.19, 2.44, 2.59), M["box"])
    cols = [(0.30, 0.05, 0.03), (0.03, 0.08, 0.22), (0.03, 0.20, 0.20), (0.33, 0.33, 0.32), (0.55, 0.17, 0.02),
            (0.06, 0.18, 0.06), (0.58, 0.58, 0.55), (0.18, 0.03, 0.04), (0.60, 0.40, 0.03), (0.10, 0.12, 0.30)]
    for bx in range(-280, 200, 40):
        for by in (86.0, 110.0, 134.0):
            for i in range(3):
                for j in range(6):
                    if rng.random() < 0.14: continue
                    n = rng.choice((1, 2, 2, 3, 3, 4))
                    for k in range(n):
                        inst(me, (bx + i * 12.6, by + j * 2.55, ZQ + k * 2.61), rng.choice(cols))
    for x in (-230, -170, -110, -55, 70, 130):
        light_tower(M, x, 66)
    for x0 in (-300, -150, 0, 150):                                                       # sheds
        box(M["shed"], (120, 40, 13), (x0 + 40, 190, ZQ + 6.5), bevel=0.2)
        box(M["roof"], (122, 42, 1.2), (x0 + 40, 190, ZQ + 13.4), bevel=0.2)
    return me, cols


def background(M):
    rng = random.Random(8)
    box(M["land"], (14000, 7000, 0.6), (0, QY + 260 + 3500, ZQ - 0.3), bevel=0)
    for k in range(170):                                                                  # town
        w, d, h = rng.uniform(15, 45), rng.uniform(15, 40), rng.uniform(8, 55)
        box(M["city"], (w, d, h), (rng.uniform(-1600, 1600), rng.uniform(420, 900), ZQ + h / 2), bevel=0)
    for k, (x, y, sx, sz) in enumerate(((-1800, 2200, 900, 260), (-600, 2600, 1100, 380), (700, 2300, 900, 300),
                                        (1900, 2000, 800, 220), (2800, 1200, 700, 180), (-2900, 1300, 800, 200))):
        ball(M["hill"], 1.0, (x, y, -sz * 0.25), scale=(sx, sx * 0.6, sz), seg=48)


def crane(M, x, ty, hz):
    """Ship-to-shore gantry crane; its trolley at y = ty with the spreader at height hz. Returns the moving parts."""
    c = M["crane"]
    y1, y2 = QY + 3.0, QY + 31.0
    for dx in (-9, 9):
        for y in (y1, y2):
            box(c, (1.8, 1.8, 44), (x + dx, y, ZQ + 23), bevel=0.05)
            for zz in (2.6, 6.6):
                box(M["red"], (1.86, 1.86, 2.0), (x + dx, y, ZQ + zz), bevel=0.05)
            box(M["frame"], (5.0, 2.4, 1.4), (x + dx, y, ZQ + 0.7), bevel=0.1)
        box(c, (1.4, y2 - y1, 1.6), (x + dx, (y1 + y2) / 2, ZQ + 14), bevel=0.05)
    for y in (y1, y2):
        box(c, (20, 2.0, 2.6), (x, y, ZQ + 45), bevel=0.05)
    for dx in (-4.5, 4.5):
        box(c, (1.6, 126, 2.8), (x + dx, 15, ZQ + 47.6), bevel=0.05)
    for y in range(-44, 76, 10):
        box(c, (9.0, 0.5, 0.5), (x, y, ZQ + 46.6), bevel=0)
    ap = [(x + s * 3.5, 33, ZQ + 75) for s in (-1, 1)]
    for s, a in zip((-1, 1), ap):
        rod(c, (x + s * 9, y1, ZQ + 46), a, 0.55); rod(c, (x + s * 9, y2, ZQ + 46), a, 0.55)
        rod(c, a, (x + s * 4.5, -47, ZQ + 49), 0.22); rod(c, a, (x + s * 4.5, -12, ZQ + 49), 0.22)
        rod(c, a, (x + s * 4.5, 76, ZQ + 49), 0.22)
    rod(c, ap[0], ap[1], 0.5)
    box(M["super"], (13, 16, 7), (x, 64, ZQ + 52.5), bevel=0.1)
    box(M["funnel"], (13.1, 16.1, 1.0), (x, 64, ZQ + 55.5), bevel=0.05)
    tr = box(c, (7, 6, 2.6), (x, ty, ZQ + 45.2), bevel=0.05)
    cab = box(M["super"], (3.0, 3.4, 2.8), (x - 4.6, ty, ZQ + 43.4), bevel=0.08)
    win = box(M["window"], (3.06, 2.6, 1.4), (x - 4.6, ty - 0.45, ZQ + 43.6), bevel=0.02)
    sp = box(M["yellow"], (12.4, 2.5, 0.8), (x, ty, hz), bevel=0.05)
    cables = [Rope(M["rail"], 0.06) for _ in range(4)]
    parts = dict(x=x, trolley=[(tr, 0.0), (cab, 0.0), (win, -0.45)], spreader=sp, cables=cables)
    place_spreader(parts, ty, hz)
    return parts


def place_spreader(c, ty, hz):
    x = c["x"]
    for o, oy in c["trolley"]:
        o.location.y = ty + oy
    c["spreader"].location = (x, ty, hz)
    for k, (sx, sy) in enumerate(((-2.5, -1), (2.5, -1), (-2.5, 1), (2.5, 1))):
        c["cables"][k].set((x + sx, ty + sy * 0.8, ZQ + 44.0), (x + sx * 1.6, ty + sy * 0.8, hz + 0.4))


# ------------------------------------------------------------------ hulls and the ship

class Shape:
    def __init__(self, L, B, D, bow=0.24, stern=0.14, rise=0.6, rake=0.06, r=2.4):
        self.L, self.B, self.D, self.bow, self.stern, self.rise, self.rake, self.r = L, B, D, bow, stern, rise, rake, r

    def width(self, x, z):
        L, B, D = self.L, self.B, self.D
        hz = min(1.0, max(0.0, z / D))
        w = B / 2
        xb = L / 2 - self.bow * L
        xt = L / 2 - self.rake * L * (1 - hz) ** 1.4
        if x > xb:
            u = min(1.0, (x - xb) / max(1e-3, xt - xb))
            w *= max(0.0, 1 - u ** (1.6 + 1.4 * hz)) ** 0.55
        xs = -L / 2 + self.stern * L
        if x < xs:
            u = (xs - x) / (self.stern * L)
            w *= 1 - (0.10 + 0.55 * (1 - hz) ** 2) * u * u
        return w

    def keel(self, x):
        L, D = self.L, self.D
        xs = -L / 2 + self.stern * L
        if x < xs:
            return self.rise * D * ((xs - x) / (self.stern * L)) ** 2
        xr = L / 2 - self.rake * L
        if x > xr:
            return D * (1 - min(1.0, (L / 2 - x) / (self.rake * L)) ** (1 / 1.4))
        return 0.0

    def side(self, x, z):
        """Half-width with the rounded bilge."""
        zb = self.keel(x); w = self.width(x, z); h = z - zb; rr = min(self.r, w)
        if h < rr:
            w = w - rr + math.sqrt(max(0.0, rr * rr - (rr - h) ** 2))
        return max(0.0, w)


def hull_mesh(name, S, m_side, m_deck, N=130, K=14):
    verts, faces, flat = [], [], []
    P = 2 * K + 1
    for i in range(N):
        x = -S.L / 2 + S.L * i / (N - 1)
        zb = S.keel(x)
        col = []
        for k in range(K):
            z = zb + (S.D - zb) * (1 - k / (K - 1)) ** 1.7
            col.append((S.side(x, z), z))
        for w, z in col: verts.append((x, w, z))
        verts.append((x, 0.0, zb))
        for w, z in reversed(col): verts.append((x, -w, z))
    for i in range(N - 1):
        a, c = i * P, (i + 1) * P
        for j in range(P - 1):
            faces.append((a + j, c + j, c + j + 1, a + j + 1))
        flat.append(len(faces)); faces.append((a, a + P - 1, c + P - 1, c))
    flat.append(len(faces)); faces.append(tuple(range(P - 1, -1, -1)))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(m_side); me.materials.append(m_deck)
    for p in me.polygons: p.use_smooth = True
    for k in flat[:-1]: me.polygons[k].use_smooth = False; me.polygons[k].material_index = 1
    me.polygons[flat[-1]].use_smooth = False
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))


SHIP = Shape(L, B, D)
BAYS = [-66.0, -53.0, -40.0, -27.0, -14.0, -1.0, 12.0, 25.0, 38.0, 51.0]
ROWS = [-13.42 + r * 2.44 for r in range(12)]
LOAD_BAY, LOAD_ROWS, LOAD_TIER = 12.0, range(6), 3        # scene 10 loads these six slots


def tiers_at(bi, r):
    n = 3 + int(round(1.2 * math.sin(bi * 1.3 + r * 0.7) + 0.8 * math.sin(bi * 0.4 - r * 1.9)))
    if bi == 0: n = min(n, 3)
    return max(2, min(5, n))


class Ship:
    def __init__(self, M, ctr, cols, loaded=True):
        before = {o.name for o in bpy.data.objects}
        self.root = link(bpy.data.objects.new("ship", None))
        hull_mesh("hull", SHIP, M["hull"], M["deck"])
        bulb = ball(M["hull"], 1.0, (L / 2 - 9.5, 0, 4.0), scale=(9.5, 3.4, 3.6))
        # rudder and propeller under the stern
        box(M["hull"], (5.5, 0.9, 7.5), (-L / 2 + 3.0, 0, 6.2), bevel=0.2)
        cone(M["brass"], 1.0, 0.4, 1.6, (-L / 2 + 7.2, 0, 4.2), rot=(0, math.pi / 2, 0), v=24)
        for k in range(5):
            a = TAU * k / 5
            box(M["brass"], (0.3, 1.2, 3.0), (-L / 2 + 7.2, 1.6 * math.sin(a), 4.2 + 1.6 * math.cos(a)), rot=(a, 0.3, 0), bevel=0.1)
        # load-line mark amidships, port side (-y): disc and bar at the summer load line, deck line above
        yw = -B / 2 - 0.03
        ring(M["paintw"], 1.3, 0.1, (0.0, yw, T), rot=(math.pi / 2, 0, 0))
        box(M["paintw"], (4.4, 0.05, 0.2), (0.0, yw, T), bevel=0)
        box(M["paintw"], (5.0, 0.05, 0.22), (0.0, yw, D - 0.5), bevel=0)
        box(M["paintw"], (0.2, 0.05, 3.4), (4.2, yw, T + 0.3), bevel=0)
        for dz, n in ((0.0, "S"), (0.5, "T"), (-0.5, "W"), (1.2, "F")):
            box(M["paintw"], (1.4, 0.05, 0.16), (5.0, yw, T + dz), bevel=0)
            label(n, (6.2, yw - 0.01, T + dz + 0.2), 0.5, M["paintw"])
        # hatch covers and containers
        for bi, bx in enumerate(BAYS):
            box(M["hatch"], (12.8, 29.6, 0.8), (bx, 0, D + 0.4), bevel=0.05)
            for r, y in enumerate(ROWS):
                n = tiers_at(bi, r)
                if bx == LOAD_BAY and r in LOAD_ROWS: n = LOAD_TIER
                for k in range(n):
                    inst(ctr, (bx, y, D + 0.8 + k * 2.61), cols[(bi * 7 + r * 3 + k * 5) % len(cols)])
        self.load = []
        for r in LOAD_ROWS:
            o = inst(ctr, (LOAD_BAY, ROWS[r], D + 0.8 + LOAD_TIER * 2.61), cols[(r * 4 + 1) % len(cols)])
            o.hide_render = not loaded; self.load.append(o)
        box(M["super"], (0.6, 27, 3.2), (60.5, 0, D + 1.6), bevel=0.05)                     # breakwater
        for x in (70.0, 78.0, -96.0):                                                        # mooring winches
            for s in (-1, 1):
                cyl(M["frame"], 0.9, 2.2, (x, s * 5.5 if x > 0 else s * 6.5, D + 1.0), rot=(math.pi / 2, 0, 0), v=24)
        tube(M["crane"], (88, 0, D), (88, 0, D + 11), 0.25)
        # accommodation block with windows, bridge and wings
        X0, X1 = -88.0, -74.0
        for i in range(7):
            z0 = D + i * 2.9; wy = 13.0 if i < 6 else 16.6
            box(M["super"], (X1 - X0, 2 * wy, 2.9), ((X0 + X1) / 2, 0, z0 + 1.45), bevel=0.06)
            box(M["frame"], (X1 - X0 + 0.15, 2 * wy + 0.15, 0.12), ((X0 + X1) / 2, 0, z0 + 0.06), bevel=0)
            if i < 6:
                for k in range(-5, 6):
                    box(M["window"], (0.12, 1.3, 1.05), (X1 + 0.03, k * 2.3, z0 + 1.6), bevel=0.02)
                for k in range(6):
                    box(M["window"], (1.3, 0.12, 1.05), (X0 + 1.5 + k * 2.3, -wy - 0.03, z0 + 1.6), bevel=0.02)
            else:
                box(M["window"], (0.12, 2 * wy - 1.0, 1.4), (X1 + 0.03, 0, z0 + 1.7), bevel=0.02)
                box(M["window"], (X1 - X0 - 1.0, 0.12, 1.4), ((X0 + X1) / 2, -wy - 0.03, z0 + 1.7), bevel=0.02)
        zt = D + 7 * 2.9
        box(M["super"], (X1 - X0 + 1.2, 2 * 16.6 + 0.6, 0.35), ((X0 + X1) / 2, 0, zt + 0.17), bevel=0.05)
        tube(M["crane"], (-80, 0, zt + 0.3), (-80, 0, zt + 9.0), 0.22)
        box(M["crane"], (0.3, 8.0, 0.25), (-80, 0, zt + 6.0), bevel=0)
        self.radar = box(M["ink"], (0.35, 5.0, 0.3), (-80, 0, zt + 4.0), bevel=0.05)
        box(M["super"], (6.0, 14.0, 7.0), (-92.0, 0, D + 3.5), bevel=0.1)                    # engine casing
        box(M["funnel"], (6.0, 8.0, 27.0), (-93.0, 0, D + 13.5), bevel=0.15)
        box(M["super"], (6.08, 8.08, 2.4), (-93.0, 0, D + 20.0), bevel=0.1)
        box(M["soot"], (6.12, 8.12, 1.4), (-93.0, 0, D + 26.4), bevel=0.1)
        box(M["frame"], (3.0, 2.0, 6.0), (-98.0, 0, D + 1.5), rot=(0, -0.45, 0), bevel=0.1)
        ball(M["lifeboat"], 1.0, (-97.5, 0, D + 4.4), scale=(4.2, 1.7, 1.6)).rotation_euler = (0, -0.45, 0)
        # deck rail on the port side
        for x in range(-72, 66, 3):
            tube(M["super"], (x, -B / 2 + 0.25, D), (x, -B / 2 + 0.25, D + 1.1), 0.035, v=8)
        tube(M["super"], (-72, -B / 2 + 0.25, D + 1.1), (65, -B / 2 + 0.25, D + 1.1), 0.05, v=8)
        # anchor in its pocket
        ya = -SHIP.side(86, D - 3.5) - 0.25
        box(M["soot"], (2.4, 0.5, 2.0), (86, ya + 0.1, D - 3.5), bevel=0.1)
        box(M["frame"], (0.5, 0.4, 2.6), (86, ya - 0.1, D - 3.9), bevel=0.05)
        box(M["frame"], (2.4, 0.5, 0.5), (86, ya - 0.1, D - 5.2), bevel=0.1)
        adopt(before, self.root)
        self.base = -T
        self.at()

    def at(self, dz=0.0, roll=0.0, pitch=0.0):
        self.root.location = (0, 0, self.base + dz)
        self.root.rotation_euler = (roll, pitch, 0)


def tug(M):
    S = Shape(30, 11, 5.0, bow=0.42, stern=0.18, rise=0.25, rake=0.08, r=1.4)
    before = {o.name for o in bpy.data.objects}
    root = link(bpy.data.objects.new("tug", None))
    hull_mesh("tughull", S, M["tughull"], M["deck"], N=60, K=10)
    box(M["super"], (8.0, 6.6, 2.8), (2.0, 0, 5.0 + 1.4), bevel=0.15)
    box(M["super"], (5.0, 7.6, 2.4), (3.5, 0, 5.0 + 4.0), bevel=0.12)
    box(M["window"], (0.1, 7.0, 1.0), (6.04, 0, 5.0 + 4.2), bevel=0.02)
    box(M["window"], (4.2, 0.1, 1.0), (3.5, -3.84, 5.0 + 4.2), bevel=0.02)
    tube(M["frame"], (3.5, 0, 10.2), (3.5, 0, 14.0), 0.12)
    for s in (-1, 1):
        cyl(M["funnel"], 0.45, 3.0, (-1.5, s * 1.8, 5.0 + 3.6), v=20)
    for x in range(-10, 11, 3):
        for s in (-1, 1):
            ring(M["rubber"], 0.45, 0.2, (x, s * (S.side(x, 4.0) + 0.25), 4.0), rot=(math.pi / 2, 0, 0))
    cyl(M["rubber"], 0.9, 3.0, (14.8, 0, 3.8), v=24)
    adopt(before, root)
    root.location = (128, -42, -3.2); root.rotation_euler = (0, 0, math.radians(160))
    return root


def mooring(M):
    for a, b in (((-96, 8.0, D), (-120, QY + 1.1, ZQ + 0.6)), ((-90, 12.0, D), (-60, QY + 1.1, ZQ + 0.6)),
                 ((78, 6.0, D), (120, QY + 1.1, ZQ + 0.6)), ((70, 9.0, D), (40, QY + 1.1, ZQ + 0.6))):
        a = Vector(a) + Vector((0, 0, -T)); b = Vector(b)
        mid = (a + b) / 2 + Vector((0, 0, -1.2))
        tube(M["rope"], a, mid, 0.09, v=8); tube(M["rope"], mid, b, 0.09, v=8)


def port(M, cut=False, loaded=True):
    if not cut: sea_plane(M)
    quay(M)
    ctr, cols = yard(M)
    background(M)
    S = Ship(M, ctr, cols, loaded)
    if not cut: mooring(M)
    cranes = [crane(M, -34, -6, ZQ + 30), crane(M, 12, -12, ZQ + 34)]
    tug(M)
    return S, cranes, ctr, cols


# ------------------------------------------------------------------ the work area on the quay

def tank(M, level=LEVEL0):
    box(M["slab"], (14, 11, 0.12), (TX + 1.0, TY - 1.5, ZQ + 0.06), bevel=0.02)
    for dy in (-0.62, 0.62):
        box(M["frame"], (3.3, 0.18, 0.24), (TX, TY + dy, ZP + 0.12), bevel=0.01)
    for dx in (-1.45, -0.5, 0.5, 1.45):
        box(M["frame"], (0.16, 1.7, 0.1), (TX + dx, TY, ZP + 0.19), bevel=0.01)
    g = M["glass"]; hx, hy = TLX / 2, TWY / 2
    box(M["tankfloor"], (TLX + 0.04, TWY + 0.04, 0.02), (TX, TY, TF - 0.01), bevel=0.002)
    for s in (-1, 1):
        box(g, (TLX + 0.04, 0.02, TH), (TX, TY + s * (hy + 0.01), TF + TH / 2), bevel=0.002)
        box(g, (0.02, TWY, TH), (TX + s * (hx + 0.01), TY, TF + TH / 2), bevel=0.002)
    f = M["frame"]
    for s in (-1, 1):
        for z in (TF - 0.02, TF + TH):
            box(f, (TLX + 0.1, 0.05, 0.05), (TX, TY + s * (hy + 0.025), z), bevel=0.005)
            box(f, (0.05, TWY + 0.1, 0.05), (TX + s * (hx + 0.025), TY, z), bevel=0.005)
        for s2 in (-1, 1):
            box(f, (0.05, 0.05, TH + 0.05), (TX + s * (hx + 0.025), TY + s2 * (hy + 0.025), TF + TH / 2), bevel=0.005)
    # level gauge on the front glass (cm from the tank floor), red mark at the starting level
    gx, gy = TX + 1.2, TY - hy - 0.024
    box(M["gauge"], (0.11, 0.004, TH - 0.05), (gx, gy, TF + TH / 2), bevel=0)
    for k in range(0, 36):
        z = k * 0.05
        if z > TH - 0.05: break
        box(M["ink"], (0.05 if k % 2 == 0 else 0.028, 0.003, 0.004), (gx - 0.028 + (0 if k % 2 == 0 else -0.011), gy - 0.003, TF + z), bevel=0)
        if k % 2 == 0 and k >= 14:
            label(str(int(z * 100)), (gx + 0.03, gy - 0.004, TF + z), 0.03, M["ink"])
    box(M["led"], (0.14, 0.004, 0.006), (gx, gy - 0.005, TF + LEVEL0), bevel=0)
    # the water
    me = unit_box("tankwater", (TLX - 0.006, TWY - 0.006, 1.0), M["tankwater"])
    w = inst(me, (TX, TY, TF - SINK)); w.scale = (1, 1, level + SINK)
    # yellow hoist over the tank
    y = M["yellow"]
    for s in (-1, 1):
        for s2 in (-1, 1):
            rod(y, (TX + s * 2.25, TY + s2 * 1.25, ZP), (TX + s * 2.25, TY, BEAM_Z), 0.07)
            cyl(M["rubber"], 0.09, 0.07, (TX + s * 2.25, TY + s2 * 1.25, ZP + 0.09), rot=(0, math.pi / 2, 0), v=16)
        box(y, (0.12, 2.5, 0.1), (TX + s * 2.25, TY, ZP + 0.5), bevel=0.01)
    box(y, (4.8, 0.22, 0.32), (TX, TY, BEAM_Z + 0.16), bevel=0.02)
    box(y, (0.32, 0.3, 0.42), (TX, TY, BEAM_Z - 0.25), bevel=0.03)                       # chain hoist block
    for x in (-3, 0, 3):                                                                   # traffic cones
        cone(M["cone"], 0.16, 0.03, 0.7, (TX + x - 1.0, TY - 4.0, ZP + 0.35))
        box(M["ink"], (0.4, 0.4, 0.03), (TX + x - 1.0, TY - 4.0, ZP + 0.015), bevel=0.01)
    return w


class Hang:
    """The crane scale on the hoist chain: hang.at(z) puts the scale's centre at z; the hook is 0.3 m below."""
    def __init__(self, M):
        before = {o.name for o in bpy.data.objects}
        self.root = link(bpy.data.objects.new("hang", None))
        box(M["yellow"], (0.22, 0.13, 0.30), (0, 0, 0), bevel=0.02)
        box(M["lcd"], (0.17, 0.01, 0.08), (0, -0.068, 0.04), bevel=0.003)
        self.txt = label("1000 kg", (0, -0.075, 0.04), 0.036, M["led"])
        ring(M["steel"], 0.045, 0.012, (0, 0, 0.19), rot=(math.pi / 2, 0, 0))
        ring(M["steel"], 0.05, 0.014, (0, 0, -0.22), rot=(math.pi / 2, 0, 0))
        tube(M["steel"], (0, 0, -0.15), (0, 0, -0.18), 0.014)
        adopt(before, self.root)
        self.chain = Rope(M["frame"], 0.012)
        self.at(BEAM_Z - 1.0)

    def at(self, z):
        self.root.location = (TX, TY, z)
        self.chain.set((TX, TY, BEAM_Z - 0.46), (TX, TY, z + 0.2))

    def hook(self):
        return Vector((TX, TY, self.root.location.z - 0.27))

    def read(self, kg):
        self.txt.data.body = f"{max(0, round(kg))} kg"


def iron_ball(M):
    before = {o.name for o in bpy.data.objects}
    root = link(bpy.data.objects.new("ironball", None))
    ball(M["iron"], RB, (0, 0, 0), seg=48)
    ring(M["iron"], 0.05, 0.016, (0, 0, RB + 0.04), rot=(math.pi / 2, 0, 0))
    label("1 T", (0, -RB - 0.004, 0.05), 0.11, M["paintw"])
    adopt(before, root)
    return root


def cap_volume(h, r):
    h = min(max(h, 0.0), 2 * r)
    return math.pi * h * h * (3 * r - h) / 3


def ball_in_tank(c):
    """Water level (from the tank floor) and the share of the ball under water, for a ball centred c above the floor."""
    lev = LEVEL0
    for _ in range(4):
        f = cap_volume(lev - (c - RB), RB) / (4 / 3 * math.pi * RB ** 3)
        lev = LEVEL0 + VB * f / AREA
    return lev, f


class IronBox:
    """The same tonne of iron as an open box of 16 mm plate, 2 m x 1 m x 1 m; origin at its bottom centre."""
    def __init__(self, M):
        before = {o.name for o in bpy.data.objects}
        self.root = link(bpy.data.objects.new("ironbox", None))
        p = M["primer"]; hx, hy = BXL / 2, BXW / 2
        box(p, (BXL, BXW, PL), (0, 0, PL / 2), bevel=0.003)
        for s in (-1, 1):
            box(p, (BXL, PL, BXH), (0, s * (hy - PL / 2), BXH / 2), bevel=0.003)
            box(p, (PL, BXW - 2 * PL, BXH), (s * (hx - PL / 2), 0, BXH / 2), bevel=0.003)
        for s in (-1, 1):
            for s2 in (-1, 1):
                tube(M["frame"], (s * hx, s2 * hy, 0.01), (s * hx, s2 * hy, BXH), 0.009, v=8)    # weld seams
                box(M["frame"], (0.06, 0.02, 0.08), (s * (hx - 0.08), s2 * (hy + 0.01), BXH - 0.03), bevel=0.005)
        label("1 T", (0.55, -hy - 0.004, 0.62), 0.16, M["paintw"])
        label("LOHA", (-0.45, -hy - 0.004, 0.62), 0.13, M["paintw"])
        self.hole = cyl(M["ink"], 0.035, 0.004, (0.0, 0.0, PL + 0.002), v=24, bevel=0)
        adopt(before, self.root)
        self.slings = [Rope(M["frame"], 0.008) for _ in range(4)]

    def at(self, zb, hook=None, tilt=0.0):
        self.root.location = (TX, TY, TF + zb); self.root.rotation_euler = (tilt, 0, 0)
        for k, (s, s2) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            o = self.slings[k].o
            o.hide_render = hook is None
            if hook is not None:
                self.slings[k].set((TX + s * (BXL / 2 - 0.08), TY + s2 * (BXW / 2 + 0.01), TF + zb + BXH - 0.01), hook)


def work_area(M, level=LEVEL0):
    w = tank(M, level)
    lamp("AREA", (TX - 1.5, TY - 6.0, ZQ + 4.5), 260, (1.0, 0.86, 0.70), 4.0, look=(TX, TY, TF + 0.8))
    return w


def ripple(M, key, center, k, t, speed=4.0):
    nt = M[key].node_tree
    nt.nodes["Mapping"].inputs["Location"].default_value = (-center[0], -center[1], -center[2])
    nt.nodes["Wave"].inputs["Phase Offset"].default_value = -TAU * speed * t
    nt.nodes["Ripple"].inputs["Strength"].default_value = 0.02 + 0.18 * k


# ------------------------------------------------------------------ the scenes

def s0():                       # hook: melt this ship's iron into a ball and it would sink
    M = mats(); S, cranes, _, _ = port(M)
    BXY = (5.0, -50.0)
    blob = ball(M["molten"], 7.7, (BXY[0], BXY[1], 14), seg=64)
    heat = M["molten"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    foam = ring(M["foam"], 1.0, 0.13, (BXY[0], BXY[1], 0.05))
    rng = random.Random(3)
    drops = [(ball(M["foam"], rng.uniform(0.3, 0.9), (0, 0, -50), seg=12),
              rng.uniform(0, TAU), rng.uniform(4, 13), rng.uniform(10, 24)) for _ in range(46)]

    def up(t):
        wave(M, t)
        S.at(0.06 * math.sin(TAU * t * 0.9), 0.002 * math.sin(TAU * t * 0.7))
        show(blob, smooth(0.12, 0.3, t))
        fall = smooth(0.42, 0.72, t)
        blob.location.z = 14 - 46 * fall ** 1.6
        heat.default_value = 7.0 * (1 - smooth(0.3, 0.8, t))
        hit = (t - 0.6) / 0.4
        foam.hide_render = hit <= 0
        if hit > 0:
            foam.scale = (6 + 18 * hit, 6 + 18 * hit, 0.08 * (1 - hit) + 0.01)
        for o, a, sp, vz in drops:
            o.hide_render = not (0 < hit < 0.8)
            if 0 < hit < 0.8:
                u = hit * 1.4
                o.location = (BXY[0] + math.cos(a) * (8 + sp * u), BXY[1] + math.sin(a) * (8 + sp * u), vz * u - 14 * u * u)
        k = smooth(0, 1, t)
        cam(lerp((95, -120, 32), (86, -109, 28), k), lerp((-10, -14, 9), (-12, -16, 8), k), 28)
    return up


def balance(M):
    """Beam balance on a crate: one iron cube on the left pan, the same-size water cubes join the right pan."""
    cx, cy, zt = TX - 3.5, TY - 2.3, ZP + 0.78
    box(M["wood"], (1.5, 0.8, 0.78), (cx, cy, ZP + 0.39), bevel=0.02)
    for s in (-1, 1):
        box(M["wood"], (1.52, 0.04, 0.1), (cx, cy + s * 0.4, ZP + 0.2), bevel=0.005)
    box(M["steel"], (0.3, 0.2, 0.03), (cx, cy, zt + 0.015), bevel=0.005)
    cyl(M["brass"], 0.025, 0.72, (cx, cy, zt + 0.36), v=16, bevel=0)
    beam = link(bpy.data.objects.new("beam", None)); beam.location = (cx, cy, zt + 0.74)
    pans = []
    before = {o.name for o in bpy.data.objects}
    box(M["brass"], (1.1, 0.03, 0.04), (0, 0, 0), bevel=0.005)
    cone(M["brass"], 0.02, 0.0, 0.12, (0, -0.02, 0.07), v=12)
    adopt(before, beam)
    beam.location = (cx, cy, zt + 0.74)
    for s in (-1, 1):
        before = {o.name for o in bpy.data.objects}
        root = link(bpy.data.objects.new("pan", None))
        cyl(M["brass"], 0.2, 0.012, (0, 0, -0.45), v=48, bevel=0.004)
        for k in range(3):
            a = TAU * k / 3 + 0.5
            tube(M["frame"], (0, 0, 0), (0.17 * math.cos(a), 0.17 * math.sin(a), -0.445), 0.003, v=6)
        adopt(before, root)
        pans.append(root)
    me_i = unit_box("ironcube", (0.12, 0.12, 0.12), M["iron"])
    iron = inst(me_i, (0, 0, -0.444)); iron.parent = pans[0]
    me_g = unit_box("glasscube", (0.118, 0.118, 0.118), M["glass"])
    me_w = unit_box("watercube", (0.112, 0.112, 0.108), M["tankwater"])
    cubes = []
    for k in range(8):
        dx, dy, dz = (k % 2) * 0.122 - 0.061, ((k // 2) % 2) * 0.122 - 0.061, (k // 4) * 0.122
        g = inst(me_g, (dx, dy, -0.444 + dz)); w = inst(me_w, (dx, dy, -0.441 + dz))
        g.parent = pans[1]; w.parent = pans[1]; cubes.append((g, w))
    l1 = label("LOHA", (cx - 0.55, cy - 0.42, zt - 0.2), 0.06, M["txto"])
    l2 = label("PAANI", (cx + 0.55, cy - 0.42, zt - 0.2), 0.06, M["txtb"])
    cnt = label("x0", (cx + 0.55, cy - 0.2, zt + 0.32), 0.08, M["txtb"])
    return beam, pans, cubes, cnt, (cx, cy, zt)


def s1():                       # the same amount of iron is about eight times as heavy as water
    M = mats(); port(M); work_area(M)
    beam, pans, cubes, cnt, (cx, cy, zt) = balance(M)

    def up(t):
        n = 0
        for k, (g, w) in enumerate(cubes):
            a = 0.1 + k * 0.075
            s = smooth(a, a + 0.05, t); n += s > 0.5
            g.hide_render = w.hide_render = s < 0.02
            g.scale = w.scale = (max(s, 0.01),) * 3
        cnt.data.body = f"x{n}"; cnt.hide_render = n == 0
        ang = math.radians(16) * (1 - n / 8) + math.radians(1.2) * math.sin(TAU * t * 1.4) * (n == 8) * (1 - smooth(0.8, 1, t))
        beam.rotation_euler = (0, -ang, 0)
        for s, p in zip((-1, 1), pans):
            p.location = (cx + s * 0.55 * math.cos(ang), cy, zt + 0.74 + s * 0.55 * math.sin(ang))
        k = smooth(0, 1, t)
        cam(lerp((cx - 0.35, cy - 3.0, zt + 0.8), (cx - 0.1, cy - 2.8, zt + 0.72), k), lerp((cx, cy, zt + 0.36), (cx + 0.04, cy, zt + 0.34), k), 40, 4.0)
    return up


def nail(M):
    before = {o.name for o in bpy.data.objects}
    root = link(bpy.data.objects.new("nail", None))
    cyl(M["iron"], 0.0045, 0.2, (0, 0, 0), v=12, bevel=0)
    cyl(M["iron"], 0.013, 0.004, (0, 0, 0.1), v=20, bevel=0.001)
    cone(M["iron"], 0.0045, 0.0, 0.016, (0, 0, -0.108), rot=(math.pi, 0, 0), v=12)
    adopt(before, root)
    return root


def s2():                       # so even a small iron nail sinks at once
    M = mats(); port(M); work_area(M)
    n = nail(M)
    rng = random.Random(5)
    bub = [(ball(M["glass"], rng.uniform(0.002, 0.006), (0, 0, -9), seg=10), rng.random(), rng.uniform(-0.02, 0.02)) for _ in range(24)]
    nx, ny = TX + 0.15, TY - 0.35
    zs, zw, zf = TF + LEVEL0 + 0.34, TF + LEVEL0 + 0.02, TF + 0.112

    def zc(t):
        if t < 0.05: return zs
        if t < 0.2: return zs - (zs - zw) * ((t - 0.05) / 0.15) ** 2
        return zw - (zw - zf) * (1 - (1 - smooth(0.2, 0.5, t)) ** 1.5)

    def up(t):
        tip = smooth(0.5, 0.62, t)
        n.location = (nx, ny, zc(t) - (zf - TF - 0.013) * tip)
        n.rotation_euler = (0.25 + 1.32 * tip, 0.1, 0.3)
        ripple(M, "tankwater", (nx, ny, 0), (1 - smooth(0.2, 0.9, t)) * (t > 0.19), t)
        for o, a, dx in bub:
            t0 = 0.2 + 0.25 * a; u = (t - t0) / 0.5
            o.hide_render = not (0 < u < 1)
            if 0 < u < 1:
                o.location = (nx + dx, ny + dx * 0.5, min(zc(t0) + 0.5 * u, TF + LEVEL0 - 0.01))
        k = smooth(0, 1, t)
        look = lerp((nx, ny, TF + LEVEL0 - 0.12), (nx, ny, TF + 0.3), smooth(0.15, 0.6, t))
        cam(lerp((nx - 0.25, TY - 2.0, TF + LEVEL0 + 0.05), (nx - 0.1, TY - 1.85, TF + 0.55), k), look, 50, 4.0)
    return up


def s3():                       # yet a 50,000 tonne ship floats easily
    M = mats(); S, cranes, _, _ = port(M)

    def up(t):
        wave(M, t)
        S.at(0.08 * math.sin(TAU * t * 0.8), 0.003 * math.sin(TAU * t * 0.6 + 1), 0.0006 * math.sin(TAU * t * 0.5))
        k = smooth(0, 1, t)
        cam(lerp((122, -80, 2.4), (108, -95, 3.0), k), lerp((22, -6, 12), (14, -4, 12.5), k), 30)
    return up


def ball_scene(M, level=LEVEL0):
    work_area(M, level)
    return Hang(M), iron_ball(M), Rope(M["frame"], 0.01)


def s4():                       # whatever goes into water pushes water aside
    M = mats(); port(M)
    hang, b, sl = ball_scene(M)
    w = bpy.data.objects["tankwater"]
    arrows = [Arrow(M["up"], (0, 0, 0), (math.cos(a), math.sin(a), 0), 0.22, 0.012) for a in (0.0, math.pi, math.pi / 2, -math.pi / 2)]

    def up(t):
        c = 1.62 - (1.62 - 0.44) * smooth(0.08, 0.8, t)
        lev, f = ball_in_tank(c)
        w.scale = (1, 1, lev + SINK)
        b.location = (TX, TY, TF + c)
        hang.at(TF + c + RB + 0.06 + 0.12 + 0.27)
        sl.set(hang.hook(), (TX, TY, TF + c + RB + 0.06))
        hang.read(1000 - 127 * f)
        ripple(M, "tankwater", (TX, TY, 0), bump(f * 1.1), t)
        for k, a in enumerate(arrows):
            d = a.u
            a.move((TX + d.x * (RB + 0.3), TY + d.y * (RB + 0.3), TF + lev + 0.03))
            a.grow(bump(f) * (0.5 + 0.5 * f) if f < 0.98 else 0.0)
        q = smooth(0, 1, t)
        cam(lerp((TX - 1.55, TY - 3.75, TF + 2.1), (TX - 1.2, TY - 3.5, TF + 1.8), q), lerp((TX, TY, TF + 1.3), (TX, TY, TF + 0.95), q), 34, 5.6)
    return up


def s5():                       # and the water pushes it up with the weight of the water it pushed aside
    M = mats(); port(M)
    hang, b, sl = ball_scene(M)
    w = bpy.data.objects["tankwater"]
    c = 0.44
    lev, f = ball_in_tank(c)
    w.scale = (1, 1, lev + SINK)
    b.location = (TX, TY, TF + c)
    hang.at(TF + c + RB + 0.06 + 0.12 + 0.27); sl.set(hang.hook(), (TX, TY, TF + c + RB + 0.06)); hang.read(1000 - 127 * f)
    arrows = [Arrow(M["up"], (TX + dx, TY - 0.05, TF + c - RB * (1 - (dx / RB) ** 2) ** 0.5 - 0.01), (0, 0, 1), 0.3, 0.014)
              for dx in (-0.16, 0.0, 0.16)]
    gh = ball(M["ghost"], RB, (TX + 0.95, TY - 0.2, TF + c), seg=40)
    lab = label("127 KG", (TX + 0.95, TY - 0.86, TF + c + RB + 0.16), 0.09, M["txtb"])

    def up(t):
        for k, a in enumerate(arrows):
            a.grow(smooth(0.1 + 0.06 * k, 0.45 + 0.06 * k, t))
        show(gh, smooth(0.35, 0.55, t)); show(lab, smooth(0.5, 0.62, t))
        ripple(M, "tankwater", (TX, TY, 0), 0.0, t)
        q = smooth(0, 1, t)
        cam(lerp((TX + 0.65, TY - 3.0, TF + 0.62), (TX + 0.45, TY - 2.8, TF + 0.66), q), lerp((TX + 0.42, TY, TF + 0.62), (TX + 0.46, TY, TF + 0.64), q), 36, 5.0)
    return up


def s6():                       # surprise: a solid 1 tonne ball pushes aside only about 127 kg of water, and sinks
    M = mats(); port(M)
    hang, b, sl = ball_scene(M)
    w = bpy.data.objects["tankwater"]
    dn = Arrow(M["down"], (TX - 0.05, TY - 0.36, TF + 0.05), (0, 0, -1), 0.95, 0.022)
    upa = Arrow(M["up"], (TX + 0.05, TY - 0.36, TF + 0.66), (0, 0, 1), 0.13, 0.022)
    l1 = label("1000 KG", (TX - 0.55, TY - 0.85, TF + 0.62), 0.085, M["txto"])
    l2 = label("127 KG", (TX + 0.5, TY - 0.85, TF + 0.82), 0.085, M["txtb"])
    rng = random.Random(9)
    bub = [(ball(M["glass"], rng.uniform(0.004, 0.012), (0, 0, -9), seg=10), rng.random(), rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25)) for _ in range(30)]

    def up(t):
        drop = smooth(0.0, 0.1, t)
        c = 0.44 - (0.44 - RB) * drop + 0.012 * bump((t - 0.1) / 0.06)
        lev, f = ball_in_tank(c)
        w.scale = (1, 1, lev + SINK)
        b.location = (TX, TY, TF + c)
        hz = TF + 0.44 + RB + 0.06 + 0.12 + 0.27 + 0.9 * smooth(0.12, 0.6, t)
        hang.at(hz); hang.read(0 if t > 0.02 else 873)
        sl.set(hang.hook(), hang.hook() + Vector((0, 0, -0.12)))
        dn.grow(smooth(0.25, 0.5, t)); upa.grow(smooth(0.4, 0.55, t))
        show(l1, smooth(0.42, 0.55, t)); show(l2, smooth(0.52, 0.65, t))
        for o, a, dx, dy in bub:
            u = (t - 0.08 - 0.3 * a) / 0.45
            o.hide_render = not (0 < u < 1)
            if 0 < u < 1:
                o.location = (TX + dx, TY + dy, min(TF + 0.1 + (lev - 0.1) * u, TF + lev - 0.01))
        ripple(M, "tankwater", (TX, TY, 0), 0.3 * (1 - smooth(0.1, 0.8, t)), t)
        q = smooth(0, 1, t)
        cam(lerp((TX + 0.75, TY - 3.3, TF + 1.0), (TX + 0.55, TY - 3.1, TF + 0.85), q), lerp((TX, TY, TF + 0.58), (TX, TY, TF + 0.55), q), 33, 5.0)
    return up


def box_float_level(zb):
    """Water level and draft for the box hanging with its bottom zb above the floor (until it floats)."""
    d = max(0.0, (LEVEL0 - zb) / (1 - 2.0 / AREA))
    d = min(d, 0.5)
    return LEVEL0 + 2.0 * d / AREA, d


FLOAT_LEV = LEVEL0 + 1.0 / AREA            # 1.358 m: the box floats 0.5 m deep
FLOAT_ZB = FLOAT_LEV - 0.5                 # 0.858 m


def s7():                       # but make that same tonne a hollow box, and it floats
    M = mats(); port(M); work_area(M)
    hang = Hang(M); bx = IronBox(M)
    w = bpy.data.objects["tankwater"]

    def up(t):
        zb = 1.62 - (1.62 - FLOAT_ZB) * smooth(0.06, 0.62, t)
        lev, d = box_float_level(zb)
        if t > 0.62:
            zb = FLOAT_ZB + 0.012 * math.sin(TAU * (t - 0.62) * 2.2) * (1 - smooth(0.62, 1.0, t))
        w.scale = (1, 1, lev + SINK)
        hookz = TF + zb + BXH + 0.75 - 0.03 * smooth(0.62, 0.75, t)
        hang.at(hookz + 0.27); hang.read(1000 * (1 - d / 0.5))
        bx.at(zb, hang.hook())
        ripple(M, "tankwater", (TX, TY, 0), bump(min(1, d / 0.5)) * 0.8 + 0.2 * (1 - smooth(0.62, 1, t)) * (t > 0.62), t)
        q = smooth(0, 1, t)
        cam(lerp((TX - 1.6, TY - 4.5, TF + 2.75), (TX - 1.0, TY - 4.15, TF + 2.35), q), lerp((TX, TY, TF + 1.45), (TX, TY, TF + 1.3), q), 31, 6.0)
    return up


def s8():                       # with air inside it takes up a big space and pushes aside 1000 kg of water
    M = mats(); port(M); work_area(M, FLOAT_LEV)
    bx = IronBox(M); bx.at(FLOAT_ZB)
    gh = box(M["ghost"], (BXL + 0.03, BXW + 0.03, 0.5), (TX, TY, TF + FLOAT_ZB + 0.25 - 0.005), bevel=0.005)
    hawa = label("HAWA", (TX, TY, TF + FLOAT_ZB + BXH + 0.14), 0.2, M["txtw"], rot=(math.pi / 2 - 0.4, 0, 0))
    upa = [Arrow(M["up"], (TX + dx, TY - 0.2, TF + FLOAT_ZB - 0.02), (0, 0, 1), 0.42, 0.02) for dx in (-0.6, 0.0, 0.6)]
    lab = label("1000 KG PAANI", (TX, TY - 0.95, TF + FLOAT_ZB - 0.25), 0.1, M["txtb"])
    rise = Arrow(M["up"], (TX + 1.32, TY - 0.84, TF + FLOAT_LEV - 0.01), (0, 0, 1), FLOAT_LEV - LEVEL0 - 0.03, 0.01)
    w = bpy.data.objects["tankwater"]

    def up(t):
        bx.at(FLOAT_ZB + 0.006 * math.sin(TAU * t * 1.3))
        show(gh, smooth(0.08, 0.3, t)); show(hawa, smooth(0.2, 0.35, t))
        for k, a in enumerate(upa): a.grow(smooth(0.32 + 0.05 * k, 0.6 + 0.05 * k, t))
        show(lab, smooth(0.55, 0.68, t)); rise.grow(smooth(0.6, 0.8, t))
        ripple(M, "tankwater", (TX, TY, 0), 0.1, t, 1.0)
        q = smooth(0, 1, t)
        cam(lerp((TX + 2.3, TY - 3.25, TF + 2.45), (TX + 1.5, TY - 3.55, TF + 2.75), q), lerp((TX + 0.1, TY, TF + 1.05), (TX + 0.05, TY, TF + 1.1), q), 32, 6.0)
    return up


def s9():                       # a ship settles until the water it pushes aside weighs as much as the ship
    M = mats(); S, cranes, _, _ = port(M, cut=True)
    v = [(x, y, z) for x in (-700.0, 700.0) for y in (CUTY, QY) for z in (-18.0, 0.0)]
    fc = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    sea = mesh("seacut", v, fc, water_volume())
    sea.data.materials.append(M["sea"]); sea.data.polygons[5].material_index = 1
    box(M["sand"], (1400, QY - CUTY, 1.5), (0, (QY + CUTY) / 2, -18.75), bevel=0)
    box(M["soil"], (1400, 40, 200), (0, CUTY + 20, -119.5), bevel=0)
    gv = M["hull"].node_tree.nodes["ghost"].outputs[0]
    xs = (-60, -30, 0, 30, 60)
    ups = [Arrow(M["up"], (x, CUTY + 1.0, -T - 0.3), (0, 0, 1), 5.5, 0.75) for x in xs]
    dn = Arrow(M["down"], (2, 0, 22.5), (0, 0, -1), 14, 0.7)
    l1 = label("JAHAZ 50,000 T", (-4, -B / 2 - 0.35, T + 3.6), 2.2, M["txto"]); l1.parent = S.root
    l2 = label("HATA PAANI\n50,000 T", (0, CUTY - 0.3, -22.6), 2.4, M["txtb"])

    def up(t):
        s = smooth(0.08, 0.62, t)
        dz = 4.5 * (1 - s) + 0.35 * math.sin(TAU * (t - 0.62) * 1.4) * (1 - smooth(0.62, 1.0, t)) * (t > 0.62)
        S.at(dz)
        gv.default_value = 0.7 * smooth(0.02, 0.15, t)
        f = min(1.0, (T - dz) / T)
        for x, a in zip(xs, ups):
            a.move((x, CUTY + 1.0, -T + dz - 0.3)); a.grow(f * smooth(0.05, 0.2, t))
        dn.move((2, 0, 22.5 + dz)); dn.grow(smooth(0.04, 0.18, t))
        show(l1, smooth(0.1, 0.22, t)); show(l2, smooth(0.6, 0.72, t))
        q = smooth(0, 1, t)
        cam(lerp((-14, -112, 6.0), (-8, -101, 4.5), q), lerp((0, 0, 4.0), (0, 0, 3.0), q), 45)
    return up


def s10():                      # load it and it settles deeper; that is why the hull carries a load-line mark
    M = mats(); S, cranes, ctr, cols = port(M, loaded=False)
    cb = cranes[1]
    for o in S.load: o.hide_render = False
    n, step, drop, H = len(S.load), 0.13, 0.1, 20.0

    def up(t):
        wave(M, t)
        S.at(0.8 * (1 - smooth(0.05, 0.9, t)))
        for k, o in enumerate(S.load):
            a = 0.06 + k * step; u = smooth(a, a + drop, t)
            o.location = Vector((LOAD_BAY, ROWS[LOAD_ROWS[k]], D + 0.8 + LOAD_TIER * 2.61 + H * (1 - u)))
            o.hide_render = t < a
        cur = min(n - 1, max(0, int((t - 0.06) / step)))
        a = 0.06 + cur * step; u = smooth(a, a + drop, t)
        top = S.root.location.z + D + 0.8 + (LOAD_TIER + 1) * 2.61
        hz = top + 0.4 + H * ((1 - u) if t < a + drop else smooth(a + drop, a + step, t))
        prev = ROWS[LOAD_ROWS[max(0, cur - 1)]]
        ty = prev + (ROWS[LOAD_ROWS[cur]] - prev) * smooth(a - 0.03, a, t)
        place_spreader(cb, ty, min(hz, ZQ + 40))
        q = smooth(0, 1, t)
        cam(lerp((18, -52, 1.8), (13, -49, 2.3), q), lerp((4, -16, 6.0), (3, -16, 5.5), q), 32)
    return up


def s11():                      # if water gets in, it takes the air's place and the box sinks
    M = mats(); port(M); work_area(M, FLOAT_LEV)
    bx = IronBox(M)
    w = bpy.data.objects["tankwater"]
    me = unit_box("inwater", (BXL - 2 * PL - 0.004, BXW - 2 * PL - 0.004, 1.0), M["inwater"])
    iw = inst(me, (0, 0, 0)); iw.parent = bx.root; iw.location = (0, 0, PL - 0.006)
    jet = cone(M["inwater"], 0.03, 0.012, 1.0, (0, 0, 0)); jet.parent = bx.root
    lab = label("CHHED", (0, 0, 0), 0.1, M["txtw"])
    arr = Arrow(M["txtw"], (0, 0, 0), (0, 0.3, -1), 0.7, 0.012)

    def up(t):
        if t <= 0.62:
            hin = 0.525 * smooth(0.06, 0.62, t); d = 0.5 + 0.9525 * hin; lev = FLOAT_LEV; zb = lev - d
        else:
            p2 = smooth(0.62, 0.86, t)
            lev = FLOAT_LEV - (FLOAT_LEV - (LEVEL0 + VB / AREA)) * p2
            zb = (FLOAT_LEV - BXH) * (1 - p2)
            hin = min(BXH - PL - 0.005, lev - zb - PL)
        w.scale = (1, 1, lev + SINK)
        bx.at(zb, None, 0.03 * smooth(0.62, 0.7, t) * (1 - smooth(0.8, 0.9, t)))
        iw.scale = (1, 1, max(0.002, hin) + 0.006)
        jh = max(0.0, (lev - zb - PL - hin) * 0.6) * (t < 0.64) * smooth(0.04, 0.1, t)
        jet.hide_render = jh < 0.01
        jet.scale = (1, 1, max(jh, 0.01)); jet.location = (0, 0, PL + hin + jh / 2)
        k = smooth(0.04, 0.12, t) * (1 - smooth(0.3, 0.38, t))
        arr.move((TX, TY - 0.06, TF + zb + PL + 0.03)); arr.grow(k)
        lab.location = (TX, TY - 0.3, TF + zb + PL + 0.82); show(lab, k)
        ripple(M, "tankwater", (TX, TY, 0), 0.15 + 0.6 * bump((t - 0.6) / 0.3), t)
        ripple(M, "inwater", (TX, TY, 0), 0.6, t, 6.0)
        q = smooth(0, 1, t)
        cam(lerp((TX - 1.45, TY - 2.85, TF + 2.95), (TX - 1.15, TY - 2.6, TF + 2.45), q), lerp((TX, TY, TF + 1.05), (TX, TY, TF + 0.8), q), 33, 6.0)
    return up


def bucket(M):
    x, y, z, r, h = BX, BY, ZP, 0.17, 0.3
    o = cone(M["balti"], r * 0.82, r, h, (x, y, z + h / 2), v=48)
    md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.005
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9], context="FACES")
    bm.to_mesh(o.data); bm.free(); smoothed(o)
    ring(M["balti"], r + 0.003, 0.008, (x, y, z + h))
    for s in (-1, 1):
        cyl(M["balti"], 0.018, 0.012, (x + s * (r - 0.004), y, z + h - 0.03), rot=(0, math.pi / 2, 0), v=16, bevel=0.002)
    hb = [Vector((x + (r + 0.005) * math.cos(a), y, z + h - 0.03 + 0.17 * math.sin(a))) for a in [math.pi * k / 12 for k in range(13)]]
    for a, b in zip(hb, hb[1:]):
        tube(M["steel"], a, b, 0.003, v=8)
    wl = 0.22
    cone(M["buckwater"], r * 0.82 - 0.005, r * (0.82 + 0.18 * wl / h) - 0.005, wl - 0.006, (x, y, z + 0.002 + (wl - 0.006) / 2), v=48)
    ball(M["steel"], 0.025, (x + 0.06, y + 0.03, z + 0.012), scale=(1.3, 0.85, 0.25))          # spoon on the bottom
    tube(M["steel"], (x + 0.09, y + 0.03, z + 0.01), (x - 0.05, y + 0.08, z + 0.016), 0.005)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.065)   # katori
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -0.012], context="VERTS")
    k = _new("katori", bm, M["steel"], (0, 0, 0), smooth=True)
    md = k.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.0015
    k.scale = (1, 1, 0.75)
    # standpipe with a tap whose spout is over the bucket
    sx, sy, sz = x - 0.02, y - 0.01, z + 0.62
    tube(M["rail"], (x + 0.34, y + 0.3, z), (x + 0.34, y + 0.3, sz + 0.04), 0.025)
    tube(M["rail"], (x + 0.34, y + 0.3, sz + 0.04), (sx, sy, sz + 0.04), 0.016)
    tube(M["rail"], (sx, sy, sz + 0.05), (sx, sy, sz), 0.012)
    box(M["red"], (0.06, 0.012, 0.012), (x + 0.16, y + 0.14, sz + 0.08), bevel=0.003)
    return k, (sx, sy, sz)


KAT = 0.049                      # katori: its origin is this far above its bottom


def s12():                      # a katori floats while washing up, and sinks once it fills; seen it?
    M = mats(); port(M); work_area(M)
    k, spout = bucket(M)
    stream = Rope(M["inwater"], 0.005)
    inw = ball(M["buckwater"], 0.056, (0, 0, 0), scale=(1, 1, 0.3))
    surf = ZP + 0.22

    def up(t):
        fill = smooth(0.1, 0.6, t)
        sink = smooth(0.6, 0.88, t)
        kb_float = surf - 0.016 - 0.022 * fill
        kb = kb_float - (kb_float - (ZP + 0.007)) * sink
        kx = BX - 0.02 + 0.012 * math.sin(TAU * t * 0.7) * (1 - sink)
        k.location = (kx, BY - 0.01, kb + KAT)
        k.rotation_euler = (0.05 * math.sin(TAU * t * 0.9) + 0.45 * bump((t - 0.58) / 0.34), 0.04 * math.sin(TAU * t * 1.1), 0)
        inw.location = (kx, BY - 0.01, kb + 0.006 + 0.016 * fill); inw.rotation_euler = k.rotation_euler
        show(inw, min(1.0, fill * 1.6)); inw.scale = (max(fill, 0.01) ** 0.4, max(fill, 0.01) ** 0.4, 0.3 * max(fill, 0.01))
        pour = smooth(0.05, 0.1, t) * (1 - smooth(0.55, 0.6, t))
        stream.o.hide_render = pour < 0.5
        stream.set(spout, (kx, BY - 0.01, max(kb + 0.02, surf)))
        ripple(M, "buckwater", (kx, BY, 0), 0.3 + 0.5 * pour, t, 3.0)
        q = smooth(0, 1, t)
        cam(lerp((BX + 0.18, BY - 0.82, ZP + 1.22), (BX + 0.08, BY - 0.72, ZP + 1.12), q), lerp((BX + 0.03, BY - 0.12, ZP - 0.02), (BX + 0.02, BY - 0.1, ZP - 0.04), q), 45, 3.2)
    return up


run([s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12], world=world)
