```python
import bpy
import bmesh
import math
import random
import os
from math import sin, cos, pi, sqrt, radians
from mathutils import Vector

# ============================================================
# HEXAGONAL CHINESE PAVILION
# Revised material, roof curvature and finial polish pass
# Blender 5.x -- self-contained procedural miniature
# ============================================================

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(42)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True

try:
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass

try:
    scene.cycles.adaptive_threshold = 0.055
    scene.cycles.adaptive_min_samples = 8
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_indirect = 3.5
except Exception:
    pass

scene.render.resolution_x = 768
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False

try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass

try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0

OUTPUT_DIR = "D:/repos/modelingtest/astra"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================
# ARCHITECTURAL DIMENSIONS AND POLISH CONTROLS
# ============================================================

X = Vector((1.0, 0.0, 0.0))
Y = Vector((0.0, 1.0, 0.0))
Z = Vector((0.0, 0.0, 1.0))
O = Vector((0.0, 0.0, 0.0))

TAU = 2.0 * pi
SQ3 = sqrt(3.0)

COLUMN_R = 2.395
PLATFORM_R = 3.045
ROOF_R = 3.535
DECK_Z = 0.475
EAVE_Z = 5.535

# Only the rise above the eave is increased. The eave height,
# corner uplift, overhang and supporting timberwork remain fixed.
ROOF_RISE_SCALE = 1.08
ORIGINAL_ROOF_RISE = 1.965 + 0.250
APEX_DELTA = ORIGINAL_ROOF_RISE * (ROOF_RISE_SCALE - 1.0)

# Uniform enlargement around the foot of the original finial.
FINIAL_SCALE = 1.20
FINIAL_ANCHOR_Z = 7.396

# More pronounced convex cover tiles and recessed channels.
BARREL_HEIGHT = 0.102
BARREL_WIDTH_FACTOR = 0.475
PAN_CURVATURE = 0.042

def radial(a):
    return Vector((cos(a), sin(a), 0.0))

angles = [radians(-120.0 + i * 60.0) for i in range(6)]
directions = [radial(a) for a in angles]
posts = [d * COLUMN_R for d in directions]

def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def lerp(a, b, t):
    return a + (b - a) * t

def srgb_channel(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4

def rgb(c):
    return tuple(srgb_channel(v) for v in c)

def rgba(c):
    return (*rgb(c), 1.0)

def scaled_color(c, factor):
    return tuple(min(1.0, max(0.0, v * factor)) for v in c)

# ============================================================
# PROCEDURAL MATERIALS
# ============================================================

def material(name, color, roughness=0.5, metallic=0.0,
             noise_scale=0.0, variation=0.0, bump=0.0,
             coat=0.0, stretch=None, detail=2.5,
             ior=1.48, rough_variation=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = rgba(color)

    nt = mat.node_tree
    nt.nodes.clear()
    nodes = nt.nodes
    links = nt.links

    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (660, 0)

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (370, 0)
    bsdf.inputs['Base Color'].default_value = rgba(color)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic

    if 'IOR' in bsdf.inputs:
        bsdf.inputs['IOR'].default_value = ior

    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat

    if 'Coat Roughness' in bsdf.inputs:
        bsdf.inputs['Coat Roughness'].default_value = 0.32

    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

    if noise_scale > 0.0:
        texcoord = nodes.new('ShaderNodeTexCoord')
        texcoord.location = (-900, 0)
        vector_socket = texcoord.outputs['Object']

        if stretch is not None:
            mapping = nodes.new('ShaderNodeVectorMath')
            mapping.operation = 'MULTIPLY'
            mapping.location = (-705, 0)
            mapping.inputs[1].default_value = stretch
            links.new(vector_socket, mapping.inputs[0])
            vector_socket = mapping.outputs[0]

        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-480, 0)
        noise.inputs['Scale'].default_value = noise_scale
        noise.inputs['Detail'].default_value = detail
        noise.inputs['Roughness'].default_value = 0.67
        links.new(vector_socket, noise.inputs['Vector'])

        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-185, 140)
        ramp.color_ramp.elements[0].position = 0.23
        ramp.color_ramp.elements[0].color = rgba(
            scaled_color(color, 1.0 - variation)
        )
        ramp.color_ramp.elements[1].position = 0.77
        ramp.color_ramp.elements[1].color = rgba(
            scaled_color(color, 1.0 + variation)
        )

        links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

        if rough_variation > 0.0:
            rough_map = nodes.new('ShaderNodeMapRange')
            rough_map.location = (30, -55)
            rough_map.inputs['From Min'].default_value = 0.20
            rough_map.inputs['From Max'].default_value = 0.80
            rough_map.inputs['To Min'].default_value = max(
                0.0, roughness - rough_variation
            )
            rough_map.inputs['To Max'].default_value = min(
                1.0, roughness + rough_variation
            )

            try:
                rough_map.clamp = True
            except Exception:
                pass

            links.new(noise.outputs['Fac'], rough_map.inputs['Value'])
            links.new(rough_map.outputs['Result'],
                      bsdf.inputs['Roughness'])

        if bump > 0.0:
            bump_node = nodes.new('ShaderNodeBump')
            bump_node.location = (80, -245)
            bump_node.inputs['Strength'].default_value = 0.24
            bump_node.inputs['Distance'].default_value = bump

            links.new(noise.outputs['Fac'], bump_node.inputs['Height'])
            links.new(bump_node.outputs['Normal'], bsdf.inputs['Normal'])

    return mat

# ------------------------------------------------------------
# Deeper crimson lacquer, less orange and less glossy.
# Slightly broken roughness gives the timber a hand-painted finish.
# ------------------------------------------------------------

red = material(
    "Vermilion lacquer | deep crimson main timber",
    (0.535, 0.133, 0.107), 0.450,
    noise_scale=30.0, variation=0.145, bump=0.0035,
    coat=0.105, stretch=(1.0, 1.0, 0.105),
    rough_variation=0.045
)

red_beam = material(
    "Dark crimson lacquer | architraves",
    (0.435, 0.093, 0.078), 0.465,
    noise_scale=22.0, variation=0.125, bump=0.003,
    coat=0.075, stretch=(0.30, 0.30, 1.0),
    rough_variation=0.035
)

red_light = material(
    "Polished cinnabar | raised mouldings",
    (0.565, 0.151, 0.119), 0.420,
    noise_scale=36.0, variation=0.095, bump=0.0018,
    coat=0.125, rough_variation=0.030
)

red_dark = material(
    "Ox-blood lacquer | recessed timber",
    (0.294, 0.055, 0.047), 0.505,
    noise_scale=25.0, variation=0.115, bump=0.002
)

red_fret = material(
    "Fine crimson redwood lattice",
    (0.486, 0.114, 0.092), 0.445,
    noise_scale=40.0, variation=0.095, bump=0.0015,
    coat=0.075, rough_variation=0.030
)

wood_shadow = material(
    "Dark aged timber | soffit",
    (0.202, 0.077, 0.048), 0.69,
    noise_scale=25.0, variation=0.15, bump=0.004
)

# Existing ochre-gold carved wood palette retained.
wood_gold = material(
    "Carved camphor wood | warm ochre",
    (0.395, 0.252, 0.125), 0.49,
    noise_scale=32.0, variation=0.165, bump=0.004
)

wood_gold_light = material(
    "Burnished carved edges",
    (0.528, 0.337, 0.163), 0.43,
    noise_scale=37.0, variation=0.11, bump=0.002
)

wood_gold_dark = material(
    "Aged carved recesses",
    (0.255, 0.139, 0.069), 0.61,
    noise_scale=33.0, variation=0.15, bump=0.003
)

# ------------------------------------------------------------
# Warmer, slightly darker granite.
# ------------------------------------------------------------

stone = material(
    "Warm light granite",
    (0.577, 0.548, 0.502), 0.855,
    noise_scale=67.0, variation=0.145, bump=0.009,
    detail=3.0, ior=1.44, rough_variation=0.035
)

stone_light = material(
    "Worn granite | pale edges",
    (0.613, 0.584, 0.536), 0.83,
    noise_scale=79.0, variation=0.13, bump=0.007,
    ior=1.44
)

stone_mid = material(
    "Granite | secondary blocks",
    (0.541, 0.514, 0.473), 0.87,
    noise_scale=74.0, variation=0.145, bump=0.009,
    ior=1.43
)

stone_dark = material(
    "Granite | recessed courses",
    (0.458, 0.436, 0.403), 0.90,
    noise_scale=68.0, variation=0.145, bump=0.007,
    ior=1.43
)

stone_joint = material(
    "Fine masonry joints",
    (0.264, 0.247, 0.223), 0.94
)

# ------------------------------------------------------------
# Dark slate blue-grey ceramic.
# The recessed pans use a darker clay body than the convex ribs.
# ------------------------------------------------------------

tile_colors = [
    (0.283, 0.311, 0.342),
    (0.302, 0.328, 0.359),
    (0.269, 0.297, 0.329),
    (0.313, 0.339, 0.367),
    (0.291, 0.318, 0.348)
]

tile_mats = [
    material(
        "Slate ceramic | barrel variation %02d" % i,
        c, 0.625 + 0.012 * (i % 3),
        noise_scale=48.0, variation=0.115, bump=0.0042,
        coat=0.018, ior=1.395, rough_variation=0.040
    )
    for i, c in enumerate(tile_colors)
]

pan_mats = [
    material(
        "Slate ceramic | recessed channel %02d" % i,
        scaled_color(c, 0.865), 0.680 + 0.010 * (i % 3),
        noise_scale=52.0, variation=0.115, bump=0.0040,
        coat=0.002, ior=1.375, rough_variation=0.035
    )
    for i, c in enumerate(tile_colors)
]

tile_dark = material(
    "Ceramic | dark shadowed joints",
    (0.152, 0.171, 0.193), 0.775,
    noise_scale=48.0, variation=0.125, bump=0.003,
    ior=1.36
)

tile_edge = material(
    "Ceramic | worn exposed edges",
    (0.351, 0.372, 0.393), 0.655,
    noise_scale=59.0, variation=0.115, bump=0.0035,
    ior=1.395
)

tile_ridge = material(
    "Hip ridges | aged slate ceramic",
    (0.303, 0.322, 0.342), 0.660,
    noise_scale=53.0, variation=0.145, bump=0.005,
    ior=1.40, rough_variation=0.045
)

tile_relief = material(
    "Pressed clay | ornamental relief",
    (0.368, 0.386, 0.401), 0.670,
    noise_scale=62.0, variation=0.115, bump=0.002,
    ior=1.39
)

# ------------------------------------------------------------
# Medium-grey carved stone finial rather than pale limestone.
# ------------------------------------------------------------

finial_stone = material(
    "Baoding | medium grey carved stone",
    (0.321, 0.323, 0.325), 0.745,
    noise_scale=58.0, variation=0.175, bump=0.008,
    ior=1.405, rough_variation=0.040
)

finial_edge = material(
    "Baoding | worn grey moulding",
    (0.366, 0.362, 0.352), 0.710,
    noise_scale=65.0, variation=0.145, bump=0.006,
    ior=1.41, rough_variation=0.035
)

# ============================================================
# COLLECTIONS AND BATCHED MESH BUILDERS
# ============================================================

def collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

C_STONE = collection("01 | Granite foundations")
C_FRAME = collection("02 | Columns and timber frame")
C_RAIL = collection("03 | Balustrades and fretwork")
C_CARVE = collection("04 | Carved brackets and spandrels")
C_SOFFIT = collection("05 | Rafters and soffits")
C_ROOF = collection("06 | Ceramic tiled roof")
C_HIPS = collection("07 | Raised hip ridges")
C_FINIAL = collection("08 | Stone finial")
C_STUDIO = collection("09 | Studio and camera")

class Batch:
    def __init__(self, name, collection, bevel=0.0, segments=2):
        self.name = name
        self.collection = collection
        self.bevel = bevel
        self.segments = segments
        self.verts = []
        self.faces = []
        self.indices = []
        self.smooth = []
        self.mats = []
        self.mat_ids = {}

    def material_id(self, mat):
        if mat not in self.mat_ids:
            self.mat_ids[mat] = len(self.mats)
            self.mats.append(mat)
        return self.mat_ids[mat]

    def vertex(self, p):
        i = len(self.verts)
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return i

    def ring(self, points):
        return [self.vertex(p) for p in points]

    def face(self, indices, mat, smooth=False):
        if len(indices) < 3:
            return

        self.faces.append(tuple(indices))
        self.indices.append(self.material_id(mat))
        self.smooth.append(bool(smooth))

    def connect(self, a, b, mat, smooth=False,
                closed=True, flip=False):
        count = len(a)
        end = count if closed else count - 1

        for i in range(end):
            j = (i + 1) % count
            face = (a[i], a[j], b[j], b[i])

            if flip:
                face = face[::-1]

            self.face(face, mat, smooth)

    def finish(self):
        if not self.verts or not self.faces:
            return None

        mesh = bpy.data.meshes.new(self.name + " Mesh")
        mesh.from_pydata(self.verts, [], self.faces)

        for mat in self.mats:
            mesh.materials.append(mat)

        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()

        obj = bpy.data.objects.new(self.name, mesh)
        self.collection.objects.link(obj)

        if self.bevel > 0.0:
            try:
                mod = obj.modifiers.new("Hand softened edges", 'BEVEL')
                mod.width = self.bevel
                mod.segments = self.segments
                mod.limit_method = 'ANGLE'
                mod.angle_limit = radians(28.0)
                mod.use_clamp_overlap = True

                try:
                    mod.harden_normals = True
                except Exception:
                    pass
            except Exception:
                pass

        return obj

def orthogonal_basis(direction, reference=None):
    d = Vector(direction).normalized()

    if reference is None:
        reference = Z if abs(d.z) < 0.92 else X

    ref = Vector(reference)
    u = ref - d * ref.dot(d)

    if u.length_squared < 1.0e-12:
        ref = X if abs(d.x) < 0.9 else Y
        u = ref - d * ref.dot(d)

    u.normalize()
    v = d.cross(u).normalized()
    return u, v

def beam(batch, a, b, depth, thickness, normal, mat,
         extend=0.0):
    a = Vector(a)
    b = Vector(b)
    d = b - a

    if d.length_squared < 1.0e-12:
        return

    d.normalize()
    u, v = orthogonal_basis(d, normal)
    u *= depth * 0.5
    v *= thickness * 0.5

    a -= d * extend
    b += d * extend

    def section(p):
        return [p - u - v, p + u - v,
                p + u + v, p - u + v]

    ra = batch.ring(section(a))
    rb = batch.ring(section(b))

    batch.face(ra[::-1], mat)
    batch.connect(ra, rb, mat)
    batch.face(rb, mat)

def box(batch, c, ux, uy, sx, sy, sz, mat):
    c = Vector(c)
    ux = Vector(ux).normalized()
    uy = Vector(uy).normalized()

    if ux.cross(uy).dot(Z) < 0.0:
        uy = -uy

    a = ux * (sx * 0.5)
    b = uy * (sy * 0.5)
    k = Z * (sz * 0.5)

    lower = batch.ring([
        c - a - b - k, c + a - b - k,
        c + a + b - k, c - a + b - k
    ])

    upper = batch.ring([
        c - a - b + k, c + a - b + k,
        c + a + b + k, c - a + b + k
    ])

    batch.face(lower[::-1], mat)
    batch.connect(lower, upper, mat)
    batch.face(upper, mat)

def cylinder(batch, a, b, r1, mat, sides=20,
             r2=None, reference=None, smooth=True):
    a = Vector(a)
    b = Vector(b)
    d = b - a

    if d.length_squared < 1.0e-12:
        return

    if r2 is None:
        r2 = r1

    u, v = orthogonal_basis(d, reference)

    circles = [
        u * cos(TAU * i / sides) + v * sin(TAU * i / sides)
        for i in range(sides)
    ]

    lower = batch.ring([a + q * r1 for q in circles])
    upper = batch.ring([b + q * r2 for q in circles])

    batch.face(lower[::-1], mat)
    batch.connect(lower, upper, mat, smooth)
    batch.face(upper, mat)

def lathe(batch, center, profile, mat, sides=40,
          smooth=True, phase=0.0):
    center = Vector(center)

    circle = [
        Vector((cos(phase + TAU * i / sides),
                sin(phase + TAU * i / sides), 0.0))
        for i in range(sides)
    ]

    previous = None

    for radius, height in profile:
        ring = batch.ring([
            center + q * radius + Z * height for q in circle
        ])

        if previous is None:
            batch.face(ring[::-1], mat)
        else:
            batch.connect(previous, ring, mat, smooth)

        previous = ring

    batch.face(previous, mat)

def tube(batch, points, radius, mat, sides=8,
         ref=None, caps=True, smooth=True):
    pts = [Vector(p) for p in points]

    if len(pts) < 2:
        return

    radii = radius if isinstance(radius, (list, tuple)) else None
    prev_ring = None
    prev_u = None

    for i, p in enumerate(pts):
        if i == 0:
            tangent = pts[1] - p
        elif i == len(pts) - 1:
            tangent = p - pts[i - 1]
        else:
            tangent = pts[i + 1] - pts[i - 1]

        if tangent.length_squared < 1.0e-12:
            continue

        tangent.normalize()

        if ref is not None:
            u, v = orthogonal_basis(tangent, ref)
        elif prev_u is not None:
            u, v = orthogonal_basis(tangent, prev_u)
        else:
            u, v = orthogonal_basis(tangent)

        if prev_u is not None and u.dot(prev_u) < 0.0:
            u = -u
            v = -v

        prev_u = u
        r = radii[i] if radii is not None else radius

        ring = batch.ring([
            p + (u * cos(TAU * j / sides) +
                 v * sin(TAU * j / sides)) * r
            for j in range(sides)
        ])

        if prev_ring is None:
            if caps:
                batch.face(ring[::-1], mat)
        else:
            batch.connect(prev_ring, ring, mat, smooth)

        prev_ring = ring

    if prev_ring is not None and caps:
        batch.face(prev_ring, mat)

def torus(batch, center, axis, major, minor, mat,
          major_steps=24, minor_steps=7):
    center = Vector(center)
    axis = Vector(axis).normalized()
    u, v = orthogonal_basis(axis)
    rings = []

    for i in range(major_steps):
        a = TAU * i / major_steps
        outward = u * cos(a) + v * sin(a)
        p = center + outward * major

        ring = batch.ring([
            p + outward * (minor * cos(TAU * j / minor_steps))
              + axis * (minor * sin(TAU * j / minor_steps))
            for j in range(minor_steps)
        ])

        rings.append(ring)

    for i in range(major_steps):
        batch.connect(
            rings[i], rings[(i + 1) % major_steps],
            mat, True, flip=True
        )

def ellipsoid(batch, center, a, b, c, mat,
              sides=12, steps=7):
    center = Vector(center)
    a, b, c = Vector(a), Vector(b), Vector(c)
    rings = []

    for j in range(1, steps):
        phi = -pi * 0.5 + pi * j / steps

        ring = batch.ring([
            center
            + a * (cos(phi) * cos(TAU * i / sides))
            + b * (cos(phi) * sin(TAU * i / sides))
            + c * sin(phi)
            for i in range(sides)
        ])

        rings.append(ring)

    bottom = batch.vertex(center - c)
    top = batch.vertex(center + c)

    for i in range(sides):
        k = (i + 1) % sides
        batch.face((bottom, rings[0][k], rings[0][i]), mat, True)
        batch.face((top, rings[-1][i], rings[-1][k]), mat, True)

    for j in range(len(rings) - 1):
        batch.connect(rings[j], rings[j + 1], mat, True)

def extrude_polygon(batch, points, direction, mat):
    pts = [Vector(p) for p in points]
    direction = Vector(direction)

    if len(pts) < 3:
        return

    normal = Vector((0.0, 0.0, 0.0))

    for i, p in enumerate(pts):
        normal += p.cross(pts[(i + 1) % len(pts)])

    if normal.dot(direction) < 0.0:
        pts.reverse()

    a = batch.ring([p - direction * 0.5 for p in pts])
    b = batch.ring([p + direction * 0.5 for p in pts])

    batch.face(a[::-1], mat)
    batch.connect(a, b, mat)
    batch.face(b, mat)

def bezier_points(a, b, c, d, steps=12):
    a, b, c, d = Vector(a), Vector(b), Vector(c), Vector(d)
    result = []

    for i in range(steps + 1):
        t = i / steps
        s = 1.0 - t

        result.append(
            a * s**3 + b * (3.0 * s*s*t)
            + c * (3.0 * s*t*t) + d * t**3
        )

    return result

def hex_solid(batch, radius, z0, z1, mat):
    lathe(
        batch, O,
        [(radius, z0), (radius, z1)],
        mat, 6, False, angles[0]
    )

def facet_frame(i, radius=COLUMN_R):
    p = directions[i] * radius
    q = directions[(i + 1) % 6] * radius
    t = (q - p).normalized()
    n = (p + q).normalized()
    return (p + q) * 0.5, t, n, (q - p).length

# ============================================================
# FOUNDATION -- TWO STEPPED COURSES OF CUT GRANITE
# ============================================================

base_core = Batch("Granite | recessed masonry cores", C_STONE)
base_blocks = Batch("Granite | chamfered block courses",
                    C_STONE, 0.010, 2)
base_trim = Batch("Granite | tooled rims", C_STONE, 0.005, 2)

lathe(
    base_core, O,
    [(2.837, 0.008), (2.914, 0.035),
     (2.914, 0.205), (2.889, 0.224)],
    stone_dark, 6, False, angles[0]
)

lathe(
    base_core, O,
    [(2.946, 0.208), (3.016, 0.233),
     (3.016, 0.449), (2.994, 0.465)],
    stone_joint, 6, False, angles[0]
)

def masonry_course(batch, outer, inner, z0, z1,
                    divisions, gap, materials):
    for i in range(6):
        da = directions[i]
        db = directions[(i + 1) % 6]

        for j in range(divisions):
            t0 = j / divisions
            t1 = (j + 1) / divisions

            pa = da.lerp(db, t0)
            pb = da.lerp(db, t1)

            outline = [
                pa * inner, pa * outer,
                pb * outer, pb * inner
            ]

            center = sum(outline, Vector()) * 0.25
            inset = []

            for p in outline:
                v = center - p
                inset.append(p + v.normalized() * gap)

            lower = batch.ring([p + Z * z0 for p in inset])
            upper = batch.ring([p + Z * z1 for p in inset])
            mat = random.choice(materials)

            batch.face(lower[::-1], mat)
            batch.connect(lower, upper, mat)
            batch.face(upper, mat)

masonry_course(
    base_blocks, 2.942, 2.545, 0.018, 0.218,
    3, 0.0037, [stone, stone_mid, stone_mid]
)

masonry_course(
    base_blocks, PLATFORM_R, 2.425, 0.226, DECK_Z,
    4, 0.0040, [stone, stone, stone_light, stone_mid]
)

lathe(
    base_trim, O,
    [(2.913, 0.208), (2.970, 0.218),
     (3.020, 0.235), (3.020, 0.253)],
    stone_mid, 6, False, angles[0]
)

hex_solid(base_core, 2.434, 0.237, 0.468, stone_mid)

for i in range(6):
    da = directions[i]
    db = directions[(i + 1) % 6]

    for j in range(2):
        ta = j * 0.5
        tb = (j + 1) * 0.5

        a = da.lerp(db, ta)
        b = da.lerp(db, tb)

        pts = [
            a * 0.82, a * 2.424,
            b * 2.424, b * 0.82
        ]

        center = sum(pts, Vector()) * 0.25
        pts = [p.lerp(center, 0.0035) for p in pts]

        lower = base_trim.ring([p + Z * 0.455 for p in pts])
        upper = base_trim.ring([p + Z * DECK_Z for p in pts])
        mat = random.choice([stone, stone, stone_mid, stone_light])

        base_trim.face(lower[::-1], mat)
        base_trim.connect(lower, upper, mat)
        base_trim.face(upper, mat)

hex_solid(base_trim, 0.819, 0.455, DECK_Z, stone)

base_core.finish()
base_blocks.finish()
base_trim.finish()

# ============================================================
# COLUMN PLINTHS, SHAFTS AND CAPITALS
# ============================================================

plinths = Batch("Six turned granite column bases", C_STONE)
columns = Batch("Six tapered lacquered columns", C_FRAME)
column_mould = Batch("Column necks, collars and capital rings", C_FRAME)
cap_blocks = Batch("Column capital blocks", C_FRAME, 0.008, 2)

for i, p in enumerate(posts):
    r = directions[i]
    t = Z.cross(r)

    lathe(
        plinths, p,
        [(0.241, 0.475), (0.258, 0.484),
         (0.266, 0.501), (0.266, 0.581),
         (0.261, 0.616), (0.247, 0.645),
         (0.232, 0.651)],
        stone, 40
    )

    lathe(
        plinths, p,
        [(0.236, 0.637), (0.237, 0.652),
         (0.218, 0.666), (0.198, 0.669)],
        stone_light, 40
    )

    lathe(
        column_mould, p,
        [(0.180, 0.651), (0.188, 0.663),
         (0.187, 0.682), (0.181, 0.696)],
        red_dark, 40
    )

    lathe(
        columns, p,
        [(0.1790, 0.659), (0.1830, 0.685),
         (0.1820, 0.860), (0.1800, 1.420),
         (0.1750, 2.600), (0.1690, 3.800),
         (0.1630, 4.650), (0.1600, 5.085),
         (0.1640, 5.265)],
        red, 48
    )

    lathe(
        column_mould, p,
        [(0.164, 4.981), (0.177, 4.991),
         (0.180, 5.011), (0.176, 5.027),
         (0.168, 5.034)],
        red_beam, 36
    )

    lathe(
        column_mould, p,
        [(0.166, 5.078), (0.183, 5.107),
         (0.193, 5.122), (0.197, 5.153),
         (0.191, 5.172), (0.181, 5.188)],
        red_light, 36
    )

    box(cap_blocks, p + Z * 5.229, r, t,
        0.355, 0.352, 0.120, red_beam)

    box(cap_blocks, p + Z * 5.300, r, t,
        0.426, 0.405, 0.061, red_dark)

plinths.finish()
columns.finish()
column_mould.finish()
cap_blocks.finish()

# ============================================================
# HORIZONTAL TIMBER FRAME AND GEOMETRIC FRETWORK
# ============================================================

timbers = Batch("Architraves and perimeter purlins",
                C_FRAME, 0.008, 2)
mouldings = Batch("Fine redwood mouldings",
                  C_FRAME, 0.0035, 2)
rail_frame = Batch("Balustrade handrails and posts",
                   C_RAIL, 0.0055, 2)
lattice = Batch("Hand-cut rectangular meander lattice",
                C_RAIL, 0.0024, 2)
frieze_ground = Batch("Recessed upper frieze timber",
                      C_FRAME, 0.004, 2)

def line2d(batch, origin, tangent, normal,
           path, y_offset, depth, width, mat,
           overlap=0.0015):
    for j in range(len(path) - 1):
        x1, z1 = path[j]
        x2, z2 = path[j + 1]

        p = origin + tangent * x1 + normal * y_offset + Z * z1
        q = origin + tangent * x2 + normal * y_offset + Z * z2

        beam(batch, p, q, depth, width, normal, mat, overlap)

def fret_panel(batch, center, t, n, half, low, high,
               thickness, depth, offset, lower=False):
    height = high - low

    def path(coords, scale=1.0, mat=red_fret):
        converted = [
            (x * half, low + y * height) for x, y in coords
        ]

        line2d(
            batch, center, t, n, converted,
            offset, depth, thickness * scale, mat,
            thickness * 0.17
        )

    for s in (-1.0, 1.0):
        path([(s, 0.0), (s, 1.0)], 1.12)
        path([(s * 0.832, 0.0), (s * 0.832, 1.0)])

    if not lower:
        for s in (-1.0, 1.0):
            path([
                (s, 0.745),
                (s * 0.038, 0.745),
                (s * 0.038, 0.252),
                (s * 0.678, 0.252),
                (s * 0.678, 0.503),
                (s * 0.194, 0.503),
                (s * 0.194, 0.252)
            ])

            path([(s * 0.678, 0.252), (s, 0.252)])
            path([(s * 0.465, 0.745), (s * 0.465, 1.0)])
            path([(s * 0.240, 0.745), (s * 0.240, 1.0)])
            path([(s * 0.485, 0.0), (s * 0.485, 0.252)])
            path([(s * 0.832, 0.503), (s, 0.503)])

        path([(0.0, 0.745), (0.0, 1.0)])
        path([(-0.038, 0.745), (0.038, 0.745)])

    else:
        for s in (-1.0, 1.0):
            path([
                (s, 0.790),
                (s * 0.665, 0.790),
                (s * 0.665, 0.228),
                (s * 0.096, 0.228),
                (s * 0.096, 0.568),
                (s * 0.452, 0.568),
                (s * 0.452, 0.790)
            ])

            path([
                (s * 0.665, 0.228),
                (s * 0.925, 0.228),
                (s * 0.925, 0.508),
                (s * 0.665, 0.508)
            ])

            path([(s * 0.665, 0.790), (s * 0.278, 0.790)])
            path([(s * 0.278, 0.790), (s * 0.278, 1.0)])
            path([(s * 0.415, 0.0), (s * 0.415, 0.228)])
            path([(s * 0.096, 0.568), (0.0, 0.568)])
            path([(s * 0.096, 0.228), (0.0, 0.228)])

        path([(0.0, 0.568), (0.0, 1.0)])
        path([(-0.278, 0.790), (0.278, 0.790)])

def horizontal_member(batch, center, t, n, half,
                      z, depth, height, mat, offset=0.0):
    a = center - t * half + Z * z + n * offset
    b = center + t * half + Z * z + n * offset

    beam(batch, a, b, depth, height, n, mat)

OPEN_BAYS = {0, 5}

for i in range(6):
    center, t, n, length = facet_frame(i)
    h = length * 0.5

    horizontal_member(
        timbers, center, t, n, h + 0.017,
        4.833, 0.237, 0.315, red_beam
    )

    horizontal_member(
        timbers, center, t, n, h + 0.020,
        5.026, 0.264, 0.094, red_dark
    )

    horizontal_member(
        mouldings, center, t, n, h - 0.095,
        4.666, 0.253, 0.057, red_light
    )

    horizontal_member(
        mouldings, center, t, n, h - 0.090,
        4.706, 0.252, 0.020, red_dark
    )

    horizontal_member(
        mouldings, center, t, n, h - 0.100,
        4.979, 0.254, 0.021, red_light
    )

    horizontal_member(
        timbers, center, t, n, h - 0.085,
        4.127, 0.151, 0.070, red_beam
    )

    horizontal_member(
        mouldings, center, t, n, h - 0.115,
        4.090, 0.168, 0.027, red_light
    )

    horizontal_member(
        mouldings, center, t, n, h - 0.130,
        4.622, 0.153, 0.043, red_beam
    )

    for sign in (-1.0, 1.0):
        x = sign * (h - 0.193)

        beam(
            timbers,
            center + t * x + Z * 4.112,
            center + t * x + Z * 4.654,
            0.142, 0.064, n, red_beam
        )

        beam(
            mouldings,
            center + t * (x - sign * 0.043) + n * 0.030 + Z * 4.161,
            center + t * (x - sign * 0.043) + n * 0.030 + Z * 4.604,
            0.061, 0.021, n, red_light
        )

    fret_panel(
        lattice, center, t, n,
        h - 0.224, 4.162, 4.603,
        0.025, 0.050, 0.007, False
    )

    horizontal_member(
        frieze_ground, center, t, n, h - 0.050,
        5.202, 0.190, 0.250, wood_shadow
    )

    horizontal_member(
        mouldings, center, t, n, h,
        5.103, 0.237, 0.039, red_beam
    )

    horizontal_member(
        mouldings, center, t, n, h,
        5.315, 0.235, 0.047, red_beam
    )

    horizontal_member(
        timbers, center, t, n, h + 0.028,
        5.391, 0.283, 0.114, red_dark
    )

    if i in OPEN_BAYS:
        continue

    rail_half = h - 0.113

    horizontal_member(
        rail_frame, center, t, n, rail_half,
        0.641, 0.103, 0.086, red_beam
    )

    horizontal_member(
        rail_frame, center, t, n, rail_half,
        1.218, 0.133, 0.090, red
    )

    horizontal_member(
        rail_frame, center, t, n, rail_half,
        1.269, 0.146, 0.022, red_light
    )

    horizontal_member(
        rail_frame, center, t, n, rail_half,
        0.699, 0.079, 0.030, red_light
    )

    horizontal_member(
        rail_frame, center, t, n, rail_half,
        1.160, 0.091, 0.027, red_beam
    )

    for sign in (-1.0, 1.0):
        x = sign * (h - 0.231)
        p = center + t * x

        beam(
            rail_frame,
            p + Z * 0.482, p + Z * 1.256,
            0.103, 0.093, n, red_beam
        )

        box(
            rail_frame, p + Z * 0.526, t, n,
            0.119, 0.123, 0.082, red_dark
        )

        box(
            rail_frame, p + Z * 1.159, t, n,
            0.115, 0.119, 0.042, red_light
        )

    fret_panel(
        lattice, center, t, n,
        h - 0.277, 0.714, 1.147,
        0.026, 0.050, 0.002, True
    )

timbers.finish()
mouldings.finish()
rail_frame.finish()
lattice.finish()
frieze_ground.finish()

# ============================================================
# CARVED SPANDRELS, FLOWING SCROLLS AND FRIEZE RELIEF
# ============================================================

spandrels = Batch("Que-ti | pierced corner spandrels",
                  C_CARVE, 0.003, 2)
carving = Batch("Que-ti | carved scrolling relief", C_CARVE)
upper_relief = Batch("Carved floral architrave friezes", C_CARVE)

def planar_scroll(batch, origin, ux, uz, plane_normal,
                  cx, cy, radius, start_ang, turns,
                  thickness, mat, steps=22, taper=0.65):
    pts = []
    widths = []

    for i in range(steps + 1):
        t = i / steps
        a = start_ang + TAU * turns * t
        r = radius * (1.0 - 0.88 * t)

        pts.append(
            origin + ux * (cx + r * cos(a))
            + uz * (cy + r * sin(a))
        )

        widths.append(thickness * (1.0 - taper * t))

    tube(batch, pts, widths, mat, 7, ref=plane_normal)

def flower(batch, c, u, v, normal, radius, mat, center_mat,
           petals=5, depth=0.010):
    c = Vector(c)
    u, v, normal = Vector(u), Vector(v), Vector(normal)

    for k in range(petals):
        a = TAU * k / petals
        direction = u * cos(a) + v * sin(a)
        side = -u * sin(a) + v * cos(a)

        ellipsoid(
            batch, c + direction * radius * 0.54,
            direction * radius * 0.47,
            side * radius * 0.235,
            normal * depth, mat, 8, 5
        )

    cylinder(
        batch, c - normal * 0.001, c + normal * depth * 1.4,
        radius * 0.205, center_mat, 10, reference=u
    )

for i in range(6):
    center, t, n, length = facet_frame(i)
    half = length * 0.5

    for sign in (-1.0, 1.0):
        inward = -t * sign
        corner = center + t * sign * (half - 0.152) + Z * 4.086

        def bracket_point(x, y, side=0.0):
            return corner + inward * x - Z * y + n * side

        outline = [
            (0.000, 0.000), (0.547, 0.000),
            (0.547, 0.034), (0.495, 0.034),
            (0.463, 0.063), (0.410, 0.064),
            (0.383, 0.092), (0.327, 0.099),
            (0.302, 0.124), (0.250, 0.132),
            (0.221, 0.163), (0.177, 0.177),
            (0.149, 0.205), (0.122, 0.253),
            (0.093, 0.260), (0.086, 0.310),
            (0.066, 0.326), (0.064, 0.361),
            (0.000, 0.361), (0.000, 0.280),
            (0.034, 0.248), (0.047, 0.193),
            (0.072, 0.162), (0.084, 0.109),
            (0.112, 0.085), (0.171, 0.067),
            (0.207, 0.037), (0.000, 0.037)
        ]

        extrude_polygon(
            spandrels,
            [bracket_point(x, y) for x, y in outline],
            n * 0.086, red_beam
        )

        points = bezier_points(
            bracket_point(0.048, 0.314),
            bracket_point(0.077, 0.103),
            bracket_point(0.252, 0.072),
            bracket_point(0.490, 0.020),
            15
        )

        tube(carving, points, 0.0175, red_light, 8, ref=n)

        for face_sign in (-1, 1):
            offset = face_sign * 0.044
            origin = corner + n * offset

            planar_scroll(
                carving, origin, inward, -Z, n,
                0.151, 0.092, 0.067,
                0.30, 1.18, 0.013, red_light, 20, 0.60
            )

            planar_scroll(
                carving, origin, inward, -Z, n,
                0.277, 0.052, 0.042,
                pi * 0.82, -1.08, 0.0105, red_light, 17, 0.55
            )

            planar_scroll(
                carving, origin, inward, -Z, n,
                0.065, 0.185, 0.040,
                1.25, 1.0, 0.0105, red_light, 16, 0.52
            )

            stem = bezier_points(
                bracket_point(0.028, 0.240, offset),
                bracket_point(0.130, 0.172, offset),
                bracket_point(0.182, 0.045, offset),
                bracket_point(0.390, 0.027, offset),
                14
            )

            tube(carving, stem, 0.010, red_fret, 7, ref=n)

        box(
            spandrels,
            bracket_point(0.022, 0.339),
            inward, n, 0.084, 0.104, 0.050,
            red_light
        )

    for side in (-1.0, 1.0):
        origin = center + n * (side * 0.105) + Z * 5.202

        for k in range(5):
            x = (k - 2) * 0.377
            direction = 1.0 if k % 2 == 0 else -1.0

            curve = []

            for j in range(17):
                q = j / 16.0
                px = x + (q - 0.5) * 0.377
                pz = 0.038 * sin(q * TAU) * direction
                curve.append(origin + t * px + Z * pz)

            tube(
                upper_relief, curve, 0.0135,
                wood_gold, 7, ref=n
            )

            planar_scroll(
                upper_relief, origin, t, Z, n,
                x - 0.071, 0.022 * direction,
                0.059, -0.6,
                1.08 * direction, 0.0115,
                wood_gold_light, 16, 0.61
            )

            planar_scroll(
                upper_relief, origin, t, Z, n,
                x + 0.082, -0.024 * direction,
                0.052, pi - 0.3,
                -1.02 * direction, 0.010,
                wood_gold, 15, 0.57
            )

        flower(
            upper_relief, origin + n * side * 0.006,
            t, Z, n * side, 0.075,
            wood_gold, wood_gold_light, 6, 0.010
        )

spandrels.finish()
carving.finish()
upper_relief.finish()

# ============================================================
# DOUGONG BRACKETS AND CARVED DRAGON-HEAD CORBELS
# ============================================================

dougong = Batch("Dou-gong | interlocking support blocks",
                C_CARVE, 0.006, 2)
dragon_bodies = Batch("Dragon-head corner brackets | carved bodies",
                      C_CARVE, 0.004, 2)
dragon_detail = Batch("Dragon-head brackets | eyes, curls and relief",
                      C_CARVE)

for i, p in enumerate(posts):
    r = directions[i]
    t = Z.cross(r)

    def D(x, z, y=0.0):
        return p + r * x + t * y + Z * z

    box(dougong, D(0.035, 5.285), r, t,
        0.430, 0.430, 0.105, wood_gold_dark)

    box(dougong, D(0.105, 5.351), r, t,
        0.640, 0.280, 0.085, wood_gold)

    box(dougong, D(0.030, 5.424), r, t,
        0.310, 0.710, 0.089, red_beam)

    box(dougong, D(0.232, 5.482), r, t,
        0.860, 0.296, 0.093, wood_gold_dark)

    box(dougong, D(0.080, 5.536), r, t,
        0.400, 0.835, 0.075, red_dark)

    for s in (-1.0, 1.0):
        box(dougong, D(0.055, 5.474, s * 0.269), r, t,
            0.264, 0.143, 0.149, wood_gold)

        box(dougong, D(0.056, 5.554, s * 0.272), r, t,
            0.298, 0.185, 0.048, wood_gold_light)

        box(dougong, D(0.327, 5.381, s * 0.097), r, t,
            0.205, 0.103, 0.118, wood_gold)

    main_profile = [
        (0.085, 5.320), (0.521, 5.320),
        (0.561, 5.276), (0.566, 5.227),
        (0.541, 5.172), (0.492, 5.151),
        (0.451, 5.107), (0.456, 5.073),
        (0.503, 5.038), (0.530, 4.983),
        (0.524, 4.912), (0.487, 4.866),
        (0.425, 4.855), (0.387, 4.824),
        (0.388, 4.793), (0.430, 4.748),
        (0.446, 4.683), (0.432, 4.621),
        (0.382, 4.581), (0.330, 4.579),
        (0.299, 4.549), (0.305, 4.513),
        (0.351, 4.475), (0.358, 4.426),
        (0.333, 4.380), (0.289, 4.356),
        (0.259, 4.315), (0.263, 4.274),
        (0.236, 4.226), (0.191, 4.187),
        (0.104, 4.182)
    ]

    extrude_polygon(
        dragon_bodies,
        [D(x, z) for x, z in main_profile],
        t * 0.203, wood_gold
    )

    head_profile = [
        (0.184, 5.480), (0.766, 5.480),
        (0.839, 5.499), (0.901, 5.544),
        (0.942, 5.553), (0.972, 5.528),
        (0.967, 5.479), (0.932, 5.443),
        (0.880, 5.410), (0.876, 5.382),
        (0.911, 5.364), (0.914, 5.333),
        (0.881, 5.307), (0.799, 5.296),
        (0.747, 5.261), (0.663, 5.241),
        (0.592, 5.212), (0.534, 5.168),
        (0.484, 5.154), (0.435, 5.177),
        (0.406, 5.217), (0.390, 5.272),
        (0.185, 5.300)
    ]

    extrude_polygon(
        dragon_bodies,
        [D(x, z) for x, z in head_profile],
        t * 0.236, wood_gold_dark
    )

    for x, z, sx, sy, sz, mat in [
        (0.173, 4.209, 0.166, 0.233, 0.061, wood_gold_dark),
        (0.215, 4.277, 0.213, 0.241, 0.053, wood_gold_light),
        (0.253, 4.570, 0.269, 0.230, 0.043, wood_gold_dark),
        (0.317, 4.843, 0.330, 0.230, 0.041, wood_gold_dark),
        (0.321, 5.101, 0.345, 0.247, 0.047, wood_gold),
        (0.457, 5.315, 0.545, 0.262, 0.047, wood_gold_light)
    ]:
        box(dougong, D(x, z), r, t, sx, sy, sz, mat)

    for side in (-1.0, 1.0):
        origin = p + t * side * 0.106

        for cx, cz, size, start, turns in [
            (0.363, 4.984, 0.134, 0.18, 1.28),
            (0.293, 4.690, 0.113, -0.36, -1.30),
            (0.241, 4.439, 0.081, 0.15, 1.22)
        ]:
            planar_scroll(
                dragon_detail, origin, r, Z, t,
                cx, cz, size, start, turns,
                0.024, wood_gold_dark, 25, 0.64
            )

            planar_scroll(
                dragon_detail, origin + t * side * 0.009,
                r, Z, t, cx, cz, size * 0.87,
                start + 0.13, turns,
                0.014, wood_gold_light, 25, 0.60
            )

        points = bezier_points(
            D(0.159, 4.274, side * 0.112),
            D(0.199, 4.650, side * 0.116),
            D(0.146, 5.071, side * 0.114),
            D(0.413, 5.269, side * 0.116),
            23
        )

        tube(
            dragon_detail, points, 0.0165,
            wood_gold_light, 8, ref=t
        )

        head_origin = p + t * side * 0.123

        planar_scroll(
            dragon_detail, head_origin, r, Z, t,
            0.603, 5.339, 0.103, 0.45, 1.17,
            0.019, wood_gold, 25, 0.55
        )

        brow = bezier_points(
            D(0.634, 5.399, side * 0.130),
            D(0.701, 5.510, side * 0.133),
            D(0.791, 5.448, side * 0.133),
            D(0.871, 5.469, side * 0.130),
            11
        )

        tube(
            dragon_detail, brow, 0.018,
            wood_gold_light, 8, ref=t
        )

        jaw = bezier_points(
            D(0.638, 5.286, side * 0.127),
            D(0.743, 5.330, side * 0.129),
            D(0.823, 5.300, side * 0.129),
            D(0.901, 5.352, side * 0.127),
            13
        )

        tube(
            dragon_detail, jaw, 0.014,
            wood_gold_light, 7, ref=t
        )

        eye = D(0.755, 5.392, side * 0.131)

        torus(
            dragon_detail, eye, t * side,
            0.033, 0.010, wood_gold_light, 16, 6
        )

        cylinder(
            dragon_detail, eye,
            eye + t * side * 0.014,
            0.020, wood_gold_dark, 12
        )

        nose = D(0.896, 5.475, side * 0.125)

        cylinder(
            dragon_detail, nose,
            nose + t * side * 0.012,
            0.015, wood_gold, 10
        )

    lip_path = [
        D(0.802, 5.307, -0.102),
        D(0.853, 5.301, -0.060),
        D(0.866, 5.294, 0.000),
        D(0.853, 5.301, 0.060),
        D(0.802, 5.307, 0.102)
    ]

    tube(
        dragon_detail, lip_path, 0.015,
        wood_gold_light, 7, ref=Z
    )

dougong.finish()
dragon_bodies.finish()
dragon_detail.finish()

# ============================================================
# PARAMETRIC ROOF
#
# Revised roof rise: +8% above the unchanged eave datum.
# The compound concave profile and uplift at all six hips remain.
# ============================================================

def roof_height(r, u):
    rr = max(0.0, 1.0 - r)

    lift = 0.322 * (max(r, 0.0) ** 3.65) * (
        0.46 * u*u + 0.54 * u**6
    )

    slope_rise = 1.965 * rr**1.73 + 0.250 * rr

    return EAVE_Z + ROOF_RISE_SCALE * slope_rise + lift

def roof_frame(i):
    return facet_frame(i, ROOF_R)

def roof_point(i, r, u, dz=0.0):
    a = directions[i]
    b = directions[(i + 1) % 6]

    p = a.lerp(b, (u + 1.0) * 0.5) * (ROOF_R * r)
    p.z = roof_height(r, u) + dz
    return p

def roof_out(i, u):
    return directions[i].lerp(
        directions[(i + 1) % 6], (u + 1.0) * 0.5
    ).normalized()

# ============================================================
# UNDER-ROOF LINING, PERIMETER BOARDS AND ROUND RAFTERS
# ============================================================

roof_deck = Batch("Curved timber roof deck and dark ceramic bedding",
                  C_SOFFIT)
fascia = Batch("Curved lacquered eave fascia", C_SOFFIT)
rafters = Batch("Radial round rafters and exposed end grain", C_SOFFIT)
ceiling = Batch("Hexagonal ceiling and inner purlins",
                C_SOFFIT, 0.005, 2)

for i in range(6):
    center, t, n, width = roof_frame(i)

    r_steps = 23
    u_steps = 34

    top_grid = []
    bottom_grid = []

    for j in range(r_steps + 1):
        r = 0.035 + (0.997 - 0.035) * j / r_steps
        top_ring = []
        lower_ring = []

        for k in range(u_steps + 1):
            u = -1.0 + 2.0 * k / u_steps

            top_ring.append(
                roof_deck.vertex(roof_point(i, r, u, -0.012))
            )

            lower_ring.append(
                roof_deck.vertex(
                    roof_point(i, r, u, -0.156 - 0.012 * r)
                )
            )

        top_grid.append(top_ring)
        bottom_grid.append(lower_ring)

    for j in range(r_steps):
        roof_deck.connect(
            top_grid[j], top_grid[j + 1], tile_dark,
            True, closed=False, flip=True
        )

        roof_deck.connect(
            bottom_grid[j], bottom_grid[j + 1], wood_shadow,
            True, closed=False
        )

    roof_deck.connect(
        bottom_grid[-1], top_grid[-1], red_dark,
        True, closed=False, flip=True
    )

    roof_deck.connect(
        top_grid[0], bottom_grid[0], wood_shadow,
        True, closed=False, flip=True
    )

    for k in (0, u_steps):
        edge_a = [row[k] for row in top_grid]
        edge_b = [row[k] for row in bottom_grid]

        roof_deck.connect(
            edge_a, edge_b, wood_shadow, True,
            closed=False, flip=(k == 0)
        )

    def fascia_strip(r, profile, mat):
        previous = None

        for k in range(49):
            u = -1.0 + 2.0 * k / 48.0

            ring = [
                roof_point(i, r + dr, u, dz)
                for dr, dz in profile
            ]

            rc = fascia.ring(ring)

            if previous is None:
                fascia.face(rc[::-1], mat)
            else:
                fascia.connect(previous, rc, mat, False)

            previous = rc

        fascia.face(previous, mat)

    fascia_strip(
        0.977,
        [(-0.012, -0.197), (0.007, -0.191),
         (0.011, -0.166), (0.011, -0.077),
         (0.005, -0.059), (-0.012, -0.064)],
        red_beam
    )

    fascia_strip(
        0.982,
        [(-0.007, -0.202), (0.009, -0.201),
         (0.010, -0.181), (-0.007, -0.179)],
        red_light
    )

    fascia_strip(
        0.965,
        [(-0.008, -0.227), (0.007, -0.225),
         (0.008, -0.201), (-0.008, -0.201)],
        red_dark
    )

    for j in range(16):
        u = -1.0 + (j + 0.5) * 2.0 / 16.0
        direction = roof_out(i, u)

        path = [
            roof_point(i, 0.640 + 0.345 * k / 10.0, u, -0.185)
            for k in range(11)
        ]

        tube(
            rafters, path, 0.0445,
            red_dark if j % 3 else red_beam,
            12, ref=t
        )

        end = path[-1]

        cylinder(
            rafters,
            end - direction * 0.008,
            end + direction * 0.017,
            0.0438, wood_gold_dark, 14, reference=Z
        )

        cylinder(
            rafters,
            end + direction * 0.016,
            end + direction * 0.021,
            0.0375, wood_gold, 14, reference=Z
        )

        cylinder(
            rafters,
            end + direction * 0.020,
            end + direction * 0.023,
            0.012, wood_gold_light, 10, reference=Z
        )

    rr = directions[i]
    side = Z.cross(rr)

    hip_path = [
        rr * (ROOF_R * r)
        + Z * (roof_height(r, 1.0) - 0.155)
        for r in [0.633 + 0.380 * j / 17.0 for j in range(18)]
    ]

    tube(rafters, hip_path, 0.095, red_beam, 14, ref=side)

for radius, z, dep, height, mat in [
    (2.384, 5.424, 0.176, 0.122, red_beam),
    (2.125, 5.485, 0.140, 0.095, wood_shadow),
    (1.790, 5.548, 0.122, 0.068, red_dark),
    (1.456, 5.601, 0.110, 0.072, red_beam),
    (1.081, 5.648, 0.095, 0.061, wood_gold_dark),
    (0.703, 5.695, 0.092, 0.055, red_dark)
]:
    for i in range(6):
        c, t, n, length = facet_frame(i, radius)

        horizontal_member(
            ceiling, c, t, n, length * 0.5 + 0.012,
            z, dep, height, mat
        )

for i in range(6):
    p = directions[i]

    beam(
        ceiling,
        p * 0.375 + Z * 5.702,
        p * 2.315 + Z * 5.457,
        0.088, 0.090, Z.cross(p), red_dark
    )

lathe(
    roof_deck, O,
    [(2.325, 5.522), (2.325, 5.563)],
    wood_shadow, 6, False, angles[0]
)

lathe(
    roof_deck, O,
    [(0.330, 5.455), (0.406, 5.485),
     (0.430, 5.520)],
    red_beam, 36
)

roof_deck.finish()
fascia.finish()
rafters.finish()
ceiling.finish()

# ============================================================
# CERAMIC ROOF COVERING
#
# The geometry of the barrel ribs is raised from 0.079 to 0.102.
# Deeper channels and darker pan materials give the roof stronger
# corduroy relief without changing the established tile layout.
# ============================================================

CHANNELS = 11
COURSES = 26
START_R = 0.067
END_R = 1.0

def course_radius(k):
    q = k / COURSES
    return START_R + (END_R - START_R) * (
        0.91 * q + 0.09 * q*q
    )

def tile_scale(r):
    return 0.44 + 0.56 * r**0.62

for facet in range(6):
    pans = Batch(
        "Roof facet %d | concave overlapping pan tiles" % (facet + 1),
        C_ROOF
    )

    rolls = Batch(
        "Roof facet %d | raised barrel tile ribs" % (facet + 1),
        C_ROOF
    )

    ends = Batch(
        "Roof facet %d | round tile ends and pressed drip tiles"
        % (facet + 1), C_ROOF
    )

    center, transverse, outward, width = roof_frame(facet)

    # Concave slate pan tiles.
    for channel in range(CHANNELS):
        u0 = -1.0 + 2.0 * channel / CHANNELS
        u1 = -1.0 + 2.0 * (channel + 1) / CHANNELS

        pan_segments = 8
        previous = None

        def pan_ring(r, raised):
            points = []

            for k in range(pan_segments + 1):
                f = k / pan_segments
                u = lerp(u0, u1, f)
                x = 2.0 * f - 1.0

                z = (
                    PAN_CURVATURE * x*x * tile_scale(r)
                    + raised + 0.0008
                )

                points.append(roof_point(facet, r, u, z))

            return pans.ring(points)

        for course in range(COURSES):
            a = course_radius(course)
            b = course_radius(course + 1)
            span = b - a

            mat = random.choice(pan_mats)
            lip = 0.0145 * tile_scale(b)

            start = pan_ring(a, 0.000)

            if previous is not None:
                pans.connect(
                    previous, start, tile_dark,
                    False, closed=False, flip=True
                )

            middle = pan_ring(b - span * 0.17, lip * 0.70)
            rim = pan_ring(b - span * 0.045, lip)
            finish = pan_ring(b, lip * 0.74)

            pans.connect(
                start, middle, mat, True,
                closed=False, flip=True
            )

            pans.connect(
                middle, rim, mat, True,
                closed=False, flip=True
            )

            pans.connect(
                rim, finish,
                tile_mats[2] if course % 5 == 0 else mat,
                True, closed=False, flip=True
            )

            previous = finish

        bottom = []

        for k in range(pan_segments + 1):
            f = k / pan_segments
            x = 2.0 * f - 1.0
            u = lerp(u0, u1, f)

            bottom.append(
                roof_point(facet, 1.0, u, 0.035 * x*x - 0.022)
            )

        pans.connect(
            previous, pans.ring(bottom), tile_edge,
            False, closed=False, flip=True
        )

        # Shield-shaped pressed ceramic drip tile.
        um = (u0 + u1) * 0.5
        out = roof_out(facet, um)

        c = roof_point(facet, 1.000, um, 0.005)
        c += out * 0.011

        face_t = transverse
        half_width = width / CHANNELS * 0.415

        shield = [
            (-1.00, 0.025), (-0.80, 0.009),
            (-0.52, -0.003), (0.00, -0.009),
            (0.52, -0.003), (0.80, 0.009),
            (1.00, 0.025), (0.96, -0.023),
            (0.78, -0.055), (0.52, -0.073),
            (0.28, -0.096), (0.00, -0.111),
            (-0.28, -0.096), (-0.52, -0.073),
            (-0.78, -0.055), (-0.96, -0.023)
        ]

        extrude_polygon(
            ends,
            [c + face_t * (x * half_width) + Z * z
             for x, z in shield],
            outward * 0.042,
            random.choice(tile_mats)
        )

        front = c + outward * 0.024

        border = [
            front + face_t * (x * half_width * 0.88)
            + Z * (z * 0.84 + 0.002)
            for x, z in shield[6:] + [shield[0]]
        ]

        tube(
            ends, border, 0.0055,
            tile_edge, 6, ref=outward
        )

        for sign in (-1.0, 1.0):
            ornament = bezier_points(
                front + face_t * sign * 0.072 + Z * -0.023,
                front + face_t * sign * 0.055 + Z * -0.053,
                front + face_t * sign * 0.029 + Z * -0.048,
                front + Z * -0.081,
                6
            )

            tube(
                ends, ornament, 0.0040,
                tile_relief, 5, ref=outward
            )

        cylinder(
            ends,
            front + Z * -0.051,
            front + outward * 0.009 + Z * -0.051,
            0.012, tile_relief, 9, reference=Z
        )

    # Higher semi-cylindrical cover tiles.
    for channel in range(1, CHANNELS):
        uc = -1.0 + 2.0 * channel / CHANNELS
        hu = BARREL_WIDTH_FACTOR / CHANNELS

        rib_segments = 10
        previous = None

        def roll_ring(r, raised):
            points = []
            scale = tile_scale(r)

            for k in range(rib_segments + 1):
                a = -0.5 * pi + pi * k / rib_segments
                su = sin(a)
                cu = cos(a)

                u = uc + hu * su

                z = (
                    0.018 * scale
                    + BARREL_HEIGHT * scale * cu
                    + raised * (0.5 + 0.5 * cu)
                )

                points.append(roof_point(facet, r, u, z))

            return rolls.ring(points)

        for course in range(COURSES):
            a = course_radius(course)
            b = course_radius(course + 1)
            span = b - a

            mat = random.choice(tile_mats)
            lip = 0.0110 * tile_scale(b)

            start = roll_ring(a, 0.000)
            middle = roll_ring(b - span * 0.22, lip * 0.48)
            rim = roll_ring(b - span * 0.055, lip)
            finish = roll_ring(b, lip * 0.68)

            if previous is not None:
                rolls.connect(
                    previous, start, tile_dark,
                    False, closed=False, flip=True
                )

            rolls.connect(
                start, middle, mat,
                True, closed=False, flip=True
            )

            rolls.connect(
                middle, rim, mat,
                True, closed=False, flip=True
            )

            rolls.connect(
                rim, finish,
                tile_edge if course % 6 == 1 else mat,
                True, closed=False, flip=True
            )

            previous = finish

        # Round caps are raised very slightly with the barrel ribs.
        out = roof_out(facet, uc)
        side = Z.cross(out).normalized()
        center_end = roof_point(facet, 1.000, uc, 0.040)

        p0 = center_end - out * 0.025
        p1 = center_end + out * 0.051

        cylinder(
            ends, p0, p1, 0.0775,
            random.choice(tile_mats), 22, reference=Z
        )

        cylinder(
            ends, p1 - out * 0.003,
            p1 + out * 0.013, 0.0805,
            tile_edge, 24, reference=Z
        )

        face_center = p1 + out * 0.014

        cylinder(
            ends, face_center,
            face_center + out * 0.003,
            0.0650, tile_dark, 22, reference=Z
        )

        cylinder(
            ends, face_center + out * 0.002,
            face_center + out * 0.005,
            0.0565, tile_ridge, 22, reference=Z
        )

        torus(
            ends,
            face_center + out * 0.008,
            out, 0.0670, 0.0058,
            tile_relief, 20, 6
        )

        flower(
            ends, face_center + out * 0.009,
            side, Z, out, 0.047,
            tile_relief, tile_edge, 6, 0.0055
        )

    pans.finish()
    rolls.finish()
    ends.finish()

# ============================================================
# SIX RAISED HIP RIDGES
# ============================================================

hip_bodies = Batch("Sculpted sweeping hip ridge bodies", C_HIPS)
hip_trim = Batch("Hip ridge beads, fillets and crown tiles", C_HIPS)
hip_end = Batch("Upturned ridge terminals and scroll ornaments", C_HIPS)

def hip_z(r):
    if r <= 1.0:
        base = roof_height(r, 1.0)
    else:
        q = r - 1.0
        base = roof_height(1.0, 1.0) + 0.96 * q + 3.2 * q*q

    kick = 0.105 * clamp((r - 0.83) / 0.215)**3
    return base + kick

def hip_scale(r):
    return 0.74 + 0.26 * clamp(r / 0.40)

hip_section = [
    (-0.134, -0.024),
    (0.134, -0.024),
    (0.143, 0.014),
    (0.144, 0.057),
    (0.136, 0.078),
    (0.116, 0.084),
    (0.113, 0.111),
    (0.127, 0.119),
    (0.126, 0.140),
    (0.114, 0.151),
    (0.093, 0.156),
    (0.081, 0.178),
    (-0.081, 0.178),
    (-0.093, 0.156),
    (-0.114, 0.151),
    (-0.126, 0.140),
    (-0.127, 0.119),
    (-0.113, 0.111),
    (-0.116, 0.084),
    (-0.136, 0.078),
    (-0.144, 0.057),
    (-0.143, 0.014)
]

for i in range(6):
    rdir = directions[i]
    side = Z.cross(rdir)
    count = 52
    previous = None

    def HP(r, cross=0.0, height=0.0):
        scale = hip_scale(r)

        return (
            rdir * (ROOF_R * r)
            + side * (cross * scale)
            + Z * (hip_z(r) + height * scale)
        )

    for j in range(count + 1):
        r = 0.057 + (1.042 - 0.057) * j / count

        ring = hip_bodies.ring([
            HP(r, cross, h) for cross, h in hip_section
        ])

        if previous is None:
            hip_bodies.face(ring[::-1], tile_ridge)
        else:
            for k in range(len(ring)):
                nxt = (k + 1) % len(ring)

                if k in (4, 5, 16, 17):
                    mat = tile_dark
                elif k in (7, 8, 13, 14):
                    mat = tile_edge
                else:
                    mat = tile_ridge

                hip_bodies.face(
                    (previous[k], previous[nxt], ring[nxt], ring[k]),
                    mat, False
                )

        previous = ring

    hip_bodies.face(previous, tile_ridge)

    for sign in (-1.0, 1.0):
        for lateral, height, radius, mat in [
            (0.133, 0.046, 0.0130, tile_edge),
            (0.116, 0.100, 0.0105, tile_dark),
            (0.112, 0.137, 0.0120, tile_edge)
        ]:
            points = []
            widths = []

            for j in range(48):
                r = 0.064 + (1.042 - 0.064) * j / 47.0
                points.append(HP(r, sign * lateral, height))
                widths.append(radius * hip_scale(r))

            tube(
                hip_trim, points, widths,
                mat, 8, ref=side
            )

    ridge_courses = 19

    for j in range(ridge_courses):
        a = 0.063 + (1.040 - 0.063) * j / ridge_courses
        b = 0.063 + (1.040 - 0.063) * (j + 1) / ridge_courses

        previous = None

        mat = random.choice([
            tile_ridge, tile_mats[1],
            tile_mats[0], tile_mats[4]
        ])

        for q, extra in [
            (0.0, 0.0), (0.55, 0.002),
            (0.90, 0.007), (1.0, 0.004)
        ]:
            r = lerp(a, b, q)
            points = []

            for k in range(13):
                angle = -0.5 * pi + pi * k / 12.0
                lateral = 0.084 * sin(angle)
                height = 0.161 + 0.072 * cos(angle) + extra

                points.append(HP(r, lateral, height))

            ring = hip_trim.ring(points)

            if previous is not None:
                hip_trim.connect(
                    previous, ring, mat, True,
                    closed=False, flip=True
                )

            previous = ring

        if j > 0:
            band = []

            for k in range(13):
                angle = -0.5 * pi + pi * k / 12.0

                band.append(
                    HP(a, 0.085 * sin(angle),
                       0.164 + 0.073 * cos(angle))
                )

            tube(
                hip_trim, band, 0.0055,
                tile_edge, 6, ref=rdir
            )

    # Retained upturned ornamental corner curls.
    tip_origin = HP(1.016, 0.0, 0.045)

    def TP(x, z, y=0.0):
        return tip_origin + rdir * x + side * y + Z * z

    tip_profile = [
        (-0.137, 0.008), (-0.047, 0.014),
        (0.036, 0.036), (0.093, 0.061),
        (0.128, 0.107), (0.142, 0.173),
        (0.132, 0.222), (0.107, 0.232),
        (0.081, 0.205), (0.048, 0.176),
        (-0.009, 0.156), (-0.095, 0.144),
        (-0.150, 0.119)
    ]

    extrude_polygon(
        hip_end,
        [TP(x, z) for x, z in tip_profile],
        side * 0.180, tile_ridge
    )

    tip_center = HP(1.043, 0.0, 0.167)

    cylinder(
        hip_end,
        tip_center - rdir * 0.050,
        tip_center + rdir * 0.047,
        0.094, tile_ridge, 24, reference=Z
    )

    cylinder(
        hip_end,
        tip_center + rdir * 0.043,
        tip_center + rdir * 0.058,
        0.095, tile_edge, 24, reference=Z
    )

    torus(
        hip_end,
        tip_center + rdir * 0.060,
        rdir, 0.076, 0.0085,
        tile_relief, 22, 7
    )

    flower(
        hip_end,
        tip_center + rdir * 0.062,
        side, Z, rdir, 0.058,
        tile_relief, tile_edge, 6, 0.008
    )

    for sign in (-1.0, 1.0):
        origin = tip_origin + side * sign * 0.093

        planar_scroll(
            hip_end, origin, rdir, Z, side,
            0.032, 0.106, 0.063,
            0.14, 1.23, 0.010,
            tile_edge, 20, 0.6
        )

    lower_cap = (
        rdir * (ROOF_R * 1.006)
        + Z * (roof_height(1.0, 1.0) + 0.009)
    )

    cylinder(
        hip_end,
        lower_cap - rdir * 0.032,
        lower_cap + rdir * 0.062,
        0.078, tile_ridge, 22, reference=Z
    )

    torus(
        hip_end,
        lower_cap + rdir * 0.062,
        rdir, 0.063, 0.007, tile_edge, 20, 6
    )

    flower(
        hip_end,
        lower_cap + rdir * 0.066,
        side, Z, rdir, 0.047,
        tile_relief, tile_edge, 6, 0.006
    )

hip_bodies.finish()
hip_trim.finish()
hip_end.finish()

# ============================================================
# BAODING -- ENLARGED MEDIUM-GREY STONE FINIAL
#
# The entire assembly is enlarged uniformly by 20% about its
# lower attachment point, then translated by the roof rise delta.
# All turned drums, beads, petals and the spire stay aligned.
# ============================================================

finial = Batch("Baoding | enlarged turned stone drums", C_FINIAL)
finial_detail = Batch("Baoding | enlarged mouldings and petals",
                      C_FINIAL)

lathe(
    finial, O,
    [(0.275, 7.396), (0.307, 7.437),
     (0.353, 7.486), (0.364, 7.518),
     (0.362, 7.552), (0.348, 7.573),
     (0.330, 7.585), (0.321, 7.613),
     (0.307, 7.632), (0.288, 7.639)],
    finial_stone, 56
)

lathe(
    finial_detail, O,
    [(0.348, 7.507), (0.369, 7.516),
     (0.371, 7.544), (0.356, 7.558)],
    finial_edge, 56
)

lathe(
    finial, O,
    [(0.258, 7.601), (0.250, 7.658),
     (0.243, 7.679), (0.238, 7.707),
     (0.246, 7.739), (0.259, 7.750),
     (0.262, 7.772), (0.253, 7.786),
     (0.230, 7.803), (0.207, 7.818)],
    finial_stone, 48
)

lathe(
    finial_detail, O,
    [(0.249, 7.637), (0.270, 7.650),
     (0.274, 7.672), (0.267, 7.690),
     (0.247, 7.701)],
    finial_edge, 48
)

lathe(
    finial, O,
    [(0.201, 7.787), (0.195, 7.832),
     (0.180, 7.857), (0.178, 7.881),
     (0.185, 7.907), (0.212, 7.919),
     (0.230, 7.936), (0.235, 7.962),
     (0.232, 7.991), (0.220, 8.010),
     (0.199, 8.020), (0.173, 8.030)],
    finial_stone, 48
)

lathe(
    finial_detail, O,
    [(0.212, 7.927), (0.242, 7.945),
     (0.246, 7.978), (0.242, 7.996),
     (0.226, 8.007)],
    finial_edge, 48
)

lathe(
    finial, O,
    [(0.149, 8.008), (0.139, 8.052),
     (0.132, 8.077), (0.132, 8.100),
     (0.145, 8.122), (0.170, 8.143),
     (0.187, 8.165), (0.194, 8.191),
     (0.194, 8.223), (0.186, 8.253),
     (0.169, 8.292), (0.150, 8.340),
     (0.130, 8.397), (0.110, 8.464),
     (0.091, 8.532), (0.073, 8.604),
     (0.058, 8.673), (0.045, 8.733),
     (0.034, 8.779), (0.024, 8.811),
     (0.014, 8.832), (0.006, 8.841)],
    finial_stone, 56
)

for radius, z, minor in [
    (0.288, 7.625, 0.009),
    (0.240, 7.712, 0.008),
    (0.231, 7.797, 0.007),
    (0.185, 7.905, 0.007),
    (0.154, 8.032, 0.008),
    (0.137, 8.102, 0.006)
]:
    torus(
        finial_detail, Z * z, Z,
        radius, minor, finial_edge, 42, 7
    )

for j in range(12):
    a = TAU * j / 12.0
    rdir = radial(a)
    t = Z.cross(rdir)

    points = [
        rdir * 0.332 + Z * 7.542,
        rdir * 0.336 + t * 0.034 + Z * 7.558,
        rdir * 0.311 + t * 0.038 + Z * 7.586,
        rdir * 0.287 + Z * 7.619,
        rdir * 0.311 - t * 0.038 + Z * 7.586,
        rdir * 0.336 - t * 0.034 + Z * 7.558
    ]

    extrude_polygon(
        finial_detail, points,
        rdir * 0.011, finial_edge
    )

# Transform actual mesh coordinates, leaving clean unit object scales.
def enlarge_finial(batch):
    revised_vertices = []

    for x, y, z in batch.verts:
        revised_vertices.append((
            x * FINIAL_SCALE,
            y * FINIAL_SCALE,
            FINIAL_ANCHOR_Z
            + APEX_DELTA
            + (z - FINIAL_ANCHOR_Z) * FINIAL_SCALE
        ))

    batch.verts = revised_vertices

enlarge_finial(finial)
enlarge_finial(finial_detail)

finial.finish()
finial_detail.finish()

# ============================================================
# STUDIO BACKGROUND AND CONTACT SHADOW PLANE
# ============================================================

world = bpy.data.worlds.new("Neutral grey photographic studio")
world.use_nodes = True
scene.world = world

wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()

world_output = wn.new('ShaderNodeOutputWorld')
world_output.location = (470, 0)

world_mix = wn.new('ShaderNodeMixShader')
world_mix.location = (245, 0)

world_light = wn.new('ShaderNodeBackground')
world_light.location = (-80, 70)
world_light.inputs['Color'].default_value = (
    0.735, 0.755, 0.800, 1.0
)

# Reduced ambient illumination for richer under-eave shadows.
world_light.inputs['Strength'].default_value = 0.355

# Keep the visible neutral background identical to the first pass.
background_color = (0.242, 0.234, 0.228, 1.0)

world_camera = wn.new('ShaderNodeBackground')
world_camera.location = (-80, -110)
world_camera.inputs['Color'].default_value = background_color
world_camera.inputs['Strength'].default_value = 1.0

light_path = wn.new('ShaderNodeLightPath')
light_path.location = (-330, 205)

wl.new(light_path.outputs['Is Camera Ray'], world_mix.inputs[0])
wl.new(world_light.outputs['Background'], world_mix.inputs[1])
wl.new(world_camera.outputs['Background'], world_mix.inputs[2])
wl.new(world_mix.outputs[0], world_output.inputs['Surface'])

ground_mat = bpy.data.materials.new("Soft grey seamless shadow ground")
ground_mat.use_nodes = True

gn = ground_mat.node_tree.nodes
gl = ground_mat.node_tree.links
gn.clear()

gout = gn.new('ShaderNodeOutputMaterial')
gout.location = (670, 0)

gmix = gn.new('ShaderNodeMixShader')
gmix.location = (450, 0)

gdiff = gn.new('ShaderNodeBsdfDiffuse')
gdiff.location = (190, 90)
gdiff.inputs['Color'].default_value = (0.147, 0.142, 0.136, 1.0)
gdiff.inputs['Roughness'].default_value = 0.85

gemit = gn.new('ShaderNodeEmission')
gemit.location = (190, -70)
gemit.inputs['Color'].default_value = background_color
gemit.inputs['Strength'].default_value = 1.0

ggeom = gn.new('ShaderNodeNewGeometry')
ggeom.location = (-630, 140)

glength = gn.new('ShaderNodeVectorMath')
glength.operation = 'LENGTH'
glength.location = (-410, 140)

gmap = gn.new('ShaderNodeMapRange')
gmap.location = (-140, 170)
gmap.inputs['From Min'].default_value = 2.45
gmap.inputs['From Max'].default_value = 6.7
gmap.inputs['To Min'].default_value = 0.17
gmap.inputs['To Max'].default_value = 1.0

try:
    gmap.clamp = True
    gmap.interpolation_type = 'SMOOTHERSTEP'
except Exception:
    pass

gl.new(ggeom.outputs['Position'], glength.inputs[0])
gl.new(glength.outputs['Value'], gmap.inputs['Value'])
gl.new(gmap.outputs['Result'], gmix.inputs[0])
gl.new(gdiff.outputs[0], gmix.inputs[1])
gl.new(gemit.outputs[0], gmix.inputs[2])
gl.new(gmix.outputs[0], gout.inputs['Surface'])

ground_mesh = bpy.data.meshes.new("Studio ground mesh")

ground_mesh.from_pydata(
    [(-100.0, -100.0, 0.0),
     (100.0, -100.0, 0.0),
     (100.0, 100.0, 0.0),
     (-100.0, 100.0, 0.0)],
    [], [(0, 1, 2, 3)]
)

ground_mesh.materials.append(ground_mat)
ground_mesh.update()

ground = bpy.data.objects.new("Seamless neutral ground", ground_mesh)
C_STUDIO.objects.link(ground)

# ============================================================
# PHOTOGRAPHIC LIGHTING
#
# Original positions, sizes and directions retained.
# Lower fill and front bounce increase tonal separation.
# ============================================================

def aim_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def area_light(name, location, target, power, size,
               color, shape='DISK', size_y=None):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = power
    data.color = color

    try:
        data.shape = shape
    except Exception:
        data.shape = 'DISK'

    data.size = size

    if size_y is not None:
        try:
            data.size_y = size_y
        except Exception:
            pass

    obj = bpy.data.objects.new(name, data)
    C_STUDIO.objects.link(obj)
    obj.location = Vector(location)
    aim_at(obj, target)

    return obj

area_light(
    "Key | large upper-left softbox",
    (-5.7, -6.9, 11.0),
    (0.0, 0.0, 4.05),
    1250.0, 5.2,
    (1.0, 0.918, 0.838)
)

area_light(
    "Fill | reduced front-right softbox",
    (5.9, -5.5, 7.1),
    (0.0, 0.0, 3.9),
    675.0, 4.8,
    (1.0, 0.960, 0.918)
)

area_light(
    "Rim | upper rear ceramic highlights",
    (3.2, 3.0, 10.8),
    (0.0, 0.0, 5.4),
    1160.0, 4.1,
    (0.886, 0.932, 1.0)
)

area_light(
    "Front bounce | carved timber detail",
    (-0.7, -7.3, 3.4),
    (0.0, 0.0, 3.5),
    180.0, 4.8,
    (1.0, 0.840, 0.720),
    'RECTANGLE', 3.2
)

# ============================================================
# CAMERA -- ORIGINAL POSITION, LENS AND FRAMING
# ============================================================

camera_data = bpy.data.cameras.new("Pavilion portrait camera")
camera = bpy.data.objects.new(
    "Camera | near-frontal three-quarter view",
    camera_data
)

C_STUDIO.objects.link(camera)
scene.camera = camera

camera_data.type = 'PERSP'
camera_data.lens = 70.0
camera_data.sensor_width = 36.0
camera_data.sensor_fit = 'HORIZONTAL'
camera_data.clip_start = 0.05
camera_data.clip_end = 250.0

camera_distance = 21.35
camera_azimuth = radians(0.72)
camera_elevation = radians(10.2)

camera.location = (
    camera_distance * sin(camera_azimuth),
    -camera_distance * cos(camera_azimuth),
    camera_distance * math.tan(camera_elevation)
)

aim_at(camera, (0.0, 0.0, 4.205))

try:
    camera_data.dof.use_dof = False
except Exception:
    pass

# ============================================================
# FINALIZE, SAVE AND RENDER
# ============================================================

scene.render.filepath = "D:/repos/modelingtest/astra/render.png"

try:
    scene.render.use_file_extension = True
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 15
except Exception:
    pass

bpy.context.view_layer.update()

mesh_objects = [
    obj for obj in scene.objects if obj.type == 'MESH'
]

approx_triangles = sum(
    sum(max(0, len(poly.vertices) - 2) for poly in obj.data.polygons)
    for obj in mesh_objects
)

finial_tip_z = (
    FINIAL_ANCHOR_Z
    + APEX_DELTA
    + (8.841 - FINIAL_ANCHOR_Z) * FINIAL_SCALE
)

print("--------------------------------------------------")
print("Procedural Chinese hexagonal pavilion -- polish pass")
print("Mesh objects:", len(mesh_objects))
print("Base mesh triangles:", approx_triangles)
print("Roof rise multiplier:", ROOF_RISE_SCALE)
print("Roof apex increase:", round(APEX_DELTA, 4))
print("Finial multiplier:", FINIAL_SCALE)
print("Finial tip height:", round(finial_tip_z, 4))
print("Barrel tile height:", BARREL_HEIGHT)
print("Output directory:", OUTPUT_DIR)
print("--------------------------------------------------")

bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/astra/pavilion.blend")
bpy.ops.render.render(write_still=True)
```