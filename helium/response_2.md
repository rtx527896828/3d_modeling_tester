```python
import bpy
import bmesh
import math
import random
import os
from mathutils import Vector, Matrix, Euler

random.seed(42)

# =============================================================================
# Scene Reset & Constants
# =============================================================================
bpy.ops.wm.read_factory_settings(use_empty=True)

R_COL = 1.50                 # Radius to column centers
COS30 = math.cos(math.radians(30.0))
TAN30 = math.tan(math.radians(30.0))
D_FACE = R_COL * COS30       # Perpendicular distance from center to bay centerline (1.299)

# Vertical layout (Z up)
Z_BASE_BOT = 0.0
Z_STEP1_TOP = 0.14
Z_BASE_TOP = 0.32
Z_PLINTH_TOP = 0.46
Z_COL_TOP = 2.82

# Roof geometry (flattened ~8% apex height and wider, cleaner eave sweep)
D_ROOF_TOP = 0.15            # Inner edge distance from center (under finial)
D_EAVE_MID = 2.02            # Mid-face eave distance from center
Z_ROOF_PEAK = 3.90           # Lowered apex height (~8% lower than 4.22)
Z_EAVE_MID = 2.66            # Mid-face eave edge height
CORNER_LIFT = 0.25           # Gentle upward lift at hip corners
CORNER_FLARE = 0.032         # Subtle radial flare near corner tips


# =============================================================================
# Helpers
# =============================================================================
def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


COL_MAIN = get_or_create_collection("Pavilion")
COL_STUDIO = get_or_create_collection("Studio")


def finalize_bmesh(bm, name, material=None, collection=COL_MAIN, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def add_box_bm(bm, center, size, rot_euler=None, bevel_width=0.0, bevel_segs=1):
    cx, cy, cz = center
    sx, sy, sz = size
    mat = Matrix.Translation((cx, cy, cz))
    if rot_euler is not None:
        mat = mat @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel_width > 0.0:
        verts = ret["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(
            bm, geom=edges, offset=bevel_width,
            segments=bevel_segs, affect='EDGES', clamp_overlap=True
        )
    return ret["verts"]


def add_cylinder_between(bm, p1, p2, r1, r2=None, segs=12, cap_ends=True):
    if r2 is None:
        r2 = r1
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-6:
        return []
    z_axis = diff.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.99 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, 0.0),
        (x_axis.y, y_axis.y, z_axis.y, 0.0),
        (x_axis.z, y_axis.z, z_axis.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    mid = (v1 + v2) * 0.5
    mat = Matrix.Translation(mid) @ rot
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=length, matrix=mat
    )
    return ret["verts"]


def xform_local_to_world(pt, rot_z):
    c = math.cos(rot_z)
    s = math.sin(rot_z)
    return Vector((pt[0] * c - pt[1] * s, pt[0] * s + pt[1] * c, pt[2]))


def face_rot_z(face_idx):
    # face_idx=0 has outward normal along -Y (facing camera)
    return math.pi + face_idx * (math.pi / 3.0)


def roof_surface_local(u, v):
    """Return local (x, y, z) on a single hexagonal roof slope.
    u in [-1, 1] across face (0 = mid-line, +-1 = hip edges).
    v in [0, 1] from inner peak rim (0) to eave edge (1).
    """
    d = D_ROOF_TOP + (D_EAVE_MID - D_ROOF_TOP) * v
    u_abs = abs(u)
    z = Z_EAVE_MID + (Z_ROOF_PEAK - Z_EAVE_MID) * ((1.0 - v) ** 1.98)
    z += CORNER_LIFT * (u_abs ** 2.35) * (v ** 1.65)
    z += 0.018 * (v ** 4.0)
    flare = 1.0 + CORNER_FLARE * (u_abs ** 3.0) * (v ** 2.4)
    x = d * u * TAN30 * flare
    y = d * flare
    return Vector((x, y, z))


def roof_normal_local(u, v):
    eps = 0.008
    u1 = max(-1.0, u - eps)
    u2 = min(1.0, u + eps)
    v1 = max(0.0, v - eps)
    v2 = min(1.0, v + eps)
    du = roof_surface_local(u2, v) - roof_surface_local(u1, v)
    dv = roof_surface_local(u, v2) - roof_surface_local(u, v1)
    n = du.cross(dv)
    if n.length < 1e-8:
        return Vector((0.0, 0.0, 1.0))
    n.normalize()
    if n.z < 0.0:
        n = -n
    return n


# =============================================================================
# Procedural Materials
# =============================================================================
def create_materials():
    mats = {}

    def new_bsdf_mat(name):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (600, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (250, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat, nt, bsdf

    def add_ao_darken(nt, color_socket, distance=0.22, dark_factor=0.45):
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = distance
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs["Factor"].default_value = dark_factor
        nt.links.new(color_socket, mix.inputs["A"])
        nt.links.new(ao.outputs["Color"], mix.inputs["B"])
        return mix.outputs["Result"]

    # 1. Red lacquer wood (keep as v1)
    mat, nt, bsdf = new_bsdf_mat("Mat_RedLacquer")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 12.0, 3.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise_big = nt.nodes.new("ShaderNodeTexNoise")
    noise_big.inputs["Scale"].default_value = 3.5
    noise_big.inputs["Detail"].default_value = 6.0
    noise_big.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise_big.inputs["Vector"])

    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.inputs["Scale"].default_value = 18.0
    noise_grain.inputs["Detail"].default_value = 8.0
    noise_grain.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp.outputs["Vector"], noise_grain.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = 'RGBA'
    mix_col.inputs["A"].default_value = (0.30, 0.032, 0.020, 1.0)
    mix_col.inputs["B"].default_value = (0.50, 0.068, 0.038, 1.0)
    nt.links.new(noise_big.outputs["Fac"], mix_col.inputs["Factor"])

    ramp_wear = nt.nodes.new("ShaderNodeValToRGB")
    ramp_wear.color_ramp.elements[0].position = 0.62
    ramp_wear.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_wear.color_ramp.elements[1].position = 0.85
    ramp_wear.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(noise_grain.outputs["Fac"], ramp_wear.inputs["Fac"])

    mix_wear = nt.nodes.new("ShaderNodeMix")
    mix_wear.data_type = 'RGBA'
    mix_wear.inputs["B"].default_value = (0.52, 0.26, 0.20, 1.0)
    nt.links.new(ramp_wear.outputs["Color"], mix_wear.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], mix_wear.inputs["A"])

    col_ao = add_ao_darken(nt, mix_wear.outputs["Result"], distance=0.28, dark_factor=0.52)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.36
    map_r.inputs["To Max"].default_value = 0.56
    nt.links.new(noise_big.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.14
    bsdf.inputs["Coat Roughness"].default_value = 0.38

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise_grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["red"] = mat

    # 2. Darker carved bracket wood (keep as v1)
    mat, nt, bsdf = new_bsdf_mat("Mat_CarvedWood")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = 'RGBA'
    mix_col.inputs["A"].default_value = (0.14, 0.072, 0.028, 1.0)
    mix_col.inputs["B"].default_value = (0.34, 0.195, 0.085, 1.0)
    nt.links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])

    col_ao = add_ao_darken(nt, mix_col.outputs["Result"], distance=0.18, dark_factor=0.68)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.56
    bsdf.inputs["Coat Weight"].default_value = 0.08

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["carved"] = mat

    # 3. Light warm-grey granite stone base (keep as v1)
    mat, nt, bsdf = new_bsdf_mat("Mat_StoneBase")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise_m = nt.nodes.new("ShaderNodeTexNoise")
    noise_m.inputs["Scale"].default_value = 4.5
    noise_m.inputs["Detail"].default_value = 9.0
    noise_m.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], noise_m.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 45.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mix_s = nt.nodes.new("ShaderNodeMix")
    mix_s.data_type = 'RGBA'
    mix_s.inputs["A"].default_value = (0.34, 0.32, 0.285, 1.0)
    mix_s.inputs["B"].default_value = (0.50, 0.47, 0.425, 1.0)
    nt.links.new(noise_m.outputs["Fac"], mix_s.inputs["Factor"])

    mix_sp = nt.nodes.new("ShaderNodeMix")
    mix_sp.data_type = 'RGBA'
    mix_sp.blend_type = 'MULTIPLY'
    mix_sp.inputs["Factor"].default_value = 0.18
    nt.links.new(mix_s.outputs["Result"], mix_sp.inputs["A"])
    nt.links.new(vor.outputs["Distance"], mix_sp.inputs["B"])

    col_ao = add_ao_darken(nt, mix_sp.outputs["Result"], distance=0.22, dark_factor=0.55)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise_m.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["stone"] = mat

    # 4. Medium bluish-grey ceramic roof tiles (darkened to match lit sRGB ~0.45,0.48,0.51)
    mat, nt, bsdf = new_bsdf_mat("Mat_RoofTile")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    noise_t = nt.nodes.new("ShaderNodeTexNoise")
    noise_t.inputs["Scale"].default_value = 6.0
    noise_t.inputs["Detail"].default_value = 9.0
    noise_t.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], noise_t.inputs["Vector"])

    noise_f = nt.nodes.new("ShaderNodeTexNoise")
    noise_f.inputs["Scale"].default_value = 28.0
    noise_f.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise_f.inputs["Vector"])

    mix_t = nt.nodes.new("ShaderNodeMix")
    mix_t.data_type = 'RGBA'
    mix_t.inputs["A"].default_value = (0.070, 0.084, 0.102, 1.0)
    mix_t.inputs["B"].default_value = (0.145, 0.172, 0.200, 1.0)
    nt.links.new(noise_t.outputs["Fac"], mix_t.inputs["Factor"])

    # Subtle weathered patina on upward-facing ridges (much softer than v1)
    map_up = nt.nodes.new("ShaderNodeMapRange")
    map_up.inputs["From Min"].default_value = 0.55
    map_up.inputs["From Max"].default_value = 0.96
    map_up.inputs["To Min"].default_value = 0.0
    map_up.inputs["To Max"].default_value = 0.14
    nt.links.new(sep.outputs["Z"], map_up.inputs["Value"])

    mix_pat = nt.nodes.new("ShaderNodeMix")
    mix_pat.data_type = 'RGBA'
    mix_pat.inputs["B"].default_value = (0.22, 0.23, 0.24, 1.0)
    nt.links.new(map_up.outputs["Result"], mix_pat.inputs["Factor"])
    nt.links.new(mix_t.outputs["Result"], mix_pat.inputs["A"])

    col_ao = add_ao_darken(nt, mix_pat.outputs["Result"], distance=0.18, dark_factor=0.62)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    map_rt = nt.nodes.new("ShaderNodeMapRange")
    map_rt.inputs["From Min"].default_value = 0.2
    map_rt.inputs["From Max"].default_value = 0.8
    map_rt.inputs["To Min"].default_value = 0.56
    map_rt.inputs["To Max"].default_value = 0.78
    nt.links.new(noise_t.outputs["Fac"], map_rt.inputs["Value"])
    nt.links.new(map_rt.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.007
    nt.links.new(noise_f.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["tile"] = mat

    # 5. Finial weathered grey stone (darkened to match sRGB ~0.45)
    mat, nt, bsdf = new_bsdf_mat("Mat_FinialStone")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise_fn = nt.nodes.new("ShaderNodeTexNoise")
    noise_fn.inputs["Scale"].default_value = 9.0
    noise_fn.inputs["Detail"].default_value = 9.0
    noise_fn.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], noise_fn.inputs["Vector"])

    mix_fn = nt.nodes.new("ShaderNodeMix")
    mix_fn.data_type = 'RGBA'
    mix_fn.inputs["A"].default_value = (0.085, 0.086, 0.084, 1.0)
    mix_fn.inputs["B"].default_value = (0.195, 0.194, 0.188, 1.0)
    nt.links.new(noise_fn.outputs["Fac"], mix_fn.inputs["Factor"])

    col_ao = add_ao_darken(nt, mix_fn.outputs["Result"], distance=0.16, dark_factor=0.58)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.82

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.007
    nt.links.new(noise_fn.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["finial"] = mat

    # 6. Dark red-brown roof soffit / underside
    mat, nt, bsdf = new_bsdf_mat("Mat_SoffitRed")
    bsdf.inputs["Base Color"].default_value = (0.22, 0.032, 0.022, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.65
    mats["soffit"] = mat

    # 7. Shadow catcher ground plane
    mat, nt, bsdf = new_bsdf_mat("Mat_ShadowCatcher")
    bsdf.inputs["Base Color"].default_value = (0.26, 0.26, 0.26, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    mats["ground"] = mat

    return mats


# =============================================================================
# 1. Two-Tier Hexagonal Stone Platform (solid non-overlapping continuous floor)
# =============================================================================
def build_hex_prism(bm, radius, z0, z1, bevel_offset=0.015, bevel_segs=2):
    verts_bot = []
    verts_top = []
    for k in range(6):
        ang = k * (math.pi / 3.0)
        x = radius * math.cos(ang)
        y = radius * math.sin(ang)
        verts_bot.append(bm.verts.new((x, y, z0)))
        verts_top.append(bm.verts.new((x, y, z1)))
    bm.faces.new(verts_bot[::-1])
    bm.faces.new(verts_top)
    for k in range(6):
        kn = (k + 1) % 6
        bm.faces.new([verts_bot[k], verts_bot[kn], verts_top[kn], verts_top[k]])
    bm.edges.ensure_lookup_table()
    if bevel_offset > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel_offset,
            segments=bevel_segs, affect='EDGES', clamp_overlap=True
        )


def build_stone_platform(mats):
    bm = bmesh.new()
    # Lower wide step (strictly non-overlapping Z range)
    build_hex_prism(bm, 1.88, Z_BASE_BOT, Z_STEP1_TOP, bevel_offset=0.014, bevel_segs=2)
    # Upper slab body (stops cleanly below coping lip so no coplanar top Z-fighting!)
    build_hex_prism(bm, 1.76, Z_STEP1_TOP, Z_BASE_TOP - 0.048, bevel_offset=0.010, bevel_segs=2)
    # Solid continuous upper coping slab / floor hexagon
    build_hex_prism(bm, 1.79, Z_BASE_TOP - 0.048, Z_BASE_TOP, bevel_offset=0.012, bevel_segs=2)

    # Stone block vertical seam strips on risers
    for f_idx in range(6):
        rz = face_rot_z(f_idx)
        d_up = 1.76 * COS30
        w_up = 1.76
        for b in (-0.33, 0.0, 0.33):
            p = xform_local_to_world((b * w_up * 0.96, d_up + 0.004, (Z_STEP1_TOP + Z_BASE_TOP - 0.048) * 0.5), rz)
            add_box_bm(
                bm, p, (w_up * 0.305, 0.012, Z_BASE_TOP - Z_STEP1_TOP - 0.054),
                rot_euler=(0.0, 0.0, rz), bevel_width=0.003, bevel_segs=1
            )
        d_lo = 1.88 * COS30
        w_lo = 1.88
        for b in (-0.37, -0.125, 0.125, 0.37):
            p = xform_local_to_world((b * w_lo * 0.96, d_lo + 0.004, Z_STEP1_TOP * 0.5), rz)
            add_box_bm(
                bm, p, (w_lo * 0.23, 0.012, Z_STEP1_TOP - 0.016),
                rot_euler=(0.0, 0.0, rz), bevel_width=0.003, bevel_segs=1
            )
        d_lip = 1.79 * COS30
        for b in (-0.25, 0.25):
            p = xform_local_to_world((b * 1.79 * 0.94, d_lip + 0.003, Z_BASE_TOP - 0.024), rz)
            add_box_bm(
                bm, p, (1.79 * 0.45, 0.010, 0.036),
                rot_euler=(0.0, 0.0, rz), bevel_width=0.003, bevel_segs=1
            )

    finalize_bmesh(bm, "StonePlatform", mats["stone"], smooth=False)


# =============================================================================
# 2. Columns & Stone Plinths
# =============================================================================
def add_revolved_profile(bm, profile_rz, center_xy=(0.0, 0.0), segs=28):
    """profile_rz: list of (radius, z) from bottom to top."""
    cx, cy = center_xy
    rings = []
    for r, z in profile_rz:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new((cx + r * math.cos(ang), cy + r * math.sin(ang), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def build_columns(mats):
    bm_plinth = bmesh.new()
    bm_col = bmesh.new()

    plinth_prof = [
        (0.168, Z_BASE_TOP - 0.005),
        (0.172, Z_BASE_TOP + 0.035),
        (0.164, Z_BASE_TOP + 0.085),
        (0.150, Z_BASE_TOP + 0.120),
        (0.132, Z_PLINTH_TOP),
    ]

    for k in range(6):
        ang = k * (math.pi / 3.0)
        cx = R_COL * math.cos(ang)
        cy = R_COL * math.sin(ang)

        add_revolved_profile(bm_plinth, plinth_prof, center_xy=(cx, cy), segs=28)

        add_cylinder_between(
            bm_col,
            (cx, cy, Z_PLINTH_TOP - 0.01),
            (cx, cy, Z_COL_TOP),
            r1=0.122, r2=0.106, segs=28, cap_ends=True
        )
        add_cylinder_between(
            bm_col,
            (cx, cy, Z_COL_TOP - 0.18),
            (cx, cy, Z_COL_TOP - 0.145),
            r1=0.118, r2=0.118, segs=28, cap_ends=True
        )

    finalize_bmesh(bm_plinth, "ColumnPlinths", mats["stone"], smooth=True)
    finalize_bmesh(bm_col, "Columns", mats["red"], smooth=True)


# =============================================================================
# 3. Railings, Upper Lattice Friezes & Spandrel Brackets (Que-Ti)
# =============================================================================
def add_local_bar(bm, rz, x0, x1, z0, z1, y_center, thickness):
    cx = 0.5 * (x0 + x1)
    cz = 0.5 * (z0 + z1)
    sx = abs(x1 - x0)
    sz = abs(z1 - z0)
    if sx < 1e-4 or sz < 1e-4:
        return
    p = xform_local_to_world((cx, y_center, cz), rz)
    add_box_bm(
        bm, p, (sx, thickness, sz),
        rot_euler=(0.0, 0.0, rz), bevel_width=0.0025, bevel_segs=1
    )


def add_chinese_fretwork(bm, rz, x_min, x_max, z_min, z_max, y_center, depth=0.030, bar=0.024, variant=0):
    w = x_max - x_min
    h = z_max - z_min

    def hbar(u0, u1, v):
        zc = z_min + v * h
        add_local_bar(bm, rz, x_min + u0 * w, x_min + u1 * w, zc - bar * 0.5, zc + bar * 0.5, y_center, depth)

    def vbar(u, v0, v1):
        xc = x_min + u * w
        add_local_bar(bm, rz, xc - bar * 0.5, xc + bar * 0.5, z_min + v0 * h, z_min + v1 * h, y_center, depth)

    if variant == 0:
        hbar(0.0, 1.0, 0.50)
        vbar(0.11, 0.0, 1.0)
        vbar(0.24, 0.18, 0.82)
        hbar(0.11, 0.34, 0.82)
        hbar(0.0, 0.24, 0.18)
        vbar(0.34, 0.50, 1.0)
        vbar(0.89, 0.0, 1.0)
        vbar(0.76, 0.18, 0.82)
        hbar(0.66, 0.89, 0.82)
        hbar(0.76, 1.0, 0.18)
        vbar(0.66, 0.50, 1.0)
        vbar(0.41, 0.0, 0.68)
        vbar(0.59, 0.32, 1.0)
        hbar(0.34, 0.59, 0.24)
        hbar(0.41, 0.66, 0.76)
        vbar(0.50, 0.24, 0.76)
    else:
        hbar(0.0, 1.0, 0.50)
        for u in (0.09, 0.25, 0.42, 0.58, 0.75, 0.91):
            vbar(u, 0.0, 1.0)
        hbar(0.00, 0.17, 0.78)
        hbar(0.17, 0.34, 0.72)
        hbar(0.34, 0.50, 0.78)
        hbar(0.50, 0.66, 0.78)
        hbar(0.66, 0.83, 0.72)
        hbar(0.83, 1.00, 0.78)
        hbar(0.09, 0.25, 0.24)
        hbar(0.25, 0.42, 0.30)
        hbar(0.42, 0.58, 0.22)
        hbar(0.58, 0.75, 0.30)
        hbar(0.75, 0.91, 0.24)
        vbar(0.17, 0.50, 0.78)
        vbar(0.335, 0.30, 0.72)
        vbar(0.50, 0.22, 1.00)
        vbar(0.665, 0.30, 0.72)
        vbar(0.83, 0.50, 0.78)


def add_spandrel_bracket(bm, rz, side, x_col_inner, z_top, width, height, y_center, depth=0.042):
    segs = 10
    pts_outer = []
    pts_inner = []
    band = 0.032
    for i in range(segs + 1):
        t = i / segs
        x = x_col_inner + side * (t * width)
        z = z_top - height * ((1.0 - t) ** 1.65)
        pts_outer.append((x, z))
        xi = x_col_inner + side * max(0.0, t * width - band * 0.5)
        zi = min(z_top - 0.01, z + band)
        pts_inner.append((xi, zi))

    for i in range(segs):
        p0 = pts_outer[i]
        p1 = pts_outer[i + 1]
        p2 = pts_inner[i + 1]
        p3 = pts_inner[i]
        front = []
        back = []
        for px, pz in (p0, p1, p2, p3):
            front.append(bm.verts.new(xform_local_to_world((px, y_center + depth * 0.5, pz), rz)))
            back.append(bm.verts.new(xform_local_to_world((px, y_center - depth * 0.5, pz), rz)))
        bm.faces.new(front)
        bm.faces.new(back[::-1])
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new([front[j], back[j], back[jn], front[jn]])

    for frac in (0.28, 0.52, 0.74):
        x = x_col_inner + side * (frac * width)
        z_bot = z_top - height * ((1.0 - frac) ** 1.65) + 0.020
        if z_top - z_bot > 0.03:
            add_local_bar(bm, rz, x - 0.011, x + 0.011, z_bot, z_top, y_center, depth * 0.72)
    z_mid = z_top - height * 0.42
    x_end = x_col_inner + side * (width * 0.55)
    add_local_bar(bm, rz, min(x_col_inner, x_end), max(x_col_inner, x_end), z_mid - 0.011, z_mid + 0.011, y_center, depth * 0.72)
    add_local_bar(bm, rz, x_col_inner + side * 0.02, x_col_inner + side * 0.14, z_top - height * 0.78, z_top - height * 0.66, y_center, depth * 0.85)


def build_railings_and_friezes(mats):
    bm_red = bmesh.new()

    for f_idx in range(6):
        rz = face_rot_z(f_idx)

        if f_idx != 0:
            xr = 0.605
            add_local_bar(bm_red, rz, -xr, -xr + 0.052, Z_BASE_TOP, 0.88, D_FACE, 0.068)
            add_local_bar(bm_red, rz, xr - 0.052, xr, Z_BASE_TOP, 0.88, D_FACE, 0.068)
            for fx in (-0.30, 0.0, 0.30):
                add_local_bar(bm_red, rz, fx - 0.028, fx + 0.028, Z_BASE_TOP, 0.44, D_FACE, 0.056)
            add_local_bar(bm_red, rz, -xr, xr, 0.43, 0.485, D_FACE, 0.068)
            add_local_bar(bm_red, rz, -xr, xr, 0.78, 0.815, D_FACE, 0.058)
            add_local_bar(bm_red, rz, -xr - 0.015, xr + 0.015, 0.845, 0.905, D_FACE, 0.105)
            for ux in (-0.36, -0.12, 0.12, 0.36):
                add_local_bar(bm_red, rz, ux - 0.016, ux + 0.016, 0.810, 0.848, D_FACE, 0.048)
            add_chinese_fretwork(
                bm_red, rz, -xr + 0.052, xr - 0.052, 0.485, 0.780,
                D_FACE, depth=0.036, bar=0.026, variant=0
            )

        xf = 0.635
        add_local_bar(bm_red, rz, -xf, xf, 2.18, 2.23, D_FACE, 0.064)
        add_local_bar(bm_red, rz, -xf, xf, 2.50, 2.55, D_FACE, 0.072)
        add_local_bar(bm_red, rz, -xf, -xf + 0.04, 2.18, 2.55, D_FACE, 0.058)
        add_local_bar(bm_red, rz, xf - 0.04, xf, 2.18, 2.55, D_FACE, 0.058)
        add_chinese_fretwork(
            bm_red, rz, -xf + 0.04, xf - 0.04, 2.23, 2.50,
            D_FACE, depth=0.034, bar=0.024, variant=1
        )
        add_spandrel_bracket(bm_red, rz, +1, -xf + 0.01, 2.185, 0.36, 0.24, D_FACE, depth=0.042)
        add_spandrel_bracket(bm_red, rz, -1, xf - 0.01, 2.185, 0.36, 0.24, D_FACE, depth=0.042)

        add_local_bar(bm_red, rz, -0.78, 0.78, 2.55, 2.75, D_FACE, 0.145)
        add_local_bar(bm_red, rz, -0.82, 0.82, 2.75, 2.86, D_FACE + 0.04, 0.185)
        add_local_bar(bm_red, rz, -0.74, 0.74, 2.66, 2.69, D_FACE + 0.078, 0.020)

    finalize_bmesh(bm_red, "RailingsAndFriezes", mats["red"], smooth=False)


# =============================================================================
# 4. Carved Brown-Gold Corner Brackets (keep as v1)
# =============================================================================
def add_carved_bracket_at_column(bm, col_angle):
    c = math.cos(col_angle)
    s = math.sin(col_angle)

    def to_world(lx, ly, lz):
        return Vector((lx * c - ly * s, lx * s + ly * c, lz))

    tiers = [
        (R_COL + 0.10, 0.072, 2.14, 0.11),
        (R_COL + 0.13, 0.088, 2.25, 0.11),
        (R_COL + 0.16, 0.102, 2.36, 0.12),
        (R_COL + 0.19, 0.112, 2.47, 0.12),
        (R_COL + 0.22, 0.118, 2.58, 0.12),
        (R_COL + 0.25, 0.122, 2.69, 0.11),
        (R_COL + 0.30, 0.128, 2.80, 0.11),
        (R_COL + 0.38, 0.102, 2.90, 0.10),
        (R_COL + 0.48, 0.082, 2.97, 0.085),
    ]
    for lx, hw, zc, tz in tiers:
        depth = max(0.14, (lx - R_COL + 0.10))
        cx = R_COL - 0.02 + depth * 0.5
        p = to_world(cx, 0.0, zc)
        add_box_bm(
            bm, p, (depth, hw * 2.0, tz),
            rot_euler=(0.0, 0.0, col_angle),
            bevel_width=0.016, bevel_segs=2
        )

    volutes = [
        (R_COL + 0.16, 2.20, 0.052, 0.082),
        (R_COL + 0.21, 2.35, 0.060, 0.095),
        (R_COL + 0.25, 2.51, 0.068, 0.102),
        (R_COL + 0.28, 2.67, 0.072, 0.108),
        (R_COL + 0.36, 2.81, 0.068, 0.096),
        (R_COL + 0.46, 2.93, 0.055, 0.078),
    ]
    for lx, zc, r, half_w in volutes:
        p1 = to_world(lx, -half_w - 0.016, zc)
        p2 = to_world(lx, half_w + 0.016, zc)
        add_cylinder_between(bm, p1, p2, r1=r, r2=r, segs=12, cap_ends=True)

    for lx, zc, r in [
        (R_COL + 0.24, 2.26, 0.048),
        (R_COL + 0.30, 2.44, 0.056),
        (R_COL + 0.35, 2.63, 0.062),
        (R_COL + 0.44, 2.80, 0.058),
    ]:
        p1 = to_world(lx - 0.06, 0.0, zc)
        p2 = to_world(lx + 0.05, 0.0, zc + 0.015)
        add_cylinder_between(bm, p1, p2, r1=r * 1.15, r2=r * 0.72, segs=10, cap_ends=True)

    p_start = to_world(R_COL - 0.08, 0.0, 2.74)
    p_end = to_world(R_COL + 0.62, 0.0, 2.92)
    add_cylinder_between(bm, p_start, p_end, r1=0.075, r2=0.048, segs=8, cap_ends=True)


def build_upper_woodwork(mats):
    bm_carved = bmesh.new()

    for k in range(6):
        ang = k * (math.pi / 3.0)
        add_carved_bracket_at_column(bm_carved, ang)

    for f_idx in range(6):
        rz = face_rot_z(f_idx)
        for j in range(-3, 4):
            xc = j * 0.20
            p = xform_local_to_world((xc, D_FACE + 0.055, 2.79), rz)
            add_box_bm(
                bm_carved, p, (0.14, 0.085, 0.085),
                rot_euler=(0.0, 0.0, rz), bevel_width=0.012, bevel_segs=1
            )
            p1 = xform_local_to_world((xc - 0.05, D_FACE + 0.095, 2.78), rz)
            p2 = xform_local_to_world((xc + 0.05, D_FACE + 0.095, 2.78), rz)
            add_cylinder_between(bm_carved, p1, p2, r1=0.026, r2=0.026, segs=8, cap_ends=True)

    finalize_bmesh(bm_carved, "CarvedBrackets", mats["carved"], smooth=True)


# =============================================================================
# 5. Sweeping Hexagonal Roof, Finer Barrel Tiles, Smooth Hip Ridges & Rafters
# =============================================================================
def build_roof_deck_and_soffit(mats):
    bm_deck = bmesh.new()
    bm_soffit = bmesh.new()

    nu = 18
    nv = 18
    deck_thick = 0.072

    for f_idx in range(6):
        rz = face_rot_z(f_idx)
        grid_top = []
        grid_bot = []
        for iv in range(nv + 1):
            v = iv / nv
            row_t = []
            row_b = []
            for iu in range(nu + 1):
                u = -1.0 + 2.0 * (iu / nu)
                pt = roof_surface_local(u, v)
                n = roof_normal_local(u, v)
                pb = pt - n * deck_thick
                # Slight recess of deck relative to tile bottoms so tiles stand cleanly proud
                row_t.append(bm_deck.verts.new(xform_local_to_world(pt - n * 0.008, rz)))
                row_b.append(bm_soffit.verts.new(xform_local_to_world(pb, rz)))
            grid_top.append(row_t)
            grid_bot.append(row_b)

        for iv in range(nv):
            for iu in range(nu):
                bm_deck.faces.new([
                    grid_top[iv][iu],
                    grid_top[iv][iu + 1],
                    grid_top[iv + 1][iu + 1],
                    grid_top[iv + 1][iu],
                ])
                bm_soffit.faces.new([
                    grid_bot[iv][iu],
                    grid_bot[iv + 1][iu],
                    grid_bot[iv + 1][iu + 1],
                    grid_bot[iv][iu + 1],
                ])

        # Fascia strip closing the front eave edge (tucked slightly under tiles so no red peeks through)
        edge_t = []
        edge_b = []
        for iu in range(nu + 1):
            u = -1.0 + 2.0 * (iu / nu)
            pt = roof_surface_local(u, 1.0)
            n = roof_normal_local(u, 1.0)
            edge_t.append(bm_soffit.verts.new(xform_local_to_world(pt - n * 0.022, rz)))
            edge_b.append(bm_soffit.verts.new(xform_local_to_world(pt - n * deck_thick, rz)))
        for iu in range(nu):
            bm_soffit.faces.new([edge_t[iu], edge_b[iu], edge_b[iu + 1], edge_t[iu + 1]])

    finalize_bmesh(bm_deck, "RoofDeck", mats["tile"], smooth=True)
    finalize_bmesh(bm_soffit, "RoofSoffit", mats["soffit"], smooth=True)


def add_barrel_tile_strip(bm, rz, x_center, spacing=0.148, r_tile=0.044):
    """Add one raised semi-cylindrical barrel tile row (tongwa) parallel to center-line,
    ending cleanly in a round wadang end-cap at the eave."""
    y_min = max(D_ROOF_TOP + 0.015, (abs(x_center) + 0.042) / TAN30)
    y_max = D_EAVE_MID + 0.018
    if y_min >= y_max - 0.05:
        return

    n_len = max(8, int((y_max - y_min) / 0.10) + 1)
    n_arc = 9

    rings = []
    for il in range(n_len + 1):
        y = y_min + (y_max - y_min) * (il / n_len)
        v = max(0.0, min(1.0, (y - D_ROOF_TOP) / (D_EAVE_MID - D_ROOF_TOP)))
        half_w = y * TAN30
        u = max(-0.985, min(0.985, x_center / max(1e-5, half_w)))
        p = roof_surface_local(u, v)
        n = roof_normal_local(u, v)

        tx = Vector((1.0, 0.0, 0.0))
        tx = (tx - n * tx.dot(n)).normalized()

        # Subtle crisp ceramic tile overlap course ripple
        phase = ((y - y_min) / 0.175) % 1.0
        bump_h = 0.008 * (1.0 - phase) if il < n_len else 0.010
        rad = r_tile * (0.90 + 0.10 * v)

        ring = []
        for ia in range(n_arc + 1):
            theta = math.pi * (ia / n_arc)
            offset = tx * (rad * math.cos(theta)) + n * (rad * 0.96 * math.sin(theta) + bump_h)
            ring.append(bm.verts.new(xform_local_to_world(p + offset, rz)))
        rings.append(ring)

    for il in range(n_len):
        r0 = rings[il]
        r1 = rings[il + 1]
        for ia in range(n_arc):
            bm.faces.new([r0[ia], r1[ia], r1[ia + 1], r0[ia + 1]])

    # End-cap round disc (wadang) facing outward at the eave
    half_w_end = D_EAVE_MID * TAN30
    u_end = max(-0.97, min(0.97, x_center / half_w_end))
    p_end = roof_surface_local(u_end, 1.0)
    n_end = roof_normal_local(u_end, 1.0)
    p_prev = roof_surface_local(u_end, 0.94)
    fwd = (p_end - p_prev).normalized()
    cap_c = p_end + n_end * (r_tile * 0.44)
    cap_w1 = xform_local_to_world(cap_c - fwd * 0.016, rz)
    cap_w2 = xform_local_to_world(cap_c + fwd * 0.042, rz)
    add_cylinder_between(bm, cap_w1, cap_w2, r1=r_tile * 1.12, r2=r_tile * 1.12, segs=14, cap_ends=True)
    cap_w3 = xform_local_to_world(cap_c + fwd * 0.056, rz)
    add_cylinder_between(bm, cap_w2, cap_w3, r1=r_tile * 0.62, r2=r_tile * 0.46, segs=12, cap_ends=True)


def add_drip_tile_between(bm, rz, x_center, spacing=0.148):
    half_w_end = D_EAVE_MID * TAN30
    if abs(x_center) > half_w_end - 0.10:
        return
    u = max(-0.97, min(0.97, x_center / half_w_end))
    p = roof_surface_local(u, 1.0)
    n = roof_normal_local(u, 1.0)
    p_prev = roof_surface_local(u, 0.94)
    fwd = (p - p_prev).normalized()
    tx = (Vector((1.0, 0.0, 0.0)) - n * Vector((1.0, 0.0, 0.0)).dot(n)).normalized()

    hw = spacing * 0.34
    thick = 0.020
    drop = 0.052

    pts_f = [
        p - tx * hw + n * 0.014 + fwd * 0.01,
        p + tx * hw + n * 0.014 + fwd * 0.01,
        p + fwd * 0.042 - Vector((0, 0, drop)),
    ]
    front_v = [bm.verts.new(xform_local_to_world(pt, rz)) for pt in pts_f]
    back_v = [bm.verts.new(xform_local_to_world(pt - fwd * thick, rz)) for pt in pts_f]
    bm.faces.new(front_v)
    bm.faces.new(back_v[::-1])
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new([front_v[i], back_v[i], back_v[j], front_v[j]])


def add_hip_ridge(bm, f_idx):
    """Single smooth continuous lofted tube along each hip ridge,
    tapering gently toward the corner eave and curving smoothly up-and-out
    into an upturned tip (~0.25 length, ~0.20 rise)."""
    rz = face_rot_z(f_idx)
    n_main = 28
    n_tip = 14
    n_circ = 18

    # Sample smooth spine along roof hip edge u=+1
    spine = []
    for i in range(n_main + 1):
        v = i / n_main
        p_loc = roof_surface_local(1.0, v)
        n_loc = roof_normal_local(1.0, v)
        # Smooth radius ~0.10 at peak tapering slightly to ~0.072 at corner
        rad = 0.098 - 0.026 * (v ** 1.15)
        # Lift center slightly above roof deck so ridge rests firmly on tiles
        p_center = p_loc + n_loc * (rad * 0.52)
        spine.append((xform_local_to_world(p_center, rz), rad))

    # Smooth tangent direction at corner eave (horizontal outward)
    p_eave_loc = roof_surface_local(1.0, 1.0)
    p_prev_loc = roof_surface_local(1.0, 0.90)
    n_eave_loc = roof_normal_local(1.0, 1.0)
    rad_eave = 0.072
    p0_loc = p_eave_loc + n_eave_loc * (rad_eave * 0.52)

    horiz_dir = Vector((p_eave_loc.x - p_prev_loc.x, p_eave_loc.y - p_prev_loc.y, 0.0)).normalized()
    # End slope tangent continuing cleanly into upturned horn
    slope_dir = (p_eave_loc - p_prev_loc).normalized()
    # Cubic Bezier control points for smooth ~0.25 length, ~0.20 rise upturned tip
    cp0 = p0_loc
    cp1 = p0_loc + slope_dir * 0.10 + horiz_dir * 0.02
    cp2 = p0_loc + horiz_dir * 0.20 + Vector((0.0, 0.0, 0.08))
    cp3 = p0_loc + horiz_dir * 0.25 + Vector((0.0, 0.0, 0.20))

    for i in range(1, n_tip + 1):
        s = i / n_tip
        u = 1.0 - s
        p_loc = (u ** 3) * cp0 + 3.0 * (u ** 2) * s * cp1 + 3.0 * u * (s ** 2) * cp2 + (s ** 3) * cp3
        rad = rad_eave * (1.0 - 0.72 * (s ** 0.92))
        spine.append((xform_local_to_world(p_loc, rz), rad))

    # Loft smooth circular/slightly oval cross-section along spine
    rings = []
    n_total = len(spine) - 1
    for i, (pw, rad) in enumerate(spine):
        if i == 0:
            tang = (spine[1][0] - pw).normalized()
        elif i == n_total:
            tang = (pw - spine[i - 1][0]).normalized()
        else:
            tang = (spine[i + 1][0] - spine[i - 1][0]).normalized()
        up_ref = Vector((0.0, 0.0, 1.0))
        right = tang.cross(up_ref).normalized()
        up = right.cross(tang).normalized()
        if up.z < 0.0:
            up = -up

        ring = []
        for j in range(n_circ):
            ang = 2.0 * math.pi * (j / n_circ)
            # Slightly taller than wide (oval ridge profile, smooth everywhere)
            rx = rad * 0.92 * math.cos(ang)
            ry = rad * 1.12 * math.sin(ang)
            ring.append(bm.verts.new(pw + right * rx + up * ry))
        rings.append(ring)

    for i in range(n_total):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_circ):
            jn = (j + 1) % n_circ
            bm.faces.new([r0[j], r1[j], r1[jn], r0[jn]])

    # Cap apex end cleanly and give tip end a smooth rounded cap point
    bm.faces.new(rings[0][::-1])
    tip_pt, tip_rad = spine[-1]
    tip_tang = (spine[-1][0] - spine[-2][0]).normalized()
    tip_apex = bm.verts.new(tip_pt + tip_tang * (tip_rad * 0.85))
    last_ring = rings[-1]
    for j in range(n_circ):
        jn = (j + 1) % n_circ
        bm.faces.new([last_ring[j], last_ring[jn], tip_apex])


def build_roof(mats):
    build_roof_deck_and_soffit(mats)

    bm_tiles = bmesh.new()
    bm_rafters = bmesh.new()

    # Finer, denser corduroy ribs (~12-15 visible narrow barrel ribs per facet)
    spacing = 0.140
    r_tile = 0.044

    for f_idx in range(6):
        rz = face_rot_z(f_idx)
        for i in range(-7, 8):
            xc = i * spacing
            add_barrel_tile_strip(bm_tiles, rz, xc, spacing=spacing, r_tile=r_tile)

        for i in range(-7, 7):
            xc = (i + 0.5) * spacing
            add_drip_tile_between(bm_tiles, rz, xc, spacing=spacing)

        # Exposed round red-lacquered rafters tucked cleanly underneath roof soffit
        for i in range(-7, 8):
            xc = i * spacing
            half_w_end = D_EAVE_MID * TAN30
            if abs(xc) > half_w_end - 0.14:
                continue
            u_end = max(-0.95, min(0.95, xc / half_w_end))
            p_end = roof_surface_local(u_end, 0.96)
            p_in = roof_surface_local(u_end * 0.72, 0.58)
            n_end = roof_normal_local(u_end, 0.96)
            n_in = roof_normal_local(u_end * 0.72, 0.58)
            p1 = xform_local_to_world(p_in - n_in * 0.112, rz)
            p2 = xform_local_to_world(p_end - n_end * 0.102, rz)
            add_cylinder_between(bm_rafters, p1, p2, r1=0.028, r2=0.026, segs=10, cap_ends=True)

        # Smooth continuous lofted hip ridge + upturned tip
        add_hip_ridge(bm_tiles, f_idx)

    finalize_bmesh(bm_tiles, "RoofTilesAndRidges", mats["tile"], smooth=True)
    finalize_bmesh(bm_rafters, "Rafters", mats["red"], smooth=True)


# =============================================================================
# 6. Grey Stone Apex Finial (Baoding)
# =============================================================================
def build_finial(mats):
    bm = bmesh.new()
    build_hex_prism(bm, 0.245, Z_ROOF_PEAK - 0.08, Z_ROOF_PEAK + 0.09, bevel_offset=0.020, bevel_segs=2)

    z0 = Z_ROOF_PEAK + 0.08
    profile = [
        (0.215, z0 + 0.00),
        (0.215, z0 + 0.04),
        (0.178, z0 + 0.07),
        (0.148, z0 + 0.10),
        (0.184, z0 + 0.13),
        (0.188, z0 + 0.16),
        (0.148, z0 + 0.19),
        (0.125, z0 + 0.23),
        (0.156, z0 + 0.27),
        (0.152, z0 + 0.30),
        (0.114, z0 + 0.34),
        (0.106, z0 + 0.38),
        (0.124, z0 + 0.43),
        (0.120, z0 + 0.48),
        (0.094, z0 + 0.55),
        (0.070, z0 + 0.64),
        (0.046, z0 + 0.72),
        (0.026, z0 + 0.79),
        (0.011, z0 + 0.84),
        (0.002, z0 + 0.86),
    ]
    add_revolved_profile(bm, profile, center_xy=(0.0, 0.0), segs=40)
    finalize_bmesh(bm, "Finial", mats["finial"], smooth=True)


# =============================================================================
# 7. Studio Lighting, World Backdrop, Shadow Catcher & Camera
# =============================================================================
def setup_world_and_studio(mats):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.245, 0.245, 0.245, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0

    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs["Color"].default_value = (0.16, 0.165, 0.175, 1.0)
    bg_env.inputs["Strength"].default_value = 0.85

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "GroundShadowCatcher"
    ground.data.materials.append(mats["ground"])
    try:
        ground.is_shadow_catcher = True
    except Exception:
        pass
    for c in list(ground.users_collection):
        c.objects.unlink(ground)
    COL_STUDIO.objects.link(ground)

    def add_area_light(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name=name, type='AREA')
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        COL_STUDIO.objects.link(lobj)
        lobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        return lobj

    add_area_light("KeyLight", (-6.2, -5.8, 7.6), (0.0, 0.0, 2.2), 1450.0, 4.8, (1.0, 0.965, 0.92))
    add_area_light("FillLight", (7.0, -4.5, 4.2), (0.0, 0.0, 2.0), 420.0, 6.0, (0.90, 0.94, 1.0))
    add_area_light("RimLight", (4.5, 6.8, 7.0), (0.0, 0.0, 3.0), 560.0, 4.5, (0.96, 0.97, 1.0))

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 60.0
    cam_data.sensor_width = 36.0
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    COL_STUDIO.objects.link(cam_obj)
    cam_loc = Vector((0.0, -11.55, 2.55))
    cam_target = Vector((0.0, 0.0, 2.52))
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (cam_target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj


# =============================================================================
# Build Everything
# =============================================================================
mats = create_materials()
build_stone_platform(mats)
build_columns(mats)
build_railings_and_friezes(mats)
build_upper_woodwork(mats)
build_roof(mats)
build_finial(mats)
setup_world_and_studio(mats)


# =============================================================================
# Render Settings, Save & Render
# =============================================================================
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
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
scene.view_settings.exposure = 0.0

out_dir = "D:/repos/modelingtest/helium"
try:
    os.makedirs(out_dir, exist_ok=True)
except Exception:
    pass

bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/helium/pavilion.blend")
scene.render.filepath = "D:/repos/modelingtest/helium/render.png"
bpy.ops.render.render(write_still=True)
```