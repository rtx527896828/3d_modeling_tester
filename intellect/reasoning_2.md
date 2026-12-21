The user says the script crashed because materials were created before clean(). I need to fix ordering: call clean() at the very beginning. Also audit for other create-before-reset issues. Everything else (objects, lights, camera, world) is created after clean() if clean() is first. But clean() also removes worlds — I create world inside clean(). Also `bpy.ops.wm.read_factory_settings(use_empty=True)` wipes data blocks; if clean() is called first, all subsequent bpy.data creations are fine.

But wait — there's a subtlety: `mat()` creates materials, and after read_factory_settings they'd be wiped. If clean() first, fine. Also lights: bpy.data.lights.new after clean — fine.

Also note: in the railing section I had leftover junk code (`bm_holder := bmesh.new()` inside `if False else None`... actually `add_box(...) if False else None` — that's weird syntax: `add_box(bm_holder := bmesh.new(), ...) if False else None` — wait I wrote `add_box(bm_holder := bmesh.new(), (c.x, c.y, PLAT_TOP + 0.75), 0.12, 0.12, 0.8) if False else None` — actually the walrus creates a bmesh and never frees it — leaks but harmless? Actually it creates bmesh.new() which isn't freed... memory leak minor. Actually the line: `add_box(bm_holder := bmesh.new(), ...) if False else None` — Python evaluates conditional expression: condition False, so it evaluates `None` branch; but wait, in a conditional expression `A if False else None`, A is not evaluated. So `add_box(...)` is not called but `bm_holder := bmesh.new()` — hmm, in `A if cond else None`, the walrus is inside A which isn't evaluated. So nothing happens. Fine.

Actually let me re-check: I wrote `add_box(bm_holder := bmesh.new(), (c.x, c.y, PLAT_TOP + 0.75), 0.12, 0.12, 0.8) if False else None`. Conditional expression: the true-branch is not evaluated when condition false. So fine.

Also `lathe(bm, [(0.052, 0.0)], segs=8) if False else None` — fine.

Also `fret_boxes` has `add_box(...) if False else None` inside loop — fine.

The main fix: move clean() before material creation. But there's another ordering issue: clean() calls bpy.ops.wm.read_factory_settings(use_empty=True) in background mode — the note says it works. Also within clean() I remove all worlds and create new world — fine since done after factory reset.

But wait: there's another issue — `bpy.context.scene.world = world` after read_factory_settings; fine.

Another ordering issue: the ground, camera, lights are created after materials — fine once clean() is first.

But also: `mat()` called at lines 124-131 before clean() at 133 — fix by moving clean() call before mat definitions? But clean() references bpy.ops... The instruction: call clean() at very beginning. But clean() itself creates a world via bpy.data.worlds.new — that's after read_factory_settings so fine.

However, there's another subtle issue: read_factory_settings(use_empty=True) — does it reset scene? It wipes data blocks. After it, `bpy.context.scene` still valid. Setting scene.world works.

Also, another ordering issue: in clean() I remove worlds then create new — but factory reset already... fine.

Also potential issue: materials appended to objects — ob.data.materials.append(STONE) where STONE is material created after clean. Fine.

One more: `scene.render.filepath` set after lights... fine.

Another crash pitfall: `bmesh.ops.transform` on bm with verts=bm.verts — signature: bmesh.ops.transform(bm, matrix=M, verts=bm.verts) — I passed verts=bm.verts as keyword? I wrote `bmesh.ops.transform(bm, verts=bm.verts, matrix=M)` — that's fine order kwargs.

Also `tube_seg` uses `q.to_track_quat("-Z","Y").to_matrix().to_4x4()` then sets translation — fine.

`add_box` uses R @ (Vector(...)+c) where R is Matrix.Identity(4) — fine.

In fret_boxes, `bar` closure references origin etc. `add_box(bm, c, ...)` — bm from outer scope param. fine.

Potential bug: `hex_prism` cap faces: `bm.faces.new([vb[i] for i in range(6)][::-1])` — winding might be off but recalc normals attempted. OK.

The user only asked: fix ordering, audit create-before-reset issues, return complete corrected script, geometry unchanged. So I should just reorder: put clean() call at top (before mat()), keep everything else. But careful: clean() creates world named "World" — after read_factory_settings there may already be a world; I remove all worlds first, then create. Fine.

But also: read_factory_settings wipes materials created before it — with clean first, no materials exist yet. Also objects: everything created after. But note: `bpy.ops.wm.read_factory_settings(use_empty=True)` in background mode — the note says works.

One more ordering issue to audit: the default scene camera? use_empty=True empties scene so no camera; we create our own. Also `scene.camera = camob` after linking — fine.

Another: lights created after clean — fine. The `light()` helper creates ob without... fine.

Also: after read_factory_settings, bpy.context.scene might be a new scene; we set attributes later at render settings section — fine.

Another subtle: in clean(), I remove worlds then set scene.world = world. But read_factory_settings(use_empty=True) might leave scene with no world? We set it anyway.

Also `bpy.data.worlds.remove(w)` while iterating list copy — I used list(bpy.data.worlds) — fine.

Let me also double check the finial spire lathe profile: prof computed with tt, rr... prof[0]=(0.16,0.0) replaced; lathe caps bottom if profile[0][0]>1e-4 → 0.16>0 creates cap face with ring verts order maybe degenerate winding; recalc normals try/except handles? A face with verts in order around ring... cap_bot = rings[0][j] for j in range(segs) in order — fine winding maybe inverted; bmesh recalc handles.

Anyway, geometry unchanged — just reorder. The reply must contain exactly one python code block, complete script, no elisions, short plan above allowed ("You may put a very short plan above the code block, nothing else").

So my reply: brief note about fix, then one code block with full script reordered: clean() called at very top before material creation. Also audit: any other create-before-reset? The mat() calls, world creation inside clean happens after reset inside clean itself — order within clean: read_factory_settings first, then remove worlds, create world. Good.

But careful: within clean(), `bpy.ops.wm.read_factory_settings(use_empty=True)` requires context in background — fine per note.

One more: the railing section references `bm` variable name reused; also `bm_holder := bmesh.new()` inside walrus not evaluated — but flake? Keep as is to keep geometry unchanged? The user said geometry unchanged; I can keep those weird lines or clean them slightly. I'll keep them to honor "geometry unchanged" but maybe remove the dead `if False else None` clutter? Changing them doesn't change geometry. I'll keep script identical except ordering. Actually simpler to just move clean() to top before mat definitions and also before clean's own world stuff. But clean() defined after mat? Order in script: helpers, mat def, clean def, then calls. I'll restructure: define clean() before mat(), call clean() before mat() calls.

Let me rewrite the whole script with clean() called first.

Also check: `scene = bpy.context.scene` used in render section; also camob linked to scene.collection — after factory reset, scene.collection exists.

One more potential create-before-reset: none else since clean is first statement executed (after imports). But `random.seed` fine.

Also: the note "bpy.ops.wm.read_factory_settings(use_empty=True) works in background mode to start from an empty scene" — good.

Write the full script.