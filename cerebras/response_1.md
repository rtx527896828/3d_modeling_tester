Plan: procedural hexagonal ting — two-tier beveled hex granite platform, tapered red columns on stone plinths, red architrave + hanging fretwork friezes, Greek-key-lattice railings (front bay open), dark carved bracket sets and scrolls, concave hip roof built as a curved 6-facet grid with half-pipe barrel tiles, end caps, curved hip ridges with upturned horns, lathe-turned stone finial, grey studio backdrop, soft key/fill lighting, 4-view camera matched to the reference, AgX + Cycles.

```python
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, Quaternion

random.seed(42)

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

# ---------- world (neutral 0.5 grey studio) ----------
world = bpy.data.worlds.new('StudioGrey')
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
bg = wn.get('Background')
if bg is None:
    bg = wn.new('ShaderNodeBackground')
bg.inputs['Color'].value = (0.5, 0.5, 0.5, 1.0)
bg.inputs['Strength'].value = 0.9

# ---------- materials ----------
def make_mat(name, base, rough, metallic=0.0, bump=0.0, noise_scale=8.0, ior=1.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].value = (base[0], base[1], base[2], 1.0)
    bsdf.inputs['Roughness'].value = rough
    bsdf.inputs['Metallic'].value = metallic
    try:
        bsdf.inputs['IOR'].value = ior
    except Exception:
        pass
    if bump > 0.0:
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].value = noise_scale
        tex.inputs['Detail'].value = 5.0
        tex.inputs['Roughness'].value = 0.65
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].value = bump
        bmp.inputs['Distance'].value = 0.05
        nt.links.new(tex.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return m

mat_red     = make_mat('RedLacquer',  (0.55, 0.10, 0.06), 0.38, bump=0.06, noise_scale=22.0)
mat_reddark = make_mat('DarkRedWood', (0.34, 0.075, 0.045), 0.45, bump=0.05, noise_scale=16.0)
mat_carved  = make_mat('CarvedWood',  (0.35, 0.22, 0.10), 0.52, bump=0.10, noise_scale=30.0)
mat_stone   = make_mat('Granite',     (0.62, 0.60, 0.57), 0.85, bump=0.16, noise_scale=9.0)
mat_stone2  = make_mat('GraniteDark', (0.44, 0.43, 0.41), 0.9)
mat_tile    = make_mat('RoofTile',    (0.42, 0.45, 0.48), 0.60, bump=0.10, noise_scale=28.0)
mat_hip     = make_mat('HipRidge',    (0.35, 0.37, 0.41), 0.62, bump=0.08, noise_scale=30.0)
mat_cap     = make_mat('DripCap',     (0.33, 0.35, 0.39), 0.65, bump=0.12, noise_scale=35.0)
mat_finial  = make_mat('FinialStone', (0.50, 0.50, 0.50), 0.72, bump=0.10, noise_scale=14.0)
mat_ground  = make_mat('Backdrop',    (0.46, 0.46, 0.46), 0.95)

# ---------- bmesh accumulators ----------
bm_red, bm_reddark, bm_carved = bmesh.new(), bmesh.new(), bmesh.new()
bm_stone, bm_stone2           = bmesh.new(), bmesh.new()
bm_hip, bm_dark               = bmesh.new(), bmesh.new()
bm_rafter                     = bm_reddark

def set_geom_mat(res, idx):
    for g in res.get('geom', []):
        if isinstance(g, bmesh.types.BMFace):
            g.material_index = idx
        elif isinstance(g, bmesh.types.BMLoop):
            pass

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
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, radi1=r1, radi2=r2,
                                depth=depth, segments=segments, matrix=M)
    set_geom_mat(res, mat_index)

def add_sphere(bm, radius, loc, segments=10, mat_index=0):
    res = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(4, segments//2),
                                    radius=radius, matrix=Matrix.Translation(Vector(loc)))
    set_geom_mat(res, mat_index)

# ---------- hexagon layout ----------
R_COL   = 2.55                    # column ring radius
FLOOR_Z = 0.92
COL_TOP = 4.55
vert_ang = [math.radians(60*k) for k in range(6)]          # 0,60,...,300
facet_phi = [math.radians(30 + 60*k) for k in range(6)]    # facet normals
FRONT_FACET = 1                                            # facet with normal 90 deg == facing +Y (camera)
APOTHEM_COL = R_COL * math.cos(math.radians(30))

def facet_frame(phi):
    c, s = math.cos(phi), math.sin(phi)
    radial = Vector((c, s, 0.0))
    tangent = Vector((-s, c, 0.0))
    return radial, tangent

# ========== 1. STONE PLATFORM (two tiers, beveled) ==========
tier1_top, tier2_top = 0.50, FLOOR_Z
add_cone(bm_stone, 3.58, 3.58, tier1_top, (0, 0, tier1_top/2), segments=6)
add_cone(bm_stone, 3.14, 3.14, tier2_top-tier1_top, (0, 0, (tier1_top+tier2_top)/2), segments=6)
# chamfer rims as thin darker bevel-ish rings
add_cone(bm_stone2, 3.60, 3.52, 0.075, (0, 0, tier1_top-0.035), segments=6)
add_cone(bm_stone2, 3.16, 3.06, 0.06, (0, 0, tier2_top-0.028), segments=6)
# front entrance steps
add_box(bm_stone, (2.5, 0.78, 0.22), (0, 3.55, 0.11))
add_box(bm_stone, (1.95, 0.52, 0.24), (0, 3.22, 0.33))
# stone block segmentation joints on risers (vertical thin strips, each facet)
for phi in facet_phi:
    radial, tangent = facet_frame(phi)
    for seg_off in (-1.15, 0.0, 1.15):
        off = radial * 3.095 + tangent * seg_off
        add_box(bm_stone2, (0.045, 0.05, 0.44), (off.x, off.y, 0.24), rot_z=phi)
    for seg_off in (-1.0, 1.0):
        off = radial * 2.725 + tangent * seg_off
        add_box(bm_stone2, (0.04, 0.05, 0.38), (off.x, off.y, tier1_top + 0.21), rot_z=phi)

# ========== 2. COLUMNS + PLINTHS ==========
for a in vert_ang:
    x, y = R_COL*math.cos(a), R_COL*math.sin(a)
    # stone plinth: two stacked discs
    add_cone(bm_stone, 0.43, 0.46, 0.09, (x, y, FLOOR_Z+0.045), segments=18)
    add_cone(bm_stone, 0.35, 0.38, 0.10, (x, y, FLOOR_Z+0.135), segments=18)
    # tapered vermilion column
    add_cone(bm_red, 0.25, 0.295, COL_TOP - (FLOOR_Z+0.16),
             (x, y, (FLOOR_Z+0.16 + COL_TOP)/2), segments=20)
    # capital disc under architrave
    add_cone(bm_red, 0.32, 0.30, 0.09, (x, y, COL_TOP+0.045), segments=16)

# ========== 3. ARCHITRAVE BEAMS + FRIEZE FRETWORK + SPANDRELS ==========
CHORD = 2.0 * R_COL * math.sin(math.radians(30))   # 2.55
BEAM_Z0, BEAM_Z1 = 4.55, 4.97
for phi in facet_phi:
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = APOTHEM_COL
    # main beam
    add_box(bm_red, (CHORD + 0.34, 0.38, BEAM_Z1-BEAM_Z0),
            (c*ap, s*ap, (BEAM_Z0+BEAM_Z1)/2), rot_z=phi)
    # slim corbel strip above beam
    add_box(bm_reddark, (CHORD + 0.22, 0.30, 0.08),
            (c*ap, s*ap, BEAM_Z1 + 0.04), rot_z=phi)

# hanging openwork frieze panels below the beams, with spandrel brackets
FRIEZE_W, FRIEZE_H = 1.9, 0.60
FRIEZE_Z0 = 3.86
def build_fretwork(bm, width, height, center, phi, bar=0.05, depth=0.055, mat_index=0):
    """Rectilinear Chinese fretwork (leiwen-like) panel of thin red bars."""
    radial, tangent = facet_frame(phi)
    cx, cy, cz = center
    def place(local_x, local_z, dims, mat_i=mat_index):
        p = Vector((cx, cy, cz)) + tangent*local_x + Vector((0,0,local_z))
        # panel faces outward: box X along tangent, Y along radial (thin), Z vertical
        add_box(bm, (dims[0], depth, dims[1]), (p.x, p.y, p.z), rot_z=phi, mat_index=mat_i)
    hw, hh = width/2.0, height/2.0
    # outer frame
    place(0,  hh - bar/2, (width, bar))
    place(0, -hh + bar/2, (width, bar))
    place( hw - bar/2, 0, (bar, height))
    place(-hw + bar/2, 0, (bar, height))
    # mid rail
    place(0, 0, (width - 2*bar, bar*0.9))
    # meander: vertical bars alternating between mid rail and top/bottom rails,
    # joined by short stubs -> interlocking rectangular key pattern
    n_units = max(3, int((width - 2*bar) / 0.34))
    step = (width - 2*bar) / n_units
    for i in range(n_units):
        x = -hw + bar + step*(i + 0.5)
        if i % 2 == 0:
            place(x,  hh/2 + bar/2, (bar*0.85, hh - bar))   # down to mid rail
            place(x + step*0.32,  hh - bar*1.6, (step*0.62, bar*0.8))
        else:
            place(x, -hh/2 - bar/2, (bar*0.85, hh - bar))   # up to mid rail
            place(x - step*0.32, -hh + bar*1.6, (step*0.62, bar*0.8))
    # small square studs on the mid rail
    for i in range(n_units + 1):
        x = -hw + bar + step*i
        place(x, 0, (bar*1.25, bar*1.25))

for k, phi in enumerate(facet_phi):
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = APOTHEM_COL - 0.02
    # frieze panel (red lattice)
    build_fretwork(bm_red, FRIEZE_W, FRIEZE_H,
                   (c*ap, s*ap, FRIEZE_Z0 + FRIEZE_H/2), phi, bar=0.045, depth=0.055)
    # spandrel (que-ti) curved corner brackets under the beam, at column sides
    for side in (-1, 1):
        sx = side * (FRIEZE_W/2 - 0.12)
        base = Vector((c*ap, s*ap, 0)) + tangent*sx
        add_box(bm_carved, (0.42, 0.075, 0.085),
                (base.x + 0, base.y + 0, FRIEZE_Z0 + FRIEZE_H + 0.10),
                rot_euler=(0.0, math.radians(38*side), phi))
        add_box(bm_carved, (0.16, 0.075, 0.22),
                (base.x, base.y, FRIEZE_Z0 + FRIEZE_H + 0.22),
                rot_z=phi)
        add_sphere(bm_carved, 0.055, (base.x, base.y, FRIEZE_Z0 + FRIEZE_H + 0.015), segments=8)

# ========== 4. BRACKET SETS (dougong) ON COLUMN TOPS ==========
HIP_TOP = 5.45
for a in vert_ang:
    x, y = R_COL*math.cos(a), R_COL*math.sin(a)
    # tier A plate (dark carved wood)
    add_box(bm_carved, (0.70, 0.70, 0.12), (x, y, 5.02), rot_z=a)
    # protruding blocks, 4 directions, tier 1
    for j in range(4):
        d = math.radians(90*j) + a
        off = Vector((math.cos(d), math.sin(d), 0)) * 0.34
        add_box(bm_carved, (0.19, 0.19, 0.12), (x+off.x, y+off.y, 5.17), rot_z=a)
    # tier B plate (red)
    add_box(bm_red, (0.52, 0.52, 0.10), (x, y, 5.27), rot_z=a)
    # protruding blocks tier 2 (carved, smaller)
    for j in range(4):
        d = math.radians(90*j) + a + math.radians(45)
        off = Vector((math.cos(d), math.sin(d), 0)) * 0.235
        add_box(bm_carved, (0.14, 0.14, 0.10), (x+off.x, y+off.y, 5.36), rot_z=a)
    # top plate
    add_box(bm_red, (0.44, 0.44, 0.07), (x, y, 5.44), rot_z=a)

# carved dragon-scroll spandrels hanging at the six hip corners (outer edge, under eave)
for a in vert_ang:
    x, y = R_COL*math.cos(a), R_COL*math.sin(a)
    dirv = Vector((math.cos(a), math.sin(a), 0))
    # stacked curling scroll: three diminishing rotated blocks + head knob
    scroll = [(0.34, 0.20, 0.16, 0.0),
              (0.26, 0.17, 0.13, 0.35),
              (0.18, 0.14, 0.10, 0.72)]
    acc = Vector((0, 0, 0))
    for (sx, sy, h, drop) in scroll:
        p = Vector((x, y, 5.32)) + dirv*(0.42 + abs(drop)*0.30) + Vector((0, 0, -drop*0.28))
        add_box(bm_carved, (sy, sx, h), (p.x, p.y, p.z),
                rot_euler=(0.0, drop*0.9, a))
    head = Vector((x, y, 5.32)) + dirv*0.66 + Vector((0, 0, -0.34))
    add_sphere(bm_carved, 0.115, (head.x, head.y, head.z), segments=10)
    add_cone(bm_carved, 0.085, 0.02, 0.24,
             (head.x + dirv.x*0.13, head.y + dirv.y*0.13, head.z + 0.02),
             segments=8, rot_euler=(math.radians(90), 0, -a + math.radians(90)))

# ========== 5. RAILINGS (all bays except the front entrance) ==========
RAIL_W = CHORD - 0.24
for k, phi in enumerate(facet_phi):
    if k == FRONT_FACET:
        continue
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = APOTHEM_COL + 0.03
    cx, cy = c*ap, s*ap
    # top handrail + bottom rail
    add_box(bm_red, (RAIL_W, 0.17, 0.105), (cx, cy, 2.03), rot_z=phi)
    add_box(bm_red, (RAIL_W*0.94, 0.13, 0.085), (cx, cy, 1.24), rot_z=phi)
    # end posts + center post
    for side in (-1, 0, 1):
        if side == 0:
            add_box(bm_red, (0.11, 0.11, 0.82), (cx, cy, 1.63), rot_z=phi)
        else:
            px = side * (RAIL_W/2 - 0.08)
            p = Vector((cx, cy, 0)) + tangent*px
            add_box(bm_red, (0.155, 0.155, 0.98), (p.x, p.y, 1.58), rot_z=phi)
    # fretwork lattice panel
    build_fretwork(bm_red, RAIL_W - 0.35, 0.60,
                   (cx, cy, 1.615), phi, bar=0.042, depth=0.05)

# ========== 6. ROOF (concave 6-facet grid, upturned hip tips) ==========
APEX_Z, R_TOP = 7.35, 0.45
HIP_R_EAVE, HIP_Z_EAVE = 4.55, 5.80
NU, NA = 24, 12

def hip_point(ang, u):
    r = R_TOP + (HIP_R_EAVE - R_TOP) * (u ** 0.95)
    z = APEX_Z - (APEX_Z - HIP_Z_EAVE) * (u ** 0.62)
    return Vector((r*math.cos(ang), r*math.sin(ang), z))

def facet_point(k, a, u):
    aA, aB = vert_ang[k], vert_ang[(k+1) % 6]
    pA, pB = hip_point(aA, u), hip_point(aB, u)
    p = pA.lerp(pB, (a + 1.0) * 0.5)
    phiC = (aA + aB) * 0.5
    dip = 0.50 * (u ** 2.1) * (1.0 - a*a)      # concave sag -> upturned hip corners
    bulge = 0.30 * (u ** 2.0) * (1.0 - a*a)    # slight outward bow of the facet
    p.z -= dip
    p.x += math.cos(phiC) * bulge
    p.y += math.sin(phiC) * bulge
    return p

bm_roof = bmesh.new()
us = [i/NU for i in range(NU+1)]
as_ = [-1.0 + 2.0*i/NA for i in range(NA+1)]
for k in range(6):
    grid = []
    for j in range(NU+1):
        row = []
        for i in range(NA+1):
            p = facet_point(k, as_[i], us[j])
            row.append(bm_roof.verts.new(p))
        grid.append(row)
    for j in range(NU):
        for i in range(NA):
            f = bm_roof.faces.new((grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]))
            f.material_index = 0
bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)

# ---------- barrel ridge tiles down each slope ----------
bm_tiles = bmesh.new()
M_SAMP, ARC = 16, 6
RT = 0.155
TILE_A = [ -0.88 + 1.76*i/12 for i in range(13) ]
for k in range(6):
    for ta in TILE_A:
        # build arc rings following the facet profile at fixed 'ta'
        rings = []
        prev_P = facet_point(k, ta, 0.10)
        for j in range(M_SAMP):
            u = 0.10 + (1.035 - 0.10) * j / (M_SAMP - 1)
            P = facet_point(k, ta, u)
            u2 = min(u + 0.02, 1.035); u1 = max(u - 0.02, 0.10)
            T = (facet_point(k, ta, u2) - facet_point(k, ta, u1))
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
            center = P + N * 0.015
            ring = []
            for i in range(ARC + 1):
                th = math.pi * i / ARC     # 0..pi -> half-pipe facing outward
                off = S*math.cos(th)*RT + N*math.sin(th)*RT
                ring.append(bm_tiles.verts.new(center + off))
            rings.append((ring, center, T))
        for j in range(M_SAMP - 1):
            r0, r1 = rings[j][0], rings[j+1][0]
            for i in range(ARC):
                f = bm_tiles.faces.new((r0[i], r0[i+1], r1[i+1], r1[i]))
                f.material_index = 0
        # round drip-tile end caps at the eave
        ring_end, center_end, T_end = rings[-1]
        cap_center = center_end + T_end * 0.012
        cap_v = bm_tiles.verts.new(cap_center)
        cap_r = RT * 1.14
        # outer rim ring for the cap
        radial = Vector((T_end.cross(Vector((0,0,1)))).normalized())
        Nrm = radial.cross(T_end).normalized()
        rim = []
        for i in range(ARC + 1):
            th = math.pi * i / ARC
            off = radial*math.cos(th)*cap_r + Nrm*math.sin(th)*cap_r
            # cap disc spans the same outward half + closes flat across back: use full fan across arc
            rim.append(bm_tiles.verts.new(cap_center + off))
        # back chord verts to close the flat side of the half disc
        base0 = cap_center + radial*cap_r
        base1 = cap_center - radial*cap_r
        bv0 = bm_tiles.verts.new(base0)
        bv1 = bm_tiles.verts.new(base1)
        # fan over arc + base
        for i in range(ARC):
            f = bm_tiles.faces.new((cap_v, rim[i+1], rim[i]))
            f.material_index = 1
        f = bm_tiles.faces.new((cap_v, bv0, rim[ARC]))
        f.material_index = 1
        f = bm_tiles.faces.new((cap_v, rim[0], bv1))
        f.material_index = 1
        # back flat side of the half-cylinder cap
        f = bm_tiles.faces.new((bv0, bv1, cap_v))
        f.material_index = 1
bmesh.ops.recalc_face_normals(bm_tiles, faces=bm_tiles.faces)

# ---------- hip ridge tubes with upturned horned tips ----------
def hip_curve(ang):
    pts = [hip_point(ang, u) for u in [i/15.0 for i in range(16)]]
    c, s = math.cos(ang), math.sin(ang)
    pts.append(Vector((4.70*c, 4.70*s, 6.03)))
    pts.append(Vector((4.80*c, 4.80*s, 6.24)))
    return pts

def tube_along(bm, pts, radii, sides=10, mat_index=0):
    # parallel-transport-ish frames
    n = len(pts)
    frames = []
    prev_S = None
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
    # end cap
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, radi1=radii[-1], radi2=radii[-1]*0.35,
                                depth=0.16, segments=sides,
                                matrix=Matrix.Translation(pts[-1]) @ Euler(
                                    (frames[-1][0].angle(Vector((0,0,1))), 0, 0), 'XYZ').to_matrix().to_4x4())
    set_geom_mat(res, mat_index)

for a in vert_ang:
    pts = hip_curve(a)
    n = len(pts)
    radii = [0.165*(1.0 - 0.28*(i/(n-1))**2.5) for i in range(n)]
    tube_along(bm_hip, pts, radii, sides=10, mat_index=0)
    # pointed horn finial at each tip
    c, s = math.cos(a), math.sin(a)
    tip = pts[-1]
    add_cone(bm_hip, 0.115, 0.018, 0.42,
             (tip.x + c*0.02, tip.y + s*0.02, tip.z + 0.19),
             segments=8, mat_index=0)
    add_sphere(bm_hip, 0.095, (tip.x, tip.y, tip.z - 0.02), segments=8, mat_index=0)
bmesh.ops.recalc_face_normals(bm_hip, faces=bm_hip.faces)

# ---------- eave fascia (dark hex ring under the eave) ----------
add_cone(bm_reddark, 4.60, 4.60, 0.24, (0, 0, 5.10), segments=6)

# ---------- visible rafter ends under the eave ----------
for k, phi in enumerate(facet_phi):
    radial, tangent = facet_frame(phi)
    c, s = radial.x, radial.y
    ap = 3.95
    for off in (-1.55, -1.05, -0.55, -0.05, 0.45, 0.95, 1.45):
        p = Vector((c*ap, s*ap, 0)) + tangent*off
        d = Vector((c, s, -0.34)).normalized()
        q = Quaternion(Vector((0, 0, 1)), d)
        M = Matrix.Translation(Vector((p.x, p.y, 5.02))) @ q.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm_rafter, cap_ends=True, cap_tris=True,
                                    radi1=0.062, radi2=0.062, depth=0.58, segments=8, matrix=M)
        set_geom_mat(res, 0)

# ========== 7. FINIAL (baoding) — lathe-turned stone ==========
finial_profile = [
    (0.00, 0.00), (0.55, 0.00), (0.58, 0.055), (0.55, 0.110), (0.455, 0.150),
    (0.465, 0.205), (0.365, 0.245), (0.375, 0.310), (0.295, 0.350), (0.300, 0.415),
    (0.225, 0.455), (0.190, 0.515), (0.140, 0.670), (0.095, 0.850),
    (0.045, 1.025), (0.00, 1.125),
]
bm_fin = bmesh.new()
strip_faces = []
prev_r, prev_z = finial_profile[0]
v_prev = bm_fin.verts.new((prev_r, 0.0, prev_z))
for (r, z) in finial_profile[1:]:
    v_cur = bm_fin.verts.new((r, 0.0, z))
    if abs(prev_r) < 1e-8:
        # degenerate edge on axis -> triangle fan handled by making zero-area quad (skip)
        f = bm_fin.faces.new((v_prev, v_cur, v_cur))  # placeholder, removed below
        strip_faces.append(f)
    else:
        f = bm_fin.faces.new((v_prev, v_cur, v_cur, v_prev))  # placeholder degenerate, replaced by spin
        strip_faces.append(f)
    v_prev, prev_r, prev_z = v_cur, r, z
# delete placeholders and rebuild a clean strip
for f in list(strip_faces):
    bm_fin.faces.remove(f)
v_list = list(bm_fin.verts)
for i in range(len(v_list) - 1):
    f = bm_fin.faces.new((v_list[i], v_list[i+1], v_list[i+1], v_list[i]))
# The above still degenerate; do it properly: clear and use quads between consecutive profile verts
bm_fin.clear()
v_list = [bm_fin.verts.new((r, 0.0, z)) for (r, z) in finial_profile]
strip = []
for i in range(len(v_list) - 1):
    r0 = finial_profile[i][0]; r1 = finial_profile[i+1][0]
    if r0 < 1e-8:
        f = bm_fin.faces.new((v_list[i], v_list[i+1], v_list[i+1]))
        # triangle with duplicated vert is degenerate; rebuild as real triangle using only 3 distinct verts
        strip.append(f)
    else:
        f = bm_fin.faces.new((v_list[i], v_list[i+1], v_list[i+1], v_list[i]))
        strip.append(f)
# simpler: full rebuild with explicit quads (profile has axis only at both ends)
bm_fin.clear()
ids = list(range(len(finial_profile)))
# create one face per profile segment as a degenerate line is impossible; instead spin a proper strip:
verts = [bm_fin.verts.new((r, 0.0, z)) for (r, z) in finial_profile]
faces = []
for i in range(len(verts) - 1):
    r0, r1 = finial_profile[i][0], finial_profile[i+1][0]
    # quad with 4 verts where two are the same at axis end is not allowed -> use triangle
    if r0 < 1e-8:
        faces.append(bm_fin.faces.new((verts[i], verts[i+1], verts[i+1])))
    else:
        faces.append(bm_fin.faces.new((verts[i], verts[i+1], verts[i+1], verts[i])))
# remove degenerate faces; build clean strip differently:
for f in faces:
    bm_fin.faces.remove(f)
verts = list(bm_fin.verts)
# build proper ribbon: axis endpoint gets single vert per ring; off-axis get ring quads
# Simplest robust: use screw via duplicate rotation manually
center = Vector((0, 0, 0))
for v in bm_fin.verts:
    bm_fin.verts.remove(v)
ring_count = len(finial_profile)
steps = 28
rings = []
for s in range(steps):
    ang = 2*math.pi * s / steps
    ca, sa = math.cos(ang), math.sin(ang)
    ring = []
    for (r, z) in finial_profile:
        ring.append(bm_fin.verts.new((r*ca, r*sa, z)))
    rings.append(ring)
for s in range(steps):
    s2 = (s+1) % steps
    for i in range(ring_count - 1):
        r0a, r0b = finial_profile[i][0], finial_profile[i+1][0]
        if r0a < 1e-8:
            f = bm_fin.faces.new((rings[s][i], rings[s][i+1], rings[s2][i+1]))
        else:
            f = bm_fin.faces.new((rings[s][i], rings[s][i+1], rings[s2][i+1], rings[s2][i]))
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

roof_obj  = finalize(bm_roof,  'Roof',        [mat_tile], smooth=True)
tiles_obj = finalize(bm_tiles, 'TileRibs',    [mat_tile, mat_cap], smooth=True, smooth_except_mat=1)
hip_obj   = finalize(bm_hip,   'HipRidges',   [mat_hip], smooth=True)
fin_obj   = finalize(bm_fin,   'Finial',      [mat_finial], smooth=True)
fin_obj.location = (0, 0, APEX_Z - 0.12)

finalize(bm_red,     'WoodRed',     [mat_red],     smooth=False)
finalize(bm_reddark, 'WoodDarkRed', [mat_reddark], smooth=False)
finalize(bm_carved,  'WoodCarved',  [mat_carved],  smooth=False)
finalize(bm_stone,   'Stone',       [mat_stone],   smooth=False)
finalize(bm_stone2,  'StoneJoints', [mat_stone2],  smooth=False)

# ========== 8. GROUND / SHADOW CATCHER ==========
bm_g = bmesh.new()
res = bmesh.ops.create_grid(bm_g, x_segments=1, y_segments=1, size=22.0)
ground_obj = finalize(bm_g, 'Ground', [mat_ground], smooth=False)
ground_obj.location = (0, 0, -0.02)
try:
    ground_obj.is_shadow_catcher = True
except Exception:
    pass

# ========== 9. LIGHTING ==========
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
    # aim roughly at pavilion center
    tgt = Vector((0, 0, 3.4))
    d = tgt - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

add_light('KeyLight',  'AREA', (-7.5, 8.5, 10.0), 950.0, size=6.0, color=(1.0, 0.97, 0.93))
add_light('FillLight', 'AREA', ( 7.0, 6.0,  5.5), 330.0, size=6.0, color=(0.94, 0.96, 1.0))
add_light('RimLight',  'AREA', ( 0.0,-9.0,  8.0), 260.0, size=5.0, color=(1.0, 1.0, 1.0))
sun = bpy.data.lights.new('Sun', 'SUN')
sun.energy = 1.6
sun.angle = 0.32
sun.color = (1.0, 0.98, 0.95)
sun_ob = bpy.data.objects.new('Sun', sun)
bpy.context.collection.objects.link(sun_ob)
sun_ob.rotation_euler = Euler((math.radians(52), math.radians(6), math.radians(38)), 'XYZ')

# ========== 10. CAMERA (matches reference 3/4 flat-front view) ==========
cam_data = bpy.data.cameras.new('Camera')
cam_data.lens = 55.0
cam_data.clip_start = 0.1
cam_data.clip_end = 200.0
cam_ob = bpy.data.objects.new('Camera', cam_data)
bpy.context.collection.objects.link(cam_ob)
cam_ob.location = (0.0, 17.2, 7.1)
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