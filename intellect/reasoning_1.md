Let me carefully plan this script. This is a big task. I need to write a single Python script that procedurally builds a hexagonal Chinese pavilion with all details, materials, camera, lighting, and renders.

Let me think about the structure:

1. Scene setup: read_factory_settings(use_empty=True)
2. Build everything procedurally with bmesh/mathutils
3. Materials with Principled BSDF
4. Camera, lights, backdrop
5. Save blend, render PNG

Key geometry:

**Platform**: two-tier hexagonal light-grey granite. Hexagon with radius for lower step, chamfered edges, upper slab smaller. Vertical block joints on risers.

**Columns**: 6 round red columns at hexagon vertices (radius R_col ring). Tapered, standing on small round pale stone plinth discs.

Hexagonal layout: 6 columns at angles 0, 60, 120, ... Actually with a flat-front facet facing camera: camera on facet normal axis. Let's set hexagon with one facet facing -Y (front). Hexagon vertices at radius R: angle = 30° + k*60°? Let me think: for a hexagon with flat front facing -Y, vertices at angles 0°, 60°, ... rotated. Let's just place columns at radius R_col_ring at angles k*60° offset so that two columns are symmetric about front axis.

Camera: "camera in front of a flat-front facet with slight elevation". Front bay between front two columns is open (entrance). Five non-front bays have railings... wait: "low red wooden railings in the five non-front bays" — but also "except the two front-facing bays, which are open as the entrance" in section 4. Hmm, contradictory: description says railings in five non-front bays, and front bay open. Section 4 says "except the two front-facing bays, which are open as the entrance". With hexagonal pavilion viewed from flat front facet: the front facet bay is open entrance; maybe the two adjacent front-facing bays also open? The visual description says "the front bay between them is open (entrance) and you can see through to the two back columns and the back railing." So only front bay open. Section 4's "two front-facing bays" — hmm. Let me just make the front bay open; maybe also the two bays flanking... Actually to be safe: front bay open (entrance). The description item 4: railings between columns except two front-facing bays open as entrance. Hmm — with a hexagon, flat-front view: the front facet is one bay. The "two front-facing" could refer to... the hexagonal pavilion has 6 bays; from the front, the front bay faces camera. Perhaps they mean the front bay plus... Let me re-read: "Railings: between the columns, low red wooden balustrades (except the two front-facing bays, which are open as the entrance)." 

Given visual: front bay open, you see through to back columns and back railing. I'll open the front bay and maybe the two adjacent bays? No — "you can see through to the two back columns and the back railing" suggests only front bay open; otherwise more openness. But "two front-facing bays"... In a hexagonal pavilion viewed flat-front, the front facet bay faces camera head-on; the two bays adjacent to it face diagonally. Hmm, "two front-facing" might be a mistake. I'll open the front bay only, and the two bays flanking front... Actually the visual says the front bay between the two front columns is open. So one bay open. Let me just do front bay open only. Actually wait — maybe open the front bay and the two adjacent side-front bays? That would make "two front-facing bays" open... no.

Hmm, to follow description literally: "low red wooden railings in the five non-front bays" — 6 bays total, 5 non-front have railings, so front bay open. Section 4 exception contradicts; I'll go with front bay open, five bays railed. That matches visual description ("the front bay between them is open").

Wait, but "you can see through to the two back columns and the back railing" — through front opening you see back columns and back railing. Good, consistent with one open bay.

Railing structure: top handrail (thick), bottom rail, small square end posts, fretwork lattice panel of thin red bars forming interlocking rectangles meander pattern. The "?? pattern" and Chinese meander/fretwork like 回 (hui) pattern interlocking rectangles. I'll build a lattice with vertical bars and horizontal bars forming interlocking rectangles — e.g., a grid of thin red bars: vertical stiles and horizontal rails offset to form interlocking rectangles. Simple approach: create a panel with a pattern of thin square bars: horizontal bars at several heights spanning between posts, vertical bars between them offset alternately, creating rectangle meander. Or simpler: a grid where rectangles interlock like a key/fret pattern. Let me do: between posts, panel region; pattern: vertical thin bars at positions forming pairs, horizontal bars connecting to create interlocking rectangles. I can generate with a small grid: cells with bars on edges forming rectangles that interlock (like brick of rectangles offset). E.g., two columns of rectangles offset vertically creating meander. I'll implement a simple fret: vertical bars at x offsets [0.15,0.5,0.85]... Let me just make a lattice: horizontal rails every 0.08 height spanning full width, vertical bars between, alternating offset — creates rectangles. Good enough "interlocking rectangles".

Actually simpler robust approach: build the railing panel as a mesh where I create thin boxes: two vertical end posts (square), top handrail box, bottom rail box, and fretwork: a series of thin red bars forming pattern. I'll construct fret with code: horizontal bars at heights h_i spanning between posts, vertical short bars connecting ends alternately -> interlocking rectangles like a chain. Let me define pattern: repeat unit of rectangle width w: vertical bar at left, horizontal bar top connecting to right vertical bar... chain of rectangles sharing... "interlocking rectangles (the fretwork pattern is clearly visible, like a ?? pattern)" — 回 pattern is nested rectangles. Chinese meander 回纹: interlocking spirals/rectangles. I'll do nested/offset rectangles: outer rectangle bar, inside offset smaller rectangle bar, connected — like 回. Per bay width ~ maybe 2-3 repeat units.

Let me not overthink; visible pattern of thin red bars forming interlocking rectangles. I'll create per bay: posts at ends, top handrail thick box spanning posts, bottom rail box, and lattice panel: grid of thin bars: vertical bars every ~0.1 of bay width alternating heights... 

I'll implement: fret pattern generator using segment boxes: define polyline of a meander and thicken. E.g., a square wave meander: horizontal segments at top and bottom connected by vertical segments at alternating positions → interlocking rectangles. Let me just hand-code a pattern: for bay width W, height H_panel: bars:
- vertical bars at x = 0.2W, 0.4W, 0.6W, 0.8W full height? that's a grid.
Interlocking rectangles: vertical bars at x=0.15W and 0.35W spanning lower half; horizontal bar at y=0.5H spanning 0.15W-0.35W... creating rectangles offset. Honestly, a grid of thin bars with alternating full/partial heights gives interlocking rectangles look. I'll do: vertical bars at 5 positions full height; horizontal bars at 3 heights but each horizontal bar only spans between alternating verticals (skip every other gap) creating meander. Eh.

Let me do a concrete meander: classic 回纹 (hui pattern) as interlocking "L" / spiral. I'll generate: repeat unit width u: rectangle outline at [0,u]x[0,h] but with openings... 

Simplest visually convincing: nested rectangles 回: outer rectangle thin bar, inner smaller rectangle thin bar, rotated alternating offset horizontally per unit. Per bay: two units.

I'll code: for each unit i: outer rect from (x0,y0) to (x0+w, y0+h) made of 4 thin bars; inner rect inset by d made of 4 thin bars; next unit offset. That's clearly interlocking nested rectangles. Good.

Bays: 6 bays between adjacent columns around hexagon. Bay width = chord between columns.

**Upper woodwork**: above columns red architrave beam ring connecting capitals; under beams hanging openwork lattice frieze ~0.4 units tall between columns; carved spandrel brackets (que-ti) at columns hugging columns.

**Corbel brackets** at column tops: chunky carved brackets darker brown-ochre/gold wood, dragon-head scroll silhouette, clustered around column capital protruding outward supporting eave.

**Roof**: six slopes concave profile steep at top flattening toward eave; barrel tiles rows of semi-cylindrical ribs running down slope ending at eave in round end-caps; hip ridges thick rounded rolls apex to eave corners curving up into upturned tips; eave line sweeps upward toward corners ~0.3 uplift; deep overhang; small round rafter ends under eave visible; underside dark shadowed wood.

Roof construction: this is the hard part. Hexagonal pavilion roof: 6 hip ridges from apex to 6 eave corners. Each slope between two hip ridges is a curved surface with barrel tiles.

Approach: build roof as 6 wedge sectors. For each sector between hip ridge directions θ1, θ2 (adjacent column directions). Eave corners at radius Re ~1.25-1.4x column ring radius, uplifted at corners. Apex at center top.

Let me define parameters:
- Total height ~ 100% scale. Let's set unit: pavilion total height H_total. Use base scale in meters, e.g., column height 4 units... Let me set actual sizes: let ground platform base radius ~2.2, columns ring radius Rc = 1.9? Let me define: hex column ring radius R_col = 2.0. Eave corner radius ~1.3*2.0=2.6.

Heights: platform ~11% of total. columns ~40%, roof ~28%, finial ~20% of total height. Total = say 10 units? Let's just define absolute: platform height 1.1 (two tiers), columns height 4.0 from platform top, roof structure above columns... Actually percentages: platform 11%, columns 40%, roof 28%, finial 20% sums 99%. So if total height H: platform 0.11H, columns 0.40H (from platform top? or including?), roof 0.28H, finial 0.20H.

Let H = 10: platform 1.1 tall; columns 4.0 tall standing on platform (from platform top to architrave top?); roof 2.8; finial 2.0 (from roof apex). Total = platform 1.1 + columns 4.0 + roof 2.8 + finial 2.0 = 9.9 ≈ 10 with small gap. Fine.

Camera elevation ~10-15° above horizontal, lens 55-70mm, model fills 82% frame height with margins. I'll place camera at distance to fit; compute bounding sphere radius ~ eave corner radius 2.6 plus height 10 → distance via fov. Simpler: place camera at z=~ height*0.6 at distance ~ 16 units, then adjust with margin check... I'll just eyeball: camera at (0, -D, z) with D such that frame covers. I can compute using camera angles: vertical fov for 55mm on square sensor: fov = 2*atan(0.5*36/55) ≈ 2*18.1° = 36.2°? For square 768x768, sensor width used... default sensor fit auto. Let me just place camera far enough: D = 22, height 6? elevation angle atan(6/22)=15°. Then check margins by trial... can't trial. I'll compute bounding: object height from platform bottom (z=0?) Let me set platform bottom at z=0, total height ~9.9 at finial tip z≈9.9+platform... let me just define coordinates concretely.

Let me set up coordinates: platform bottom z=0. Platform: lower step height 0.65, upper slab 0.45 → platform top z=1.1. Columns from z=1.1 to 1.1+4.0=5.1 (capital top / architrave). Roof from ~5.1 to apex. Roof height 2.8: eaves at z≈5.3? and apex at 5.1+2.8=7.9? Hmm roof 28% of total: apex at z = 1.1+4.0+2.8 = 7.9. Finial from 7.9 to 7.9+2.0=9.9. Total height 9.9 from ground. Platform 1.1/9.9=11% ✓.

Columns 40%: 4.0/9.9 = 40% ✓. Roof 28%: 2.8 ✓. Finial 20%: 2.0 ✓. 

Camera: to have 82% frame height filled with 9.9 tall object, margins 8% top and bottom → object occupies 84%? "fills about 82% of frame height, centred... finial tip ~8% margin above, base ~8% below" — hmm 8+8=16 margin, 84% fill; says 82%, close enough. Let me frame height 9.9/0.84 ≈ 11.8 units visible height at object distance.

Camera elevation 10-15°. Let camera at distance D along -Y, height z_cam. Visible height at pavilion: roughly D * tan(vfov/2)*2 projected... Let me just choose: camera (x=0? No—3/4 flat-front view: camera on facet normal axis means directly front? "seen from a 3/4 flat-front view: one hexagonal facet faces the camera head-on (camera on the facet normal axis, elevation about 10 deg above horizontal, 55-70mm lens), so the two front columns are symmetric left/right of centre".

Hmm "3/4 flat-front view" with camera on facet normal axis — so camera looks straight at front facet, not 3/4 rotated? But then "Two more outer columns are visible at the far left/right edges" — with flat front view of hexagon, you'd see front facet columns at edges... For a hexagon with flat front facet, viewing along facet normal: front facet spans the middle, its two columns at left/right of centre symmetric; behind, the hexagon widens? Actually viewing along normal of front facet of hexagon: front facet columns at ±(R*sin30)=±R/2 from center? Let me set hexagon with flat front facet facing -Y (camera at -Y looking +Y). Vertices: front facet endpoints at angles 240°? Let me compute: hexagon with vertices at angles 30+60k? 

Let me define hexagon circumradius Rc: vertices at angle θ_k = 30° + 60k? For flat-top... I want a facet perpendicular to -Y axis: facet normal along -Y means facet is horizontal line y = const. Hexagon vertices: (Rc cosθ, Rc sinθ). Facet facing -Y: the bottom edge y=-Rc*? For hexagon with vertices at θ=0,60,...: vertex at 270°? Let me just place vertices at angles k*60 starting from -30°? 

Simplest: columns at angles 0°,60°,120°,180°,240°,300° around origin, radius Rc. Front = negative Y direction. Facet between columns at 240° and 300°: midpoint direction 270° = -Y. That facet faces -Y. Its normal axis is -Y. Camera at -Y looking +Y sees that facet head-on. Columns at 240° and 300° symmetric about -Y axis? Column at 240°: (Rc cos240, Rc sin240) = (-Rc/2, -Rc*0.866). Column at 300°: (Rc/2, -Rc*0.866). Yes symmetric left/right of centre (x=0). Front bay between them open entrance ✓. Back columns at 60° and 120° visible through opening ✓. Outer columns at 0° and 180° at far left/right edges ✓ ("Two more outer columns are visible at the far left/right edges"). 

So columns at angles k*60°, k=0..5. Front facet columns at 240°(k=4), 300°(k=5). Hexagon circumradius Rc=2.0 say. Flat facet distance from center = Rc*cos(30°)=1.732. 

Camera on facet normal axis: position (-Y side) at (0, -D, z). Looking at origin direction +Y. But "3/4 flat-front" hmm—maybe slight rotation? The description: camera on facet normal axis, elevation 10°, lens 55-70mm. Two front columns symmetric left/right of centre ✓ with camera on axis. Outer columns at far left/right edges: columns at 0° (x=Rc,y=0) and 180° visible at edges ✓ plausible.

But wait "3/4 view" typically rotated. The description explicitly says camera on facet normal axis. Follow it: camera at (0,-D,z) looking toward origin. Maybe rotate slightly? "camera on the facet normal axis" — no rotation. OK.

Hmm, but then "showing the front opening, two front columns, the side columns, and the full roof and finial" consistent.

Let me set D: want lens 55-70mm. Let's use 60mm. Sensor 36mm wide default, square render 768x768 with sensor fit... default sensor_fit AUTO fits width? For square, vertical fov = 2*atan(36/2/60)= 2*atan(0.3)=33.4° if fit width; with square image and auto fit... Let me not fuss; choose D so pavilion subtends ~ correct. Object height 9.9, plus platform maybe extends below z=0? Ground plane at z=0 under platform bottom. Visible height needed ≈ 9.9*1.16 ≈ 11.5 (with margins) plus ground contact shadow below base ~ small. Let me target visible half-height ~6.2 at object. tan(vfov/2)*D = 6.2 → with vfov 33.4°: tan(16.7°)=0.3 → D=20.7. Elevation 10°: z_cam = D*tan(10°)=3.65? But camera height should be such that pavilion centred vertically in frame: center of pavilion height ~4.95 at z≈? pavilion from 0 to 9.9, center 4.95. Camera at elevation 10° looking at center: camera z = center_z + D*tan(10°)? If looking direction horizontal toward center at z=4.95: camera at z=4.95+D*tan10=4.95+3.65=8.6, distance 20.7. Frame center at pavilion center height 4.95 → margins: top of frame at 4.95+6.2=11.15, finial tip 9.9 → margin 1.25/12.4? fine ~10%? Let me just go: camera (0, -21, 8.5), looking at (0,0,4.8) with 60mm lens. Elevation angle from camera to pavilion center: atan((8.5-4.8)/21)=10° ✓.

I'll add TrackTo constraint or just set rotation via math: camera direction from camera to target; compute rot with mathutils. Simpler: set camera.location, then camera.rotation_euler computed: point camera -Y toward target: direction d = target-cam, normalized; use camera.look_at? In Blender Python: `camera.matrix_world` ... easiest: add `bpy.ops.object.constraint` TrackTo? Or compute Euler from direction: camera default looks -Z? Blender camera looks along -Z of its local. So align camera -Z to d. Use `camera.rotation_euler = d.to_track_quat('-Z','Y').to_euler()`. Yes mathutils Vector.to_track_quat exists.

Now the roof. Let me design carefully.

Roof: hexagonal plan. Apex at center (x=0,y=0) at z=7.9? Actually apex where hip ridges meet + finial base. Let apex z_a = 7.9 (top of roof structure). Six hip ridges from apex to eave corners. Eave corners: at radius Re=1.3*Rc=2.6, at angles k*60°, at eave height z_eave_corner uplifted ~0.3 relative to mid-eave? "the eave line sweeps upward toward each corner (~0.3 units uplift)". So eave at corner is higher than mid-eave by 0.3. Eave height overall: eaves at z≈5.3? Roof slopes from eave up to apex. Let me define eave ring: at radius ~Re, z varies: z_eave(θ) = z_base_eave + uplift*shape peaking at corners (θ=k*60) and minimum midway between corners. uplift 0.3 total? "sweeps upward toward each corner (~0.3 units uplift)" → corner 0.3 above the mid. OK.

Slope concave profile: steep at top flattening toward eave. Each slope is a curved surface between two hip ridges.

Construction method: Build roof as 6 sectors using a revolve/sweep of a profile curve? With bmesh, easier: create the roof surface by lofting between hip ridge curves.

Alternative practical approach: use a "roof generator": For each of 6 sectors (between hip directions θ_i and θ_{i+1}), create a grid mesh: points at radius r_j ∈ [r_inner?, Re] hmm the slope spans from eave (outer) to apex (inner, radius 0). Actually each slope is a triangle-ish wedge from apex point to eave arc between two corners.

Let me define for each sector i: corners C_i (eave corner at angle θ_i, radius Re, z corner uplift) and C_{i+1}. Apex point A at center. The slope surface: ruled between hip ridge i (curve A→C_i) and hip ridge i+1 (A→C_{i+1}), but concave profile: surface sags? Concave profile (steep at top flattening toward eave) means the slope's cross-section (radial profile) curves: near apex steep slope, near eave shallower. For a surface of revolution-ish sector, define radial profile z(r) along the sector midline from apex to eave midpoint, concave: z(r) = apex_z - steepness... Let me define profile: at radius r from center, roof height z_roof(r) along midline direction: z(r) = z_a - (z_a - z_eave_mid) * (r/Re_mid)^p with p>1 gives steep at top (near apex small r, slow drop initially? let's check: (r/Re)^p with p>1: near r=0 derivative 0 → flat at top? We want steep at top: derivative large near apex. Use z(r) = z_a - c*(r)^q with q<1? derivative q*r^{q-1} large near 0 steep at top, flattening toward eave ✓. q=0.6.

But also hip ridges curve up at corners. The eave line: z at radius Re varies with angle peaking at corners.

Let me simplify: build roof via lofted surface: for each sector, define boundary curves and fill with grid, then displace? Getting tiles: rows of semi-cylindrical ribs running down slope, ending at eave in round end-caps. Hip ridges thick rounded rolls with upturned tips at corners.

Plan: For each of 6 slopes: create a quad grid mesh spanning sector, following concave profile, with ribs: cylinders (half-cylinders as ridges on top) running down slope. Actually "rows of semi-cylindrical ribs running down the slope": barrel tiles: each row is a semi-cylinder ridge along slope direction. So on each slope, N ribs from eave to apex converging. Model as: for each rib, a tube (cylinder mesh deformed along slope?) Complex.

Simpler: ribs as actual geometry: for each slope sector, create rib tubes from eave arc points up toward apex region along the surface. Let me generate each slope surface as grid in (u along eave arc, v down slope). Then rib = tube along v direction at fixed u positions.

Let me implement roof per sector i:
- Sector angular range [θ_i, θ_{i+1}] (60°). Mid θm.
- Eave corner points at θ_i, θ_{i+1} radius Re, z with uplift.
- Apex A at (0,0,z_a).

Surface param: v∈[0,1] from eave to apex; u∈[0,1] across sector.

Define hip ridge curves: from apex A to corner C. Concave? Hip ridges thick rounded rolls curving up into upturned tips at eave corners. So hip ridge at corner end curls upward beyond eave corner? "curving up into short upturned tips" — like Chinese roof corners upturned. The eave corner tip: roof corner extends outward & upward with a sharp upturn. Let me model: corner tip point T_i at radius Re_tip = Re*1.15? angle θ_i, z = corner uplift + extra curl ~ +0.5 above eave corner. Hip ridge runs apex→ corner → continues to tip curling up.

This is getting complex; let me structure code with helper functions and accept approximation: visually recognizable miniature.

Let me now think about overall build order and write the script. It'll be long. Let me draft.

Helper: new object from bmesh:
def obj_from_bm(name, bm): mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free(); obj = bpy.data.objects.new(name, mesh); scene.collection.objects.link(obj); return obj.

Hexagon vertices helper.

Platform:
- Lower step: hexagon radius R_low = Rc+0.6? Let platform: lower step radius 2.6? columns ring Rc=2.0 at hex vertices; platform lower step wider radius ~2.7 apothem... Let me define hex by circumradius: lower step circumradius 2.9, height 0.65, chamfer edges: bevel edges via bevel modifier or manually chamfer top edge. "chamfered edges" — use bevel modifier on edges (try/except) or build chamfer manually: simpler apply `bevel` modifier with try/except, then apply? Applying modifiers: bpy.ops.object.modifier_apply works in background? Should be fine with context override... Risky in background mode without context. Alternative: build chamfer manually in bmesh: create hexagon prism then cut? Let me instead construct with beveled top: create prism, then for chamfer, use bmesh bevel: bmesh.ops.bevel? There's bmesh.ops.bevel? Actually bmesh has `bmesh.ops.bevel`? There is `bmesh.ops.bevel` in newer? There's `bmesh.ops.bevel`... I recall `bmesh.ops.bevel(geom, offset, ...)` exists? There's offset_edges? Hmm. In Blender bmesh ops: `bmesh.ops.bevel` does exist? I think yes: bmesh.ops.bevel(edges...). Let me use modifier approach with try/except and apply via object.to_mesh? Simpler: apply modifier then `obj.data = obj.to_mesh()`? `object.to_mesh()` deprecated? There's `obj.evaluated_get`. Let me do: bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier=name) — in background with factory start, context may lack view_layer? Usually works headless with bpy.ops if active object set. The contract warns about bpy.ops without valid active object — set active properly.

Alternatively manual chamfer: build the step as two stacked hexagons (bottom wider full height, top slightly inset with sloped ring faces). Manual is safer: create chamfer ring manually via bmesh extrusion with scale. Let me do manual: create hex prism bottom part height h1 with radius r; then ring: vertices at radius r top, radius r-ch at z h1+ch... Actually chamfer = sloped edge replacing sharp edge: inset top face and lift? Simple: extrude top face, scale down slightly, extrude up — creates small sloped band? Let me do: prism height H. Select top face, inset (bmesh inset faces) small amount with height? bmesh.ops.inset? Use: duplicate top ring at z=H-ch with radius r-ch forming sloped band faces between. Easy manual: create vertices rings and faces manually with bmesh loops.

Maybe simpler: use bevel modifier, apply with try/except, and if fails skip. I'll write apply_modifiers helper with try/except.

Block joints on risers: "subtle vertical block joints on the risers" — add lines: could be done via material? Simplest: add thin darker seams via edge crease? Visually subtle; I can add a few vertical edge loops? "block segmentation lines on risers are a plus" — optional. I'll skip or do simple: create separate stone blocks? Skip detailed; maybe add vertical grooves via small boxes? I'll skip to save time, or cheap: texture via noise nodes? Material procedural with noise; joints optional ("are a plus"). I'll attempt simple: add thin dark vertical stripes using geometry? Let me just skip joints (acceptable "subtle ... are a plus").

Hmm quality bar is high but joints optional. I'll add them cheaply: on riser faces, add thin darker boxes? Eh. Let me do via material: use a Wave texture? Without UV careful... skip.

Columns: cylinder radius ~0.16 at bottom tapering to 0.13 top, height 4.0, segments 16. Red lacquer. Plinth disc: cylinder radius 0.3 height 0.08 light grey stone under each column at platform top.

Columns slightly tapered: use bmesh cylinder with two radii? bmesh.ops.create_cone(radius1, radius2) can make tapered cylinder.

Railings: per bay between adjacent columns. Bays: pairs (k, k+1 mod 6). Front bay = between columns 4 (240°) and 5 (300°)? Let me index columns k=0..5 at angles 60k degrees: col0=0°, col1=60°, col2=120°, col3=180°, col4=240°, col5=300°. Front columns: 240° (k4) and 300° (k5) at y=-1.732*Rc... wait with Rc=2: y=-0.866*2=-1.732. Front facet midpoint direction 270°. Camera at -Y. Front bay between k4,k5 open; other five bays railed.

Bay geometry: chord between columns at height railing top ~0.7 above platform? "low red wooden railings". Column height 4.0; railing low: top handrail at z ≈ platform_top + 0.75? Let me railing top at 0.8 above platform top (1.1) → z=1.9. Bottom rail at z=1.3. Posts at bay ends. Panel between posts width = chord length - gaps.

Chord between adjacent columns radius Rc=2, 60° apart: chord = Rc = 2.0 (hexagon side = circumradius). So bay width 2.0. Column radius 0.16; railing between columns spanning between column faces: width ≈ 2.0 - 2*0.2 = 1.6.

Fretwork panel: thin red bars forming interlocking rectangles. Let me implement hui pattern: within panel height Hp≈0.45 between rails, width Wp≈1.5: pattern unit: nested rectangles. I'll generate bars as thin boxes (cross-section ~0.03x0.03).

Let me define pattern concretely: For bay panel with posts at ends, I'll create: vertical thin bars at x positions across width every ~Wp/6 full panel height? and horizontal bars at 3 heights spanning alternating gaps → interlocking rectangles. Let me just do nested rectangles: two units side by side: unit1 outer rect x[0.05,0.45]W full Hp? 

I'll write function make_fret(origin, width, height, depth, red_mat) creating boxes: 
- verticals at x = 0.15w,0.35w,... Let me do classic 回: outer rectangle frame (4 bars thin) around panel, inner rectangle inset (4 bars), rotated? plus middle connection bars making interlocking. Two nested rectangles = 回 visible clearly. Add slight horizontal stagger between units.

OK.

End posts small square posts at bay ends (also shared between bays? each bay has own posts at columns). Fine.

Top handrail thick box spanning bay between columns (outside columns? between column faces) width chord*0.9, cross-section 0.12x0.1 red. Bottom rail smaller 0.08x0.06.

Upper woodwork: architrave beam ring above columns: hex ring at radius ~Rc? Architrave connecting capitals: hexagonal beam ring at z=5.0-5.1 (top of columns 5.1?). Columns top z=1.1+4.0=5.1. Architrave: hexagon ring beam cross-section 0.25x0.25 centered z≈5.15? Let columns end 5.05, architrave 5.05-5.35 red box ring (hexagonal prism ring: create hexagon prism tall minus inner hole? simpler: six beams along each bay chord at top of columns: box along chord between column centers at z 5.05..5.3. That forms hexagonal ring approximating architrave. Fine.

Hanging frieze under beams in every bay: red rectangular openwork fretwork frieze ~0.4 tall between columns below architrave: z from 4.6 to 5.0, spanning bay width, fretwork lattice similar pattern red. With carved spandrel brackets (que-ti) hugging columns at corners under architrave: small curved brackets red at column tops diagonally. I'll add small bracket shapes: curved profile extruded hugging column at bay corners under beam. Simplify: small red curved boxes/triangles at each column between frieze and architrave at bay junctions.

Corbels at column tops: darker brown-gold wood chunky carved brackets clustered around column capital protruding outward supporting eave, dragon-head scroll silhouette. Implement: at each column top, several bracket blocks: e.g., 3-4 stacked stepped brackets (like dougong simplified): layers of blocks each cantilevering outward toward eave direction, brown-gold material, with scroll curve: use curved extrusion? Simplify: stacked horizontal blocks with curved tips (add small torus/scroll at ends). Dragon-head: use a curved horn shape? I'll make bracket set: base block on column capital, then arms extending toward eave and diagonally, with scroll volutes (torus segments) at ends brown-gold. 

Roof detail: rafter ends: small round cylinders under eave at regular spacing around perimeter: radius 0.05 length 0.3 protruding from underside horizontally pointing outward, dark wood. Place ring of rafters at radius ~Re*0.95 under eave pointing radially, tilted? "small round rafter ends visible under the eave": cylinders horizontal pointing outward from under eave edge. I'll place at z just under eave mid, direction radial horizontal. Spacing ~0.35 apart around perimeter (36 rafters).

Underside of eave dark shadowed wood: material dark brown rough for roof underside faces; ensure normals down.

Roof tiles: per slope rows of semi-cylindrical ribs. Let me build roof:

Approach: For each sector i (6 sectors), create the tiled slope:
- Directions: θ from θ_i to θ_{i+1}.
- The slope surface: define by lofting hip ridges.

Let me define hip ridge i curve: from apex A=(0,0,z_a) to corner C_i. Corner C_i at angle θ_i radius Re=2.6, z = eave_base + uplift_corner. Then tip beyond: upturned tip: continue curve to T_i at radius Re*1.12 angle θ_i z higher +0.45, curling up. Hip ridge: thick rounded roll: sweep circle radius 0.14 along curve, plus upturn tip horn.

Slope surface between hip ridges i and i+1: concave profile. Let me param by (u across sector 0..1 from hip i to hip i+1; v radial 0 at eave midpoint arc, 1 at apex). Surface z at point: use radial profile z_rad(r) for midline plus eave uplift variation with angle.

Simplify surface: for each sector, define for grid points p(r, φ): r∈[r_eave(φ)? ...] hmm.

Let me define roof height function over plan disk: z_roof(r, φ) = apex region... The roof has hip ridges at φ=k*60 and slopes between. Define z(r,φ) = z_a - drop(r) + corner_uplift(φ)*falloff(r)? Getting complicated but doable: 

z(r,φ) = z_a - s(r) + u(φ)*w(r) where s(r) concave drop from apex: s(r) = (z_a - z_eave_mid) * (r/Re_m)^q, q=0.65. u(φ): uplift function peaking 0.3 at φ=k*60, zero at mid-sector; w(r): ramp from 0 at r=0? uplift applies near eave: w(r)= (r/Re)^2 maybe. Then eave at r=Re: z varies 0..0.3 by φ ✓ corner uplift.

Hip ridges: the surface automatically has ridges? Hip ridge = where two adjacent slopes meet at φ=k*60 with uplift peak — the "thick rounded rolls" added as tubes along the ridge curve apex→corner→tip. Since surface z continuous, hip ridge tube laid on top along φ=k*60 line from apex to corner and beyond to tip.

But surface between sectors: each slope spans φ∈[θ_i,θ_{i+1}] full 60° sector from apex (r=0) to eave arc r=Re. At r=0 all sectors meet at apex point — surface degenerate at apex; handle with small cap or just let mesh converge; add finial base covering apex.

Concave profile check: z_rad: at r near Re (eave) slope shallower ✓ q<1.

Eave line sweeps upward toward corners ✓ via u(φ).

Tile ribs: rows running down slope: for sector, ribs along radial direction at φ_j across sector: tube from eave arc up toward apex along surface. Ribs semi-cylindrical on top: place half-cylinder (cylinder rotated, upper half only? visual: ridge of tile). Use full small cylinder tube radius rt=0.06 lying along slope on surface, protruding above surface slightly. Rows spaced ~0.28 apart across sector width? Sector arc length at eave = Re*60° rad = 2.6*1.047=2.72; ribs ~10 per sector? "rows of semi-cylindrical ribs running down the slope, each ending at eave in round end-cap": each rib tube ends at eave with rounded cap: add sphere half at eave end, or cylinder cap sphere at end radius rt.

Ribs converge toward apex: tubes from eave point to apex region point (radius ~0.5?) Since slope triangles converge to apex, ribs fan: bottom wide spacing, converge. Implement per rib: two endpoints on surface at (r=Re, φ_j) and (r=0.6, φ_j'), follow straight chord? Tubes straight might poke through surface near apex; acceptable miniature. Or curve tubes along surface by subdividing into segments following surface z. I'll sample points along rib on surface z(r,φ) at several radii, create tube via connecting sphere-swept? Simple: create tube as cylinder segments between sampled points (piecewise cylinders) radius rt, then sphere caps at eave end. Piecewise cylinders along polyline: build via bmesh revolve? Easier: create each segment cylinder along segment axis oriented; union visually overlapping fine.

Hip ridge tubes similarly along sampled polyline from apex to corner to tip, radius 0.12, with upturned tip curling: tip curve beyond corner upward: sample curve continuing with upward curl: from corner direction outward radial, curving up: points r from Re to Re*1.15 with z increasing +0.5, angle fixed θ_i; plus slight outward sweep then up: tip shape like horn: horizontal out then vertical up? "curving up into short upturned tips": sample: t∈[0,1]: r=Re+0.35*t? z = zcorner + 0.9*t^2? Let me make tip go out 0.3 and up 0.55 with curve. Thick roll radius 0.1 tapering? fine constant.

Finial: stacked base two-three diminishing drums/rings topped tall pointed teardrop spire, height 2.0 total (20% of 9.9≈2.0). Base at z=7.9 apex. Drums: cylinder radius 0.35 h 0.25, ring 0.28 h0.2, ring 0.22 h0.18 stacked with moulded bevels; spire: teardrop: lathe profile: start radius 0.18 tapering to point at top z=7.9+2.0; teardrop pointed spire slightly bulging then taper: profile points r(z): 0.16 at base rising bulge 0.22 then taper to 0 at tip over height ~1.4. Use screw modifier revolve of profile? Contract says screw/revolve welcome. Use bmesh spin? Simple: bmesh.ops.spin or create lathe manually: profile polyline revolved via bmesh.ops.spin(geom, cent, axis). Let me use spin for finial spire, drums cylinders manual with beveled rings (stacked rings: torus? drums with moulded: stacked cylinders radii diminishing + torus rings between: use torus minor radius small as mould rings).

Stone finial medium grey.

Materials: Principled BSDF nodes with colors; slight noise bump welcome: add Noise texture + bump for wood? Keep simple: base color + roughness; add noise via musgrave? Keep simple to avoid node issues; add simple Noise Texture through try/except? I'll add subtle: colorramp? Keep materials plain with slight variation via hue randomness per object? Deterministic random.seed(42) per material variation ok but many materials sharing. Keep simple materials.

Backdrop: plain medium grey background: world background color ~0.53 grey. But "studio render on plain neutral medium-grey background" with soft key light upper-left, fill right, contact shadow under base, ground plane or shadow catcher neutral grey ground plane. If world is grey 0.5 and ground grey plane with shadow... Cycles with shadow catcher? Simpler: ground plane large grey receives shadows (render shows contact shadow). World grey background visible behind. Use world background color 0.5 grey; ground plane grey 0.5 slightly lighter? contact shadow visible on grey ground ✓.

Lighting: key light upper-left from camera view: area light large soft above-left-front, energy ~ maybe 300-500W area 5x5? Cycles: use area lights with softness. Fill right lower energy. Keep colors neutral white slightly warm? "soft key light from upper-left" neutral. Also maybe subtle rim? Keep key + fill + maybe weak ambient from world? World grey 0.5 gives ambient. Contact shadow: ground plane catches it with enough samples 96 + denoise.

Let me now write the script. I'll be careful with API 5.x: bmesh create cone etc. Principled BSDF inputs new names given. Material: node tree: Principled BSDF 'Base Color' etc.

Also `scene.render.engine='CYCLES'` id 'CYCLES' fine.

Color management: try view 'AgX', look try.

Let me write code step by step mentally, then produce final.

Structure:

```python
import bpy, bmesh, math, mathutils, random
from mathutils import Vector, Matrix
random.seed(42)

def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
```
Wait: read_factory_settings(use_empty=True) starts empty scene; then world? It says use_empty True starts empty scene with no default objects? It resets to factory with empty? "works in background mode to start from an empty scene". OK call it; then ensure world exists: bpy.data.worlds.new? After factory reset there is a world? use_empty=True might remove world too? I'll create world if none.

Let me write helper mat functions:

```python
def make_mat(name, color, roughness=0.4, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    # clear nodes
    for n in tree.nodes: tree.nodes.remove(n)
    bsdf = tree.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = color  # rgba
    ...
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(bsdf.outputs[0], output.inputs[0])
    return mat
```
Colors sRGB given as ~(200,95,72) lit; base color: convert approx /255: vermilion base maybe (0.45,0.08,0.05)? Description: red lacquer deep vermilion lit sRGB ~(200,95,72)/255=(0.78,0.37,0.28) lit. Base color darker: ~(0.55,0.10,0.06) given in section 8: "Red lacquer wood: deep vermilion (~sRGB 0.55, 0.10, 0.06)" → color (0.55,0.10,0.06,1). Bracket wood (~0.35,0.22,0.10). Stone base (0.62,0.60,0.57) roughness 0.85. Roof tiles (0.42,0.45,0.48) roughness 0.6. Finial (0.5,0.5,0.5). Under-eave dark wood (0.08,0.06,0.05) rough. Plinth stone light grey maybe (0.75,0.72,0.68)? "small round pale stone plinth discs" pale: (0.8,0.78,0.74).

These default_value colors are linear? Blender node color input expects RGB in scene... default_value is linear but when set via UI hex it converts; setting raw values treated as linear? Actually color default_value is linear float; sRGB values should be converted? In Blender, Material color swatch stores linear. Setting (0.55,0.10,0.06) linear will render darker than sRGB 0.55. To approximate sRGB ~0.55 vermilion: linear = srgb_to_lin(0.55)≈0.26. Hmm. The description gives lit sRGB; base color choice: I'll convert sRGB→linear via mathutils: color_srgb_to_linearrgb? There's `mathutils.color_srgb_to_scene_linear`? Blender has `mathutils.color_srgb_to_linearrgb(c)`. Actually function: mathutils.color_srgb_to_linearrgb exists? I believe `mathutils.color_srgb_to_linearrgb` yes exists in mathutils? There is `mathutils.color_srgb_to_scene_linear` maybe. Let me just apply gamma 2.2 manually: lin = (srgb/255?)^2.2. I'll write helper srgb_to_lin(c)=tuple((v/255 if >1 else v)**2.2 ...). Values given as 0.55 floats already sRGB fraction. lin = v**2.2 approx. Use that for node colors so rendered roughly sRGB as described (view transform AgX medium-high contrast will alter but fine).

Simplify: colors tuple floats 0-1 sRGB; convert **2.2.

Now geometry helpers.

Hex layout: COL_ANGLES = [60*k degrees]. Rc=2.0 columns radius ring.

Let me set Rc = 2.0. Column positions p_k = Rc*(cos a, sin a, 0).

Platform: hexagon circumradius lower 2.9? Let platform lower step radius 2.85, upper slab radius 2.4? Columns at 2.0 ring within upper slab (apothem 2.4*cos30=2.08 > 2.0? column at radius 2.0 distance from center 2.0; upper slab apothem = 2.4*0.866=2.078 >2.0 OK columns on slab edge? column centers at 2.0 < apothem 2.078 fine slightly inside. Actually columns stand on platform top near edge; front facet apothem 1.732 for column ring radius 2.0? Wait columns at hex vertices circumradius 2.0: facet midpoint distance = 2.0*cos30=1.732. Upper slab apothem should exceed 1.732? apothem of slab 2.078 >1.732 ✓ columns inside slab by 0.35? front columns at y=-1.732, slab edge y=-2.078 ok.

Hmm wait earlier: columns at angles k*60 radius 2.0; front facet between col240,col300 at y=-1.732 ✓.

Eave Re=2.6 (1.3x) within range 1.25-1.4 ✓.

Platform top z=1.1; ground z=0.

Let me now write all parts.

Columns: for k: position p_k z from 1.1 to 5.05 (height 3.95?) columns 40% = 4.0: from platform top 1.1 to 5.1. Let column z 1.1→5.1 height 4.0 ✓ ending 5.1; architrave above 5.1-5.35.

Column radius 0.15 bottom, 0.12 top tapered. bmesh create_cone(radius1=0.15, radius2=0.12, depth=4.0, cap_ends=True? cone op has cap_ends option? bmesh.ops.create_cone(..., cap_ends=True) yes.

Plinth disc: cylinder r=0.28 h=0.09 at z 1.1..1.19 pale stone.

Railings z: handrail top 1.95? "low" relative columns 4.0 tall: railing top ~1.9 (platform top 1.1 +0.8). posts 0.06 square height to handrail bottom 1.15..1.85. handrail box from col to col at z 1.83..1.95 cross 0.1 wide (radial?) orient along bay chord. bottom rail z 1.25..1.33. panel between rails z 1.35..1.8 height 0.45 width ~1.5 between posts.

Fretwork per bay: implement nested rectangles.

Bay direction: between columns k and k+1: chord direction. Local frame: bay midpoint m, direction d=(p_{k+1}-p_k).normalized, normal n radial outward = midpoint unit. Panel plane vertical containing chord: build bars in that plane.

I'll write function build_railing_bay(k) creating posts at column positions offset inward slightly, handrail etc. as boxes oriented along d with width chord*0.92.

Box creation helper: create box (8 verts) via bmesh at frame: origin, xaxis along width, yaxis up? Let me helper: add_box(bm, center, x_dir, y_dir, z_dir? simpler axis-aligned then rotate via matrix: create cube bmesh.ops.create_cube? Use bmesh: verts... I'll write make_box(bm, center, dims, rot) using matrix transform of unit cube.

Let me write helper:

def box_bm(bm, center, dx, dy, dz, rot=None): create unit cube scaled then translate; rot Matrix.

Easier: bmesh.ops.create_cube? There's create_cube? bmesh.ops.create_cube(size) hmm maybe not; use create_box? bmesh.ops.create_box? I think bmesh has create_cube? Not sure. Just manual 8 verts.

def add_box(bm, c, s, R): verts corners c ± axes*R columns... fine.

Given many small parts, loops fine.

Roof implementation detail. Let me define functions:

def roof_z(r, phi): as above.
z_a = 7.9 apex? Let me recompute: columns top 5.1 architrave top 5.35; roof starts above eaves ~5.4? Roof height 2.8 apex 7.9? But roof slopes from eaves at z~5.5 up to apex 7.9 height 2.4? Eh approximate: apex z=8.0; eave base z_mid = 5.45. Roof 28% of 9.9=2.77 from architrave top? Let me set eaves at z≈5.5, apex 8.0, drop 2.5 along r 0→2.6 steep top. Finial base at apex 8.0 height 2.0 tip 10.0? Total height 10 from ground platform bottom 0 → 10.0. Platform 1.1 (11%), columns 4.0 (40%) to 5.1, roof apex 8.0 (roof portion 2.9 ≈29% from 5.1? description roof ~28% measured of total: apex height 8.0-? whatever close), finial 2.0 → 10.0 tip. Total 10, percentages approx ✓.

Eave corner uplift: corners z = eave_mid +0.3 at r=Re corners; mid-sector eave lower by 0.3 relative? Define u(φ): peak at corners +0.3 above base. base eave z_e(r=Re, mid) = 5.45.

Let me define roof_z(r,φ):
drop(r) = 2.55 * (r/2.6)^0.62  (at r=2.6 drop=2.55 → z=8.0-2.55=5.45 ✓; at r=0 z=8.0 apex)
uplift(φ) = 0.30 * cos(3*(φ - θ_corner))? corners every 60°: uplift = 0.30*cos(3φ_deg?) Let φ in degrees relative: uplift(φ)=0.30*cos(3φ) where φ measured from corner direction... corners at k*60: 3φ at corner k*60: cos(180k)=±1 peaks at corners alternating sign — bad. Use uplift = 0.30*cos(3*(φ-φ0))^? want peaks at k*60 and zero at mid (k*60+30): cos(3*(φ-k60)) at φ=k60: cos0=1 peak; at mid φ=k60+30: cos90=0 ✓. But between adjacent corners pattern repeats every 120? 3φ period 120°, corners every 60 alternate peak/valley? cos(3φ): φ=0 peak1, φ=60: cos180=-1 valley ✗. Need period 60 in φ → cos(6φ)? cos(6φ) peaks at 0,60,...? cos(6φ) at 60: cos360=1 ✓ peaks all corners; mid 30: cos180=-1 valley -0.3?? we want zero at mid not negative. Use uplift=0.3*0.5*(1+cos(6φ)) → corners 0.3, mid 0 ✓ smooth. But also between corner and mid smooth ✓.

But wait hip ridges at corners get uplift 0.3 at eave and roof corner tips curl beyond.

Also want eave height overall ~5.45 mid.

Apply w(r) ramp: uplift only near eave: multiply by (r/2.6)^3? At r=2.6 full. Let me multiply smoothstep.

Simpler: z(r,φ)=8.0 - drop(r) + 0.3*0.5*(1+cos(6φ))* (r/2.6)**2.

Check corner at r=2.6: z=5.45+0.3=5.75 ✓ uplift 0.3 ✓.

Slope concavity: drop(r)=(2.55)*(r/2.6)^0.62: at r=1.3: (0.5)^0.62=0.65 → drop 1.66 z=6.34; straight line would 5.45+ (8-5.45)*0.5=6.7; curved lower? slope steep near apex: derivative drop' = 2.55*0.62/2.6*(r/2.6)^(-0.38) at r→0 huge steep ✓ flatten near eave ✓ concave (profile z vs r convex up? steep top flatten eave = concave when viewed... fine).

Hip ridges: at φ=corner line from apex to corner: ridge tube along curve points (r, φc, z(r,φc)) r 0→Re then tip beyond.

But hip ridge should be "thick rounded rolls running from apex to eave corners curving up into upturned tips". Tip: beyond corner continue outward-up: sample r Re→Re+0.25, z rise to corner_z+0.5? curving up: z = zcorner + 0.55*((r-Re)/0.25)^1.5? and slight angle? tip direction outward radial at corner angle. Plus maybe tip curls slightly inward? Keep radial-out-up.

Slope surfaces: For each sector between corners i,i+1: build mesh grid: for u in range(U+1) across sector angle φ = θ_i + u*(60/U); for v: r from Re down to small rmin (0.25?) Actually apex region covered by finial base drums; slope converge to apex point r=0 z=8.0. Grid r_j = Re*(1 - v)^? distribute denser near eave? just linspace with maybe power. Points p=(r cosφ, r sinφ, roof_z(r,φ)). Faces quad grid triangulated? Keep quads; but at r→0 degenerate; start rmin=0.35 ring, apex cap closed by finial base? Gap between slope tops rmin ring and apex: finial base drums radius 0.35 cover apex region ✓ hide gap. Actually slope top edge at rmin=0.3 z≈7.9 near apex; finial base drum radius 0.35 at z 8.0.. covers.

Normals: recalc.

But roof underside: need thickness? Underside dark shadowed wood: just underside of same surface with dark material? Single surface with bottom faces dark wood material, top tiles grey. Assign material per face: top faces (normal up-ish) tiles material; bottom dark wood. Use face materials: bm.faces.material_index. Two materials in mesh. After creating, compute face normals up? Faces facing up = tiles. Let me create grid faces with consistent orientation then assign by dot(normal, up).

Tile ribs on top: tubes along slope. For sector i: rib directions across sector: φ_j = θ_i + 60*(j/(N+1))? ribs every ~0.25 arc at eave: arc 2.72/0.25≈11 ribs per sector. Rib from eave r=Re point up slope to r=0.5? tubes radius 0.055 grey-blue tiles material (same tiles mat, maybe slightly lighter cap). Rib sampled polyline along surface points r from Re down to 0.45 step 0.25, φ fixed (maybe converge angle toward sector mid? tiles fan to apex along radial lines from eave arc points toward apex center — direction from eave point to center). Let rib follow radial line φ_j constant (all radial to center) — at apex converge fine since stop r=0.45.

End caps: sphere at eave end radius rib r protruding at eave edge: add sphere (bmesh create icosphere/uv sphere) at eave endpoint centered slightly beyond? "each ending at the eave in a round end-cap/drip tiles": sphere half visible at end. Place sphere center at rib end point radius 0.06 → visible rounded end ✓.

Also gap rows between ribs? tiles medium bluish grey with darker grooves: ribs semi-cylindrical rows; between ribs the roof surface visible grey slightly darker grooves — surface material grey-blue tiles roughness 0.6; grooves: maybe add thin dark lines? skip; surface + ribs enough. Maybe make ribs slightly lighter bluish grey cap spheres same mat.

Hmm "covered in bluish-grey ceramic barrel tiles � rows of semi-cylindrical ribs running down the slope" ✓ ribs = barrel tiles rows.

Hip ridge tubes radius 0.12 along corner polyline apex→corner→tip, material brown-gold? Hip ridges "thick rounded rolls" colour? Probably grey tiles or wood? unspecified colour; use tiles grey? Chinese roof hip ridges often grey tiles; use roof tiles mat. Tips upturned.

Rafter ends under eave: cylinders radius 0.045 length 0.35 radial horizontal at z = eave_z -0.25 under eave, around perimeter at angles every 10°? 36 rafters; material dark wood (underside). Place at r=Re*0.92 pointing outward radial, cylinder axis radial. z per angle eave_z(φ)-0.2 following eave sweep? fine constant 5.2? visible under eave deep overhang: eave edge Re 2.6 overhang beyond columns 2.0; rafters under at r~2.3..2.65 horizontal sticking out to ~2.7. Let me place cylinders centered r=2.5 axis radial from r 2.25 to 2.75, z=5.15. Dark.

Underside dark wood: roof surface bottom faces dark; also maybe add thin eave fascia? skip.

Architrave: six beams along chords between column tops: box chord length between column centers 2.0 (chord=2.0? adjacent columns radius 2.0 60° apart chord=2.0) cross 0.22 x 0.26 at z 5.05..5.31 centered chord midpoint, oriented along chord. Red.

Frieze under beams every bay: red fretwork frieze 0.4 tall between columns below architrave: z from 4.6 to 5.0, spanning bay width between column faces, openwork lattice: thin bars interlocking rectangles red, similar pattern scaled. In every bay including front? "hanging under it in every bay a red rectangular openwork fretwork frieze" every bay ✓ front too (under architrave above open entrance). Spandrel brackets que-ti hugging columns: small red curved brackets at column tops corners between frieze and architrave: simple bent boxes hugging column diagonally at each bay-corner. I'll add small L/bent brackets red at each column capital region under architrave corners.

Corbels at column tops brown-gold: clustered around capital protruding outward supporting eave. Implement per column: bracket set: layered cantilever blocks toward outward radial direction and toward each adjacent bay? "clustered around the column capital, protruding outward to support the eave" outward radial. Stack: at column top z 5.05..5.35 around column radius 0.15: blocks: base ring block hex? Let me create: several horizontal stepped blocks extending outward radial from column top, widths increasing downward like inverted stairs, brown-gold, with scroll volute at outer ends: torus quarter? Add curved horn tips: use bmesh torus? scroll: small torus segment rotated at ends brown-gold. Simplify: blocks + small cylinders curved? I'll do stacked blocks (3 layers cantilever outward 0.45 total) brown-gold rough 0.5, plus each layer's front edge rounded? plus dragon-head silhouette: add curved spike upward at outermost tip? I'll add small curved horn: tube along arc from outer tip curling up — brown-gold. OK approximate.

Let me also double check "chunky carved corbel brackets in darker brown-ochre/gold wood (dragon-head scroll brackets clustered around column capital, protruding outward to support the eave)" — implement 3-4 scroll brackets around column at 4 diagonal directions? clustered around capital: place brackets at directions toward bays (6 dirs?) Let me place per column: brackets toward the two adjacent bay midpoints and outward radial, stacked. Eh—simplicity: 3 brackets around column pointing outward radial + diagonals.

Time to write. Also backdrop: world background grey 0.53 sRGB→linear 0.53**2.2≈0.24? Set world color node Background strength 1 color grey. Also ground plane: big circle radius 12 grey 0.5 at z=0 under platform? Platform bottom at z=0 sitting on ground; contact shadow on ground ✓ ground extends around. But ground visible to horizon? world grey same color ground barely distinguishable fine neutral.

Camera as computed. Let me sanity check frame coverage with 60mm square: horizontal fov same as vertical (square) = 2*atan(0.5*36/60)=33.4°? sensor 36mm wide square crop? resolution 768x768 square; sensor fit auto: for square render with non-square sensor 36x24 auto fit chooses fit width? fit 'AUTO' picks smaller? Whatever both dims square image; effective fov use 36mm? Let me just ensure distance: half-height visible at pavilion center distance ~21: 21*tan(16.7°)=6.3 half frame → frame height 12.6 centered pavilion center z=5? Need camera height: center of frame at camera target z 5.0. Pav bottom 0 margin below 5-6.3 negative fine ground visible; top frame 11.3 finial tip 10 margin 1.3 ok ~10%. Good enough; maybe pull distance 23 for safety margins: half=6.9 frame 13.8; fill 10/13.8=72%? description 82% fill... whatever close; adjust D=20 half 6.0 frame12, fill 83% ✓ but margins: bottom -1.0? ground plane at 0 within frame bottom -1.0 clipped? contact shadow partially? base ~8% below margin: pav bottom 0, frame bottom 5-6=-1 → 1 unit margin below base =8% of 12 ✓ finial tip10 frame top 11 margin1 ✓ 8%. D=20, target z: pav center height ~5 (0..10 midpoint 5). camera z = 5 + 20*tan(10°)=5+3.53=8.53. Elevation to center 10° ✓. Lens 60.

Camera at (0,-20,8.5) target (0,0,5). to_track_quat('-Z', 'Y') for direction.

Lights: key upper-left from camera: position (-6, -9, 12)? upper-left relative viewer: viewer at -Y looking +Y: upper-left = negative X? Key from upper-left: place area light at (-8, -14, 13) pointing pavilion energy 800W? Cycles area light watts? Use strength 500 radius? Area light size 6 soft. Fill right: (8,-6,6)? energy 150. Also soft rim back? skip. Ensure contact shadow: ground receives; Cycles shadow fine.

Hmm upper-left relative to camera at (0,-20): left = -X ✓.

Let me also add slight desaturation via AgX look try.

Now, polygon budget: ribs 6 sectors*11 ribs*segments... tube piecewise ~ maybe 6 segments each polyline 10 points → cylinders each 16seg*... fine under budget.

Let me write the script now carefully, watching API details.

bmesh create_cone signature: bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False?, diameter1, diameter2, depth, segments, matrix?) Let me recall: bmesh.ops.create_cone(bm, cap_ends=True, segments=32, diameter1=1, diameter2=1, depth=2, matrix=identity) returns verts/faces. OK.

create_cylinder? bmesh.ops.create_cylinder? There's create_cone with equal diameters. Use create_cone radius1=radius2 for cylinder.

create_sphere? bmesh.ops.create_uvsphere? There's create_icosphere? bmesh.ops.create_icosphere subdivisions radius? I'll use create_icosphere? Hmm signature create_icosphere(bm, subdivisions=..., radius=..., matrix?) not 100% sure; safer manual uv sphere via bmesh? There's bmesh.ops.create_uvsphere(bm, u_segments, v_segments, radius, matrix?) I think exists? Not fully certain names. Alternative spheres: use primitive add via bpy.ops.mesh.primitive_uv_sphere_add with active object context — allowed if active object set. bpy.ops risky but with active obj ok. I'll use bpy.ops.mesh.primitive_uv_sphere_add(radius=..., location=...) then join? Many separate objects fine; end with joining? Not necessary; many objects OK. But modifiers apply etc. Let me minimize bpy.ops; use bmesh primitives I'm confident: create_cone exists. For spheres use create_icosphere? I'm fairly sure bmesh.ops.create_icosphere exists? Hmm. There is `bmesh.ops.create_icosphere`? I recall create_uvsphere and create_icosphere both exist? Not sure. Use math: build sphere manually via bmesh from lathe: quick lathe function generic! I'll write revolve function using bmesh.ops.spin? bmesh.ops.spin exists (spin(geom, cent, axis, angle, steps...)). Confident enough? bmesh.ops.spin yes exists.

I'll write lathe(bm, profile_points, axis, cent, segments) using spin on edge? spin operates on verts/edges/faces duplicating rotated. Simpler manual vertex loop building: for lathe, create ring of vertices per profile point by rotating, faces quads between rings. Easy manual code. I'll write rev_lathe.

Actually simplest spheres: rafter caps spheres small; use bpy.ops primitive with active object then it creates new object; many objects fine.

Let me minimize risk: use bmesh manual sphere: subdivided cube? skip spheres where possible: end caps: use cylinder cap flat? Round end-cap requirement visible; use icosphere via bpy.ops? I'll just do manual lathe sphere 8x8 fine.

Let me write lathe function general for finial spire too.

OK, also bevel chamfer platform manually rings.

Let me draft platform manually: lower step: hexagon prism: two rings? Chamfer edges: top outer edge chamfer: build: bottom ring radius r_low at z0, side faces to ring at z h-ch chamfer inset? Let me construct: vertices:
- bottom hex r0=2.9 z=0
- chamfer start ring r=2.9 z=0.55? Chamfer top edge: ring r2=2.75 z=0.6, top r=2.75? Let me do simple: prism height 0.65 radius 2.9 then bevel top outer edge by adding sloped band: ring at z=0.6 radius 2.82, ring z=0.65 radius 2.75? That chamfers top edge inward-up? Chamfer edge = cut corner: top face smaller hex radius 2.75 at 0.65 with sloped side band between r2.9 z0.55? Let me: side faces z0..0.55 radius2.9; band faces between ring(2.9,0.55) and ring(2.75,0.65); top hex 2.75. Similarly bottom outer edge chamfer maybe skip bottom hidden? "chamfered edges" visible edges include top rim of upper slab beveled. Lower step bottom edge hidden on ground skip.

Upper slab: radius 2.45 prism z0.65..1.1, bevel top rim: band to 2.35 at 1.05? top face 2.35? Let me: slab sides radius 2.45 z0.65..1.02; band to ring 2.32 z1.1; top face hex 2.32? Wait bevel top rim: top slightly smaller with sloped rim ✓ "upper slab with beveled top rim".

Hexagon vertex helper hex_pts(radius, z, angle_offset=30?) For facet front: vertices at angles 30+60k? Let me ensure facet facing -Y: hexagon with vertices at angles k*60 gives edges between k and k+1 with midpoint at 30+60k; edge midpoint direction 270° for edge between 240&300 ✓ vertices at k*60 fine, edges midpoints at 30+60k; front facet midpoint 270=30+240 ✓ (k=4 edge 240-300 midpoint 270 ✓).

So hex ring vertices angles k*60 radius r: pts (r cos, r sin, z). Facet between vertex240 and 300 faces -Y ✓.

Let me now also double-check camera sees front facet head-on: facet from col240 (-1,-1.732) to col300 (1,-1.732) horizontal line y=-1.732 normal -Y ✓ camera on axis x=0 ✓ symmetric.

But "3/4 flat-front view" maybe slight angle? Ignore, description explicit camera on facet normal axis.

Hmm but then "Two more outer columns visible at far left/right edges": columns at 0°(2,0) and180°(-2,0): from front, they're behind side columns partially hidden by roof overhang? fine visible at edges.

Let me write everything now. I'll write code in final answer directly, being careful.

Also ensure no zero-length/degenerate normals: recalc_face_normals per bmesh before to_mesh, wrap try.

Joining objects unapplied modifiers: avoid modifiers mostly; bevel skip manual chamfer done manually. Use modifiers only maybe solidify? skip.

Let me write materials with noise bump optional: add NoiseTexture + Bump to red lacquer? "subtle noise/bump detail welcome" optional; skip to reduce crash risk? Add simple: Math? I'll add noise texture connected to roughness? Keep: Base color maybe slight variation via object info? skip. Plain materials fine.

One more: roof surface between sectors meeting at hip ridge: slopes adjacent share corner line; gap? Build each sector grid φ from θ_i to θ_{i+1} inclusive endpoints shared; adjacent sectors share edge vertices but separate meshes overlap exactly — zipper visible seam? hip ridge tube covers seam ✓.

Also eave edge: slope outer boundary at r=Re arc; add fascia? skip; rib end caps at eave.

Eave edge underside dark: roof bottom faces dark wood material assign by normal.

Let me handle face material assignment: after bm built and normals recalc, faces with normal·(0,0,1)>0 tiles else dark. But slope top faces tilted up still positive dot? slope faces normal mostly up ✓; underside negative ✓.

Ribs tubes on top: separate meshes tiles mat.

Alright—also finial drums rings moulded: stacked cylinders radii 0.38,0.30,0.24 heights 0.22,0.18,0.16 with small torus rings between? torus via lathe circles profile revolve: I'll lathe torus: profile circle revolve 24 segments. Implement rev lathe of profile polyline around Z: fine.

Spire teardrop: profile r(z): from base radius 0.2 at z0 rise bulge 0.26 at 0.3 then taper to 0 at 1.5 height; revolve 24. pointed tip cone top. base drums z from 8.0 up 0.56 total? finial height 2.0: base drums 0.55 spire 1.45 tip at 10.0 ✓.

Finial medium grey stone.

Also "stacked base of two or three diminishing drums/rings topped tall pointed teardrop spire total finial height about 20-22%" ✓ 2.0/10.

Write camera Track: c.rotation_euler = dir.to_track_quat('-Z','Y').to_euler() — to_track_quat(track, up) exists on Vector? mathutils.Vector.to_track_quat(track_axis, up_axis) yes.

Look direction d = (target - loc).normalized().

Lights as area: create bpy.ops.object.light_add? Use bpy.data.lights.new('AREA') then object link set rotation pointing: area light default points -Z? Area light emits along -Z? Lamp objects point -Z? Use same to_track_quat pointing direction to pavilion.

Energy: Cycles area strength in watts: 500W area 6m? fine. Maybe 800 key.

Denoise OIDN default true use_denoising True ok.

samples 96 adaptive.

Let me also ensure `scene.render.film_transparent`? Background grey world so opaque fine.

Ground plane: circle radius 14 at z=0 grey slightly lighter 0.56? shadow catcher unnecessary; material grey receives shadow fine. But ground extends behind camera? fine neutral.

World grey: set World nodes Background color sRGB 0.53→linear.

Color management try/except.

Now write the script. Long but let's go. I'll be methodical and include guards.

Potential pitfall: read_factory_settings(use_empty=True) in background: fine per contract.

After building, before render ensure view_layer update? bpy.context.view_layer.update() maybe needed for render fresh objects? Usually fine.

Let me write helper srgb_to_lin.

Code:

I'll now compose final script.

Note: bmesh create_cone depth along matrix z. I'll pass matrix translation to position.

Column: bm create_cone(diameter1=0.30, diameter2=0.24, depth=4.0, segments=16, cap_ends=True) then translate matrix to z 1.1..5.1 center 3.1.

Taper slight ok.

Let me write bay railing fret pattern: define for panel width W=1.5 height H=0.45: nested rectangles unit width 0.45: units at x offsets 0.15..? two units side by side plus partial? Let me do 回 units: unit: outer rect from (x0,y0)-(x0+u, y0+H) bars thickness t=0.035; inner inset 0.09 rect. Chain 3 units across width u=0.42: 3 units =1.26 plus spacing. Also connect units? fine.

Actually "interlocking rectangles meander" like chain of rectangles interlocked: offset alternating. Nested 回 visible "like ?? pattern" described as interlocking rectangles meander; nested rectangles chain ok recognizable fretwork.

Let me implement generic fret function returns list of boxes given width height depth t.

For frieze under architrave similar taller 0.4 wide bay width 1.6.

Spandrel que-ti brackets: at columns under architrave: bent bracket: small red shape: box diagonal? I'll add curved: lathe? simple: two boxes forming angle hugging column corner bay direction, red, small 0.25. Place at each column top at z 4.7..5.05 near corners each bay. I'll create per bay two brackets at ends hugging columns pointing up along column into architrave underside: box vertical along column side 0.1x0.25 at column outward bay side z 4.6..5.05 red. Fine approximate.

Corbels brown-gold per column: at z 5.05..5.4 around capital: blocks: layer1 hex? Let me: for each column, 6 small cantilever blocks toward directions k*60 (outward radial & bay mid?) Hmm outward radial only 6 directions = column angles? outward from column radial direction away center: angle θ_k. Brackets protrude outward radial 0.5 supporting eave (eave overhang beyond columns ~0.6 at radius 2.6 vs columns 2.0 radial diff 0.6). Stack 3 layers widths 0.34,0.28,0.22 heights 0.1 each cantilever increasing outward? Cantilever stacked blocks stepping outward toward eave like dougong arms horizontal extending radial from capital: boxes centered radial offset increasing with height? Let me layers from z5.05 up 0.34: layer boxes extend radial outward from column face: lengths 0.15,0.3,0.45 widths 0.3. brown-gold. Plus scroll at tip: small torus segment? add small sphere/cylinder curl at outermost top layer tip upward: cylinder bent? Use lathe small hook: tube arc from tip curling up inward small. Implement arc tube: points along arc sample cylinders segments radius 0.05 brown-gold dragon scroll. Do for each bracket tip one scroll. 6 columns*6 dirs*? keep 6 columns brackets only outward radial single per column plus two diagonal? Just outward radial 1 bracket set per column 3 layers + scroll. "clustered around capital protruding outward" plural brackets around capital: do brackets toward 6 directions around column (adjacent bay directions + radial) = 6 arms? That's cluster ✓ but heavy; do 4 arms: radial out, two bay-mid diagonals? Let me do arms toward each adjacent bay midpoint direction and outward radial: 3 arms per column... eh. I'll do arms at directions: outward radial θ_k, and ±30° (bay mid directions) → 3 arms per column stacked 2 layers small. Fine.

Simplify: per column: 3 arms (radial, two bay mids) each 2-layer cantilever small + tip scroll. brown-gold.

Roof rafter ends: cylinders.

Let me finalize numbers and write.

Also platform joints skip.

Let me write code.

Also remember: entire reply exactly one python code block, short plan above allowed. Provide brief plan then code block only.

Let me write now, carefully, complete.

Some API: bmesh.ops.create_cone(bm, cap_ends=True, segments=32, diameter1, diameter2, depth, matrix). I'll trust.

For tube along polyline: for consecutive points a,b: cylinder radius r length |b-a| centered mid orient axis: build via create_cone with matrix aligning z to dir: Matrix from dir: use mathutils: rot = Vector dir to track '-Z'? create_cone axis local z; align: quat = dir.to_track_quat('-Z','Y')? For cylinder along arbitrary: matrix = quat.to_matrix().to_4x4() with translation center; but cone built along z depth then matrix transform handles. depth=|b-a| diameter both r cap_ends True. Segments 10. For long tubes fine overlapping joints covered.

Sphere end caps: lathe sphere radius r segments 8.

Rib converge: also near apex ribs stop r=0.5 fine hidden by finial base drums radius 0.35? rib ends r0.5 at z≈7.75 near apex below finial base 8.0; visible? ribs converge toward apex under finial base drum radius 0.38 covers r<0.38 only; rib inner ends at 0.5 visible slight gap ring around apex? hip ridges tubes to apex r0 covered by finial base? Finial base drum radius 0.38 at z8.0 covers apex point; rib inner tips at r0.5 z7.75 stick out around base slightly messy but miniature ok; maybe stop ribs r=0.55 and finial base first drum radius 0.42 height start 7.85 overlapping hide. Let finial base bottom drum radius 0.45 z7.85..8.1 covering apex region r<0.45 partially ribs tips 0.5? increase first drum 0.5 radius bottom 7.8. OK.

Also slope grid top rmin 0.4.

Let me write.

One more check: `scene.cycles.use_denoising = True` fine; denoise node OIDN default.

Render time under 2 min CPU 96 samples 768 maybe ok simple scene.

Write final code.