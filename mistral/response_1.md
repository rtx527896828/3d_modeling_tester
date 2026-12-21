I’ll build the hexagonal stone base, lacquered joinery and fretwork, then add the curved tiled roof, swept hips, carved brackets and finial before rendering in a soft grey studio setup.

```python
import bpy
import bmesh
import math
import random
import os
from math import sin, cos, pi, atan2
from mathutils import Vector, Quaternion

random.seed(42)

# -----------------------------------------------------------------------------
# Scene and constants
# -----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

pavilion_collection = bpy.data.collections.new("Pavilion")
scene.collection.children.link(pavilion_collection)
studio_collection = bpy.data.collections.new("Studio")
scene.collection.children.link(studio_collection)
CURRENT_COL = pavilion_collection

Z = Vector((0.0, 0.0, 1.0))
COL_R = 1.65
R_ROOF = 2.55
Z_EAVE = 3.42
Z_APEX = 4.90
CORNER_LIFT = 0.32
GROUND_Z = -0.012

BLEND_PATH = "D:/repos/modelingtest/mistral/pavilion.blend"
RENDER_PATH = "D:/repos/modelingtest/mistral/render.png"

col_xy = [
    Vector((COL_R * cos(2.0 * pi * k / 6.0),
            COL_R * sin(2.0 * pi * k / 6.0), 0.0))
    for k in range(6)
]
roof_V = [
    Vector((R_ROOF * cos(2.0 * pi * k / 6.0),
            R_ROOF * sin(2.0 * pi * k / 6.0), 0.0))
    for k in range(6)
]
face_out = []
for k in range(6):
    mid = (roof_V[k] + roof_V[(k + 1) % 6]) * 0.5
    face_out.append(Vector((mid.x, mid.y, 0.0)).normalized())


# -----------------------------------------------------------------------------
# Procedural materials
# -----------------------------------------------------------------------------
def srgb_channel(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(r, g, b):
    return (srgb_channel(r), srgb_channel(g), srgb_channel(b), 1.0)


def make_material(name, base, roughness, noise_scale=5.0,
                  bump_strength=0.12, bump_distance=0.01,
                  metallic=0.0, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = base
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (650, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.location = (350, 0)
    bs.inputs["Base Color"].default_value = base
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bs.inputs:
        bs.inputs["Coat Roughness"].default_value = 0.28
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexCoord")
    tex.location = (-850, 0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-650, 0)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 3.0
    if "Roughness" in noise.inputs:
        noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-380, 170)
    dark = tuple(max(0.0, min(1.0, c * 0.78)) for c in base[:3]) + (1.0,)
    light = tuple(max(0.0, min(1.0, c * 1.12)) for c in base[:3]) + (1.0,)
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = light
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (80, -170)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = bump_distance
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


RED = make_material("Deep vermilion lacquer", rgba(0.55, 0.10, 0.06),
                    0.40, 5.0, 0.12, 0.008, coat=0.22)
RED_DARK = make_material("Dark red lacquer and soffit", rgba(0.40, 0.065, 0.035),
                         0.46, 6.0, 0.13, 0.008, coat=0.12)
BROWN = make_material("Carved brown ochre wood", rgba(0.35, 0.22, 0.10),
                      0.52, 8.0, 0.18, 0.012, coat=0.05)
GOLD_WOOD = make_material("Worn golden carving edges", rgba(0.42, 0.29, 0.13),
                          0.48, 9.0, 0.13, 0.008, metallic=0.12, coat=0.05)
STONE = make_material("Warm grey granite", rgba(0.62, 0.60, 0.57),
                      0.86, 9.0, 0.22, 0.025)
STONE_LIGHT = make_material("Light granite edges", rgba(0.68, 0.66, 0.62),
                            0.84, 10.0, 0.18, 0.018)
STONE_SEAM = make_material("Subtle stone joints", rgba(0.48, 0.47, 0.45),
                           0.92, 12.0, 0.08, 0.006)
TILE = make_material("Blue grey ceramic tile", rgba(0.42, 0.45, 0.48),
                     0.60, 12.0, 0.16, 0.012, coat=0.08)
TILE_ALT = make_material("Slightly varied ceramic tile", rgba(0.44, 0.47, 0.50),
                         0.61, 13.0, 0.15, 0.012, coat=0.07)
TILE_LIGHT = make_material("Tile edges and drip caps", rgba(0.48, 0.51, 0.54),
                           0.58, 14.0, 0.12, 0.009, coat=0.08)
TILE_DARK = make_material("Tile grooves and ridge shadows", rgba(0.31, 0.34, 0.37),
                          0.66, 12.0, 0.14, 0.010)
FINIAL = make_material("Grey stone finial", rgba(0.50, 0.50, 0.50),
                       0.78, 10.0, 0.16, 0.014)
FINIAL_LIGHT = make_material("Finial moulding highlights", rgba(0.58, 0.58, 0.57),
                             0.76, 11.0, 0.13, 0.010)
WOOD_END = make_material("Exposed rafter end grain", rgba(0.30, 0.17, 0.08),
                         0.72, 15.0, 0.16, 0.008)
COVE = make_material("Neutral grey studio cyclorama", rgba(0.50, 0.50, 0.50),
                     0.92, 2.5, 0.025, 0.002)
for node in COVE.node_tree.nodes:
    if node.type == "BSDF_PRINCIPLED":
        if "Emission Color" in node.inputs:
            node.inputs["Emission Color"].default_value = rgba(0.50, 0.50, 0.50)
        if "Emission Strength" in node.inputs:
            node.inputs["Emission Strength"].default_value = 0.18


# -----------------------------------------------------------------------------
# Mesh helpers
# -----------------------------------------------------------------------------
def mesh_obj(name, verts, faces, mat=None, smooth=False, recalc=False):
    me = bpy.data.meshes.new(name + " Mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    if recalc and len(me.polygons):
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
    ob = bpy.data.objects.new(name, me)
    CURRENT_COL.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return ob


def add_bevel(ob, width, segments=2):
    if ob is None or width <= 0.0:
        return
    try:
        mod = ob.modifiers.new("Soft handcrafted edges", "BEVEL")
        mod.width = width
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = 0.50
    except Exception:
        pass


def box(name, center, size, mat, rot=None, bevel=0.0):
    sx, sy, sz = (size[0] * 0.5, size[1] * 0.5, size[2] * 0.5)
    verts = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7)
    ]
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    ob.location = Vector(center)
    if isinstance(rot, Quaternion):
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = rot
    elif rot is not None:
        ob.rotation_euler = rot
    add_bevel(ob, bevel)
    return ob


def beam(name, a, b, width, depth, mat, bevel=0.0):
    a = Vector(a)
    b = Vector(b)
    d = b - a
    length = d.length
    if length < 1.0e-8:
        return None
    q = d.normalized().to_track_quat("Z", "Y")
    return box(name, (a + b) * 0.5, (width, depth, length), mat, q, bevel)


def edge_beam(name, a, b, z, thickness, height, mat, bevel=0.0):
    a = Vector(a)
    b = Vector(b)
    d = b - a
    length = d.length
    if length < 1.0e-8:
        return None
    center = Vector(((a.x + b.x) * 0.5, (a.y + b.y) * 0.5, z))
    return box(name, center, (length, thickness, height), mat,
               (0.0, 0.0, atan2(d.y, d.x)), bevel)


def cylinder(name, center, radius, depth, mat, vertices=24,
             axis=(0.0, 0.0, 1.0), radius_top=None, bevel=0.0):
    r2 = radius if radius_top is None else radius_top
    verts = []
    for r, z in ((radius, -depth * 0.5), (r2, depth * 0.5)):
        for j in range(vertices):
            ang = 2.0 * pi * j / vertices
            verts.append((r * cos(ang), r * sin(ang), z))
    faces = []
    for j in range(vertices):
        jn = (j + 1) % vertices
        faces.append((j, jn, vertices + jn, vertices + j))
    faces.append(tuple(reversed(range(vertices))))
    faces.append(tuple(range(vertices, 2 * vertices)))
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    for i, poly in enumerate(ob.data.polygons):
        poly.use_smooth = i < vertices
    ob.location = Vector(center)
    axis = Vector(axis)
    if axis.length < 1.0e-8:
        axis = Z.copy()
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = axis.normalized().to_track_quat("Z", "Y")
    add_bevel(ob, bevel)
    return ob


def lathe(name, profile, mat, segments=40):
    # Profile is a bottom-to-top sequence of (radius, z).
    verts = []
    for r, z in profile:
        for j in range(segments):
            ang = 2.0 * pi * j / segments
            verts.append((r * cos(ang), r * sin(ang), z))
    faces = []
    rows = len(profile)
    for i in range(rows - 1):
        for j in range(segments):
            jn = (j + 1) % segments
            faces.append((i * segments + j, i * segments + jn,
                          (i + 1) * segments + jn, (i + 1) * segments + j))
    faces.append(tuple(reversed(range(segments))))
    faces.append(tuple(range((rows - 1) * segments, rows * segments)))
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    for i, poly in enumerate(ob.data.polygons):
        poly.use_smooth = i < (rows - 1) * segments
    return ob


def hex_point(radius, k, u):
    a = Vector((radius * cos(2.0 * pi * k / 6.0),
                radius * sin(2.0 * pi * k / 6.0), 0.0))
    b = Vector((radius * cos(2.0 * pi * (k + 1) / 6.0),
                radius * sin(2.0 * pi * (k + 1) / 6.0), 0.0))
    return a.lerp(b, u)


def hex_tier(name, profile, mat, bevel=0.0):
    # Profile is a bottom-to-top sequence of (z, radius).
    verts = []
    for z, r in profile:
        for j in range(6):
            ang = 2.0 * pi * j / 6.0
            verts.append((r * cos(ang), r * sin(ang), z))
    faces = []
    rows = len(profile)
    for i in range(rows - 1):
        for j in range(6):
            jn = (j + 1) % 6
            faces.append((i * 6 + j, i * 6 + jn,
                          (i + 1) * 6 + jn, (i + 1) * 6 + j))
    faces.append(tuple(reversed(range(6))))
    faces.append(tuple(range((rows - 1) * 6, rows * 6)))
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    add_bevel(ob, bevel)
    return ob


def tube(name, points, radius, mat, sides=8):
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return None
    if isinstance(radius, (int, float)):
        radii = [float(radius)] * len(pts)
    else:
        radii = list(radius)
    verts = []
    for i, p in enumerate(pts):
        if i == 0:
            tangent = pts[1] - pts[0]
        elif i == len(pts) - 1:
            tangent = pts[-1] - pts[-2]
        else:
            tangent = pts[i + 1] - pts[i - 1]
        if tangent.length < 1.0e-8:
            tangent = Z.copy()
        tangent.normalize()
        ref = Z if abs(tangent.dot(Z)) < 0.92 else Vector((0.0, 1.0, 0.0))
        side = tangent.cross(ref)
        if side.length < 1.0e-8:
            side = tangent.cross(Vector((1.0, 0.0, 0.0)))
        side.normalize()
        up = side.cross(tangent).normalized()
        r = max(0.001, radii[i])
        for j in range(sides):
            ang = 2.0 * pi * j / sides
            verts.append(p + r * (cos(ang) * side + sin(ang) * up))
    faces = []
    for i in range(len(pts) - 1):
        for j in range(sides):
            jn = (j + 1) % sides
            faces.append((i * sides + j, i * sides + jn,
                          (i + 1) * sides + jn, (i + 1) * sides + j))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple(range((len(pts) - 1) * sides, len(pts) * sides)))
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    for i, poly in enumerate(ob.data.polygons):
        poly.use_smooth = i < (len(pts) - 1) * sides
    return ob


def torus(name, center, major_radius, minor_radius, mat,
          major_segments=48, minor_segments=8):
    center = Vector(center)
    verts = []
    for i in range(major_segments):
        u = 2.0 * pi * i / major_segments
        for j in range(minor_segments):
            v = 2.0 * pi * j / minor_segments
            r = major_radius + minor_radius * cos(v)
            verts.append(center + Vector((r * cos(u), r * sin(u),
                                          minor_radius * sin(v))))
    faces = []
    for i in range(major_segments):
        for j in range(minor_segments):
            faces.append((i * minor_segments + j,
                          ((i + 1) % major_segments) * minor_segments + j,
                          ((i + 1) % major_segments) * minor_segments + (j + 1) % minor_segments,
                          i * minor_segments + (j + 1) % minor_segments))
    return mesh_obj(name, verts, faces, mat, smooth=True, recalc=True)


def extrude_profile(name, origin, axis_u, axis_v, normal, coords,
                    thickness, mat, bevel=0.0):
    origin = Vector(origin)
    u = Vector(axis_u).normalized()
    v = Vector(axis_v).normalized()
    n = Vector(normal).normalized()
    count = len(coords)
    verts = []
    for sign in (-1.0, 1.0):
        for x, y in coords:
            verts.append(origin + u * x + v * y + n * (sign * thickness * 0.5))
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, j, count + j, count + i))
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    add_bevel(ob, bevel)
    return ob


def curved_band(name, points, outward, height, thickness, mat):
    outward = Vector((outward.x, outward.y, 0.0)).normalized()
    verts = []
    for p in points:
        p = Vector(p)
        verts.extend([
            p - Z * (height * 0.5) - outward * (thickness * 0.5),
            p - Z * (height * 0.5) + outward * (thickness * 0.5),
            p + Z * (height * 0.5) + outward * (thickness * 0.5),
            p + Z * (height * 0.5) - outward * (thickness * 0.5)
        ])
    faces = []
    for i in range(len(points) - 1):
        for j in range(4):
            jn = (j + 1) % 4
            faces.append((4 * i + j, 4 * i + jn,
                          4 * (i + 1) + jn, 4 * (i + 1) + j))
    faces.append((3, 2, 1, 0))
    faces.append(tuple(range(4 * (len(points) - 1), 4 * len(points))))
    ob = mesh_obj(name, verts, faces, mat, recalc=True)
    add_bevel(ob, 0.004, 2)
    return ob


# -----------------------------------------------------------------------------
# Stone platform
# -----------------------------------------------------------------------------
hex_tier("Lower chamfered granite step",
         [(0.000, 2.08), (0.035, 2.16),
          (0.145, 2.16), (0.205, 2.10)], STONE, 0.010)
hex_tier("Upper granite slab",
         [(0.205, 1.94), (0.235, 2.02),
          (0.325, 2.02), (0.385, 1.95)], STONE, 0.009)
hex_tier("Hexagonal stone floor",
         [(0.385, 1.90), (0.410, 1.90)], STONE_LIGHT, 0.006)

for k in range(6):
    p = hex_point(2.16, k, 0.5)
    out = Vector((p.x, p.y, 0.0)).normalized()
    cylinder("Lower riser block joint", Vector((p.x, p.y, 0.092)) + out * 0.004,
             0.0045, 0.100, STONE_SEAM, vertices=6)
    p = hex_point(2.02, k, 0.5)
    out = Vector((p.x, p.y, 0.0)).normalized()
    cylinder("Upper riser block joint", Vector((p.x, p.y, 0.280)) + out * 0.004,
             0.0040, 0.080, STONE_SEAM, vertices=6)
    end = hex_point(1.88, k, 0.0)
    tube("Floor slab radial joint",
         [Vector((0.0, 0.0, 0.413)), Vector((end.x, end.y, 0.413))],
         0.0032, STONE_SEAM, sides=6)


# -----------------------------------------------------------------------------
# Columns and stone plinths
# -----------------------------------------------------------------------------
for k, p in enumerate(col_xy):
    ang = 2.0 * pi * k / 6.0
    cylinder("Round granite column plinth", p + Z * 0.450,
             0.170, 0.080, STONE, vertices=32, bevel=0.010)
    cylinder("Upper plinth moulding", p + Z * 0.492,
             0.145, 0.034, STONE_LIGHT, vertices=32, bevel=0.006)
    column = lathe("Tapered vermilion column %d" % (k + 1),
                   [(0.115, 0.490), (0.118, 0.540), (0.112, 0.700),
                    (0.098, 2.950), (0.105, 3.120), (0.105, 3.160)],
                   RED, segments=32)
    column.location = p
    torus("Column foot lacquer ring", p + Z * 0.535,
          0.115, 0.010, RED_DARK, 32, 6)
    cylinder("Column capital collar", p + Z * 3.150,
             0.135, 0.100, RED, vertices=32, bevel=0.008)
    box("Column square abacus", p + Z * 3.220,
        (0.30, 0.30, 0.08), RED, (0.0, 0.0, ang), 0.010)


# -----------------------------------------------------------------------------
# Fretwork helpers and upper woodwork
# -----------------------------------------------------------------------------
MEANDER = [
    (0.00, 0.00), (1.00, 0.00), (1.00, 1.00), (0.00, 1.00),
    (0.00, 0.25), (0.75, 0.25), (0.75, 0.72),
    (0.25, 0.72), (0.25, 0.50), (0.55, 0.50)
]


def add_fret_panel(name, a, b, s0, s1, z0, z1, modules,
                   bar, frame, mat):
    a = Vector(a)
    b = Vector(b)
    edge = b - a
    u = edge.normalized()
    normal = u.cross(Z).normalized()

    def p(s, z):
        return Vector((a.x, a.y, 0.0)) + u * s + Z * z

    beam(name + " lower frame", p(s0, z0), p(s1, z0), frame, frame, mat)
    beam(name + " upper frame", p(s0, z1), p(s1, z1), frame, frame, mat)
    beam(name + " left frame", p(s0, z0), p(s0, z1), frame, frame, mat)
    beam(name + " right frame", p(s1, z0), p(s1, z1), frame, frame, mat)

    width = (s1 - s0) / modules
    height = z1 - z0
    for m in range(modules):
        sm = s0 + m * width
        pts = [p(sm + x * width, z0 + y * height) for x, y in MEANDER]
        for j in range(len(pts) - 1):
            beam(name + " meander %d.%d" % (m, j),
                 pts[j], pts[j + 1], bar, bar, mat)


QUE_TI = [
    (0.00, 0.00), (0.07, 0.00), (0.09, 0.08),
    (0.17, 0.16), (0.36, 0.22), (0.36, 0.30), (0.00, 0.30)
]

for k in range(6):
    a = col_xy[k]
    b = col_xy[(k + 1) % 6]
    edge = b - a
    length = edge.length
    u = edge.normalized()
    normal = u.cross(Z).normalized()

    edge_beam("Main red architrave", a, b, 3.170, 0.15, 0.18, RED, 0.010)
    edge_beam("Lower frieze rail", a, b, 2.740, 0.11, 0.10, RED_DARK, 0.006)
    edge_beam("Upper eave wall plate", a, b, 3.390, 0.10, 0.08, RED_DARK, 0.005)
    add_fret_panel("Upper openwork frieze", a, b, 0.14, length - 0.14,
                   2.80, 3.06, 3, 0.020, 0.032, RED)

    for side in (0, 1):
        origin = a if side == 0 else b
        inward = u if side == 0 else -u
        extrude_profile("Carved que-ti spandrel", origin + Z * 2.43,
                        inward, Z, normal, QUE_TI, 0.075, RED_DARK, 0.005)
        rosette = origin + Z * 2.87 + normal * 0.105
        cylinder("Carved frieze rosette", rosette, 0.052, 0.028,
                 BROWN, vertices=12, axis=normal, bevel=0.003)
        cylinder("Rosette centre", rosette + normal * 0.017,
                 0.025, 0.012, GOLD_WOOD, vertices=12, axis=normal)

        beam("Upper plate end strut", origin + Z * 3.20,
             origin + Z * 3.42, 0.09, 0.09, RED_DARK)

    mid = a + u * (length * 0.5)
    beam("Central carved frieze support", mid + Z * 3.23,
         mid + Z * 3.40, 0.070, 0.070, BROWN)
    beam("Central support cap", mid - u * 0.12 + Z * 3.40,
         mid + u * 0.12 + Z * 3.40, 0.065, 0.065, BROWN)


# Dark carved corner bracket sets with scroll silhouette.
BRACKET_PROFILE = [
    (0.00, 0.00), (0.16, 0.00), (0.18, 0.08),
    (0.34, 0.11), (0.43, 0.22), (0.40, 0.34),
    (0.31, 0.39), (0.25, 0.36), (0.31, 0.30),
    (0.30, 0.24), (0.18, 0.20), (0.10, 0.28),
    (0.08, 0.38), (0.00, 0.38)
]

for k, p in enumerate(col_xy):
    ang = 2.0 * pi * k / 6.0
    radial = Vector((cos(ang), sin(ang), 0.0))
    tangent = Z.cross(radial).normalized()

    box("Carved bracket capital", p + Z * 3.28,
        (0.34, 0.30, 0.14), BROWN, (0.0, 0.0, ang), 0.012)
    beam("Lower transverse bracket arm", p - tangent * 0.28 + Z * 3.31,
         p + tangent * 0.28 + Z * 3.31, 0.10, 0.10, BROWN, 0.006)
    beam("Projecting radial bracket arm", p - radial * 0.12 + Z * 3.37,
         p + radial * 0.48 + Z * 3.42, 0.11, 0.11, BROWN, 0.006)
    beam("Upper transverse bracket arm", p - tangent * 0.34 + Z * 3.43,
         p + tangent * 0.34 + Z * 3.43, 0.085, 0.085, BROWN, 0.005)

    for sign in (-1.0, 1.0):
        box("Bracket arm end block",
            p + tangent * (sign * 0.27) + Z * 3.47,
            (0.13, 0.13, 0.12), BROWN, (0.0, 0.0, ang), 0.008)

    extrude_profile("Dragon scroll corner silhouette", p + Z * 3.18,
                    radial, Z, tangent, BRACKET_PROFILE, 0.13, BROWN, 0.006)

    for sign in (-1.0, 1.0):
        center = p + radial * 0.25 + Z * 3.40 + tangent * (sign * 0.073)
        pts = []
        for i in range(49):
            f = i / 48.0
            a = 4.2 * pi * f
            r = 0.095 * (1.0 - f) + 0.012
            pts.append(center + radial * (r * cos(a)) + Z * (r * sin(a)))
        tube("Carved golden spiral", pts, 0.011, GOLD_WOOD, sides=6)
        cylinder("Scroll dragon eye",
                 p + radial * 0.37 + Z * 3.46 + tangent * (sign * 0.078),
                 0.018, 0.012, GOLD_WOOD, vertices=10, axis=tangent)


# -----------------------------------------------------------------------------
# Low balustrades; front and adjacent entrance bay remain open
# -----------------------------------------------------------------------------
open_bays = {4, 5}
for k in range(6):
    a = col_xy[k]
    b = col_xy[(k + 1) % 6]
    edge = b - a
    length = edge.length
    u = edge.normalized()

    if k in open_bays:
        aa = a + u * 0.12
        bb = b - u * 0.12
        edge_beam("Open entrance stone threshold", aa, bb,
                  0.427, 0.12, 0.035, STONE_LIGHT, 0.004)
        continue

    s0 = 0.17
    s1 = length - 0.17
    aa = a + u * s0
    bb = a + u * s1

    edge_beam("Balustrade handrail", aa, bb, 1.190,
              0.10, 0.09, RED, 0.008)
    edge_beam("Balustrade bottom rail", aa, bb, 0.600,
              0.075, 0.070, RED_DARK, 0.005)
    add_fret_panel("Railing geometric fretwork", a, b, s0, s1,
                   0.690, 1.100, 4, 0.022, 0.030, RED)

    normal = u.cross(Z).normalized()

    def rail_point(s, z):
        return Vector((a.x, a.y, 0.0)) + u * s + Z * z

    for j in range(5):
        s = s0 + (s1 - s0) * j / 4.0
        post = 0.072 if j in (0, 4) else 0.038
        beam("Square balustrade post", rail_point(s, 0.410),
             rail_point(s, 1.200), post, post, RED)


# -----------------------------------------------------------------------------
# Curved hexagonal roof surface
# -----------------------------------------------------------------------------
def roof_point(k, u, t):
    k %= 6
    u = max(0.0, min(1.0, u))
    t = max(0.0, min(1.0, t))
    xy = roof_V[k].lerp(roof_V[(k + 1) % 6], u) * t
    z = (Z_EAVE + (Z_APEX - Z_EAVE) * ((1.0 - t) ** 1.55)
         + CORNER_LIFT * (abs(2.0 * u - 1.0) ** 4.0) * (t ** 3.5))
    return Vector((xy.x, xy.y, z))


def roof_normal(k, u, t):
    u0 = max(0.0, u - 0.001)
    u1 = min(1.0, u + 0.001)
    t0 = max(0.0, t - 0.001)
    t1 = min(1.0, t + 0.001)
    du = roof_point(k, u1, t) - roof_point(k, u0, t)
    dt = roof_point(k, u, t1) - roof_point(k, u, t0)
    n = dt.cross(du)
    if n.length < 1.0e-8:
        return Z.copy()
    return n.normalized()


for k in range(6):
    radial_rows = 20
    across = 18
    verts = [Vector((0.0, 0.0, Z_APEX))]
    faces = []
    rows = []
    for i in range(1, radial_rows + 1):
        t = i / radial_rows
        row = []
        for j in range(across + 1):
            u = j / across
            row.append(len(verts))
            verts.append(roof_point(k, u, t))
        rows.append(row)
    for j in range(across):
        faces.append((0, rows[0][j], rows[0][j + 1]))
    for i in range(radial_rows - 1):
        for j in range(across):
            faces.append((rows[i][j], rows[i + 1][j],
                          rows[i + 1][j + 1], rows[i][j + 1]))

    roof = mesh_obj("Curved tiled roof slope %d" % (k + 1),
                    verts, faces, TILE, smooth=True)
    try:
        solid = roof.modifiers.new("Ceramic roof bed thickness", "SOLIDIFY")
        solid.thickness = 0.050
        solid.offset = -1.0
        solid.use_even_offset = True
    except Exception:
        pass

    underside_verts = [Vector((v.x * 0.998, v.y * 0.998, v.z - 0.085))
                       for v in verts]
    mesh_obj("Red wooden roof soffit %d" % (k + 1),
             underside_verts, faces, RED_DARK, smooth=True)


# Barrel-tile ribs, transverse course joints and round drip tiles.
for k in range(6):
    out = face_out[k]
    for j in range(1, 11):
        u = j / 11.0
        ts = [0.10 + 0.90 * i / 33.0 for i in range(34)]
        radii = [max(0.008, 0.052 * min(1.0, t / 0.52)) for t in ts]
        pts = []
        for t, r in zip(ts, radii):
            p = roof_point(k, u, t)
            n = roof_normal(k, u, t)
            pts.append(p + n * (r * 0.32))
        pts.append(pts[-1] + out * 0.045 - Z * 0.005)
        radii.append(0.052)
        rib_mat = TILE_ALT if j % 3 == 0 else TILE
        tube("Sweeping barrel tile rib", pts, radii, rib_mat, sides=8)

        tangent = (pts[-1] - pts[-2]).normalized()
        cylinder("Round eave drip tile", pts[-1] + tangent * 0.015,
                 0.069, 0.050, TILE_DARK, vertices=12, axis=tangent)
        cylinder("Drip tile circular end cap", pts[-1] + tangent * 0.043,
                 0.056, 0.012, TILE_LIGHT, vertices=12, axis=tangent)

    for t in (0.28, 0.46, 0.64, 0.82):
        pts = []
        for j in range(25):
            u = j / 24.0
            pts.append(roof_point(k, u, t) + roof_normal(k, u, t) * 0.006)
        tube("Fine barrel tile course joint", pts, 0.0075, TILE_DARK, sides=5)


# Eave fascias, exposed rafter ends and supporting rafters.
t_col = COL_R / R_ROOF
for k in range(6):
    out = face_out[k]
    edge_pts = [roof_point(k, j / 24.0, 1.0) for j in range(25)]
    tube("Rounded grey eave tile edge",
         [p + Z * 0.005 for p in edge_pts], 0.052, TILE_DARK, sides=8)
    curved_band("Deep red curved eave fascia",
                [p - Z * 0.130 for p in edge_pts],
                out, 0.14, 0.10, RED_DARK)
    tube("Eave lower carved trim",
         [p - Z * 0.205 for p in edge_pts], 0.018, BROWN, sides=6)

    for j in range(9):
        u = (j + 0.5) / 9.0
        p = roof_point(k, u, 1.0)
        center = p - Z * 0.215 - out * 0.025
        cylinder("Round exposed rafter end", center, 0.036, 0.180,
                 RED_DARK, vertices=10, axis=out)
        cylinder("Rafter end grain disc", center + out * 0.096,
                 0.030, 0.012, WOOD_END, vertices=10, axis=out)

    for u in (0.25, 0.50, 0.75):
        start = roof_point(k, u, t_col) - Z * 0.130
        end = roof_point(k, u, 1.0) - Z * 0.170
        beam("Undereave sloping rafter", start, end,
             0.055, 0.055, RED_DARK)
        beam("Rafter inner supporting strut", start - Z * 0.22, start,
             0.050, 0.050, RED_DARK)

    start = roof_point(k, 0.0, t_col) - Z * 0.130
    end = roof_point(k, 0.0, 1.0) - Z * 0.170
    beam("Hip undereave rafter", start, end, 0.065, 0.065, RED_DARK)
    beam("Hip rafter inner strut", start - Z * 0.22, start,
         0.055, 0.055, RED_DARK)


# Six thick swept hip ridges with upturned tips.
for k in range(6):
    surface_pts = []
    surface_radii = []
    for i in range(31):
        f = i / 30.0
        t = 0.035 + (1.0 - 0.035) * f
        surface_pts.append(roof_point(k, 0.0, t) + Z * 0.045)
        surface_radii.append(0.070 + 0.025 * sin(pi * f))

    corner = roof_point(k, 0.0, 1.0)
    radial = Vector((corner.x, corner.y, 0.0)).normalized()
    extension = [
        corner + Z * 0.045,
        corner + radial * 0.090 + Z * 0.085,
        corner + radial * 0.180 + Z * 0.170,
        corner + radial * 0.250 + Z * 0.270
    ]
    main_pts = surface_pts + extension[1:]
    main_radii = surface_radii + [0.078, 0.052, 0.022]
    tube("Raised sweeping hip ridge", main_pts, main_radii, TILE, sides=12)
    tube("Hip ridge rounded crest",
         [p + Z * 0.065 for p in surface_pts], 0.020, TILE_LIGHT, sides=6)

    cap_center = corner + radial * 0.015 + Z * 0.045
    cylinder("Hip corner round tile medallion", cap_center,
             0.105, 0.070, TILE_DARK, vertices=16, axis=radial)
    cylinder("Hip medallion face", corner + radial * 0.053 + Z * 0.045,
             0.075, 0.012, TILE_LIGHT, vertices=16, axis=radial)


# -----------------------------------------------------------------------------
# Stacked stone finial and pointed teardrop spire
# -----------------------------------------------------------------------------
lathe("Moulded stone baoding finial",
      [(0.200, 4.860), (0.240, 4.900), (0.240, 4.950),
       (0.180, 4.980), (0.180, 5.030), (0.230, 5.060),
       (0.230, 5.100), (0.150, 5.130), (0.150, 5.180),
       (0.190, 5.210), (0.190, 5.250), (0.130, 5.290),
       (0.120, 5.340), (0.160, 5.400), (0.170, 5.480),
       (0.140, 5.580), (0.090, 5.680), (0.035, 5.780),
       (0.005, 5.860)], FINIAL, segments=48)
torus("Finial lower stone ring", (0.0, 0.0, 4.950),
      0.225, 0.018, FINIAL_LIGHT)
torus("Finial middle stone ring", (0.0, 0.0, 5.090),
      0.220, 0.018, FINIAL_LIGHT)
torus("Finial upper stone ring", (0.0, 0.0, 5.240),
      0.180, 0.015, FINIAL_LIGHT)


# -----------------------------------------------------------------------------
# Seamless grey studio, camera and soft lighting
# -----------------------------------------------------------------------------
CURRENT_COL = studio_collection
cam_pos = Vector((-4.6, -14.0, 5.8))
target = Vector((0.0, 0.0, 2.85))
forward = Vector((target.x - cam_pos.x, target.y - cam_pos.y, 0.0)).normalized()
right = forward.cross(Z).normalized()

cove_profile = [(-25.0, GROUND_Z), (-4.0, GROUND_Z), (3.5, GROUND_Z)]
for i in range(1, 17):
    theta = (pi * 0.5) * i / 16.0
    cove_profile.append((3.5 + 3.2 * sin(theta),
                         GROUND_Z + 3.2 * (1.0 - cos(theta))))
cove_profile.append((6.7, 20.0))

verts = []
for d, z in cove_profile:
    for side in (-1.0, 1.0):
        verts.append(forward * d + right * (side * 20.0) + Z * z)
faces = []
for i in range(len(cove_profile) - 1):
    faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
mesh_obj("Seamless neutral grey cyclorama", verts, faces, COVE, smooth=True)

cam_data = bpy.data.cameras.new("Reference matched long lens camera")
cam = bpy.data.objects.new("Reference matched long lens camera", cam_data)
studio_collection.objects.link(cam)
cam.location = cam_pos
cam.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 72.0
cam_data.sensor_width = 36.0
cam_data.clip_start = 0.10
cam_data.clip_end = 200.0
cam_data.dof.use_dof = False
scene.camera = cam


def area_light(name, location, aim, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    studio_collection.objects.link(ob)
    ob.location = Vector(location)
    ob.rotation_euler = (Vector(aim) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    return ob


area_light("Large soft upper left key", (-4.5, -4.0, 8.5),
           (0.0, 0.0, 2.3), 1500.0, 5.0, (1.0, 0.97, 0.93))
area_light("Soft right fill", (5.0, -1.5, 5.5),
           (0.0, 0.0, 2.5), 900.0, 4.0, (0.94, 0.97, 1.0))
area_light("Gentle rear roof rim", (1.0, 5.0, 7.5),
           (0.0, 0.0, 3.0), 1200.0, 3.5, (1.0, 1.0, 1.0))

world = bpy.data.worlds.new("Neutral studio world")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg is not None:
    bg.inputs["Color"].default_value = rgba(0.50, 0.50, 0.50)
    bg.inputs["Strength"].default_value = 0.45
scene.world = world


# -----------------------------------------------------------------------------
# Render, color management and output
# -----------------------------------------------------------------------------
scene.render.engine = "CYCLES"
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
try:
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 4
except Exception:
    pass

scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.film_transparent = False
scene.render.filepath = RENDER_PATH

try:
    scene.view_settings.view_transform = "AgX"
except Exception:
    pass
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
try:
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
except Exception:
    pass

try:
    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
except Exception:
    pass

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
```