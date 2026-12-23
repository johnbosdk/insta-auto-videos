"""24 Dec 2026 reel: why railway tracks sit on loose stones (track ballast).
One scene per run:  python blender/reels/2026-12-24-patri-patthar.py SCENE stills|full OUTDIR
Everything is modelled here (broad gauge track, concrete sleepers, clips, OHE masts); no outside assets."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *
from mathutils import Matrix, Euler
import numpy as np

RX, RT = 0.874, 0.182                        # rail head centre (1676 mm gauge), rail top
SL, SW, SD, GAP = 2.75, 0.25, 0.21, 0.6      # concrete sleeper length, width, depth, spacing
BT, BH, SLOPE, FZ = -0.03, 1.85, 1.5, -0.56  # ballast top, half top width, side slope, formation
TOE = BH + (BT - FZ) * SLOPE                 # ballast toe (2.645)
DR = 3.4                                     # side drain centre
U = random.uniform


def surf(x):
    ax = abs(x)
    return BT if ax <= BH else max(FZ, BT - (ax - BH) / SLOPE)


def link(o):
    bpy.context.collection.objects.link(o); return o


def omat(name, c1, c2=None, scale=8, rough=0.5, metal=0.0, bump=0.0, bscale=60):
    """Like kit.mat but the texture sticks to the object (for things that move or roll)."""
    m = mat(name, c1, c2, scale, rough, metal, bump, bscale)
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    for n in list(nt.nodes):
        if n.bl_idname == "ShaderNodeTexNoise":
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    return m


def gravel(scale=16):
    """Packed crushed stone seen from a distance: voronoi cells with dark gaps."""
    m = bpy.data.materials.new("gravel"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.82
    co = nt.nodes.new("ShaderNodeNewGeometry")
    v1 = nt.nodes.new("ShaderNodeTexVoronoi"); v1.inputs["Scale"].default_value = scale
    v2 = nt.nodes.new("ShaderNodeTexVoronoi"); v2.inputs["Scale"].default_value = scale; v2.feature = "DISTANCE_TO_EDGE"
    for v in (v1, v2):
        v.inputs["Randomness"].default_value = 0.9
        nt.links.new(co.outputs["Position"], v.inputs["Vector"])
    edge = nt.nodes.new("ShaderNodeMapRange"); edge.inputs["From Max"].default_value = 0.1
    nt.links.new(v2.outputs["Distance"], edge.inputs["Value"])
    cell = nt.nodes.new("ShaderNodeMapRange"); cell.inputs["To Min"].default_value = 0.35
    nt.links.new(v1.outputs["Color"], cell.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(edge.outputs["Result"], mul.inputs[0]); nt.links.new(cell.outputs["Result"], mul.inputs[1])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.1, 0.095, 0.09, 1)
    r.color_ramp.elements[1].position = 0.75; r.color_ramp.elements[1].color = (0.42, 0.41, 0.39, 1)
    e = r.color_ramp.elements.new(1.0); e.color = (0.55, 0.53, 0.5, 1)
    nt.links.new(mul.outputs["Value"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.9; bp.inputs["Distance"].default_value = 0.03
    nt.links.new(edge.outputs["Result"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


STONE = [((0.30, 0.30, 0.29), (0.47, 0.46, 0.44)), ((0.18, 0.18, 0.19), (0.30, 0.30, 0.31)),
         ((0.40, 0.39, 0.37), (0.58, 0.57, 0.54)), ((0.33, 0.27, 0.21), (0.46, 0.38, 0.30)),
         ((0.26, 0.16, 0.10), (0.38, 0.26, 0.17))]                       # last one: rust from brake dust
PEBBLE = [((0.30, 0.25, 0.19), (0.40, 0.34, 0.26)), ((0.22, 0.21, 0.20), (0.32, 0.31, 0.29)),
          ((0.17, 0.14, 0.11), (0.26, 0.21, 0.17)), ((0.36, 0.33, 0.29), (0.45, 0.42, 0.37))]


def mats():
    M = dict(
        concrete=omat("concrete", (0.40, 0.39, 0.36), (0.55, 0.54, 0.50), 3, 0.85, bump=0.22, bscale=150),
        drain=mat("drain", (0.22, 0.21, 0.19), (0.33, 0.32, 0.29), 3, 0.9, bump=0.3, bscale=60),
        steel=omat("steel", (0.045, 0.045, 0.045), (0.11, 0.09, 0.075), 5, 0.55, 0.6, bump=0.2, bscale=60),
        subgrade=mat("subgrade", (0.25, 0.13, 0.07), (0.34, 0.20, 0.11), 2.5, 0.95, bump=0.3, bscale=35),
        rail=omat("rail", (0.13, 0.065, 0.035), (0.25, 0.13, 0.065), 6, 0.66, 0.55, bump=0.3, bscale=90),
        shine=mat("shine", (0.66, 0.66, 0.68), rough=0.17, metal=1.0),
        rubber=mat("rubber", (0.018, 0.018, 0.02), rough=0.8),
        clip=omat("clip", (0.035, 0.035, 0.04), (0.10, 0.08, 0.06), 6, 0.45, 0.8),
        cast=omat("cast", (0.17, 0.16, 0.15), (0.27, 0.22, 0.17), 5, 0.6, 0.7, bump=0.3, bscale=60),
        moorum=mat("moorum", (0.36, 0.25, 0.15), (0.50, 0.38, 0.25), 4, 0.95, bump=0.6, bscale=30),
        ground=mat("ground", (0.20, 0.17, 0.08), (0.30, 0.29, 0.12), 0.7, 0.95, bump=0.6, bscale=25),
        soil=mat("soil", (0.15, 0.09, 0.055), (0.24, 0.15, 0.09), 2.0, 0.95, bump=0.3, bscale=30),
        blanket=mat("blanket", (0.48, 0.36, 0.21), (0.62, 0.50, 0.32), 9, 0.95, bump=0.7, bscale=45),
        mast=mat("mast", (0.42, 0.43, 0.44), (0.56, 0.57, 0.58), 2, 0.45, 0.85),
        wire=mat("wire", (0.30, 0.17, 0.09), rough=0.4, metal=1.0),
        insul=mat("insul", (0.35, 0.16, 0.08), rough=0.3, coat=0.6),
        leaf=mat("leaf", (0.04, 0.09, 0.025), (0.12, 0.19, 0.05), 3, 0.8, bump=0.8, bscale=9),
        dry=mat("dry", (0.07, 0.10, 0.03), (0.16, 0.18, 0.06), 3, 0.85, bump=0.8, bscale=9),
        bark=mat("bark", (0.11, 0.08, 0.05), rough=0.9, bump=0.5, bscale=30),
        wall=mat("wall", (0.52, 0.45, 0.36), (0.62, 0.55, 0.45), 2, 0.9, bump=0.5, bscale=10),
        gravel=gravel(),
    )
    M["stones"] = [mat(f"st{i}", a, b, 30, 0.72, bump=0.7, bscale=140) for i, (a, b) in enumerate(STONE)]
    M["ostones"] = [omat(f"ost{i}", a, b, 30, 0.72, bump=0.7, bscale=140) for i, (a, b) in enumerate(STONE)]
    M["pebbles"] = [omat(f"pb{i}", tuple(c * 0.8 for c in a), tuple(c * 0.8 for c in b), 14, 0.5, bump=0.15, bscale=60) for i, (a, b) in enumerate(PEBBLE)]
    return M


def world():
    nt = bpy.context.scene.world.node_tree
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"; s.sun_disc = False
    s.sun_elevation = math.radians(32); s.sun_rotation = math.radians(215); s.dust_density = 2.0
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.16
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    bpy.context.scene.view_settings.exposure = 0.55
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 3.6; l.color = (1.0, 0.9, 0.78); l.angle = math.radians(1.2)
    link(bpy.data.objects.new("sun", l))
    sun(215, 34)


def sun(az, el, energy=None):
    """Sun direction: comes FROM azimuth az (degrees, 0 = +x, 90 = +y) at elevation el."""
    o = bpy.data.objects["sun"]
    a, e = math.radians(az), math.radians(el)
    frm = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = (-frm).to_track_quat("-Z", "Y").to_euler()
    if energy is not None: o.data.energy = energy


def join(objs):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return bpy.context.view_layer.objects.active


def copy(o, loc, rot=None, scale=None):
    c = link(o.copy()); c.location = loc
    if rot is not None: c.rotation_euler = rot
    if scale is not None: c.scale = scale
    return c


def arrow(m, tip, toward, length, r=0.03):
    """Glowing arrow whose point is at tip, pointing along toward; scale it to make it appear."""
    me = bpy.data.meshes.new("arrow"); bm = bmesh.new()
    hl = r * 5
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.0, radius2=r * 3, depth=hl,
                          matrix=Matrix.Translation((0, 0, hl / 2)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=length - hl,
                          matrix=Matrix.Translation((0, 0, hl + (length - hl) / 2)))
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = link(bpy.data.objects.new("arrow", me)); o.location = tip
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (-Vector(toward)).to_track_quat("Z", "Y")
    return o


def grow(o, a, b, k):
    """A rod made by kit.rod(a, b) drawn from a towards b; k = 0..1."""
    k = max(0.001, k); a, b = Vector(a), Vector(b)
    o.scale = (1, 1, k); o.location = a + (b - a) * k / 2


# ---------------------------------------------------------------- the set

_BASE = {}


def base_shape(sub, round_):
    if (sub, round_) not in _BASE:
        bm = bmesh.new()
        if round_:
            bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
        else:
            bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        bm.verts.ensure_lookup_table()
        V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]
        bm.free(); _BASE[(sub, round_)] = (V, F)
    return _BASE[(sub, round_)]


def stones_mesh(items, mlist, sub=1, smooth=False, name="stones"):
    """items: (x, y, z, r, kind). One mesh of angular stones (or smooth round pebbles), built with numpy."""
    V0, F0 = base_shape(sub, smooth)
    it = np.array(items, dtype=float); n, nv = len(it), len(V0)
    rng = np.random.default_rng(n)
    r = it[:, 3]
    lo, hi = ((0.95, 0.75, 0.5), (1.2, 0.95, 0.7)) if smooth else ((0.8, 0.75, 0.55), (1.3, 1.15, 0.9))
    sc = r[:, None] * rng.uniform(lo, hi, (n, 3))
    ax, ay, az = rng.uniform(-0.5, 0.5, n), rng.uniform(-0.5, 0.5, n), rng.uniform(0, 6.3, n)
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    R = np.empty((n, 3, 3))                                   # Blender XYZ euler: Rz @ Ry @ Rx
    R[:, 0, 0] = cz * cy; R[:, 0, 1] = cz * sy * sx - sz * cx; R[:, 0, 2] = cz * sy * cx + sz * sx
    R[:, 1, 0] = sz * cy; R[:, 1, 1] = sz * sy * sx + cz * cx; R[:, 1, 2] = sz * sy * cx - cz * sx
    R[:, 2, 0] = -sy;     R[:, 2, 1] = cy * sx;                R[:, 2, 2] = cy * cx
    v = V0[None, :, :] * sc[:, None, :]
    if not smooth:
        v = v + rng.uniform(-0.22, 0.22, (n, nv, 3)) * r[:, None, None]
    v = np.einsum("nij,nvj->nvi", R, v) + it[:, None, :3]
    faces = [[a + off for a in f] for off in range(0, n * nv, nv) for f in F0]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.reshape(-1, 3).tolist(), [], faces)
    me.polygons.foreach_set("material_index", np.repeat(it[:, 4].astype(np.int32), len(F0)))
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    me.update()
    for m in mlist: me.materials.append(m)
    return link(bpy.data.objects.new(name, me))


def in_sleeper(x, y, r, shift=0.0):
    yy = (y + GAP / 2) % GAP - GAP / 2
    return abs(x - shift) < SL / 2 + 0.01 and abs(yy) < SW / 2 + 0.3 * r


def scatter(region, per_m2=760, rr=(0.022, 0.036), cut=None, skip=None, rust=True):
    """Stone positions over the ballast surface in region (x0, x1, y0, y1)."""
    x0, x1, y0, y1 = region
    out = []
    for _ in range(int((x1 - x0) * (y1 - y0) * per_m2)):
        x, y, r = U(x0, x1), U(y0, y1), U(*rr)
        if cut is not None and y < cut: continue
        if abs(x) > TOE + 0.05 or in_sleeper(x, y, r): continue
        if skip and skip(x, y): continue
        z = surf(x) + r * 0.3 - U(0.0, 0.022)
        k = random.choice((0, 0, 1, 2, 2, 3))
        if rust and abs(abs(x) - RX) < 0.35 and random.random() < 0.55: k = 4
        out.append((x, y, z, r, k))
        if abs(x) > BH - 0.1:                                 # the side slope has more surface per metre
            x2 = x + U(-0.04, 0.04); out.append((x2, y + U(-0.04, 0.04), surf(x2) + r * 0.3 - U(0.0, 0.02), r, random.choice((0, 1, 2, 3))))
    return out


def sleeper_template(M):
    parts = [box(M["concrete"], (SL, SW, SD), (0, 0, -SD / 2), bevel=0.02)]
    for s in (-1, 1):
        x = s * RX
        parts.append(box(M["rubber"], (0.17, 0.21, 0.008), (x, 0, 0.004), bevel=0))
        for side in (-1, 1):
            xs = x + side * 0.12
            parts.append(box(M["cast"], (0.05, 0.12, 0.07), (xs, 0, 0.01), bevel=0.012))
            parts.append(box(M["rubber"], (0.018, 0.1, 0.026), (x + side * 0.085, 0, 0.021), bevel=0.003))
            p = [(xs + side * 0.035, -0.045, 0.03), (xs, -0.045, 0.05), (x + side * 0.068, -0.03, 0.031),
                 (x + side * 0.068, 0.03, 0.031), (xs, 0.045, 0.05), (xs + side * 0.035, 0.045, 0.03)]
            for a, b in zip(p, p[1:]):
                parts.append(rod(M["clip"], a, b, 0.009))
    return join(parts)


def rails(M, y0, y1, xshift=0.0):
    L, yc, out = y1 - y0, (y0 + y1) / 2, []
    for s in (-1, 1):
        x = s * RX + xshift
        out += [box(M["rail"], (0.15, L, 0.012), (x, yc, 0.014), bevel=0.004),
                box(M["rail"], (0.018, L, 0.114), (x, yc, 0.076), bevel=0.003),
                box(M["rail"], (0.072, L, 0.046), (x, yc, 0.155), bevel=0.007),
                box(M["shine"], (0.06, L, 0.006), (x, yc, 0.179), bevel=0.002)]
        for side in (-1, 1):
            out.append(box(M["rail"], (0.045, L, 0.01), (x + side * 0.026, yc, 0.026), (0, side * 0.32, 0), 0.002))
            out.append(box(M["rail"], (0.04, L, 0.01), (x + side * 0.02, yc, 0.128), (0, -side * 0.3, 0), 0.002))
    return out


def tree_templates(M):
    """Three canopy shapes: clusters of lumpy leaf balls (instanced for every tree and bush)."""
    tex = bpy.data.textures.new("lumps", "CLOUDS"); tex.noise_scale = 0.28
    out = []
    for leaf in ("leaf", "dry", "leaf"):
        parts = []
        for _ in range(6):
            rr = U(0.45, 0.75)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rr, location=(U(-0.5, 0.5), U(-0.5, 0.5), U(-0.3, 0.4)))
            o = bpy.context.object
            d = o.modifiers.new("d", "DISPLACE"); d.texture = tex; d.strength = 0.4
            parts.append(put(o, M[leaf]))
        j = join(parts); j.location = (0, 0, -50); out.append(j)
    return out


def surroundings(M, y0, y1, cut=None):
    ya = y0
    yb = 0.12 if cut is not None else y0                                 # cut scenes: the stones are the face
    L = y1 - ya
    for s in (-1, 1):                                                    # cess, drains, ground
        box(M["moorum"], (DR - 0.3 - TOE + 0.4, L, 0.04), (s * (TOE - 0.4 + (DR - 0.3 - TOE + 0.4) / 2), ya + L / 2, FZ - 0.015), bevel=0)
        box(M["drain"], (0.62, L, 0.06), (s * DR, ya + L / 2, FZ - 0.42), bevel=0.01)
        for w in (-1, 1):
            box(M["drain"], (0.08, L, 0.46), (s * DR + w * 0.27, ya + L / 2, FZ - 0.2), bevel=0.01)
        box(M["soil"], (0.46, L, 0.1), (s * DR, ya + L / 2, FZ - 0.43), bevel=0)
        box(M["ground"], (60, L, 0.6), (s * (DR + 0.31 + 30), ya + L / 2, FZ - 0.3), bevel=0)
    me = bpy.data.meshes.new("bed"); bm = bmesh.new()                    # the trapezoid ballast body
    for y in (yb, y1):
        for x, z in ((-TOE, FZ - 0.01), (-BH, BT - 0.03), (BH, BT - 0.03), (TOE, FZ - 0.01)):
            bm.verts.new((x, y, z))
    bm.verts.ensure_lookup_table(); v = bm.verts
    for i in range(3):
        bm.faces.new((v[i], v[i + 1], v[i + 5], v[i + 4]))
    bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[7], v[6], v[5], v[4]))
    bm.to_mesh(me); bm.free(); me.materials.append(M["gravel"]); link(bpy.data.objects.new("bed", me))
    # overhead line: masts every 45 m on the right, wires above the track
    for ym in range(-45, int(y1), 45):
        if cut is not None and ym < cut + 1: continue
        box(M["concrete"], (0.7, 0.7, 0.5), (4.3, ym, FZ + 0.1), bevel=0.03)
        box(M["mast"], (0.2, 0.34, 7.9), (4.3, ym, FZ + 3.95), bevel=0.01)
        rod(M["mast"], (4.2, ym, 6.95), (-0.25, ym, 6.95), 0.03)
        rod(M["mast"], (4.2, ym, 5.75), (0.15, ym, 5.7), 0.03)
        rod(M["mast"], (0.15, ym, 5.7), (0.0, ym, 6.95), 0.02)
        for z in (6.95, 5.75):
            cyl(M["insul"], 0.07, 0.42, (3.85, ym, z), (0, math.pi / 2, 0), v=16, bevel=0.01)
    yw = cut if cut is not None else -40
    rod(M["wire"], (0, yw, 6.95), (0, 180, 6.95), 0.008)
    rod(M["wire"], (0, yw, 5.62), (0, 180, 5.62), 0.008)
    for yd in range(int(yw) + 2, 180, 9):
        rod(M["wire"], (0, yd, 5.62), (0, yd, 6.95), 0.003)
    # trees and bushes beyond the railway fence, a boundary wall on the left
    box(M["wall"], (0.25, 260, 2.0), (-11.0, 60, FZ + 1.0), bevel=0.02)
    box(M["concrete"], (0.35, 260, 0.1), (-11.0, 60, FZ + 2.05), bevel=0.02)
    tpl = tree_templates(M)
    for _ in range(70):
        s = random.choice((-1, 1)); x = s * U(7, 45); y = U(-20, 190)
        if cut is not None and y < cut + 4: continue
        if s < 0 and abs(x) < 11.5: x = -U(12.5, 45)
        h = U(3.5, 8.0); w = h * U(0.35, 0.5)
        cyl(M["bark"], 0.12 * w / 2, h * 0.6, (x, y, FZ + h * 0.3), v=10, bevel=0)
        copy(random.choice(tpl), (x, y, FZ + h * 0.75), (0, 0, U(0, 6)), (w, w, h * 0.32))
    for _ in range(90):
        s = random.choice((-1, 1)); x = s * U(4.6, 10.5); y = U(-15, 120)
        if cut is not None and y < cut + 1: continue
        w = U(0.25, 0.7)
        copy(random.choice(tpl), (x, y, FZ + w * 0.35), (0, 0, U(0, 6)), (w, w * U(0.8, 1.2), w * 0.6))


def track(M, y0=-12.0, y1=150.0, cut=None, stones=(), panel_shift=None):
    """The whole railway: sleepers, rails, clips, ballast, drains, masts. cut=y removes everything in front."""
    tpl = sleeper_template(M)
    sl = []
    k0 = math.ceil((cut if cut is not None else y0) / GAP)
    for k in range(k0, int(y1 / GAP)):
        sl.append(copy(tpl, (0, k * GAP, 0)))
    tpl.location = (0, 0, -60)
    ra = rails(M, y0, y1)
    surroundings(M, y0, y1, cut)
    if stones:
        stones_mesh(stones, M["stones"])
    return sl, ra


# ---------------------------------------------------------------- the seven scenes
# each builds its set and returns up(t), t from 0 to 1, which moves things and places a new camera

def s0():
    """Patri ke neeche itne saare patthar kyun hote hain?  -- push in from the track to the stones"""
    M = mats(); sun(215, 30)
    track(M, stones=scatter((-2.7, 2.7, -3.5, 7.0)) + scatter((-2.7, 2.7, 7.0, 16.0), per_m2=380, rr=(0.03, 0.045)))
    def up(t):
        k = smooth(0, 1, t)
        camera((2.5 - 1.15 * k, -2.6 + 1.4 * k, 2.15 - 1.35 * k), (0.45 + 0.4 * k, 3.6 - 2.4 * k, -0.55 + 0.35 * k),
               26 + 14 * k, 3.5)
    return up


def bogie(M):
    """Two wheelsets, side frames, springs, and the bottom of a loaded wagon. Origin = bogie centre on rail top."""
    root = link(bpy.data.objects.new("bogie", None))
    wheel_m = omat("wheel", (0.20, 0.11, 0.06), (0.30, 0.17, 0.09), 9, 0.55, 0.7, bump=0.3, bscale=70)
    tread = omat("tread", (0.55, 0.55, 0.57), rough=0.22, metal=1.0)
    body = omat("wagon", (0.22, 0.07, 0.04), (0.33, 0.12, 0.07), 3, 0.6, 0.3, bump=0.3, bscale=30)
    wheels = []
    for wy in (-1.0, 1.0):
        ws = link(bpy.data.objects.new("ws", None)); ws.parent = root; ws.location = (0, wy, 0.5)
        parts = [cyl(wheel_m, 0.085, 2.25, (0, 0, 0), (0, math.pi / 2, 0), v=32, bevel=0.01)]
        for s in (-1, 1):
            x = s * RX
            parts.append(cyl(wheel_m, 0.47, 0.13, (x + s * 0.01, 0, 0), (0, math.pi / 2, 0), v=64, bevel=0.012))
            parts.append(cyl(tread, 0.5, 0.11, (x + s * 0.015, 0, 0), (0, math.pi / 2, 0), v=96, bevel=0.01))
            parts.append(cyl(wheel_m, 0.53, 0.028, (x - s * 0.05, 0, 0), (0, math.pi / 2, 0), v=96, bevel=0.008))
            parts.append(cyl(wheel_m, 0.18, 0.2, (x - s * 0.02, 0, 0), (0, math.pi / 2, 0), v=32, bevel=0.02))
            for j in range(8):                                             # spokes-like ribs on the wheel disc
                a = j * math.pi / 4
                parts.append(box(wheel_m, (0.03, 0.05, 0.27), (x + s * 0.075, 0.33 * math.sin(a), 0.33 * math.cos(a)), (-a, 0, 0), 0.01))
        w = join(parts); w.parent = ws; w.location = (0, 0, 0); wheels.append(w)
    for s in (-1, 1):
        x = s * (RX + 0.27)
        parts = [box(M["steel"], (0.2, 3.0, 0.32), (x, 0, 0.62), bevel=0.03),
                 box(M["steel"], (0.24, 0.5, 0.28), (x, -1.0, 0.5), bevel=0.03), box(M["steel"], (0.24, 0.5, 0.28), (x, 1.0, 0.5), bevel=0.03)]
        for dy in (-0.15, 0.15):
            for dz in range(6):
                parts.append(cyl(M["clip"], 0.055, 0.03, (x, dy, 0.82 + dz * 0.045), v=20, bevel=0.005))
        f = join(parts); f.parent = root; f.location = (0, 0, 0)
    car = [box(body, (3.0, 5.6, 0.25), (0, 0, 1.15), bevel=0.02), box(body, (3.1, 5.6, 2.6), (0, 0, 2.6), bevel=0.04)]
    for yy in range(-5, 6):
        car.append(box(body, (3.18, 0.09, 2.6), (0, yy * 0.5, 2.6), bevel=0.02))
    c = join(car); c.parent = root; c.location = (0, 0, 0)
    root.location = (0, 0, RT)
    return root, wheels


def s1():
    """Train ka bhaari wazan patri se sleeper par aata hai.  -- a loaded wagon rolls by, sleepers take the push"""
    M = mats(); sun(330, 38)
    sl, _ = track(M, stones=scatter((-2.7, 2.7, -7.0, 7.0)))
    root, wheels = bogie(M)
    red = glow((1.0, 0.04, 0.01), 1.3)
    arrows = []
    for k in range(-8, 10):
        ys = k * GAP
        arrows.append((ys, arrow(red, (RX + 0.25, ys, 0.035), (0, 0, -1), 0.5, 0.034)))
    def up(t):
        yb = -2.6 + 4.4 * t
        root.location = (0, yb, RT)
        for w in wheels:
            w.rotation_euler = (-(yb + 2.6) / 0.5, 0, 0)
        for ys, a in arrows:
            load = max(math.exp(-((ys - yb - d) / 0.6) ** 2) for d in (-1.0, 1.0))
            s = max(0.001, load ** 1.5)
            a.scale = (s, s, s)
        camera((2.75, yb - 2.3, 0.62), (0.95, yb - 0.55, 0.3), 30, 4.0)
    return up


def section_soil(M, x0, x1):
    """Cut face below the formation: blanket layer between the drains, subgrade, deep earth."""
    b0, b1 = max(x0, -(DR - 0.31)), min(x1, DR - 0.31)
    box(M["blanket"], (b1 - b0, 6.0, 0.45), ((b0 + b1) / 2, 2.998, FZ - 0.235), bevel=0)
    box(M["subgrade"], (x1 - x0, 6.0, 1.1), ((x0 + x1) / 2, 2.998, FZ - 1.01), bevel=0)
    box(M["soil"], (x1 - x0, 6.0, 5.0), ((x0 + x1) / 2, 2.997, FZ - 4.06), bevel=0)
    clods = [(U(x0, x1), U(-0.01, 0.02), U(FZ - 3.2, FZ - 0.5), U(0.012, 0.03), random.choice((0, 1, 3)))
             for _ in range(int((x1 - x0) * 260))]
    stones_mesh(clods, M["stones"], name="clods")


def section_stones(x0, x1, depth=0.14, per_m3=52000):
    """Stones packed through the whole ballast cross-section just behind the cut at y = 0."""
    out = []
    for _ in range(int((x1 - x0) * (BT - FZ + 0.03) * depth * per_m3)):
        x, z, y, r = U(x0, x1), U(FZ, BT + 0.01), U(0.0, depth), U(0.022, 0.036)
        if z > surf(x) + 0.005: continue
        if abs(x) < SL / 2 + 0.01 and z > -SD - 0.01 and y < SW / 2 + 0.02: continue
        k = random.choice((0, 0, 1, 2, 2, 3))
        out.append((x, y, z, r, k))
    return out


def cut_sleeper(M):
    """The sleeper at the cut, sliced through its middle (half of it stays)."""
    box(M["concrete"], (SL, SW / 2, SD), (0, SW / 4, -SD / 2), bevel=0.01)
    for s in (-1, 1):
        box(M["rubber"], (0.17, SW / 2, 0.008), (s * RX, SW / 4, 0.004), bevel=0)


def s2():
    """Patthar is wazan ko chaudi zameen par baant dete hain.  -- cross-section, the load fans out"""
    M = mats(); sun(250, 38, 4.4)
    track(M, y0=0.0, cut=SW / 2 + 0.06, stones=scatter((-2.8, 2.8, 0.0, 9.0), cut=0.0))
    cut_sleeper(M)
    stones_mesh(section_stones(-TOE, TOE), M["stones"], name="section")
    section_soil(M, -6.0, 6.0)
    red = glow((1.0, 0.04, 0.01), 1.3); amber = glow((1.0, 0.38, 0.02), 1.5)
    tops = [arrow(red, (s * RX, -0.08, RT + 0.02), (0, 0, -1), 0.55, 0.035) for s in (-1, 1)]
    fans = []
    for s in (-1, 1):
        for j, ang in enumerate((-58, -38, -18, 0, 18, 38, 58)):
            a = (s * RX, -0.07, -SD - 0.01)
            b = (s * RX + math.tan(math.radians(ang)) * (SD + FZ) * -1, -0.07, FZ + 0.015)
            fans.append((rod(amber, a, b, 0.012), a, b, abs(ang)))
    strip = box(amber, (1.0, 0.16, 0.02), (0, -0.07, FZ + 0.005), bevel=0)
    def up(t):
        for a in tops:
            s = max(0.001, smooth(0.0, 0.18, t)); a.scale = (s, s, s)
            a.location.z = RT + 0.02 + 0.03 * smooth(0.18, 0.3, t)
        for o, a, b, ang in fans:
            grow(o, a, b, smooth(0.22 + ang / 400, 0.6 + ang / 400, t))
        strip.scale = (max(0.001, 2 * (RX + 0.62) * smooth(0.5, 0.95, t)), 1, 1)
        camera((1.15, -3.6 + 0.25 * t, 0.2), (1.15, 0.0, -0.7), 35)
    return up


def close_set(M, kind, panel):
    """Close-up at the outer end of a sleeper: the shoulder stones (angular) or pebbles (round), as
    separate objects so they can move. Returns the list of (object, x, y, z, r)."""
    shapes = []
    for _ in range(8):
        me = bpy.data.meshes.new("rock"); bm = bmesh.new()
        if kind == "angular":
            vs = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)["verts"]
            for v in vs:
                v.co += Vector((U(-0.25, 0.25), U(-0.25, 0.25), U(-0.25, 0.25)))
        else:
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
            for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.materials.append(M["ostones"][0]); shapes.append(me)
    mlist = M["ostones"] if kind == "angular" else M["pebbles"]
    out = []
    def place(x, y, r):
        if in_sleeper(x, y, r) or abs(x) > TOE + 0.05: return
        z = surf(x) + r * 0.32 - U(0.0, 0.02)
        o = link(bpy.data.objects.new("s", random.choice(shapes)))
        if kind == "angular":
            o.scale = (r * U(0.85, 1.3), r * U(0.75, 1.1), r * U(0.6, 0.9))
        else:
            o.scale = (r * U(1.0, 1.25), r * U(0.8, 0.95), r * U(0.55, 0.7))
        o.rotation_euler = (U(-0.4, 0.4), U(-0.4, 0.4), U(0, 6.3)); o.location = (x, y, z)
        o.material_slots[0].link = "OBJECT"
        if kind == "angular":
            o.material_slots[0].material = mlist[4] if abs(x - RX) < 0.3 and random.random() < 0.5 else \
                mlist[random.choice((0, 0, 1, 2, 2, 3))]
        else:
            o.material_slots[0].material = random.choice(mlist)
        out.append([o, x, y, z, r, o.rotation_euler.copy()])
    for _ in range(int(2.5 * 3.6 * 820)):
        place(U(0.35, 2.85), U(-1.4, 2.2), U(0.022, 0.036))
    return out


def shoulder_scene(kind):
    M = mats(); sun(300, 30)
    far = scatter((-2.8, 2.8, -5.0, 9.0), skip=lambda x, y: 0.35 < x < 2.85 and -1.4 < y < 2.2, rust=True)
    if kind == "round":
        items = [(x, y, z, r, k % 4) for x, y, z, r, k in far]
        tpl = sleeper_template(M); sl = [copy(tpl, (0, k * GAP, 0)) for k in range(-20, 250)]; tpl.location = (0, 0, -60)
        ra = rails(M, -12, 150); surroundings(M, -12, 150)
        stones_mesh(items, M["pebbles"], sub=2, smooth=True, name="pebbles")
    else:
        sl, ra = track(M, stones=far)
    near = close_set(M, kind, sl)
    blue = glow((1.0, 0.1, 0.01), 1.3)
    push = arrow(blue, (RX - 0.05, 0.0, 0.16), (1, 0, 0), 0.45, 0.034)
    movers = list(sl) + ra
    base = {o.name: o.location.copy() for o in movers}
    def up(t):
        a = smooth(0.05, 0.22, t)
        if kind == "angular":
            shift = 0.006 * math.sin(t * 60) * math.exp(-max(0, t - 0.3) * 5) * smooth(0.28, 0.32, t)
        else:
            shift = 0.32 * smooth(0.3, 0.8, t)
        jab = 0.05 * smooth(0.22, 0.3, t) if kind == "angular" else 0.0
        push.scale = (max(0.001, a),) * 3
        push.location = (RX - 0.05 + shift + jab * (1 - smooth(0.3, 0.5, t)), 0.0, 0.16)
        for o in movers:
            o.location = base[o.name] + Vector((shift, 0, 0))
        if kind == "round":
            face = SL / 2 + shift
            for s in near:
                o, x, y, z, r, rot = s
                yy = (y + GAP / 2) % GAP - GAP / 2
                d = 0.0
                if x > SL / 2 - 0.05 and abs(yy) < SW / 2 + r * 0.8:
                    d = max(0.0, face - (x - r))
                    if d > 0: d *= 1.6                              # shoved, then rolls down the slope
                elif abs(yy) < SW / 2 + 0.12 and x < SL / 2:
                    d = shift * 0.4 * max(0.0, 1 - (abs(yy) - SW / 2) / 0.12)
                nx = x + d
                o.location = (nx, y, surf(nx) + r * 0.32 if nx > BH else z)
                o.rotation_euler = (rot.x, rot.y + d / r, rot.z)
        camera((1.45 + 0.08 * t, -1.9, 1.05), (1.4, 0.45, -0.1), 26, 4.5)
    return up


def s3():
    """Nukile kinare aapas mein phanskar sleeper ko jakde rakhte hain.  -- push, the track holds"""
    return shoulder_scene("angular")


def s4():
    """Gol kankad hote, toh khisak jaate.  -- the same push on round pebbles: the track slides"""
    return shoulder_scene("round")


def s5():
    """Baarish ka paani beech ki jagah se nikal jaata hai, keechad nahin banta.  -- rain drains through"""
    M = mats(); sun(250, 40, 2.4)
    nt = bpy.context.scene.world.node_tree; nt.nodes["Background"].inputs["Strength"].default_value = 0.32
    track(M, y0=0.0, cut=SW / 2 + 0.06, stones=scatter((-2.8, 2.8, 0.0, 9.0), cut=0.0))
    cut_sleeper(M)
    stones_mesh(section_stones(0.3, TOE), M["stones"], name="section")
    section_soil(M, -1.5, 6.0)
    water = glow((0.03, 0.35, 1.0), 1.6)
    rainm = glow((0.6, 0.75, 1.0), 0.25)
    drops = []
    for i in range(46):                                      # each drop: down through the gaps, then out to the drain
        x = U(0.8, BH + 0.55); zt = surf(x) + 0.02
        pts, z, xx = [(x, zt + 0.25)], zt, x
        while z > FZ + 0.05:
            z -= U(0.06, 0.12); xx += U(-0.05, 0.07); pts.append((xx, max(z, FZ + 0.04)))
        pts += [(TOE + 0.1, FZ + 0.03), (DR - 0.3, FZ + 0.06), (DR - 0.12, FZ - 0.05), (DR, FZ - 0.3)]
        bpy.ops.mesh.primitive_uv_sphere_add(radius=U(0.016, 0.024), segments=12, ring_count=8)
        d = put(bpy.context.object, water); d.scale = (1.3, 1.3, 1.8)
        drops.append((d, pts, U(0.0, 0.55), U(0.4, 0.6)))
    rain = []
    for i in range(130):
        rp = (U(0.5, 3.9), U(-2.2, -0.15), U(0, 1))
        rain.append((rod(rainm, (0, 0, 0), (0, 0, 0.16), 0.0025), rp))
    level = box(glow((0.03, 0.3, 0.9), 0.5), (0.44, 9.0, 0.02), (DR, 4.5, FZ - 0.38), bevel=0)
    flow = box(water, (1.0, 0.1, 0.014), (0, -0.05, FZ + 0.012), bevel=0)       # water running out on the formation
    def along(pts, k):
        seg = [(Vector(a) - Vector(b)).length for a, b in zip(pts, pts[1:])]
        L, acc = sum(seg) * k, 0.0
        for (a, b), s in zip(zip(pts, pts[1:]), seg):
            if acc + s >= L:
                f = (L - acc) / s; return Vector(a).lerp(Vector(b), f)
            acc += s
        return Vector(pts[-1])
    def up(t):
        for d, pts, t0, dur in drops:
            k = (t - t0) / dur
            if 0 <= k <= 1:
                p = along(pts, k); d.location = (p.x, -0.05, p.y); d.hide_render = False
            else:
                d.hide_render = True
        for r, (x, y, ph) in rain:
            f = (ph + t * 3.0) % 1.0
            z = 1.9 - 2.0 * f
            r.location = (x, y, max(surf(x) + 0.08, z)); r.hide_render = z < surf(x) + 0.08
        level.location.z = FZ - 0.4 + 0.12 * smooth(0.35, 1.0, t)
        x0, x1 = 0.9, 0.9 + (DR - 0.2 - 0.9) * smooth(0.25, 0.75, t)
        flow.scale.x = max(0.001, x1 - x0); flow.location.x = (x0 + x1) / 2
        camera((2.25, -3.3 + 0.2 * t, 0.25), (2.25, 0.0, -0.7), 28)
    return up


def s6():
    """Aapne kabhi patri ke patthar dhyaan se dekhe hain?  -- close over the stones, rise to the long track"""
    M = mats(); sun(235, 22, 3.6)
    track(M, stones=scatter((-2.7, 2.7, -3.0, 6.0)) + scatter((-2.7, 2.7, 6.0, 18.0), per_m2=380, rr=(0.03, 0.045)))
    loco = omat("loco", (0.42, 0.07, 0.05), (0.52, 0.12, 0.08), 3, 0.45, 0.3)
    root = link(bpy.data.objects.new("loco", None))
    parts = [box(loco, (3.05, 17.0, 2.9), (0, 8.5, 2.35), bevel=0.08), box(M["rubber"], (2.6, 15.0, 0.7), (0, 8.5, 0.6), bevel=0.05),
             box(M["rubber"], (2.4, 0.1, 0.8), (0, -0.02, 3.0), bevel=0.02)]
    for x in (-0.7, 0.7):
        parts.append(cyl(glow((1.0, 0.95, 0.8), 30.0), 0.12, 0.06, (x, -0.04, 3.6), (math.pi / 2, 0, 0), v=24, bevel=0))
    j = join(parts); j.parent = root
    def up(t):
        k = smooth(0, 1, t)
        root.location = (0, 95 - 14 * t, RT)
        camera((1.7 + 0.9 * k, -0.9 - 1.8 * k, 0.55 + 1.75 * k), (0.9 - 0.6 * k, 0.6 + 6.0 * k, -0.05 + 0.25 * k), 34 - 6 * k, 3.2)
    return up


run([s0, s1, s2, s3, s4, s5, s6], world=world)
