"""25 Dec 2026 (10:30) reel: what if the lift's ropes break? (overspeed governor and safety gear)
One scene per run:  python blender/reels/2026-12-25-lift-rassi.py SCENE stills|full OUTDIR
Thirteen scenes (run order at the bottom). Everything is modelled here (building section, lift shaft, car, counterweight, machine room, governor, safety gear,
an 1854-style hoist); no outside assets. Ten scenes. Units: 1 = 1 m."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *

TAU = 2 * math.pi
U = random.uniform
FH, NF = 3.0, 7                         # floor height, floors 0..6
PIT = -1.5
MRZ = 21.8                              # machine room floor (top of the roof slab)
XW, YF, YB = 1.3, -0.95, 1.05           # shaft inside: half width, front, back
SZ, SR, SY = MRZ + 0.9, 0.415, 0.415    # traction sheave: centre z, radius, centre y
GX, GY, GZ, GR = 0.98, -0.86, MRZ + 0.5, 0.12   # governor sheave
ROPES_X = [-0.25 + 0.1 * k for k in range(6)]
CWY = 0.83                              # counterweight centre (y)
SOCK = 3.3                              # rope sockets above the car floor
CW_SOCK = 2.95


def link(o):
    bpy.context.collection.objects.link(o); return o


def empty(name, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None)); o.location = loc; return o


def omat(name, c1, c2=None, scale=8, rough=0.5, metal=0.0, **kw):
    """Like kit.mat but the texture sticks to the object (for things that move)."""
    m = mat(name, c1, c2, scale, rough, metal, **kw)
    nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord")
    for n in list(nt.nodes):
        if n.bl_idname == "ShaderNodeTexNoise":
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    return m


def tiles(c1, c2, plane="xy", size=0.6, mortar=(0.5, 0.49, 0.46), gloss=0.2):
    m = bpy.data.materials.new("tiles"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = gloss; b.inputs["Coat Weight"].default_value = 0.3
    co, sp, cb = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    L(co.outputs["Position"], sp.inputs[0])
    L(sp.outputs[plane[0].upper()], cb.inputs["X"]); L(sp.outputs[plane[1].upper()], cb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
    br.inputs["Scale"].default_value = 1 / size
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012; br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    L(cb.outputs[0], br.inputs["Vector"]); L(br.outputs["Color"], b.inputs["Base Color"])
    return m


def planks(c1, c2, w=0.18):
    """Wooden floor boards along x."""
    m = bpy.data.materials.new("planks"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = 0.55
    co, sp, cb = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    L(co.outputs["Position"], sp.inputs[0]); L(sp.outputs["X"], cb.inputs["X"]); L(sp.outputs["Y"], cb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.5
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 1.6; br.inputs["Row Height"].default_value = w
    br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (0.05, 0.03, 0.02, 1); br.inputs["Bias"].default_value = 0.0
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 6
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = 0.25
    L(cb.outputs[0], br.inputs["Vector"]); L(co.outputs["Position"], nz.inputs["Vector"])
    L(br.outputs["Color"], mx.inputs[6]); L(nz.outputs["Color"], mx.inputs[7])
    mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.inputs["Factor"].default_value = 0.8
    L(br.outputs["Color"], mm.inputs[6]); L(mx.outputs[2], mm.inputs[7])
    L(mm.outputs[2], b.inputs["Base Color"])
    return m


def mats():
    M = dict(
        conc=mat("conc", (0.33, 0.32, 0.30), (0.45, 0.44, 0.41), 2.5, 0.88, bump=0.25, bscale=30),
        cut=mat("cut", (0.36, 0.35, 0.33), (0.44, 0.43, 0.40), 6, 0.9, bump=0.15, bscale=50),
        paint=mat("paint", (0.80, 0.73, 0.60), (0.77, 0.70, 0.57), 2, 0.75),
        paint2=mat("paint2", (0.52, 0.66, 0.68), (0.50, 0.63, 0.65), 2, 0.75),
        paint3=mat("paint3", (0.82, 0.62, 0.48), (0.79, 0.59, 0.45), 2, 0.75),
        ftile=tiles((0.78, 0.74, 0.68), (0.74, 0.70, 0.64), "xy", 0.6),
        marble=tiles((0.86, 0.85, 0.81), (0.80, 0.78, 0.74), "xy", 0.8, (0.35, 0.33, 0.3), 0.08),
        rail=mat("rail", (0.10, 0.10, 0.11), (0.20, 0.19, 0.18), 14, 0.3, 0.9),
        bracket=mat("bracket", (0.30, 0.08, 0.05), (0.22, 0.06, 0.04), 10, 0.6),
        galv=omat("galv", (0.50, 0.51, 0.52), (0.62, 0.63, 0.64), 3, 0.4, 1.0),
        sling=omat("sling", (0.04, 0.07, 0.15), (0.05, 0.09, 0.19), 10, 0.45),
        yellow=omat("yellow", (0.85, 0.55, 0.02), (0.75, 0.45, 0.01), 10, 0.4),
        steel=omat("steel", (0.62, 0.62, 0.64), (0.74, 0.74, 0.76), 6, 0.2, 1.0),
        knurl=omat("knurl", (0.62, 0.62, 0.64), (0.78, 0.78, 0.8), 30, 0.3, 1.0, bump=0.5, bscale=500),
        inox=omat("inox", (0.60, 0.60, 0.62), (0.70, 0.70, 0.72), 40, 0.18, 1.0),
        iron=omat("iron", (0.05, 0.05, 0.05), (0.11, 0.10, 0.09), 12, 0.55, bump=0.06, bscale=150),
        rope=mat("rope", (0.17, 0.17, 0.18), (0.32, 0.32, 0.33), 60, 0.38, 0.9, bump=0.15, bscale=600),
        rubber=mat("rubber", (0.02, 0.02, 0.022), rough=0.8),
        black=mat("black", (0.015, 0.015, 0.017), rough=0.35),
        red=omat("red", (0.60, 0.05, 0.03), (0.48, 0.04, 0.02), 10, 0.45),
        blue=omat("blue", (0.07, 0.19, 0.34), (0.06, 0.16, 0.29), 10, 0.4),
        grey=mat("grey", (0.55, 0.56, 0.55), (0.61, 0.62, 0.61), 6, 0.45),
        floorpaint=mat("floorpaint", (0.20, 0.27, 0.24), (0.26, 0.33, 0.30), 3, 0.6, bump=0.08, bscale=40),
        granite=mat("granite", (0.05, 0.05, 0.055), (0.25, 0.24, 0.23), 60, 0.2, coat=0.4),
        wood=mat("wood", (0.33, 0.17, 0.07), (0.47, 0.27, 0.12), 3, 0.5, bump=0.1, bscale=40),
        oldwood=mat("oldwood", (0.30, 0.18, 0.09), (0.42, 0.28, 0.15), 4, 0.7, bump=0.3, bscale=25),
        hemp=mat("hemp", (0.55, 0.45, 0.28), (0.42, 0.33, 0.19), 80, 0.8, bump=0.5, bscale=300),
        brick=tiles((0.36, 0.14, 0.08), (0.30, 0.11, 0.07), "xz", 0.25, (0.45, 0.42, 0.38), 0.8),
        leaf=mat("leaf", (0.05, 0.22, 0.04), (0.10, 0.32, 0.06), 6, 0.5),
        pot=mat("pot", (0.45, 0.18, 0.08), (0.38, 0.14, 0.06), 8, 0.6),
        asphalt=mat("asphalt", (0.10, 0.10, 0.11), (0.16, 0.16, 0.17), 30, 0.85, bump=0.2, bscale=120),
        tank=mat("tank", (0.02, 0.02, 0.022), (0.04, 0.04, 0.045), 10, 0.5),
        lamp=glow((1.0, 0.86, 0.62), 5.0),
        tube=glow((0.92, 0.96, 1.0), 8.0),
        window=glow((0.75, 0.85, 1.0), 3.0),
        warmwin=glow((1.0, 0.78, 0.45), 2.0),
        led=glow((1.0, 0.95, 0.88), 3.0),
    )
    return M


def world():
    sc = bpy.context.scene
    nt = sc.world.node_tree
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"; s.name = "sky"
    s.sun_elevation = math.radians(35); s.sun_rotation = math.radians(210); s.sun_intensity = 0.5
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.04
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    sc.view_settings.exposure = 0.8


def sky_strength(v):
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = v


def strength(m, v):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v


def point(loc, power, color=(1, 0.9, 0.75), radius=0.05):
    l = bpy.data.lights.new("p", "POINT"); l.energy = power; l.color = color; l.shadow_soft_size = radius
    o = link(bpy.data.objects.new("p", l)); o.location = loc
    return o


def smooth_obj(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


class Rope:
    """A straight vertical rope between two heights."""
    def __init__(self, m, x, y, r=0.0065):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=1, vertices=12, location=(x, y, -100))
        self.o = smooth_obj(bpy.context.object); self.o.data.materials.append(m)

    def set(self, za, zb):
        o = self.o
        if zb - za < 0.005:
            o.hide_render = True; return
        o.hide_render = False; o.location.z = (za + zb) / 2; o.scale = (1, 1, zb - za)


def arc(m, c, r, a0, a1, axis="x", rr=0.0065, n=14):
    """Rope lying in a sheave groove: an arc of rods around centre c (axis x: arc in the y-z plane, y: in x-z)."""
    pts = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        if axis == "x":
            pts.append((c[0], c[1] + r * math.cos(a), c[2] + r * math.sin(a)))
        else:
            pts.append((c[0] + r * math.cos(a), c[1], c[2] + r * math.sin(a)))
    out = []
    for p, q in zip(pts, pts[1:]):
        out.append(smooth_obj(rod(m, p, q, rr)))
    return out


def spring(m, loc, r, h, turns=5, wire=0.006, axis="z"):
    objs = []
    for k in range(turns):
        z = loc[2] + h * (k + 0.5) / turns
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=wire, location=(loc[0], loc[1], z),
                                         major_segments=24, minor_segments=8)
        objs.append(put(bpy.context.object, m))
    return objs


# ------------------------------------------------------------------ the shaft

def shaft(M, z0=PIT, z1=MRZ - 0.3, bands=True, lamps=(), pit=True, top=True, mass=True, left=True):
    h, zm = z1 - z0, (z0 + z1) / 2
    sides = (-1, 1) if left else (1,)
    if mass:                                     # the building beside the shaft, seen cut open
        for s in sides:
            box(M["cut"], (3.5, 2.55, h), (s * 3.3, 0.025, zm), bevel=0)
    for s in sides:
        box(M["conc"], (0.25, YB - YF + 0.45, h), (s * (XW + 0.125), (YF + YB) / 2, zm), bevel=0)
    box(M["conc"], (2 * XW + 0.5, 0.25, h), (0, YB + 0.125, zm), bevel=0)
    for s in (-1, 1):
        box(M["rail"], (0.09, 0.016, h), (s * 1.085, 0, zm), bevel=0.002)          # T rail blade
        box(M["rail"], (0.016, 0.125, h), (s * 1.138, 0, zm), bevel=0.002)         # its foot
        box(M["rail"], (0.05, 0.012, h), (s * 0.655, CWY, zm), bevel=0.002)       # counterweight rails
        z = math.ceil(z0 / 2.5) * 2.5 + 0.6
        while z < z1:
            box(M["bracket"], (XW - 1.146, 0.2, 0.012), (s * (1.146 + XW) / 2, 0, z), bevel=0.003)
            box(M["bracket"], (XW - 1.146, 0.012, 0.1), (s * (1.146 + XW) / 2, 0.1, z + 0.05), bevel=0.003)
            box(M["bracket"], (XW - 1.146, 0.012, 0.1), (s * (1.146 + XW) / 2, -0.1, z + 0.05), bevel=0.003)
            for y in (-0.052, 0.052):
                box(M["iron"], (0.025, 0.03, 0.05), (s * 1.155, y, z + 0.035), bevel=0.004)
            z += 2.5
    if top and z1 >= MRZ - 0.31:
        box(M["conc"], (2 * XW + 0.5, YB - YF + 0.45, 0.3), (0, (YF + YB) / 2, MRZ - 0.15), bevel=0)
    for f in range(NF):
        zf = f * FH
        if bands and z0 - 0.5 < zf < z1 + 0.5:
            box(M["cut"], (2 * XW + 0.5, 0.3, 0.35), (0, YF - 0.15, zf - 0.175), bevel=0.005)
            box(M["steel"], (1.1, 0.12, 0.02), (0, YF - 0.06, zf + 0.01), bevel=0.003)    # landing sill
            box(M["iron"], (1.2, 0.08, 0.1), (0, YF + 0.04, zf + 2.2), bevel=0.01)        # landing door track
        if z0 - 1 < zf + 2.1 < z1 + 1:
            s = -1 if f % 2 else 1
            box(M["lamp"], (0.05, 0.22, 0.07), (s * (XW - 0.03), 0.6, zf + 2.1), bevel=0.01)
            box(M["grey"], (0.04, 0.3, 0.12), (s * (XW - 0.01), 0.6, zf + 2.1), bevel=0.01)
    for zl in lamps:
        f = round(zl / FH); s = -1 if f % 2 else 1
        point((s * (XW - 0.18), 0.6, f * FH + 2.1), 9)
    if pit and z0 <= PIT + 0.5:
        box(M["conc"], (2 * XW + 0.5, YB - YF + 0.45, 0.3), (0, (YF + YB) / 2, PIT - 0.15), bevel=0)
        for x in (-0.4, 0.4):
            cyl(M["red"], 0.12, 0.08, (x, 0, PIT + 0.04), v=24, bevel=0.01)
            spring(M["steel"], (x, 0, PIT + 0.08), 0.08, 0.5, 6, 0.012)
            cyl(M["red"], 0.1, 0.03, (x, 0, PIT + 0.6), v=24, bevel=0.005)
        cyl(M["red"], 0.12, 0.08, (0, CWY, PIT + 0.04), v=24, bevel=0.01)
        spring(M["steel"], (0, CWY, PIT + 0.08), 0.08, 0.45, 6, 0.012)
        cyl(M["steel"], GR, 0.04, (GX, GY, PIT + 0.45), (math.pi / 2, 0, 0), v=32, bevel=0.005)   # tension sheave
        box(M["iron"], (0.5, 0.05, 0.05), (GX - 0.2, GY + 0.05, PIT + 0.45), bevel=0.01)


def gov_ropes(M, z0, z1, attach=None):
    """The governor rope loop, both strands. attach = height of the car's lever clamp (rope is clamped there)."""
    lo, hi = max(z0, PIT + 0.45), min(z1, GZ)
    for x in (GX - GR, GX + GR):
        Rope(M["rope"], x, GY, 0.0055).set(lo, hi)


# ------------------------------------------------------------------ the car

def car(M, inside=False):
    """Car + sling, origin = car floor. Returns parts; move P['root'].location.z."""
    root = empty("car"); P = {"root": root}; parts = []
    A = parts.append
    A(box(M["galv"], (1.70, 1.44, 0.14), (0, -0.05, -0.07), bevel=0.01))               # platform
    A(box(M["granite"], (1.54, 1.30, 0.012), (0, -0.05, 0.006), bevel=0))
    for s in (-1, 1):
        A(box(M["galv"], (0.03, 1.36, 2.34), (s * 0.785, -0.05, 1.17), bevel=0.005))
        for y in (-0.45, 0.0, 0.42):
            A(box(M["galv"], (0.025, 0.05, 2.2), (s * 0.81, y, 1.17), bevel=0.004))
    A(box(M["galv"], (1.6, 0.03, 2.34), (0, 0.605, 1.17), bevel=0.005))
    for x in (-0.5, 0.0, 0.5):
        A(box(M["galv"], (0.05, 0.025, 2.2), (x, 0.63, 1.17), bevel=0.004))
    A(box(M["galv"], (1.62, 1.38, 0.04), (0, -0.05, 2.36), bevel=0.005))                # roof
    for s in (-1, 1):
        A(box(M["inox"], (0.35, 0.03, 2.34), (s * 0.625, -0.705, 1.17), bevel=0.004))
    A(box(M["inox"], (0.9, 0.03, 0.24), (0, -0.705, 2.22), bevel=0.004))
    doors = []
    for s in (-1, 1):
        d = box(M["inox"], (0.46, 0.025, 2.1), (s * 0.228, -0.738, 1.05), bevel=0.004)
        A(d); doors.append(d)
    P["doors"] = doors
    A(box(M["grey"], (1.3, 0.24, 0.2), (0, -0.56, 2.48), bevel=0.02))                   # door operator
    A(box(M["black"], (1.0, 0.04, 0.05), (0, -0.70, 2.40), bevel=0.005))
    A(box(M["black"], (0.2, 0.12, 0.12), (-0.5, 0.35, 2.44), bevel=0.01))               # inspection box
    A(cyl(M["red"], 0.025, 0.03, (-0.5, 0.35, 2.51), v=16, bevel=0.005))
    A(box(M["lamp"], (0.1, 0.05, 0.05), (0.55, 0.5, 2.43), bevel=0.01))
    # balustrade (back and sides)
    Y = M["yellow"]
    for p in [(-0.74, 0.12), (-0.74, 0.56), (0.0, 0.56), (0.74, 0.56), (0.74, 0.12)]:
        A(rod(Y, (p[0], p[1], 2.38), (p[0], p[1], 3.45), 0.016))
    for z in (2.95, 3.45):
        for a, b in [((-0.74, 0.12), (-0.74, 0.56)), ((-0.74, 0.56), (0.74, 0.56)), ((0.74, 0.56), (0.74, 0.12))]:
            A(rod(Y, (a[0], a[1], z), (b[0], b[1], z), 0.014))
    # sling
    for s in (-1, 1):
        A(box(M["sling"], (0.08, 0.15, 3.55), (s * 0.95, 0, 1.075), bevel=0.008))
        for z in (2.72, -0.6):                                                           # guide shoes
            A(box(M["iron"], (0.035, 0.11, 0.16), (s * 1.0, 0, z), bevel=0.006))
            for y in (-0.027, 0.027):
                A(box(M["rubber"], (0.075, 0.03, 0.14), (s * 1.06, y, z), bevel=0.005))
    A(box(M["sling"], (2.06, 0.16, 0.16), (0, 0, 2.93), bevel=0.01))                    # crosshead
    A(box(M["sling"], (2.06, 0.16, 0.18), (0, 0, -0.30), bevel=0.01))                   # plank
    for x in ROPES_X:                                                                    # rope hitches
        A(cyl(M["steel"], 0.009, 0.5, (x, 0, 3.02), v=12, bevel=0))
        for o in spring(M["steel"], (x, 0, 3.01), 0.028, 0.16, 5, 0.006):
            A(o)
        A(cyl(M["iron"], 0.03, 0.025, (x, 0, 3.19), v=6, bevel=0.003))
        bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.011, depth=0.12, vertices=16, location=(x, 0, SOCK - 0.06))
        A(put(bpy.context.object, M["steel"]))
    # safety gear at both stile feet: housing (front left open), wedges, pull rods
    wedges = []
    for s in (-1, 1):
        x = s * 1.0625
        A(box(M["yellow"], (0.125, 0.02, 0.32), (x, 0.065, -0.21), bevel=0.004))              # back cheek
        A(box(M["yellow"], (0.125, 0.02, 0.05), (x, -0.065, -0.075), bevel=0.004))            # front frame
        A(box(M["yellow"], (0.125, 0.02, 0.05), (x, -0.065, -0.345), bevel=0.004))
        A(box(M["yellow"], (0.02, 0.02, 0.32), (s * 1.115, -0.065, -0.21), bevel=0.004))
        A(box(M["yellow"], (0.035, 0.15, 0.32), (s * 1.0, 0, -0.21), bevel=0.004))             # body
        for sy in (-1, 1):
            g = box(M["steel"], (0.08, 0.012, 0.28), (x + s * 0.01, sy * 0.046, -0.21), (sy * 0.09, 0, 0), bevel=0.002)
            A(g)
            w = box(M["knurl"], (0.075, 0.022, 0.11), (x + s * 0.01, sy * 0.025, -0.28), bevel=0.003)
            A(w); wedges.append((w, sy, Vector(w.location)))
        r = cyl(M["steel"], 0.006, 0.75, (x + s * 0.01, -0.042, -0.225 + 0.375 + 0.0), v=10, bevel=0)
        A(r); wedges.append((r, 0, Vector(r.location)))
    P["wedges"] = wedges
    # safety lever on the crosshead, clamped to the governor rope
    piv = empty("lever", (GX - GR, -0.09, 3.03)); P["lever"] = piv
    arm = box(M["yellow"], (0.035, 0.8, 0.03), (GX - GR, -0.09 - 0.38, 3.03), bevel=0.005); arm.parent = piv
    arm.location = (0, -0.38, 0)
    cl = box(M["iron"], (0.05, 0.05, 0.08), (0, -0.77, 0), bevel=0.006); cl.parent = piv; cl.location = (0, -0.77, 0)
    A(piv)
    A(box(M["iron"], (0.06, 0.04, 0.1), (GX - GR, -0.09, 3.0), bevel=0.006))
    if inside:
        lin = omat("lining", (0.48, 0.48, 0.5), (0.58, 0.58, 0.6), 60, 0.34, 1.0, bump=0.04, bscale=300)
        for s in (-1, 1):
            A(box(lin, (0.012, 1.26, 2.24), (s * 0.762, -0.05, 1.13), bevel=0.003))
        A(box(lin, (1.5, 0.012, 2.24), (0, 0.582, 1.13), bevel=0.003))
        A(box(M["led"], (1.1, 0.9, 0.01), (0, -0.05, 2.325), bevel=0))
        A(box(M["grey"], (1.52, 1.28, 0.02), (0, -0.05, 2.335), bevel=0))
        A(rod(M["inox"], (-0.6, 0.53, 0.95), (0.6, 0.53, 0.95), 0.018))
        for x in (-0.6, 0.6):
            A(rod(M["inox"], (x, 0.53, 0.95), (x, 0.575, 0.95), 0.012))
        A(box(M["black"], (0.004, 0.1, 0.06), (0.755, -0.25, 1.72), bevel=0.002))            # display
        A(box(M["inox"], (0.008, 0.22, 0.8), (0.752, -0.25, 1.25), bevel=0.003))            # panel
        btn, k = [], 0
        for row in range(5):
            for col in range(2):
                z, y = 1.55 - row * 0.1, -0.305 + col * 0.11
                A(cyl(M["steel"], 0.022, 0.012, (0.745, y, z), (0, math.pi / 2, 0), v=24, bevel=0.003))
                ring = glow((0.6, 0.8, 1.0), 1.2)
                bpy.ops.mesh.primitive_torus_add(major_radius=0.022, minor_radius=0.003, location=(0.739, y, z),
                                                 rotation=(0, math.pi / 2, 0))
                A(put(bpy.context.object, ring))
        P["alarm"] = glow((1.0, 0.72, 0.05), 0.5)
        A(cyl(P["alarm"], 0.032, 0.016, (0.743, -0.25, 0.97), (0, math.pi / 2, 0), v=32, bevel=0.004))
        A(cyl(M["black"], 0.04, 0.008, (0.749, -0.25, 0.97), (0, math.pi / 2, 0), v=32, bevel=0.002))
        P["light"] = point((0, -0.05, 2.15), 8, (1, 0.95, 0.88), 0.3)
        A(P["light"])
    for o in parts:
        if o.parent is None:
            o.parent = root
    return P


def car_open(P, k):
    for d, s in zip(P["doors"], (-1, 1)):
        d.location.x = s * (0.228 + 0.45 * k)


def wedges_set(P, k):
    for o, sy, p0 in P["wedges"]:
        o.location = p0 + Vector((0, -sy * 0.009 * k, 0.075 * k))


def counterweight(M):
    root = empty("cw"); parts = []
    for s in (-1, 1):
        parts.append(box(M["iron"], (0.06, 0.17, 2.7), (s * 0.58, CWY, 1.35), bevel=0.006))
        parts.append(box(M["rubber"], (0.05, 0.07, 0.12), (s * 0.63, CWY, 2.5), bevel=0.005))
    parts.append(box(M["iron"], (1.22, 0.17, 0.14), (0, CWY, 2.73), bevel=0.01))
    parts.append(box(M["iron"], (1.22, 0.17, 0.14), (0, CWY, -0.05), bevel=0.01))
    for i in range(16):
        parts.append(box(M["iron"], (1.06, 0.13, 0.15), (0, CWY, 0.1 + 0.16 * i), bevel=0.012))
    for x in ROPES_X:
        parts.append(cyl(M["steel"], 0.009, 0.3, (x, CWY, 2.85), v=12, bevel=0))
        bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.011, depth=0.12, vertices=16, location=(x, CWY, CW_SOCK - 0.06))
        parts.append(put(bpy.context.object, M["steel"]))
    for o in parts:
        o.parent = root
    return root


def cw_z(zc):
    return (FH * (NF - 1) + 0.4) - zc


class Lift:
    """Car, counterweight and their ropes; set(zc) moves them all."""
    def __init__(self, M, zc, inside=False, ropes=True):
        self.P = car(M, inside); self.cw = counterweight(M)
        self.ropes = [Rope(M["rope"], x, 0) for x in ROPES_X] if ropes else []
        self.cwr = [Rope(M["rope"], x, CWY) for x in ROPES_X]
        self.set(zc)

    def set(self, zc):
        self.zc = zc; self.P["root"].location.z = zc
        zw = cw_z(zc); self.cw.location.z = zw
        for r in self.ropes:
            r.set(zc + SOCK, SZ)
        for r in self.cwr:
            r.set(zw + CW_SOCK, SZ)


# ------------------------------------------------------------------ machine room, governor

def machine_room(M, front=True):
    y0 = -3.4 if front else YF - 0.3
    dy, cy = 2.9 - y0, (2.9 + y0) / 2
    box(M["conc"], (6.6, dy, 0.3), (0, cy, MRZ - 0.15), bevel=0)
    box(M["floorpaint"], (6.2, dy - 0.2, 0.01), (0, cy, MRZ + 0.005), bevel=0)
    for s in (-1, 1):
        box(M["paint"], (0.2, dy, 2.9), (s * 3.2, cy, MRZ + 1.45), bevel=0)
    box(M["paint"], (6.6, 0.2, 2.9), (0, 2.8, MRZ + 1.45), bevel=0)
    if front:
        box(M["paint"], (6.6, 0.2, 2.9), (0, -3.4, MRZ + 1.45), bevel=0)
        box(M["conc"], (6.6, dy, 0.25), (0, cy, MRZ + 3.0), bevel=0)
    box(M["window"], (0.02, 1.3, 0.9), (-3.09, 0.9, MRZ + 1.75), bevel=0)                 # window
    box(M["grey"], (0.04, 1.4, 0.06), (-3.08, 0.9, MRZ + 1.3), bevel=0.005)
    box(M["grey"], (0.04, 0.05, 0.92), (-3.08, 0.9, MRZ + 1.75), bevel=0.005)
    light("AREA", (-2.6, 0.9, MRZ + 1.8), 50, (0.8, 0.88, 1.0), 1.2, look=(0.5, 0.2, MRZ + 0.6))
    for x in (-1.2, 1.2):                                                                 # tube lights
        box(M["grey"], (1.3, 0.12, 0.05), (x, -0.4, MRZ + 2.84), bevel=0.01)
        cyl(M["tube"], 0.016, 1.2, (x, -0.4, MRZ + 2.8), (0, math.pi / 2, 0), v=12, bevel=0)
    light("AREA", (0, -0.6, MRZ + 2.7), 80, (0.95, 0.97, 1.0), 2.5, look=(0, -0.6, MRZ))
    for x in ROPES_X:                                                                     # rope holes
        for y in (0, CWY):
            cyl(M["rubber"], 0.03, 0.02, (x, y, MRZ + 0.01), v=16, bevel=0.003)
    # traction machine
    for y in (SY - 0.42, SY + 0.42):
        box(M["iron"], (3.2, 0.14, 0.22), (-0.3, y, MRZ + 0.11), bevel=0.01)
    box(M["blue"], (1.2, 0.8, 0.12), (-0.95, SY, MRZ + 0.28), bevel=0.01)
    cyl(M["blue"], 0.36, 0.85, (-0.95, SY, SZ), (0, math.pi / 2, 0), v=48, bevel=0.03)   # motor
    for k in range(7):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.365, minor_radius=0.012, location=(-1.3 + 0.11 * k, SY, SZ),
                                         rotation=(0, math.pi / 2, 0))
        put(bpy.context.object, M["blue"])
    cyl(M["blue"], 0.28, 0.06, (-1.4, SY, SZ), (0, math.pi / 2, 0), v=48, bevel=0.02)
    box(M["blue"], (0.6, 0.62, SZ - MRZ - 0.3), (-0.95, SY, (MRZ + 0.34 + SZ - 0.3) / 2 + 0.02), bevel=0.02)
    box(M["grey"], (0.25, 0.18, 0.2), (-0.95, SY - 0.4, SZ + 0.2), bevel=0.02)            # terminal box
    cyl(M["steel"], 0.3, 0.12, (-0.45, SY, SZ), (0, math.pi / 2, 0), v=48, bevel=0.01)    # brake drum
    for s in (-1, 1):
        box(M["red"], (0.1, 0.06, 0.75), (-0.45, SY + s * 0.36, SZ - 0.05), bevel=0.01)   # brake arms
        box(M["iron"], (0.11, 0.05, 0.3), (-0.45, SY + s * 0.31, SZ), bevel=0.01)
    box(M["red"], (0.1, 0.8, 0.07), (-0.45, SY, SZ + 0.33), bevel=0.01)
    cyl(M["steel"], 0.05, 1.05, (0.0, SY, SZ), (0, math.pi / 2, 0), v=24, bevel=0)        # shaft
    cyl(M["iron"], SR - 0.012, 0.6, (0.0, SY, SZ), (0, math.pi / 2, 0), v=64, bevel=0.005)  # traction sheave
    for x in (-0.31, 0.31):
        cyl(M["iron"], SR + 0.03, 0.03, (x, SY, SZ), (0, math.pi / 2, 0), v=64, bevel=0.005)
    for x in ROPES_X:
        arc(M["rope"], (x, SY, SZ), SR, 0, math.pi, "x")
    box(M["blue"], (0.14, 0.3, SZ - MRZ - 0.05), (0.48, SY, (MRZ + SZ - 0.05) / 2 + 0.0), bevel=0.01)
    cyl(M["blue"], 0.1, 0.16, (0.48, SY, SZ), (0, math.pi / 2, 0), v=32, bevel=0.01)
    # controller cabinet, switch, cable tray
    box(M["grey"], (0.9, 0.45, 1.95), (-2.35, 2.45, MRZ + 0.975), bevel=0.01)
    box(M["black"], (0.004, 0.004, 1.8), (-2.35, 2.224, MRZ + 1.0), bevel=0)
    box(M["black"], (0.2, 0.01, 0.12), (-2.6, 2.222, MRZ + 1.55), bevel=0.002)
    box(glow((0.2, 1.0, 0.3), 3), (0.03, 0.01, 0.03), (-2.0, 2.222, MRZ + 1.6), bevel=0)
    box(M["grey"], (0.3, 0.16, 0.42), (-3.02, -0.9, MRZ + 1.5), bevel=0.01)
    box(M["red"], (0.04, 0.05, 0.16), (-2.93, -0.9, MRZ + 1.5), bevel=0.005)
    box(M["grey"], (0.1, dy - 0.4, 0.06), (3.04, cy, MRZ + 2.4), bevel=0.005)


def governor(M):
    """Overspeed governor. Returns (rot, set(theta, spread, tripped))."""
    box(M["blue"], (0.4, 0.12, GZ - MRZ + 0.1), (GX, GY + 0.16, (MRZ + GZ + 0.1) / 2), bevel=0.01)
    box(M["blue"], (0.5, 0.36, 0.06), (GX, GY + 0.1, MRZ + 0.03), bevel=0.01)
    cyl(M["steel"], 0.025, 0.2, (GX, GY + 0.06, GZ), (math.pi / 2, 0, 0), v=16, bevel=0)
    # stationary ratchet ring in front
    ry = GY - 0.055
    bpy.ops.mesh.primitive_torus_add(major_radius=0.205, minor_radius=0.016, location=(GX, ry, GZ),
                                     rotation=(math.pi / 2, 0, 0), major_segments=64)
    put(bpy.context.object, M["steel"])
    for k in range(20):
        a = TAU * k / 20
        o = box(M["steel"], (0.035, 0.02, 0.018), (GX + 0.182 * math.cos(a), ry, GZ + 0.182 * math.sin(a)),
                (0, -a + 0.5, 0), bevel=0.002)
    for a in (math.radians(-60), math.radians(-120)):
        rod(M["blue"], (GX + 0.21 * math.cos(a), ry, GZ + 0.21 * math.sin(a)),
            (GX + 0.26 * math.cos(a), GY + 0.14, GZ + 0.26 * math.sin(a)), 0.012)
    # overspeed switch on top
    box(M["grey"], (0.12, 0.08, 0.08), (GX + 0.05, ry + 0.02, GZ + 0.27), bevel=0.01)
    sw = empty("switch", (GX - 0.01, ry - 0.02, GZ + 0.27))
    lev = box(M["red"], (0.012, 0.012, 0.09), (0, 0, 0.04), bevel=0.002); lev.parent = sw; lev.location = (0, 0, 0.04)
    swl = glow((1.0, 0.1, 0.05), 0.0)
    cyl(swl, 0.012, 0.01, (GX + 0.08, ry - 0.025, GZ + 0.28), (math.pi / 2, 0, 0), v=16, bevel=0)
    # rotating part
    rot = empty("gov", (GX, GY, GZ))
    def child(o):
        o.parent = rot; return o
    sh = cyl(M["iron"], GR, 0.05, (0, 0, 0), (math.pi / 2, 0, 0), v=48, bevel=0.005); child(sh)
    face = cyl(M["blue"], GR - 0.012, 0.01, (0, -0.028, 0), (math.pi / 2, 0, 0), v=48, bevel=0.002); child(face)
    for k in range(4):
        a = TAU * k / 4 + 0.4
        child(cyl(M["black"], 0.018, 0.012, (0.07 * math.cos(a), -0.03, 0.07 * math.sin(a)), (math.pi / 2, 0, 0), v=16, bevel=0))
    child(cyl(M["steel"], 0.03, 0.03, (0, -0.04, 0), (math.pi / 2, 0, 0), v=24, bevel=0.003))
    # two flyweights, each pivots on a pin and swings out
    fws, rp, L = [], 0.065, 0.11
    for k in range(2):
        ph = math.pi * k
        pin = (rp * math.cos(ph), rp * math.sin(ph))
        b0 = -ph - math.pi / 2
        def endr(b):
            return math.hypot(pin[0] + L * math.cos(b), pin[1] - L * math.sin(b))
        sg = 1 if endr(b0 + 0.4) > endr(b0 - 0.4) else -1
        pv = child(empty("pin", (pin[0], -0.045, pin[1])))
        child(cyl(M["steel"], 0.012, 0.03, (pin[0], -0.045, pin[1]), (math.pi / 2, 0, 0), v=16, bevel=0))
        wt = box(M["red"], (L, 0.022, 0.04), (0, 0, 0), bevel=0.008); wt.parent = pv; wt.location = (L / 2, 0, 0)
        hk = box(M["steel"], (0.02, 0.022, 0.035), (0, 0, 0), bevel=0.004); hk.parent = pv; hk.location = (L, 0, sg * -0.02)
        fws.append((pv, b0, sg))
    # rope over the top, down to the floor
    arc(M["rope"], (GX, GY, GZ), GR + 0.005, 0, math.pi, "y", 0.0055, 16)
    def set_(theta, spread, tripped=0.0):
        rot.rotation_euler = (0, -theta, 0)
        for pv, b0, sg in fws:
            pv.rotation_euler = (0, b0 + sg * 0.8 * spread, 0)
        sw.rotation_euler = (0, 0.9 * tripped, 0)
        strength(swl, 12.0 * tripped)
    return rot, set_


# ------------------------------------------------------------------ building, lobby

def lobby(M, ceiling=False, landing_open=0.0):
    """Ground floor: front wall with the landing doors, marble lobby in front. Returns the two door panels."""
    yw = YF - 0.1
    box(M["paint"], (6.8, 0.2, 3.0), (-3.95, yw, 1.5), bevel=0)
    box(M["paint"], (6.8, 0.2, 3.0), (3.95, yw, 1.5), bevel=0)
    box(M["paint"], (1.1, 0.2, 0.75), (0, yw, 2.625), bevel=0)
    box(M["inox"], (1.14, 0.05, 0.08), (0, yw - 0.12, 2.29), bevel=0.005)                # door frame
    for s in (-1, 1):
        box(M["inox"], (0.08, 0.05, 2.33), (s * 0.53, yw - 0.12, 1.165), bevel=0.005)
    box(M["steel"], (1.0, 0.25, 0.02), (0, yw - 0.02, 0.01), bevel=0.003)
    doors = []
    for s in (-1, 1):
        d = box(M["inox"], (0.5, 0.03, 2.22), (s * 0.25, yw + 0.115, 1.11), bevel=0.004)
        doors.append(d)
    box(M["black"], (0.3, 0.03, 0.12), (0, yw - 0.115, 2.5), bevel=0.01)                  # floor display
    bpy.ops.mesh.primitive_cone_add(radius1=0.03, depth=0.01, vertices=3, location=(-0.05, yw - 0.132, 2.5),
                                    rotation=(math.pi / 2, 0, 0))
    put(bpy.context.object, glow((1.0, 0.15, 0.05), 6))
    box(glow((1.0, 0.15, 0.05), 5), (0.04, 0.005, 0.07), (0.06, yw - 0.132, 2.5), bevel=0)
    box(M["inox"], (0.1, 0.02, 0.22), (0.78, yw - 0.11, 1.15), bevel=0.005)               # call buttons
    for z in (1.2, 1.1):
        cyl(glow((1.0, 0.75, 0.3), 2.5), 0.018, 0.01, (0.78, yw - 0.122, z), (math.pi / 2, 0, 0), v=24, bevel=0.002)
    box(M["marble"], (14.6, 6.0, 0.02), (0, yw - 3.1, -0.01), bevel=0)
    for s in (-1, 1):
        box(M["paint3"], (0.2, 6.0, 3.0), (s * 7.4, yw - 3.1, 1.5), bevel=0)
        box(M["granite"], (14.6, 0.02, 0.12), (0, yw - 0.11, 0.06), bevel=0)               # skirting
    for x in (-2.4, 2.6):                                                                  # plants
        lathe_pot(M, (x, yw - 0.6, 0))
    if ceiling:
        box(M["paint"], (14.6, 6.0, 0.15), (0, yw - 3.1, 3.07), bevel=0)
        box(M["led"], (0.8, 0.8, 0.01), (0, yw - 1.4, 2.99), bevel=0)
        light("AREA", (0, yw - 1.5, 2.9), 50, (1.0, 0.93, 0.85), 1.2, look=(0, yw - 1.0, 0))
    for d, s in zip(doors, (-1, 1)):
        d.location.x = s * (0.25 + 0.5 * landing_open)
    return doors


def lathe_pot(M, loc):
    x, y, z = loc
    bpy.ops.mesh.primitive_cone_add(radius1=0.17, radius2=0.23, depth=0.5, vertices=32, location=(x, y, z + 0.25))
    put(bpy.context.object, M["pot"])
    random.seed(int(x * 10) + 3)
    for k in range(14):
        a, r = U(0, TAU), U(0.02, 0.2)
        h = U(0.55, 1.1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=12, ring_count=8,
                                             location=(x + r * math.cos(a), y + r * math.sin(a), z + h))
        o = put(bpy.context.object, M["leaf"]); o.scale = (0.17, 0.05, 0.03)
        o.rotation_euler = (U(-0.6, 0.6), U(-0.8, 0.8), a)
        rod(M["leaf"], (x, y, z + 0.45), (x + 0.6 * r * math.cos(a), y + 0.6 * r * math.sin(a), z + h - 0.05), 0.006)


def flats(M):
    """Cut-open floors on both sides of the shaft, the roof, a water tank."""
    paints = [M["paint"], M["paint2"], M["paint3"]]
    for f in range(1, NF + 1):
        zf = f * FH
        top = f == NF
        zslab = MRZ if top else zf
        for s in (-1, 1):
            if top:
                box(M["cut"], (4.1, 5.3, 0.3), (s * 5.35, 1.4, zslab - 0.15), bevel=0)
                box(M["cut"], (1.8, 1.25, 0.3), (s * 2.4, 3.475, zslab - 0.15), bevel=0)
                continue
            box(M["cut"], (5.9, 5.3, 0.3), (s * 4.45, 1.4, zslab - 0.15), bevel=0)
            hw = (MRZ - 0.3 if f == NF - 1 else zf + FH - 0.3) - zf
            box(M["ftile"], (5.9, 5.3, 0.01), (s * 4.45, 1.4, zf + 0.005), bevel=0)
            box(paints[(f + (s > 0)) % 3], (5.9, 0.2, hw), (s * 4.45, 4.15, zf + hw / 2), bevel=0)
            box(M["cut"], (0.2, 5.3, hw), (s * 7.5, 1.4, zf + hw / 2), bevel=0)
            box(M["lamp"], (0.6, 0.6, 0.02), (s * 4.2, 1.6, zf + hw - 0.01), bevel=0)
            box(M["wood"], (0.95, 0.06, 2.1), (s * 3.2, 4.03, zf + 1.05), bevel=0.01)
            cyl(M["steel"], 0.02, 0.12, (s * 3.55, 3.98, zf + 1.0), (0, math.pi / 2, 0), v=12, bevel=0)
            if (f + (s > 0)) % 2:
                lathe_pot(M, (s * 5.8, 3.4, zf))
            else:
                box(M["wood"], (1.2, 0.4, 0.8), (s * 5.6, 3.8, zf + 0.4), bevel=0.02)          # shoe rack
        if not top:
            point((-4.2, 1.6, zf + 2.4), 14, (1, 0.88, 0.7), 0.3)
            point((4.2, 1.6, zf + 2.4), 14, (1, 0.88, 0.7), 0.3)
    for s in (-1, 1):
        box(M["cut"], (5.9, 0.2, 1.0), (s * 4.45, 4.15, MRZ + 0.5), bevel=0)                  # parapet
    box(M["cut"], (3.0, 1.15, 0.3), (0, 3.475, MRZ - 0.15), bevel=0)
    tx, ty = 5.2, 2.6
    cyl(M["tank"], 0.62, 1.2, (tx, ty, MRZ + 0.65), v=48, bevel=0.06)
    for k in range(4):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.625, minor_radius=0.025, location=(tx, ty, MRZ + 0.25 + 0.27 * k))
        put(bpy.context.object, M["tank"])
    cyl(M["tank"], 0.25, 0.08, (tx, ty, MRZ + 1.27), v=32, bevel=0.02)
    box(M["asphalt"], (120, 120, 0.05), (0, -50, -0.03), bevel=0)


# ------------------------------------------------------------------ lights for shaft views

def shaft_light(z, side=-1):
    light("AREA", (side * 2.0, -4.5, z + 1.5), 110, (0.85, 0.9, 1.0), 3.0, look=(0, 0, z))
    light("AREA", (-side * 1.0, -1.6, z + 3.5), 35, (1.0, 0.9, 0.75), 1.0, look=(0, 0, z))


# ------------------------------------------------------------------ the ten scenes

def s0():
    """Lift ki rassi toot jaaye, to kya aap seedhe neeche girenge?  -- above the car: everything hangs on the ropes"""
    M = mats(); z0 = 6.4
    shaft(M, 0.5, 16.0, bands=False, lamps=(3, 6, 9, 12)); gov_ropes(M, 0.5, 16.0)
    lift = Lift(M, z0); shaft_light(z0 + 2.5)
    point((0.5, 0.45, z0 + 2.75), 6, (1, 0.85, 0.6))
    def up(t):
        lift.set(z0 - 0.35 * smooth(0, 1, t))
        k = smooth(0, 1, t)
        camera((-0.95 + 0.25 * k, -2.35 + 0.35 * k, z0 + 4.55 - 0.2 * k), (0.12, 0.05, z0 + 2.75), 24 + 4 * k)
    return up


def s1():
    """Roz lift lete hain, par suraksha deewar ke peeche chhupi hai.  -- from the lobby, pull back: the cut-open building"""
    M = mats(); sky_strength(0.12); bpy.context.scene.view_settings.exposure = 0.5
    light("SUN", (10, -20, 30), 1.1, (1.0, 0.95, 0.86), look=(0, 0, 0))
    shaft(M, PIT, MRZ - 0.3, lamps=(6, 12), top=False, mass=False); gov_ropes(M, PIT, MRZ)
    lift = Lift(M, 6.0); lobby(M); flats(M); machine_room(M, front=False); governor(M)
    light("AREA", (0, -3.5, 3.2), 30, (1.0, 0.93, 0.85), 3.0, look=(0, -1.0, 1.2))
    point((0, -0.2, 20.0), 15)
    def up(t):
        lift.set(6.0 + 2.0 * smooth(0.0, 1.0, t))
        k = smooth(0.0, 1.0, t) ** 1.3
        loc = (-0.5 - 8.0 * k, -3.6 - 21.0 * k, 1.55 + 10.5 * k)
        look = (0.05, -1.0 + 1.0 * k, 1.5 + 10.0 * k)
        camera(loc, look, 30 + 6 * k)
    return up


def s2():
    """Lift chaar se aath steel rassiyon par latki hoti hai.  -- the rope hitches; the six ropes light up one by one"""
    M = mats(); z0 = 5.6
    shaft(M, 2.0, MRZ - 0.3, bands=False, lamps=(6, 9)); gov_ropes(M, 2.0, MRZ)
    lift = Lift(M, z0); shaft_light(z0 + 3.5, 1)
    gm = []
    for r in lift.ropes:
        m = mat("ropeg", (0.17, 0.17, 0.18), (0.32, 0.32, 0.33), 60, 0.38, 0.9, bump=0.15, bscale=600)
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (0.55, 0.85, 1.0, 1)
        r.o.data.materials[0] = m; gm.append(m)
    def up(t):
        for k, m in enumerate(gm):
            a = 0.12 + 0.1 * k
            strength(m, 4.0 * smooth(a, a + 0.04, t) * (1 - smooth(a + 0.14, a + 0.24, t)) + 1.4 * smooth(0.82, 0.92, t))
        k = smooth(0, 1, t)
        camera((0.45 - 0.1 * k, -0.86, z0 + 3.0), (0.0, 0.0, z0 + 3.45 + 1.0 * k), 30)
    return up


def s3():
    """Aur har rassi akele hi poori lift ka wazan sambhaal sakti hai.  -- five ropes vanish; one holds the car"""
    M = mats(); z0 = 5.6
    shaft(M, 2.0, MRZ - 0.3, bands=False, lamps=(6, 9)); gov_ropes(M, 2.0, MRZ)
    lift = Lift(M, z0); shaft_light(z0 + 3.0)
    keep = lift.ropes[3]
    km = mat("ropek", (0.17, 0.17, 0.18), (0.32, 0.32, 0.33), 60, 0.38, 0.9, bump=0.15, bscale=600)
    km.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.62, 0.15, 1)
    keep.o.data.materials[0] = km
    others = [r for r in lift.ropes if r is not keep]
    times = [0.14 + 0.08 * k for k in range(5)]
    def up(t):
        bob = 0.0
        for r, a in zip(others, times):
            if t > a:
                bob += 0.006 * math.exp(-(t - a) * 25) * math.sin((t - a) * 90)
        lift.set(z0 + bob)
        for r, a in zip(others, times):
            r.o.hide_render = t > a
        strength(km, 2.5 * smooth(0.5, 0.62, t))
        k = smooth(0, 1, t)
        camera((-0.55 - 0.25 * k, -1.65, z0 + 2.45), (0.05, 0.0, z0 + 3.9), 26)
    return up


def s4():
    """Phir bhi maan lijiye, saari rassiyan toot gayin. Lift girne lagi!  -- the ropes snap, the car drops"""
    M = mats(); z0 = 13.2; zs = z0 + SOCK + 0.55; ts = 0.22
    shaft(M, 2.0, MRZ - 0.3, lamps=(6, 9, 12, 15)); gov_ropes(M, 2.0, MRZ)
    lift = Lift(M, z0); shaft_light(z0 + 1.0); shaft_light(z0 - 4.0)
    stubs = [Rope(M["rope"], x, 0) for x in ROPES_X]
    random.seed(4); kick = [(U(-0.08, 0.08), U(-0.05, 0.05), U(0.9, 1.3)) for _ in ROPES_X]
    def fall(t):
        d = max(0.0, t - ts) * 4.0
        return 0.5 * 1.9 * d * d
    def up(t):
        f = fall(t); zc = z0 - f
        lift.set(zc)
        if t < ts:
            for st in stubs:
                st.set(0, 0)
        else:
            u = (t - ts) * 4.0
            for r, st, (dx, dy, sp) in zip(lift.ropes, stubs, kick):
                r.set(zs + 3.0 * sp * u * u + 1.2 * u, SZ)                # upper pieces spring up
                r.o.location.x = ROPES_X[lift.ropes.index(r)] + dx * u
                st.set(zc + SOCK, zc + SOCK + 0.55 - 0.1 * min(1, u))      # stubs stay on the car
                st.o.rotation_euler = (dy * 4 * min(1, u), dx * 4 * min(1, u), 0)
        camera((-1.0, -2.6, z0 + 3.55 - 0.72 * f), (0.08, 0.0, z0 + 2.2 - 0.8 * f), 24)
    return up


def s5():
    """Par upar laga ye pahiya, governor, lift ki raftaar se ghoomta hai.  -- machine room: the governor turns"""
    M = mats(); machine_room(M); rot, gset = governor(M)
    for x in ROPES_X:
        Rope(M["rope"], x, 0).set(MRZ - 0.3, SZ)
        Rope(M["rope"], x, CWY).set(MRZ - 0.3, SZ)
    for x in (GX - GR, GX + GR):
        Rope(M["rope"], x, GY, 0.0055).set(MRZ - 0.3, GZ)
    cyl(M["red"], 0.09, 0.5, (2.85, 2.5, MRZ + 0.25), v=24, bevel=0.03)                    # extinguisher
    cyl(M["black"], 0.03, 0.08, (2.85, 2.5, MRZ + 0.54), v=12, bevel=0.01)
    bpy.ops.mesh.primitive_cone_add(radius1=0.16, depth=0.01, vertices=3, location=(1.2, 2.69, MRZ + 1.6), rotation=(math.pi / 2, 0, 0))
    put(bpy.context.object, M["yellow"])                                                    # warning sign
    box(M["grey"], (1.2, 0.3, 0.06), (1.6, 2.6, MRZ + 2.3), bevel=0.005)                    # cable tray
    ring = glow((1.0, 0.75, 0.2), 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.008, location=(GX, GY - 0.1, GZ),
                                     rotation=(math.pi / 2, 0, 0), major_segments=64)
    put(bpy.context.object, ring)
    def up(t):
        gset(2.4 * 4.0 * t, 0.0)
        strength(ring, 6.0 * smooth(0.3, 0.45, t) * (0.85 + 0.15 * math.sin(t * 30)))
        k = smooth(0, 1, t)
        camera((-1.25 + 0.7 * k, -2.55 + 0.3 * k, MRZ + 1.7 - 0.3 * k), (0.35 + 0.45 * k, -0.25 - 0.4 * k, MRZ + 0.3 + 0.05 * k), 25 + 13 * k)
    return up


def s6():
    """Raftaar badhi, to bhaari tukde bahar phailkar pahiya rok dete hain.  -- flyweights swing out, catch, stop"""
    M = mats(); machine_room(M); rot, gset = governor(M)
    for x in (GX - GR, GX + GR):
        Rope(M["rope"], x, GY, 0.0055).set(MRZ - 0.3, GZ)
    point((GX - 0.3, GY - 0.7, GZ + 0.5), 8, (1, 0.95, 0.9), 0.2)
    trip = 0.5
    def omega(u):
        return 1.2 + 2.3 * smooth(0.0, trip, u)          # slow enough for the frame interpolation
    def theta(t):
        n, s, u = 60, 0.0, min(t, trip)
        for i in range(n):
            s += omega(u * (i + 0.5) / n) * u / n * 4.0
        if t > trip:
            s += omega(trip) * 4.0 * 0.03 * smooth(trip, trip + 0.03, t)
        return s
    def up(t):
        sp = smooth(0.08, trip, t)
        tr = smooth(trip, trip + 0.03, t)
        gset(theta(t), sp, tr)
        sh = 0.006 * math.exp(-max(0, t - trip) * 18) * math.sin(t * 160) if t > trip else 0
        camera((GX - 0.16 + sh, GY - 0.72, GZ + 0.12 + sh), (GX, GY, GZ - 0.05), 44)
    return up


def arrow(m, base, d, length, r=0.012):
    """An arrow from base along d. Returns its root: scale the root to grow it."""
    root = empty("arrow", base)
    root.rotation_mode = "QUATERNION"; root.rotation_quaternion = Vector(d).normalized().to_track_quat("Z", "Y")
    sh = cyl(m, r, length * 0.68, (0, 0, 0), v=16, bevel=0); sh.parent = root; sh.location = (0, 0, length * 0.34)
    bpy.ops.mesh.primitive_cone_add(radius1=r * 2.6, radius2=0, depth=length * 0.32, vertices=24)
    hd = put(bpy.context.object, m); hd.parent = root; hd.location = (0, 0, length * 0.84)
    return root


def s7():
    """Ruki rassi lift ka lever kheenchti hai, aur brake patri ko jakad lete hain.  -- lever pulled, wedges grip the rail"""
    M = mats(); z0 = 11.6
    shaft(M, 3.0, 19.0, bands=False, lamps=(6, 9, 12)); gov_ropes(M, 3.0, 19.0)
    lift = Lift(M, z0); P = lift.P
    light("AREA", (-1.5, -4.0, z0 + 2.0), 70, (0.85, 0.9, 1.0), 3.0, look=(0.5, 0, z0))
    cl = point((0.6, -1.0, 0), 5, (1, 0.92, 0.8), 0.15)
    am = glow((0.3, 0.75, 1.0), 0.0)
    ar = arrow(am, (GX - GR + 0.07, -0.86, 3.12), (0, 0, 1), 0.3); ar.parent = P["root"]
    v0, te, t2 = 2.2, 0.47, 0.68
    dec = v0 / ((t2 - te) * 4.0)
    def zc(t):
        if t < te:
            return z0 - v0 * 4.0 * t
        u = (min(t, t2) - te) * 4.0
        return z0 - v0 * 4.0 * te - (v0 * u - 0.5 * dec * u * u)
    sm = glow((1.0, 0.55, 0.12), 25.0)
    random.seed(7); sparks = []
    for _ in range(50):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=8, ring_count=6, location=(0, 0, -100))
        o = put(bpy.context.object, sm); o.scale = (0.003, 0.003, 0.011)
        sparks.append((o, U(te, t2), Vector((U(-0.5, 0.6), U(-1.4, -0.3), U(-0.3, 1.2))), random.choice((-1, 1))))
    sl = point((1.06, -0.06, 0), 0.0, (1.0, 0.6, 0.2), 0.02)
    def up(t):
        z = zc(t); lift.set(z)
        P["lever"].rotation_euler = (0.3 * smooth(0.05, 0.17, t), 0, 0)
        s_ = max(0.001, smooth(0.04, 0.1, t) * (1 - smooth(0.3, 0.4, t))); ar.scale = (s_, s_, s_)
        strength(am, 3.0)
        wedges_set(P, smooth(te - 0.05, te + 0.02, t))
        for o, born, v, sy in sparks:
            a = (t - born) * 4.0
            if 0 <= a < 0.3:
                o.hide_render = False
                o.location = Vector((1.04, -0.02, z - 0.17)) + v * a + Vector((0, 0, -4.9 * a * a))
            else:
                o.hide_render = True
        sl.location = (1.06, -0.1, z - 0.18)
        sl.data.energy = 5.0 * smooth(te, te + 0.03, t) * (1 - smooth(t2 - 0.02, t2 + 0.03, t)) * (0.7 + 0.3 * math.sin(t * 90))
        # camera path: the lever, then down in front of the car (passing left of the governor rope), to the rail
        W = [(0.2, (0.36, -2.0, 3.5), (0.86, -0.72, 3.0), 36), (0.33, (1.2, -1.75, 1.3), (1.0, -0.3, 0.2), 34),
             (0.46, (1.13, -0.6, 0.06), (1.06, -0.03, -0.22), 30)]
        c, l, f = Vector(W[0][1]), Vector(W[0][2]), W[0][3]
        for (ta, ca, la, fa), (tb, cb, lb, fb) in zip(W, W[1:]):
            q = smooth(ta, tb, t) if ta != W[0][0] else smooth(ta, tb, t)
            if t > ta:
                c, l, f = Vector(ca).lerp(Vector(cb), q), Vector(la).lerp(Vector(lb), q), fa + (fb - fa) * q
        k = smooth(0.2, 0.46, t)
        sh = 0.004 * math.exp(-max(0, t - t2) * 20) * math.sin(t * 150) if t > t2 else 0
        cl.location = (0.6, -1.0, z + 3.2 * (1 - k) + 0.2)
        lo = l + (c - l) / 1.15                                   # kit.camera moves out by 1.15
        camera((lo.x + sh, lo.y, z + lo.z + sh), (l.x, l.y, z + l.z), f)
    return up


def s8():
    """Lift kuch hi doori mein ruk jaati hai. 1854 mein Otis ne rassi katwakar yahi dikhaya tha.  -- an 1854 hoist"""
    M = mats(); sky_strength(0.05)
    box(planks((0.36, 0.22, 0.11), (0.30, 0.18, 0.09)), (30, 30, 0.1), (0, 0, -0.05), bevel=0)
    box(M["brick"], (30, 0.4, 14), (0, 6.0, 7), bevel=0)
    for x in (-6.5, -2.2, 2.2, 6.5):                                                    # tall windows
        box(M["window"], (1.5, 0.05, 4.0), (x, 5.78, 6.5), bevel=0)
        cyl(M["window"], 0.75, 0.05, (x, 5.78, 8.5), (math.pi / 2, 0, 0), v=32, bevel=0)
        box(M["iron"], (0.06, 0.08, 4.0), (x, 5.74, 6.5), bevel=0.005)
        box(M["iron"], (1.5, 0.08, 0.06), (x, 5.74, 6.0), bevel=0.005)
    for x in (-4.4, 4.4, -8.6, 8.6):                                                    # iron columns
        cyl(M["iron"], 0.16, 12, (x, 4.6, 6), v=24, bevel=0.02)
        cyl(M["iron"], 0.3, 0.3, (x, 4.6, 0.15), v=24, bevel=0.03)
    light("AREA", (-3, 4.5, 8), 300, (0.85, 0.9, 1.0), 6, look=(0, 0, 2))
    light("AREA", (4, -6, 6), 170, (1.0, 0.85, 0.65), 4, look=(0, 0, 3))
    for x in range(-12, 13, 3):                                                         # iron roof trusses
        rod(M["iron"], (x, -10, 12.5), (x, 6, 12.5), 0.06)
        rod(M["iron"], (x, -10, 11.6), (x, 6, 11.6), 0.04)
        for y in range(-10, 6, 2):
            rod(M["iron"], (x, y, 11.6), (x, y + 1, 12.5), 0.025)
            rod(M["iron"], (x, y + 1, 12.5), (x, y + 2, 11.6), 0.025)
    W = M["oldwood"]
    for s in (-1, 1):                                                                    # the tower
        box(W, (0.24, 0.24, 8.2), (s * 1.4, 0, 4.1), bevel=0.02)
        box(W, (0.2, 0.2, 2.6), (s * 1.4, -1.0, 1.0), (math.radians(28) * -1, 0, 0), bevel=0.02)
        box(W, (0.2, 0.2, 2.6), (s * 1.4, 1.0, 1.0), (math.radians(28), 0, 0), bevel=0.02)
        box(M["iron"], (0.04, 0.1, 7.6), (s * 1.26, 0, 4.1), bevel=0.004)               # ratchet bars
        for k in range(70):
            z = 0.5 + 0.105 * k
            box(M["iron"], (0.045, 0.1, 0.03), (s * 1.22, 0, z), (0, s * 0.6, 0), bevel=0.003)
    box(W, (3.1, 0.3, 0.3), (0, 0, 8.3), bevel=0.02)
    cyl(M["iron"], 0.3, 0.08, (0, 0, 8.0), (math.pi / 2, 0, 0), v=32, bevel=0.01)
    plat = empty("plat"); parts = []
    zp = 3.2
    parts.append(box(planks((0.42, 0.28, 0.14), (0.36, 0.23, 0.11), 0.14), (2.3, 1.7, 0.08), (0, 0, 0), bevel=0.01))
    for y in (-0.8, 0.8):
        parts.append(box(W, (2.4, 0.1, 0.12), (0, y, -0.1), bevel=0.01))
    for s in (-1, 1):
        parts.append(box(W, (0.12, 0.12, 2.0), (s * 1.08, 0, 1.0), bevel=0.01))
        parts.append(rod(M["iron"], (s * 1.08, -0.8, 0.95), (s * 1.08, 0.8, 0.95), 0.015))
    parts.append(box(W, (2.3, 0.14, 0.14), (0, 0, 2.0), bevel=0.01))
    for (x, y, w, h) in [(-0.5, -0.25, 0.6, 0.55), (0.25, 0.3, 0.5, 0.45), (-0.45, 0.4, 0.45, 0.4)]:
        parts.append(box(M["wood"], (w, w, h), (x, y, h / 2 + 0.04), bevel=0.02))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.6, vertices=32, location=(0.5, -0.35, 0.34))
    parts.append(put(bpy.context.object, M["oldwood"], 0.03))
    for o in parts:
        o.parent = plat
    # the wagon spring: an arc of iron bars on the top beam; its ends grab the teeth when the rope goes slack
    springs = []
    for k in range(9):
        bpy.ops.mesh.primitive_cube_add(size=1); o = put(bpy.context.object, M["iron"]); o.parent = plat
        springs.append(o)
    rope_lo = Rope(M["hemp"], 0, 0, 0.022); rope_hi = Rope(M["hemp"], 0, 0, 0.022)
    cutz = 6.0
    def spring_set(k):
        h = 0.32 * (1 - k) + 0.02; half = 1.06 + 0.12 * k
        pts = [(half * (2 * i / 8 - 1), 0, 2.07 + h * (1 - (2 * i / 8 - 1) ** 2)) for i in range(9)]
        for o, (p, q) in zip(springs, zip(pts, pts[1:] + [pts[-1]])):
            d = Vector(q) - Vector(p)
            if d.length < 1e-6:
                o.scale = (0.001,) * 3; continue
            o.location = (Vector(p) + Vector(q)) / 2; o.scale = (d.length + 0.02, 0.08, 0.035)
            o.rotation_euler = (0, -math.atan2(d.z, d.x), 0)
        return 2.07 + h
    tc = 0.3
    def up(t):
        k = smooth(tc, tc + 0.05, t)
        drop = 0.16 * smooth(tc, tc + 0.07, t) - 0.02 * math.exp(-max(0, t - tc - 0.07) * 20) * math.sin(max(0, t - tc - 0.07) * 60)
        z = zp - drop; plat.location.z = z
        top = spring_set(k) + z
        if t < tc:
            rope_lo.set(top, 7.7); rope_hi.set(0, 0)
        else:
            u = (t - tc) * 4.0
            rope_lo.set(top, cutz - 0.05 - 0.45 * min(1.0, u))
            rope_hi.set(cutz + 0.05 + 0.5 * min(1.0, u), 7.7)
            rope_hi.o.rotation_euler = (-0.12 * min(1, u), 0, 0)
            rope_lo.o.rotation_euler = (0.25 * min(1, u), 0, 0)
        kk = smooth(0, 1, t)
        camera((-2.3 + 0.5 * kk, -6.4 + 0.6 * kk, 1.5), (0.0, 0.0, 3.75), 30)
    return up


def s9():
    """Atak jaaye, to alarm dabaiye, darwaza mat kholiye. Aap lift lete hain, ya seedhiyan?  -- into the car, the bell button"""
    M = mats(); sky_strength(0.02)
    shaft(M, PIT, 6.0, bands=False, lamps=()); lobby(M, ceiling=True, landing_open=1.0)
    lift = Lift(M, 0.0, inside=True); P = lift.P; car_open(P, 1.0)
    point((0, -3.0, 2.6), 20, (1.0, 0.93, 0.85), 0.5)
    def up(t):
        strength(P["alarm"], 1.0 + 4.0 * smooth(0.25, 0.4, t) * (0.75 + 0.25 * math.sin(t * 24)))
        k = smooth(0, 1, t)
        camera((-0.1 - 0.15 * k, -3.9 + 2.45 * k, 1.6 - 0.2 * k), (0.2 + 0.52 * k, -0.2 - 0.05 * k, 1.25 - 0.1 * k), 30 + 8 * k)
    return up


# ------------------------------------------------------------------ three more scenes (13 in all)

def n1():
    """Rassi ke doosre sire par bhaari counterweight latka hota hai, taraazu ki tarah.  -- side cut: car up, weight down"""
    M = mats()
    shaft(M, 4.0, 17.0, bands=False, lamps=(6, 9, 12), mass=False, left=False); gov_ropes(M, 4.0, 17.0)
    box(M["cut"], (3.0, 1.5, 13.0), (0.15, 2.05, 10.5), bevel=0)                         # building behind the shaft
    box(M["cut"], (3.0, 1.5, 13.0), (0.15, -1.95, 10.5), bevel=0)                        # and in front of it
    lift = Lift(M, 7.6)
    light("AREA", (-4.0, -1.5, 12.5), 160, (0.9, 0.93, 1.0), 3.0, look=(0, 0.3, 10))
    light("AREA", (-3.0, 2.5, 8.0), 60, (1.0, 0.88, 0.7), 2.0, look=(0, 0.5, 10))
    cg = glow((1.0, 0.7, 0.15), 0.0)
    for k in range(18):                                                                 # hazard stripes on the weight
        o = box(cg if k % 2 == 0 else M["black"], (0.012, 0.172, 0.15), (-0.616, CWY, 0.075 + 0.15 * k), bevel=0)
        o.parent = lift.cw; o.location = (-0.616, CWY, 0.075 + 0.15 * k)
    def up(t):
        lift.set(7.6 + 2.6 * smooth(0.0, 1.0, t))
        strength(cg, 0.4 + 1.2 * smooth(0.15, 0.35, t))
        camera((-3.4, 0.42, 9.8 + 0.6 * t), (0.0, 0.42, 9.9 + 0.6 * t), 27)
    return up


def n2():
    """Iski alag rassi lift se bandhi hai, to lift jitni tez, ye utna tez.  -- the clamp on the car holds the governor rope"""
    M = mats(); z0 = 9.0
    shaft(M, 6.0, MRZ - 0.3, bands=False, lamps=(9, 12, 15)); lift = Lift(M, z0); P = lift.P
    strands = [Rope(M["rope"], GX - GR, GY, 0.0055), Rope(M["rope"], GX + GR, GY, 0.0055)]
    for r in strands:
        r.set(6.0, MRZ)
    mk = glow((1.0, 0.8, 0.1), 2.5)
    marks = []
    for side in (0, 1):
        for k in range(14):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.009, depth=0.06, vertices=12)
            marks.append((put(bpy.context.object, mk), side, k))
    light("AREA", (0.0, -3.0, z0 + 5.0), 90, (0.9, 0.93, 1.0), 2.5, look=(0.9, -0.86, z0 + 4.0))
    ring = glow((0.3, 0.8, 1.0), 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.006, location=(GX - GR, -0.86, 3.03),
                                     rotation=(math.pi / 2, 0, 0))
    rg = put(bpy.context.object, ring); rg.parent = P["root"]
    def up(t):
        d = 4.0 * t * 1.0                                  # the car goes up at 1 m/s
        lift.set(z0 + d)
        for o, side, k in marks:
            if side == 0:
                z = z0 + 3.03 + 0.9 * (k - 3) + d          # tied to the car: goes up with it
            else:
                z = z0 + 3.03 + ((0.9 * k - d) % 12.6) - 3.0   # the other strand comes down
            o.location = (GX - GR if side == 0 else GX + GR, GY, z)
        strength(ring, 4.0 * smooth(0.1, 0.25, t))
        k = smooth(0, 1, t)
        camera((0.35, -1.75, z0 + d + 2.75), (0.92, -0.86, z0 + d + 3.35 + 0.5 * k), 28)
    return up


def n3():
    """Sabse neeche spring wale buffer bhi hote hain, agar lift neeche tak chali jaaye.  -- the pit: car settles on springs"""
    M = mats()
    shaft(M, PIT, 6.0, bands=False, lamps=(0,), pit=False); gov_ropes(M, PIT, 6.0)
    box(M["conc"], (8.0, 9.0, 0.3), (0, -3.0, PIT - 0.15), bevel=0)
    box(M["cut"], (8.0, 0.3, 1.2), (0, -6.0, PIT + 0.45), bevel=0)
    lift = Lift(M, 0.6)
    bufs = []
    for x in (-0.4, 0.4):
        cyl(M["red"], 0.12, 0.08, (x, 0, PIT + 0.04), v=24, bevel=0.01)
        root = empty("buf", (x, 0, PIT + 0.08)); objs = spring(M["steel"], (x, 0, PIT + 0.08), 0.08, 0.5, 6, 0.012)
        for o in objs:
            o.parent = root; o.location = (0, 0, o.location.z - (PIT + 0.08))
        top = cyl(M["red"], 0.1, 0.03, (x, 0, PIT + 0.6), v=24, bevel=0.005)
        bufs.append((root, top))
    cyl(M["red"], 0.12, 0.08, (0, CWY, PIT + 0.04), v=24, bevel=0.01)
    spring(M["steel"], (0, CWY, PIT + 0.08), 0.08, 0.45, 6, 0.012)
    cyl(M["steel"], GR, 0.04, (GX, GY, PIT + 0.45), (math.pi / 2, 0, 0), v=32, bevel=0.005)
    box(M["iron"], (0.5, 0.05, 0.05), (GX - 0.2, GY + 0.05, PIT + 0.45), bevel=0.01)
    box(M["lamp"], (0.22, 0.05, 0.07), (-0.9, YB - 0.03, PIT + 1.0), bevel=0.01)
    point((-0.9, YB - 0.2, PIT + 1.0), 6)
    light("AREA", (-1.5, -3.5, 1.0), 70, (0.9, 0.93, 1.0), 2.5, look=(0, 0, PIT + 0.4))
    contact = PIT + 0.615 + 0.39                       # car floor height when the plank touches the buffers
    def up(t):
        k = smooth(0.0, 0.62, t)
        zc = 0.6 + (contact - 0.6) * k
        sq = 0.09 * smooth(0.58, 0.74, t) - 0.015 * math.exp(-max(0, t - 0.74) * 15) * math.sin(max(0, t - 0.74) * 50)
        zc -= sq
        lift.set(zc)
        for root, top in bufs:
            f = (0.5 - sq) / 0.5
            root.scale = (1, 1, f); top.location.z = PIT + 0.08 + 0.5 * f + 0.015
        camera((-0.75, -1.9, PIT + 1.05), (0.05, 0.0, PIT + 0.3), 24)
    return up


run([s0, s1, s2, s3, n1, s4, s5, n2, s6, s7, n3, s8, s9], world=world)
