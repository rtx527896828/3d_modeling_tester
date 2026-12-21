Building the hexagonal pavilion procedurally — stone tiers, red columns and fretwork, curved tiled roof with ribs and ridges, and finial — then rendering a 3/4 preview:

```python
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler, Matrix

random.seed(42)

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def make_mat(name, srgb, roughness=0.6, noise_scale=0.0, noise_strength=0.04):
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
            try:
                nz.inputs["Roughness"].default_value = 0.7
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

RED = make_mat("RedLacquer", (0.55, 0.10, 0.06), 0.42)
RED_DARK = make_mat("RedDark", (0.42, 0.07, 0.04), 0.48)
BROWN = make_mat("CarvedBrownGold", (0.35, 0.22, 0.10), 0.55)
STONE = make_mat("StoneGranite", (0.62, 0.60, 0.57), 0.88, noise_scale=28.0, noise_strength=0.03)
STONE_LIGHT = make_mat("StoneLight", (0.68, 0.66, 0.62), 0.85, noise_scale=22.0, noise_strength=0.025)
STONE_DARK = make_mat("StoneDark", (0.45, 0.44, 0.42), 0.9)
TILE = make_mat("RoofTile", (0.42, 0.45, 0.48), 0.62, noise_scale=18.0, noise_strength=0.035)
TILE_DARK = make_mat("RoofTileDark", (0.34, 0.37, 0.40), 0.65)
FINIAL = make_mat("FinialStone", (0.50, 0.50, 0.50), 0.8, noise_scale=24.0, noise_strength=0.03)
GROUND = make_mat("GroundGrey", (0.50, 0.50, 0.50), 0.95)

# ---------------------------------------------------------------- helpers
def create_mesh_object(name, verts, faces, mat=None, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    if mat:
        mesh.materials.append(mat)
    return obj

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

def prim_link(mat, smooth=False):
    obj = bpy.context.active_object
    if obj is not None and hasattr(obj.data, "materials"):
        obj.data.materials.append(mat)
        if smooth and hasattr(obj.data, "polygons"):
            for p in obj.data.polygons:
                p.use_smooth = True
    return obj

def bevel(obj, width=0.05, segments=2):
    try:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = width
        mod.segments = segments
    except Exception:
        pass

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
    b_center = len(verts)
    verts.append((bc.x, bc.y, bc.z))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((b_center, base + j, base + i))
    t_center = len(verts)
    verts.append((tc.x, tc.y, tc.z))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((t_center, top_base + i, top_base + j))

def make_cylinder_obj(name, center, radius, height, axis, mat, top_radius=None, segments=12):
    verts, faces = [], []
    add_cylinder_geo(verts, faces, center, radius, height, axis, top_radius, segments)
    return create_mesh_object(name, verts, faces, mat, smooth=True)

def add_ring_series(verts, faces, stations, profile):
    # stations: (center, perp, normal); profile: list of (perp_off, height_off)
    ring_bases = []
    for center, perp, normal in stations:
        base = len(verts)
        ring_bases.append(base)
        for off, h in profile:
            p = Vector(center) + Vector(perp) * off + Vector(normal) * h
            verts.append((p.x, p.y, p.z))
    n = len(profile)
    for si in range(len(stations) - 1):
        a = ring_bases[si]
        b = ring_bases[si + 1]
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((a + j, b + j, b + j2, a + j2))
    # caps
    first = stations[0]
    ci = len(verts)
    verts.append(tuple(first[0] - Vector(first[2]) * 0.03))
    for j in range(n):
        j2 = (j + 1) % n
        faces.append((ci, ring_bases[0] + j2, ring_bases[0] + j))
    last = stations[-1]
    ci2 = len(verts)
    verts.append(tuple(last[0] + Vector(last[2]) * 0.02))
    lb = ring_bases[-1]
    for j in range(n):
        j2 = (j + 1) % n
        faces.append((ci2, lb + j, lb + j2))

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

# ---------------------------------------------------------------- ground / world
bpy.ops.mesh.primitive_plane_add(size=34.0, location=(0.0, 0.0, 0.0))
prim_link(GROUND)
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

# ---------------------------------------------------------------- platform
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=2.48, depth=0.18, location=(0.0, 0.0, 0.09))
bevel(prim_link(STONE), 0.05, 2)
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=2.20, depth=0.16, location=(0.0, 0.0, 0.26))
bevel(prim_link(STONE), 0.045, 2)
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=2.10, depth=0.03, location=(0.0, 0.0, 0.345))
prim_link(STONE_LIGHT)

# stone segmentation grooves on risers
gv, gf = [], []
for tier_radius, tier_z, tier_h in [(2.48, 0.09, 0.12), (2.20, 0.26, 0.10)]:
    for i in range(6):
        a1 = math.radians(60.0 * i)
        a2 = math.radians(60.0 * (i + 1))
        p1 = Vector((math.cos(a1) * tier_radius, math.sin(a1) * tier_radius, tier_z))
        p2 = Vector((math.cos(a2) * tier_radius, math.sin(a2) * tier_radius, tier_z))
        edge_ang = math.atan2(p2.y - p1.y, p2.x - p1.x)
        n_ang = math.radians(60.0 * i + 30.0)
        nvec = Vector((math.cos(n_ang), math.sin(n_ang), 0.0))
        for tt in (0.25, 0.5, 0.75):
            pos = p1.lerp(p2, tt) + nvec * 0.006
            add_box_geo(gv, gf, (pos.x, pos.y, tier_z), (0.02, 0.022, tier_h), (0.0, 0.0, edge_ang))
create_mesh_object("StoneGrooves", gv, gf, STONE_DARK)
# floor radial grooves
fv, ff = [], []
for i in range(6):
    a = math.radians(60.0 * i)
    add_box_geo(fv, ff, (math.cos(a) * 1.02, math.sin(a) * 1.02, 0.362), (1.98, 0.018, 0.008), (0.0, 0.0, a))
create_mesh_object("FloorGrooves", fv, ff, STONE_DARK)

# ---------------------------------------------------------------- columns
RC = 1.55
cols = []
for i in range(6):
    a = math.radians(60.0 * i)
    pos = (math.cos(a) * RC, math.sin(a) * RC)
    cols.append(pos)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.17, depth=0.10, location=(pos[0], pos[1], 0.40))
    prim_link(STONE_LIGHT)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.10, depth=2.95, location=(pos[0], pos[1], 1.85))
    col = prim_link(RED, smooth=True)
    try:
        for v in col.data.vertices:
            if v.co.z > 0.0:
                v.co.x *= 0.86
                v.co.y *= 0.86
        col.data.update()
    except Exception:
        pass
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.135, depth=0.09, location=(pos[0], pos[1], 3.36))
    prim_link(RED)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.125, depth=0.07, location=(pos[0], pos[1], 0.43))
    prim_link(RED)

edges = []
for i in range(6):
    a = cols[i]
    b = cols[(i + 1) % 6]
    edges.append((Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))))

# ---------------------------------------------------------------- beams
for i, (a, b) in enumerate(edges):
    d = b - a
    length = d.length
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2.0
    create_box("Beam_%d" % i, (mid.x, mid.y, 3.47), (length + 0.16, 0.14, 0.14), (0.0, 0.0, ang), RED)
    create_box("EaveBeam_%d" % i, (mid.x, mid.y, 3.68), (length + 0.62, 0.13, 0.13), (0.0, 0.0, ang), RED_DARK)
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=2.42, depth=0.05, location=(0.0, 0.0, 3.82))
prim_link(RED_DARK)

# ---------------------------------------------------------------- brackets / capitals
for i, pos in enumerate(cols):
    radial_ang = math.atan2(pos[1], pos[0])
    create_box("Capital_%d" % i, (pos[0], pos[1], 3.48), (0.27, 0.27, 0.10), (0.0, 0.0, radial_ang), RED)
    # arms along the two neighbouring edges
    for di in (-1, 1):
        j = (i + di) % 6
        other = cols[j]
        d = Vector((other[0] - pos[0], other[1] - pos[1], 0.0)).normalized()
        ang = math.atan2(d.y, d.x)
        cx, cy = pos[0] + d.x * 0.26, pos[1] + d.y * 0.26
        create_box("BracketArm_%d_%d" % (i, di), (cx, cy, 3.56), (0.52, 0.11, 0.11), (0.0, 0.0, ang), BROWN)
        create_box("BracketStrut_%d_%d" % (i, di), (pos[0] + d.x * 0.18, pos[1] + d.y * 0.18, 3.32),
                   (0.38, 0.08, 0.08), (0.0, math.radians(-32.0), ang), BROWN)
    # outer carved bracket with scroll head
    rd = Vector((math.cos(radial_ang), math.sin(radial_ang), 0.0))
    create_box("OuterBracket_%d" % i, (pos[0] + rd.x * 0.24, pos[1] + rd.y * 0.24, 3.56),
               (0.46, 0.13, 0.13), (0.0, 0.0, radial_ang), BROWN)
    create_box("Scroll_%d" % i, (pos[0] + rd.x * 0.38, pos[1] + rd.y * 0.38, 3.43),
               (0.24, 0.09, 0.09), (0.0, math.radians(-30.0), radial_ang), BROWN)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.065,
                                         location=(pos[0] + rd.x * 0.50, pos[1] + rd.y * 0.50, 3.53))
    prim_link(BROWN, smooth=True)

# ---------------------------------------------------------------- upper frieze panels
for i, (a, b) in enumerate(edges):
    d = b - a
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2.0
    lv, lf = build_lattice_local(d.length - 0.20, 0.36, 4, 1)
    place_lattice("Frieze_%d" % i, lv, lf, mid, ang, 3.13, RED)

# ---------------------------------------------------------------- lower railings (front bay open)
FRONT_EDGE = 4
for i, (a, b) in enumerate(edges):
    if i == FRONT_EDGE:
        continue
    d = b - a
    ang = math.atan2(d.y, d.x)
    mid = (a + b) / 2.0
    create_box("Handrail_%d" % i, (mid.x, mid.y, 1.06), (d.length + 0.10, 0.15, 0.08), (0.0, 0.0, ang), RED)
    create_box("BottomRail_%d" % i, (mid.x, mid.y, 0.48), (d.length - 0.05, 0.09, 0.09), (0.0, 0.0, ang), RED)
    for tt in (0.06, 0.94, 0.5):
        p = a.lerp(b, tt)
        create_box("Post_%d_%d" % (i, int(tt * 100)), (p.x, p.y, 0.78), (0.08, 0.08, 0.62), (0.0, 0.0, ang), RED)
    lv, lf = build_lattice_local(d.length - 0.24, 0.52, 3, 2)
    place_lattice("Railing_%d" % i, lv, lf, mid, ang, 0.78, RED)

# ---------------------------------------------------------------- roof surface
RE_CORNER = 2.95
APOTHEM = RE_CORNER * math.cos(math.pi / 6.0)
APEX_Z = 5.52
EAVE_Z = 3.98

def roof_z(s, phi):
    base = APEX_Z - (APEX_Z - EAVE_Z) * (max(s, 0.0) ** 0.85)
    lift = 0.38 * (abs(phi) / (math.pi / 6.0)) ** 2 * (s ** 5.0) + 0.06 * (s ** 6.0)
    return base + lift

def r_eave(phi):
    return APOTHEM / math.cos(phi)

def ridge_z(s):
    if s <= 1.0:
        return roof_z(s, math.pi / 6.0)
    return roof_z(1.0, math.pi / 6.0) + (s - 1.0) * 2.0

def surface_normal(theta, slope):
    return Vector((-math.cos(theta) * slope, -math.sin(theta) * slope, 1.0)).normalized()

rv, rf = [], []
radial_s = [0.08, 0.18, 0.32, 0.48, 0.64, 0.78, 0.88, 0.96, 1.0]
phi_vals = [-math.pi / 6.0 + (math.pi / 3.0) * k / 8.0 for k in range(9)]
for sec in range(6):
    theta0 = math.radians(60.0 * sec + 30.0)
    top_base = len(rv)
    for s in radial_s:
        for phi in phi_vals:
            th = theta0 + phi
            r = s * r_eave(phi)
            rv.append((math.cos(th) * r, math.sin(th) * r, roof_z(s, phi)))
    bot_base = len(rv)
    for s in radial_s:
        for phi in phi_vals:
            th = theta0 + phi
            r = s * r_eave(phi)
            rv.append((math.cos(th) * r, math.sin(th) * r, roof_z(s, phi) - 0.13))
    nc = len(phi_vals)
    for ri in range(len(radial_s) - 1):
        for ci in range(nc - 1):
            a = top_base + ri * nc + ci
            rf.append((a, a + nc, a + nc + ci + 1, a + ci + 1))
            ba = bot_base + ri * nc + ci
            rf.append((ba, ba + ci + 1, ba + nc + ci + 1, ba + nc))
    r_last = (len(radial_s) - 1) * nc
    for ci in range(nc - 1):
        rf.append((top_base + r_last + ci, bot_base + r_last + ci, bot_base + r_last + ci + 1, top_base + r_last + ci + 1))
    for ci in range(nc - 1):
        rf.append((top_base + ci, top_base + ci + 1, bot_base + ci + 1, bot_base + ci))
create_mesh_object("Roof", rv, rf, TILE, smooth=True)

# hip ridges
ridge_profile = [(-0.16, -0.02), (-0.13, 0.07), (-0.07, 0.13), (0.0, 0.15), (0.07, 0.13), (0.13, 0.07), (0.16, -0.02), (0.0, -0.04)]
hiv, hif = [], []
for sec in range(6):
    theta = math.radians(60.0 * sec)
    stations = []
    for s in [0.08, 0.25, 0.45, 0.65, 0.82, 0.93, 1.0, 1.07]:
        ss = min(max(s - 0.03, 0.02), 1.05)
        ss2 = min(s + 0.03, 1.07)
        slope = (ridge_z(ss2) - ridge_z(ss)) / ((ss2 - ss) * RE_CORNER)
        center = Vector((math.cos(theta) * s * RE_CORNER, math.sin(theta) * s * RE_CORNER, ridge_z(s)))
        perp = Vector((-math.sin(theta), math.cos(theta), 0.0))
        stations.append((center, perp, surface_normal(theta, slope)))
    add_ring_series(hiv, hif, stations, ridge_profile)
create_mesh_object("HipRidges", hiv, hif, TILE_DARK, smooth=True)

# tile ribs
rib_profile = [(-0.055, -0.01), (-0.04, 0.04), (0.0, 0.055), (0.04, 0.04), (0.055, -0.01), (0.0, -0.02)]
ribv, ribf = [], []
for sec in range(6):
    theta0 = math.radians(60.0 * sec + 30.0)
    for phi in [-0.30, -0.18, -0.06, 0.06, 0.18, 0.30]:
        theta = theta0 + phi
        stations = []
        for s in [0.12, 0.30, 0.48, 0.66, 0.82, 0.93, 1.0]:
            ss = min(max(s - 0.04, 0.05), 1.0)
            ss2 = min(s + 0.04, 1.0)
            slope = (roof_z(ss2, phi) - roof_z(ss, phi)) / ((ss2 - ss) * r_eave(phi))
            nrm = surface_normal(theta, slope)
            center = Vector((math.cos(theta) * s * r_eave(phi), math.sin(theta) * s * r_eave(phi), roof_z(s, phi))) + nrm * 0.005
            stations.append((center, Vector((-math.sin(theta), math.cos(theta), 0.0)), nrm))
        add_ring_series(ribv, ribf, stations, rib_profile)
create_mesh_object("TileRibs", ribv, ribf, TILE, smooth=True)

# eave drip caps + rafter ends
dv, df = [], []
for sec in range(6):
    theta0 = math.radians(60.0 * sec + 30.0)
    for k in range(7):
        phi = -math.pi / 6.0 + (math.pi / 3.0) * (k + 0.5) / 7.0
        theta = theta0 + phi
        slope = (roof_z(1.0, phi) - roof_z(0.96, phi)) / (0.04 * r_eave(phi))
        nrm = surface_normal(theta, slope)
        add_cylinder_geo(dv, df, (math.cos(theta) * r_eave(phi), math.sin(theta) * r_eave(phi), roof_z(1.0, phi) - 0.02),
                         0.05, 0.07, nrm, segments=10)
        add_cylinder_geo(dv, df, (math.cos(theta) * r_eave(phi) * 0.99, math.sin(theta) * r_eave(phi) * 0.99, roof_z(1.0, phi) - 0.16),
                         0.042, 0.22, (math.cos(theta), math.sin(theta), 0.0), segments=10)
create_mesh_object("EaveDetails", dv, df, TILE_DARK, smooth=True)

# ---------------------------------------------------------------- finial
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.34, depth=0.12, location=(0.0, 0.0, 5.58))
prim_link(FINIAL)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.26, depth=0.12, location=(0.0, 0.0, 5.70))
prim_link(FINIAL)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.18, depth=0.11, location=(0.0, 0.0, 5.81))
prim_link(FINIAL)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.09, location=(0.0, 0.0, 5.92))
prim_link(FINIAL, smooth=True)
make_cylinder_obj("FinialSpire", (0.0, 0.0, 6.16), 0.10, 0.48, (0.0, 0.0, 1.0), FINIAL, top_radius=0.008, segments=20)

# ---------------------------------------------------------------- lights
def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.light_add(type="SUN", location=(-4.0, -5.0, 9.0))
sun = bpy.context.active_object
sun.data.energy = 4.2
try:
    sun.data.angle = 0.5
except Exception:
    pass
look_at(sun, (0.0, 0.0, 2.0))

bpy.ops.object.light_add(type="AREA", location=(6.0, -3.0, 4.5))
fill = bpy.context.active_object
fill.data.energy = 180.0
try:
    fill.data.shape = "DISK"
    fill.data.size = 4.0
except Exception:
    pass
look_at(fill, (0.0, 0.0, 2.0))

# ---------------------------------------------------------------- camera / render
bpy.ops.object.camera_add(location=(5.4, -9.6, 4.9))
cam = bpy.context.active_object
scene.camera = cam
cam.data.lens = 55.0
cam.data.clip_start = 0.1
cam.data.clip_end = 100.0
look_at(cam, (0.0, 0.0, 2.6))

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