Rebuilding the roof as smooth concave facets with thin tile ribs and modest hip ridges, cleaning the platform to two hex prisms, lengthening the finial, fixing the shadow-catcher backdrop, and pulling the camera back for full framing:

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

RED = make_mat("RedLacquer", (0.48, 0.08, 0.05), 0.45)
RED_DARK = make_mat("RedDark", (0.38, 0.06, 0.04), 0.50)
SOFFIT = make_mat("SoffitWood", (0.25, 0.12, 0.08), 0.70)
BROWN = make_mat("CarvedBrownGold", (0.35, 0.22, 0.10), 0.55)
STONE = make_mat("StoneGranite", (0.62, 0.60, 0.57), 0.88, noise_scale=28.0, noise_strength=0.025)
STONE_LIGHT = make_mat("StoneLight", (0.68, 0.66, 0.62), 0.85, noise_scale=22.0, noise_strength=0.02)
TILE = make_mat("RoofTile", (0.42, 0.45, 0.48), 0.62, noise_scale=18.0, noise_strength=0.03)
TILE_DARK = make_mat("RoofTileDark", (0.34, 0.37, 0.40), 0.65)
FINIAL = make_mat("FinialStone", (0.50, 0.50, 0.50), 0.80, noise_scale=24.0, noise_strength=0.025)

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
    # stations: (z, radius) bottom -> top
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
        faces.append((i, j, 6 + j, 6 + i))          # side
        faces.append((ct, 6 + i, 6 + j))            # top
        faces.append((cb, j, i))                    # bottom
    return create_mesh_object(name, verts, faces, mat)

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

# ---------------------------------------------------------------- backdrop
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

# ---------------------------------------------------------------- platform (one clean solid, two chamfered tiers)
FLOOR_Z = 0.90
create_hex_prism("PlatformLower", 2.55, 2.42, 0.0, 0.42, STONE)
create_hex_prism("PlatformUpper", 2.28, 2.16, 0.42, FLOOR_Z, STONE_LIGHT)

# ---------------------------------------------------------------- columns / beams / brackets
RC = 1.55
COL_H = 3.0
COL_TOP = FLOOR_Z + COL_H
BEAM_Z = COL_TOP + 0.12
EAVE_BEAM_Z = COL_TOP + 0.33
cols = []
for i in range(6):
    a = math.radians(60.0 * i)
    pos = (math.cos(a) * RC, math.sin(a) * RC)
    cols.append(pos)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.17, depth=0.10, location=(pos[0], pos[1], FLOOR_Z + 0.05))
    prim_link(STONE_LIGHT)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.10, depth=COL_H, location=(pos[0], pos[1], FLOOR_Z + COL_H / 2.0))
    prim_link(RED, smooth=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.135, depth=0.09, location=(pos[0], pos[1], COL_TOP - 0.04))
    prim_link(RED)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.125, depth=0.07, location=(pos[0], pos[1], FLOOR_Z + 0.07))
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
    create_box("Capital_%d" % i, (pos[0], pos[1], COL_TOP + 0.05), (0.27, 0.27, 0.10), (0.0, 0.0, radial_ang), RED)
    for di in (-1, 1):
        j = (i + di) % 6
        other = cols[j]
        d = Vector((other[0] - pos[0], other[1] - pos[1], 0.0)).normalized()
        ang = math.atan2(d.y, d.x)
        create_box("BracketArm_%d_%d" % (i, di), (pos[0] + d.x * 0.26, pos[1] + d.y * 0.26, COL_TOP + 0.18),
                   (0.52, 0.11, 0.11), (0.0, 0.0, ang), BROWN)
        create_box("BracketStrut_%d_%d" % (i, di), (pos[0] + d.x * 0.18, pos[1] + d.y * 0.18, COL_TOP - 0.55),
                   (0.38, 0.08, 0.08), (0.0, math.radians(-32.0), ang), BROWN)
    rd = Vector((math.cos(radial_ang), math.sin(radial_ang), 0.0))
    create_box("OuterBracket_%d" % i, (pos[0] + rd.x * 0.24, pos[1] + rd.y * 0.24, COL_TOP + 0.18),
               (0.46, 0.13, 0.13), (0.0, 0.0, radial_ang), BROWN)
    create_box("Scroll_%d" % i, (pos[0] + rd.x * 0.38, pos[1] + rd.y * 0.38, COL_TOP - 0.07),
               (0.24, 0.09, 0.09), (0.0, math.radians(-30.0), radial_ang), BROWN)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.045,
                                         location=(pos[0] + rd.x * 0.48, pos[1] + rd.y * 0.48, COL_TOP + 0.13))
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

# ---------------------------------------------------------------- roof surface
RE_CORNER = 2.95
APEX_Z = 6.05
EAVE_Z = 4.50
UPLIFT = 0.32
CORNERS = [Vector((math.cos(math.radians(60.0 * i)) * RE_CORNER,
                   math.sin(math.radians(60.0 * i)) * RE_CORNER, 0.0)) for i in range(6)]

def roof_point(s, t, sec):
    A = CORNERS[sec]
    B = CORNERS[(sec + 1) % 6]
    eave = A.lerp(B, 0.5 + t)
    xy = eave * s
    f = (s ** 0.72) if s > 0.0 else 0.0
    z = APEX_Z - (APEX_Z - EAVE_Z) * f
    z -= 0.04 * (1.0 - (2.0 * t) ** 2) * (s ** 3)
    z += UPLIFT * (abs(2.0 * t) ** 2.2) * (s ** 4.5)
    return Vector((xy.x, xy.y, z))

def roof_normal(s, t, sec):
    if s < 0.08:
        return Vector((0.0, 0.0, 1.0))
    ds = 0.025
    dt = 0.025
    ps = roof_point(min(s + ds, 1.05), t, sec) - roof_point(max(s - ds, 0.04), t, sec)
    pt = roof_point(s, min(t + dt, 0.5), sec) - roof_point(s, max(t - dt, -0.5), sec)
    n = ps.cross(pt)
    if n.z < 0.0:
        n = -n
    return n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))

# top + soffit surfaces
NS, NT = 18, 12
s_vals = [0.04 + (0.96 * k / (NS - 1)) for k in range(NS)]
t_vals = [-0.5 + (1.0 * k / (NT - 1)) for k in range(NT)]
rv, rf, rfm = [], [], []
top_idx = {}
for ri, s in enumerate(s_vals):
    for ci, t in enumerate(t_vals):
        p = roof_point(s, t, 0)  # placeholder overwritten per facet below
        top_idx[(ri, ci)] = len(rv)
        rv.append((0.0, 0.0, 0.0))
# Build facet by facet (reusing index scheme per facet via offsets)
rv = []
rf = []
rfm = []
for sec in range(6):
    base_top = len(rv)
    for s in s_vals:
        for t in t_vals:
            p = roof_point(s, t, sec)
            rv.append((p.x, p.y, p.z))
    base_bot = len(rv)
    for s in s_vals:
        for t in t_vals:
            p = roof_point(s, t, sec) + roof_normal(s, t, sec) * (-0.09)
            rv.append((p.x, p.y, p.z))
    apex_t = len(rv); rv.append((0.0, 0.0, APEX_Z + 0.02))
    apex_b = len(rv); rv.append((0.0, 0.0, APEX_Z - 0.09))
    for ci in range(NT):
        rf.append((apex_t, base_top + ci, base_top + ci + 1)); rfm.append(0)
        rf.append((apex_b, base_bot + ci + 1, base_bot + ci)); rfm.append(1)
    for ri in range(NS - 1):
        for ci in range(NT - 1):
            a = base_top + ri * NT + ci
            rf.append((a, a + NT, a + NT + ci + 1, a + ci + 1)); rfm.append(0)
            ba = base_bot + ri * NT + ci
            rf.append((ba, ba + ci + 1, ba + NT + ci + 1, ba + NT)); rfm.append(1)
    # eave edge stitch
    r_last = (NS - 1) * NT
    for ci in range(NT - 1):
        rf.append((base_top + r_last + ci, base_bot + r_last + ci, base_bot + r_last + ci + 1, base_top + r_last + ci + 1)); rfm.append(1)
    # side edge stitches
    for ri in range(NS - 1):
        rf.append((base_top + ri * NT, base_bot + ri * NT, base_bot + (ri + 1) * NT, base_top + (ri + 1) * NT)); rfm.append(1)
        rf.append((base_top + ri * NT + NT - 1, base_top + (ri + 1) * NT + NT - 1, base_bot + (ri + 1) * NT + NT - 1, base_bot + ri * NT + NT - 1)); rfm.append(1)

create_mesh_object("Roof", rv, rf, smooth=True, mats=[TILE, SOFFIT], face_mats=rfm)

# ---------------------------------------------------------------- tile ribs (12 thin per facet)
ribv, ribf = [], []
rib_r = 0.045
rib_profile = []
for k in range(7):
    ang = math.pi * k / 6.0
    rib_profile.append((rib_r * math.cos(ang), -0.015 + rib_r * math.sin(ang)))
rib_stations = [0.10, 0.22, 0.34, 0.48, 0.62, 0.76, 0.88, 0.97, 1.0]
capv, capf = [], []
for sec in range(6):
    for ri_i in range(12):
        t = -0.44 + 0.88 * ri_i / 11.0
        ring_bases = []
        centers = []
        tangents = []
        for s in rib_stations:
            p = roof_point(s, t, sec)
            nrm = roof_normal(s, t, sec)
            tr = (roof_point(min(s + 0.03, 1.05), t, sec) - roof_point(max(s - 0.03, 0.04), t, sec)).normalized()
            tc = (roof_point(s, min(t + 0.03, 0.5), sec) - roof_point(s, max(t - 0.03, -0.5), sec)).normalized()
            centers.append(p)
            tangents.append(tr)
            base = len(ribv)
            ring_bases.append(base)
            for lat, noff in rib_profile:
                q = p + tc * lat + nrm * noff
                ribv.append((q.x, q.y, q.z))
        np_ = len(rib_profile)
        for si in range(len(rib_stations) - 1):
            a = ring_bases[si]
            b = ring_bases[si + 1]
            for j in range(np_ - 1):
                ribf.append((a + j, a + j + 1, b + j + 1, b + j))
        # end caps (flat fans)
        ci = len(ribv)
        q = centers[0] - tangents[0] * 0.02
        ribv.append((q.x, q.y, q.z))
        for j in range(np_ - 1):
            ribf.append((ci, ring_bases[0] + j + 1, ring_bases[0] + j))
        ci2 = len(ribv)
        q = centers[-1] + tangents[-1] * 0.02
        ribv.append((q.x, q.y, q.z))
        for j in range(np_ - 1):
            ribf.append((ci2, ring_bases[-1] + j, ring_bases[-1] + j + 1))
        # round eave end-cap (瓦当)
        add_cylinder_geo(capv, capf, centers[-1] + tangents[-1] * 0.01, 0.052, 0.045, tangents[-1], segments=12)
create_mesh_object("TileRibs", ribv, ribf, TILE, smooth=True)
create_mesh_object("TileEndCaps", capv, capf, TILE_DARK, smooth=True)

# ---------------------------------------------------------------- hip ridges
def hip_radius(s):
    if s < 0.2:
        return 0.06 + (0.105 - 0.06) * (s / 0.2)
    if s < 1.0:
        return 0.105 + (0.10 - 0.105) * ((s - 0.2) / 0.8)
    return 0.10 + (0.025 - 0.10) * min((s - 1.0) / 0.09, 1.0)

hipv, hipf = [], []
hip_profile = []
for k in range(10):
    ang = 2.0 * math.pi * k / 10.0
    hip_profile.append((math.cos(ang), math.sin(ang)))
hip_s = [0.06, 0.14, 0.26, 0.38, 0.52, 0.66, 0.80, 0.92, 1.0, 1.03, 1.06, 1.09]
for sec in range(6):
    theta = math.radians(60.0 * sec)
    rdir = Vector((math.cos(theta), math.sin(theta), 0.0))
    corner = CORNERS[sec]
    corner_z = roof_point(1.0, 0.5, sec).z
    ring_bases = []
    for s in hip_s:
        if s <= 1.0:
            p = roof_point(s, 0.5, sec)
            ds = 0.03
            z2 = roof_point(min(s + ds, 1.0), 0.5, sec).z
            z1 = roof_point(max(s - ds, 0.04), 0.5, sec).z
            slope = (z2 - z1) / (ds * 2.0 * RE_CORNER) if s < 1.0 else (z2 - z1) / max((min(s + ds, 1.0) - max(s - ds, 0.04)) * RE_CORNER, 1e-4)
            nrm = Vector((-rdir.x * slope, -rdir.y * slope, 1.0)).normalized()
            center = p
        else:
            d = (s - 1.0) * RE_CORNER
            p = Vector((corner.x + rdir.x * d * 0.95, corner.y + rdir.y * d * 0.95,
                        corner_z - 0.55 * d + 3.83 * d * d))
            slope = -0.55 + 2.0 * 3.83 * d
            nrm = Vector((-rdir.x * slope, -rdir.y * slope, 1.0)).normalized()
            center = p
        r = hip_radius(s)
        center = center + nrm * (r * 0.30)
        perp = Vector((-math.sin(theta), math.cos(theta), 0.0))
        base = len(hipv)
        ring_bases.append(base)
        for lat, noff in hip_profile:
            q = center + perp * (lat * r) + nrm * (noff * r)
            hipv.append((q.x, q.y, q.z))
    for si in range(len(hip_s) - 1):
        a = ring_bases[si]
        b = ring_bases[si + 1]
        for j in range(len(hip_profile)):
            j2 = (j + 1) % len(hip_profile)
            hipf.append((a + j, a + j2, b + j2, b + j))
    ci = len(hipv)
    hipv.append((hipv[ring_bases[0]][0], hipv[ring_bases[0]][1], hipv[ring_bases[0]][2]))
    for j in range(len(hip_profile)):
        j2 = (j + 1) % len(hip_profile)
        hipf.append((ci, ring_bases[0] + j2, ring_bases[0] + j))
    ci2 = len(hipv)
    hipv.append((hipv[ring_bases[-1]][0], hipv[ring_bases[-1]][1], hipv[ring_bases[-1]][2]))
    for j in range(len(hip_profile)):
        j2 = (j + 1) % len(hip_profile)
        hipf.append((ci2, ring_bases[-1] + j, ring_bases[-1] + j2))
create_mesh_object("HipRidges", hipv, hipf, TILE_DARK, smooth=True)

# ---------------------------------------------------------------- finial
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.34, depth=0.10, location=(0.0, 0.0, APEX_Z + 0.05))
prim_link(FINIAL)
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
sun.data.energy = 4.2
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

# ---------------------------------------------------------------- camera / render
bpy.ops.object.camera_add(location=(7.4, -13.2, 6.8))
cam = bpy.context.active_object
scene.camera = cam
cam.data.lens = 60.0
cam.data.clip_start = 0.1
cam.data.clip_end = 100.0
look_at(cam, (0.0, 0.0, 3.65))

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