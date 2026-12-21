You are an expert Blender technical artist. I have attached a reference photo/render of a traditional Chinese hexagonal pavilion (a stone-based, red-lacquered wood pavilion with a grey tiled, upturned-eave roof). Your job is to write a single Blender Python script that procedurally builds a faithful, detailed 3D model of this pavilion and renders a preview image from the same viewing angle as the reference.

## Execution environment
- Blender 5.3.0, run headless as: `blender --background --factory-startup --python <script>.py`
- Inside Blender: Python 3.11 with `bpy`, `bmesh`, `mathutils`, `math`, `random` available. No external assets, no addons, no network access, no image textures on disk. Everything procedural.
- Blender 5.x API notes: render engine ids are `'CYCLES'`, `'BLENDER_EEVEE'`, `'BLENDER_WORKBENCH'`. Principled BSDF inputs use 4.x/5.x names: `'Base Color'`, `'Metallic'`, `'Roughness'`, `'IOR'`, `'Alpha'`, `'Normal'`, `'Coat Weight'`, `'Transmission Weight'`, `'Emission Color'`, `'Emission Strength'` (NOT the old `'Subsurface'`, `'Specular'`, `'Sheen'`, `'Transmission'`). `mesh.use_auto_smooth` no longer exists in 4.1+; use smooth shading via `polygons.foreach_set('use_smooth', ...)` or the `Smooth by Angle` modifier / `bpy.ops.object.shade_smooth_by_angle`. `scene.cycles` is available. `bpy.ops.wm.read_factory_settings(use_empty=True)` works in background mode to start from an empty scene.

## What to model (study the reference image carefully)
A traditional Chinese hexagonal pavilion (ting), miniature/hand-crafted look:
1. **Plan**: hexagonal layout (6 columns, 6 roof hips, hexagonal platform).
2. **Stone platform**: two-tier light-grey granite hexagonal base — a wide low bottom step with chamfered/beveled edges and a slightly smaller upper slab with a beveled top rim; subtle stone block segmentation lines on the risers are a plus.
3. **Columns**: 6 round, red-lacquered wooden columns (deep vermilion), slightly tapered, each standing on a small round light-grey stone plinth (column base disc). Columns are relatively tall and slender.
4. **Railings**: between the columns, low red wooden balustrades (except the two front-facing bays, which are open as the entrance). Each railing has a top handrail, bottom rail, small square posts, and a Chinese geometric fretwork (lattice) panel built from thin red bars forming interlocking rectangular meander patterns.
5. **Upper woodwork**: above the columns, red architrave beams linking the capitals; under the beams, decorative hanging openwork lattice panels / friezes (the red rectangular fretwork panel running between column tops) with carved spandrel brackets (que-ti) at the columns. Carved bracket sets / corbels sit on the column tops supporting the eaves; the outer corner brackets are a darker carved brown-gold wood with a dragon-head / scroll silhouette.
6. **Roof**: six gently concave sweeping slopes covered in bluish-grey ceramic barrel tiles. Rows of semi-cylindrical ridge tiles run down each slope, ending at the eave in round end-caps/drip tiles. The six hip ridges are thick raised ridges that curve and sweep out to upturned eave corners/tips. The roof has deep overhang with visible round rafter ends under the eave.
7. **Finial (baoding)**: at the roof apex, a grey stone finial: a stacked ring/moulded base (two or three diminishing drums) topped by a pointed teardrop/spire.
8. **Materials** (all procedural, Principled BSDF, subtle noise/bump detail is welcome):
   - Red lacquer wood: deep vermilion (~sRGB 0.55, 0.10, 0.06), roughness ~0.35–0.5, slight variation.
   - Carved bracket wood: darker brown/ochre-gold (~0.35, 0.22, 0.10).
   - Stone base: light warm grey granite (~0.62, 0.60, 0.57), roughness ~0.85.
   - Roof tiles: bluish grey ceramic (~0.42, 0.45, 0.48), roughness ~0.6.
   - Finial: medium grey stone (~0.5, 0.5, 0.5).
9. **Backdrop & lighting**: plain neutral medium-grey studio background (like the reference, roughly sRGB 0.5 grey), soft key light from upper-left, soft fill from the right, gentle contact shadow under the platform (you may add a neutral grey ground plane or shadow catcher). No harsh colors.
10. **Camera**: square 768×768 image; 3/4 view matching the reference: camera in front of a flat-front facet with a slight elevation (roughly 10–15° above horizontal), showing the front opening, two front columns, the side columns, and the full roof and finial with a little margin around the model; fairly long lens (~50–70 mm) to avoid strong perspective distortion.

## Quality bar
The rendered result should be immediately recognizable as a detailed miniature of the reference — sculpted roof curvature with upturned corners, proper tile ribs, convincing fretwork railings, brackets and finial — NOT a crude block-out. Use bmesh, arrays, screw/revolve, solidify, bevel, and loops to create rich detail efficiently. Keep polygon counts sensible (target well under ~1–2 million triangles total) and keep total build + render time under ~2 minutes.

## Script contract (must follow exactly)
- Self-contained: imports at top, ends with saving the .blend and rendering the PNG. No external files. Deterministic (`random.seed(42)` if using random).
- Remove everything from the default scene first (`bpy.ops.wm.read_factory_settings(use_empty=True)` is fine).
- Set render: `scene.render.engine = 'CYCLES'`, `scene.cycles.samples = 96`, `scene.cycles.use_adaptive_sampling = True`, `scene.cycles.use_denoising = True` (OpenImageDenoise), `scene.render.resolution_x = 768`, `scene.render.resolution_y = 768`, `scene.render.resolution_percentage = 100`, `scene.render.image_settings.file_format = 'PNG'`. Leave render device default (CPU).
- Set color management view transform to `'AgX'` if available (fallback try/except), look `'AgX - Medium High Contrast'` if available, or leave default.
- Save file: `bpy.ops.wm.save_as_mainfile(filepath="D:/repos/modelingtest/openrouter/pavilion.blend")`
- Render: `scene.render.filepath = "D:/repos/modelingtest/openrouter/render.png"`, then `bpy.ops.render.render(write_still=True)` — and this must be the LAST statement, so the render runs.
- Guard risky calls (e.g. color management look names, modifier names) with try/except so the script never crashes on minor enum differences in Blender 5.3.
- Common crash pitfalls to avoid: assigning to `obj.active_material` incorrectly, using removed properties (`use_auto_smooth`, `cycles.device` strings, old Principled input names), calling `bpy.ops.object.*` without a valid active object in context, zero-length / degenerate normals from bmesh (`bmesh.ops.recalc_face_normals`), joining objects with modifiers unapplied where it matters.
- Your entire reply must contain exactly ONE ```python code block with the complete runnable script (no placeholders, no "..." elisions, no truncation). You may put a very short plan above the code block, nothing else.
