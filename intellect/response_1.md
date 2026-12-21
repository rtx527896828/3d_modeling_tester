Looking at this task, my plan: build everything with `bmesh` helpers (hex prisms, lathe/revolve for finial and scrolls, tube segments for tiles/ridges/rafters), lay out the hex pavilion on a column ring with a flat-front facet toward the camera, construct the six concave tiled slopes with converging barrel-tile ribs, upturned hip ridges and corner tips, railings with nested-rectangle fretwork bays, architrave/frieze/spandrels, corbel brackets, stacked-drum finial, procedural Principled materials, grey studio world + ground, two soft lights, a 60 mm camera on the front-facet axis at ~10° elevation, then save the blend and render.

```python
import bpy
import bmesh
import math
import mathutils
import random
from mathutils import Vector, Matrix, Color

random.seed(42)

# ---------------------------------------------------------------- helpers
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

def hex_ring(r, z, ang0=0.0):
    pts = []
    for k in range(6):
        a = math.radians(ang0 + 60 * k)
        pts.append((r * math.cos(a), r * math.sin(a), z))
    return pts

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

def tube_seg(bm, a, b, rad, segs=10):
    a = Vector(a); b = Vector(b)
    d = b - a
    L = d.length
    if L < 1e-5:
        return
    q = d.normalized().to_track_quat("-Z", "Y")
    M = q.to_matrix().to_4x4()
    M.translation = (a + b) * 0.5
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs,
                          diameter1=rad * 2, diameter2=rad * 2, depth=L, matrix=M)

def lathe(bm, profile, axis="Z", segs=24):
    # profile: list of (r, z) revolving around axis, faces between rings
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
    cap_bot = [rings[0][j] for j in range(segs)]
    cap_top = [rings[n - 1][j] for j in range(segs)]
    if profile[0][0] > 1e-4:
        bm.faces.new(cap_bot)
    if profile[-1][0] > 1e-4:
        bm.faces.new(cap_top)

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

# ---------------------------------------------------------------- materials
RED = mat("red_lacquer", (0.55, 0.10, 0.06), 0.42)
BRK = mat("bracket_wood", (0.35, 0.22, 0.10), 0.5)
STONE = mat("granite", (0.62, 0.60, 0.57), 0.85)
TILE = mat("tiles", (0.42, 0.45, 0.48), 0.6)
FIN = mat("finial_stone", (0.5, 0.5, 0.5), 0.7)
PLIN = mat("plinth_stone", (0.8, 0.78, 0.74), 0.8)
DARKW = mat("eave_underside", (0.08, 0.06, 0.05), 0.9)
GREY = mat("ground_grey", (0.56, 0.56, 0.56), 0.9)

clean()

RC = 2.0          # column ring radius
RE = 2.6          # eave corner radius
ZA = 8.0          # roof apex z
ZBASE = 5.45      # eave mid height
PLAT_TOP = 1.1
COL_H = 4.0
COL_TOP = PLAT_TOP + COL_H   # 5.1

col_pos = []
for k in range(6):
    a = math.radians(60 * k)
    col_pos.append((RC * math.cos(a), RC * math.sin(a), 0.0))

# ---------------------------------------------------------------- platform
bm = bmesh.new()
hex_prism(bm, 2.9, 2.75, 0.0, 0.6)
# chamfer band lower step top edge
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
ob.data.materials.append(STONE)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- columns + plinths
for k in range(6):
    bm = bmesh.new()
    M = Matrix.Translation(Vector(col_pos[k]) + Vector((0, 0, PLAT_TOP + COL_H * 0.5)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16,
                          diameter1=0.30, diameter2=0.24, depth=COL_H, matrix=M)
    ob = obj_from_bm("column_%d" % k, bm)
    ob.data.materials.append(RED)
    for f in ob.data.polygons:
        f.material_index = 0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24,
                          diameter1=0.56, diameter2=0.56, depth=0.09,
                          matrix=Matrix.Translation(Vector(col_pos[k]) + Vector((0, 0, PLAT_TOP + 0.045))))
    ob = obj_from_bm("plinth_%d" % k, bm)
    ob.data.materials.append(PLIN)
    for f in ob.data.polygons:
        f.material_index = 0

# ---------------------------------------------------------------- railings (front bay open)
def bay_frame(k):
    p0 = Vector(col_pos[k]); p1 = Vector(col_pos[(k + 1) % 6])
    mid = (p0 + p1) * 0.5
    d = (p1 - p0).normalized()
    return p0, p1, mid, d

def fret_boxes(bm, origin, xdir, up, width, height, depth, t):
    # nested-rectangle meander units (hui fret)
    u = width / 3.0
    oy = height * 0.08
    hy = height - 2 * oy
    for iu in range(3):
        x0 = iu * u + width * 0.05
        wu = u * 0.9
        # outer rect
        add_box(bm, origin + xdir * (x0 + wu * 0.5) + up * (oy + hy * 0.5),
                wu, hy, depth,
                rot=None) if False else None
        # build bars manually along local frame
        pts = []
        def bar(ax, ay, bx, by):
            c = origin + xdir * ((ax + bx) * 0.5) + up * ((ay + by) * 0.5)
            add_box(bm, c, (bx - ax), (by - ay), depth)
        bar(x0, oy, x0 + wu, oy + t)
        bar(x0, oy + hy - t, x0 + wu, oy + hy)
        bar(x0, oy, x0 + t, oy + hy)
        bar(x0 + wu - t, oy, x0 + wu, oy + hy)
        ins = t * 2.2
        bar(x0 + ins, oy + ins, x0 + wu - ins, oy + ins + t)
        bar(x0 + ins, oy + hy - ins - t, x0 + wu - ins, oy + hy - ins)
        bar(x0 + ins, oy + ins, x0 + ins + t, oy + hy - ins)
        bar(x0 + wu - ins - t, oy + ins, x0 + wu - ins, oy + hy - ins)

railed_bays = [0, 1, 2, 3, 5]  # bay between col k and k+1; front bay = 4 (open)
for k in railed_bays:
    p0, p1, mid, d = bay_frame(k)
    outward = Vector(mid).normalized()
    up = Vector((0, 0, 1))
    # end posts (square, at column faces)
    for basep in (p0, p1):
        cdir = (Vector(basep).xy - Vector(mid).xy).normalized()
        c = Vector(basep) + cdir * 0.22
        add_box(bm_holder := bmesh.new(), (c.x, c.y, PLAT_TOP + 0.75), 0.12, 0.12, 0.8) if False else None
    # simple: build one bmesh per bay with posts
    bm = bmesh.new()
    chord = (p1 - p0).length
    w = chord * 0.88
    # posts
    for s in (-1, 1):
        off = d * s * w * 0.5
        c = mid + off
        add_box(bm, (c.x, c.y, PLAT_TOP + 0.72), 0.1, 0.1, 0.62)
    # handrail
    c = mid + up * (PLAT_TOP + 1.0)
    add_box(bm, c, w, 0.14, 0.12)
    # bottom rail
    c = mid + up * (PLAT_TOP + 0.42)
    add_box(bm, c, w, 0.09, 0.07)
    # fret panel between rails
    pf = mid + up * (PLAT_TOP + 0.75)
    xdir = d; ydir = up
    fret_boxes(bm, pf, xdir, ydir, w * 0.92, 0.42, 0.06, 0.035)
    ob = obj_from_bm("railing_%d" % k, bm)
    ob.data.materials.append(RED)
    for f in ob.data.polygons:
        f.material_index = 0

# ---------------------------------------------------------------- architrave ring
bm = bmesh.new()
for k in range(6):
    p0, p1, mid, d = bay_frame(k)
    c = mid + Vector((0, 0, COL_TOP + 0.12))
    rot = d.to_track_quat("X", "Y").to_matrix().to_4x4()
    add_box(bm, c, (p1 - p0).length * 0.98, 0.22, 0.26, rot)
ob = obj_from_bm("architrave", bm)
ob.data.materials.append(RED)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- hanging friezes (every bay)
bm = bmesh.new()
for k in range(6):
    p0, p1, mid, d = bay_frame(k)
    chord = (p1 - p0).length
    w = chord * 0.9
    pf = mid + Vector((0, 0, COL_TOP - 0.25))
    fret_boxes(bm, pf, d, Vector((0, 0, 1)), w * 0.95, 0.42, 0.07, 0.03)
ob = obj_from_bm("friezes", bm)
ob.data.materials.append(RED)
for f in ob.data.polygons:
    f.material_index = 0

# spandrel brackets (que-ti) hugging columns under architrave
bm = bmesh.new()
for k in range(6):
    p0, p1, mid, d = bay_frame(k)
    for basep in (p0, p1):
        cdir = (Vector(basep).xy - Vector(mid).xy).normalized()
        c = Vector(basep) + cdir * 0.15 + Vector((0, 0, COL_TOP - 0.35))
        add_box(bm, c, 0.14, 0.14, 0.35)
ob = obj_from_bm("spandrels", bm)
ob.data.materials.append(RED)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- corbel brackets (brown-gold)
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
        tip = base + dr * 0.62 + Vector((0, 0, 0.05 + 2 * 0.09 + 0.09))
        # scroll volute at tip
        pts = []
        for t in range(6):
            tt = t / 5.0
            px = dr * (0.62 + tt * 0.12)
            pz = 0.05 + 2 * 0.09 + 0.09 + tt * 0.16 * (1 - tt * 0.5)
            pts.append((base + px + Vector((0, 0, pz))))
        for i in range(len(pts) - 1):
            tube_seg(bm, pts[i], pts[i + 1], 0.045, segs=6)
ob = obj_from_bm("corbels", bm)
ob.data.materials.append(BRK)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- roof
def roof_z(r, phi):
    drop = 2.55 * math.pow(max(r / RE, 0.0), 0.62)
    uplift = 0.30 * 0.5 * (1 + math.cos(6 * phi)) * math.pow(max(r / RE, 0.0), 2.0)
    return ZA - drop + uplift

corners = []
for k in range(6):
    a = math.radians(60 * k)
    corners.append((RE * math.cos(a), RE * math.sin(a), roof_z(RE, a)))

# slope surfaces
U = 12
V = 14
for k in range(6):
    a0 = math.radians(60 * k)
    a1 = math.radians(60 * (k + 1))
    bm = bmesh.new()
    grid = []
    for iu in range(U + 1):
        phi = a0 + (a1 - a0) * iu / U
        row = []
        for iv in range(V + 1):
            t = iv / V
            r = RE * (1.0 - math.pow(t, 0.85))
            r = max(r, 0.35)
            x = r * math.cos(phi); y = r * math.sin(phi)
            row.append(bm.verts.new((x, y, roof_z(r, phi))))
        grid.append(row)
    for iu in range(U):
        for iv in range(V):
            bm.faces.new([grid[iu][iv], grid[iu][iv + 1], grid[iu + 1][iv + 1], grid[iu + 1][iv]])
    try:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    except Exception:
        pass
    ob = obj_from_bm("slope_%d" % k, bm)
    ob.data.materials.append(TILE)
    ob.data.materials.append(DARKW)
    for f in ob.data.polygons:
        n = f.normal
        f.material_index = 0 if n.z > 0.05 else 1

# tile ribs per slope
for k in range(6):
    a0 = math.radians(60 * k)
    a1 = math.radians(60 * (k + 1))
    nr = 11
    bm = bmesh.new()
    for j in range(1, nr + 1):
        phi = a0 + (a1 - a0) * j / (nr + 1)
        pts = []
        r = RE
        while r > 0.55:
            pts.append((r * math.cos(phi), r * math.sin(phi), roof_z(r, phi)))
            r -= 0.22
        pts.append((0.55 * math.cos(phi), 0.55 * math.sin(phi), roof_z(0.55, phi)))
        for i in range(len(pts) - 1):
            tube_seg(bm, pts[i], pts[i + 1], 0.052, segs=8)
        # end cap at eave
        ep = Vector(pts[0])
        lathe(bm, [(0.052, 0.0)], segs=8) if False else None
        sph = []
        segs = 8
        for i in range(segs):
            aa = 2 * math.pi * i / segs
            for j in range(segs // 2 + 1):
                pass
        # simple sphere via lathe profile
    ob = obj_from_bm("ribs_%d" % k, bm)
    ob.data.materials.append(TILE)
    for f in ob.data.polygons:
        f.material_index = 0

# end caps for ribs (spheres at eave end of each rib row) - build separately
for k in range(6):
    a0 = math.radians(60 * k)
    a1 = math.radians(60 * (k + 1))
    bm = bmesh.new()
    for j in range(1, 12):
        phi = a0 + (a1 - a0) * j / 12
        x = RE * math.cos(phi); y = RE * math.sin(phi)
        c = Vector((x, y, roof_z(RE, phi)))
        # lathe sphere radius 0.052
        prof = []
        segs = 8
        for i in range(segs + 1):
            th = math.pi * i / segs
            prof.append((0.052 * math.sin(th), 0.052 * math.cos(th)))
        rings = []
        for (rr, zz) in prof:
            ring = []
            for i2 in range(10):
                aa = 2 * math.pi * i2 / 10
                ring.append(bm.verts.new(c + Vector((rr * math.cos(aa), rr * math.sin(aa), zz))))
            rings.append(ring)
        for i in range(segs):
            r0, r1 = rings[i], rings[i + 1]
            for j2 in range(10):
                j3 = (j2 + 1) % 10
                bm.faces.new([r0[j2], r0[j3], r1[j3], r1[j2]])
    ob = obj_from_bm("caps_%d" % k, bm)
    ob.data.materials.append(TILE)
    for f in ob.data.polygons:
        f.material_index = 0

# hip ridges apex -> corner -> upturned tip
bm = bmesh.new()
for k in range(6):
    a = math.radians(60 * k)
    pts = []
    r = 0.0
    while r < RE + 0.001:
        pts.append((r * math.cos(a), r * math.sin(a), roof_z(r, a)))
        r += 0.15
    pts[-1] = (RE * math.cos(a), RE * math.sin(a), roof_z(RE, a))
    # upturned tip beyond corner
    base = Vector(pts[-1])
    for t in range(8):
        tt = t / 7.0
        tp = base + Vector((math.cos(a), math.sin(a), 0)) * (0.28 * tt) + Vector((0, 0, 0.62 * tt * tt))
        pts.append(tuple(tp))
    for i in range(len(pts) - 1):
        tube_seg(bm, pts[i], pts[i + 1], 0.11, segs=8)
ob = obj_from_bm("hipridges", bm)
ob.data.materials.append(TILE)
for f in ob.data.polygons:
    f.material_index = 0

# rafter ends under eave
bm = bmesh.new()
for i in range(36):
    phi = 2 * math.pi * i / 36
    r0 = 2.25; r1 = 2.75
    z = 5.15
    a = Vector((r0 * math.cos(phi), r0 * math.sin(phi), z))
    b = Vector((r1 * math.cos(phi), r1 * math.sin(phi), z))
    tube_seg(bm, a, b, 0.045, segs=8)
ob = obj_from_bm("rafters", bm)
ob.data.materials.append(DARKW)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- finial
bm = bmesh.new()
lathe(bm, [(0.46, 0.0), (0.46, 0.1), (0.40, 0.12), (0.40, 0.26),
           (0.32, 0.28), (0.32, 0.40), (0.25, 0.42), (0.25, 0.52)], segs=24)
M = Matrix.Translation(Vector((0, 0, ZA)))
bmesh.ops.transform(bm, verts=bm.verts, matrix=M)
ob = obj_from_bm("finial_base", bm)
ob.data.materials.append(FIN)
for f in ob.data.polygons:
    f.material_index = 0

bm = bmesh.new()
prof = []
segs = 16
for i in range(segs + 1):
    tt = i / segs
    rr = 0.22 * math.sin(math.pi * tt) ** 0.9 + 0.02 * tt
    prof.append((rr * (1 - tt * 0.0), tt * 1.5))
prof = [(p[0], p[1]) for p in prof]
prof[0] = (0.16, 0.0)
lathe(bm, prof, segs=24)
M = Matrix.Translation(Vector((0, 0, ZA + 0.52)))
bmesh.ops.transform(bm, verts=bm.verts, matrix=M)
ob = obj_from_bm("finial_spire", bm)
ob.data.materials.append(FIN)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- ground
bm = bmesh.new()
segs = 64
ring_out = []
ring_in = []
for i in range(segs):
    a = 2 * math.pi * i / segs
    ring_out.append(bm.verts.new((14 * math.cos(a), 14 * math.sin(a), -0.02)))
for i in range(segs):
    a = 2 * math.pi * i / segs
    ring_in.append(bm.verts.new((5.0 * math.cos(a), 5.0 * math.sin(a), 0.0)))
for i in range(segs):
    j = (i + 1) % segs
    bm.faces.new([ring_out[i], ring_out[j], ring_in[j], ring_in[i]])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ob = obj_from_bm("ground", bm)
ob.data.materials.append(GREY)
for f in ob.data.polygons:
    f.material_index = 0

# ---------------------------------------------------------------- camera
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

# ---------------------------------------------------------------- lights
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

light("key", "AREA", (-8, -13, 13), (0, 0, 5), 900, 6)
light("fill", "AREA", (9, -6, 6), (0, 0, 5), 220, 6)

# ---------------------------------------------------------------- render settings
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