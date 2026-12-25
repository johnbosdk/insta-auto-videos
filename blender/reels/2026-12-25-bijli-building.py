"""25 Dec 2026 (20:30) reel: what if lightning strikes your building? (lightning conductor: rod, down strip, earth pit)
One scene per run:  python blender/reels/2026-12-25-bijli-building.py SCENE stills|full OUTDIR
Thirteen scenes (run order at the bottom). Everything is modelled here (a G+5 apartment block on a wet street in a
night storm, its roof with the rod on the stair room, the copper strip down the wall, the earth pit in a soil cutaway,
a room with a ceiling fan, a brick parapet, a rooftop mobile tower); no outside assets. Units: 1 = 1 m."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *

TAU = 2 * math.pi
U = random.uniform
H, PH, PT = 18.0, 1.0, 0.23            # roof top, parapet height and thickness
PTOP = H + PH + 0.07                   # top of the parapet coping
MX, MY = -3.7, -2.7                    # the rod's mast stands on the stair room here
MZ0, MZ1 = 20.95, 23.6                 # mast foot (stair-room roof) and top
TIP = Vector((MX, MY, 24.42))
XO = -6.085                            # the down strip on the left wall stands off it on clips
PITX = -7.0                            # earth pit in the side yard
COLD = (0.62, 0.74, 1.0)
WARM = (1.0, 0.70, 0.42)


# ------------------------------------------------------------------ helpers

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


def strength(m, v):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v


def emit(m, color, v):
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = v
    return m


def lamp(kind, loc, power, color=(1, 1, 1), size=1.0, look=None, radius=0.05):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color
    if kind == "AREA": l.size = size
    if kind == "SUN": l.angle = math.radians(size)
    if kind in ("POINT", "SPOT"): l.shadow_soft_size = radius
    o = link(bpy.data.objects.new("l", l)); o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def ball(m, r, loc, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=sub, location=loc)
    o = put(bpy.context.object, m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def pulses(t, spans, tail=1.6):
    """Lightning brightness: on at once at each span's start, dying away by its end."""
    v = 0.0
    for a, b in spans:
        if a <= t <= b:
            v = max(v, (1 - (t - a) / (b - a)) ** tail)
    return v


def tiles(c1, c2, size=0.6, mortar=(0.5, 0.49, 0.46), gloss=0.2):
    m = bpy.data.materials.new("tiles"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = gloss; b.inputs["Coat Weight"].default_value = 0.2
    co, sp, cb = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    L(co.outputs["Position"], sp.inputs[0]); L(sp.outputs["X"], cb.inputs["X"]); L(sp.outputs["Y"], cb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
    br.inputs["Scale"].default_value = 1 / size
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.02; br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    L(cb.outputs[0], br.inputs["Vector"]); L(br.outputs["Color"], b.inputs["Base Color"])
    return m


def facade(wall, lit=0.35, sx=3.4, sz=3.0, seed=0.0):
    """Far buildings: a wall with a grid of windows, some lit (no geometry)."""
    m = bpy.data.materials.new("facade"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new; N = nt.nodes.new

    def op(name, a, c=None):
        n = N("ShaderNodeMath"); n.operation = name
        for k, v in enumerate((a, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]

    co = N("ShaderNodeNewGeometry"); sp = N("ShaderNodeSeparateXYZ"); L(co.outputs["Position"], sp.inputs[0])
    u = op("DIVIDE", op("ADD", sp.outputs["X"], sp.outputs["Y"]), sx)
    v = op("DIVIDE", sp.outputs["Z"], sz)
    fu, fv = op("FRACT", u), op("FRACT", v)
    win = op("MULTIPLY", op("MULTIPLY", op("GREATER_THAN", fu, 0.3), op("LESS_THAN", fu, 0.7)),
             op("MULTIPLY", op("GREATER_THAN", fv, 0.3), op("LESS_THAN", fv, 0.75)))
    cell = N("ShaderNodeCombineXYZ"); L(op("FLOOR", u), cell.inputs[0]); L(op("FLOOR", v), cell.inputs[1])
    cell.inputs[2].default_value = seed
    wn = N("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; L(cell.outputs[0], wn.inputs["Vector"])
    on = op("MULTIPLY", op("GREATER_THAN", wn.outputs["Value"], 1 - lit), win)
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(win, mx.inputs["Factor"])
    mx.inputs[6].default_value = (*wall, 1); mx.inputs[7].default_value = (0.02, 0.025, 0.03, 1)
    L(mx.outputs[2], b.inputs["Base Color"])
    L(op("ADD", op("MULTIPLY", win, -0.7), 0.85), b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*WARM, 1)
    L(op("MULTIPLY", on, 2.6), b.inputs["Emission Strength"])
    return m


def cloud_mat():
    m = mat("cloud", (0.010, 0.011, 0.016), (0.075, 0.08, 0.095), 0.012, 0.9)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    ramp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeValToRGB"][0]
    nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    return m


def steam_mat():
    m = bpy.data.materials.new("steam"); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes["Material Output"]
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = 9.0
    v.inputs["Color"].default_value = (0.92, 0.94, 0.97, 1)
    v.inputs["Emission Color"].default_value = (0.8, 0.85, 0.95, 1); v.inputs["Emission Strength"].default_value = 0.5
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    return m


def soil_mat():
    m = mat("soil", (0.15, 0.09, 0.05), (0.27, 0.18, 0.11), 3, 0.75, bump=0.9, bscale=25)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    co = [n for n in nt.nodes if n.bl_idname == "ShaderNodeNewGeometry"][0]
    ramp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeValToRGB"][0]
    w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 0.7; w.inputs["Distortion"].default_value = 5; w.inputs["Detail"].default_value = 3
    nt.links.new(co.outputs["Position"], w.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.4
    nt.links.new(ramp.outputs["Color"], mx.inputs[6]); nt.links.new(w.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def mats():
    return dict(
        plaster=mat("plaster", (0.66, 0.56, 0.43), (0.46, 0.40, 0.31), 1.2, 0.8, bump=0.25, bscale=25),
        band=mat("band", (0.50, 0.24, 0.17), (0.40, 0.20, 0.14), 3, 0.75, bump=0.2, bscale=30),
        conc=mat("conc", (0.33, 0.32, 0.30), (0.45, 0.44, 0.41), 2.5, 0.85, bump=0.3, bscale=30),
        roof=mat("roof", (0.20, 0.19, 0.18), (0.31, 0.29, 0.27), 3, 0.3, bump=0.3, bscale=25),
        road=mat("road", (0.02, 0.02, 0.022), (0.055, 0.055, 0.058), 18, 0.15, bump=0.25, bscale=70),
        pave=tiles((0.30, 0.27, 0.24), (0.25, 0.22, 0.20), 0.4, (0.12, 0.11, 0.10), 0.22),
        copper=mat("copper", (0.62, 0.29, 0.14), (0.42, 0.19, 0.09), 30, 0.28, 0.95, bump=0.08),
        gi=mat("gi", (0.56, 0.57, 0.58), (0.40, 0.41, 0.42), 20, 0.35, 0.95),
        tank=mat("tank", (0.015, 0.015, 0.017), (0.045, 0.045, 0.045), 6, 0.4, coat=0.4),
        wood=mat("wood", (0.25, 0.11, 0.05), (0.38, 0.19, 0.09), 12, 0.6, bump=0.2, bscale=80),
        frame=mat("frame", (0.08, 0.08, 0.085), rough=0.4, metal=0.6),
        white=mat("white", (0.80, 0.80, 0.78), (0.70, 0.70, 0.68), 8, 0.5),
        dark=mat("dark", (0.015, 0.016, 0.02), rough=0.06),
        leaf=mat("leaf", (0.02, 0.06, 0.02), (0.05, 0.12, 0.04), 6, 0.45, bump=0.6, bscale=40),
        bark=mat("bark", (0.06, 0.04, 0.03), (0.12, 0.08, 0.05), 10, 0.8, bump=0.8, bscale=30),
        lampm=glow((1.0, 0.78, 0.5), 25),
        bolt=glow((0.75, 0.82, 1.0), 60),
        leader=glow((0.66, 0.70, 1.0), 14),
        cur=glow((0.55, 0.78, 1.0), 25),
        red=glow((1.0, 0.05, 0.02), 30),
        bulb=glow((1.0, 0.8, 0.55), 8),
        cloud=cloud_mat(),
        lit=[emit(mat(f"lit{k}", (0.05, 0.04, 0.03), rough=0.1), c, p) for k, (c, p) in enumerate(
            [((1.0, 0.68, 0.38), 2.6), ((1.0, 0.80, 0.55), 2.0), ((0.85, 0.92, 1.0), 2.2)])],
        far=[facade(c, lit, seed=k) for k, (c, lit) in enumerate(
            [((0.45, 0.40, 0.34), 0.35), ((0.36, 0.38, 0.40), 0.3), ((0.55, 0.47, 0.38), 0.4), ((0.30, 0.26, 0.24), 0.25)])],
    )


def world():
    sc = bpy.context.scene
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.030, 0.038, 0.056, 1); bg.inputs["Strength"].default_value = 1.0
    sc.view_settings.exposure = 1.4
    sc.use_nodes = True; nt = sc.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers"); out = nt.nodes.new("CompositorNodeComposite")
    g = nt.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.quality = "HIGH"
    g.threshold = 1.2; g.size = 7
    nt.links.new(rl.outputs["Image"], g.inputs["Image"]); nt.links.new(g.outputs["Image"], out.inputs["Image"])


class Rain:
    def __init__(self, center, size, n=450, r=0.004):
        m = bpy.data.materials.new("rain"); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.7, 0.75, 0.8, 1); b.inputs["Alpha"].default_value = 0.3
        b.inputs["Emission Color"].default_value = (0.6, 0.66, 0.75, 1); b.inputs["Emission Strength"].default_value = 0.18
        b.inputs["Roughness"].default_value = 0.1
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.5, vertices=6, location=(0, 0, -500))
        tmp = bpy.context.object; me = tmp.data; me.materials.append(m); bpy.data.objects.remove(tmp)
        self.c, self.s, self.items = Vector(center), Vector(size), []
        for _ in range(n):
            o = link(bpy.data.objects.new("r", me))
            o.rotation_euler = (0.1, 0.06, 0); o.scale = (1, 1, U(0.6, 1.3))
            self.items.append((o, U(-.5, .5) * self.s.x, U(-.5, .5) * self.s.y, U(0, self.s.z)))
        self.at(0)

    def at(self, t, fall=30.0):
        for o, x, y, z in self.items:
            o.location = (self.c.x + x, self.c.y + y, self.c.z + (z - fall * t) % self.s.z)


def zigzag(a, b, n, amp, rng):
    a, b = Vector(a), Vector(b); pts = [a.copy()]; off = Vector((0, 0, 0))
    for k in range(1, n):
        f = k / n
        off = off * 0.6 + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.3))) * amp
        pts.append(a.lerp(b, f) + off * min(1.0, (1 - f) * 4))
    pts.append(b.copy())
    return pts


class Bolt:
    """A jagged channel with branches; reveal(p) shows it from the top down to the fraction p."""
    def __init__(self, a, b, m, r=0.08, n=34, branches=5, seed=3, amp=None):
        rng = random.Random(seed)
        amp = amp or (Vector(a) - Vector(b)).length / n * 0.9
        pts = zigzag(a, b, n, amp, rng)
        self.segs, self.pts = [], pts
        for k, (p, q) in enumerate(zip(pts, pts[1:])):
            self.segs.append((rod(m, p, q, r), (k + 1) / n))
        for _ in range(branches):
            k = rng.randint(2, n - 6); p0 = pts[k]
            d = pts[k + 3] - p0
            side = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
            end = p0 + d * rng.uniform(1.5, 3.0) + side * d.length * rng.uniform(0.8, 1.6)
            bp = zigzag(p0, end, 6, amp * 0.6, rng)
            for j, (p, q) in enumerate(zip(bp, bp[1:])):
                self.segs.append((rod(m, p, q, r * 0.5), (k + 1 + j * 0.6) / n))

    def reveal(self, p):
        for o, f in self.segs:
            o.hide_render = f > p + 1e-6


def bar(m, a, b, w=0.05, th=0.008, n=0):
    """A flat strip along one axis between a and b; n is the axis of the surface it lies on (0 x, 1 y, 2 z)."""
    a, b = Vector(a), Vector(b); d = max(range(3), key=lambda k: abs(b[k] - a[k]))
    size = [w, w, w]; size[d] = abs(b[d] - a[d]) + th; size[n] = th
    return box(m, tuple(size), tuple((a + b) / 2), bevel=0.002)


# ------------------------------------------------------------------ the building and the street

def window(M, c, nax, sgn, rng):
    """Window with frame, sill, sunshade (chajja) and grill on a wall whose outward normal is sgn along axis nax."""
    aax = 1 - nax

    def P(a, n, z):
        p = list(c); p[aax] += a; p[nax] += sgn * n; p[2] += z; return tuple(p)

    def S(a, n, z):
        s = [0, 0, 0]; s[aax] = a; s[nax] = n; s[2] = z; return tuple(s)

    w, h = 1.3, 1.2
    on = rng.random() < 0.55
    box(rng.choice(M["lit"]) if on else M["dark"], S(w, 0.04, h), P(0, 0.0, 0), bevel=0)
    for z in (-h / 2, h / 2):
        box(M["frame"], S(w + 0.08, 0.08, 0.05), P(0, 0.03, z), bevel=0.01)
    for a in (-w / 2, w / 2):
        box(M["frame"], S(0.05, 0.08, h + 0.08), P(a, 0.03, 0), bevel=0.01)
    box(M["conc"], S(w + 0.25, 0.16, 0.06), P(0, 0.08, -h / 2 - 0.06), bevel=0.01)
    box(M["band"], S(w + 0.6, 0.55, 0.07), P(0, 0.275, h / 2 + 0.28), bevel=0.01)
    for k in range(6):
        a = -w / 2 + w * (k + 0.5) / 6
        rod(M["frame"], P(a, 0.1, -h / 2), P(a, 0.1, h / 2), 0.009)
    box(M["frame"], S(w, 0.02, 0.02), P(0, 0.1, 0.0), bevel=0)


def strip_path():
    x_in = -6 + PT + 0.004
    return [
        ((MX + 0.046, MY, MZ1 - 0.05), (MX + 0.046, MY, MZ0 + 0.004), 0),     # down the mast
        ((MX + 0.046, MY, MZ0 + 0.004), (-5.204, MY, MZ0 + 0.004), 2),         # across the stair-room roof
        ((-5.204, MY, MZ0 + 0.004), (-5.204, MY, H + 0.024), 0),               # down its wall
        ((-5.204, MY, H + 0.024), (x_in, MY, H + 0.024), 2),                   # across the roof
        ((x_in, MY, H + 0.024), (x_in, MY, PTOP + 0.004), 0),                  # up the parapet
        ((x_in, MY, PTOP + 0.004), (XO, MY, PTOP + 0.004), 2),                 # over its top
        ((XO, MY, PTOP + 0.004), (XO, MY, 0.0), 0),                            # down the outside wall
    ]


def building(M):
    box(M["plaster"], (12, 10, H), (0, 0, H / 2), bevel=0.03)
    box(M["band"], (12.12, 10.12, 0.6), (0, 0, 0.3), bevel=0.02)
    for f in range(1, 6):
        box(M["band"], (12.14, 10.14, 0.16), (0, 0, 3 * f), bevel=0.02)
    rng = random.Random(5)
    for f in range(6):
        zc = 3 * f + 1.65
        for x in (-3.6, 0, 3.6):
            if f == 0 and x == 0: continue
            window(M, (x, -5, zc), 1, -1, rng)
        for y in (-0.3, 3.0):
            window(M, (-6, y, zc), 0, -1, rng)
        for y in (-2.8, 0.4, 3.4):
            window(M, (6, y, zc), 0, 1, rng)
    box(M["gi"], (2.4, 0.06, 2.3), (0, -5.03, 1.15), bevel=0.01)              # rolling shutter of the entrance
    for k in range(12):
        box(M["frame"], (2.4, 0.07, 0.015), (0, -5.035, 0.15 + k * 0.18), bevel=0)
    # roof
    box(M["roof"], (12 - 2 * PT, 10 - 2 * PT, 0.02), (0, 0, H + 0.01), bevel=0)
    for sx, sy, x, y in ((12, PT, 0, -5 + PT / 2), (12, PT, 0, 5 - PT / 2), (PT, 10, -6 + PT / 2, 0), (PT, 10, 6 - PT / 2, 0)):
        box(M["plaster"], (sx, sy, PH), (x, y, H + PH / 2), bevel=0.01)
        box(M["band"], (sx, sy, 0.07), (x, y, H + PH + 0.035), bevel=0.01)
    # stair room ("mumty") with the mast on top
    box(M["plaster"], (3.0, 3.0, MZ0 - 0.15 - H), (MX, MY, (H + MZ0 - 0.15) / 2), bevel=0.02)
    box(M["band"], (3.1, 3.1, 0.15), (MX, MY, MZ0 - 0.075), bevel=0.01)
    box(M["wood"], (0.06, 0.95, 2.05), (MX + 1.52, MY + 0.3, H + 1.03), bevel=0.01)
    ball(M["bulb"], 0.06, (MX + 1.6, MY + 0.3, H + 2.35))
    lamp("POINT", (MX + 1.75, MY + 0.3, H + 2.3), 60, (1.0, 0.8, 0.55), radius=0.05)
    cyl(M["gi"], 0.12, 0.02, (MX, MY, MZ0 + 0.01), v=32, bevel=0)
    cyl(M["gi"], 0.04, MZ1 - MZ0, (MX, MY, (MZ0 + MZ1) / 2), v=24, bevel=0)
    for z in (MZ0 + 0.6, MZ0 + 1.5, MZ1 - 0.3):
        cyl(M["gi"], 0.055, 0.05, (MX, MY, z), v=24, bevel=0)                    # pipe clamps
    # the finial: a copper rod with a crown of spikes
    cyl(M["copper"], 0.024, TIP.z - 0.14 - MZ1, (MX, MY, (MZ1 + TIP.z - 0.14) / 2), v=20, bevel=0)
    bpy.ops.mesh.primitive_cone_add(radius1=0.024, radius2=0, depth=0.14, vertices=20, location=(MX, MY, TIP.z - 0.07))
    put(bpy.context.object, M["copper"])
    for k in range(4):
        a = k * TAU / 4 + math.pi / 4
        p0 = (MX + 0.02 * math.cos(a), MY + 0.02 * math.sin(a), TIP.z - 0.35)
        p1 = (MX + 0.10 * math.cos(a), MY + 0.10 * math.sin(a), TIP.z - 0.08)
        rod(M["copper"], p0, p1, 0.008)
        bpy.ops.mesh.primitive_cone_add(radius1=0.008, radius2=0, depth=0.05, vertices=12, location=p1)
        o = put(bpy.context.object, M["copper"]); o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (Vector(p1) - Vector(p0)).to_track_quat("Z", "Y")
    # water tanks on a stand, a clothes line
    box(M["conc"], (3.4, 1.7, 0.6), (2.5, 2.8, H + 0.3), bevel=0.02)
    for x in (1.65, 3.35):
        cyl(M["tank"], 0.66, 1.35, (x, 2.8, H + 0.6 + 0.675), v=48, bevel=0.06)
        for z in (0.35, 0.7, 1.05):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.665, minor_radius=0.018, location=(x, 2.8, H + 0.6 + z))
            put(bpy.context.object, M["tank"])
        cyl(M["tank"], 0.22, 0.08, (x, 2.8, H + 0.6 + 1.39), v=32, bevel=0.02)
    for x in (-0.5, 3.0):
        cyl(M["gi"], 0.025, 1.8, (x, -1.0, H + 0.9), v=12, bevel=0)
    rod(M["gi"], (-0.5, -1.0, H + 1.75), (1.25, -1.0, H + 1.62), 0.004)
    rod(M["gi"], (1.25, -1.0, H + 1.62), (3.0, -1.0, H + 1.75), 0.004)


def strip(M, overlay=False):
    """The copper strip from the rod to the ground; returns glowing copies of its upper parts if asked."""
    over = []
    for a, b, n in strip_path():
        bar(M["copper"], a, b, 0.05, 0.008, n)
        if overlay and len(over) < 6:
            o = bar(M["cur"], a, b, 0.056, 0.014, n); o.hide_render = True; over.append(o)
    for z in [1.0 + 1.2 * k for k in range(16)]:
        box(M["gi"], (0.09, 0.07, 0.025), (-6.04, MY, z), bevel=0.004)          # stand-off clips
    box(M["frame"], (0.06, 0.14, 0.2), (XO - 0.01, MY, 1.0), bevel=0.01)       # test joint
    for dz in (-0.05, 0.05):
        cyl(M["gi"], 0.012, 0.03, (XO - 0.045, MY, 1.0 + dz), rot=(0, math.pi / 2, 0), v=12, bevel=0)
    bar(M["copper"], (XO, MY, 0.012), (PITX + 0.4, MY, 0.012), 0.05, 0.008, 2)
    box(M["conc"], (0.8, 0.8, 0.1), (PITX, MY, 0.04), bevel=0.02)                # earth pit chamber
    box(M["frame"], (0.6, 0.6, 0.03), (PITX, MY, 0.1), bevel=0.01)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.01, location=(PITX, MY, 0.12))
    put(bpy.context.object, M["gi"])
    return over


def block(M, m, x0, x1, y0, y1, h, tank=True):
    box(m, (x1 - x0, y1 - y0, h), ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), bevel=0.05)
    box(M["band"], (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.25), ((x0 + x1) / 2, (y0 + y1) / 2, h + 0.4), bevel=0.02)
    if tank:
        cyl(M["tank"], 0.7, 1.4, (x0 + 2.0, y1 - 2.0, h + 0.7), v=32, bevel=0.05)


def tower(M, cx, cy, z0, h=12.0, b=1.2, top=0.4):
    """A rooftop mobile tower: four tapering legs, braces, three antennas, a rod and a red lamp on top."""
    lv = 6

    def corner(i, z):
        hw = b + (top - b) * (z - z0) / h
        sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i]
        return (cx + sx * hw, cy + sy * hw, z)

    for i in range(4):
        rod(M["gi"], corner(i, z0), corner(i, z0 + h), 0.07)
        rod(M["gi"], corner(i, z0 + h), (cx, cy, z0 + h), 0.02)
    for k in range(lv + 1):
        z = z0 + h * k / lv
        for i in range(4):
            rod(M["gi"], corner(i, z), corner((i + 1) % 4, z), 0.03)
            if k < lv:
                rod(M["gi"], corner(i, z), corner((i + 1) % 4, z + h / lv), 0.022)
    zt = z0 + h - 1.0
    for i in range(3):
        a = i * TAU / 3 + 0.3
        p = (cx + 0.78 * math.cos(a), cy + 0.78 * math.sin(a), zt)
        box(M["white"], (0.32, 0.12, 1.3), p, (0, 0, a + math.pi / 2), bevel=0.02)
        rod(M["gi"], (cx + 0.3 * math.cos(a), cy + 0.3 * math.sin(a), zt), p, 0.02)
    rod(M["gi"], (cx, cy, z0 + h), (cx, cy, z0 + h + 2.2), 0.03)
    bpy.ops.mesh.primitive_cone_add(radius1=0.03, radius2=0, depth=0.15, vertices=12, location=(cx, cy, z0 + h + 2.27))
    put(bpy.context.object, M["gi"])
    ball(M["red"], 0.09, (cx + 0.12, cy, z0 + h + 0.3))
    lamp("POINT", (cx + 0.3, cy, z0 + h + 0.3), 15, (1.0, 0.08, 0.03), radius=0.05)
    box(M["white"], (2.4, 1.8, 2.4), (cx + 3.0, cy, z0 + 1.2), bevel=0.03)        # equipment cabin


def tree(M, x, y, s=1.0):
    cyl(M["bark"], 0.16 * s, 3.2 * s, (x, y, 1.6 * s), v=12, bevel=0)
    rng = random.Random(int(x * 10 + y))
    for _ in range(6):
        ball(M["leaf"], rng.uniform(0.9, 1.5) * s, (x + rng.uniform(-1, 1) * s, y + rng.uniform(-1, 1) * s,
                                                     (3.4 + rng.uniform(0, 1.4)) * s))


def town(M, rod_strip=True, overlay=False, flash_dir=(-40, -60, 140)):
    """Street, the building with its rod and strip, neighbours, far city, clouds and lights."""
    box(M["pave"], (800, 800, 0.1), (0, 0, -0.06), bevel=0)
    box(M["road"], (800, 24, 0.1), (0, -21, -0.049), bevel=0)
    box(M["conc"], (800, 1.6, 0.16), (0, -8.2, 0.08), bevel=0.02)
    for x0, x1 in ((-10, 0.6), (3.6, 10)):
        box(M["band"], (x1 - x0, 0.2, 1.3), ((x0 + x1) / 2, -7.3, 0.65), bevel=0.02)
    for x in (-10, 10):
        box(M["band"], (0.2, 15.3, 1.3), (x, 0.35, 0.65), bevel=0.02)
    building(M)
    over = strip(M, overlay) if rod_strip else []
    block(M, M["far"][0], -27, -13, -6, 8, 12)
    block(M, M["far"][1], -26, -13, 10, 22, 21)
    block(M, M["far"][2], 11, 23, -5, 7, 15, tank=False)
    block(M, M["far"][3], -9, 9, 13, 25, 24)
    block(M, M["far"][0], 11, 23, 10, 24, 9)
    tower(M, 17.0, 1.0, 15.0)
    rng = random.Random(21)
    for _ in range(110):
        a, r = rng.uniform(0, TAU), rng.uniform(40, 330)
        cx, cy = r * math.cos(a), r * math.sin(a)
        if -42 < cy < -4: continue
        sx, sy, h = rng.uniform(10, 26), rng.uniform(10, 26), rng.uniform(8, 42)
        block(M, rng.choice(M["far"]), cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, h, tank=rng.random() < 0.5)
    for x, y, s in ((-16.0, -8.4, 1.0), (9.0, -8.5, 0.9), (-20.0, -8.2, 1.1)):
        tree(M, x, y, s)
    for x in (-8.5, 7.5):
        cyl(M["gi"], 0.07, 7.0, (x, -8.4, 3.5), v=12, bevel=0)
        rod(M["gi"], (x, -8.4, 6.9), (x, -9.6, 7.1), 0.04)
        box(M["lampm"], (0.5, 0.25, 0.08), (x, -9.7, 7.05), bevel=0.02)
        lamp("POINT", (x, -9.7, 6.85), 450, (1.0, 0.72, 0.42), radius=0.2)
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, 150))
    put(bpy.context.object, M["cloud"])
    lamp("SUN", (0, 0, 100), 0.25, (0.55, 0.65, 0.95), 8, look=(-30, 40, 0))
    lamp("AREA", (-2, -17, 1.5), 2500, (1.0, 0.8, 0.62), 14, look=(-2, -5, 11))      # glow of the street on the walls
    lamp("AREA", (-16, -6, 2.0), 900, (1.0, 0.8, 0.62), 8, look=(-6, -3, 9))
    flash = lamp("SUN", flash_dir, 0.0, COLD, 15, look=(0, 0, 0))
    return dict(flash=flash, over=over)


def sky_flash(T, M, e, bolt=None, base=1.0):
    T["flash"].energy = 3.2 * e
    strength(M["cloud"], base + 28 * e)
    if bolt is not None:
        bolt.reveal(1.0 if e > 0.03 else -1.0)
        strength(M["bolt"], 25 + 90 * e)


# ------------------------------------------------------------------ the scenes

def s0():                       # hook: a bolt hits the building at night
    M = mats(); T = town(M)
    R = Rain((-6, -18, 0), (12, 12, 9), 500)
    B = Bolt(TIP + Vector((9, 14, 124)), TIP, M["bolt"], r=0.11, n=40, branches=6, seed=4)
    spans = [(0.36, 0.44), (0.47, 0.62), (0.88, 0.99)]

    def up(t):
        sky_flash(T, M, pulses(t, spans), B); R.at(t)
        k = smooth(0, 1, t)
        camera((-8 + 1.5 * k, -24 + 2 * k, 3.5 + 0.2 * k), (-3.6, -3, 14.5 + 1.0 * k), 22)
    return up


def room(M):
    W0, W1, D0, D1, HT = -2.0, 2.0, -3.6, 2.5, 3.0
    floor = tiles((0.62, 0.58, 0.52), (0.56, 0.52, 0.47), 0.6, (0.40, 0.38, 0.35), 0.15)
    paint = mat("rpaint", (0.70, 0.74, 0.66), (0.62, 0.66, 0.58), 2, 0.8, bump=0.05, bscale=40)
    box(floor, (W1 - W0, D1 - D0, 0.1), (0, (D0 + D1) / 2, -0.05), bevel=0)
    box(paint, (W1 - W0 + 0.2, D1 - D0 + 0.2, 0.1), (0, (D0 + D1) / 2, HT + 0.05), bevel=0)
    box(paint, (0.1, D1 - D0, HT), (W0 - 0.05, (D0 + D1) / 2, HT / 2), bevel=0)
    box(paint, (0.1, D1 - D0, HT), (W1 + 0.05, (D0 + D1) / 2, HT / 2), bevel=0)
    box(paint, (W1 - W0, 0.1, HT), (0, D0 - 0.05, HT / 2), bevel=0)
    wx, z0, z1, th = 1.0, 0.8, 2.3, 0.23
    yc = D1 + th / 2
    box(paint, (W1 - wx, th, HT), ((wx + W1) / 2, yc, HT / 2), bevel=0)
    box(paint, (W1 - wx, th, HT), ((W0 - wx) / 2, yc, HT / 2), bevel=0)
    box(paint, (2 * wx, th, z0), (0, yc, z0 / 2), bevel=0)
    box(paint, (2 * wx, th, HT - z1), (0, yc, (z1 + HT) / 2), bevel=0)
    for z in (z0, z1):
        box(M["wood"], (2 * wx + 0.1, th + 0.04, 0.06), (0, yc, z), bevel=0.01)
    for x in (-wx, wx):
        box(M["wood"], (0.06, th + 0.04, z1 - z0), (x, yc, (z0 + z1) / 2), bevel=0.01)
    for k in range(13):
        x = -wx + 2 * wx * (k + 0.5) / 13
        rod(M["frame"], (x, yc + 0.03, z0), (x, yc + 0.03, z1), 0.008)
    for z in (z0 + 0.42, z0 + 0.84):
        box(M["frame"], (2 * wx, 0.015, 0.02), (0, yc + 0.03, z), bevel=0)
    cloth = mat("cloth", (0.42, 0.05, 0.07), (0.58, 0.12, 0.10), 30, 0.9, bump=0.4, bscale=90)
    for s in (-1, 1):
        for k in range(5):
            box(cloth, (0.08, 0.05, 1.75), (s * (wx + 0.1 + k * 0.075), D1 - 0.06 - 0.03 * (k % 2), 1.4), bevel=0.02)
    box(M["gi"], (2 * wx + 0.9, 0.02, 0.02), (0, D1 - 0.06, 2.3), bevel=0)
    # bed, cupboard, clock, switchboard
    box(M["wood"], (1.0, 1.95, 0.32), (W0 + 0.55, -0.9, 0.2), bevel=0.02)
    sheet = mat("sheet", (0.75, 0.55, 0.20), (0.55, 0.12, 0.18), 18, 0.85, bump=0.2, bscale=60)
    box(sheet, (0.98, 1.92, 0.16), (W0 + 0.55, -0.9, 0.44), bevel=0.05)
    box(M["white"], (0.6, 0.35, 0.12), (W0 + 0.55, -0.1, 0.57), bevel=0.05)
    steel = mat("steel", (0.30, 0.36, 0.32), (0.26, 0.31, 0.28), 6, 0.35, 0.6)
    box(steel, (0.55, 1.0, 1.95), (W1 - 0.3, 1.1, 0.975), bevel=0.02)
    box(M["frame"], (0.01, 0.01, 1.9), (W1 - 0.575, 1.1, 0.975), bevel=0)
    rod(M["gi"], (W1 - 0.59, 1.05, 1.0), (W1 - 0.59, 1.05, 1.25), 0.008)
    cyl(M["white"], 0.17, 0.04, (1.35, D1 - 0.02, 2.25), rot=(math.pi / 2, 0, 0), v=40, bevel=0.01)
    box(M["frame"], (0.012, 0.01, 0.11), (1.35, D1 - 0.05, 2.29), bevel=0)
    box(M["frame"], (0.08, 0.01, 0.012), (1.38, D1 - 0.05, 2.25), bevel=0)
    box(M["white"], (0.02, 0.28, 0.14), (W1 - 0.01, -0.6, 1.25), bevel=0.005)
    # fan
    metal = mat("fanm", (0.55, 0.50, 0.42), (0.45, 0.40, 0.34), 10, 0.35, 0.7)
    blade = mat("blade", (0.62, 0.58, 0.50), (0.55, 0.51, 0.44), 6, 0.4, 0.5)
    cyl(metal, 0.03, 0.42, (0, -0.4, HT - 0.21), v=16, bevel=0)
    cyl(metal, 0.08, 0.06, (0, -0.4, HT - 0.03), v=24, bevel=0.01)
    fan = empty("fan", (0, -0.4, HT - 0.46))
    m1 = cyl(metal, 0.14, 0.13, (0, 0, 0), v=32, bevel=0.03); m1.parent = fan
    for k in range(3):
        a = k * TAU / 3
        bl = box(blade, (0.66, 0.12, 0.008), (0.46 * math.cos(a), 0.46 * math.sin(a), -0.02), (0.1, 0, a), bevel=0.003)
        bl.parent = fan
        arm = box(metal, (0.22, 0.04, 0.015), (0.17 * math.cos(a), 0.17 * math.sin(a), -0.03), (0, 0, a), bevel=0.004)
        arm.parent = fan
    # tube light and room light
    cyl(glow((0.9, 0.95, 1.0), 4), 0.018, 1.2, (W0 + 0.07, 0.4, 2.45), rot=(math.pi / 2, 0, 0), v=16, bevel=0)
    box(M["white"], (0.04, 1.26, 0.05), (W0 + 0.03, 0.4, 2.45), bevel=0.005)
    lamp("AREA", (W0 + 0.35, 0.4, 2.4), 14, (0.92, 0.96, 1.0), 1.0, look=(1.0, 0.4, 1.0))
    # outside: far buildings, rain, clouds
    box(mat("ground", (0.03, 0.03, 0.03), rough=0.3), (400, 400, 0.1), (0, 0, -9.0), bevel=0)
    rng = random.Random(8)
    for k in range(26):
        x, y = rng.uniform(-60, 60), rng.uniform(20, 110)
        sx, h = rng.uniform(8, 18), rng.uniform(10, 30)
        box(rng.choice(M["far"]), (sx, 10, h), (x, y, -9 + h / 2), bevel=0.05)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 60))
    put(bpy.context.object, M["cloud"])
    return fan


def s1():                       # 30,000 amperes: the ceiling fan and the storm outside
    M = mats()
    fan = room(M)
    R = Rain((0, 4.6, -1.5), (7, 3.2, 6), 260, r=0.004)
    B = Bolt((-3.5, 16, 59), (-2.5, 17, -9), M["bolt"], r=0.16, n=30, branches=5, seed=7)
    bpy.context.scene.view_settings.exposure = 0.25
    fl = lamp("AREA", (0.3, 5.5, 3.0), 0, COLD, 3.0, look=(0, 0, 0.5))
    spans = [(0.30, 0.40), (0.44, 0.62), (0.90, 0.99)]

    def up(t):
        e = pulses(t, spans); B.reveal(1.0 if e > 0.03 else -1.0); strength(M["bolt"], 25 + 90 * e)
        fl.energy = 5000 * e; strength(M["cloud"], 1 + 20 * e); R.at(t)
        fan.rotation_euler = (0, 0, -TAU * 1.4 * t)
        camera((0.55 - 0.2 * t, -1.5, 1.05 + 0.12 * t), (-0.1, 1.3, 2.05), 20)
    return up


ROWS, PX, PZ = 13, 0.24, 0.085            # brick rows, brick + joint, row + joint


def parapet(M):
    """A roof's brick parapet with its plaster partly gone (no rod on this roof). Returns bricks and a joint path."""
    box(M["roof"], (10, 7, 0.15), (0, -3.4, -0.075), bevel=0)
    h = ROWS * PZ
    mortar = mat("mortar", (0.40, 0.38, 0.35), (0.32, 0.30, 0.28), 10, 0.7, bump=0.4, bscale=60)
    box(mortar, (2.8, 0.2, h), (0, 0, h / 2), bevel=0.003)
    bm = [omat(f"brick{k}", c1, c2, 7, 0.75, bump=0.7, bscale=45) for k, (c1, c2) in enumerate(
        [((0.40, 0.13, 0.07), (0.55, 0.23, 0.12)), ((0.48, 0.17, 0.09), (0.62, 0.28, 0.15)), ((0.34, 0.12, 0.07), (0.47, 0.20, 0.11))])]
    rng = random.Random(9); bricks = []
    for r in range(ROWS):
        off = 0 if r % 2 == 0 else PX / 2
        z = r * PZ + PZ / 2
        for j in range(-1, 13):
            x0 = -1.4 + off + j * PX
            l, rr = max(-1.4, x0 + 0.005), min(1.4, x0 + PX - 0.005)
            if rr - l < 0.04: continue
            b = box(rng.choice(bm), (rr - l, 0.22, 0.075), ((l + rr) / 2, 0.0, z), bevel=0.006)
            bricks.append(b)
    box(M["conc"], (2.8, 0.3, 0.07), (0, 0, h + 0.035), bevel=0.01)
    for x0, x1 in ((-5.4, -1.4), (1.4, 5.4)):
        box(M["plaster"], (x1 - x0, 0.25, h + 0.07), ((x0 + x1) / 2, 0, (h + 0.07) / 2), bevel=0.01)
    for x0, x1 in ((-1.4, -0.85), (0.45, 1.4)):
        box(M["plaster"], (x1 - x0, 0.02, h), ((x0 + x1) / 2, -0.12, h / 2), bevel=0.004)
    for _ in range(14):                                                        # ragged plaster edges
        x = rng.choice((-0.85, 0.45)) + rng.uniform(-0.05, 0.05)
        box(M["plaster"], (rng.uniform(0.04, 0.1), 0.02, rng.uniform(0.04, 0.12)), (x, -0.12, rng.uniform(0.05, h - 0.05)), bevel=0.004)
    # beyond the wall: the city far below, clouds, rain; a tank and a bulb on this roof
    box(mat("ground", (0.03, 0.03, 0.03), rough=0.3), (900, 900, 0.1), (0, 0, -18.0), bevel=0)
    for k in range(60):
        x, y = rng.uniform(-150, 150), rng.uniform(25, 260)
        sx, hh = rng.uniform(10, 24), rng.uniform(8, 40)
        box(rng.choice(M["far"]), (sx, rng.uniform(10, 20), hh), (x, y, -18 + hh / 2), bevel=0.05)
    bpy.ops.mesh.primitive_plane_add(size=1500, location=(0, 0, 130))
    put(bpy.context.object, M["cloud"])
    cyl(M["tank"], 0.66, 1.35, (-2.6, -2.4, 0.675), v=48, bevel=0.06)
    ball(M["bulb"], 0.05, (-1.7, -0.4, 2.3))
    lamp("POINT", (-1.6, -0.9, 2.2), 70, (1.0, 0.8, 0.55), radius=0.05)
    lamp("SUN", (0, 0, 100), 0.25, (0.55, 0.65, 0.95), 8, look=(30, 40, 0))
    # the current's path along the joints, top to bottom
    x, z = -1.4 + 5 * PX, h; pts = [(x, z + 0.07)]
    for r in range(ROWS - 1, -1, -1):
        z = r * PZ; pts.append((x, z))
        if r > 0:
            s = 1 if rng.random() < 0.5 else -1
            if x + s * PX / 2 > 0.35 or x + s * PX / 2 < -0.75: s = -s
            x += s * PX / 2; pts.append((x, z))
    return bricks, [Vector((px, -0.118, pz)) for px, pz in pts]


def path_rods(m, pts, r=0.012):
    n = len(pts) - 1
    return [(rod(m, p, q, r), (k + 1) / n) for k, (p, q) in enumerate(zip(pts, pts[1:]))]


def s2():                       # no rod: the current runs through the wet joints and turns water to steam
    M = mats()
    bricks, pts = parapet(M)
    R = Rain((-0.3, -0.5, 0), (3.5, 0.8, 3.0), 120, r=0.0025)
    segs = path_rods(M["cur"], pts)
    B = Bolt(Vector((0.6, -0.9, 14)), pts[0] + Vector((0, 0.118, 0)), M["bolt"], r=0.05, n=22, branches=2, seed=12)
    sm = steam_mat(); puffs = []
    for k in range(3, len(pts), 3):
        root = empty("puff", pts[k] + Vector((0, -0.02, 0)))
        for _ in range(3):
            b = ball(sm, U(0.03, 0.06), (U(-0.04, 0.04), U(-0.04, 0.0), U(-0.02, 0.04)), 1); b.parent = root
        puffs.append((root, k / (len(pts) - 1), root.location.copy()))
    fl = lamp("SUN", (5, -20, 30), 0, COLD, 12, look=(0, 0, 0))

    def up(t):
        e = pulses(t, [(0.02, 0.14)]); B.reveal(1.0 if e > 0.03 else -1.0); strength(M["bolt"], 25 + 90 * e)
        fl.energy = 3.0 * e; strength(M["cloud"], 1 + 20 * e); R.at(t)
        p = smooth(0.06, 0.7, t)
        for o, f in segs:
            o.hide_render = f > p + 1e-6
        strength(M["cur"], 30 * (1 - 0.5 * smooth(0.75, 1.0, t)))
        for root, f, home in puffs:
            g = smooth(f, f + 0.35, p + 0.25 * smooth(0.7, 1, t))
            root.scale = (0.05 + 1.6 * g,) * 3
            root.location = home + Vector((0, -0.18 * g, 0.12 * g))
            root.hide_render = g < 0.01
        camera((-0.55 + 0.1 * t, -1.9 + 0.1 * t, 0.95), (-0.18, 0, 0.55), 32)
    return up


def s3():                       # the steam bursts the bricks, the plaster flies, a wire burns
    M = mats()
    bricks, pts = parapet(M)
    R = Rain((-0.3, -0.7, 0), (4, 1.0, 3.0), 140, r=0.0025)
    segs = path_rods(M["cur"], pts)
    rng = random.Random(4); fly = []
    for b in bricks:
        c = b.location
        if c.z < 0.15 or not -0.75 < c.x < 0.35: continue
        if min((Vector((c.x, -0.118, c.z)) - p).length for p in pts) < 0.13 and rng.random() < 0.7:
            v = Vector((rng.uniform(-0.6, 0.6), -rng.uniform(0.9, 1.8), rng.uniform(0.4, 1.4)))
            w = Vector((rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(-6, 6)))
            fly.append((b, c.copy(), v, w, rng.uniform(0.08, 0.3)))
    flakes = []
    for _ in range(22):
        x = rng.choice((-0.85, 0.45)) + rng.uniform(-0.06, 0.06)
        o = box(M["plaster"], (rng.uniform(0.04, 0.12), 0.018, rng.uniform(0.04, 0.12)), (x, -0.135, rng.uniform(0.15, 1.0)), bevel=0.003)
        flakes.append((o, o.location.copy(), Vector((rng.uniform(-0.8, 0.8), -rng.uniform(0.8, 1.6), rng.uniform(0.3, 1.2))),
                       Vector((rng.uniform(-8, 8), rng.uniform(-8, 8), 0)), rng.uniform(0.1, 0.35)))
    # a wire in a PVC pipe along the wall: part of it glows and sparks
    cyl(M["white"], 0.012, 10, (0, -0.145, 0.55), rot=(0, math.pi / 2, 0), v=16, bevel=0)
    hot = glow((1.0, 0.35, 0.06), 0)
    burn = cyl(hot, 0.015, 0.42, (-0.15, -0.145, 0.55), rot=(0, math.pi / 2, 0), v=16, bevel=0)
    for x in (-1.2, -0.6, 0.0, 0.6, 1.2):
        box(M["gi"], (0.02, 0.03, 0.04), (x, -0.135, 0.55), bevel=0.003)
    spark = glow((1.0, 0.6, 0.15), 40); sparks = []
    for _ in range(36):
        o = ball(spark, rng.uniform(0.004, 0.008), (0, 0, -5), 1)
        sparks.append((o, Vector((rng.uniform(-0.35, 0.05), -0.15, 0.55)),
                       Vector((rng.uniform(-0.8, 0.8), -rng.uniform(0.2, 1.2), rng.uniform(0.2, 1.5))), rng.uniform(0.3, 0.8)))
    sm = steam_mat(); puffs = []
    for k in range(2, len(pts), 3):
        root = empty("puff", pts[k] + Vector((0, -0.1, 0.05)))
        for _ in range(4):
            b = ball(sm, U(0.05, 0.09), (U(-0.06, 0.06), U(-0.05, 0.0), U(-0.02, 0.06)), 1); b.parent = root
        puffs.append(root)

    def throw(o, p0, v, w, t0, t, k=1.3):
        tau = max(0.0, t - t0) * k
        p = p0 + v * tau + Vector((0, 0, -4.9 * tau * tau))
        if p.z < 0.04: p.z = 0.04
        o.location = p; o.rotation_euler = (w.x * tau, w.y * tau, w.z * tau)

    def up(t):
        R.at(t)
        strength(M["cur"], 30 * (1 - smooth(0.05, 0.5, t)))
        for b, p0, v, w, t0 in fly: throw(b, p0, v, w, t0, t)
        for o, p0, v, w, t0 in flakes: throw(o, p0, v, w, t0, t)
        g = smooth(0.15, 0.45, t)
        strength(hot, 30 * g * (1 - 0.5 * smooth(0.8, 1, t)))
        burn.hide_render = g < 0.02
        for o, p0, v, t0 in sparks:
            tau = (t - t0 + 1) % 0.45 if t > 0.2 else -1
            if tau < 0 or tau > 0.35: o.location = (0, 0, -5); continue
            o.location = p0 + v * tau + Vector((0, 0, -4.9 * tau * tau))
        for k, root in enumerate(puffs):
            gg = smooth(0.0 + 0.05 * k, 0.5 + 0.05 * k, t)
            root.scale = (0.3 + 1.8 * gg,) * 3
            root.location.y = -0.1 - 0.3 * gg
        k = smooth(0, 1, t)
        camera((-0.95 - 0.15 * k, -2.2 - 0.2 * k, 0.95), (-0.15, -0.2, 0.5), 28)
    return up


def s4():                       # so tall buildings get a pointed metal rod on the roof
    M = mats(); T = town(M)
    R = Rain((-8, -9, 12), (10, 10, 14), 350, r=0.005)

    def up(t):
        sky_flash(T, M, pulses(t, [(0.9, 0.98)]) * 0.4); R.at(t)
        k = smooth(0, 1, t)
        loc = Vector((-15, -16, 11)).lerp(Vector((MX - 0.75, MY - 1.05, 24.15)), k)
        look = Vector((-4, -3, 17)).lerp(Vector((MX, MY, 23.95)), k)
        camera(loc, look, 32)
    return up


def s5():                       # it does not pull lightning: the strike starts far up in the cloud
    M = mats(); T = town(M)
    R = Rain((MX + 1, MY - 1, 22), (8, 8, 10), 120, r=0.005)
    L = Bolt((-30, 80, 149), (-22, 60, 100), M["leader"], r=0.3, n=14, branches=3, seed=21)
    cam0 = TIP + Vector((1.0, -1.4, -1.6))

    def up(t):
        sky_flash(T, M, pulses(t, [(0.7, 0.8)]) * 0.25); R.at(t)
        L.reveal(smooth(0.35, 1.0, t)); strength(M["leader"], 14)
        k = smooth(0, 1, t)
        cam = cam0 + Vector((0.25, -0.25, -0.15)) * t
        d = (TIP - cam).normalized()
        dirv = (d + Vector((0.12, 0.25, 0.55)) * k).normalized()
        camera(cam, cam + dirv * 1.0, 18)
    return up


def leader(M):
    meet = TIP + Vector((0, 0, 5.0))
    return Bolt(TIP + Vector((8, 12, 124)), meet, M["leader"], r=0.07, n=44, branches=7, seed=4), meet


def s6():                       # the leader comes down in steps; a spark rises from the rod to meet it
    M = mats(); T = town(M)
    R = Rain((-1, -3.5, 18.2), (8, 6, 8), 360, r=0.005)
    L, meet = leader(M)
    st = glow((0.70, 0.76, 1.0), 16)
    streak = rod(st, TIP, TIP + Vector((0, 0, 1)), 0.03)
    side = [rod(st, Vector(p), Vector(p) + Vector((0, 0, 0.6)), 0.02) for p in ((-5.9, -4.9, PTOP), (3.35, 2.8, H + 2.0))]

    def up(t):
        steps = 12
        p = math.floor(smooth(0.0, 0.85, t) * steps + 1e-6) / steps
        L.reveal(p); strength(M["leader"], 10 + 14 * (1 - (smooth(0, 0.85, t) * steps) % 1))
        g = smooth(0.55, 0.95, t)
        streak.scale = (1, 1, max(0.01, 3.0 * g)); streak.location = TIP + Vector((0, 0, 1.5 * g))
        streak.hide_render = g < 0.01
        for o in side:
            o.hide_render = g < 0.3; o.scale = (1, 1, 0.5 + 0.5 * g)
        sky_flash(T, M, 0.15 * p * (0.6 + 0.4 * math.sin(t * 40)))
        R.at(t)
        camera((1.2, -4.2, 19.6), (MX + 0.5, MY, 27), 18)
    return up


def s7():                       # the two meet: the whole current goes into the rod, not the bricks
    M = mats(); T = town(M, overlay=True)
    R = Rain((-2, -6, 18), (8, 6, 8), 360, r=0.005)
    L, meet = leader(M)
    for o, f in L.segs: o.data.materials[0] = M["bolt"]
    lk = zigzag(meet, TIP, 9, 0.55, random.Random(2)); lk[-1] = TIP.copy()
    link_ = [rod(M["bolt"], a, b, 0.07) for a, b in zip(lk, lk[1:])]
    spans = [(0.10, 0.36), (0.42, 0.62), (0.86, 1.0)]

    def up(t):
        e = pulses(t, spans)
        L.reveal(1.0 if e > 0.03 else -1.0)
        for o in link_: o.hide_render = e <= 0.03
        strength(M["bolt"], 25 + 100 * e)
        T["flash"].energy = 3.2 * e; strength(M["cloud"], 1 + 28 * e)
        c = pulses(t, spans, 0.6)
        for o in T["over"]:
            o.hide_render = c < 0.04
        strength(M["cur"], 40 * c)
        R.at(t)
        k = smooth(0, 1, t)
        camera((-0.6 - 0.8 * k, -7.0 + 0.5 * k, 21.0 + 0.3 * k), (MX, MY, 22.6), 30)
    return up


def s8():                       # a thick strip takes it down the outside of the wall to the ground
    M = mats(); T = town(M)
    R = Rain((-9.5, -5, 0), (6, 9, 22), 600, r=0.005)
    pulse = box(M["cur"], (0.07, 0.07, 1.6), (XO, MY, 10), bevel=0.01)
    tail = box(glow((0.55, 0.78, 1.0), 4), (0.065, 0.065, 3.0), (XO, MY, 10), bevel=0.01)

    def up(t):
        R.at(t)
        p = 19.2 - 18.6 * smooth(0.05, 0.85, t)
        pulse.location.z = p; tail.location.z = p + 2.2
        strength(M["cur"], 40)
        sky_flash(T, M, pulses(t, [(0.0, 0.1)]) * 0.6)
        camera((-12.0, -7.6, p + 1.8), (-6.0, MY - 0.4, p + 0.2), 28)
    return up


def s9():                       # a thin wire would melt; the 25 mm strip does not
    M = mats()
    wallm = mat("plaster2", (0.62, 0.53, 0.41), (0.44, 0.38, 0.30), 6, 0.8, bump=0.5, bscale=60)
    box(wallm, (1.8, 0.2, 2.4), (0, 0.1, 0.8), bevel=0)
    box(M["band"], (1.8, 0.24, 0.16), (0, 0.1, 1.65), bevel=0.01)
    box(M["copper"], (0.025, 0.004, 2.4), (0.07, -0.002, 0.8), bevel=0.0008)
    for z in (0.1, 0.45, 0.8, 1.15, 1.5):
        box(M["gi"], (0.045, 0.006, 0.014), (0.07, -0.006, z), bevel=0.001)
        for dx in (-0.018, 0.018):
            cyl(M["gi"], 0.003, 0.004, (0.07 + dx, -0.009, z), rot=(math.pi / 2, 0, 0), v=12, bevel=0)
    wm = emit(mat("wire", (0.62, 0.29, 0.14), (0.42, 0.19, 0.09), 30, 0.3, 0.95), (1.0, 0.3, 0.05), 0.0)
    seg_len, top = 0.16, 1.6
    upper, lower = [], empty("lower", (-0.07, -0.004, 0.96))
    for k in range(10):
        z1 = top - k * seg_len; zc = z1 - seg_len / 2
        o = cyl(wm, 0.0016, seg_len + 0.002, (-0.07, -0.004, zc), v=10, bevel=0)
        if z1 <= 0.961:
            o.parent = lower; o.location = (0, 0, zc - 0.96)
        else:
            upper.append(o)
        box(M["gi"], (0.012, 0.004, 0.003), (-0.07, -0.006, z1), bevel=0)
    drip = glow((1.0, 0.5, 0.1), 30); drops = []
    rng = random.Random(3)
    for _ in range(10):
        drops.append((ball(drip, rng.uniform(0.002, 0.004), (0, 0, -5), 1), rng.uniform(0.5, 0.75),
                      Vector((rng.uniform(-0.03, 0.03), -rng.uniform(0.0, 0.05), rng.uniform(-0.05, 0.1)))))
    pulse = box(M["cur"], (0.027, 0.006, 0.22), (0.07, -0.003, 2.0), bevel=0.001)
    wpulse = cyl(M["cur"], 0.0024, 0.22, (-0.07, -0.004, 2.0), v=10, bevel=0)
    lamp("AREA", (-0.8, -1.0, 1.6), 30, (1.0, 0.82, 0.6), 0.5, look=(0, 0, 0.9))
    lamp("AREA", (0.9, -0.8, 1.0), 8, (0.7, 0.8, 1.0), 0.5, look=(0, 0, 0.9))

    def up(t):
        z = 1.75 - 1.9 * smooth(0.1, 0.42, t)
        pulse.location.z = z; wpulse.location.z = z
        pulse.hide_render = wpulse.hide_render = not 0.1 < t < 0.44
        strength(M["cur"], 30)
        heat = smooth(0.18, 0.48, t) * (1 - 0.75 * smooth(0.62, 1.0, t))
        b = wm.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (1.0, 0.3 + 0.6 * heat, 0.05 + 0.5 * heat * heat, 1)
        b.inputs["Emission Strength"].default_value = 45 * heat
        tau = max(0.0, t - 0.5)
        lower.location = (-0.07 + 0.02 * tau, -0.004 - 0.04 * tau, 0.96 - 2.2 * tau * tau)
        lower.rotation_euler = (0, 0.6 * tau, 0)
        if upper: upper[-1].rotation_euler = (0, 0.25 * smooth(0.5, 0.7, t), 0)
        for o, t0, v in drops:
            s = t - t0
            if s < 0: o.location = (0, 0, -5); continue
            o.location = Vector((-0.07, -0.006, 0.955)) + v * s + Vector((0, 0, -3.0 * s * s))
        camera((-0.02, -0.62, 0.95), (0.0, 0, 0.84), 38, 2.8)
    return up


def pit(M):
    """Cutaway of the ground at the foot of the wall: earth pit chamber, a 3 m pipe, layers of charcoal and salt."""
    soil, coal = soil_mat(), mat("coal", (0.015, 0.015, 0.016), (0.06, 0.055, 0.05), 25, 0.6, bump=1.0, bscale=40)
    salt = mat("salt", (0.85, 0.85, 0.82), (0.62, 0.63, 0.61), 40, 0.5, bump=0.6, bscale=90)
    for x0, x1, y0, z0, z1 in ((-7, -0.75, 0, -8, 0), (-0.05, 7, 0, -8, 0), (-0.75, -0.05, 0.7, -8, -0.5),
                               (-0.75, -0.05, 0, -8, -3.3), (-0.75, -0.05, 0.4, -0.5, 0)):
        box(soil, (x1 - x0, 4 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + 4) / 2, (z0 + z1) / 2), bevel=0)
    box(M["pave"], (14, 4, 0.06), (0, 2, 0.03), bevel=0)
    box(M["conc"], (0.8, 0.12, 0.58), (-0.4, 0.34, -0.21), bevel=0.005)
    for x in (-0.74, -0.06):
        box(M["conc"], (0.12, 0.4, 0.58), (x, 0.2, -0.21), bevel=0.005)
    box(M["frame"], (0.62, 0.62, 0.03), (-1.3, 0.75, 0.075), bevel=0.008)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.01, location=(-1.3, 0.75, 0.1))
    put(bpy.context.object, M["gi"])
    rng = random.Random(6)
    for i in range(11):
        zt = -0.5 - i * 0.25; m = coal if i % 2 == 0 else salt
        box(m, (0.7, 0.7, 0.25), (-0.4, 0.35, zt - 0.125), bevel=0)
        for _ in range(14 if i % 2 == 0 else 18):
            r = rng.uniform(0.02, 0.05) if i % 2 == 0 else rng.uniform(0.008, 0.018)
            ball(m, r, (rng.uniform(-0.72, -0.08), rng.uniform(-0.005, 0.01), rng.uniform(zt - 0.24, zt - 0.01)), 1)
    cyl(M["gi"], 0.04, 3.1, (-0.4, 0.0, -1.7), v=24, bevel=0)
    bpy.ops.mesh.primitive_cone_add(radius1=0.04, radius2=0, depth=0.14, vertices=24, location=(-0.4, 0.0, -3.32),
                                    rotation=(math.pi, 0, 0))
    put(bpy.context.object, M["gi"])
    box(M["gi"], (0.12, 0.1, 0.05), (-0.4, 0.0, -0.2), bevel=0.005)
    # the wall of the building and its strip coming down to the pit
    box(M["plaster"], (14, 2.4, 6.0), (0, 2.8, 3.0), bevel=0.01)
    box(M["band"], (14.05, 2.45, 0.5), (0, 2.8, 0.25), bevel=0.01)
    box(M["band"], (14.05, 2.5, 0.16), (0, 2.8, 3.0), bevel=0.01)
    window(M, (1.9, 1.6, 4.6), 1, -1, random.Random(4))
    window(M, (-1.7, 1.6, 2.3), 1, -1, random.Random(2))
    bar(M["copper"], (0.9, 1.535, 6.0), (0.9, 1.535, 0.064), 0.05, 0.008, 1)
    box(M["frame"], (0.14, 0.06, 0.2), (0.9, 1.52, 1.0), bevel=0.01)
    bar(M["copper"], (0.9, 1.535, 0.064), (0.9, -0.004, 0.064), 0.05, 0.008, 2)
    bar(M["copper"], (0.9, -0.004, 0.064), (0.9, -0.004, -0.25), 0.05, 0.008, 1)
    bar(M["copper"], (0.9, -0.004, -0.25), (-0.4, -0.004, -0.25), 0.05, 0.008, 1)
    bar(M["copper"], (-0.4, -0.004, -0.25), (-0.4, -0.004, -0.2), 0.05, 0.008, 1)
    lamp("AREA", (0.6, -3.0, 2.6), 160, (1.0, 0.9, 0.78), 2.0, look=(-0.4, 0.5, -1.2))
    lamp("AREA", (-2.5, -2.0, -2.5), 50, (0.7, 0.8, 1.0), 2.0, look=(-0.4, 0, -2.0))
    lamp("SUN", (0, 0, 100), 0.25, (0.55, 0.65, 0.95), 8, look=(30, 40, 0))


def s10():                      # the earth pit: a deep pipe, charcoal and salt
    M = mats(); pit(M)

    def up(t):
        k = smooth(0, 1, t)
        camera((-0.2, -2.6, 0.9 - 2.2 * k), (-0.4, 0.2, -0.7 - 1.3 * k), 24)
    return up


def s11():                      # in the wet soil the current spreads out and dies away
    M = mats(); pit(M)
    rng = random.Random(14); roots = []
    for z in (-0.8, -1.3, -1.8, -2.3, -2.8, -3.15):
        for s in (-1, 1):
            p0 = Vector((-0.4 + 0.04 * s, -0.006, z))
            end = p0 + Vector((s * rng.uniform(0.9, 2.0), 0, -rng.uniform(0.1, 0.6)))
            pts = zigzag(p0, end, 7, 0.06, rng)
            for p in pts: p.y = -0.006
            for k, (a, b) in enumerate(zip(pts, pts[1:])):
                roots.append((rod(M["cur"], a, b, 0.008), (k + 1) / 7 * 0.8 + rng.uniform(0, 0.2)))
    glowpipe = cyl(M["cur"], 0.047, 3.0, (-0.4, 0.0, -1.75), v=24, bevel=0)

    def up(t):
        p = smooth(0.05, 0.6, t)
        for o, f in roots: o.hide_render = f > p + 1e-6
        strength(M["cur"], 30 * (1 - 0.75 * smooth(0.6, 1.0, t)))
        glowpipe.hide_render = t > 0.55
        k = smooth(0, 1, t)
        camera((0.4, -3.4, -2.2 + 2.9 * k), (-0.4, 0.2, -1.9 + 2.2 * k), 22)
    return up


def s12():                      # the same rod on mobile towers; is there one on your roof?
    M = mats(); T = town(M, flash_dir=(-40, -60, 140))

    lamp("AREA", (19.5, -2.5, 15.6), 500, (1.0, 0.85, 0.65), 1.5, look=(17, 1, 24))
    lamp("AREA", (21, -6, 30), 300, (0.75, 0.82, 1.0), 4, look=(17, 1, 26))

    def up(t):
        sky_flash(T, M, 0.0, base=1.4)
        k = smooth(0, 1, t)
        camera((21.5 - 1.2 * k, -6.5 + 1.5 * k, 18.5 + 9.0 * k), (17, 1, 20.5 + 7.8 * k), 28)
    return up


run([s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12], world=world)
