```python
import bpy
import math
import random
from mathutils import Vector, Euler

random.seed(42)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def make_mat(name, srgb, roughness=0.6, noise_scale=0.0, noise_strength=0.03):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    lin = tuple(srgb_to_linear(c) for c in srgb)
    bsdf.inputs["Base Color"].default_value = (lin[0], lin[1], lin[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    try:
        bsdf.inputs["Metallic"].default_value = 0.0
    except Exception:
        pass
    if noise_scale > 0.0:
        try:
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            tc = nodes.new("ShaderNodeTexCoord")
            mp = nodes.new("ShaderNodeMapping")
            nz = nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = noise_scale
            try:
                nz.inputs["Detail"].default_value = 3.0
            except Exception:
                pass
            bump = nodes.new("ShaderNodeBump")
            try:
                bump.inputs["Strength"].default_value = noise_strength
            except Exception:
                pass
            links.new(tc.outputs["Object"], mp.inputs["Vector"])
            links.new(mp.outputs["Vector"], nz.inputs["Vector"])
            links.new(nz.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        except Exception:
            pass
    return mat

RED = make_mat("RedLacquer", (0.62, 0.19, 0.14), 0.45)
RED_DARK = make_mat("RedDark", (0.50, 0.14, 0.10), 0.50)
SOFFIT = make_mat("SoffitWood", (0.28, 0.13, 0.09), 0.75)
BROWN = make_mat("CarvedBrownGold", (0.35, 0.22, 0.10), 0.55)
STONE = make_mat("StoneGranite", (0.60, 0.58, 0.55), 0.88, noise_scale=28.0, noise_strength=0.025)
STONE_DARK = make_mat("StoneDark", (0.54, 0.52, 0.49), 0.90, noise_scale=28.0, noise_strength=0.025)
STONE_PLINTH = make_mat("StonePlinth", (0.62, 0.60, 0.57), 0.85, noise_scale=22.0, noise_strength=0.02)
STONE_FLOOR = make_mat("StoneFloor", (0.55, 0.53, 0.50), 0.90, noise_scale=24.0, noise_strength=0.02)
TILE = make_mat("RoofTile", (0.42, 0.45, 0.48), 0.55, noise_scale=18.0, noise_strength=0.03)
PAN = make_mat("PanTile", (0.22, 0.25, 0.27), 0.70)
TILE_DARK = make_mat("RoofTileDark", (0.30, 0.33, 0.36), 0.62)
FINIAL = make_mat("FinialStone", (0.42, 0.42, 0.42), 0.80, noise_scale=24.0, noise_strength=0.025)
RAFTER_END = make_mat("RafterEnd", (0.62, 0.60, 0.56), 0.80)

# ---------------------------------------------------------------- helpers
def create_mesh_object(name, verts, faces, mat=None, smooth=False, mats=None, face_mats=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    if mats:
        for m in mats:
            mesh.materials.append(m)
    elif mat is not None:
        mesh.materials.append(mat)
    if face_mats is not None:
        for p, mi in zip(mesh.polygons, face_mats):
            p.material_index = mi
    return obj

def prim_link(mat, smooth=False):
    obj = bpy.context.active_object
    if obj is not None and hasattr(obj.data, "materials"):
        obj.data.materials.append(mat)
        if smooth and hasattr(obj.data, "polygons"):
            for p in obj.data.polygons:
                p.use_smooth = True
    return obj

def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler()

def add_box_geo(verts, faces, center, dims, rot=(0.0, 0.0, 0.0)):
    c = Vector(center)
    hx, hy, hz = dims[0] / 2.0, dims[1] / 2.0, dims[2] / 2.0
    corners = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
               (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    rm = Euler(rot).to_matrix().to_4x4()
    base = len(verts)
    for co in corners:
        v = rm @ Vector(co) + c
        verts.append((v.x, v.y, v.z))
    faces.extend([
        (base + 0, base + 3, base + 2, base + 1),
        (base + 4, base + 5, base + 6, base + 7),
        (base + 0, base + 1, base + 5, base + 4),
        (base + 3, base + 7, base + 6, base + 2),
        (base + 0, base + 4, base + 7, base + 3),
        (base + 1, base + 2, base + 6, base + 5),
    ])

def create_box(name, center, dims, rot=(0.0, 0.0, 0.0), mat=None):
    verts, faces = [], []
    add_box_geo(verts, faces, center, dims, rot)
    return create_mesh_object(name, verts, faces, mat)

def add_cylinder_geo(verts, faces, center, radius, height, axis, top_radius=None, segments=12):
    if top_radius is None:
        top_radius = radius
    ax = Vector(axis).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    bc = Vector(center) - ax * (height / 2.0)
    tc = Vector(center) + ax * (height / 2.0)
    base = len(verts)
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        p = bc + u * (math.cos(a) * radius) + v * (math.sin(a) * radius)
        verts.append((p.x, p.y, p.z))
    top_base = len(verts)
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        p = tc + u * (math.cos(a) * top_radius) + v * (math.sin(a) * top_radius)
        verts.append((p.x, p.y, p.z))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((base + i, base + j, top_base + j, top_base + i))
    ci = len(verts)
    verts.append((bc.x, bc.y, bc.z))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((ci, base + j, base + i))
    ci2 = len(verts)
    verts.append((tc.x, tc.y, tc.z))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((ci2, top_base + i, top_base + j))

def make_cylinder_obj(name, center, radius, height, axis, mat, top_radius=None, segments=16):
    verts, faces = [], []
    add_cylinder_geo(verts, faces, center, radius, height, axis, top_radius, segments)
    return create_mesh_object(name, verts, faces, mat, smooth=True)

def make_lathe(name, stations, mat, segments=20):
    verts, faces = [], []
    ring_bases = []
    for z, r in stations:
        base = len(verts)
        ring_bases.append(base)
        rr = max(r, 0.001)
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            verts.append((math.cos(a) * rr, math.sin(a) * rr, z))
    for si in range(len(stations) - 1):
        a = ring_bases[si]
        b = ring_bases[si + 1]
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((a + j, b + j, b + j2, a + j2))
    ci = len(verts)
    verts.append((0.0, 0.0, stations[0][0] - 0.02))
    for j in range(segments):
        j2 = (j + 1) % segments
        faces.append((ci, ring_bases[0] + j2, ring_bases[0] + j))
    ci2 = len(verts)
    verts.append((0.0, 0.0, stations[-1][0] + 0.01))
    lb = ring_bases[-1]
    for j in range(segments):
        j2 = (j + 1) % segments
        faces.append((ci2, lb + j, lb + j2))
    return create_mesh_object(name, verts, faces, mat, smooth=True)

def create_hex_prism(name, r_bot, r_top, z_bot, z_top, mat):
    verts, faces = [], []
    for i in range(6):
        a = math.radians(60.0 * i)
        verts.append((math.cos(a) * r_bot, math.sin(a) * r_bot, z_bot))
    for i in range(6):
        a = math.radians(60.0 * i)
        verts.append((math.cos(a) * r_top, math.sin(a) * r_top, z_top))
    cb = len(verts); verts.append((0.0, 0.0, z_bot))
    ct = len(verts); verts.append((0.0, 0.0, z_top))
    for i in range(6):
        j = (i + 1) % 6
        faces.append((i, j, 6 + j, 6 + i))
        faces.append((ct, 6 + i, 6 + j))
        faces.append((cb, j, i))
    return create_mesh_object(name, verts, faces, mat)

def interp_radius(s, keys):
    if s <= keys[0][0]:
        return keys[0][1]
    for (x0, y0), (x1, y1) in zip(keys, keys[1:]):
        if s <= x1:
            return y0 + (y1 - y0) * (s - x0) / max(x1 - x0, 1e-6)
    return keys[-1][1]

# ---------------------------------------------------------------- lattice
def build_lattice_local(width, height, nx, ny, t=0.035, depth=0.04):
    verts, faces = [], []
    def hbar(x1, x2, y):
        add_box_geo(verts, faces, ((x1 + x2) / 2.0, y, 0.0), (abs(x2 - x1), t, depth))
    def vbar(x, y1, y2):
        add_box_geo(verts, faces, (x, (y1 + y2) / 2.0, 0.0), (t, abs(y2 - y1), depth))
    hw, hh = width / 2.0, height / 2.0
    hbar(-hw, hw, hh - t / 2.0)
    hbar(-hw, hw, -hh + t / 2.0)
    vbar(-hw + t / 2.0, -hh, hh)
    vbar(hw - t / 2.0, -hh, hh)
    for i in range(1, nx):
        vbar(-hw + width * i / nx, -hh, hh)
    for j in range(1, ny):
        hbar(-hw, hw, -hh + height * j / ny)
    for i in range(nx):
        for j in range(ny):
            x1 = -hw + width * i / nx
            x2 = -hw + width * (i + 1) / nx
            y1 = -hh + height * j / ny
            y2 = -hh + height * (j + 1) / ny
            cw, ch = x2 - x1, y2 - y1
            ins = min(0.085, cw * 0.26, ch * 0.26)
            if cw > 0.22 and ch > 0.16:
                hbar(x1 + ins, x2 - ins, y2 - ins)
                hbar(x1 + ins, x2 - ins, y1 + ins)
                vbar(x1 + ins, y1, y2)
                vbar(x2 - ins, y1, y2)
            cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            add_box_geo(verts, faces, (cx, cy, 0.0), (0.10, 0.024, depth), (0.0, 0.0, math.pi / 4.0))
            add_box_geo(verts, faces, (cx, cy, 0.0), (0.10, 0.024, depth), (0.0, 0.0, -math.pi / 4.0))
    return verts, faces

def place_lattice(name, local_verts, local_faces, mid, angle, z_center, mat):
    d = Vector((math.cos(angle), math.sin(angle), 0.0))
    n = Vector((-math.sin(angle), math.cos(angle), 0.0))
    verts = []
    for x, y, z in local_verts:
        p = Vector(mid) + d * x + Vector((0.0, 0.0, 1.0)) * (y + z_center) + n * z
        verts.append((p.x, p.y, p.z))
    return create_mesh_object(name, verts, local_faces, mat)

# ---------------------------------------------------------------- backdrop: flat grey world + shadow catcher only
try:
    world = scene.world if scene.world else bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (srgb_to_linear(0.5), srgb_to_linear(0.5), srgb_to_linear(0.5), 1.0)
        bg.inputs["Strength"].default_value = 1.0
except Exception:
    pass

bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, -0.01))
catcher = bpy.context.active_object
try:
    catcher.is_shadow_catcher = True
except Exception:
    pass

# ---------------------------------------------------------------- platform: LOW, total ~0.34
FLOOR_Z = 0.34
create_hex_prism("PlatformLower", 2.55, 2.44, 0.0, 0.16, STONE_DARK)
create_hex_prism("PlatformUpper", 2.30, 2.18, 0.155, 0.335, STONE)
create_hex_prism("PlatformFloor", 2.08, 2.03, 0.33, 0.34, STONE_FLOOR)

# ---------------------------------------------------------------- columns / beams / brackets
RC = 1.55
COL_H = 3.3
COL_R = 0.092
COL_TOP = FLOOR_Z + COL_H
BEAM_Z = COL_TOP + 0.12
EAVE_BEAM_Z = COL_TOP + 0.33
cols = []
for i in range(6):
    a = math.radians(60.0 * i)
    pos = (math.cos(a) * RC, math.sin(a) * RC)
    cols.append(pos)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.17, depth=0.10, location=(pos[0], pos[1], FLOOR_Z + 0.05))
    prim_link(STONE_PLINTH)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=COL_R, depth=COL_H, location=(pos[0], pos[1], FLOOR_Z + COL_H / 2.0))
    prim_link(RED, smooth=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.118, depth=0.09, location=(pos[0], pos[1], COL_TOP - 0.04))
    prim_link(RED)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.112, depth=0.07, location=(pos[0], pos[1], FLOOR_Z + 0.07))
    prim_link(RED)

edges = []
for i in range(6):
    a = cols[i]
    b = cols[(i + 1) % 6]
    edges.append((Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))))

for i, (a, b) in enumerate(edges):
    d = b - a
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2.0
    create_box("Beam_%d" % i, (mid.x, mid.y, BEAM_Z), (d.length + 0.16, 0.14, 0.14), (0.0, 0.0, ang), RED)
    create_box("EaveBeam_%d" % i, (mid.x, mid.y, EAVE_BEAM_Z), (d.length + 0.62, 0.13, 0.13), (0.0, 0.0, ang), RED_DARK)
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=2.42, depth=0.05, location=(0.0, 0.0, EAVE_BEAM_Z + 0.14))
prim_link(RED_DARK)

for i, pos in enumerate(cols):
    radial_ang = math.atan2(pos[1], pos[0])
    create_box("Capital_%d" % i, (pos[0], pos[1], COL_TOP + 0.05), (0.26, 0.26, 0.10), (0.0, 0.0, radial_ang), RED)
    for di in (-1, 1):
        j = (i + di) % 6
        other = cols[j]
        d = Vector((other[0] - pos[0], other[1] - pos[1], 0.0)).normalized()
        ang = math.atan2(d.y, d.x)
        create_box("BracketArm_%d_%d" % (i, di), (pos[0] + d.x * 0.26, pos[1] + d.y * 0.26, COL_TOP + 0.18),
                   (0.52, 0.11, 0.11), (0.0, 0.0, ang), BROWN)
        create_box("BracketArmLow_%d_%d" % (i, di), (pos[0] + d.x * 0.22, pos[1] + d.y * 0.22, COL_TOP + 0.06),
                   (0.44, 0.09, 0.09), (0.0, 0.0, ang), BROWN)
        create_box("BracketLeaf_%d_%d" % (i, di), (pos[0] + d.x * 0.30, pos[1] + d.y * 0.30, COL_TOP + 0.12),
                   (0.09, 0.09, 0.24), (0.0, 0.0, ang), BROWN)
    rd = Vector((math.cos(radial_ang), math.sin(radial_ang), 0.0))
    create_box("OuterBracket_%d" % i, (pos[0] + rd.x * 0.24, pos[1] + rd.y * 0.24, COL_TOP + 0.18),
               (0.46, 0.13, 0.13), (0.0, 0.0, radial_ang), BROWN)
    create_box("OuterBracketLow_%d" % i, (pos[0] + rd.x * 0.20, pos[1] + rd.y * 0.20, COL_TOP + 0.06),
               (0.40, 0.09, 0.09), (0.0, 0.0, radial_ang), BROWN)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.04,
                                         location=(pos[0] + rd.x * 0.48, pos[1] + rd.y * 0.48, COL_TOP + 0.18))
    prim_link(BROWN, smooth=True)

for i, (a, b) in enumerate(edges):
    d = b - a
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2.0
    lv, lf = build_lattice_local(d.length - 0.20, 0.36, 4, 1)
    place_lattice("Frieze_%d" % i, lv, lf, mid, ang, COL_TOP - 0.60, RED)

FRONT_EDGE = 4
for i, (a, b) in enumerate(edges):
    if i == FRONT_EDGE:
        continue
    d = b - a
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2.0
    create_box("Handrail_%d" % i, (mid.x, mid.y, FLOOR_Z + 0.66), (d.length + 0.10, 0.15, 0.08), (0.0, 0.0, ang), RED)
    create_box("BottomRail_%d" % i, (mid.x, mid.y, FLOOR_Z + 0.14), (d.length - 0.05, 0.09, 0.09), (0.0, 0.0, ang), RED)
    for tt in (0.06, 0.94, 0.5):
        p = a.lerp(b, tt)
        create_box("Post_%d_%d" % (i, int(tt * 100)), (p.x, p.y, FLOOR_Z + 0.41), (0.08, 0.08, 0.62), (0.0, 0.0, ang), RED)
    lv, lf = build_lattice_local(d.length - 0.24, 0.52, 3, 2)
    place_lattice("Railing_%d" % i, lv, lf, mid, ang, FLOOR_Z + 0.41, RED)

# ---------------------------------------------------------------- roof mathematics
RE_CORNER = 2.95
APEX_Z = 6.55
EAVE_Z = 4.55
UPLIFT = 0.30
CORNERS = [Vector((math.cos(math.radians(60.0 * i)) * RE_CORNER,
                   math.sin(math.radians(60.0 * i)) * RE_CORNER, 0.0)) for i in range(6)]

def roof_point(s, t, sec):
    A = CORNERS[sec]
    B = CORNERS[(sec + 1) % 6]
    eave = A.lerp(B, 0.5 + t)
    xy = eave * s
    f = (s ** 0.58) if s > 0.0 else 0.0
    z = APEX_Z - (APEX_Z - EAVE_Z) * f
    z -= 0.03 * (1.0 - (2.0 * t) ** 2) * (s ** 3)
    z += UPLIFT * (abs(2.0 * t) ** 2.0) * (s ** 4.0)
    return Vector((xy.x, xy.y, z))

def roof_basis(s, t, sec):
    ds = 0.02
    dt = 0.02
    ps = roof_point(min(s + ds, 1.04), t, sec) - roof_point(max(s - ds, 0.02), t, sec)
    pt = roof_point(s, min(t + dt, 0.5), sec) - roof_point(s, max(t - dt, -0.5), sec)
    T = ps.normalized()
    C_raw = pt.normalized()
    N = T.cross(C_raw)
    if N.length < 1e-6:
        N = Vector((0.0, 0.0, 1.0))
    N = N.normalized()
    if N.z < 0.0:
        N = -N
    C = N.cross(T).normalized()
    return T, C, N

def soffit_offset(s):
    if s <= 0.85:
        return 0.08
    return 0.08 - 0.03 * ((s - 0.85) / 0.15)

# ---------------------------------------------------------------- closed roof shell (recessed thinner rim)
NS, NT = 16, 16
s_vals = [0.04 + (0.96 * k / (NS - 1)) for k in range(NS)]
t_vals = [-0.5 + (1.0 * k / (NT - 1)) for k in range(NT)]
rv, rf, rfm = [], [], []
for sec in range(6):
    base_top = len(rv)
    for s in s_vals:
        for t in t_vals:
            p = roof_point(s, t, sec)
            rv.append((p.x, p.y, p.z))
    base_bot = len(rv)
    for s in s_vals:
        for t in t_vals:
            p = roof_point(s, t, sec)
            inset = 0.03 * max(0.0, min(1.0, (s - 0.85) / 0.15))
            if inset > 0.0:
                horiz = Vector((p.x, p.y, 0.0))
                if horiz.length > 1e-6:
                    p = p - horiz.normalized() * inset
            rv.append((p.x, p.y, p.z - soffit_offset(s)))
    apex_t = len(rv); rv.append((0.0, 0.0, APEX_Z))
    apex_b = len(rv); rv.append((0.0, 0.0, APEX_Z - 0.08))
    for ci in range(NT):
        rf.append((apex_t, base_top + ci, base_top + ci + 1)); rfm.append(0)
        rf.append((apex_b, base_bot + ci + 1, base_bot + ci)); rfm.append(1)
    for ri in range(NS - 1):
        for ci in range(NT - 1):
            a = base_top + ri * NT + ci
            rf.append((a, a + NT, a + NT + 1, a + 1)); rfm.append(0)
            ba = base_bot + ri * NT + ci
            rf.append((ba, ba + 1, ba + NT + 1, ba + NT)); rfm.append(1)
    r_last = (NS - 1) * NT
    for ci in range(NT - 1):
        rf.append((base_top + r_last + ci, base_bot + r_last + ci,
                   base_bot + r_last + ci + 1, base_top + r_last + ci + 1)); rfm.append(1)
    for ri in range(NS - 1):
        rf.append((base_top + ri * NT, base_bot + ri * NT,
                   base_bot + (ri + 1) * NT, base_top + (ri + 1) * NT)); rfm.append(1)
        rf.append((base_top + ri * NT + NT - 1, base_top + (ri + 1) * NT + NT - 1,
                   base_bot + (ri + 1) * NT + NT - 1, base_bot + ri * NT + NT - 1)); rfm.append(1)

create_mesh_object("Roof", rv, rf, smooth=True, mats=[PAN, SOFFIT], face_mats=rfm)

# ---------------------------------------------------------------- barrel tiles: full round tubes
ribv, ribf = [], []
capv, capf = [], []
RIB_R = 0.05
rib_stations = [0.025, 0.07, 0.14, 0.24, 0.35, 0.47, 0.59, 0.70, 0.80, 0.89, 0.96, 1.0, 1.03]
NPROF = 12
for sec in range(6):
    for ri_i in range(26):
        t = -0.475 + 0.95 * ri_i / 25.0
        stations = []
        for s in rib_stations:
            p = roof_point(s, t, sec)
            T, C, N = roof_basis(s, t, sec)
            stations.append((p, T, C, N))
        ring_bases = []
        for (p, T, C, N) in stations:
            centre = p + N * (RIB_R * 0.55)
            base = len(ribv)
            ring_bases.append(base)
            for k in range(NPROF):
                ang = 2.0 * math.pi * k / NPROF
                q = centre + C * (RIB_R * math.cos(ang)) + N * (RIB_R * math.sin(ang))
                ribv.append((q.x, q.y, q.z))
        for si in range(len(stations) - 1):
            a = ring_bases[si]
            b = ring_bases[si + 1]
            for k in range(NPROF):
                k2 = (k + 1) % NPROF
                ribf.append((a + k, a + k2, b + k2, b + k))
        p0, T0, C0, N0 = stations[0]
        add_cylinder_geo(capv, capf, p0 - T0 * 0.01, RIB_R, 0.03, T0, segments=12)
        p1, T1, C1, N1 = stations[-1]
        add_cylinder_geo(capv, capf, p1 + T1 * 0.01, RIB_R, 0.03, T1, segments=12)

create_mesh_object("TileRibs", ribv, ribf, TILE, smooth=True)
create_mesh_object("TileEndCaps", capv, capf, TILE_DARK, smooth=True)

# short pale rafter ends, tucked under caps, not beyond eave
rav, raf = [], []
for sec in range(6):
    for t in (-0.38, -0.19, 0.0, 0.19, 0.38):
        p = roof_point(0.95, t, sec)
        d = Vector((p.x, p.y, 0.0)).normalized()
        add_cylinder_geo(rav, raf, (p.x, p.y, p.z - 0.075), 0.0275, 0.08, d, segments=12)
create_mesh_object("RafterEnds", rav, raf, RAFTER_END, smooth=True)

# ---------------------------------------------------------------- hip ridges on facet boundaries
hip_keys = [(0.04, 0.08), (0.30, 0.105), (1.0, 0.10)]
hip_s_main = [0.04, 0.12, 0.24, 0.36, 0.48, 0.60, 0.72, 0.84, 0.93, 1.0]
hipv, hipf = [], []
for sec in range(6):
    theta = math.radians(60.0 * sec)
    rdir = CORNERS[sec].normalized()
    C_fixed = Vector((-math.sin(theta), math.cos(theta), 0.0))
    hip_pts = [roof_point(s, 0.5, sec) for s in hip_s_main]
    hip_rad = [interp_radius(s, hip_keys) for s in hip_s_main]
    corner_pt = hip_pts[-1]
    for u in (0.33, 0.66, 1.0):
        out = 0.18 * u
        rise = 0.20 * u * u
        hip_pts.append(Vector((CORNERS[sec].x + rdir.x * out, CORNERS[sec].y + rdir.y * out, corner_pt.z + rise)))
        hip_rad.append(0.10 + (0.035 - 0.10) * u)
    ring_bases = []
    centres = []
    for idx, p in enumerate(hip_pts):
        p_prev = hip_pts[max(idx - 1, 0)]
        p_next = hip_pts[min(idx + 1, len(hip_pts) - 1)]
        T = (p_next - p_prev).normalized()
        N = T.cross(C_fixed)
        if N.length < 1e-6:
            N = Vector((0.0, 0.0, 1.0))
        N = N.normalized()
        r = hip_rad[idx]
        centre = p + N * (r * 0.35)
        centres.append(centre)
        base = len(hipv)
        ring_bases.append(base)
        for k in range(12):
            ang = 2.0 * math.pi * k / 12.0
            q = centre + C_fixed * (r * math.cos(ang)) + N * (r * math.sin(ang))
            hipv.append((q.x, q.y, q.z))
    for si in range(len(hip_pts) - 1):
        a = ring_bases[si]
        b = ring_bases[si + 1]
        for k in range(12):
            k2 = (k + 1) % 12
            hipf.append((a + k, a + k2, b + k2, b + k))
    ci = len(hipv); hipv.append((centres[0].x, centres[0].y, centres[0].z))
    for k in range(12):
        hipf.append((ci, ring_bases[0] + (k + 1) % 12, ring_bases[0] + k))
    ci2 = len(hipv); hipv.append((centres[-1].x, centres[-1].y, centres[-1].z))
    for k in range(12):
        hipf.append((ci2, ring_bases[-1] + k, ring_bases[-1] + (k + 1) % 12))

create_mesh_object("HipRidges", hipv, hipf, TILE_DARK, smooth=True)

# ---------------------------------------------------------------- finial: narrow moulded collar at apex
make_lathe("FinialCollar", [
    (APEX_Z - 0.04, 0.34), (APEX_Z + 0.00, 0.345), (APEX_Z + 0.05, 0.315),
    (APEX_Z + 0.09, 0.298), (APEX_Z + 0.12, 0.305)
], FINIAL, segments=24)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.29, depth=0.20, location=(0.0, 0.0, APEX_Z + 0.20))
prim_link(FINIAL)
bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.035, major_segments=24, minor_segments=8,
                                 location=(0.0, 0.0, APEX_Z + 0.33))
prim_link(FINIAL, smooth=True)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.20, depth=0.16, location=(0.0, 0.0, APEX_Z + 0.45))
prim_link(FINIAL)
make_cylinder_obj("FinialNeck", (0.0, 0.0, APEX_Z + 0.63), 0.19, 0.24, (0.0, 0.0, 1.0), FINIAL, top_radius=0.09, segments=20)
make_lathe("FinialSpire", [
    (APEX_Z + 0.74, 0.09), (APEX_Z + 0.82, 0.13), (APEX_Z + 0.94, 0.125),
    (APEX_Z + 1.06, 0.095), (APEX_Z + 1.19, 0.055), (APEX_Z + 1.30, 0.022), (APEX_Z + 1.38, 0.001)
], FINIAL, segments=20)

# ---------------------------------------------------------------- lights
bpy.ops.object.light_add(type="SUN", location=(-4.0, -5.0, 9.0))
sun = bpy.context.active_object
sun.data.energy = 5.04
try:
    sun.data.angle = 0.5
except Exception:
    pass
look_at(sun, (0.0, 0.0, 3.0))

bpy.ops.object.light_add(type="AREA", location=(6.0, -3.0, 4.5))
fill = bpy.context.active_object
fill.data.energy = 180.0
try:
    fill.data.shape = "DISK"
    fill.data.size = 4.0
except Exception:
    pass
look_at(fill, (0.0, 0.0, 3.0))

# ---------------------------------------------------------------- camera: flat-front on -Y axis
bpy.ops.object.camera_add(location=(0.0, -15.2, 6.3))
cam = bpy.context.active_object
scene.camera = cam
cam.data.lens = 60.0
cam.data.clip_start = 0.1
cam.data.clip_end = 100.0
look_at(cam, (0.0, 0.0, 3.35))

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

bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/openrouter/pavilion.blend")
scene.render.filepath = "D:/repos/modelingtest/openrouter/render.png"
bpy.ops.render.render(write_still=True)
```