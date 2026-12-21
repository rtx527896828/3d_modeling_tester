Plan: three targeted fixes only — (1) hip-ridge tips shortened to ~0.20 out / 0.18 up with a chunky radius tapering ~0.06→0.04; (2) new darker palette (deep vermilion red, bluish-grey tiles, warm-grey granite, grey finial), eave end-caps rebuilt as smooth protruding bluish-grey spheres all in one material (eliminates the alternating black/white dots), lights reduced ~28%, plus an 'AgX - Punchy' look attempt with fallbacks to fight the wash-out; (3) frieze/railing lattice rebuilt as a pure rectilinear grid of interlocking rectangles (verticals + horizontals + alternating inner rectangles) — no diagonals, so the centre V is gone. Everything else (camera, open front bay, platform, columns, finial, roof shape) is unchanged.

```python
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

random.seed(42)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------- helpers ----------------
def s2l(c):
    return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4

def col4(rgb_srgb, a=1.0):
    return tuple(s2l(c) for c in rgb_srgb) + (a,)

def new_obj(name, data, mat=None):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    if mat: ob.data.materials.append(mat)
    return ob

def bm_to_obj(name, bm, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return new_obj(name, me, mat)

def add_box(bm, center, size, rotz=0.0, rotx=0.0, roty=0.0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    M = (Matrix.Translation(center)
         @ Matrix.Rotation(rotz, 4, 'Z')
         @ Matrix.Rotation(rotx, 4, 'X')
         @ Matrix.Rotation(roty, 4, 'Y')
         @ Matrix.Diagonal(Vector(size).to_4d()))
    bmesh.ops.transform(bm, matrix=M, verts=res['verts'])

def add_cyl(bm, center, r1, r2, depth, segs=16, rot=None):
    M = Matrix.Translation(center)
    if rot is not None:
        M = M @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r1, radius2=r2, depth=depth, matrix=M)

def add_sphere(bm, center, radius, rot=None, scale=(1,1,1)):
    M = Matrix.Translation(center)
    if rot is not None:
        M = M @ rot
    M = M @ Matrix.Diagonal(Vector(scale).to_4d())
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=radius, matrix=M)

def hex_prism(bm, R, z0, z1):
    bot = []; top = []
    for k in range(6):
        a = VANG[k]
        bot.append(bm.verts.new((R*math.cos(a), R*math.sin(a), z0)))
        top.append(bm.verts.new((R*math.cos(a), R*math.sin(a), z1)))
    for k in range(6):
        k2 = (k+1) % 6
        bm.faces.new((bot[k], bot[k2], top[k2], top[k]))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)

def smooth_by_angle(ob, ang=45.0):
    try:
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
    except Exception:
        try:
            for p in ob.data.polygons: p.use_smooth = True
        except Exception:
            pass
    ob.select_set(False)

def make_mat(name, rgb, rough, metal=0.0, bump=0.0, bscale=10.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = col4(rgb)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if bump > 0:
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = bscale
        noise.inputs['Detail'].default_value = 6.0
        bumpn = nt.nodes.new('ShaderNodeBump')
        bumpn.inputs['Strength'].default_value = bump
        nt.links.new(noise.outputs['Fac'], bumpn.inputs['Height'])
        nt.links.new(bumpn.outputs['Normal'], bsdf.inputs['Normal'])
    return m

MAT_RED    = make_mat('redlacquer', (0.62, 0.19, 0.12), 0.45, bump=0.05, bscale=14.0)
MAT_DARK   = make_mat('carvedwood', (0.33, 0.20, 0.09), 0.55, bump=0.08, bscale=20.0)
MAT_STONE  = make_mat('granite',   (0.60, 0.58, 0.54), 0.85, bump=0.10, bscale=30.0)
MAT_TILE   = make_mat('tile',      (0.43, 0.47, 0.50), 0.60, bump=0.04, bscale=25.0)
MAT_CAP    = make_mat('tilecap',   (0.46, 0.50, 0.54), 0.55, bump=0.03, bscale=25.0)
MAT_FIN    = make_mat('finial',    (0.42, 0.42, 0.42), 0.70, bump=0.06, bscale=22.0)

# ---------------- constants ----------------
RC = 1.55
VANG = [math.radians(60*k) for k in range(6)]
def vpos(i, r):
    a = VANG[i % 6]
    return Vector((r*math.cos(a), r*math.sin(a), 0.0))
Z_BASE = 0.45
H_COL = 2.0
Z_COLTOP = Z_BASE + H_COL          # 2.45
Z_APEX = 4.05
Z_EAVE = 2.78
RE = 2.45

# ---------------- stone platform (two low tiers) ----------------
bm = bmesh.new()
hex_prism(bm, 2.30, 0.0, 0.22)
hex_prism(bm, 2.05, 0.22, 0.45)
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.025, segments=2, profile=0.7, affect='EDGES')
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
plat = bm_to_obj('platform', bm, MAT_STONE)
smooth_by_angle(plat, 30)

bm = bmesh.new()
for i in range(6):
    p = vpos(i, RC)
    add_cyl(bm, (p.x, p.y, Z_BASE+0.06), 0.15, 0.13, 0.12, segs=16)
plin = bm_to_obj('plinths', bm, MAT_STONE); smooth_by_angle(plin)

# ---------------- columns ----------------
bm = bmesh.new()
for i in range(6):
    p = vpos(i, RC)
    add_cyl(bm, (p.x, p.y, Z_BASE+0.10+(Z_COLTOP-Z_BASE-0.10)/2), 0.095, 0.075, (Z_COLTOP-Z_BASE-0.10), segs=16)
    add_cyl(bm, (p.x, p.y, Z_COLTOP-0.02), 0.085, 0.085, 0.06, segs=16)
cols = bm_to_obj('columns', bm, MAT_RED); smooth_by_angle(cols)

# ---------------- beams / architrave / plates ----------------
bm = bmesh.new()
for i in range(6):
    a = vpos(i, RC); b = vpos((i+1)%6, RC)
    mid = (a+b)/2; d = b-a; L = d.length; ang = math.atan2(d.y, d.x)
    add_box(bm, (mid.x, mid.y, Z_COLTOP-0.05), (L+0.10, 0.11, 0.14), rotz=ang)
    add_box(bm, (mid.x, mid.y, 2.62), (L+0.10, 0.10, 0.10), rotz=ang)
beams = bm_to_obj('beams', bm, MAT_RED)

# ---------------- rectilinear interlocking-rectangle lattice ----------------
def lattice_grid(bm, W, H, t, d, center, ang):
    M = Matrix.Translation(center) @ Matrix.Rotation(ang, 4, 'Z')
    def bar(x, z, sx, sz):
        add_box(bm, M @ Vector((x, 0, z)), (sx, d, sz), rotz=ang)
    hw = W/2.0
    hh = H/2.0
    bar(0,  hh - t/2, W, t)          # top rail
    bar(0, -hh + t/2, W, t)          # bottom rail
    n = max(3, int(W/0.19))
    cw = W/n
    for i in range(n+1):             # full-height verticals
        bar(-hw + cw*i, 0, t, H)
    bar(0,  hh*0.5, W*0.98, t*0.8)   # inner horizontals
    bar(0, -hh*0.5, W*0.98, t*0.8)
    for i in range(n):               # alternating interlocking inner rectangles
        xc = -hw + cw*(i+0.5)
        rw = cw*0.55
        rh = H*0.30
        zoff = hh*0.25 if (i % 2 == 0) else -hh*0.25
        bar(xc, zoff + rh/2, rw, t*0.8)
        bar(xc, zoff - rh/2, rw, t*0.8)
        bar(xc - rw/2, zoff, t*0.8, rh)
        bar(xc + rw/2, zoff, t*0.8, rh)

# railings on 5 bays (front bay index 4 open as entrance)
for i in range(6):
    if i == 4: continue
    a = vpos(i, RC); b = vpos((i+1)%6, RC)
    mid = (a+b)/2; d = b-a; ang = math.atan2(d.y, d.x); L = d.length - 0.26
    bm = bmesh.new()
    M = Matrix.Translation((mid.x, mid.y, 0)) @ Matrix.Rotation(ang, 4, 'Z')
    add_box(bm, M @ Vector((0,0,Z_BASE+0.52)), (L, 0.09, 0.07), rotz=ang)
    add_box(bm, M @ Vector((0,0,Z_BASE+0.14)), (L, 0.07, 0.06), rotz=ang)
    for sx in (-L/2+0.03, L/2-0.03):
        add_box(bm, M @ Vector((sx,0,Z_BASE+0.34)), (0.06, 0.06, 0.50), rotz=ang)
    lattice_grid(bm, L-0.08, 0.34, 0.02, 0.035, (mid.x, mid.y, Z_BASE+0.36), ang)
    bm_to_obj('railing%d' % i, bm, MAT_RED)

# upper frieze (gua-luo) band, all 6 bays, ~0.38 tall, no diagonals
bm = bmesh.new()
for i in range(6):
    a = vpos(i, RC); b = vpos((i+1)%6, RC)
    mid = (a+b)/2; d = b-a; ang = math.atan2(d.y, d.x); L = d.length - 0.20
    lattice_grid(bm, L, 0.38, 0.02, 0.04, (mid.x, mid.y, 2.14), ang)
frieze = bm_to_obj('frieze', bm, MAT_RED)

# ---------------- brackets / corbels (red) + carved arms (dark) ----------------
bm = bmesh.new()
cd = bmesh.new()
for i in range(6):
    p = vpos(i, RC)
    out = Vector((p.x, p.y, 0)).normalized()
    ang = math.atan2(out.y, out.x)
    M = Matrix.Translation((p.x, p.y, 0)) @ Matrix.Rotation(ang, 4, 'Z')
    add_box(bm, M @ Vector((0,0,Z_COLTOP+0.06)), (0.20, 0.20, 0.06), rotz=ang)
    add_box(bm, M @ Vector((0.10,0,Z_COLTOP+0.12)), (0.26, 0.07, 0.05), rotz=ang)
    add_box(bm, M @ Vector((0.0,0,Z_COLTOP+0.12)), (0.07, 0.26, 0.05), rotz=ang)
    add_box(cd, M @ Vector((0.14,0,Z_COLTOP+0.18)), (0.24, 0.09, 0.05), rotz=ang, roty=math.radians(-18))
    add_box(cd, M @ Vector((0.0,0.14,Z_COLTOP+0.18)), (0.09, 0.24, 0.05), rotz=ang, rotx=math.radians(18))
brk = bm_to_obj('brackets', bm, MAT_RED)
cdk = bm_to_obj('bracketarms', cd, MAT_DARK)

# que-ti spandrel corner braces under frieze
cu2 = bpy.data.curves.new('spandrels', 'CURVE'); cu2.dimensions = '3D'
cu2.bevel_depth = 0.018; cu2.bevel_resolution = 2; cu2.fill_mode = 'FULL'
for i in range(6):
    a = vpos(i, RC); b = vpos((i+1)%6, RC)
    d = b-a; ang = math.atan2(d.y, d.x); mid = (a+b)/2
    M = Matrix.Translation((mid.x, mid.y, 0)) @ Matrix.Rotation(ang, 4, 'Z')
    for sgn in (-1, 1):
        sp = cu2.splines.new('POLY')
        pts = []
        n = 8
        for k in range(n):
            t = k/(n-1)
            z = 2.30 - 0.22*(t**1.4)
            pts.append((sgn*(0.30 - 0.28*t**0.7), 0.0, z))
        sp.points.add(len(pts)-1)
        for j, pt in enumerate(pts):
            co = M @ Vector(pt)
            sp.points[j].co = (co.x, co.y, co.z, 1.0)
sp_ob = new_obj('spandrels', cu2, MAT_RED)

# ---------------- roof (concave profile + corner uplift) ----------------
def roof_pt(u, v):
    k = min(int(u*6.0), 5)
    uu = min(max(u*6.0 - k, 0.0), 1.0)
    P0 = vpos(k, RE); P1 = vpos(k+1, RE)
    eave = P0.lerp(P1, uu)
    re = eave.length
    r0 = 0.10
    cf = (2*abs(uu-0.5))**2
    r = r0 + (re - r0)*v + 0.25*(v**4)*cf
    z = Z_APEX + (Z_EAVE - Z_APEX)*(v**0.7)
    z += 0.45*(v**3)*(0.25 + 0.75*cf)
    a = VANG[k] + math.radians(60.0)*uu
    return Vector((r*math.cos(a), r*math.sin(a), z))

bm = bmesh.new()
nu, nv = 8, 14
for k in range(6):
    grid = []
    for iv in range(nv+1):
        row = []
        v = iv/nv
        for iu in range(nu+1):
            u = (k + iu/nu)/6.0
            row.append(bm.verts.new(roof_pt(u, v)))
        grid.append(row)
    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((grid[iv][iu], grid[iv][iu+1], grid[iv+1][iu+1], grid[iv+1][iu]))
bmesh.ops.solidify(bm, geom=bm.faces[:] + bm.edges[:] + bm.verts[:], thickness=0.05)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
roof = bm_to_obj('roof', bm, MAT_TILE)
smooth_by_angle(roof, 40)

# hip ridges: chunky roll down the hip, short compact curled tip (翘角)
cu = bpy.data.curves.new('hips', 'CURVE'); cu.dimensions = '3D'
cu.bevel_depth = 0.06; cu.bevel_resolution = 3; cu.fill_mode = 'FULL'; cu.resolution_u = 6
for k in range(6):
    sp = cu.splines.new('POLY'); pts = []; radii = []
    n = 14
    for j in range(n):
        v = j/(n-1)
        pts.append(roof_pt(k/6.0, v))
        radii.append(1.0 - 0.10*v)
    base = roof_pt(k/6.0, 1.0)
    outd = Vector((math.cos(VANG[k]), math.sin(VANG[k]), 0)).normalized()
    for ext, rise, rad in ((0.07,0.05,0.90), (0.14,0.11,0.75), (0.20,0.18,0.65)):
        pts.append(base + outd*ext + Vector((0,0,rise)))
        radii.append(rad)
    sp.points.add(len(pts)-1)
    for j, p in enumerate(pts):
        sp.points[j].co = (p.x, p.y, p.z, 1.0)
        sp.points[j].radius = radii[j]
hips = new_obj('hips', cu, MAT_TILE)

# tile ribs: 12 narrow ribs per facet
cu = bpy.data.curves.new('ribs', 'CURVE'); cu.dimensions = '3D'
cu.bevel_depth = 0.045; cu.bevel_resolution = 2; cu.fill_mode = 'FULL'; cu.resolution_u = 4
for k in range(6):
    for m in range(12):
        u_frac = (m + 0.5)/12.0
        sp = cu.splines.new('POLY'); pts = []
        n = 12
        for j in range(n):
            v = j/(n-1)*0.97
            p = roof_pt((k+u_frac)/6.0, v)
            outd = Vector((p.x, p.y, 0)).normalized()
            p = p + outd*0.028 + Vector((0,0,0.028))
            pts.append(p)
        sp.points.add(len(pts)-1)
        for j, p in enumerate(pts): sp.points[j].co = (p.x, p.y, p.z, 1.0)
ribs = new_obj('ribs', cu, MAT_TILE)

# eave end caps: protruding smooth bluish-grey spheres (single material)
bm = bmesh.new()
for k in range(6):
    for m in range(13):
        uf = m/12.0
        u = (k+uf)/6.0
        p = roof_pt(u, 1.0)
        outd = Vector((p.x, p.y, 0)).normalized()
        rot = outd.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        add_sphere(bm, p + outd*0.02, 0.055, rot=rot, scale=(1.0, 1.0, 0.7))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
caps = bm_to_obj('eavecaps', bm, MAT_CAP)
smooth_by_angle(caps, 60)

# rafters under the eave
bm2 = bmesh.new()
for k in range(6):
    for m in range(9):
        uf = 0.12 + 0.76*m/8.0
        u = (k+uf)/6.0
        p = roof_pt(u, 1.0)
        outd = Vector((p.x, p.y, 0)).normalized()
        rot = outd.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        add_cyl(bm2, p - outd*0.10 + Vector((0,0,-0.09)), 0.028, 0.028, 0.30, segs=8, rot=rot)
bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
raft = bm_to_obj('rafters', bm2, MAT_RED)

# ---------------- finial ----------------
bm = bmesh.new()
add_cyl(bm, (0,0,Z_APEX+0.02), 0.20, 0.16, 0.08, segs=16)
add_cyl(bm, (0,0,Z_APEX+0.12), 0.13, 0.11, 0.12, segs=16)
add_cyl(bm, (0,0,Z_APEX+0.22), 0.10, 0.09, 0.07, segs=16)
add_cyl(bm, (0,0,Z_APEX+0.30), 0.08, 0.06, 0.08, segs=16)
add_sphere(bm, (0,0,Z_APEX+0.44), 0.09, scale=(1,1,1.5))
add_cyl(bm, (0,0,Z_APEX+0.62), 0.05, 0.0, 0.28, segs=12)
fin = bm_to_obj('finial', bm, MAT_FIN); smooth_by_angle(fin)

# ---------------- shadow catcher ground + world ----------------
bm = bmesh.new()
add_box(bm, (0,0,-0.02), (200,200,0.04))
gnd = bm_to_obj('ground', bm, None)
try:
    gnd.is_shadow_catcher = True
except Exception:
    pass

world = bpy.data.worlds.new('World')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.22, 0.22, 0.22, 1.0)
bg.inputs['Strength'].default_value = 1.0

def area_light(name, loc, target, power, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = power; ld.size = size
    ob = new_obj(name, ld)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob
area_light('key',  (-5,-4,7),   (0,0,2),   720,  6.0)
area_light('fill', (6,-3,3.5),  (0,0,2),   290,  7.0)
area_light('rim',  (0,6,6),     (0,0,2.5), 220,  5.0)

cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 50.0
cam = new_obj('cam', cam_d)
cam.location = (0.0, -8.8, 2.35)
d = Vector((0,0,2.0)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

# ---------------- render settings ----------------
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
try:
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
try:
    scene.view_settings.view_transform = 'AgX'
    for lk in ('AgX - Punchy', 'Punchy', 'AgX - Medium High Contrast',
               'Medium High Contrast', 'None'):
        try:
            scene.view_settings.look = lk
            break
        except Exception:
            continue
except Exception:
    pass

os.makedirs("D:/repos/modelingtest/qwen4", exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/qwen4/pavilion.blend")
scene.render.filepath = "D:/repos/modelingtest/qwen4/render.png"
bpy.ops.render.render(write_still=True)
```