"""Procedural Chinese hexagonal pavilion — my own build, matching pavilion_00002_.png.
Run: blender --background --factory-startup --python mine/build_pavilion.py
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

random.seed(7)
OUT_DIR = "D:/repos/modelingtest/mine"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def make_mat(name, col, rough=0.5, metallic=0.0, coat=0.0, noise_col=None,
             noise_scale=6.0, bump=0.0, bump_scale=30.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*col, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metallic
    if coat:
        try: bsdf.inputs['Coat Weight'].default_value = coat
        except Exception: pass
    if noise_col:
        try:
            tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-900, 100)
            tex = nt.nodes.new('ShaderNodeTexNoise'); tex.location = (-700, 100)
            tex.inputs['Scale'].default_value = noise_scale
            tex.inputs['Detail'].default_value = 5.0
            ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-450, 100)
            ramp.color_ramp.elements[0].position = 0.35
            ramp.color_ramp.elements[0].color = (*noise_col[0], 1.0)
            ramp.color_ramp.elements[1].position = 0.70
            ramp.color_ramp.elements[1].color = (*noise_col[1], 1.0)
            nt.links.new(tc.outputs['Object'], tex.inputs['Vector'])
            nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
            nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        except Exception:
            pass
    if bump:
        try:
            tc2 = nt.nodes.new('ShaderNodeTexCoord'); tc2.location = (-900, -250)
            tex2 = nt.nodes.new('ShaderNodeTexNoise'); tex2.location = (-700, -250)
            tex2.inputs['Scale'].default_value = bump_scale
            tex2.inputs['Detail'].default_value = 6.0
            bmp = nt.nodes.new('ShaderNodeBump'); bmp.location = (-450, -250)
            bmp.inputs['Strength'].default_value = bump
            bmp.inputs['Distance'].default_value = 0.015
            nt.links.new(tc2.outputs['Object'], tex2.inputs['Vector'])
            nt.links.new(tex2.outputs['Fac'], bmp.inputs['Height'])
            nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
        except Exception:
            pass
    return m


M_RED = make_mat('RedLacquer', (0.30, 0.022, 0.014), 0.45, coat=0.2,
                 noise_col=((0.21, 0.015, 0.010), (0.35, 0.030, 0.019)), noise_scale=4.0, bump=0.12, bump_scale=45.0)
M_RED_DARK = make_mat('RedDark', (0.20, 0.020, 0.014), 0.5, coat=0.1)
M_OCHRE = make_mat('CarvedOchre', (0.24, 0.115, 0.032), 0.48,
                   noise_col=((0.17, 0.08, 0.022), (0.31, 0.16, 0.05)), noise_scale=8.0, bump=0.2, bump_scale=60.0)
M_SOFFIT = make_mat('Soffit', (0.085, 0.022, 0.014), 0.65)
M_STONE = make_mat('Granite', (0.40, 0.37, 0.33), 0.85,
                   noise_col=((0.34, 0.31, 0.28), (0.45, 0.42, 0.38)), noise_scale=3.5, bump=0.35, bump_scale=70.0)
M_FLOOR = make_mat('GraniteFloor', (0.34, 0.315, 0.285), 0.8,
                   noise_col=((0.29, 0.27, 0.245), (0.39, 0.36, 0.325)), noise_scale=2.0, bump=0.25, bump_scale=55.0)
M_PLINTH = make_mat('PlinthStone', (0.36, 0.335, 0.305), 0.8,
                    noise_col=((0.31, 0.29, 0.265), (0.42, 0.39, 0.355)), noise_scale=6.0, bump=0.2, bump_scale=60.0)
M_TILE = make_mat('RoofTile', (0.155, 0.185, 0.21), 0.55,
                  noise_col=((0.125, 0.15, 0.175), (0.20, 0.235, 0.26)), noise_scale=5.0, bump=0.18, bump_scale=50.0)
M_TILE_CAP = make_mat('TileCap', (0.175, 0.205, 0.23), 0.5,
                      noise_col=((0.145, 0.17, 0.195), (0.215, 0.25, 0.275)), noise_scale=6.0, bump=0.12, bump_scale=50.0)
M_PAN = make_mat('PanTile', (0.075, 0.09, 0.105), 0.7, bump=0.2, bump_scale=40.0)
M_FINIAL = make_mat('FinialStone', (0.22, 0.22, 0.215), 0.78,
                    noise_col=((0.18, 0.18, 0.175), (0.27, 0.27, 0.265)), noise_scale=4.0, bump=0.3, bump_scale=55.0)
M_RAFTER = make_mat('RafterEnd', (0.46, 0.44, 0.41), 0.7)
M_GROUND = make_mat('BackdropGrey', (0.235, 0.235, 0.235), 0.95)


class MB:
    def __init__(self, name, mat, smooth=False, recalc=True):
        self.name = name; self.mat = mat; self.smooth = smooth; self.recalc = recalc
        self.bm = bmesh.new()

    def finish(self):
        bm = self.bm
        if self.recalc and len(bm.faces):
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me); bm.free()
        if self.smooth:
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        me.materials.append(self.mat)
        return ob


def add_box(mb, center, dims, xaxis=None, yaxis=None, zaxis=None):
    center = Vector(center)
    if xaxis is None:
        M = Matrix.Translation(center) @ Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0))
    else:
        R = Matrix(((xaxis.x, yaxis.x, zaxis.x, 0.0),
                    (xaxis.y, yaxis.y, zaxis.y, 0.0),
                    (xaxis.z, yaxis.z, zaxis.z, 0.0),
                    (0.0, 0.0, 0.0, 1.0)))
        M = Matrix.Translation(center) @ R @ Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0))
    bmesh.ops.create_cube(mb.bm, size=1.0, matrix=M)


def add_cyl(mb, p0, p1, r0, r1=None, segs=16, cap=True):
    p0 = Vector(p0); p1 = Vector(p1)
    if r1 is None: r1 = r0
    d = p1 - p0
    L = d.length
    if L < 1e-9: return
    z = d.normalized()
    x = z.cross(Vector((0, 0, 1)))
    if x.length < 1e-6:
        x = Vector((1, 0, 0))
    x.normalize()
    y = z.cross(x)
    R = Matrix(((x.x, y.x, z.x, 0.0), (x.y, y.y, z.y, 0.0), (x.z, y.z, z.z, 0.0), (0.0, 0.0, 0.0, 1.0)))
    M = Matrix.Translation((p0 + p1) / 2) @ R
    bmesh.ops.create_cone(mb.bm, cap_ends=cap, cap_tris=False, segments=segs,
                          radius1=r0, radius2=r1, depth=L, matrix=M)


def add_sphere(mb, c, r, u=12, v=8):
    bmesh.ops.create_uvsphere(mb.bm, u_segments=u, v_segments=v, radius=r,
                              matrix=Matrix.Translation(Vector(c)))


def add_lathe(mb, profile, segs=40, center=(0.0, 0.0), axis_z=0.0):
    rings = []
    cx, cy = center
    for (r, z) in profile:
        z = z + axis_z
        if r < 1e-6:
            rings.append([mb.bm.verts.new((cx, cy, z))])
        else:
            rings.append([mb.bm.verts.new((cx + r * math.cos(2 * math.pi * i / segs),
                                           cy + r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for i in range(segs):
                j = (i + 1) % segs
                mb.bm.faces.new((a[0], b[i], b[j]))
        elif len(b) == 1:
            for i in range(segs):
                j = (i + 1) % segs
                mb.bm.faces.new((a[i], a[j], b[0]))
        else:
            for i in range(segs):
                j = (i + 1) % segs
                mb.bm.faces.new((a[i], a[j], b[j], b[i]))
    if len(rings[0]) > 1:
        mb.bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        mb.bm.faces.new(rings[-1])


def add_tube(mb, pts, radii, sides=10, cap_start=True, cap_end=True, up=Vector((0, 0, 1))):
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t.normalized()
        s = t.cross(up)
        if s.length < 1e-5:
            s = t.cross(Vector((1, 0, 0)))
        s.normalize()
        u2 = s.cross(t).normalized()
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = [mb.bm.verts.new(p + s * (r * math.cos(2 * math.pi * k / sides)) +
                                u2 * (r * math.sin(2 * math.pi * k / sides))) for k in range(sides)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            k2 = (k + 1) % sides
            mb.bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if cap_start:
        mb.bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        mb.bm.faces.new(rings[-1])


def add_hex_layers(mb, layers):
    """layers: list of (z, apothem). Hexagon vertices at 60k degrees."""
    rings = []
    for (z, ap) in layers:
        rv = ap / math.cos(math.radians(30))
        rings.append([mb.bm.verts.new((rv * math.cos(math.radians(60 * k)),
                                       rv * math.sin(math.radians(60 * k)), z)) for k in range(6)])
    for a, b in zip(rings, rings[1:]):
        for k in range(6):
            k2 = (k + 1) % 6
            mb.bm.faces.new((a[k], a[k2], b[k2], b[k]))
    mb.bm.faces.new(list(reversed(rings[0])))
    mb.bm.faces.new(rings[-1])


def add_hex_disc(mb, ap, z):
    rv = ap / math.cos(math.radians(30))
    vs = [mb.bm.verts.new((rv * math.cos(math.radians(60 * k)), rv * math.sin(math.radians(60 * k)), z)) for k in range(6)]
    mb.bm.faces.new(vs)


# ----------------------------------------------------------------------------
# layout constants (hexagon, flat front facet faces +Y)
# ----------------------------------------------------------------------------
R_COL = 1.80                       # column ring circumradius
COL_R = 0.195                      # column radius
AP_COL = R_COL * math.cos(math.radians(30))   # 1.559 column-ring apothem
FLOOR_Z = 0.90
COL_TOP = 3.80
BEAM_TOP = 4.06
FRONT_FACET = 1                    # facet normal at 60*1+30 = 90 deg (+Y)

R_TOP = 0.38                       # roof apex ring radius
R_E = 2.66                         # eave circumradius
Z_A = 4.86                         # roof apex height
Z_E = 4.10                         # eave height at facet centre
UPLIFT = 0.35                      # corner uplift
BULGE = 0.055                      # corner plan flare


def facet_frame(k):
    phi = math.radians(60 * k + 30)
    n = Vector((math.cos(phi), math.sin(phi), 0.0))   # outward normal
    t = Vector((-math.sin(phi), math.cos(phi), 0.0))  # tangent (+u points to V_{k+1})
    return n, t, Vector((0.0, 0.0, 1.0))


def vert_pos(k, r):
    a = math.radians(60 * k)
    return Vector((r * math.cos(a), r * math.sin(a), 0.0))


def fbox(mb, k, u, z, lu, lz, depth, rad_off=0.0, ap=None):
    n, t, up = facet_frame(k)
    c = n * ((AP_COL if ap is None else ap) + rad_off) + t * u + Vector((0.0, 0.0, z))
    add_box(mb, c, (lu, depth, lz), t, n, up)


def fprism(mb, k, pts_uz, depth, rad_off=0.0, ap=None):
    n, t, up = facet_frame(k)
    base = n * ((AP_COL if ap is None else ap) + rad_off)
    a, b = [], []
    for (u, z) in pts_uz:
        c = base + t * u + Vector((0.0, 0.0, z))
        a.append(mb.bm.verts.new(c - n * (depth / 2.0)))
        b.append(mb.bm.verts.new(c + n * (depth / 2.0)))
    m = len(a)
    mb.bm.faces.new(a)
    mb.bm.faces.new(list(reversed(b)))
    for i in range(m):
        j = (i + 1) % m
        mb.bm.faces.new((a[i], a[j], b[j], b[i]))


# ============================================================================
# 1. STONE PLATFORM
# ============================================================================
mb_base = MB('Platform', M_STONE)
# lower tier: 0 -> 0.46, upper tier 0.46 -> 0.90 (with chamfers)
add_hex_layers(mb_base, [
    (0.000, 2.000), (0.045, 2.020), (0.375, 2.020), (0.435, 1.970), (0.460, 1.920),
    (0.500, 1.920), (0.500, 1.900), (0.850, 1.900), (0.888, 1.865), (0.900, 1.820),
])
mb_base.finish()

# floor disc (slightly darker granite) on top of the upper tier
mb_floor = MB('Floor', M_FLOOR)
add_hex_disc(mb_floor, 1.825, FLOOR_Z + 0.004)
mb_floor.finish()

# ============================================================================
# 2. COLUMN PLINTHS + COLUMNS
# ============================================================================
mb_plinth = MB('Plinths', M_PLINTH, smooth=True)
plinth_profile = [
    (0.275, 0.00), (0.30, 0.022), (0.305, 0.06), (0.295, 0.10),
    (0.26, 0.13), (0.228, 0.148), (0.222, 0.175),
]
for k in range(6):
    p = vert_pos(k, R_COL)
    add_lathe(mb_plinth, plinth_profile, segs=28, center=(p.x, p.y), axis_z=FLOOR_Z)
mb_plinth.finish()

mb_cols = MB('Columns', M_RED, smooth=True)
col_profile = [
    (0.196, 0.00), (0.198, 0.05), (0.186, 0.13), (0.178, 0.35), (0.17, 1.8), (0.178, 2.55), (0.192, 2.72), (0.192, 2.80),
]
for k in range(6):
    p = vert_pos(k, R_COL)
    add_lathe(mb_cols, col_profile, segs=32, center=(p.x, p.y), axis_z=FLOOR_Z + 0.170)
mb_cols.finish()

# ============================================================================
# 3. ARCHITRAVE BEAMS (top + lower tie) per bay
# ============================================================================
mb_beams = MB('Beams', M_RED)
for k in range(6):
    # main architrave: z 3.80 .. 4.06, thickness 0.20, spans column to column (1.80)
    fbox(mb_beams, k, 0.0, (COL_TOP + BEAM_TOP) / 2, R_COL, BEAM_TOP - COL_TOP, 0.20, rad_off=0.0)
    # thin upper plate just above architrave
    fbox(mb_beams, k, 0.0, BEAM_TOP + 0.045, R_COL, 0.09, 0.30, rad_off=0.02)
mb_beams.finish()

# ============================================================================
# 4. HANGING FRIEZE (挂落) under each bay's architrave + spandrel brackets
# ============================================================================
mb_frieze = MB('Frieze', M_RED)
Z_FT, Z_FB = COL_TOP, COL_TOP - 0.42
for k in range(6):
    # top & bottom rails
    fbox(mb_frieze, k, 0.0, Z_FT - 0.025, 1.42, 0.05, 0.062, rad_off=-0.02)
    fbox(mb_frieze, k, 0.0, Z_FB + 0.025, 1.42, 0.05, 0.062, rad_off=-0.02)
    # end verticals hugging columns
    for u in (-0.685, 0.685):
        fbox(mb_frieze, k, u, (Z_FT + Z_FB) / 2, 0.05, Z_FT - Z_FB, 0.07, rad_off=-0.02)
    # inner verticals
    for u in (-0.35, 0.0, 0.35):
        fbox(mb_frieze, k, u, (Z_FT + Z_FB) / 2, 0.042, 0.33, 0.05, rad_off=-0.02)
    # meander horizontals (alternating)
    zc = (Z_FT + Z_FB) / 2
    for (u0, u1, zz) in [(-0.665, -0.35, zc + 0.09), (0.0, 0.35, zc + 0.09),
                         (-0.35, 0.0, zc), (0.35, 0.665, zc),
                         (-0.665, -0.35, zc - 0.09), (0.0, 0.35, zc - 0.09)]:
        fbox(mb_frieze, k, (u0 + u1) / 2, zz, u1 - u0, 0.04, 0.05, rad_off=-0.02)
    # spandrel brackets (雀替) at both ends
    left = [(-0.685, Z_FT), (-0.43, Z_FT), (-0.44, Z_FT - 0.16), (-0.48, Z_FT - 0.27),
            (-0.54, Z_FT - 0.36), (-0.62, Z_FT - 0.43), (-0.685, Z_FT - 0.46)]
    fprism(mb_frieze, k, left, 0.075, rad_off=-0.01)
    right = [(-u, z) for (u, z) in left]
    fprism(mb_frieze, k, right, 0.075, rad_off=-0.01)
mb_frieze.finish()

# ============================================================================
# 5. RAILINGS (all bays except the front one) — 回纹 lattice panels
# ============================================================================
mb_rail = MB('Railings', M_RED)
RZ_BOT = FLOOR_Z + 0.055          # bottom rail centre
RZ_TOP = FLOOR_Z + 0.80           # handrail centre
for k in range(6):
    if k == FRONT_FACET:
        continue
    # bottom rail + top handrail
    fbox(mb_rail, k, 0.0, RZ_BOT, 1.42, 0.07, 0.095, rad_off=-0.02)
    fbox(mb_rail, k, 0.0, RZ_TOP, 1.46, 0.075, 0.115, rad_off=-0.02)
    # square posts at both ends
    for u in (-0.66, 0.66):
        fbox(mb_rail, k, u, FLOOR_Z + 0.435, 0.085, 0.87, 0.085, rad_off=-0.02)
        # small cap on post
        fbox(mb_rail, k, u, FLOOR_Z + 0.895, 0.10, 0.04, 0.10, rad_off=-0.02)
    # panel bounds between rails
    pz0, pz1 = RZ_BOT + 0.035, RZ_TOP - 0.038
    # outer frame verticals
    for u in (-0.62, 0.62):
        fbox(mb_rail, k, u, (pz0 + pz1) / 2, 0.04, pz1 - pz0, 0.05, rad_off=-0.02)
    # 4 cells with nested "回" rectangles connected by stubs
    for c in range(4):
        uc = -0.4725 + c * 0.315
        w2 = 0.105
        za, zb = pz0 + 0.075, pz1 - 0.075
        # inner rect horizontal bars
        fbox(mb_rail, k, uc, za, 2 * w2 + 0.035, 0.035, 0.045, rad_off=-0.02)
        fbox(mb_rail, k, uc, zb, 2 * w2 + 0.035, 0.035, 0.045, rad_off=-0.02)
        # inner rect vertical bars
        fbox(mb_rail, k, uc - w2, (za + zb) / 2, 0.035, zb - za + 0.035, 0.045, rad_off=-0.02)
        fbox(mb_rail, k, uc + w2, (za + zb) / 2, 0.035, zb - za + 0.035, 0.045, rad_off=-0.02)
        # stubs to the panel frame (connect)
        fbox(mb_rail, k, uc, (pz0 + za) / 2, 0.035, za - pz0 + 0.02, 0.045, rad_off=-0.02)
        fbox(mb_rail, k, uc, (zb + pz1) / 2, 0.035, pz1 - zb + 0.02, 0.045, rad_off=-0.02)
mb_rail.finish()

# ============================================================================
# 6. CARVED BRACKETS (ochre) — column capitals, tangential arms, corner beams
# ============================================================================
mb_brk = MB('CarvedBrackets', M_OCHRE)
for k in range(6):
    p = vert_pos(k, R_COL)
    ang = math.radians(60 * k)
    out = Vector((math.cos(ang), math.sin(ang), 0.0))          # radially outward
    perp = Vector((-math.sin(ang), math.cos(ang), 0.0))
    # capital block
    add_box(mb_brk, p + Vector((0, 0, BEAM_TOP + 0.045)), (0.40, 0.40, 0.09), perp, out, Vector((0, 0, 1)))
    # radial corbel (profile in r-z plane extruded along perp)
    prof_rz = [(0.20, 4.08), (0.62, 4.08), (0.63, 4.00), (0.54, 3.975), (0.47, 3.88),
               (0.42, 3.74), (0.37, 3.62), (0.30, 3.54), (0.205, 3.52)]
    a, b = [], []
    for (r, z) in prof_rz:
        c = p + out * r + Vector((0, 0, z))
        a.append(mb_brk.bm.verts.new(c - perp * 0.05))
        b.append(mb_brk.bm.verts.new(c + perp * 0.05))
    mb_brk.bm.faces.new(a); mb_brk.bm.faces.new(list(reversed(b)))
    m = len(a)
    for i in range(m):
        j = (i + 1) % m
        mb_brk.bm.faces.new((a[i], a[j], b[j], b[i]))
    # volute on the radial corbel
    add_cyl(mb_brk, p + out * 0.49 + Vector((0, 0, 3.915)) - perp * 0.075,
            p + out * 0.49 + Vector((0, 0, 3.915)) + perp * 0.075, 0.09, segs=18)
    # tangential arms toward both adjacent bays
    for nb in (k, (k - 1) % 6):
        n, t, up = facet_frame(nb)
        for sgn in (-1, 1):
            d = t * sgn
            # is this the direction leaving column k along bay nb?
            # bay nb runs from V_nb (-t) to V_{nb+1} (+t)
            if nb == k and sgn < 0:
                continue
            if nb == (k - 1) % 6 and sgn > 0:
                continue
            base = p + d * 0.30 + Vector((0, 0, 3.99))
            add_box(mb_brk, base, (0.36, 0.09, 0.10), d, n, up)
            add_cyl(mb_brk, p + d * 0.50 - n * 0.06 + Vector((0, 0, 3.99)),
                    p + d * 0.50 + n * 0.06 + Vector((0, 0, 3.99)), 0.075, segs=16)
    # corner support beam toward the eave corner at angle 60k (outward-up)
    p0 = p + out * 0.18 + Vector((0, 0, 4.06))
    p1 = out * (R_E * 1.03) + Vector((0, 0, 4.38))
    along = (p1 - p0)
    L = along.length
    along = along.normalized()
    up3 = perp.cross(along)
    if up3.length < 1e-6:
        up3 = Vector((0, 0, 1))
    up3.normalize()
    add_box(mb_brk, (p0 + p1) / 2, (L, 0.115, 0.125), along, perp, up3)
    add_cyl(mb_brk, p1 - perp * 0.075, p1 + perp * 0.075, 0.095, segs=18)
    # inner end block
    add_box(mb_brk, p0 + along * 0.06, (0.22, 0.16, 0.16), along, perp, up3)
mb_brk.finish()

# ============================================================================
# 7. ROOF SURFACE (pan tiles top, dark soffit below, rim)
# ============================================================================
def roof_point(k, u, s, dz=0.0):
    A = math.radians(60 * k)
    B = math.radians(60 * k + 60)
    a = Vector((math.cos(A), math.sin(A), 0.0))
    b = Vector((math.cos(B), math.sin(B), 0.0))
    Rs = R_TOP + (R_E - R_TOP) * s
    f = (u + 1.0) / 2.0
    plan = a.lerp(b, f) * Rs
    w = abs(u)
    plan = plan * (1.0 + BULGE * (s ** 3) * (w ** 2))
    z = Z_E + (Z_A - Z_E) * ((1.0 - s) ** 1.6) + UPLIFT * (s ** 2.3) * (w ** 3) + dz
    return Vector((plan.x, plan.y, z))


NU, NS = 16, 14
mb_roof_top = MB('RoofTop', M_PAN, recalc=False)
mb_soffit = MB('RoofSoffit', M_SOFFIT, recalc=False)
for k in range(6):
    grid_t = [[mb_roof_top.bm.verts.new(roof_point(k, -1 + 2 * i / NU, j / NS)) for j in range(NS + 1)] for i in range(NU + 1)]
    for i in range(NU):
        for j in range(NS):
            mb_roof_top.bm.faces.new((grid_t[i][j], grid_t[i + 1][j], grid_t[i + 1][j + 1], grid_t[i][j + 1]))
    grid_b = [[mb_soffit.bm.verts.new(roof_point(k, -1 + 2 * i / NU, j / NS, dz=-0.085)) for j in range(NS + 1)] for i in range(NU + 1)]
    for i in range(NU):
        for j in range(NS):
            mb_soffit.bm.faces.new((grid_b[i][j], grid_b[i][j + 1], grid_b[i + 1][j + 1], grid_b[i + 1][j]))
    # eave rim strip
    for i in range(NU):
        a0 = mb_soffit.bm.verts.new(roof_point(k, -1 + 2 * i / NU, 1.0))
        a1 = mb_soffit.bm.verts.new(roof_point(k, -1 + 2 * (i + 1) / NU, 1.0))
        b0 = grid_b[i][NS]
        b1 = grid_b[i + 1][NS]
        mb_soffit.bm.faces.new((a0, b0, b1, a1))
mb_roof_top.finish()
mb_soffit.finish()

# roof apex cap (seals the hole under the finial)
mb_cap = MB('RoofCap', M_PAN, smooth=True)
add_lathe(mb_cap, [(0.0, Z_A - 0.02), (0.42, Z_A - 0.02), (0.42, Z_A + 0.01), (0.0, Z_A + 0.015)], segs=24)
mb_cap.finish()

# ============================================================================
# 8. BARREL TILES (筒瓦) rows on each facet + eave end caps
# ============================================================================
mb_tiles = MB('BarrelTiles', M_TILE, smooth=True, recalc=True)
mb_caps = MB('TileCaps', M_TILE_CAP, smooth=True)
N_ROWS = 12
TILE_R = 0.052
for k in range(6):
    for j in range(N_ROWS):
        u = -0.83 + j * (1.66 / (N_ROWS - 1))
        pts, radii = [], []
        npts = 16
        for i in range(npts):
            s = 0.14 + (1.0 - 0.14) * i / (npts - 1)
            p = roof_point(k, u, s, dz=0.0)
            p.z += 0.004
            pts.append(p)
            radii.append(TILE_R * (0.8 + 0.2 * s))
        # slight tangent extrapolation past the eave
        tan = (pts[-1] - pts[-2]).normalized()
        pts.append(pts[-1] + tan * 0.026)
        radii.append(TILE_R)
        add_tube(mb_tiles, pts, radii, sides=8, cap_start=True, cap_end=True)
        # round end cap (瓦当) at the eave
        end = pts[-2] + tan * 0.042
        add_cyl(mb_caps, end - tan * 0.016, end + tan * 0.016, TILE_R * 1.3, segs=12)
mb_tiles.finish()
mb_caps.finish()

# ============================================================================
# 9. HIP RIDGES with upturned corner tips
# ============================================================================
mb_ridge = MB('HipRidges', M_TILE, smooth=True)
for k in range(6):
    ang = math.radians(60 * k)
    out = Vector((math.cos(ang), math.sin(ang), 0.0))
    pts, radii = [], []
    npts = 18
    for i in range(npts):
        s = 0.05 + (1.0 - 0.05) * i / (npts - 1)
        p = roof_point(k, 1.0, s)  # corner line
        p.z += 0.038
        pts.append(p)
        radii.append(0.098 - 0.04 * s)
    C = pts[-1]
    tip = [(C + out * 0.085 + Vector((0, 0, 0.035)), 0.062),
           (C + out * 0.155 + Vector((0, 0, 0.105)), 0.054),
           (C + out * 0.21 + Vector((0, 0, 0.19)), 0.044),
           (C + out * 0.228 + Vector((0, 0, 0.27)), 0.033),
           (C + out * 0.21 + Vector((0, 0, 0.325)), 0.022)]
    for (p, r) in tip:
        pts.append(p); radii.append(r)
    add_tube(mb_ridge, pts, radii, sides=12, cap_start=True, cap_end=True)
    # small ridge ornament ball near lower part
    orb = roof_point(k, 1.0, 0.80)
    orb.z += 0.085
    add_sphere(mb_ridge, orb, 0.042, 12, 8)
    # ridge end head ball
    add_sphere(mb_ridge, tip[-1][0] + out * 0.005 + Vector((0, 0, 0.018)), 0.028, 10, 8)
mb_ridge.finish()

# ============================================================================
# 10. RAFTERS under the eaves (pale round ends)
# ============================================================================
mb_raft = MB('Rafters', M_RAFTER, smooth=True)
for k in range(6):
    for j in range(11):
        u = -0.82 + j * (1.64 / 10)
        pe = roof_point(k, u, 1.0, dz=-0.085)
        pi = roof_point(k, u, 0.92, dz=-0.085)
        d = (pe - pi).normalized()
        add_cyl(mb_raft, pe - d * 0.26, pe + d * 0.04, 0.033, segs=12)
mb_raft.finish()

# ============================================================================
# 11. FINIAL (宝顶)
# ============================================================================
mb_fin = MB('Finial', M_FINIAL, smooth=True)
fin_profile = [
    (0.36, 4.80), (0.36, 4.855), (0.335, 4.90), (0.275, 4.93),
    (0.275, 5.01), (0.315, 5.04), (0.33, 5.08), (0.315, 5.115), (0.265, 5.15), (0.235, 5.19),
    (0.225, 5.25), (0.275, 5.29), (0.285, 5.335), (0.26, 5.385), (0.20, 5.43),
    (0.14, 5.48), (0.17, 5.52), (0.19, 5.565), (0.165, 5.61), (0.105, 5.655),
    (0.135, 5.70), (0.175, 5.76), (0.19, 5.83), (0.185, 5.90), (0.165, 5.98),
    (0.135, 6.06), (0.10, 6.13), (0.065, 6.19), (0.032, 6.24), (0.0, 6.275),
]
add_lathe(mb_fin, fin_profile, segs=44)
mb_fin.finish()

# ============================================================================
# 12. BACKDROP, WORLD, LIGHTS, CAMERA, RENDER
# ============================================================================
mb_ground = MB('ShadowCatcher', M_GROUND)
g = 80.0
v = [mb_ground.bm.verts.new(p) for p in [(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)]]
mb_ground.bm.faces.new(v)
ground_ob = mb_ground.finish()
ground_ob.is_shadow_catcher = True

world = bpy.data.worlds.new('World')
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wn = world.node_tree
bg = wn.nodes.get('Background')
if bg is None:
    bg = wn.nodes.new('ShaderNodeBackground')
bg.inputs['Color'].default_value = (0.24, 0.24, 0.24, 1.0)
bg.inputs['Strength'].default_value = 1.0


def add_area(name, loc, target, energy, size, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


add_area('Key', (-6.0, 8.5, 9.8), (0, 0, 3.2), 1700.0, 5.0, (1.0, 0.965, 0.92))
add_area('Fill', (6.8, 6.0, 4.6), (0, 0, 3.0), 260.0, 6.0, (0.90, 0.94, 1.0))
add_area('Rim', (1.5, -7.5, 9.5), (0, 0, 3.6), 600.0, 5.0, (1.0, 1.0, 1.0))

cam_data = bpy.data.cameras.new('Camera')
cam_data.lens = 60.0
cam_data.clip_start = 0.1
cam_data.clip_end = 400.0
cam_ob = bpy.data.objects.new('Camera', cam_data)
bpy.context.collection.objects.link(cam_ob)
cam_ob.location = (-1.43, 14.47, 5.20)
target = bpy.data.objects.new('CamTarget', None)
bpy.context.collection.objects.link(target)
target.location = (0.0, 0.0, 2.82)
con = cam_ob.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'
scene.camera = cam_ob

scene.render.engine = 'CYCLES'
scene.cycles.samples = 128
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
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

bpy.ops.wm.save_as_mainfile(filepath=OUT_DIR + "/pavilion.blend")
scene.render.filepath = OUT_DIR + "/render.png"
bpy.ops.render.render(write_still=True)
print("MINE DONE")
