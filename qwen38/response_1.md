

```python
import bpy
import bmesh
import math
from mathutils import Vector, Matrix

random_seed = 42
try:
    import random
    random.seed(42)
except Exception:
    pass

# ---------------------------------------------------------------- clean scene
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
except Exception:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

scene = bpy.context.scene
D = math.pi / 180.0

# ---------------------------------------------------------------- materials
def s2l(c):
    out = []
    for v in c:
        v = max(0.0, min(1.0, v))
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)

def make_mat(name, col, rough, coat=0.0, bump=0.0, bump_scale=40.0, vary=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*s2l(col), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    try:
        bsdf.inputs["Coat Weight"].default_value = coat
    except Exception:
        pass
    if vary:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 9.0
        ramp = nt.nodes.new("ShaderNodeMixRGB")
        ramp.blend_type = 'MIX'
        ramp.inputs["Color1"].default_value = (*s2l(col), 1.0)
        ramp.inputs["Color2"].default_value = (*s2l(vary), 1.0)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump > 0:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = bump_scale
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(n2.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

mat_red   = make_mat("RedLacquer", (0.55, 0.10, 0.06), 0.42, coat=0.3, vary=(0.42, 0.07, 0.045))
mat_gold  = make_mat("BracketWood", (0.35, 0.22, 0.10), 0.5, bump=0.15, bump_scale=30)
mat_stone = make_mat("Granite", (0.62, 0.60, 0.57), 0.85, bump=0.12, bump_scale=60)
mat_tile  = make_mat("RoofTile", (0.42, 0.45, 0.48), 0.58, bump=0.10, bump_scale=90)
mat_fin   = make_mat("FinialStone", (0.50, 0.50, 0.50), 0.8, bump=0.10, bump_scale=50)

# ---------------------------------------------------------------- helpers
def bm_to_obj(bm, name, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    return ob

def add_box(bm, c, s, rz=0.0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    cr, sr = math.cos(rz), math.sin(rz)
    for v in r['verts']:
        x, y, z = v.co
        x, y = x * s[0], y * s[1]
        if rz:
            x, y = x * cr - y * sr, x * sr + y * cr
        v.co = (x + c[0], y + c[1], z * s[2] + c[2])

def add_cyl(bm, c, r1, r2, depth, dirv=None, seg=16):
    if dirv is None:
        M = Matrix.Translation(c)
    else:
        d = Vector(dirv).normalized()
        M = Matrix.Translation(c) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r1, radius2=r2, depth=depth, matrix=M)

def shade_smooth(ob):
    try:
        for p in ob.data.polygons:
            p.use_smooth = True
    except Exception:
        pass

# ---------------------------------------------------------------- geometry
R = 1.0                      # column hexagon radius
VANG = [0, 60, 120, 180, 240, 300]
EANG = [30, 90, 150, 210, 270, 300]     # bay (edge) centers
cols = [Vector((R * math.cos(a * D), R * math.sin(a * D), 0)) for a in VANG]

# ---- platform (two tiers, beveled)
def hex_prism(bm, rad, z0, z1):
    vs = [bm.verts.new((rad * math.cos((a + 30) * D), rad * math.sin((a + 30) * D), z0))
          for a in VANG]
    top = [bm.verts.new((rad * math.cos((a + 30) * D), rad * math.sin((a + 30) * D), z1))
           for a in VANG]
    bm.faces.new(vs[::-1])
    bm.faces.new(top)
    for i in range(6):
        bm.faces.new((vs[i], vs[(i + 1) % 6], top[(i + 1) % 6], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

bm = bmesh.new()
hex_prism(bm, 1.42, 0.0, 0.16)
bm2 = bmesh.new()
hex_prism(bm2, 1.30, 0.16, 0.34)
pl_ob = bm_to_obj(bm, "Platform", mat_stone)
pl2 = bm_to_obj(bm2, "PlatformTop", mat_stone)
for ob in (pl_ob, pl2):
    try:
        m = ob.modifiers.new("Bevel", 'BEVEL')
        m.width = 0.022
        m.segments = 2
        m.limit_method = 'ANGLE'
    except Exception:
        pass

# ---- columns + plinths
bm_st = bmesh.new()
for c in cols:
    add_cyl(bm_st, (c.x, c.y, 0.38), 0.105, 0.105, 0.08, seg=20)          # plinth
add_cyl  # (noop keep)
col_objs = []
for c in cols:
    mcol = bmesh.new()
    bmesh.ops.create_cone(mcol, cap_ends=True, cap_tris=False, segments=18,
                          radius1=0.062, radius2=0.050, depth=1.5,
                          matrix=Matrix.Translation((c.x, c.y, 0.42 + 0.75)))
    ob = bm_to_obj(mcol, "Column", mat_red)
    shade_smooth(ob)
    col_objs.append(ob)
bm_st_obj = bm_to_obj(bm_st, "Plinths", mat_stone)
shade_smooth(bm_st_obj)

# ---- red woodwork (architrave, railings, frieze, fascia)
bm_r = bmesh.new()

# architrave beams
for i in range(6):
    A, B = cols[i], cols[(i + 1) % 6]
    mid = (A + B) / 2
    ang = math.atan2(B.y - A.y, B.x - A.x)
    L = (B - A).length - 0.08
    add_box(bm_r, (mid.x, mid.y, 1.99), (L, 0.17, 0.14), ang)

# railing comb fretwork helper
def comb(bm, base, udir, L, z0, z1, t=0.022, d=0.032, n=None):
    if n is None:
        n = max(3, int(L / 0.15))
    cw = L / n
    up = Vector((0, 0, 1))
    def P(u, z):
        return base + udir * u + up * z
    def hbar(u1, u2, z):
        add_box(bm, (P(u1, z) + P(u2, z)) / 2, (abs(u2 - u1), d, t), math.atan2(udir.y, udir.x))
    def vbar(u, z1, z2):
        add_box(bm, P(u, (z1 + z2) / 2), (t, d, z2 - z1), math.atan2(udir.y, udir.x))
    hbar(0, L, z0)
    hbar(0, L, z1)
    for i in range(n):
        u = i * cw
        if i % 2 == 0:
            vbar(u + cw * 0.28, z0, z0 + (z1 - z0) * 0.55)
            hbar(u + cw * 0.28, u + cw * 0.72, z0 + (z1 - z0) * 0.55)
        else:
            vbar(u + cw * 0.72, z1, z1 - (z1 - z0) * 0.55)
            hbar(u + cw * 0.28, u + cw * 0.72, z1 - (z1 - z0) * 0.55)

# railings (front bay @270 open)
for i in range(6):
    A, B = cols[i], cols[(i + 1) % 6]
    if EANG[i] == 270:
        continue
    udir = (B - A).normalized()
    L = (B - A).length
    for u in (0.05, L - 0.05):
        p = A + udir * u
        add_box(bm_r, (p.x, p.y, 0.60), (0.075, 0.075, 0.52), math.atan2(udir.y, udir.x))
    comb(bm_r, A + udir * 0.09, udir, L - 0.18, 0.44, 0.50, n=4)   # top rail
    comb(bm_r, A + udir * 0.09, udir, L - 0.18, 0.13, 0.18, n=4)   # bottom rail
    comb(bm_r, A + udir * 0.12, udir, L - 0.24, 0.20, 0.43, n=5)   # fretwork

# upper frieze ring (lattice under eaves)
for c_ang in EANG:
    d = Vector((math.cos(c_ang * D), math.sin(c_ang * D), 0))
    udir = Vector((-d.y, d.x, 0))
    base = d * 1.22
    comb(bm_r, base - udir * 0.57, udir, 1.14, 2.06, 2.26, t=0.018, d=0.03, n=5)

# eave fascia (closed red band)
NA = 72
def eave_rz(phi):
    u = abs(((phi % (60 * D)) - 30 * D))
    r_e = 1.42 / math.cos(u) + 0.36 * math.exp(-(u / (16 * D)) ** 2)
    z_e = 2.30 + 0.34 * math.exp(-(u / (20 * D)) ** 2)
    return r_e, z_e
rings = [[], [], [], []]
for i in range(NA):
    phi = i * 2 * math.pi / NA
    r_e, z_e = eave_rz(phi)
    c, s = math.cos(phi), math.sin(phi)
    rings[0].append(bm_r.verts.new((r_e * c, r_e * s, z_e - 0.02)))
    rings[1].append(bm_r.verts.new((r_e * c, r_e * s, z_e - 0.11)))
    rings[2].append(bm_r.verts.new(((r_e - 0.05) * c, (r_e - 0.05) * s, z_e - 0.11)))
    rings[3].append(bm_r.verts.new(((r_e - 0.05) * c, (r_e - 0.05) * s, z_e - 0.04)))
for i in range(NA):
    j = (i + 1) % NA
    for k in range(4):
        bm_r.faces.new((rings[k][i], rings[k][j], rings[(k + 1) % 4][j], rings[(k + 1) % 4][i]))

bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
red_obj = bm_to_obj(bm_r, "RedWood", mat_red)

# ---- gold brackets at column tops
bm_g = bmesh.new()
for a in VANG:
    d = Vector((math.cos(a * D), math.sin(a * D), 0))
    c = Vector((R * d.x, R * d.y, 0))
    rz = a * D
    add_box(bm_g, ((c + d * 0.05).x, (c + d * 0.05).y, 1.885), (0.22, 0.13, 0.09), rz)
    add_box(bm_g, ((c + d * 0.10).x, (c + d * 0.10).y, 1.965), (0.18, 0.11, 0.08), rz)
    # carved scroll head
    sp = bmesh.ops.create_uvsphere(bm_g, u_segments=10, v_segments=6, radius=0.055)
    for v in sp['verts']:
        v.co.x = v.co.x * 1.25
        v.co.z = v.co.z * 0.9
        v.co += Vector((c + d * 0.17).x, (c + d * 0.17).y, 1.99)
    add_box(bm_g, ((c - d * 0.07).x, (c - d * 0.07).y, 1.90), (0.14, 0.09, 0.10), rz)  # que-ti
bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
gold_obj = bm_to_obj(bm_g, "Brackets", mat_gold)
shade_smooth(gold_obj)

# ---- roof surface
NA_R, NR = 120, 26
Z_APEX = 3.30
grid = []
for j in range(NR + 1):
    t = j / NR
    s = t ** 0.92
    row = []
    for i in range(NA_R):
        phi = i * 2 * math.pi / NA_R
        u = abs(((phi % (60 * D)) - 30 * D))
        r_e = 1.42 / math.cos(u) + 0.36 * math.exp(-(u / (16 * D)) ** 2)
        z_e = 2.30 + 0.34 * math.exp(-(u / (20 * D)) ** 2)
        r = 0.02 + s * (r_e - 0.02)
        z = z_e + (Z_APEX - z_e) * (1 - t) ** 2.15
        row.append(bm_v := None)
    grid.append(row)
bm_roof = bmesh.new()
verts = []
for j in range(NR + 1):
    t = j / NR
    s = t ** 0.92
    rowv = []
    for i in range(NA_R):
        phi = i * 2 * math.pi / NA_R
        u = abs(((phi % (60 * D)) - 30 * D))
        r_e = 1.42 / math.cos(u) + 0.36 * math.exp(-(u / (16 * D)) ** 2)
        z_e = 2.30 + 0.34 * math.exp(-(u / (20 * D)) ** 2)
        r = 0.02 + s * (r_e - 0.02)
        z = z_e + (Z_APEX - z_e) * (1 - t) ** 2.15
        rowv.append(bm_roof.verts.new((r * math.cos(phi), r * math.sin(phi), z)))
    verts.append(rowv)
for j in range(NR):
    for i in range(NA_R):
        i2 = (i + 1) % NA_R
        bm_roof.faces.new((verts[j][i], verts[j][i2], verts[j + 1][i2], verts[j + 1][i]))
bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)
roof = bm_to_obj(bm_roof, "Roof", mat_tile)
try:
    sm = roof.modifiers.new("Solid", 'SOLIDIFY')
    sm.thickness = 0.07
    sm.offset = -1.0
except Exception:
    pass
shade_smooth(roof)

def surf_pt(phi, t, lift=0.0):
    u = abs(((phi % (60 * D)) - 30 * D))
    r_e = 1.42 / math.cos(u) + 0.36 * math.exp(-(u / (16 * D)) ** 2)
    z_e = 2.30 + 0.34 * math.exp(-(u / (20 * D)) ** 2)
    s = t ** 0.92
    r = 0.02 + s * (r_e - 0.02) + lift
    z = z_e + (Z_APEX - z_e) * (1 - t) ** 2.15 + lift
    return (r * math.cos(phi), r * math.sin(phi), z)

# ---- tile rib curves (vertical barrel tiles + horizontal courses)
def make_curve(name, splines, bevel, res=2):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    for pts in splines:
        sp = cu.splines.new('NURBS')
        sp.points.add(len(pts) - 1)
        for k, p in enumerate(pts):
            sp.points[k].co = (p[0], p[1], p[2], 1.0)
        sp.use_endpoint_u = True
        sp.order_u = 3
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat_tile)
    return ob

v_splines = []
for c_ang in EANG:
    for du in (-24, -16, -8, 0, 8, 16, 24):
        phi = (c_ang + du) * D
        pts = [surf_pt(phi, 0.06 + 0.94 * k / 12, 0.012) for k in range(13)]
        v_splines.append(pts)
make_curve("TileRibs", v_splines, 0.030)

h_splines = []
for c_ang in EANG:
    for t in (0.22, 0.40, 0.58, 0.76, 0.92):
        pts = [surf_pt((c_ang + du) * D, t, 0.008) for du in range(-27, 28, 5)]
        h_splines.append(pts)
make_curve("TileCourses", h_splines, 0.011, res=1)

# hip ridges with upturned tips
hip_splines = []
for a in VANG:
    pts = []
    for k in range(10):
        t = k / 9.0 * 0.98
        pts.append(surf_pt(a * D, t, 0.012))
    for k in (1, 2, 3):
        r = 1.99 + 0.15 * k
        z = 2.64 + 0.17 * k
        pts.append((r * math.cos(a * D), r * math.sin(a * D), z))
    hip_splines.append(pts)
make_curve("HipRidges", hip_splines, 0.052, res=3)

# ---- drip caps + rafter ends
bm_t = bmesh.new()
for c_ang in EANG:
    for du in (-24, -16, -8, 0, 8, 16, 24):
        phi = (c_ang + du) * D
        p1 = surf_pt(phi, 1.0)
        p2 = surf_pt(phi, 0.86)
        d = (Vector(p1) - Vector(p2)).normalized()
        add_cyl(bm_t, p1, 0.036, 0.030, 0.05, dirv=d, seg=12)
for i in range(60):
    phi = i * 6 * D
    r_e, z_e = eave_rz(phi)
    c = ( (r_e - 0.12) * math.cos(phi), (r_e - 0.12) * math.sin(phi), z_e - 0.13 )
    add_cyl(bm_t, c, 0.022, 0.022, 0.06, dirv=(math.cos(phi), math.sin(phi), -0.30), seg=10)
bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
tile_extra = bm_to_obj(bm_t, "TileEnds", mat_tile)
shade_smooth(tile_extra)

# ---- finial (stacked drums + spire)
bm_f = bmesh.new()
add_cyl(bm_f, (0, 0, 3.30), 0.17, 0.17, 0.05, seg=24)
add_cyl(bm_f, (0, 0, 3.365), 0.135, 0.135, 0.05, seg=24)
add_cyl(bm_f, (0, 0, 3.43), 0.105, 0.105, 0.05, seg=24)
add_cyl(bm_f, (0, 0, 3.495), 0.078, 0.078, 0.05, seg=24)
sp = bmesh.ops.create_uvsphere(bm_f, u_segments=16, v_segments=10, radius=0.06)
for v in sp['verts']:
    v.co.x *= 0.85; v.co.z *= 1.25
    v.co += Vector((0, 0, 3.56))
bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=20,
                      radius1=0.055, radius2=0.0, depth=0.26,
                      matrix=Matrix.Translation((0, 0, 3.70)))
bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
fin = bm_to_obj(bm_f, "Finial", mat_fin)
shade_smooth(fin)

# ---------------------------------------------------------------- world / ground / lights
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (*s2l((0.5, 0.5, 0.5)), 1.0)
bg.inputs["Strength"].default_value = 1.0

gme = bpy.data.meshes.new("Ground")
gbm = bmesh.new()
bmesh.ops.create_grid(gbm, x_segments=1, y_segments=1, size=30)
gbm.to_mesh(gme)
gbm.free()
ground = bpy.data.objects.new("Ground", gme)
scene.collection.objects.link(ground)
ground.location.z = -0.002
try:
    ground.is_shadow_catcher = True
except Exception:
    pass

target = bpy.data.objects.new("Target", None)
target.location = (0, 0, 1.75)
scene.collection.objects.link(target)

def area_light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    scene.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    return lo

area_light("Key", (-3.4, -4.6, 5.4), 650, 3.5)
area_light("Fill", (4.6, -3.4, 3.0), 220, 4.5)
area_light("Top", (0.5, 1.5, 6.2), 150, 5.0)

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 50
cam = bpy.data.objects.new("Camera", cam_data)
cam.location = (0.6, -8.3, 3.25)
scene.collection.objects.link(cam)
con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'
scene.camera = cam

# ---------------------------------------------------------------- render settings
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

# ---------------------------------------------------------------- save + render
bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/qwen38/pavilion.blend")
scene.render.filepath = "D:/repos/modelingtest/qwen38/render.png"
bpy.ops.render.render(write_still=True)
```