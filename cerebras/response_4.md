```python
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, Quaternion

random.seed(42)

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def C_hex(s):
    s = s.lstrip('#')
    return tuple(srgb_to_linear(int(s[i:i+2], 16) / 255.0) for i in (0, 2, 4))

# ---------- clean scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- render setup ----------
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

# color management (guarded)
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

# ---------- world (plain medium grey studio backdrop) ----------
world = bpy.data.worlds.new('StudioGrey')
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wn = world.node_tree.nodes
wl = world.node_tree.links
bg = wn.get('Background')
if bg is None:
    bg = wn.new('ShaderNodeBackground')
bg_col = C_hex('7F7F7F')
bg.inputs['Color'].default_value = (bg_col[0], bg_col[1], bg_col[2], 1.0)
bg.inputs['Strength'].default_value = 1.0

# ---------- materials (sRGB reference values converted to linear) ----------
granite      = C_hex('B5B0A8')
granite_dark = tuple(c * 0.72 for c in granite)

def make_mat(name, base, rough, metallic=0.0, bump=0.0, noise_scale=8.0, ior=1.45):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (base[0], base[1], base[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metallic
    try:
        bsdf.inputs['IOR'].default_value = ior
    except Exception:
        pass
    if bump > 0.0:
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = noise_scale
        tex.inputs['Detail'].default_value = 5.0
        tex.inputs['Roughness'].default_value = 0.65
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = bump
        bmp.inputs['Distance'].default_value = 0.05
        nt.links.new(tex.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return m

mat_red     = make_mat('RedLacquer',  C_hex('A53125'), 0.45, bump=0.05, noise_scale=22.0)
mat_reddark = make_mat('DarkRedWood', tuple(c*0.55 for c in C_hex('A53125')), 0.5, bump=0.04, noise_scale=16.0)
mat_carved  = make_mat('CarvedWood',  C_hex('8A6534'), 0.55, bump=0.10, noise_scale=28.0)
mat_stone   = make_mat('Granite',     granite,              0.85, bump=0.15, noise_scale=9.0)
mat_stone2  = make_mat('GraniteDark', granite_dark,         0.88)
mat_pan     = make_mat('PanTile',     C_hex('5A6168'),      0.62, bump=0.08, noise_scale=26.0)
mat_tile    = make_mat('RoofTile',    C_hex('7E8890'),      0.58, bump=0.09, noise_scale=30.0)
mat_hip     = make_mat('HipRidge',    C_hex('6E777F'),      0.60, bump=0.08, noise_scale=30.0)
mat_cap     = make_mat('DripCap',     C_hex('6B747D'),      0.62, bump=0.11, noise_scale=35.0)
mat_finial  = make_mat('FinialStone', C_hex('9A9A9A'),      0.72, bump=0.10, noise_scale=14.0)
mat_ground  = make_mat('Backdrop',    C_hex('767676'),      0.95)

# ---------- bmesh accumulators ----------
bm_red, bm_reddark, bm_carved = bmesh.new(), bmesh.new(), bmesh.new()
bm_stone, bm_stone2           = bmesh.new(), bmesh.new()
bm_hip                        = bmesh.new()
bm_rafter                     = bm_reddark

def set_geom_mat(res, idx):
    for g in res.get('geom', []):
        if isinstance(g, bmesh.types.BMFace):
            g.material_index = idx

def box_matrix(loc, dims, rot_z=0.0, rot_euler=None):
    M = Matrix.Translation(Vector(loc))
    if rot_euler is not None:
        M = M @ Euler(rot_euler).to_matrix().to_4x4()
    elif abs(rot_z) > 1e-9:
        M = M @ Matrix.Rotation(rot_z, 4, 'Z')
    M = M @ Matrix.Diagonal(Vector((dims[0], dims[1], dims[2], 1.0)))
    return M

def add_box(bm, dims, loc, rot_z=0.0, rot_euler=None, mat_index=0):
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=box_matrix(loc, dims, rot_z, rot_euler), calc_uvs=False)
    set_geom_mat(res, mat_index)

def add_cone(bm, r1, r2, depth, loc, segments=12, rot_euler=None, mat_index=0):
    M = Matrix.Translation(Vector(loc))
    if rot_euler is not None:
        M = M @ Euler(rot_euler).to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, radius1=r1, radius2=r2,
                                depth=depth, segments=segments, matrix=M, calc_uvs=False)
    set_geom_mat(res, mat_index)

def add_sphere(bm, radius, loc, segments=10, mat_index=0):
    res = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(4, segments//2),
                                    radius=radius, matrix=Matrix.Translation(Vector(loc)), calc_uvs=False)
    set_geom_mat(res, mat_index)

# ---------- hexagon layout ----------
R_COL      = 2.55
FLOOR_Z    = 0.50
COL_TOP    = 4.55
vert_ang   = [math.radians(60*k) for k in range(6)]
facet_phi  = [math.radians(30 + 60*k) for k in range(6)]
FRONT_FACET = 1                 # facet normal +90 deg == facing camera (+Y)
APOTHEM_COL = R_COL * math.cos(math.radians(30))

def facet_frame(phi):
    c, s = math.cos(phi), math.sin(phi)
    return Vector((c, s, 0.0)), Vector((-s, c, 0.0))

# ========== 1. STONE PLATFORM — two LOW tiers, chamfered, NO stairs ==========
tier1_top, tier2_top = 0.24, FLOOR_Z
add_cone(bm_stone, 3.46, 3.46, tier1_top, (0, 0, tier1_top/2), segments=6)
add_cone(bm_stone, 3.04, 3.04, tier2_top-tier1_top, (0, 0, (tier1_top+tier2_top)/2), segments=6)
# chamfered upper lip / beveled rims
add_cone(bm_stone, 3.50, 3.42, 0.065, (0, 0, tier1_top-0.030), segments=6)
add_cone(bm_stone, 3.10, 2.98, 0.075, (0, 0, tier2_top-0.032), segments=6)
# subtle vertical joints on the risers (each facet)
for phi in facet_phi:
    radial, tangent = facet_frame(phi)
    for seg_off in (-1.05, 0.0, 1.05):
        off = radial * 2.995 + tangent * seg_off
        add_box(bm_stone2, (0.045, 0.05, 0.20), (off.x, off.y, 0.115), rot_z=phi + math.pi/2)
    for seg_off in (-0.95, 0.95):
        off = radial * 2.625 + tangent * seg_off
        add_box(bm_stone2, (0.04, 0.05, 0.20), (off.x, off.y, tier1_top + 0.13), rot_z=phi + math.pi/2)

# ========== 2. COLUMNS (tall, slender) + STONE PLINTHS ==========
for a in vert_ang:
    x, y = R_COL*math.cos(a), R_COL*math.sin(a)
    add_cone(bm_stone, 0.40, 0.44, 0.085, (x, y, FLOOR_Z+0.042), segments=18)
    add_cone(bm_stone, 0.32, 0.35, 0.085, (x, y, FLOOR_Z+0.125), segments=18)
    add_cone(bm_red, 0.225, 0.265, COL_TOP - (FLOOR_Z+0.14),
             (x, y, (FLOOR_Z+0.14 + COL_TOP)/2), segments=20)
    add_cone(bm_red, 0.295, 0.27, 0.085, (x, y, COL_TOP+0.042), segments=16)

# ========== 3. ARCHITRAVE + CONNECTED FRETWORK FRIEZES + SPANDRELS ==========
CHORD = 2.0 * R_COL * math.sin(math.radians(30))   # 2.55
BEAM_Z0, BEAM_Z1 = 4.55, 4.97
for phi in facet_phi:
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = APOTHEM_COL
    rot = phi + math.pi/2                                     # box X -> facet tangent
    add_box(bm_red, (CHORD + 0.34, 0.38, BEAM_Z1-BEAM_Z0),
            (c*ap, s*ap, (BEAM_Z0+BEAM_Z1)/2), rot_z=rot)
    add_box(bm_reddark, (CHORD + 0.22, 0.30, 0.08),
            (c*ap, s*ap, BEAM_Z1 + 0.04), rot_z=rot)

def build_fretwork(bm, width, height, center, phi, bar=0.05, depth=0.055, mat_index=0,
                   join_left=None, join_right=None):
    """Connected rectilinear meander (回纹-style) lattice, flat in the facet plane.
    All bars overlap each other / the frame -> guaranteed connected."""
    radial, tangent = facet_frame(phi)
    cx, cy, cz = center
    rot = phi + math.pi/2
    def place(lx, lz, dx, dz):
        p = Vector((cx, cy, cz)) + tangent*lx + Vector((0.0, 0.0, lz))
        add_box(bm, (dx, depth, dz), (p.x, p.y, p.z), rot_z=rot, mat_index=mat_index)
    hw, hh = width/2.0, height/2.0
    # outer frame (side posts overlap rails at corners -> connected)
    place(0,  hh - bar/2, width, bar)
    place(0, -hh + bar/2, width, bar)
    place( hw - bar/2, 0, bar, height)
    place(-hw + bar/2, 0, bar, height)
    # mid rail (touches both side posts)
    place(0, 0, width - 2*bar + bar, bar*0.9)
    # meander: alternating vertical bars, joined to rails, linked by horizontals
    inner_w = width - 2*bar
    n = max(3, int(inner_w / 0.30))
    step = inner_w / n
    xs = [-inner_w/2 + step*(i + 0.5) for i in range(n)]
    v_h = hh - 0.6*bar
    for i, x in enumerate(xs):
        if i % 2 == 0:
            place(x,  v_h/2, bar*0.85, v_h)      # mid rail -> top rail (overlaps both)
        else:
            place(x, -v_h/2, bar*0.85, v_h)      # mid rail -> bottom rail (overlaps both)
    top_xs = xs[0::2]
    bot_xs = xs[1::2]
    for band_xs, zc in ((top_xs, hh - bar*1.05), (bot_xs, -hh + bar*1.05)):
        for i in range(len(band_xs) - 1):
            x0, x1 = band_xs[i], band_xs[i+1]
            place((x0+x1)/2, zc, abs(x1-x0) + bar, bar*0.8)   # overlaps both bars

FRIEZE_W, FRIEZE_H = 1.9, 0.60
FRIEZE_CZ = BEAM_Z0 - FRIEZE_H/2                 # top edge touches beam bottom -> connected
for k, phi in enumerate(facet_phi):
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = APOTHEM_COL - 0.02
    rot = phi + math.pi/2
    if k != FRONT_FACET:
        build_fretwork(bm_red, FRIEZE_W, FRIEZE_H,
                       (c*ap, s*ap, FRIEZE_CZ), phi, bar=0.045, depth=0.055)
    # carved que-ti spandrels: sloped strut boxes under both beam ends (facet plane)
    for side in (-1, 1):
        sx = side * (FRIEZE_W/2 + 0.14)
        base = Vector((c*ap, s*ap, 0.0)) + tangent*sx
        # sloped strut (rotation about facet-radial axis keeps it in the facet plane)
        ang = side * math.radians(32.0)
        M = Matrix.Translation(Vector((base.x, base.y, FRIEZE_CZ + 0.10))) \
            @ Matrix.Rotation(phi, 4, 'Z') \
            @ Matrix.Rotation(ang, 4, 'Y')
        res = bmesh.ops.create_cube(bm_carved, size=1.0,
                                    matrix=M @ Matrix.Diagonal(Vector((0.55, 0.075, 0.10, 1.0))),
                                    calc_uvs=False)
        set_geom_mat(res, 0)
        # small stepped corbel stack + knob at the outer lower end
        for j in range(3):
            off = tangent * (side * 0.30 * j)
            add_box(bm_carved, (0.16 - 0.035*j, 0.075, 0.085),
                    (base.x + off.x, base.y + off.y, FRIEZE_CZ + 0.28 - 0.075*j),
                    rot_z=rot)
        knob = base + tangent * (side * 0.16)
        add_sphere(bm_carved, 0.062, (knob.x, knob.y, FRIEZE_CZ + 0.30), segments=8)

# ========== 4. BRACKET SETS (dougong) ON COLUMN TOPS ==========
for a in vert_ang:
    x, y = R_COL*math.cos(a), R_COL*math.sin(a)
    add_box(bm_carved, (0.70, 0.70, 0.12), (x, y, 5.02), rot_z=a)
    for j in range(4):
        d = math.radians(90*j) + a
        off = Vector((math.cos(d), math.sin(d), 0)) * 0.34
        add_box(bm_carved, (0.19, 0.19, 0.12), (x+off.x, y+off.y, 5.17), rot_z=a)
    add_box(bm_red, (0.52, 0.52, 0.10), (x, y, 5.27), rot_z=a)
    for j in range(4):
        d = math.radians(90*j) + a + math.radians(45)
        off = Vector((math.cos(d), math.sin(d), 0)) * 0.235
        add_box(bm_carved, (0.14, 0.14, 0.10), (x+off.x, y+off.y, 5.36), rot_z=a)
    add_box(bm_red, (0.44, 0.44, 0.07), (x, y, 5.44), rot_z=a)

# carved dragon-scroll spandrels hanging at the six hip corners (under eave)
for a in vert_ang:
    x, y = R_COL*math.cos(a), R_COL*math.sin(a)
    dirv = Vector((math.cos(a), math.sin(a), 0))
    rot = a
    scroll = [(0.34, 0.20, 0.16, 0.00),
              (0.26, 0.17, 0.13, 0.35),
              (0.18, 0.14, 0.10, 0.72)]
    for (sx, sy, h, drop) in scroll:
        p = Vector((x, y, 5.32)) + dirv*(0.42 + abs(drop)*0.30) + Vector((0.0, 0.0, -drop*0.28))
        add_box(bm_carved, (sy, sx, h), (p.x, p.y, p.z), rot_euler=(0.0, drop*0.9, rot))
    head = Vector((x, y, 5.32)) + dirv*0.66 + Vector((0.0, 0.0, -0.36))
    add_sphere(bm_carved, 0.115, (head.x, head.y, head.z), segments=10)
    add_cone(bm_carved, 0.085, 0.02, 0.24,
             (head.x + dirv.x*0.13, head.y + dirv.y*0.13, head.z + 0.02),
             segments=8, rot_euler=(math.radians(90), 0, -a + math.radians(90)))

# ========== 5. RAILINGS — front bay OPEN; panels connected ==========
RAIL_W = CHORD - 0.24
POST_X = RAIL_W/2 - 0.08
for k, phi in enumerate(facet_phi):
    if k == FRONT_FACET:
        continue                     # entrance bay: completely open
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = APOTHEM_COL + 0.03
    rot = phi + math.pi/2
    cx, cy = c*ap, s*ap
    # top handrail + bottom rail (overlap the end posts)
    add_box(bm_red, (RAIL_W, 0.17, 0.105), (cx, cy, 2.03), rot_z=rot)
    add_box(bm_red, (RAIL_W*0.96, 0.13, 0.085), (cx, cy, 1.24), rot_z=rot)
    # end posts (overlap handrail + bottom rail)
    for side in (-1, 1):
        px = side * POST_X
        p = Vector((cx, cy, 0)) + tangent*px
        add_box(bm_red, (0.155, 0.155, 1.00), (p.x, p.y, 1.575), rot_z=rot)
    # lattice panel sized so its frame bars sit exactly on the end posts + rails
    panel_w = RAIL_W - 0.06
    panel_h = 0.72
    build_fretwork(bm_red, panel_w, panel_h,
                   (cx, cy, 1.615), phi, bar=0.042, depth=0.05)

# ========== 6. ROOF — taller, concave, upturned eave, thick hip rolls ==========
APEX_Z       = 8.15
R_TOP        = 0.35
HIP_R_EAVE   = 4.35
HIP_Z_EAVE   = 5.95
NU, NA       = 28, 16

def hip_point(ang, u):
    r = R_TOP + (HIP_R_EAVE - R_TOP) * (u ** 0.90)
    z = APEX_Z - (APEX_Z - HIP_Z_EAVE) * (u ** 0.58)   # steep at apex, flattening to eave
    return Vector((r*math.cos(ang), r*math.sin(ang), z))

def facet_point(k, a, u):
    aA, aB = vert_ang[k], vert_ang[(k+1) % 6]
    pA, pB = hip_point(aA, u), hip_point(aB, u)
    p = pA.lerp(pB, (a + 1.0) * 0.5)
    phiC = (aA + aB) * 0.5
    dip   = 0.55 * (u ** 2.0) * (1.0 - a*a)   # concave sag -> eave sweeps up at hips
    bulge = 0.28 * (u ** 2.0) * (1.0 - a*a)   # outward bow of the facet
    p.z -= dip
    p.x += math.cos(phiC) * bulge
    p.y += math.sin(phiC) * bulge
    return p

# pan-tile underlayer (darker)
bm_pan = bmesh.new()
us = [i/NU for i in range(NU+1)]
as_ = [-1.0 + 2.0*i/NA for i in range(NA+1)]
for k in range(6):
    grid = []
    for j in range(NU+1):
        row = []
        for i in range(NA+1):
            p = facet_point(k, as_[i], us[j])
            row.append(bm_pan.verts.new(p))
        grid.append(row)
    for j in range(NU):
        for i in range(NA):
            f = bm_pan.faces.new((grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]))
            f.material_index = 0
bmesh.ops.recalc_face_normals(bm_pan, faces=bm_pan.faces)

# barrel tiles (筒瓦) — half-pipes down each slope + round end-caps
bm_tiles = bmesh.new()
M_SAMP, ARC = 18, 7
RT = 0.16
TILE_A = [ -0.80 + 1.60*i/10 for i in range(11) ]   # 11 rows per facet
for k in range(6):
    for ta in TILE_A:
        rings = []
        for j in range(M_SAMP):
            u = 0.08 + (1.045 - 0.08) * j / (M_SAMP - 1)
            P = facet_point(k, ta, u)
            u2 = min(u + 0.02, 1.045); u1 = max(u - 0.02, 0.08)
            T = facet_point(k, ta, u2) - facet_point(k, ta, u1)
            if T.length < 1e-6:
                T = Vector((0, 0, 1))
            T.normalize()
            S = T.cross(Vector((0, 0, 1)))
            if S.length < 1e-6:
                S = Vector((1, 0, 0))
            S.normalize()
            N = S.cross(T).normalized()
            if N.z < 0.0:
                N = -N
            center = P + N * 0.012
            ring = []
            for i in range(ARC + 1):
                th = math.pi * i / ARC
                off = S*math.cos(th)*RT + N*math.sin(th)*RT
                ring.append(bm_tiles.verts.new(center + off))
            rings.append((ring, center, T))
        for j in range(M_SAMP - 1):
            r0, r1 = rings[j][0], rings[j+1][0]
            for i in range(ARC):
                f = bm_tiles.faces.new((r0[i], r0[i+1], r1[i+1], r1[i]))
                f.material_index = 0
        # round drip end-cap at the eave
        ring_end, center_end, T_end = rings[-1]
        cap_center = center_end + T_end * 0.015
        cap_v = bm_tiles.verts.new(cap_center)
        cap_r = RT * 1.18
        radial = T_end.cross(Vector((0, 0, 1)))
        if radial.length < 1e-6:
            radial = Vector((1, 0, 0))
        radial.normalize()
        Nrm = radial.cross(T_end).normalized()
        rim = []
        for i in range(ARC + 1):
            th = math.pi * i / ARC
            off = radial*math.cos(th)*cap_r + Nrm*math.sin(th)*cap_r
            rim.append(bm_tiles.verts.new(cap_center + off))
        bv0 = bm_tiles.verts.new(cap_center + radial*cap_r)
        bv1 = bm_tiles.verts.new(cap_center - radial*cap_r)
        for i in range(ARC):
            f = bm_tiles.faces.new((cap_v, rim[i+1], rim[i]))
            f.material_index = 1
        f = bm_tiles.faces.new((cap_v, bv0, rim[ARC]))
        f.material_index = 1
        f = bm_tiles.faces.new((cap_v, rim[0], bv1))
        f.material_index = 1
        f = bm_tiles.faces.new((bv0, bv1, cap_v))
        f.material_index = 1
bmesh.ops.recalc_face_normals(bm_tiles, faces=bm_tiles.faces)

# thick hip ridge rolls with pronounced upturned horns (翘角)
def hip_curve(ang):
    pts = [hip_point(ang, u) for u in [i/15.0 for i in range(16)]]
    c, s = math.cos(ang), math.sin(ang)
    pts.append(Vector((4.52*c, 4.52*s, 6.30)))
    pts.append(Vector((4.66*c, 4.66*s, 6.72)))
    return pts

def tube_along(bm, pts, radii, sides=12, mat_index=0):
    n = len(pts)
    frames = []
    for i in range(n):
        if i == 0:
            T = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            T = (pts[-1] - pts[-2]).normalized()
        else:
            T = (pts[i+1] - pts[i-1]).normalized()
        S = T.cross(Vector((0, 0, 1)))
        if S.length < 1e-5:
            S = Vector((1, 0, 0))
        S.normalize()
        N = S.cross(T).normalized()
        frames.append((T, S, N))
    rings = []
    for i, p in enumerate(pts):
        T, S, N = frames[i]
        ring = []
        for j in range(sides):
            th = 2*math.pi*j/sides
            off = S*math.cos(th)*radii[i] + N*math.sin(th)*radii[i]
            ring.append(bm.verts.new(p + off))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i+1]
        for j in range(sides):
            f = bm.faces.new((r0[j], r0[(j+1) % sides], r1[(j+1) % sides], r1[j]))
            f.material_index = mat_index
    last = rings[-1]
    cap = bm.verts.new(pts[-1] + frames[-1][0] * 0.10)
    for j in range(sides):
        f = bm.faces.new((last[j], last[(j+1) % sides], cap))
        f.material_index = mat_index

for a in vert_ang:
    pts = hip_curve(a)
    n = len(pts)
    radii = [0.20*(1.0 - 0.30*(i/(n-1))**2.5) for i in range(n)]
    tube_along(bm_hip, pts, radii, sides=12, mat_index=0)
    # horn finial sweeping up and outward
    c, s = math.cos(a), math.sin(a)
    tip = pts[-1]
    horn_dir = Vector((c*0.75, s*0.75, 0.85)).normalized()
    M = Matrix.Translation(Vector((tip.x + horn_dir.x*0.16, tip.y + horn_dir.y*0.16, tip.z + horn_dir.z*0.16))) \
        @ Vector((0, 0, 1)).rotation_difference(horn_dir).to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm_hip, cap_ends=True, cap_tris=True,
                                radius1=0.125, radius2=0.018, depth=0.44, segments=8,
                                matrix=M, calc_uvs=False)
    set_geom_mat(res, 0)
    add_sphere(bm_hip, 0.105, (tip.x, tip.y, tip.z - 0.03), segments=8, mat_index=0)
bmesh.ops.recalc_face_normals(bm_hip, faces=bm_hip.faces)

# dark eave fascia ring under the eave edge
add_cone(bm_reddark, 4.42, 4.42, 0.22, (0, 0, 5.28), segments=6)

# visible round rafter ends under the eave
for k, phi in enumerate(facet_phi):
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = 3.88
    d = Vector((c, s, -0.34)).normalized()
    qmat = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    rot = phi + math.pi/2
    for off in (-1.55, -1.05, -0.55, -0.05, 0.45, 0.95, 1.45):
        p = Vector((c*ap, s*ap, 0)) + tangent*off
        M = Matrix.Translation(Vector((p.x, p.y, 5.16))) @ qmat
        res = bmesh.ops.create_cone(bm_rafter, cap_ends=True, cap_tris=True,
                                    radius1=0.062, radius2=0.062, depth=0.58, segments=8,
                                    matrix=M, calc_uvs=False)
        set_geom_mat(res, 0)

# ========== 7. FINIAL (baoding) — wide drum base, diminishing rings, teardrop spire ==========
finial_profile = [
    (0.00, 0.00), (0.62, 0.00), (0.665, 0.075), (0.60, 0.135), (0.485, 0.170),
    (0.540, 0.235), (0.445, 0.295), (0.455, 0.350), (0.345, 0.395), (0.270, 0.430),
    (0.285, 0.485), (0.215, 0.525), (0.155, 0.700), (0.105, 0.880),
    (0.055, 1.045), (0.00, 1.210),
]
off_profile = [(r, z) for (r, z) in finial_profile if r > 1e-8]
bottom_z = finial_profile[0][1]
top_z = finial_profile[-1][1]
bm_fin = bmesh.new()
segments = 30
rings = []
for sidx in range(segments):
    ang = 2.0 * math.pi * sidx / segments
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [bm_fin.verts.new((r*ca, r*sa, z)) for (r, z) in off_profile]
    rings.append(ring)
bottom_v = bm_fin.verts.new((0.0, 0.0, bottom_z))
top_v = bm_fin.verts.new((0.0, 0.0, top_z))
for sidx in range(segments):
    s2 = (sidx + 1) % segments
    ringA, ringB = rings[sidx], rings[s2]
    f = bm_fin.faces.new((bottom_v, ringB[0], ringA[0]))
    for i in range(len(off_profile) - 1):
        f = bm_fin.faces.new((ringA[i], ringA[i+1], ringB[i+1], ringB[i]))
    f = bm_fin.faces.new((ringA[-1], ringB[-1], top_v))
bmesh.ops.recalc_face_normals(bm_fin, faces=bm_fin.faces)

def finalize(bm, name, mats, smooth=False, smooth_except_mat=None):
    mesh = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    for p in mesh.polygons:
        if smooth:
            if smooth_except_mat is not None and p.material_index == smooth_except_mat:
                p.use_smooth = False
            else:
                p.use_smooth = True
        else:
            p.use_smooth = False
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj

pan_obj   = finalize(bm_pan,   'PanTileBase', [mat_pan],  smooth=True)
tiles_obj = finalize(bm_tiles, 'TileRibs',    [mat_tile, mat_cap], smooth=True, smooth_except_mat=1)
hip_obj   = finalize(bm_hip,   'HipRidges',   [mat_hip], smooth=True)
fin_obj   = finalize(bm_fin,   'Finial',      [mat_finial], smooth=True)
fin_obj.location = (0, 0, APEX_Z - 0.18)

finalize(bm_red,     'WoodRed',     [mat_red],     smooth=False)
finalize(bm_reddark, 'WoodDarkRed', [mat_reddark], smooth=False)
finalize(bm_carved,  'WoodCarved',  [mat_carved],  smooth=False)
finalize(bm_stone,   'Stone',       [mat_stone],   smooth=False)
finalize(bm_stone2,  'StoneJoints', [mat_stone2],  smooth=False)

# ========== 8. GROUND / SHADOW CATCHER ==========
bm_g = bmesh.new()
res = bmesh.ops.create_grid(bm_g, x_segments=1, y_segments=1, size=24.0, calc_uvs=False)
ground_obj = finalize(bm_g, 'Ground', [mat_ground], smooth=False)
ground_obj.location = (0, 0, -0.02)
try:
    ground_obj.is_shadow_catcher = True
except Exception:
    pass

# ========== 9. LIGHTING — soft, no clipping ==========
def add_light(name, ltype, loc, energy, size=None, color=(1,1,1)):
    ld = bpy.data.lights.new(name, ltype)
    ld.energy = energy
    ld.color = color
    if size is not None:
        try:
            ld.size = size
        except Exception:
            pass
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    tgt = Vector((0, 0, 3.2))
    d = tgt - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

add_light('KeyLight',  'AREA', (-7.5, 8.5, 10.5), 520.0, size=6.0, color=(1.0, 0.97, 0.93))
add_light('FillLight', 'AREA', ( 7.0, 6.5,  5.0), 210.0, size=6.5, color=(0.94, 0.96, 1.0))
add_light('RimLight',  'AREA', ( 0.0,-9.0,  8.0), 170.0, size=5.0, color=(1.0, 1.0, 1.0))
sun = bpy.data.lights.new('Sun', 'SUN')
sun.energy = 1.25
sun.angle = 0.34
sun.color = (1.0, 0.98, 0.95)
sun_ob = bpy.data.objects.new('Sun', sun)
bpy.context.collection.objects.link(sun_ob)
sun_ob.rotation_euler = Euler((math.radians(52), math.radians(6), math.radians(38)), 'XYZ')

# ========== 10. CAMERA — slightly higher and further back, looking down a touch ==========
cam_data = bpy.data.cameras.new('Camera')
cam_data.lens = 55.0
cam_data.clip_start = 0.1
cam_data.clip_end = 200.0
cam_ob = bpy.data.objects.new('Camera', cam_data)
bpy.context.collection.objects.link(cam_ob)
cam_ob.location = (0.0, 21.6, 9.6)
target = bpy.data.objects.new('CamTarget', None)
bpy.context.collection.objects.link(target)
target.location = (0.0, 0.0, 3.55)
con = cam_ob.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'
scene.camera = cam_ob

# ========== SAVE + RENDER (render must be last) ==========
bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/cerebras/pavilion.blend")
scene.render.filepath = "D:/repos/modelingtest/cerebras/render.png"
bpy.ops.render.render(write_still=True)
```