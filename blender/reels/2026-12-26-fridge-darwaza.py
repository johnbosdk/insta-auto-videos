"""26 Dec 2026 (20:30) reel: why does a fridge door not open again right after you shut it? (the room's warm air
that came in is cooled and its push on the door drops a little; the outside air presses the door, about 7 tonnes on
its sealed area, and a fall of one part in a thousand inside is a 7 kg difference; the magnetic rubber seal keeps new
air out, a little leaks in and within a minute the door opens easily)
One scene per run:  python blender/reels/2026-12-26-fridge-darwaza.py SCENE stills|full OUTDIR
Thirteen scenes (run order at the bottom). Everything is modelled here: an Indian kitchen corner (tiled floor, tiled
backsplash, granite counter with laminate cabinets, a window with a grill, a tube light, a wall clock, a switchboard,
a gas stove with a pressure cooker, steel glasses, iron 5 kg and 2 kg weights) and a single-door fridge on its stand
(freezer box, glass shelves, crisper, door bins with bottles and eggs, a magnetic rubber seal). Air is shown as small
glowing dots: orange for warm room air, blue for cold air. No outside assets. Units: 1 = 1 m."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *

TAU = 2 * math.pi
WARM = (1.0, 0.40, 0.07)            # warm room air
COLD = (0.22, 0.62, 1.0)            # cold air
PUSH = (1.0, 0.26, 0.02)            # outside air's push (arrows)
INPUSH = (0.25, 0.70, 1.0)          # inside air's push

# the fridge (single door, hinge on the right; its front faces -y)
FW, FD, FH, Z0, T = 0.58, 0.62, 1.30, 0.08, 0.045
YF = -FD / 2                        # cabinet front face
CX = FW / 2 - T                     # cavity half-width
CZ0, CZ1 = Z0 + T, Z0 + FH - T      # cavity floor and roof
CY1 = FD / 2 - T                    # cavity back
DX0, DX1, DZ0, DZ1, DT = -0.28, 0.28, 0.09, 1.37, 0.05
DZC = (DZ0 + DZ1) / 2
GY = YF - 0.008                     # seal centre (16 mm thick, between door and cabinet)
YI = YF - 0.016                     # door's inner face
YO = YI - DT                        # door's outer face
GW, GH = 0.535, 1.255               # seal loop: 0.67 m2 sealed, about 7 tonnes of air pressing on it
HINGE = (DX1, YI - DT / 2, 0.0)


# ------------------------------------------------------------------ helpers

def link(o):
    bpy.context.collection.objects.link(o); return o


def lamp(kind, loc, power, color=(1, 1, 1), size=1.0, look=None, radius=0.05, size_y=None):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color
    if kind == "AREA":
        l.size = size
        if size_y: l.shape = "RECTANGLE"; l.size_y = size_y
    if kind in ("POINT", "SPOT"): l.shadow_soft_size = radius
    o = link(bpy.data.objects.new("l", l)); o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def cam(loc, look, lens, fstop=None):
    camera(loc, look, lens, fstop)
    bpy.context.scene.camera.data.clip_start = 0.01


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def ball(m, r, loc, sub=3, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16, location=loc)
    o = put(bpy.context.object, m); o.scale = scale
    for p in o.data.polygons: p.use_smooth = True
    return o


def tube(m, a, b, r, v=20, shadow=True):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(m, r, d.length, (a + b) / 2, v=v, bevel=0); o.visible_shadow = shadow
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    for p in o.data.polygons: p.use_smooth = True
    return o


def cone(m, r1, r2, h, loc, rot=(0, 0, 0), v=40):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot, vertices=v)
    o = put(bpy.context.object, m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def ring(m, R, r, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=10)
    o = put(bpy.context.object, m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def smoothed(o):
    for p in o.data.polygons: p.use_smooth = True
    return o


FRONT = (math.pi / 2, 0, 0)          # text facing -y (the front cameras)
SIDE = (math.pi / 2, 0, -math.pi / 2)  # text facing -x (the cut-open side cameras)


def label(text, loc, size, m, rot=FRONT):
    c = bpy.data.curves.new("txt", "FONT"); c.body = text; c.size = size; c.extrude = size * 0.04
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
                bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=length)
                bmesh.ops.translate(bm, vec=(0, 0, -length / 2 + hl * 0.1), verts=bm.verts)
            else:
                bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r * 2.3, radius2=0, depth=hl)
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


def bump(x):
    return math.sin(math.pi * x) ** 0.6 if 0 < x < 1 else 0.0


# ------------------------------------------------------------------ materials

def tiles(name, c1, c2, mortar, size, axes="xy", rough=0.25, gloss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = gloss
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sep.inputs[0])
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    L(sep.outputs[axes[0].upper()], com.inputs[0]); L(sep.outputs[axes[1].upper()], com.inputs[1])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
    br.inputs["Scale"].default_value = 1.0 / size
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    L(com.outputs[0], br.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 6
    L(geo.outputs["Position"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["Factor"].default_value = 0.12
    L(br.outputs["Color"], mix.inputs[6]); L(nz.outputs["Color"], mix.inputs[7])
    L(mix.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.002
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L(br.outputs["Fac"], inv.inputs[1]); L(inv.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def clear(name, tint=(0.9, 0.95, 1.0), rough=0.04, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = rough; b.inputs["IOR"].default_value = ior
    return m


def air_mat():
    """Glowing dot whose colour comes from the object's colour (set per frame)."""
    m = bpy.data.materials.new("air"); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    oi = nt.nodes.new("ShaderNodeObjectInfo"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.8
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(oi.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def mats():
    M = {}
    M["paint"] = mat("paint", (0.28, 0.025, 0.035), (0.34, 0.04, 0.05), scale=3, rough=0.22, coat=0.9)
    M["liner"] = mat("liner", (0.86, 0.87, 0.86), (0.80, 0.82, 0.82), scale=30, rough=0.3)
    M["rubber"] = mat("rubber", (0.50, 0.51, 0.50), (0.44, 0.45, 0.45), scale=80, rough=0.55)
    M["magnet"] = mat("magnet", (0.05, 0.05, 0.06), rough=0.4, metal=0.3)
    M["chrome"] = mat("chrome", (0.82, 0.82, 0.84), rough=0.12, metal=1.0)
    M["steel"] = mat("steel", (0.62, 0.62, 0.64), (0.72, 0.72, 0.74), scale=90, rough=0.24, metal=1.0)
    M["frost"] = mat("frost", (0.70, 0.73, 0.76), (0.93, 0.95, 0.97), scale=55, rough=0.55, metal=0.4, bump=0.5, bscale=180)
    M["grey"] = mat("grey", (0.16, 0.16, 0.17), rough=0.5)
    M["glass"] = clear("glass", (0.82, 0.95, 0.90), 0.03)
    M["plastic"] = clear("plastic", (0.85, 0.93, 1.0), 0.12, 1.4)
    M["flap"] = clear("flap", (0.75, 0.78, 0.82), 0.25, 1.4)
    M["capblue"] = mat("capblue", (0.02, 0.12, 0.55), rough=0.35)
    M["caporange"] = mat("caporange", (0.85, 0.30, 0.02), rough=0.35)
    M["tomato"] = mat("tomato", (0.50, 0.03, 0.015), (0.62, 0.07, 0.02), scale=12, rough=0.25, coat=0.6)
    M["capsicum"] = mat("capsicum", (0.04, 0.24, 0.03), (0.07, 0.32, 0.04), scale=10, rough=0.22, coat=0.6)
    M["lemon"] = mat("lemon", (0.72, 0.62, 0.04), (0.80, 0.70, 0.08), scale=40, rough=0.4, bump=0.3, bscale=300)
    M["carrot"] = mat("carrot", (0.75, 0.22, 0.02), rough=0.45, bump=0.3, bscale=200)
    M["egg"] = mat("egg", (0.80, 0.64, 0.46), (0.86, 0.72, 0.55), scale=30, rough=0.6)
    M["curd"] = mat("curd", (0.88, 0.87, 0.82), rough=0.25, coat=0.5)
    M["balloon"] = mat("balloon", (0.62, 0.03, 0.03), rough=0.22, coat=0.7)
    M["floor"] = tiles("floor", (0.42, 0.38, 0.33), (0.36, 0.33, 0.29), (0.2, 0.19, 0.17), 0.45, "xy", 0.22, 0.3)
    M["tile"] = tiles("tile", (0.86, 0.86, 0.84), (0.82, 0.83, 0.82), (0.55, 0.54, 0.52), 0.2, "xz", 0.12, 0.5)
    M["wall"] = mat("wall", (0.60, 0.48, 0.34), (0.56, 0.45, 0.32), scale=5, rough=0.85, bump=0.15, bscale=220)
    M["ceil"] = mat("ceil", (0.85, 0.84, 0.80), rough=0.9)
    M["granite"] = mat("granite", (0.025, 0.025, 0.03), (0.22, 0.20, 0.20), scale=260, rough=0.15, coat=0.4)
    M["wood"] = mat("wood", (0.30, 0.15, 0.07), (0.42, 0.24, 0.11), scale=14, rough=0.42, coat=0.2)
    M["frame"] = mat("frame", (0.86, 0.85, 0.80), rough=0.4)
    M["iron"] = mat("iron", (0.07, 0.07, 0.075), (0.20, 0.11, 0.06), scale=45, rough=0.7, metal=0.6, bump=0.6, bscale=140)
    M["ironmark"] = mat("ironmark", (0.55, 0.55, 0.52), rough=0.5, metal=0.5)
    M["black"] = mat("black", (0.02, 0.02, 0.022), rough=0.28, coat=0.3)
    M["switch"] = mat("switch", (0.88, 0.88, 0.86), rough=0.3)
    M["clockface"] = mat("clockface", (0.92, 0.91, 0.88), rough=0.4)
    M["red"] = mat("red", (0.7, 0.03, 0.02), rough=0.4)
    M["sky"] = glow((0.78, 0.88, 1.0), 2.2)
    M["tubelight"] = glow((1.0, 0.98, 0.95), 14)
    M["lamp"] = glow((1.0, 0.97, 0.92), 10)
    M["led"] = glow((1.0, 0.08, 0.02), 6)
    M["push"] = glow(PUSH, 1.6)
    M["inpush"] = glow(INPUSH, 1.6)
    M["txtw"] = glow((1, 1, 1), 2.5)
    M["txto"] = glow((1.0, 0.32, 0.03), 1.8)
    M["txtb"] = glow((0.35, 0.75, 1.0), 1.8)
    M["ringg"] = glow((1, 1, 1), 3)
    M["strain"] = glow((1.0, 0.08, 0.03), 0.0)
    M["air"] = air_mat()
    xr = bpy.data.materials.new("xray"); xr.use_nodes = True
    b = xr.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.87, 0.87, 1); b.inputs["Transmission Weight"].default_value = 0.6
    b.inputs["Roughness"].default_value = 0.3; b.inputs["IOR"].default_value = 1.3
    M["xray"] = xr
    return M


# ------------------------------------------------------------------ the kitchen

def kitchen(M, counter=True):
    box(M["floor"], (7, 7, 0.1), (-0.5, -2.2, -0.05), bevel=0)
    box(M["ceil"], (7, 7, 0.1), (-0.5, -2.2, 2.95), bevel=0)
    WY = 0.47                                            # back wall's centre plane (its face at y = 0.42)
    # back wall with a window opening (x -1.95..-1.05, z 1.2..2.0)
    box(M["wall"], (1.6, 0.1, 3.0), (-2.75, WY, 1.5), bevel=0)
    box(M["wall"], (3.0, 0.1, 3.0), (0.45, WY, 1.5), bevel=0)
    box(M["wall"], (0.9, 0.1, 1.2), (-1.5, WY, 0.6), bevel=0)
    box(M["wall"], (0.9, 0.1, 0.95), (-1.5, WY, 2.475), bevel=0)
    box(M["wall"], (0.1, 7, 3.0), (1.45, -2.2, 1.5), bevel=0)  # right wall
    box(M["wall"], (0.1, 7, 3.0), (-3.5, -2.2, 1.5), bevel=0)  # left wall
    box(M["wall"], (7, 0.1, 3.0), (-0.5, -5.0, 1.5), bevel=0)  # wall behind the cameras
    # window: frame, grill, sky and daylight
    for x in (-1.97, -1.03):
        box(M["frame"], (0.05, 0.14, 0.86), (x, 0.42, 1.6), bevel=0.005)
    for z in (1.18, 2.02):
        box(M["frame"], (0.99, 0.14, 0.05), (-1.5, 0.42, z), bevel=0.005)
    box(M["frame"], (0.99, 0.16, 0.03), (-1.5, 0.36, 1.165), bevel=0.005)     # sill
    for k in range(7):
        tube(M["black"], (-1.86 + k * 0.12, 0.47, 1.2), (-1.86 + k * 0.12, 0.47, 2.0), 0.006)
    box(M["sky"], (1.6, 0.02, 1.4), (-1.5, 1.2, 1.6), bevel=0)
    for x in (-2.4, -0.7):                                # a neighbour's wall far outside, faint
        box(M["wall"], (0.6, 0.4, 3.0), (x, 1.0, 1.0), bevel=0)
    lamp("AREA", (-1.5, 0.75, 1.7), 220, (1.0, 0.95, 0.86), 0.8, look=(-0.9, -0.8, 0.7), size_y=0.7)
    box(M["tile"], (2.06, 0.02, 0.38), (-1.38, 0.41, 0.99), bevel=0)
    lamp("AREA", (-0.55, 0.1, 2.55), 160, (1.0, 0.98, 0.94), 1.2, look=(-0.4, -0.6, 0.6), size_y=0.4)
    lamp("AREA", (0.6, -2.4, 2.0), 90, (1.0, 0.96, 0.9), 2.0, look=(0, -0.3, 0.8))     # soft fill from the room
    tube(M["tubelight"], (-1.0, 0.39, 2.4), (-0.1, 0.39, 2.4), 0.014, shadow=False)
    box(M["frame"], (0.95, 0.03, 0.04), (-0.55, 0.405, 2.4), bevel=0.005)
    walldeco(M)
    if not counter:                                       # cut-open scenes: the counter would hide the cut
        return
    # counter left of the fridge: cabinets, granite top
    box(M["wood"], (2.0, 0.58, 0.78), (-1.37, 0.12, 0.41), bevel=0.006)
    box(M["black"], (2.0, 0.5, 0.08), (-1.37, 0.16, 0.04), bevel=0)            # plinth
    for k in range(4):
        x = -2.27 + k * 0.5
        box(M["black"], (0.006, 0.01, 0.74), (x + 0.25, -0.17, 0.43), bevel=0)  # door gaps
        tube(M["steel"], (x + 0.2, -0.19, 0.62), (x + 0.2, -0.19, 0.74), 0.007)
    box(M["granite"], (2.06, 0.64, 0.035), (-1.38, 0.1, 0.8175), bevel=0.008)

    # gas stove with a pressure cooker, steel glasses, a jug
    box(M["black"], (0.66, 0.36, 0.07), (-1.8, 0.12, 0.87), bevel=0.01)
    for x in (-1.96, -1.64):
        cyl(M["steel"], 0.06, 0.02, (x, 0.12, 0.915), bevel=0.004)
        cyl(M["black"], 0.012, 0.03, (x, -0.06, 0.86), rot=(math.pi / 2, 0, 0), bevel=0.003)
    cyl(M["steel"], 0.11, 0.17, (-1.96, 0.12, 1.01), v=48, bevel=0.01)
    cyl(M["steel"], 0.095, 0.02, (-1.96, 0.12, 1.1), v=48, bevel=0.006)
    tube(M["black"], (-1.86, 0.12, 1.105), (-1.62, 0.12, 1.11), 0.012)
    cyl(M["black"], 0.012, 0.04, (-1.96, 0.12, 1.13), bevel=0.003)
    for k, (x, y) in enumerate(((-1.2, 0.18), (-1.12, 0.25), (-1.05, 0.15))):
        cone(M["steel"], 0.032, 0.038, 0.11, (x, y, 0.89))
    cone(M["steel"], 0.07, 0.05, 0.2, (-1.35, 0.25, 0.935))


def walldeco(M):
    """Wall clock (its hands are made per scene) and the switchboard right of the fridge."""
    ring(M["black"], 0.13, 0.012, (-0.72, 0.405, 1.85), rot=(math.pi / 2, 0, 0))
    cyl(M["clockface"], 0.128, 0.012, (-0.72, 0.414, 1.85), rot=(math.pi / 2, 0, 0), bevel=0.002)
    for k in range(12):
        a = k * TAU / 12
        box(M["black"], (0.006, 0.004, 0.022 if k % 3 == 0 else 0.012),
            (-0.72 + 0.105 * math.sin(a), 0.405, 1.85 + 0.105 * math.cos(a)), rot=(0, a, 0), bevel=0)
    box(M["switch"], (0.22, 0.03, 0.12), (0.55, 0.405, 1.05), bevel=0.006)
    for k in range(3):
        box(M["switch"], (0.03, 0.012, 0.045), (0.48 + k * 0.05, 0.385, 1.06), bevel=0.003)
    box(M["led"], (0.01, 0.006, 0.01), (0.63, 0.388, 1.06), bevel=0)
    tube(M["black"], (0.55, 0.40, 0.99), (0.30, 0.38, 0.30), 0.006)


def clock_hands(M):
    c = Vector((-0.72, 0.398, 1.85)); hands = []
    for length, w, m, a in ((0.065, 0.008, M["black"], 2.3), (0.1, 0.006, M["black"], 0.3), (0.11, 0.0025, M["red"], 0.0)):
        p = bpy.data.objects.new("pivot", None); link(p); p.location = c; p.rotation_euler = (0, a, 0)
        h = box(m, (w, 0.002, length), (c.x, c.y - 0.003 * len(hands), c.z + length / 2 - 0.015), bevel=0)
        h.parent = p; h.location = Vector(h.location) - c
        hands.append(p)
    cyl(M["red"], 0.008, 0.004, (c.x, c.y - 0.01, c.z), rot=(math.pi / 2, 0, 0), bevel=0)
    return hands


def weights(M):
    """Iron weights on the counter, 5 kg and 2 kg, like a vegetable seller's."""
    for x, r, h, txt in ((-0.62, 0.075, 0.075, "5 KG"), (-0.45, 0.055, 0.055, "2 KG")):
        o = cyl(M["iron"], r, h, (x, -0.02, 0.835 + h / 2), rot=(0, 0, math.pi / 6), v=6, bevel=0.004)
        ring(M["iron"], r * 0.38, r * 0.09, (x, -0.02, 0.835 + h + r * 0.3), rot=(math.pi / 2, 0, 0))
        label(txt, (x, -0.02 - r * 0.87 - 0.002, 0.835 + h / 2), r * 0.36, M["ironmark"])


# ------------------------------------------------------------------ the fridge

class Fridge:
    def __init__(self, M, cut=False, balloon=False):
        self.M = M
        P, Lm = M["paint"], M["liner"]
        # stand and cabinet walls (outer paint, white liner inside)
        box(M["grey"], (FW + 0.04, FD + 0.04, Z0), (0, 0, Z0 / 2), bevel=0.01)
        walls = [((T, FD, FH), (FW / 2 - T / 2, 0, Z0 + FH / 2)),
                 ((FW, FD, T), (0, 0, Z0 + T / 2)), ((FW, FD, T), (0, 0, Z0 + FH - T / 2)),
                 ((FW, T, FH), (0, FD / 2 - T / 2, Z0 + FH / 2))]
        if not cut:
            walls.append(((T, FD, FH), (-FW / 2 + T / 2, 0, Z0 + FH / 2)))
        for s, l in walls:
            box(P, s, l, bevel=0.012)
        lin = [((0.006, FD - T, FH - 2 * T), (CX - 0.003, -T / 2 + 0.0, Z0 + FH / 2)),
               ((2 * CX, FD - T, 0.006), (0, -T / 2, CZ0 + 0.003)), ((2 * CX, FD - T, 0.006), (0, -T / 2, CZ1 - 0.003)),
               ((2 * CX, 0.006, FH - 2 * T), (0, CY1 - 0.003, Z0 + FH / 2))]
        if not cut:
            lin.append(((0.006, FD - T, FH - 2 * T), (-CX + 0.003, -T / 2, Z0 + FH / 2)))
        for s, l in lin:
            box(Lm, s, l, bevel=0)
        if cut:                                            # the cut edge: foam between paint and liner
            foam = mat("foam", (0.78, 0.66, 0.32), (0.70, 0.57, 0.26), scale=220, rough=0.9)
            for s, l in (((0.002, FD, T), (-FW / 2, 0, Z0 + T / 2)), ((0.002, FD, T), (-FW / 2, 0, Z0 + FH - T / 2)),
                         ((0.002, T, FH), (-FW / 2, FD / 2 - T / 2, Z0 + FH / 2))):
                box(foam, s, l, bevel=0)
        self.cavity()
        self.freezer(cut, balloon)
        self.door()

    def cavity(self):
        M = self.M
        for z in (0.40, 0.72):
            box(M["glass"], (2 * CX - 0.004, 0.43, 0.006), (0, 0.04, z), bevel=0)
            box(M["liner"], (2 * CX - 0.004, 0.014, 0.018), (0, -0.18, z), bevel=0.003)
        # crisper with vegetables
        box(M["plastic"], (2 * CX - 0.02, 0.40, 0.006), (0, 0.04, CZ0 + 0.01), bevel=0)
        box(M["plastic"], (2 * CX - 0.02, 0.006, 0.2), (0, -0.16, CZ0 + 0.11), bevel=0)
        rnd = random.Random(4)
        for k in range(7):
            x, y = -0.18 + k * 0.06, 0.0 + rnd.uniform(-0.1, 0.12)
            if k % 2:
                ball(M["capsicum"], 0.042, (x, y, CZ0 + 0.055), scale=(1, 1, 1.1))
            else:
                ball(M["tomato"], 0.036, (x, y, CZ0 + 0.048), scale=(1, 1, 0.85))
        for k in range(3):
            cone(M["carrot"], 0.016, 0.003, 0.17, (-0.12 + k * 0.1, 0.17, CZ0 + 0.04), rot=(math.pi / 2, 0, 0.2 * k))
        # middle shelf: a steel bowl of tomatoes, lemons, a covered steel pot
        cone(M["steel"], 0.05, 0.085, 0.07, (-0.12, 0.0, 0.44), v=48)
        for k in range(5):
            a = k * TAU / 5
            ball(M["tomato"], 0.032, (-0.12 + 0.035 * math.cos(a), 0.035 * math.sin(a), 0.475), scale=(1, 1, 0.85))
        for k in range(4):
            ball(M["lemon"], 0.022, (0.04 + 0.03 * (k % 2), 0.12 - 0.04 * (k // 2), 0.425), scale=(1.15, 1, 1))
        cyl(M["steel"], 0.075, 0.11, (0.14, -0.02, 0.46), v=48, bevel=0.008)
        cyl(M["steel"], 0.078, 0.01, (0.14, -0.02, 0.52), v=48, bevel=0.004)
        # top shelf: two steel dabbas, a curd bowl
        cyl(M["steel"], 0.065, 0.09, (-0.13, 0.05, 0.77), v=48, bevel=0.008)
        cyl(M["steel"], 0.065, 0.09, (-0.13, 0.05, 0.865), v=48, bevel=0.008)
        cone(M["curd"], 0.045, 0.07, 0.065, (0.1, 0.02, 0.755), v=48)
        cyl(M["steel"], 0.075, 0.006, (0.1, 0.02, 0.79), v=48, bevel=0.002)
        # lamp at the top right
        box(M["lamp"], (0.06, 0.04, 0.012), (CX - 0.05, -0.12, 1.06), bevel=0.004)
        lamp("POINT", (0.12, -0.12, 1.0), 9, (0.95, 0.97, 1.0), radius=0.06)

    def freezer(self, cut, balloon):
        M = self.M; x0, x1, z0, z1, y0, y1 = -0.21, 0.21, 1.10, CZ1 - 0.005, -0.17, 0.24
        th = 0.008
        parts = [((x1 - x0, y1 - y0, th), ((x0 + x1) / 2, (y0 + y1) / 2, z0)),
                 ((x1 - x0, th, z1 - z0), ((x0 + x1) / 2, y1, (z0 + z1) / 2)),
                 ((th, y1 - y0, z1 - z0), (x1, (y0 + y1) / 2, (z0 + z1) / 2))]
        if not cut:
            parts.append(((th, y1 - y0, z1 - z0), (x0, (y0 + y1) / 2, (z0 + z1) / 2)))
        for s, l in parts:
            box(M["frost"], s, l, bevel=0.002)
        box(M["liner"], (2 * CX - 0.004, 0.40, 0.006), (0, 0.04, z0 - 0.03), bevel=0)   # drip tray
        # its flap, hinged at the top
        self.flap = bpy.data.objects.new("flap", None); link(self.flap); self.flap.location = (0, y0, z1)
        f = box(M["flap"], (x1 - x0, 0.006, z1 - z0 - 0.01), (0, y0, (z0 + z1) / 2), bevel=0.003)
        f.parent = self.flap; f.location = Vector(f.location) - Vector(self.flap.location)
        self.balloon = self.gauge = None
        if balloon:
            r = 0.07
            self.balloon = ball(M["balloon"], r, (0.02, 0.04, z0 + 0.006 + r * 1.08), scale=(1, 1, 1.08))
            cone(M["balloon"], 0.006, 0.012, 0.016, (0.02, 0.04, z0 + 0.01))
            self.r0 = r
            self.gauge = ring(M["ringg"], r + 0.002, 0.0012, (0.02, 0.04, z0 + 0.006 + r * 1.08), rot=(0, math.pi / 2, 0))
            self.gauge.scale = (1.08, 1, 1)            # its local x is the world's z after the turn
        else:
            cyl(M["frost"], 0.05, 0.08, (-0.1, 0.05, z0 + 0.045), v=32, bevel=0.005)
            box(M["frost"], (0.14, 0.1, 0.04), (0.08, 0.06, z0 + 0.025), bevel=0.01)

    def door(self):
        M = self.M
        self.hinge = h = bpy.data.objects.new("hinge", None); link(h); h.location = HINGE
        objs = []
        objs.append(box(M["paint"], (DX1 - DX0, DT, DZ1 - DZ0), (0, (YI + YO) / 2, DZC), bevel=0.016))
        objs.append(box(M["chrome"], (DX1 - DX0 - 0.04, 0.004, 0.012), (0, YO - 0.001, DZ1 - 0.05), bevel=0.002))
        # handle on the left edge
        hx = DX0 + 0.035
        objs.append(box(M["chrome"], (0.022, 0.026, 0.34), (hx, YO - 0.042, DZC + 0.12), bevel=0.008))
        self.mounts = []
        for z in (DZC - 0.03, DZC + 0.27):
            objs.append(box(M["chrome"], (0.02, 0.032, 0.03), (hx, YO - 0.016, z), bevel=0.006))
            s = box(M["strain"], (0.03, 0.006, 0.04), (hx, YO - 0.002, z), bevel=0.004); self.mounts.append(s); objs.append(s)
        # inner liner, bins with bottles, egg rack
        objs.append(box(M["liner"], (0.48, 0.02, 1.16), (0, YI + 0.01, DZC), bevel=0.01))
        for zb in (0.30, 0.62, 0.98):
            objs.append(box(M["liner"], (0.44, 0.09, 0.008), (0, YI + 0.065, zb), bevel=0.002))
            objs.append(box(M["plastic"], (0.44, 0.006, 0.07), (0, YI + 0.108, zb + 0.035), bevel=0.002))
            for k in range(4 if zb < 0.9 else 0):
                x = -0.16 + k * 0.105
                m = M["plastic"] if k % 2 == 0 else M["glass"]
                hb = 0.25 if zb < 0.5 else 0.2
                objs.append(cyl(m, 0.034, hb, (x, YI + 0.065, zb + 0.005 + hb / 2), v=32, bevel=0.012))
                objs.append(cyl(M["capblue"] if k % 2 == 0 else M["caporange"], 0.015, 0.03,
                                (x, YI + 0.065, zb + hb + 0.02), v=20, bevel=0.003))
        objs.append(box(M["liner"], (0.40, 0.08, 0.02), (0, YI + 0.06, 1.14), bevel=0.004))
        for k in range(6):
            objs.append(ball(M["egg"], 0.021, (-0.15 + k * 0.06, YI + 0.06, 1.175), scale=(1, 1, 1.3)))
        # the magnetic rubber seal: four runs with a magnet strip inside each
        self.seal, self.mag = [], []
        hw, hh = GW / 2, GH / 2
        for s, l in (((0.022, 0.016, GH), (-hw, GY, DZC)), ((0.022, 0.016, GH), (hw, GY, DZC)),
                     ((GW, 0.016, 0.022), (0, GY, DZC - hh)), ((GW, 0.016, 0.022), (0, GY, DZC + hh))):
            g = box(M["rubber"], s, l, bevel=0.006); self.seal.append(g); objs.append(g)
            ms = (s[0] * 0.6, 0.006, s[2] - 0.01) if s[0] < 0.1 else (s[0] - 0.01, 0.006, s[2] * 0.6)
            mg = box(M["magnet"], ms, (l[0], YF - 0.004, l[2]), bevel=0); self.mag.append(mg); objs.append(mg)
        self.strain_seal = box(M["strain"], (0.006, 0.004, GH - 0.1), (-hw - 0.012, GY, DZC), bevel=0)
        objs.append(self.strain_seal)
        for o in objs:
            o.parent = h; o.location = Vector(o.location) - Vector(HINGE)
        self.objs = objs

    def open(self, deg):
        self.hinge.rotation_euler = (0, 0, math.radians(deg))

    def lip(self):
        """World position of the door's free (left) edge, outer face, at its middle."""
        return self.hinge.matrix_world @ Vector((DX0 - DX1, YO - HINGE[1], DZC))


# ------------------------------------------------------------------ air

class Air:
    def __init__(self, M, n, seed, r=0.011):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        me = bpy.data.meshes.new("dot"); bm.to_mesh(me); bm.free(); me.materials.append(M["air"])
        rng = random.Random(seed)
        self.o, self.r = [], []
        for _ in range(n):
            o = link(bpy.data.objects.new("air", me)); o.visible_shadow = False
            self.o.append(o); self.r.append([rng.random() for _ in range(8)])

    def put(self, i, p, col, s=1.0):
        o = self.o[i]; o.location = p; o.color = (*col, 1)
        o.hide_render = s < 0.05; o.scale = (max(s, 0.01),) * 3

    def hide(self):
        for o in self.o: o.hide_render = True


def fade(u, a=0.08, b=0.85):
    return smooth(0, a, u) * (1 - smooth(b, 1, u))


def spill(r, u):
    """Cold air falling out over the bottom of the open fridge and spreading on the floor."""
    a, b, c, d = r[:4]
    p0 = Vector((-CX + 0.04 + a * (2 * CX - 0.08), -0.15 + b * 0.35, CZ0 + 0.04 + c * 0.4))
    p1 = Vector((p0.x * 0.95, YF - 0.03, CZ0 + 0.02 + 0.05 * c))
    p2 = Vector((p0.x * 1.15 + (d - 0.5) * 0.25, YF - 0.22, 0.035))
    p3 = Vector((p0.x * 2.0 + (a - 0.5) * 1.1, YF - 0.9 - 0.35 * b, 0.02 + 0.03 * d))
    if u < 0.35:
        k = smooth(0, 0.35, u); return p0.lerp(p1, k)
    if u < 0.55:
        k = (u - 0.35) / 0.2; q = p1.lerp(p2, k); q.z = p1.z + (p2.z - p1.z) * k * k; return q
    k = (u - 0.55) / 0.45; return p2.lerp(p3, 1 - (1 - k) ** 2)


def inflow(r, u):
    """Warm room air drifting in through the top of the open door and sinking inside."""
    a, b, c, d = r[:4]
    p0 = Vector((-0.55 + a * 0.85, -0.8 - 0.3 * b, 1.0 + c * 0.5))
    p1 = Vector((-0.2 + a * 0.4, YF + 0.02, 0.98 + c * 0.32))
    p2 = Vector((-0.19 + a * 0.38, 0.1 + 0.1 * d, 0.82 + 0.15 * c))
    p3 = Vector((-0.2 + a * 0.4, -0.02 + 0.15 * b, 0.48 + 0.2 * d))
    if u < 0.5:
        return p0.lerp(p1, smooth(0, 0.5, u))
    if u < 0.75:
        return p1.lerp(p2, (u - 0.5) / 0.25)
    return p2.lerp(p3, (u - 0.75) / 0.25)


def inside(r, t, amp):
    a, b, c, d, e, f, g, h = r
    base = Vector((-CX + 0.03 + a * (2 * CX - 0.06), -0.17 + b * 0.4, CZ0 + 0.03 + c * (1.08 - CZ0)))
    w = Vector((math.sin(TAU * (0.7 + d) * t * 1.6 + e * 9), math.sin(TAU * (0.6 + f) * t * 1.4 + g * 9),
                math.sin(TAU * (0.5 + h) * t * 1.5 + a * 9)))
    return base + w * amp


def outside(r, t, amp, y0=-0.42, depth=0.55):
    a, b, c, d, e, f, g, h = r
    base = Vector((DX0 + a * (DX1 - DX0), y0 - b * depth, DZ0 + 0.05 + c * (DZ1 - DZ0 - 0.1)))
    w = Vector((math.sin(TAU * (0.8 + d) * t * 1.7 + e * 9), math.sin(TAU * (0.7 + f) * t * 1.6 + g * 9),
                math.sin(TAU * (0.6 + h) * t * 1.8 + b * 9)))
    return base + w * amp


def world():
    sc = bpy.context.scene
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.42, 0.40, 0.37, 1); bg.inputs["Strength"].default_value = 0.35
    sc.view_settings.exposure = -1.1
    sc.use_nodes = True; ct = sc.node_tree
    for n in list(ct.nodes): ct.nodes.remove(n)
    rl = ct.nodes.new("CompositorNodeRLayers"); out = ct.nodes.new("CompositorNodeComposite")
    g = ct.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.quality = "HIGH"; g.threshold = 1.4; g.size = 6
    ct.links.new(rl.outputs["Image"], g.inputs["Image"]); ct.links.new(g.outputs["Image"], out.inputs["Image"])


def setup(cut=False, balloon=False, strain=False):
    M = mats(); kitchen(M, counter=not cut)
    F = Fridge(M, cut, balloon)
    for o in F.mounts + [F.strain_seal]:
        o.hide_render = not strain                      # the red strain marks are only for scene 1
    return M, F


# ------------------------------------------------------------------ the scenes

def s0():                       # hook: shut it, pull it again at once: the door is stuck
    M, F = setup()

    def up(t):
        ang = 48 * (1 - smooth(0.0, 0.32, t)) + 3.0 * bump((t - 0.5) / 0.14) + 2.2 * bump((t - 0.76) / 0.12)
        F.open(ang)
        k = smooth(0, 1, t)
        cam(lerp((-0.85, -1.9, 1.15), (-0.66, -1.62, 1.1), k), lerp((-0.05, -0.3, 0.6), (-0.08, -0.32, 0.64), k), 30)
    return up


def s1():                       # yanking it strains the rubber seal and the handle
    M, F = setup(strain=True)
    st = M["strain"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

    def up(t):
        p = max(bump((t - s) / 0.16) for s in (0.12, 0.42, 0.72))
        F.open(4.5 * p)
        st.default_value = 9 * p
        k = smooth(0, 1, t)
        cam(lerp((-0.78, -1.05, 1.02), (-0.66, -0.95, 0.98), k), lerp((-0.24, -0.36, 0.76), (-0.25, -0.35, 0.74), k), 34, 3.2)
    return up


def s2():                       # door open: the cold, heavy air falls out at the bottom
    M, F = setup(); F.open(82)
    air = Air(M, 170, 2)

    def up(t):
        for i, r in enumerate(air.r):
            u = (r[4] + t * 0.75) % 1
            air.put(i, spill(r, u), COLD, fade(u))
        k = smooth(0, 1, t)
        cam(lerp((-1.25, -1.75, 0.62), (-1.1, -1.55, 0.55), k), lerp((0.0, -0.45, 0.32), (0.0, -0.4, 0.3), k), 26)
    return up


def s3():                       # in its place the room's warm air fills in from the top
    M, F = setup(); F.open(82)
    cold, warm = Air(M, 90, 2), Air(M, 150, 5)

    def up(t):
        for i, r in enumerate(cold.r):
            u = (r[4] + t * 0.75) % 1
            cold.put(i, spill(r, u), COLD, fade(u))
        for i, r in enumerate(warm.r):
            u = (r[4] + t * 0.6) % 1
            warm.put(i, inflow(r, u), WARM, fade(u, 0.1, 0.88))
        k = smooth(0, 1, t)
        cam(lerp((-1.35, -1.85, 1.6), (-1.15, -1.6, 1.5), k), lerp((0.0, -0.35, 0.82), (0.0, -0.3, 0.86), k), 27)
    return up


def s4():                       # door shut: within seconds the warm air inside is cooled
    M, F = setup(cut=True)
    air = Air(M, 190, 7)
    tm = M["txto"].node_tree.nodes["Principled BSDF"]
    lab = label("25°C", (-0.42, -0.05, 1.4), 0.085, M["txto"], SIDE)

    def up(t):
        F.open(55 * (1 - smooth(0.0, 0.25, t)))
        cool = smooth(0.25, 0.92, t)
        lab.data.body = f"{round(25 - 21 * cool)}°C"
        col = lerp((1.0, 0.55, 0.15), (0.45, 0.80, 1.0), cool)
        tm.inputs["Emission Color"].default_value = (*col, 1)
        for i, r in enumerate(air.r):
            ck = smooth(0.25 + 0.3 * r[5], 0.55 + 0.37 * r[5], t)
            air.put(i, inside(r, t, 0.045 * (1 - 0.6 * ck)), lerp(WARM, COLD, ck))
        k = smooth(0, 1, t)
        cam(lerp((-1.52, -0.74, 0.9), (-1.44, -0.66, 0.88), k), lerp((0.0, -0.1, 0.72), (0.0, -0.08, 0.73), k), 30)
    return up


def s5():                       # cold air shrinks: a blown-up balloon in the freezer gets a little smaller
    M, F = setup(cut=True, balloon=True)
    b = F.balloon

    def up(t):
        k = smooth(0.15, 0.85, t)
        s = 1 - 0.05 * k                              # -18 °C from 25 °C: volume about 0.86, radius about 0.95
        b.scale = (s, s, 1.08 * s)
        b.location.z = 1.106 + F.r0 * 1.08 * s
        q = smooth(0, 1, t)
        cam(lerp((-0.62, -0.42, 1.24), (-0.6, -0.4, 1.23), q), lerp((0.02, 0.0, 1.14), (0.02, 0.02, 1.15), q), 40, 3.5)
    return up


def s6():                       # surprise: the room's air presses on this door with about 7 tonnes
    M, F = setup()
    arrows = []
    for i in range(3):
        for j in range(5):
            x = -0.18 + i * 0.18; z = DZ0 + 0.16 + j * 0.24
            arrows.append((Arrow(M["push"], (x, YO - 0.02, z), (0, 1, 0), 0.34, 0.012), 0.08 * (i + j) / 6))
    lab = label("7 TONNE", (0, YO - 0.1, DZ1 + 0.15), 0.12, M["txto"], (math.pi / 2, 0, -0.6))
    air = Air(M, 120, 9)

    def up(t):
        for a, d in arrows:
            a.grow(smooth(0.12 + d, 0.42 + d, t))
        lab.scale = (smooth(0.45, 0.6, t),) * 3
        for i, r in enumerate(air.r):
            air.put(i, outside(r, t, 0.05, YO - 0.08, 0.7), WARM, 0.85)
        k = smooth(0, 1, t)
        cam(lerp((-1.55, -1.95, 1.05), (-1.3, -1.75, 1.0), k), lerp((0.0, -0.4, 0.62), (0.0, -0.4, 0.66), k), 30)
    return up


def side_arrows(M, inner_k=1.0):
    out, inn = [], []
    for z in (0.22, 0.47, 0.84, 1.03):                 # clear of the door bins, shelves and freezer
        out.append(Arrow(M["push"], (-0.235, YO - 0.012, z), (0, 1, 0), 0.22, 0.011))
        inn.append(Arrow(M["inpush"], (-0.235, -0.30, z), (0, -1, 0), 0.22, 0.011))
    return out, inn


def s7():                       # but the air inside pushes back just as hard, so we feel nothing
    M, F = setup(cut=True)
    out, inn = side_arrows(M)
    warm, cold = Air(M, 90, 11), Air(M, 110, 12)

    def up(t):
        for k, (a, b) in enumerate(zip(out, inn)):
            a.grow(smooth(0.05 + 0.04 * k, 0.35 + 0.04 * k, t)); b.grow(smooth(0.25 + 0.04 * k, 0.55 + 0.04 * k, t))
        for i, r in enumerate(warm.r):
            warm.put(i, outside(r, t, 0.05, YO - 0.08, 0.6), WARM)
        for i, r in enumerate(cold.r):
            cold.put(i, inside(r, t, 0.03), COLD)
        k = smooth(0, 1, t)
        cam(lerp((-1.7, -0.42, 0.78), (-1.5, -0.46, 0.76), k), lerp((0.0, -0.4, 0.66), (0.0, -0.4, 0.68), k), 33)
    return up


def s8():                       # cooling lowers the push inside; even one part in a thousand matters
    M, F = setup(cut=True)
    out, inn = side_arrows(M)
    warm, cold = Air(M, 90, 11), Air(M, 110, 12)
    lab = label("-0.1%", (-0.3, YI + 0.16, DZ1 + 0.12), 0.08, M["txtb"], SIDE)

    def up(t):
        k = smooth(0.2, 0.7, t)
        for a in out: a.grow(1.0)
        for b in inn: b.grow(1.0 - 0.14 * k)
        lab.scale = (smooth(0.45, 0.6, t),) * 3
        for i, r in enumerate(warm.r):
            warm.put(i, outside(r, t, 0.05, YO - 0.08, 0.6), WARM)
        for i, r in enumerate(cold.r):
            cold.put(i, inside(r, t, 0.03 - 0.012 * k), COLD)
        q = smooth(0, 1, t)
        cam(lerp((-1.25, -1.05, 1.35), (-1.1, -0.9, 1.25), q), lerp((0.0, -0.3, 0.78), (0.0, -0.32, 0.76), q), 30)
    return up


def s9():                       # still, on the whole door that is a 7 kg difference: the door stays shut
    M, F = setup(); weights(M)
    net = Arrow(M["push"], (-0.02, YO - 0.015, DZC + 0.05), (0, 1, 0), 0.4, 0.022)
    lab = label("7 KG", (0.06, YO - 0.05, DZC + 0.2), 0.08, M["txto"])

    def up(t):
        net.grow(smooth(0.3, 0.55, t)); lab.scale = (smooth(0.45, 0.6, t),) * 3
        F.open(2.5 * bump((t - 0.66) / 0.13) + 1.8 * bump((t - 0.84) / 0.11))
        k = smooth(0, 1, t)
        cam(lerp((-0.98, -0.78, 1.08), (-1.3, -1.45, 1.12), k), lerp((-0.55, -0.04, 0.88), (-0.2, -0.32, 0.74), k), 32, 4.0)
    return up


def s10():                      # the rubber seal has a magnet in it: it grips and keeps the room's air out
    M, F = setup()
    # cut the seal's left run at z = 0.97 so its magnet strip shows
    F.seal[0].hide_render = F.mag[0].hide_render = F.strain_seal.hide_render = True
    zc, zb = 0.97, DZC - GH / 2
    for m, size, loc in ((M["rubber"], (0.022, 0.016, zc - zb), (-GW / 2, GY, (zc + zb) / 2)),
                         (M["magnet"], (0.013, 0.006, zc + 0.014 - zb), (-GW / 2, YF - 0.004, (zc + 0.014 + zb) / 2))):
        o = box(m, size, loc, bevel=0.004 if m is M["rubber"] else 0.001)
        o.parent = F.hinge; o.location = Vector(o.location) - Vector(HINGE)
    air = Air(M, 50, 14, r=0.006)
    tag = label("MAGNET", (0, 0, 0), 0.022, M["txtw"], (math.pi / 2, 0, math.radians(-105)))

    def seal_at(deg, z, out=0.0):
        a = math.radians(deg); dx, dy = -GW / 2 - HINGE[0], GY - HINGE[1] + out
        return Vector((HINGE[0] + dx * math.cos(a) - dy * math.sin(a), HINGE[1] + dx * math.sin(a) + dy * math.cos(a), z))

    def up(t):
        deg = 75 * (1 - smooth(0.45, 0.86, t))
        F.open(deg)
        p = seal_at(deg, 0.95)
        tag.location = seal_at(75, 1.03, 0.03) + Vector((0.0, 0.0, 0.0))
        tag.scale = (smooth(0.08, 0.18, t) * (1 - smooth(0.4, 0.46, t)),) * 3
        for i, r in enumerate(air.r):
            u = (r[4] + t * 0.9) % 1
            bounce = abs(math.sin(math.pi * u))
            q = Vector((-0.31 - 0.05 * bounce - 0.03 * r[1], YF - 0.06 - 0.22 * (1 - bounce) * r[2], 0.75 + r[0] * 0.4))
            air.put(i, q, WARM, fade(u) * smooth(0.84, 0.9, t))
        k = smooth(0, 1, t)
        cam(lerp((-0.25, -0.76, 1.1), (-0.3, -0.8, 1.08), k), p, 35, 4.5)
    return up


def s11():                      # but a little air seeps in, and within a minute the door opens easily
    M, F = setup(); hands = clock_hands(M)
    air = Air(M, 50, 15, r=0.008)

    def up(t):
        hands[2].rotation_euler = (0, TAU * smooth(0.0, 0.72, t), 0)
        hands[1].rotation_euler = (0, 0.3 + TAU / 60 * smooth(0.0, 0.72, t), 0)
        F.open(38 * smooth(0.74, 1.0, t))
        for i, r in enumerate(air.r):
            u = (r[4] + t * 0.5) % 1
            p0 = Vector((DX0 - 0.25 - 0.2 * r[0], YO - 0.3 - 0.3 * r[1], DZ0 + 0.1 + r[2] * 1.1))
            p1 = Vector((DX0 - 0.005, YF - 0.01, p0.z * 0.9 + 0.05))
            air.put(i, p0.lerp(p1, smooth(0, 1, u)), WARM, fade(u, 0.1, 0.8) * (1 - smooth(0.7, 0.78, t)))
        k = smooth(0, 1, t)
        cam(lerp((-1.05, -2.05, 1.38), (-0.95, -1.9, 1.32), k), lerp((-0.38, -0.2, 0.98), (-0.34, -0.22, 0.96), k), 28)
    return up


def s12():                      # stuck? don't yank it, wait a moment; does yours stick too?
    M, F = setup()

    def up(t):
        F.open(70 * smooth(0.05, 0.6, t))
        k = smooth(0, 1, t)
        cam(lerp((-0.7, -1.55, 1.05), (-0.95, -2.5, 1.4), k), lerp((0.05, -0.2, 0.62), (0.0, -0.25, 0.7), k), 28)
    return up


run([s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12], world=world)
