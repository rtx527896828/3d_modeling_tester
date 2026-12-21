Remove flared skirt. Make finial's bottom drum plunge straight down into roof cone: plain vertical cylinder radius ~0.27, extending z ≈ APEX_Z-0.85 to APEX_Z+0.02 constant radius. Keep upper finial mouldings stacked on top as before - just replace collar/skirt part.

Start tile ribs at s=0.03 (already 0.03 in previous version - check: rib_stations = [0.03, ...] yes already. Keep.)

Need return complete final script in ONE python code block (no elisions).

We need replicate previous script but with finial change.

Previous finial section:

make_lathe("FinialCollar", [
    (APEX_Z - 0.30, 0.50), (APEX_Z - 0.18, 0.42), (APEX_Z - 0.06, 0.35),
    (APEX_Z + 0.02, 0.30), (APEX_Z + 0.12, 0.29)
], FINIAL, segments=24)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.29, depth=0.20, location=(0.0, 0.0, APEX_Z + 0.20))
prim_link(FINIAL)
...

Replace with: vertical cylinder radius 0.27 from APEX_Z-0.85 to APEX_Z+0.02. So depth = 0.87, center = APEX_Z -0.415 . Compute: top - bottom = 0.02 - (-0.85)=0.87. Center = (top+bottom)/2 = APEX_Z -0.415.

Use bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.27, depth=0.87, location=(0,0,APEX_Z-0.415)) prim_link(FINIAL)

Then keep upper drum etc. Previous upper drum at APEX_Z+0.20 depth 0.20 radius 0.29 - that sits from 0.10 to 0.30 relative. Slight overlap fine. Torus at +0.33, etc.

Ensure rib stations start 0.03 - already.

Nothing else changes.

Need output exactly ONE python code block. Probably no extra text? Previous instructions: entire reply must contain exactly ONE ```python code block. Safer to output only code block.

Copy full script from previous, only finial section changed.

Double-check previous script details to reproduce faithfully.

I'll reproduce full script.

Potential pitfalls: Ensure make_cylinder etc unchanged.

Let's assemble final script identical to previous except finial collar replacement.

Previous script content: I need scroll memory. I have it in context. Reproduce carefully.

Structure:

imports, reset, srgb, make_mat, materials, helpers, lattice, backdrop, platform, columns..., roof math, shell, ribs, rafters, hip, finial, lights, camera, render.

Ensure rib_stations first is 0.03.

Finial replacement:

# ---------------------------------------------------------------- finial: plunging base drum
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.27, depth=0.87, location=(0.0, 0.0, APEX_Z - 0.415))
prim_link(FINIAL)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.29, depth=0.20, location=(0.0, 0.0, APEX_Z + 0.20))
...

Keep rest.

Output only code block.