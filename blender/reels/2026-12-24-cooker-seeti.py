"""24 Dec 2026 (20:30) reel: what if the pressure cooker's whistle hole gets blocked? (the safety valve)
One scene per run:  python blender/reels/2026-12-24-cooker-seeti.py SCENE stills|full OUTDIR
Everything is modelled here (glass-top gas stove, cooker, whistle, Indian kitchen); no outside assets.
Ten scenes. Units: 1 = 10 cm, so the cooker is 22 cm wide."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *

TAU = 2 * math.pi
U = random.uniform
ZB = 0.45                      # cooker base (top of the pan support)
R, T, H = 1.10, 0.05, 1.55     # cooker outer radius, wall, body height
Z0 = ZB + H                    # rim
LIQ = ZB + 0.75                # dal level inside
TIP = Z0 + 0.42                # tip of the vent tube (the whistle sits on it)
BORE = 0.03
SV = (-0.52, 0.30)             # safety valve on the lid (back left)
HANDLE = math.radians(25)
LID_OUT = [(0.075, 0.155), (0.5, 0.14), (0.9, 0.09), (R + 0.07, 0.055)]


def link(o):
    bpy.context.collection.objects.link(o); return o


def omat(name, c1, c2=None, scale=8, rough=0.5, metal=0.0, **kw):
    """Like kit.mat but the texture sticks to the object (for things that move)."""
    m = mat(name, c1, c2, scale, rough, metal, **kw)
    nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord")
    for n in list(nt.nodes):
        if n.bl_idname == "ShaderNodeTexNoise":
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    return m


def lid_z(r):
    for (r1, z1), (r2, z2) in zip(LID_OUT, LID_OUT[1:]):
        if r <= r2:
            return Z0 + z1 + (z2 - z1) * (r - r1) / (r2 - r1)
    return Z0 + LID_OUT[-1][1]


def ccw(prof):
    a = sum(r1 * z2 - r2 * z1 for (r1, z1), (r2, z2) in zip(prof, prof[1:] + prof[:1]))
    return prof if a > 0 else prof[::-1]


def lathe(m, prof, z=0.0, cut=False, capm=None, n=96, xy=(0, 0), name="lathe"):
    """Solid of revolution of a closed (r, z) outline. cut=True keeps only the back half (y >= 0) and closes
    the cut with capm, like a cutaway drawing. Corners sharper than 35 degrees stay crisp."""
    prof = ccw([(max(r, 0.0), zz + z) for r, zz in prof])
    a0, a1 = (0.0, math.pi) if cut else (0.0, TAU)
    angs = [a0 + (a1 - a0) * k / n for k in range(n + 1 if cut else n)]
    na, npt = len(angs), len(prof)
    me = bpy.data.meshes.new(name); bm = bmesh.new()

    def sharp(i):
        (ra, za), (rb, zb), (rc, zc) = prof[i - 1], prof[i], prof[(i + 1) % npt]
        d1, d2 = Vector((rb - ra, zb - za)), Vector((rc - rb, zc - zb))
        return d1.length < 1e-9 or d2.length < 1e-9 or d1.angle(d2) > math.radians(35)

    def ring(r, zz):
        return [bm.verts.new((r * math.cos(a), r * math.sin(a), zz)) for a in angs]
    rin, rout = [], []
    for i, (r, zz) in enumerate(prof):
        a = ring(r, zz); rin.append(a); rout.append(ring(r, zz) if sharp(i) else a)
    for i in range(npt):
        j = (i + 1) % npt
        if prof[i][0] < 1e-5 and prof[j][0] < 1e-5:
            continue
        A, B = rout[i], rin[j]
        for k in range(na - 1 if cut else na):
            k2 = (k + 1) % na
            f = bm.faces.new((A[k], A[k2], B[k2], B[k])); f.smooth = True
    if cut:
        for a, rev in ((a0, False), (a1, True)):
            vs = [bm.verts.new((r * math.cos(a), r * math.sin(a), zz)) for r, zz in prof]
            f = bm.faces.new(vs[::-1] if rev else vs); f.material_index = 1 if capm else 0
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.location = (xy[0], xy[1], 0)
    me.materials.append(m)
    if capm:
        me.materials.append(capm)
    return o


def steam(dens=6.0, ball=True):
    """Soft white volume. Object colour red = strength (fade), so one material serves many puffs."""
    m = bpy.data.materials.new("steam"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"]); L = nt.links.new
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (0.93, 0.95, 0.98, 1); v.inputs["Anisotropy"].default_value = 0.35
    tc, oi = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeObjectInfo")
    off = nt.nodes.new("ShaderNodeVectorMath"); off.operation = "ADD"
    L(tc.outputs["Object"], off.inputs[0]); L(oi.outputs["Random"], off.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 2.2 if ball else 3.0; nz.inputs["Detail"].default_value = 4
    L(off.outputs["Vector"], nz.inputs["Vector"])
    cl = nt.nodes.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.38; cl.inputs["From Max"].default_value = 0.68
    L(nz.outputs["Fac"], cl.inputs["Value"])
    sep = nt.nodes.new("ShaderNodeSeparateColor"); L(oi.outputs["Color"], sep.inputs["Color"])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    L(sep.outputs["Red"], m1.inputs[1])
    if ball:
        ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(tc.outputs["Object"], ln.inputs[0])
        fall = nt.nodes.new("ShaderNodeMapRange")
        fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = 0.3, 1.0
        fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 1.0, 0.0
        L(ln.outputs["Value"], fall.inputs["Value"])
        m0 = nt.nodes.new("ShaderNodeMath"); m0.operation = "MULTIPLY"
        L(fall.outputs["Result"], m0.inputs[0]); L(cl.outputs["Result"], m0.inputs[1]); L(m0.outputs[0], m1.inputs[0])
    else:
        L(cl.outputs["Result"], m1.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = dens; m2.name = "dens"
    L(m1.outputs[0], m2.inputs[0]); L(m2.outputs[0], v.inputs["Density"])
    L(v.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    return m, nz


def flame_mat():
    m = bpy.data.materials.new("flame"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (0.16, 0.38, 1.0, 1)
    e.inputs["Strength"].default_value = 16
    tr, ad = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(e.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def tiles(c1, c2, axis="x", size=2.0):
    """Square glazed wall tiles with grout; axis = the horizontal direction of the wall."""
    m = bpy.data.materials.new("tiles"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = 0.16; b.inputs["Coat Weight"].default_value = 0.3
    co, sp, cb = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    L(co.outputs["Position"], sp.inputs[0]); L(sp.outputs["X" if axis == "x" else "Y"], cb.inputs["X"]); L(sp.outputs["Z"], cb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
    br.inputs["Scale"].default_value = 1 / size
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.022; br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (0.55, 0.54, 0.5, 1)
    L(cb.outputs[0], br.inputs["Vector"]); L(br.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.invert = True; bp.inputs["Strength"].default_value = 0.4
    bp.inputs["Distance"].default_value = 0.02
    L(br.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mats():
    M = dict(
        alu=omat("alu", (0.50, 0.50, 0.51), (0.64, 0.64, 0.65), 5, 0.28, 1.0, bump=0.03, bscale=400),
        steel=omat("steel", (0.60, 0.60, 0.62), (0.74, 0.74, 0.76), 6, 0.16, 1.0),
        bake=omat("bake", (0.012, 0.012, 0.014), (0.032, 0.030, 0.032), 12, 0.3),
        rubber=mat("rubber", (0.02, 0.02, 0.022), rough=0.8),
        cut=mat("cut", (0.22, 0.035, 0.008), (0.28, 0.05, 0.012), 14, 0.6),
        dal=omat("dal", (0.82, 0.52, 0.06), (0.66, 0.38, 0.03), 6, 0.3, coat=0.5),
        froth=omat("froth", (0.95, 0.80, 0.38), (0.86, 0.66, 0.22), 9, 0.15, coat=0.6),
        brass=mat("brass", (0.55, 0.36, 0.12), (0.40, 0.24, 0.08), 9, 0.38, 1.0),
        enamel=mat("enamel", (0.02, 0.02, 0.02), (0.05, 0.045, 0.04), 20, 0.35),
        iron=mat("iron", (0.015, 0.015, 0.016), (0.05, 0.045, 0.04), 18, 0.42, bump=0.3, bscale=90),
        glass=mat("glass", (0.008, 0.008, 0.01), rough=0.05, coat=1.0),
        granite=mat("granite", (0.02, 0.02, 0.022), (0.22, 0.20, 0.19), 45, 0.2, bump=0.05, bscale=200, coat=0.3),
        lam=mat("lam", (0.40, 0.27, 0.16), (0.50, 0.35, 0.22), 1.5, 0.45),
        wood=mat("wood", (0.33, 0.17, 0.07), (0.47, 0.27, 0.12), 3, 0.5, bump=0.1, bscale=40),
        white=mat("white", (0.80, 0.80, 0.78), rough=0.4),
        hose=mat("hose", (0.85, 0.25, 0.04), (0.7, 0.18, 0.03), 10, 0.55),
        tiles=tiles((0.035, 0.10, 0.115), (0.045, 0.12, 0.135), "x"),
        tiles_y=tiles((0.035, 0.10, 0.115), (0.045, 0.12, 0.135), "y"),
        flame=flame_mat())
    lq = mat("liquid", (0.92, 0.62, 0.10), rough=0.05)
    b = lq.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.75; b.inputs["IOR"].default_value = 1.33
    bb = mat("bubble", (0.95, 0.95, 0.95), rough=0.03)
    b = bb.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.9; b.inputs["IOR"].default_value = 1.2
    M["liquid"], M["bubble"] = lq, bb
    return M


def world():
    sc = bpy.context.scene
    sc.cycles.volume_step_rate = 1.5
    nt = sc.world.node_tree
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"
    s.sun_elevation = math.radians(30); s.sun_rotation = math.radians(200); s.sun_intensity = 0.3
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = 0.2
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    light("AREA", (-6, -7, 9), 900, (1.0, 0.95, 0.88), 6.0, look=(0, 0, 1.5))     # ceiling / window light
    light("AREA", (7, -5, 5), 300, (0.86, 0.91, 1.0), 4.0, look=(0, 0, 1.5))       # soft fill
    light("AREA", (0.8, 3.2, 3.8), 260, (1.0, 0.93, 0.82), 2.0, look=(0, 0, 2.7))  # behind: lights up the steam
    [o for o in bpy.data.objects if o.type == "LIGHT"][-1].visible_camera = False


# ------------------------------------------------------------------ the set

def grate(M, x):
    for k in range(5):
        a = TAU * k / 5 + 0.3; c, s = math.cos(a), math.sin(a)
        box(M["iron"], (0.75, 0.09, 0.09), (x + 0.88 * c, 0.88 * s, ZB - 0.045), (0, 0, a), bevel=0.02)
        box(M["iron"], (0.1, 0.09, ZB), (x + 1.22 * c, 1.22 * s, ZB / 2), (0, 0, a), bevel=0.02)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=0.045, location=(x, 0, 0.05))
    put(bpy.context.object, M["iron"])


def stove(M, flame):
    box(M["glass"], (7.4, 4.4, 0.1), (-1.8, 0.2, -0.05), bevel=0.03)
    box(M["steel"], (7.5, 4.5, 0.82), (-1.8, 0.2, -0.51), bevel=0.04)
    flames = []
    for x in (0.0, -3.6):
        lathe(M["brass"], [(0, 0), (0.44, 0), (0.46, 0.05), (0.42, 0.11), (0, 0.12)], xy=(x, 0))
        lathe(M["enamel"], [(0, 0.11), (0.31, 0.11), (0.32, 0.15), (0, 0.165)], xy=(x, 0))
        grate(M, x)
        cyl(M["enamel"], 0.3, 0.22, (x, -2.13, -0.5), (math.pi / 2, 0, 0), v=32, bevel=0.03)
        box(M["steel"], (0.07, 0.05, 0.34), (x, -2.25, -0.5), bevel=0.01)
    box(M["steel"], (1.2, 0.04, 0.25), (1.2, -2.06, -0.5), bevel=0.01)              # igniter button plate
    if flame:
        for k in range(28):
            a = TAU * k / 28
            bpy.ops.mesh.primitive_cone_add(radius1=0.04, radius2=0.0, depth=0.2, vertices=12,
                                            location=(0.47 * math.cos(a), 0.47 * math.sin(a), 0.14),
                                            rotation=(0, math.radians(62), a))
            o = put(bpy.context.object, M["flame"]); flames.append((o, U(0, TAU)))
        light("POINT", (0, 0, 0.25), 6, (0.3, 0.5, 1.0))
    def tick(t):
        for o, ph in flames:
            k = 1 + 0.18 * math.sin(t * 40 + ph) + 0.08 * math.sin(t * 97 + 2 * ph)
            o.scale = (1, 1, k)
    return tick


def props(M):
    lathe(M["steel"], [(0, 0), (1.0, 0), (1.02, 0.05), (1.02, 0.42), (0, 0.45)], -0.92, xy=(-6.9, -1.0))   # masala dabba
    lathe(M["steel"], [(0.0, 0.45), (0.25, 0.45), (0.25, 0.5), (0, 0.5)], -0.92, xy=(-6.9, -1.0))
    lathe(M["steel"], [(0, 0), (0.30, 0), (0.36, 1.05), (0.335, 1.05), (0.275, 0.05), (0, 0.05)], -0.92, xy=(2.7, 2.4))  # tumbler
    lathe(M["steel"], [(0, 0), (0.35, 0), (0.56, 0.3), (0.53, 0.3), (0.33, 0.03), (0, 0.03)], -0.92, xy=(3.0, -1.5))   # katori
    cyl(M["dal"], 0.465, 0.02, (3.0, -1.5, -0.92 + 0.22), v=48, bevel=0)
    cyl(M["wood"], 1.05, 0.16, (6.6, 0.8, -0.92 + 0.26), v=64, bevel=0.03)                                        # chakla
    for k in range(3):
        a = TAU * k / 3
        cyl(M["wood"], 0.12, 0.18, (6.6 + 0.7 * math.cos(a), 0.8 + 0.7 * math.sin(a), -0.92 + 0.09), v=16, bevel=0.02)
    cyl(M["wood"], 0.11, 2.6, (6.4, 0.6, -0.92 + 0.45), (0, math.pi / 2, 0.3), v=24, bevel=0.04)                  # belan
    pts = [(1.8, 1.9, -0.45), (2.4, 2.9, -0.82), (5.0, 3.35, -0.84), (9.0, 3.5, -0.84), (12.5, 3.6, -0.84)]       # LPG hose
    for a, b in zip(pts, pts[1:]):
        rod(M["hose"], a, b, 0.09)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=b); put(bpy.context.object, M["hose"])
    box(M["wood"], (8.0, 1.4, 0.18), (-5.0, 3.1, 6.0), bevel=0.03)                                               # shelf
    for k, x in enumerate((-8.0, -6.6, -5.2, -3.6)):
        h = (1.3, 1.1, 0.9, 1.25)[k]
        lathe(M["steel"], [(0, 0), (0.55, 0), (0.56, h), (0, h)], 6.09, xy=(x, 3.1))
        lathe(M["steel"], [(0, h), (0.57, h), (0.57, h + 0.1), (0.15, h + 0.12), (0, h + 0.2)], 6.09, xy=(x, 3.1))
    box(M["white"], (2.2, 0.14, 1.3), (5.8, 3.77, 3.2), bevel=0.04)                                              # switchboard
    for k in range(4):
        box(M["enamel"], (0.26, 0.06, 0.42), (5.05 + 0.5 * k, 3.69, 3.3), bevel=0.02)


def kitchen(M, flame=True):
    box(M["granite"], (60, 7.2, 0.5), (0, 0.2, -1.17), bevel=0.03)
    box(M["lam"], (60, 0.4, 10), (0, -3.15, -6.45), bevel=0.02)
    for x in range(-25, 30, 5):
        box(M["steel"], (0.08, 0.1, 0.9), (x, -3.4, -2.2), bevel=0.02)
    box(M["tiles"], (60, 0.2, 30), (0, 3.9, 13.5), bevel=0)
    box(M["tiles_y"], (0.2, 20, 30), (13, -6, 13.5), bevel=0)
    tick = stove(M, flame)
    props(M)
    return tick


def cooker(M, cut=False):
    """Pressure cooker on the right burner. cut=True: section through the middle, front half removed."""
    cm = M["cut"] if cut else None
    P = {}
    P["body"] = lathe(M["alu"], [(0, 0), (R - 0.04, 0), (R, 0.04), (R, H - 0.02), (R + 0.02, H), (R - T, H),
                                 (R - T, 0.13), (R - T - 0.03, 0.10), (0, 0.10)], ZB, cut, cm)
    lid = link(bpy.data.objects.new("lid", None)); P["lid"] = lid
    parts = [lathe(M["alu"], LID_OUT + [(R + 0.07, -0.12), (R + 0.035, -0.12), (R + 0.035, 0.04), (0.9, 0.06),
                                        (0.5, 0.11), (0.075, 0.125)], Z0, cut, cm),
             lathe(M["rubber"], [(R - 0.05, 0), (R + 0.035, 0), (R + 0.035, 0.04), (R - 0.05, 0.04)], Z0, cut, M["rubber"]),
             lathe(M["steel"], [(BORE, 0.09), (0.07, 0.09), (0.07, 0.15), (0.12, 0.15), (0.12, 0.19), (0.06, 0.20),
                                (0.055, 0.42), (BORE, 0.42)], Z0, cut, cm)]
    w = lathe(M["bake"], [(0.0, 0.725), (0.06, 0.72), (0.09, 0.68), (0.10, 0.62), (0.17, 0.58), (0.175, 0.36),
                          (0.165, 0.34), (0.095, 0.34), (0.09, 0.35), (0.09, 0.425), (0.0, 0.425)], 0, cut, cm)
    w.location.z = Z0; P["whistle"] = w
    rs = math.hypot(*SV); zs = lid_z(rs)
    parts.append(cyl(M["steel"], 0.1, 0.05, (SV[0], SV[1], zs + 0.015), v=6, bevel=0.01))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.062, minor_radius=0.017, location=(SV[0], SV[1], zs + 0.045))
    parts.append(put(bpy.context.object, M["rubber"]))
    plug = lathe(M["steel"], [(0, 0), (0.05, 0), (0.055, 0.04), (0.04, 0.07), (0, 0.08)], 0, False)
    plug.location = (SV[0], SV[1], zs + 0.03); P["plug"] = plug; P["sv"] = Vector((SV[0], SV[1], zs + 0.07))
    for o in parts + [w, plug]:
        o.parent = lid
    hroot = link(bpy.data.objects.new("handles", None)); hroot.rotation_euler = (0, 0, HANDLE)
    hs = [box(M["bake"], (1.7, 0.26, 0.26), (R + 1.05, 0, Z0 - 0.26), bevel=0.07),
          box(M["steel"], (0.4, 0.3, 0.2), (R + 0.12, 0, Z0 - 0.26), bevel=0.03),
          box(M["bake"], (1.55, 0.2, 0.13), (R + 0.95, 0, Z0 - 0.06), bevel=0.05),
          box(M["steel"], (0.34, 0.22, 0.06), (R + 0.1, 0, Z0 + 0.035), bevel=0.02)]
    if not cut:
        hs.append(box(M["bake"], (0.55, 0.45, 0.12), (-(R + 0.25), 0, Z0 - 0.25), bevel=0.05))
    for o in hs:
        o.parent = hroot
    return P


def crust(M):
    """Dried dal froth around the whistle: it came up the vent."""
    random.seed(5)
    for k in range(9):
        a, r = math.radians(U(-150, -30)), U(0.13, 0.32)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(r * math.cos(a), r * math.sin(a), lid_z(r) + 0.004))
        o = put(bpy.context.object, M["dal"]); o.scale = (U(0.04, 0.07), U(0.03, 0.05), 0.012); o.rotation_euler.z = a
    for k in range(4):
        a = math.radians(-120 + 25 * k)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0.12 * math.cos(a), 0.12 * math.sin(a), Z0 + 0.19))
        o = put(bpy.context.object, M["dal"]); o.scale = (0.025, 0.025, 0.05)


class Jet:
    """Steam puffs that travel along path(age, seed) -> (location, size, strength), emitted while on(time)."""
    def __init__(self, m, n, rate):
        self.rate, self.p = rate, []
        for j in range(n):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=2, location=(0, 0, -50))
            o = bpy.context.object; o.data.materials.append(m); self.p.append((o, j / n, U(0, 1)))

    def update(self, t, path, on=lambda t: 1.0):
        for o, ph, sd in self.p:
            age = (t * self.rate + ph) % 1.0
            k = on(t - age / self.rate)
            loc, size, s = path(age, sd)
            o.location = loc; o.scale = (size,) * 3; o.color = (s * k, 0, 0, 1)
            o.hide_render = s * k < 0.01


def whistle_path(lift, big=1.0):
    def path(a, sd):
        th = sd * TAU; r = 0.17 + 0.45 * a * big
        z = TIP + lift + 0.03 + 1.7 * big * a ** 1.25
        return (r * math.cos(th), r * math.sin(th), z), (0.07 + 0.36 * a) * big, (1 - a) ** 1.4 * smooth(0, 0.08, a)
    return path


def bore_path(z0, z1):
    def path(a, sd):
        return (0.0, 0.004, z0 + (z1 - z0) * a), 0.026, smooth(0, 0.15, a) * smooth(1.0, 0.85, a)
    return path


def insides(M, fill_mat):
    """Dal boiling in the cut cooker, steam in the space above. Returns update(t)."""
    lathe(M["liquid"], [(0, ZB + 0.10), (R - T - 0.004, ZB + 0.10), (R - T - 0.004, LIQ), (0, LIQ)], 0, True, M["liquid"])
    lathe(fill_mat, [(0, LIQ + 0.005), (R - T - 0.006, LIQ + 0.005), (R - T - 0.006, Z0 + 0.03), (0.9, Z0 + 0.055),
                     (0.5, Z0 + 0.105), (0.08, Z0 + 0.12), (0, Z0 + 0.12)], 0, True)
    random.seed(8)
    bub, grains, domes = [], [], []
    for _ in range(60):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=2)
        o = put(bpy.context.object, M["bubble"]); s = U(0.015, 0.045); o.scale = (s, s, s)
        bub.append((o, U(-0.95, 0.95), U(0.02, 0.12), U(0, 1), U(0.9, 1.6)))
    for _ in range(26):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=12, ring_count=8)
        o = put(bpy.context.object, M["dal"]); o.scale = (0.04, 0.026, 0.026)
        grains.append((o, U(0.3, 0.6) * random.choice((-1, 1)), U(0.03, 0.3), U(0, TAU), U(0.15, 0.3)))
    for _ in range(24):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=8)
        o = put(bpy.context.object, M["bubble"]); a, r = U(0.05, math.pi - 0.05), U(0.05, 0.95)
        domes.append((o, r * math.cos(a), r * math.sin(a), U(0, 1)))

    def up(t, boil=1.0):
        h = LIQ - ZB - 0.16
        for o, x, y, ph, sp in bub:
            f = (ph + t * sp * 1.6 * boil) % 1.0
            o.location = (x + 0.03 * math.sin(f * 9), y, ZB + 0.13 + h * f)
        for o, cx, y, ph, r in grains:
            a = ph + t * 3.0 * boil * (1 if cx > 0 else -1)
            o.location = (cx + r * math.cos(a), y, ZB + 0.45 + 0.6 * r * math.sin(a))
            o.rotation_euler = (a * 2, a, ph)
        for o, x, y, ph in domes:
            f = (ph + t * 2.2 * boil) % 1.0; s = 0.08 * math.sin(math.pi * f)
            o.scale = (s, s, s * 0.7); o.location = (x, y, LIQ - 0.01)
    return up


def arrow(m, base, d, length, r=0.03):
    """An arrow from base along d. Returns its root: scale the root to grow it."""
    root = link(bpy.data.objects.new("arrow", None)); root.location = base
    root.rotation_mode = "QUATERNION"; root.rotation_quaternion = Vector(d).normalized().to_track_quat("Z", "Y")
    sh = cyl(m, r, length * 0.68, (0, 0, length * 0.34), v=16, bevel=0); sh.parent = root
    bpy.ops.mesh.primitive_cone_add(radius1=r * 2.6, radius2=0, depth=length * 0.32, location=(0, 0, length * 0.84), vertices=24)
    hd = put(bpy.context.object, m); hd.parent = root
    return root


def strength(m, v):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v


# ------------------------------------------------------------------ the ten scenes

def s0():
    """Seeti ka chhed band ho jaaye, toh kya cooker phat jaayega?  -- slow push in on a silent whistle"""
    M = mats(); tick = kitchen(M); cooker(M); crust(M)
    def up(t):
        tick(t); k = smooth(0, 1, t)
        camera((-2.5 + 0.9 * k, -6.6 + 2.0 * k, 4.0 - 0.5 * k), (0.0, 0.0, 1.6 + 0.35 * k), 40 + 8 * k, 14)
    return up


def s1():
    """Dhakkan lagte hi bhaap qaid hoti hai, aur dabaav banta hai.  -- cutaway: steam fills the space under the lid"""
    M = mats(); tick = kitchen(M); cooker(M, cut=True)
    fm, nz = steam(2.6, ball=False); inside = insides(M, fm)
    am = glow((1.0, 0.38, 0.05), 1.5)
    arrows = [arrow(am, (x, 0.02, Z0 - 0.42), (0, 0, 1), 0.36, 0.022) for x in (-0.6, 0.0, 0.6)]
    def up(t):
        tick(t); inside(t); nz.inputs["W"].default_value = 0.6 * t
        fm.node_tree.nodes["dens"].inputs[1].default_value = 0.3 + 2.3 * smooth(0.0, 0.6, t)
        for a in arrows:
            s = max(0.001, 0.7 * smooth(0.3, 0.6, t)); a.scale = (s, s, s)
        a_ = math.radians(-78 - 14 * t); d = 6.0 - 0.6 * smooth(0, 1, t)
        camera((d * math.cos(a_), d * math.sin(a_), 2.8), (0.0, 0.0, 1.0), 38)
    return up


def s2():
    """Dabaav mein paani kareeb 120 degree tak jaata hai, dal jaldi galti hai.  -- close on the boiling dal"""
    M = mats(); tick = kitchen(M); cooker(M, cut=True)
    fm, nz = steam(2.6, ball=False); inside = insides(M, fm)
    def up(t):
        tick(t); inside(t, 1.5); nz.inputs["W"].default_value = 0.8 * t
        k = smooth(0, 1, t)
        camera((1.1 - 0.4 * k, -2.6 + 0.3 * k, 2.6 - 0.1 * k), (0.1, 0.2, 0.75), 40)
    return up


def close_cut(M):
    """The whistle and vent tube, cut in half, close up. Returns update(t)."""
    P = cooker(M, cut=True)
    fm, nz = steam(1.4, ball=False); inside = insides(M, fm)
    out = Jet(steam(15.0)[0], 24, 4.5)
    flow = Jet(steam(60.0)[0], 18, 6.0)
    return P, inside, nz, out, flow


def s3():
    """Seeti ek wazan hai. Dabaav badha, to bhaap use uthakar nikalti hai.  -- the weight lifts, steam escapes"""
    M = mats(); tick = kitchen(M)
    P, inside, nz, out, flow = close_cut(M)
    up_a = arrow(glow((0.3, 0.75, 1.0), 1.6), (0.0, -0.02, Z0 - 0.25), (0, 0, 1), 0.36, 0.018)
    dn_a = arrow(glow((1.0, 0.4, 0.05), 1.6), (0.0, -0.02, Z0 + 1.15), (0, 0, -1), 0.34, 0.02)
    def lift(t):
        return 0.07 * smooth(0.12, 0.22, t) * (1 - smooth(0.8, 0.9, t)) + 0.012 * math.sin(t * 70) * smooth(0.2, 0.3, t)
    def up(t):
        tick(t); inside(t); nz.inputs["W"].default_value = 0.6 * t
        L_ = lift(t); P["whistle"].location.z = Z0 + L_
        flow.update(t, bore_path(Z0 - 0.1, TIP + L_ - 0.02))
        out.update(t, whistle_path(L_), on=lambda u: smooth(0.12, 0.2, u) * (1 - smooth(0.8, 0.88, u)))
        up_a.scale = (1,) * 3 if t > 0.05 else (0.001,) * 3
        dn_a.location.z = Z0 + 1.15 + L_
        camera((0.55, -2.15, 2.7), (0.0, 0.0, 2.22 + 0.05 * t), 50)
    return up


def s4():
    """Par ubalti dal is chhed mein phans jaaye, to raasta band.  -- froth climbs, a lump of dal plugs the bore"""
    M = mats(); tick = kitchen(M)
    P, inside, nz, out, flow = close_cut(M)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=3)
    blob = put(bpy.context.object, M["dal"]); blob.scale = (0.036, 0.036, 0.085)
    random.seed(9); froth = []
    for _ in range(40):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=12, ring_count=8)
        o = put(bpy.context.object, M["froth"]); r = U(0.04, 0.32); a = U(0, math.pi)
        froth.append((o, (r * math.cos(a), r * math.sin(a), lid_z(r) - 0.06 - U(0, 0.05)), U(0.012, 0.035), U(0, 0.25)))
    ring_m = glow((1.0, 0.08, 0.04), 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.008, location=(0, 0, Z0 + 0.25))
    put(bpy.context.object, ring_m)
    def up(t):
        tick(t); inside(t); nz.inputs["W"].default_value = 0.6 * t
        k = smooth(0.08, 0.45, t)
        blob.location = (0, 0, Z0 - 0.12 + 0.37 * k)
        L_ = 0.07 * (1 - smooth(0.42, 0.52, t)); P["whistle"].location.z = Z0 + L_
        flow.update(t, bore_path(Z0 + 0.3, TIP + L_ - 0.02), on=lambda u: 1 - smooth(0.3, 0.42, u))
        out.update(t, whistle_path(L_), on=lambda u: 1 - smooth(0.35, 0.45, u))
        for o, p, s, d in froth:
            g = smooth(d, d + 0.3, t) * s; o.scale = (g, g, g); o.location = p
        strength(ring_m, 9.0 * smooth(0.5, 0.58, t) * (0.75 + 0.25 * math.sin(t * 30)))
        camera((0.4, -2.0, 2.3), (0.0, 0.0, 2.02), 50)
    return up


def s5():
    """Aanch par dabaav badhta jaata hai. Par ek doosra raasta bhi hai.  -- pressure arrows grow; the valve lights up"""
    M = mats(); tick = kitchen(M); P = cooker(M, cut=True)
    fm, nz = steam(2.6, ball=False); inside = insides(M, fm)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=3, location=(0, 0, Z0 + 0.25))
    blob = put(bpy.context.object, M["dal"]); blob.scale = (0.036, 0.036, 0.085); blob.parent = P["lid"]
    am = glow((1.0, 0.38, 0.05), 1.5); arrows = []
    for x in (-0.72, -0.36, 0.0, 0.36, 0.72):
        arrows.append(arrow(am, (x, 0.02, Z0 - 0.42), (0, 0, 1), 0.36, 0.022))
    for sgn in (-1, 1):
        for z in (ZB + 0.95, ZB + 1.3):
            arrows.append(arrow(am, (sgn * 0.55, 0.02, z), (sgn, 0, 0), 0.36, 0.022))
    ring = glow((1.0, 0.8, 0.1), 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.012, location=tuple(P["sv"]))
    put(bpy.context.object, ring)
    def up(t):
        tick(t); inside(t, 1.3); k = smooth(0.0, 0.7, t)
        strength(ring, 4.0 * smooth(0.5, 0.6, t) * (0.8 + 0.2 * math.sin(t * 25)))
        nz.inputs["W"].default_value = 1.2 * t
        fm.node_tree.nodes["dens"].inputs[1].default_value = 2.6 + 4.0 * k
        for a in arrows:
            s = 0.55 + 0.75 * k + 0.05 * math.sin(t * 40); a.scale = (s, s, s)
        strength(am, 1.5 + 3.0 * k)
        P["lid"].location.z = 0.004 * math.sin(t * 160) * smooth(0.35, 0.6, t)
        d = 6.4 - 1.0 * smooth(0, 1, t)
        camera((-0.6, -d, 2.7), (0.0, 0.0, 1.05), 38)
    return up


def s6():
    """Safety valve! Dabaav bahut badh jaaye, toh ye khud khul jaata hai.  -- the plug pops, steam blasts out"""
    M = mats(); tick = kitchen(M); P = cooker(M); crust(M)
    jet = Jet(steam(18.0)[0], 28, 4.0)
    sv = P["sv"]; plug = P["plug"]; p0 = Vector(plug.location)
    def path(a, sd):
        th = sd * TAU; sp = 0.05 + 0.35 * a
        loc = sv + Vector((sp * math.cos(th) - 0.25 * a, sp * math.sin(th), 2.2 * a ** 1.1))
        return loc, 0.05 + 0.42 * a, (1 - a) ** 1.3 * smooth(0, 0.06, a)
    def up(t):
        tick(t)
        f = smooth(0.06, 0.24, t)
        plug.location = p0 + Vector((-0.5 * f, 0.1 * f, 3.4 * f * f))
        plug.rotation_euler = (5.0 * f, 2.0 * f, 0)
        plug.hide_render = f > 0.9
        jet.update(t, path, on=lambda u: smooth(0.06, 0.1, u))
        sh = 0.025 * math.exp(-max(0, t - 0.08) * 12) * math.sin(t * 120) if t > 0.06 else 0
        camera((-1.75 + sh, -2.7, 3.1 + sh), (-0.35, 0.2, 1.95 + 0.1 * t), 40)
    return up


def s7():
    """Ye seeti se zyada dabaav mein khulta hai, roz nahin.  -- a normal day: the whistle works, the valve stays shut"""
    M = mats(); tick = kitchen(M)
    P, inside, nz, out, flow = close_cut(M)
    lock = glow((0.3, 1.0, 0.45), 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.01, location=tuple(P["sv"]))
    put(bpy.context.object, lock)
    def lift(t):
        return 0.07 * smooth(0.1, 0.18, t) * (1 - smooth(0.6, 0.68, t)) + 0.012 * math.sin(t * 70) * smooth(0.15, 0.25, t)
    def up(t):
        tick(t); inside(t); nz.inputs["W"].default_value = 0.6 * t
        L_ = lift(t); P["whistle"].location.z = Z0 + L_
        flow.update(t, bore_path(Z0 - 0.1, TIP + L_ - 0.02))
        out.update(t, whistle_path(L_), on=lambda u: smooth(0.1, 0.16, u) * (1 - smooth(0.6, 0.66, u)))
        strength(lock, 2.0 * smooth(0.2, 0.35, t))
        k = smooth(0, 1, t)
        camera((-0.15 - 0.3 * k, -3.0, 2.8), (-0.26 - 0.08 * k, 0.12, 2.0), 40)
    return up


def s8():
    """Yaani aam taur par cooker surakshit rehta hai, bas ye purza badalna padta hai.  -- flame off; a new plug goes into the hole"""
    M = mats(); kitchen(M, flame=False); P = cooker(M)
    plug = P["plug"]; seat = Vector(plug.location); sv = P["sv"]
    old = lathe(M["steel"], [(0, 0), (0.05, 0), (0.055, 0.04), (0.04, 0.07), (0, 0.08)], 0, False)
    old.location = (-1.5, -1.7, 0.056); old.rotation_euler = (math.pi / 2, 0, 0.6)
    jet = Jet(steam(8.0)[0], 16, 2.2)
    def path(a, sd):
        th = sd * TAU
        return (sv + Vector((0.08 * a * math.cos(th) - 0.1 * a, 0.08 * a * math.sin(th), 1.2 * a)),
                0.04 + 0.25 * a, (1 - a) ** 1.5 * smooth(0, 0.1, a))
    def up(t):
        k = smooth(0.2, 0.65, t)
        plug.location = seat + Vector((0, 0, 0.9 * (1 - k)))
        plug.rotation_euler = (0, 0, 2.0 * (1 - k))
        jet.update(t, path, on=lambda u: 0.7 * (1 - smooth(0.15, 0.55, u)))
        camera((-1.9 + 0.3 * t, -3.3, 3.2), (-0.45, 0.0, 1.8), 40)
    return up


def s9():
    """Seeti ka chhed saaf rakhiye. Aapke ghar dal kitni seeti mein pakti hai?  -- normal whistle, wide kitchen"""
    M = mats(); tick = kitchen(M); P = cooker(M)
    out = Jet(steam(14.0)[0], 26, 3.5)
    def lift(t):
        return 0.07 * smooth(0.08, 0.16, t) * (1 - smooth(0.7, 0.78, t)) + 0.012 * math.sin(t * 70) * smooth(0.1, 0.2, t)
    def up(t):
        tick(t); L_ = lift(t); P["whistle"].location.z = Z0 + L_
        out.update(t, whistle_path(L_, 1.6), on=lambda u: smooth(0.08, 0.14, u) * (1 - smooth(0.7, 0.76, u)))
        k = smooth(0, 1, t)
        camera((-2.4 - 2.0 * k, -5.8 - 3.2 * k, 3.4 + 1.8 * k), (-0.4 - 0.6 * k, 0.0, 1.4 + 0.3 * k), 40 - 6 * k)
    return up


run([s0, s1, s2, s3, s4, s5, s6, s7, s8, s9], world=world)
