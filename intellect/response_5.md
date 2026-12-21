All five issues addressed: railings rebuilt as connected in-plane balustrades (front bay open, no stray bars), roof rebuilt as a clean concave shell with underside, tile ribs + caps + hip rolls with upturned tapered tips (wings removed), frieze rebuilt as a connected fretwork band with spandrels, uniform grey background with shadow-catcher contact shadow, and key light raised ~30%.

```python
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix

random.seed(42)

def srgb_to_lin(c):
    return tuple((v ** 2.2) for v in c[:3]) + (1.0,)

def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    for n in list(tree.nodes):
        tree.nodes.remove(n)
    bg = tree.nodes.new("ShaderNodeBackground")
    out = tree.nodes.new("ShaderNodeOutputWorld")
    bg.inputs["Color"].default_value = srgb_to_lin((0.53, 0.53, 0.53))
    tree.links.new(bg.outputs[0], out.inputs["Surface"])

def mat(name, base, rough=0.4, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    for n in list(t.nodes):
        t.nodes.remove(n)
    bs = t.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = srgb_to_lin(base)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    out = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(bs.outputs[0], out.inputs["Surface"])
    return m

def obj_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    try:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    except Exception:
        pass
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def assign(ob, matl, idx=0):
    ob.data.materials.append(matl)
    for f in ob.data.polygons:
        f.material_index = idx

def add_box(bm, center, dx, dy, dz, rot=None):
    R = rot if rot is not None else Matrix.Identity(4)
    c = Vector(center)
    corners = [Vector((-1, -1, -1)), Vector((1, -1, -1)), Vector((1, 1, -1)),
               Vector((-1, 1, -1)), Vector((-1, -1, 1)), Vector((1, -1, 1)),
               Vector((1, 1, 1)), Vector((-1, 1, 1))]
    vs = []
    for cv in corners:
        p = R @ (Vector((cv.x * dx * 0.5, cv.y * dy * 0.5, cv.z * dz * 0.5)) + c)
        vs.append(bm.verts.new(p))
    faces = [[vs[0], vs[1], vs[2], vs[3]], [vs[4], vs[7], vs[6], vs[5]],
             [vs[0], vs[4], vs[5], vs[1]], [vs[1], vs[5], vs[6], vs[2]],
             [vs[2], vs[6], vs[7], vs[3]], [vs[3], vs[7], vs[4], vs[0]]]
    for f in faces:
        bm.faces.new(f)

def tube_seg(bm, a, b, rad, segs=8):
    a = Vector(a); b = Vector(b)
    d = b - a
    L = d.length
    if L < 1e-5:
        return
    q = d.normalized().to_track_quat("-Z", "Y")
    M = q.to_matrix().to_4x4()
    M.translation = (a + b) * 0.5
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs,
                          radius1=rad, radius2=rad, depth=L, matrix=M)

def sphere_bm(bm, c, r, segs=8, rings=6):
    c = Vector(c)
    prof = []
    for i in range(rings + 1):
        th = math.pi * i / rings
        prof.append((r * math.sin(th), r * math.cos(th)))
    rings_l = []
    for (rr, zz) in prof:
        ring = []
        for i2 in range(segs):
            aa = 2 * math.pi * i2 / segs
            ring.append(bm.verts.new(c + Vector((rr * math.cos(aa), rr * math.sin(aa), zz))))
        rings_l.append(ring)
    for i in range(rings):
        r0, r1 = rings_l[i], rings_l[i + 1]
        for j2 in range(segs):
            j3 = (j2 + 1) % segs
            bm.faces.new([r0[j2], r0[j3], r1[j3], r1[j2]])

def lathe(bm, profile, segs=24):
    n = len(profile)
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            j2 = (j + 1) % segs
            bm.faces.new([r0[j], r0[j2], r1[j2], r1[j]])
    if profile[0][0] > 1e-4:
        bm.faces.new([rings[0][j] for j in range(segs)][::-1])
    if profile[-1][0] > 1e-4:
        bm.faces.new([rings[n - 1][j] for j in range(segs)])

def hex_ring(r, z):
    pts = []
    for k in range(6):
        a = math.radians(60 * k)
        pts.append((r * math.cos(a), r * math.sin(a), z))
    return pts

def hex_prism(bm, r_bot, r_top, z0, z1):
    bot = hex_ring(r_bot, z0)
    top = hex_ring(r_top, z1)
    vb = [bm.verts.new(p) for p in bot]
    vt = [bm.verts.new(p) for p in top]
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
    bm.faces.new([vb[i] for i in range(6)][::-1])
    bm.faces.new([vt[i] for i in range(6)])

clean()

RED = mat("red_lacquer", (0.55, 0.10, 0.06), 0.42)
BRK = mat("bracket_wood", (0.35, 0.22, 0.10), 0.5)
STONE = mat("granite", (0.62, 0.60, 0.57), 0.85)
TILE = mat("tiles", (0.42, 0.45, 0.48), 0.6)
FIN = mat("finial_stone", (0.5, 0.5, 0.5), 0.7)
PLIN = mat("plinth_stone", (0.8, 0.78, 0.74), 0.8)
DARKW = mat("eave_underside", (0.08, 0.06, 0.05), 0.9)
GREYBG = mat("bg_grey", (0.53, 0.53, 0.53), 0.9)

RC = 2.0
RE = 2.6
ZA = 8.0
PLAT_TOP = 1.1
COL_H = 4.0
COL_TOP = PLAT_TOP + COL_H

col_pos = []
for k in range(6):
    a = math.radians(60 * k)
    col_pos.append((RC * math.cos(a), RC * math.sin(a), 0.0))

# ---------------- platform (unchanged geometry)
bm = bmesh.new()
hex_prism(bm, 2.9, 2.75, 0.0, 0.6)
ringA = hex_ring(2.9, 0.55)
ringB = hex_ring(2.75, 0.65)
va = [bm.verts.new(p) for p in ringA]
vb = [bm.verts.new(p) for p in ringB]
for i in range(6):
    j = (i + 1) % 6
    bm.faces.new([va[i], va[j], vb[j], vb[i]])
hex_prism(bm, 2.45, 2.45, 0.65, 1.02)
ringC = hex_ring(2.45, 1.02)
ringD = hex_ring(2.32, 1.1)
vc = [bm.verts.new(p) for p in ringC]
vd = [bm.verts.new(p) for p in ringD]
for i in range(6):
    j = (i + 1) % 6
    bm.faces.new([vc[i], vc[j], vd[j], vd[i]])
hex_prism(bm, 2.32, 2.32, 1.1, 1.12)
ob = obj_from_bm("platform", bm)
assign(ob, STONE)

# ---------------- columns + plinths (unchanged)
for k in range(6):
    bm = bmesh.new()
    M = Matrix.Translation(Vector(col_pos[k]) + Vector((0, 0, PLAT_TOP + COL_H * 0.5)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16,
                          radius1=0.30, radius2=0.24, depth=COL_H, matrix=M)
    ob = obj_from_bm("column_%d" % k, bm)
    assign(ob, RED)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24,
                          radius1=0.56, radius2=0.56, depth=0.09,
                          matrix=Matrix.Translation(Vector(col_pos[k]) + Vector((0, 0, PLAT_TOP + 0.045))))
    ob = obj_from_bm("plinth_%d" % k, bm)
    assign(ob, PLIN)

# ---------------- bay frames
def bay_frame(k):
    p0 = Vector(col_pos[k]); p1 = Vector(col_pos[(k + 1) % 6])
    mid = (p0 + p1) * 0.5
    d = (p1 - p0).normalized()
    return p0, p1, mid, d

# ---------------- railings: clean connected balustrade in bay plane
ZF = PLAT_TOP
HAND_Z = ZF + 0.78

def bar_chord(bm, mid, d, o, x0, x1, zc, thick_c, thick_v, depth):
    c = mid + d * ((x0 + x1) * 0.5) + Vector((0, 0, zc))
    rot = d.to_track_quat("X", "Y").to_matrix().to_4x4()
    add_box(bm, c, (x1 - x0), thick_v, depth, rot)

def rail_bay(k):
    p0, p1, mid, d = bay_frame(k)
    L = (p1 - p0).length
    o = Vector((mid.x, mid.y, 0)).normalized()
    bm = bmesh.new()
    # end posts at both columns
    for basep in (p0, p1):
        c = basep + Vector((0, 0, ZF + 0.415))
        add_box(bm, c, 0.09, 0.09, 0.83)
    # top handrail
    c = mid + Vector((0, 0, HAND_Z))
    add_box(bm, c, L * 0.97, 0.10, 0.09)
    # bottom rail
    c = mid + Vector((0, 0, ZF + 0.08))
    add_box(bm, c, L * 0.97, 0.07, 0.07)
    # fret panel between posts
    W = L * 0.74
    xs = -W * 0.5
    zbot = ZF + 0.16
    ztop = HAND_Z - 0.06
    H = ztop - zbot
    depth = 0.05
    tc = 0.045
    # verticals full panel height
    for i in range(9):
        x = xs + W * (i / 8.0)
        bar_chord(bm, mid, d, o, x - tc * 0.5, x + tc * 0.5, zbot + H * 0.5, tc, H, depth)
    # horizontals full width
    for i in range(5):
        zl = zbot + H * (i / 4.0)
        bar_chord(bm, mid, d, o, xs, xs + W, zl, W, tc, depth)
    # unit meander rectangles (3 units, nested)
    for u in range(3):
        xl = xs + W * (u / 3.0) + 0.05
        xr = xs + W * ((u + 1) / 3.0) - 0.05
        z1l = zbot + H * 0.25
        z1h = zbot + H * 0.75
        ins = 0.07
        # outer unit rect
        bar_chord(bm, mid, d, o, xl, xr, z1l, xr - xl, tc, depth)
        bar_chord(bm, mid, d, o, xl, xr, z1h, xr - xl, tc, depth)
        bar_chord(bm, mid, d, o, xl, xl + tc, z1l + tc * 0.5, tc, z1h - z1l - tc, depth)
        bar_chord(bm, mid, d, o, xr - tc, xr, z1l + tc * 0.5, tc, z1h - z1l - tc, depth)
        # inner nested rect
        il = xl + ins; ir = xr - ins
        izl = z1l + ins; izh = z1h - ins
        bar_chord(bm, mid, d, o, il, ir, izl, ir - il, tc, depth)
        bar_chord(bm, mid, d, o, il, ir, izh, ir - il, tc, depth)
        bar_chord(bm, mid, d, o, il, il + tc, izl + tc * 0.5, tc, izh - izl - tc, depth)
        bar_chord(bm, mid, d, o, ir - tc, ir, izl + tc * 0.5, tc, izh - izl - tc, depth)
    ob = obj_from_bm("railing_%d" % k, bm)
    assign(ob, RED)

for k in [0, 1, 2, 3, 5]:
    rail_bay(k)

# ---------------- architrave ring (unchanged)
bm = bmesh.new()
for k in range(6):
    p0, p1, mid, d = bay_frame(k)
    c = mid + Vector((0, 0, COL_TOP + 0.12))
    rot = d.to_track_quat("X", "Y").to_matrix().to_4x4()
    add_box(bm, c, (p1 - p0).length * 0.98, 0.22, 0.26, rot)
ob = obj_from_bm("architrave", bm)
assign(ob, RED)

# ---------------- hanging frieze band under architrave (clean fretwork)
def frieze_bay(k):
    p0, p1, mid, d = bay_frame(k)
    L = (p1 - p0).length
    o = Vector((mid.x, mid.y, 0)).normalized()
    bm = bmesh.new()
    W = L * 0.8
    xs = -W * 0.5
    zbot = COL_TOP - 0.40
    ztop = COL_TOP - 0.05
    H = ztop - zbot
    depth = 0.06
    tc = 0.04
    # top and bottom rails of band
    bar_chord(bm, mid, d, o, xs, xs + W, zbot, W, tc, depth)
    bar_chord(bm, mid, d, o, xs, xs + W, ztop, W, tc, depth)
    for i in range(7):
        x = xs + W * (i / 6.0)
        bar_chord(bm, mid, d, o, x - tc * 0.5, x + tc * 0.5, zbot + H * 0.5, tc, H, depth)
    for i in range(3):
        zl = zbot + H * (i / 2.0)
        bar_chord(bm, mid, d, o, xs, xs + W, zl, W, tc, depth)
    for u in range(3):
        xl = xs + W * (u / 3.0) + 0.04
        xr = xs + W * ((u + 1) / 3.0) - 0.04
        z1l = zbot + H * 0.3
        z1h = zbot + H * 0.7
        ins = 0.06
        bar_chord(bm, mid, d, o, xl, xr, z1l, xr - xl, tc, depth)
        bar_chord(bm, mid, d, o, xl, xr, z1h, xr - xl, tc, depth)
        bar_chord(bm, mid, d, o, xl, xl + tc, z1l + tc * 0.5, tc, z1h - z1l - tc, depth)
        bar_chord(bm, mid, d, o, xr - tc, xr, z1l + tc * 0.5, tc, z1h - z1l - tc, depth)
        il = xl + ins; ir = xr - ins
        izl = z1l + ins; izh = z1h - ins
        bar_chord(bm, mid, d, o, il, ir, izl, ir - il, tc, depth)
        bar_chord(bm, mid, d, o, il, ir, izh, ir - il, tc, depth)
        bar_chord(bm, mid, d, o, il, il + tc, izl + tc * 0.5, tc, izh - izl - tc, depth)
        bar_chord(bm, mid, d, o, ir - tc, ir, izl + tc * 0.5, tc, izh - izl - tc, depth)
    ob = obj_from_bm("frieze_%d" % k, bm)
    assign(ob, RED)

for k in range(6):
    frieze_bay(k)

# spandrels hugging column tops
bm = bmesh.new()
for k in range(6):
    p0, p1, mid, d = bay_frame(k)
    for basep in (p0, p1):
        cdir = Vector((basep[0] - mid[0], basep[1] - mid[1], 0.0)).normalized()
        c = Vector(basep) + cdir * 0.12 + Vector((0, 0, COL_TOP - 0.30))
        add_box(bm, c, 0.16, 0.16, 0.34)
ob = obj_from_bm("spandrels", bm)
assign(ob, RED)

# ---------------- corbel brackets on column tops (unchanged)
bm = bmesh.new()
for k in range(6):
    pk = Vector(col_pos[k])
    rad_dir = Vector((pk.x, pk.y, 0)).normalized()
    dirs = [rad_dir]
    a0 = math.atan2(pk.y, pk.x)
    for da in (30, -30):
        aa = math.radians(a0 + da)
        dirs.append(Vector((math.cos(aa), math.sin(aa), 0)))
    for dr in dirs:
        base = pk + Vector((0, 0, COL_TOP))
        for li, ln in enumerate([0.18, 0.32, 0.46]):
            c = base + dr * (0.08 + ln * 0.5) + Vector((0, 0, 0.05 + li * 0.09))
            w = 0.30 - li * 0.05
            add_box(bm, c, w, w, 0.09)
        pts = []
        for t in range(6):
            tt = t / 5.0
            px = dr * (0.62 + tt * 0.12)
            pz = 0.05 + 2 * 0.09 + 0.09 + tt * 0.16 * (1 - tt * 0.5)
            pts.append((base + px + Vector((0, 0, pz))))
        for i in range(len(pts) - 1):
            tube_seg(bm, pts[i], pts[i + 1], 0.045, segs=6)
ob = obj_from_bm("corbels", bm)
assign(ob, BRK)

# ---------------- roof
def roof_z(r, phi):
    drop = 2.9 * math.pow(max(r / RE, 0.0), 0.55)
    uplift = 0.30 * (math.cos(3 * phi) ** 2) * math.pow(max(r / RE, 0.0), 1.5)
    return ZA - drop + uplift

def rb(phi, phi_mid):
    dphi = phi - phi_mid
    return RE * math.cos(math.radians(30)) / max(math.cos(dphi), 0.35)

U = 12
V = 14
slope_obs = []
for k in range(6):
    a0 = math.radians(60 * k)
    a1 = math.radians(60 * (k + 1))
    phi_mid = (a0 + a1) * 0.5
    bm = bmesh.new()
    grid = []
    for iu in range(U + 1):
        phi = a0 + (a1 - a0) * iu / U
        row = []
        for iv in range(V + 1):
            t = iv / V
            r = rb(phi, phi_mid) * (1.0 - t)
            x = r * math.cos(phi); y = r * math.sin(phi)
            row.append(bm.verts.new((x, y, roof_z(r, phi))))
        grid.append(row)
    for iu in range(U):
        for iv in range(V):
            bm.faces.new([grid[iu][iv], grid[iu][iv + 1], grid[iu + 1][iv + 1], grid[iu + 1][iv]])
    # underside offset 0.07 below
    bot_grid = []
    for iu in range(U + 1):
        row = []
        for iv in range(V + 1):
            v = grid[iu][iv]
            row.append(bm.verts.new((v.x, v.y, v.z - 0.07)))
        bot_grid.append(row)
    for iu in range(U):
        for iv in range(V):
            bm.faces.new([bot_grid[iu][iv + 1], bot_grid[iu][iv], bot_grid[iu + 1][iv], bot_grid[iu + 1][iv + 1]])
    # eave side wall
    for iu in range(U):
        a = grid[iu][0]; b = grid[iu + 1][0]
        ab = bot_grid[iu][0]; bb = bot_grid[iu + 1][0]
        bm.faces.new([a, b, bb, ab])
    try:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    except Exception:
        pass
    ob = obj_from_bm("slope_%d" % k, bm)
    ob.data.materials.append(TILE)
    ob.data.materials.append(DARKW)
    for f in ob.data.polygons:
        f.material_index = 0 if f.normal.z > 0.05 else 1
    slope_obs.append(ob)

# tile ribs per facet
for k in range(6):
    a0 = math.radians(60 * k)
    a1 = math.radians(60 * (k + 1))
    phi_mid = (a0 + a1) * 0.5
    nr = 12
    bm = bmesh.new()
    for j in range(1, nr + 1):
        phi = a0 + (a1 - a0) * j / (nr + 1)
        r_end = rb(phi, phi_mid)
        pts = []
        r = 0.5
        while r < r_end + 0.001:
            pts.append((r * math.cos(phi), r * math.sin(phi), roof_z(r, phi) + 0.04))
            r += 0.18
        pts.append((r_end * math.cos(phi), r_end * math.sin(phi), roof_z(r_end, phi) + 0.04))
        for i in range(len(pts) - 1):
            tube_seg(bm, pts[i], pts[i + 1], 0.045, segs=8)
        capc = Vector((r_end * math.cos(phi), r_end * math.sin(phi), roof_z(r_end, phi) + 0.045))
        sphere_bm(bm, capc, 0.05)
    ob = obj_from_bm("ribs_%d" % k, bm)
    assign(ob, TILE)

# hip ridges with upturned tapered tips
bm = bmesh.new()
for k in range(6):
    a = math.radians(60 * k)
    u = Vector((math.cos(a), math.sin(a), 0))
    pts = []
    r = 0.0
    while r < RE + 0.001:
        pts.append(Vector((r * math.cos(a), r * math.sin(a), roof_z(r, a))))
        r += 0.12
    base = pts[-1]
    for t in range(6):
        tt = t / 5.0
        tp = base + u * (0.07 * tt) + Vector((0, 0, 0.22 * tt * tt))
        pts.append(tp)
    rads = []
    for i, p in enumerate(pts):
        f = i / max(len(pts) - 1, 1)
        rads.append(0.09 * (1.0 - 0.55 * max(f - 0.7, 0.0) / 0.3) if f > 0.7 else 0.09)
    for i in range(len(pts) - 1):
        q = pts[i + 1] - pts[i]
        L = q.length
        if L < 1e-5:
            continue
        qn = q.normalized().to_track_quat("-Z", "Y")
        M = qn.to_matrix().to_4x4()
        M.translation = (pts[i] + pts[i + 1]) * 0.5
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8,
                              radius1=rads[i], radius2=rads[i + 1], depth=L, matrix=M)
    sphere_bm(bm, pts[-1], rads[-1] * 0.9, segs=8, rings=5)
ob = obj_from_bm("hipridges", bm)
assign(ob, TILE)

# rafter ends under eave
bm = bmesh.new()
for i in range(36):
    phi = 2 * math.pi * i / 36
    r0 = 2.35; r1 = 2.62
    z = 5.0
    a = Vector((r0 * math.cos(phi), r0 * math.sin(phi), z))
    b = Vector((r1 * math.cos(phi), r1 * math.sin(phi), z))
    tube_seg(bm, a, b, 0.04, segs=8)
ob = obj_from_bm("rafters", bm)
assign(ob, DARKW)

# ---------------- finial (unchanged shape)
bm = bmesh.new()
lathe(bm, [(0.46, 0.0), (0.46, 0.1), (0.40, 0.12), (0.40, 0.26),
           (0.32, 0.28), (0.32, 0.40), (0.25, 0.42), (0.25, 0.52)], segs=24)
M = Matrix.Translation(Vector((0, 0, ZA)))
bmesh.ops.transform(bm, verts=bm.verts, matrix=M)
ob = obj_from_bm("finial_base", bm)
assign(ob, FIN)

bm = bmesh.new()
prof = []
segs = 16
for i in range(segs + 1):
    tt = i / segs
    rr = 0.22 * math.sin(math.pi * tt) ** 0.9 + 0.02 * tt
    prof.append((rr, tt * 1.5))
prof[0] = (0.16, 0.0)
lathe(bm, prof, segs=24)
M = Matrix.Translation(Vector((0, 0, ZA + 0.52)))
bmesh.ops.transform(bm, verts=bm.verts, matrix=M)
ob = obj_from_bm("finial_spire", bm)
assign(ob, FIN)

# ---------------- background: shadow catcher plane, uniform grey world
bm = bmesh.new()
segs = 96
ring_out = []
ring_in = []
for i in range(segs):
    a = 2 * math.pi * i / segs
    ring_out.append(bm.verts.new((60 * math.cos(a), 60 * math.sin(a), -0.08)))
for i in range(segs):
    a = 2 * math.pi * i / segs
    ring_in.append(bm.verts.new((4.5 * math.cos(a), 4.5 * math.sin(a), -0.08)))
for i in range(segs):
    j = (i + 1) % segs
    bm.faces.new([ring_out[i], ring_out[j], ring_in[j], ring_in[i]])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ob = obj_from_bm("ground", bm)
assign(ob, GREYBG)
try:
    ob.is_shadow_catcher = True
except Exception:
    pass

# ---------------- camera (unchanged framing)
scene = bpy.context.scene
cam = bpy.data.cameras.new("Cam")
cam.lens = 60
camob = bpy.data.objects.new("Camera", cam)
bpy.context.scene.collection.objects.link(camob)
scene.camera = camob
loc = Vector((0, -20, 8.5))
tgt = Vector((0, 0, 5.0))
camob.location = loc
d = (tgt - loc).normalized()
camob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

# ---------------- lights (key raised ~30%)
def light(name, type, loc, tgt, energy, size):
    la = bpy.data.lights.new(name, type)
    la.energy = energy
    la.size = size if type == "AREA" else 0
    ob = bpy.data.objects.new(name, la)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    dd = (Vector(tgt) - Vector(loc)).normalized()
    ob.rotation_euler = dd.to_track_quat("-Z", "Y").to_euler()
    return ob

light("key", "AREA", (-8, -13, 13), (0, 0, 5), 1200, 6)
light("fill", "AREA", (9, -6, 6), (0, 0, 5), 280, 6)

# ---------------- render settings
scene.render.engine = "CYCLES"
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
try:
    scene.view_settings.view_transform = "AgX"
except Exception:
    pass
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/intellect/pavilion.blend")
scene.render.filepath = "D:/repos/modelingtest/intellect/render.png"
bpy.ops.render.render(write_still=True)
```