Let me write a comprehensive Blender script. I need to model a hexagonal pavilion. Plan:

- Hex platform: two tiers, cylinders with 6 sides, beveled via bmesh or extra segments. Use 6-sided cylinders (flat faces) with bevel modifier or explicit beveled rings.
- Columns: 6 tapered cylinders with red lacquer, on stone disc plinths.
- Railings between columns except front-facing bays. Hexagonal layout: 6 bays; front-facing facet centered... Orient hexagon so one facet faces camera (flat front facet). 6 columns at vertices. Front facet between two front vertex columns. Entrance bays: the front facet? Reference shows front opening between the two front columns, plus side bays open? Actually reference shows railings on left side and right side, front open. The two front-facing bays open — hexagon oriented with a vertex facing front? Wait: "camera in front of a flat-front facet" — so flat facet faces camera, entrance in that facet, and railings on adjacent bays. Reference: railings visible on front-left and front-right side faces, and back open. I'll make front facet (facing -Y or +Y) open, and the two adjacent facets also partially open? The reference shows railings on both sides of the front opening and the far back has a railing visible in center. I'll put railings on the 4 non-front bays.

Orientation: hexagon vertices at angles. Put a flat facet facing +Y direction (toward camera at +Y). Vertices at angles 0°,60°,... relative: For flat facet facing +Y, vertices should be at 30°+k*60 from X axis... Let's set vertices at angles θ_k = 30 + k*60 degrees, measuring from +X axis in XY plane. Then facet between vertex 2 (150°) and vertex 3 (210°)? Hmm, easier: I want facet normal along +Y. Vertices at 0,60,120,180,240,300 gives facets with normals at 30,90,150,... The facet between vertex 60° and 120° has normal at 90° = +Y. Good: vertices at k*60°, facet normals at 30+k*60. Camera at +Y looking toward -Y... wait camera looks at front facet with normal +Y, so camera at +Y. Front facet = between vertex 60° and 120°. Entrance open there; railings on other 5 bays? Reference shows the center-back railing. I'll do railings on all bays except front.

Dimensions: platform radius ~3.2, column radius ~0.28, column height ~4.2, roof apex ~8.5. Let me define:

- Platform tier1: hex prism radius 3.3, height 0.45, from z=0 to 0.45. Bevel: use bevel modifier or create with bmesh with chamfer. Simpler: use cylinder with 6 segments + bevel modifier. Bevel modifier on hexagon gives nice chamfer. But bevel on 6-vert cylinder with segments... fine.
- Tier2: radius 2.95, height 0.4, z 0.45–0.85.
- Floor top at z≈0.9.

Stone block segmentation lines on risers: thin darker thin boxes inset or use a texture via noise? Could add thin groove lines using geometry: vertical thin dark strips. Simpler: create a procedural stone material with noise bump; add horizontal groove line as thin cylinder? I'll add a thin dark line via a slightly darker thin hex ring inset on the riser — maybe skip or add subtle. I'll add thin beveled band between tiers.

Columns: tapered cylinders radius_bottom 0.30, top 0.26, height 3.6, standing on plinth discs (radius 0.38, height 0.18). Column z from 1.0 to 4.6. Capital: small disc + bracket sets.

Railings: between adjacent columns, height ~1.0, bottom rail z 1.15, top rail z 2.0. Fretwork panel: thin bars forming meander pattern. Build with bmesh or just boxes: lattice of horizontal/vertical bars in a panel. Simple meander: create a set of thin boxes forming rectangular spiral patterns. I'll generate a "fretwork panel" function: given width, height, bars pattern via grid of bars. A convincing approach: build a lattice from rectangles: outer frame, inner pattern of horizontal bars at a few heights with vertical connectors alternating — creates Greek-key-like pattern. Could do actual Greek key: procedural generation of meander path as series of boxes along a polyline. Let's do a meander polyline: For a rectangular Greek key, generate points along path. Simpler decorative: repeated swastika-like key pattern made of boxes. I'll implement a greek-key motif function using points:

Key motif (one unit): coordinates like a spiral. I'll define a path and create cylinder/box segments. Given time, do boxes along polyline segments.

Upper woodwork:
- Architrave beams: hex ring beam connecting column tops at z 4.6–5.1, red. Build as 6 beams (boxes) between adjacent column top positions, plus a hex ring. Each beam: box length = distance between columns, with slight depth, rotated.
- Fretwork frieze panels between column tops: same fretwork panel function, height ~0.5, above the architrave? Actually reference: frieze panels hang below the beam, between columns, with spandrel brackets. I'll place frieze panels just under beams.
- Bracket sets: on top of columns, carved brackets (darker wood): stack of small boxes (斗拱) — 2-3 tiers of protruding blocks. Corner brackets dragon-head scrolls: approximate with a curved tapered shape — use a torus segment? Or a cone/curl: use a "dragon head" as a stylized scroll: series of stacked smaller boxes curving outward-down + a sphere-ish head. I'll do a scroll: an arc of boxes decreasing size + sphere.

Roof:
- Concave sweeping slopes: build via bmesh/lathe? Hexagonal hip roof with curved profile. Approach: create roof surface as a 6-sided cone-like mesh with curved profile: rings at varying heights and radii with concave curve (radius vs z). Use a lathe with 6 segments! A "cone" with 6 radial segments, profile curve concave, shade flat for facets? Tiles need ribs though. Better: build roof surface per-face with curved profile: For each of 6 hip faces, create a grid mesh (segments along slope and across width), displaced by concave curve. Combine into one mesh with UVs not needed (materials procedural).

Roof geometry: apex at z_roof_apex, eave edge at z_eave with radius R_eave. Profile: r(z) following curve: r = R_apex + (R_eave - R_apex)*f(t) where t from 0 (apex) to 1 (eave), concave means slope shallow near apex, steeper lower? Chinese roofs: concave — the curve bows upward... The slope is steep at top, flattening at eave then turning up at the corner tips. Actually concave profile: starts steep at ridge, flattens toward eave. With upturned corners: raise eave corners along hips.

Implementation: Build manually with bmesh:
- Define profile function: given t in [0,1] (0 apex, 1 eave edge): base z = apex_z - (apex_z - eave_z) * s(t), where s(t) = t^p with p>1? Let's think: we want dz/dt small near eave? Concave slope (sagging): the surface curves such that middle sags inward... Chinese roof concavity: from ridge it descends steeply then flattens, curving upward at edges. So slope angle decreases with t. height loss per unit radius decreases. Let me parametrize by radial fraction u from ridge to eave: z(u) = apex_z - drop * u^n, n>1 gives flattening near u=1 (slope decreases). n≈2.2. Good.

- For each hip facet i (6 facets), build grid: across direction a in [-1,1], along u in [0..1]. The facet is a trapezoid from apex point to eave segment between hip corners. Hip ridges along facet edges curve. Also add upturn at corners: raise z at hip line ends (corner tips). So z(u, a) = apex_z - drop*u^n + corner_lift * |a|^m * u^k? Where corner lift increases toward eave corners: lift = lift_amt * (|a|^3) * (u^2.5). That gives upturned eave tips at the hip ends. 

Grid mesh: nu=24 along slope, na=10 across per facet. Build verts, faces. Apex: each facet degenerates at apex (u=0 all same point). Instead, roof top has flat-ish small hex around finial: make u start at a small ring r0 with z near apex, converging to center top? Use rings from center: simpler to build full surface including apex convergence; degenerate triangles at apex are OK if handled (all u=0 verts at same position cause degenerate faces). To avoid, start u at small epsilon or create a small top hexagon: define profile from u0=0.06.. Actually simplest: build with u from 0..1 but at u=0 radius = top_radius (small, e.g. 0.35), so it's a small hexagonal flat-ish ring at apex, covered by finial base. Then no degeneracy.

Vertices: for ring j (u_j), the facet corners: position of hip line at parameter u: radius at hip = solve... The facet spans between two hip rafters; points across: mix between hip A point and hip B point at parameter u, but with chord (straight line across) — roof surface flat facets between hips curved along slope and across slight sag (roof sags between hips? Actually Chinese roofs bulge). I'll add slight outward bow across facet: offset along facet normal by sag * (1-a^2)... keep simple: slight convex bulge outward.

Hip A point at u: direction angle θ_A, radius r_h(u) (the hip ridge radius), z_h(u). Ridge curve: r_h(u) = r_top + (r_hip_eave - r_top)*u^? The hip ridge is a raised curve. I'll compute facet point P(a,u) = lerp(hipA(u), hipB(u), (a+1)/2), then add lift for upturn at corners and bulge. Then hip ridge mesh: raised tubes along hip curves (curved) — use TubeGeometry along curve? No external; use bpy curve with bevel? That's easy: create a Curve with polyline points along hip curve, bevel_depth ~0.12, then convert to mesh. 6 hip ridges, plus they end at upturned tips extending beyond eave: extend hip curve with tip flourish (raised tail). Good, curves with bevel are allowed.

Tiles: rows of semi-cylindrical ridge tiles down each slope: On each facet, place N barrel tiles following slope direction. Each barrel tile: a half-cylinder (curved surface) oriented along slope, radius ~0.16, spaced across facet width. Plus end caps (discs) at eave ends. That's a lot of objects; use arrays/instancing or build into one mesh. Approach: build barrel tile as a half-cylinder mesh via bmesh (arc of segments), then for each facet, for each tile position, add a transformed copy into a single bmesh. Count: facet width at eave ~ 2*R_eave*sin(30°) ≈ R_eave... For R_eave≈4.6, facet width ≈ 4.6*... chord between hip corners: 2*R*sin(30°)=R ≈ 4.6. Tiles every 0.34 → ~13 tiles per facet ×6 facets = 78 barrel tiles, each half-cyl with 8 segments × length segments maybe 12 → fine. Add tile caps: small discs at eave end of each tile with a ring pattern — just a flattened cylinder cap slightly larger radius with a different material? Keep same tile material with a roundel. I'll add end discs (cylinder radius 0.17, thin) with slightly darker grey + tiny torus? Keep simple: disc with bump.

Alternatively use Curve bevel? Half-cylinder along slope: create tile via bmesh manually. I'll write function build_barrel_tile(length) producing half cylinder along local +Y axis? Then transform per tile: position at facet, orient along slope direction at that horizontal position. Slope direction changes (concave). Instead of bending tile, build each tile as a bent tube following profile curve? Too complex; use straight tapered segments? Concave subtle; make tiles slightly tilted to match average slope, with ridge following curve—fine.

Simpler robust: for each tile, create curve (polyline along profile from u=0.15 to u=1.05) with bevel? Bevel gives full tube not half. Half-pipe along curve: could use a curve circle with bevel and... no half-pipe option (bevel_factor range deprecated). Use mesh: generate tube vertices along the profile curve manually (like a generalized cylinder) — doable: sample profile at M points, at each point create arc cross-section (half circle) oriented with tangent. Compute frame from tangent and horizontal perpendicular. I'll implement: profile curve points P(u) for the tile's a position: P = lerp of hip points + adjustments... easier: define z(u) and horizontal radius r(u) globally per tile using same formulas as roof surface (including upturn? tiles follow the tile field, not the corner upturn except near edges — fine to use same z with lift at a). Compute arc cross-section at each sample: local up vector perpendicular to tangent in the vertical plane containing radial direction. Arc from angle... half cylinder facing outward/up.

End caps: at u=1.05, add disc facing outward along tangent.

Ridge tiles rows also between? Enough.

Eave: deep overhang — eave radius larger than platform; rafter ends: small cylinders under eave edge pointing outward, along radial directions across facets, angled slightly down/out. Instance ~ 18 rafters (3 per facet? reference shows many). Rafter ends: cylinders radius 0.07, length 0.5, tilted down ~15°, under eave, spaced across each facet. ~6-7 per facet → 40 small cylinders; fine as instances? Just add meshes, low poly.

Finial: stacked lathe: use Screw/Lathe: create profile and use bmesh spin (revolve) or use bpy.ops.mesh.primitive_* with screw modifier. Easiest: bmesh spin creating revolve mesh from profile polyline. Profile: drum1 (r .42,h .14), drum2 (r .34), drum3 (r .26), teardrop to point at h 1.3 above roof apex. Use create_finial via revolve: build profile points (r,z) from bottom to top then bmesh.ops.spin? Or use cylinder segments per frustum + sphere. I'll do lathe via profile + bmesh spin (axis Z).

Materials with noise: stone granite noise via Noise Texture → bump; red lacquer with slight roughness variation; tiles with noise. Use ShaderNodeTexNoise + bump.

Lighting: key sun/area upper-left, fill right, background grey: scene world background color 0.5, use 'WORLD' background nodes. Ground plane: large grey plane at z=-0.01? Platform bottom at z=0; set ground at z=-0.001 with material grey, shadow catcher? Use Cycles shadow catcher: plane with is_shadow_catcher (renders only shadow) — with AgX grey background from world, shadow catcher works nicely. Set plane material shadow_catcher True? Cycles: obj.is_shadow_catcher = True. I'll do that plus world grey.

Camera: position front facet normal +Y; camera at (0, D, H). Distance: need model width ~9.2 (eave radius 4.6) fit in 768 with margin; with 60mm lens on 36mm sensor... Use camera lens 55mm, compute location. Put camera at y≈13, z≈4.6, tracking target (0,0,3.2). Elevation angle ~ atan((4.6-3.2)/13) ≈ 6°. Reference shows more elevation ~12°: camera z≈5.8, target z 3.0, y 12.5 → angle ~12.8°. Good.

Hexagon orientation: vertices at k*60°, facet normals at 30+k*60. Facet with normal 90° is +Y: between vertices at 60° and 120°. Front opening there. Camera along +Y. Good.

Railings on all bays except front (normal 90°). Wait reference: entrance is the front facet; railings visible left and right of front and center back. So railings on bays with normals 30, -30(330), 150, 210, 270? Facet normals: 30,90,150,210,270,330. Front=90 (open). Others railing: 30,150,210,270,330. Hmm reference front shows railing on left and right adjacent bays (30 and 150) — yes railings. Good.

Coordinates: vertex k: angle a=k*60° (0,60,...,300), position (R cos a, R sin a, z). Columns at radius R_col = 2.5 (front columns at 60/120° → x = ±2.5*cos30? cos60=0.5: vertex0 at (2.5,0); vertex60 (1.25, 2.165); vertex120 (-1.25, 2.165); so front facet spans x -1.25..1.25 at y=2.165. Width 2.5m. OK.

Platform radius 3.5 outer, tier2 3.1. Eave radius 4.4. Roof top ring radius 0.42 at apex z=7.6, eave at z=5.6, lift tips +0.55 at hips.

Beam z: columns top z = 1.0+3.6 = 4.6. Beams 4.6–5.05. Bracket sets 4.95–5.5? Roof eave at 5.6. Roof bottom edge (eave) z 5.55; rafters under.

Frieze panels under beam: z 4.05–4.6 hanging? Reference shows fretwork panels between columns just under architrave. Frieze panel occupying 3.9–4.55 below beam... Actually beam at top of columns; frieze hangs below beam between columns: panel from 3.75 to 4.5. And spandrel brackets (que-ti) in corners under beam at columns: small curved corner pieces. Add small triangular scroll brackets at panel top corners.

Capital/bracket set on column top: at z 4.6: stack: square plate (0.72 sq, 0.1 h), two protruding blocks each side (0.2 cube offset), second smaller plate, then beam. Corner (hip) columns get bigger carved sets in darker wood + dragon scrolls at the 6 hip corners under eave. Reference shows dark carved brackets at corners. I'll make corner bracket assemblies darker wood with scroll (several stacked arcs via curve bevel? or boxes along arc + cone).

Simplify: carved bracket = 3 stacked tiers of protruding blocks, darker wood for the outer-most tiers; dragon-head scroll: small half-torus + sphere at ends. Use torus (primitive) rotated, fine.

Fretwork panel function: make_fretwork(width, height) returns object with bars. Pattern: outer frame + Greek key meander: I'll generate a meander polyline across the width: e.g., repeating unit: path points. Let me define greek key unit path relative coords (x right, y up), unit width w, pattern band centered: A common meander: start (0, 0) → right to (w,0) ... complex. Alternative lattice: "interlocking rectangular meander": grid of vertical bars and offset horizontal bars forming interlocking T shapes — easier: Create rows: 3 horizontal bars, vertical bars connecting alternately top/middle/bottom creating Greek-key feel. I'll do: outer frame, plus inner meander made of: continuous horizontal bar at mid height with periodic vertical stubs alternating up/down with end caps — looks like key pattern. Honestly any dense rectilinear lattice reads as Chinese fretwork. I'll do a decent approximation:

Pattern: panel height H, width W. Frame thickness t=0.045. Inner meander: unit length u = 0.52. For each unit i: draw a rectangular spiral: vertical bar down from top inner rail, horizontal bar, vertical bar up... I'll construct the classic key: For i in units: points of path: (x0, top) → (x0, top-? ) ... Let me define: band from y_top to y_bot inside frame. Meander path polyline: start at left edge mid height, go right, up, left small, down? Classic "leiwen" (thunder pattern) rect spiral:

unit path (relative, unit u, band height b): 
p = [(0,0),(u,0),(u,-b),(u*0.25,-b),(u*0.25,-b*0.45),(u*0.75,-b*0.45),(u*0.75,-b)]? Hmm not quite.

Alternative: draw "回" spiral repeated: each unit is a squared spiral: outer rect, inner line. I'll just do: for each unit, vertical bars at regular intervals connected by two horizontal bars, offset vertically alternately — plus small squares. That will look like lattice. Good enough and robust.

Concretely fretwork:
- frame: 4 bars (top,bottom,left,right).
- mid rail center.
- meander: for n units across: vertical bar from top frame to mid rail at x_even, vertical from mid to bottom at x_odd, plus small horizontal stubs. Plus inner small squares at intersections? Keep bars thin (0.05). 

Railing: top rail (rounded? box with bevel), bottom rail, posts at ends near columns, fretwork panel in middle.

Stone plinth discs: cylinder r .36 h .15 at column base.

Steps on front: platform is accessible; entrance front facet: maybe add small steps in front? Reference shows low base; add two front step slabs? Optional — add a single protruding step hex... skip; maybe add a small step in front of entrance: a box step at +Y. I'll add 2 steps boxes (chamfered) — nice touch. But camera shows flat front; steps add detail. Add box steps: width 2.2, heights 0.18/0.36, depth 0.5/0.9, centered x=0, z on ground front y≈3.6.. Actually platform front at y=3.03 (tier1 radius 3.5, facet flat at distance sqrt(3.5^2 - ...)) for flat facet normal 90°, facet apothem = R*cos30 = 3.5*0.866=3.03. Steps at y 3.03+0.45/... place outside: step1 y center 3.53 (depth 1.0), z 0.09..0.27? Ground at 0. step1: z 0..0.22, step2: z 0.22..0.45 width 1.6. Fine.

Roof eave under-structure: eave板 (fascia) hexagonal ring beam under eave edge, dark, plus rafters.

Roof mesh construction detail:
Parameters:
- R_top = 0.45 (at apex ring, z_top = 7.35)
- Eave corners (hip tips): radius R_hip_eave = 4.5 at z_hip_eave = 5.35, plus tip extension to 5.7 & radius 4.9 with lifted flourish: hip curve continues up at corner: from u=1 eave to u=1.12 tip: z rises 0.35, radius rises to 4.95.
- Facet eave edge (mid): radius R_edge_eave = 4.05, z = 5.55? For upturned corners, corners higher than mid-edge? Reference shows corners upturned prominently. So mid-eave z 5.35, corners z 5.85.

Define apex ring u=0: r=0.45, z=7.35. Eave mid u=1: r=4.1, z=5.5. Hip (edge) u=1: r=4.55, z=5.85? And hip curve bowed concave. Between, interpolation: for u in [0,1]: radius r_edge(u), z_edge(u) with z drop ~1.9 concave: z(u) = 7.35 - 1.85*u^1.9; r(u) = 0.45 + (4.1-0.45)*u^1.05? Hmm concave slope: steep near top. dz/du large at u=0. z' = 1.85*1.9*u^0.9 → at u=0 derivative 0. That's wrong: u^1.9 has zero derivative at 0 → flat at top. I want steep at top: use z(u) = 7.35 - 1.85*u^p with p<1 gives steep near 0? d/du u^p = p u^(p-1), p<1 → infinite at 0, decreasing — yes steep at top flattening toward eave. But then r(u) should correspondingly change... just use p=0.62 for z drop vs u, and r(u) linear-ish u^0.9. Actually visual: Chinese concave roof: from ridge descends steeply, curves to nearly horizontal at eave. Yes p≈0.6-0.7.

Hip curve: hips are the ridges; they're raised above facet surface and curve up at tips. Hip line: points at angle θ_hip (0,60,...): from apex ring (r=0.45,z=7.35) to eave corner (r=4.55, z=5.75). Concave too: z_hip(u) = 7.35 - 1.6*u^0.62; r_hip(u) = 0.45 + (4.55-0.45)*u^0.95. Then tip extension beyond u=1: add extra points curving up: (r 4.75, z 5.95), (r 4.85, z 6.15) with a slight S-curve (go out then up). Hip ridge built as curve bevel radius 0.13 tapering? Curve bevel can't taper; use two segments or accept constant; or build hip ridge mesh manually with varying radius: generalized tube along curve with radius profile tapering at tip. I'll build manual tube: sample curve, cross-section circle radius 0.13→0.09 at tip, plus at very end a knob (small sphere) — reference shows curled tips. Add sphere at tip.

Facet surface: P(a,u) where a∈[-1,1]:
- base: lerp between hipA(u) and hipB(u): this gives straight across but hips are at corners; facet z at mid-eave would equal hip endpoints z if pure lerp — but we want mid-eave lower (upturn at corners). So P = lerp(hipA, hipB) then subtract sag: sag(u) = sag_eave * u^2 * (1 - a^2)?? That lowers the middle relative to corners creating upturned corners. sag_max≈0.45 at u=1: dip = 0.45*u^2.2*(1-a^2). Also add slight outward bulge: offset along horizontal radial dir of facet center by bulge*(1-a^2)*u^2*0.3.

Faceted look: flat facets with smooth shading? Reference roof looks fairly smooth concave with tiles. Use smooth shading.

Grid: u in 26 steps, a in 12 steps per facet. Vertices 6*27*13 ≈ 2100, faces fine. Build as one mesh with bmesh: for each facet, vertices (27,13), faces quads. At u=0 ring r=0.45 — small hexagon, top opening; cover with apex plate/finial base. Normals: recalc.

Tile ribs down slope: on each facet, barrel tiles along u direction at a positions. Tile count: facet width at eave ~ chord between hip corners ≈ 4.55 (since hexagon chord = R). Spacing 0.34 → 13 tiles. Tiles placed at a_i in [-0.92,0.92]. Each tile: half-pipe following profile: sample M=14 points u from 0.08→1.03 (extending to eave edge +cap at 1.05). Cross-section: arc half circle radius 0.155, facing outward (normal along surface). Compute frame: tangent T = dP/du; outward normal N in plane of (radial direction, z) roughly perpendicular to T pointing away from roof interior: N = normalize(radial_dir * (dz) ...). Simplest: radial dir at point (horizontal unit from axis? use facet radial direction R_dir at that a's angle), N = normalize(R_dir*cos(phi) + z*sin... hmm. Let me define: T = normalize(P(u+eps)-P(u-eps)). Side S = horizontal perpendicular to T in XY plane: S = normalize(cross(T, (0,0,1)))? That gives horizontal side vector. Then N = cross(S, T) — perpendicular to tangent, lies in vertical plane. Good. Arc: points = P + (cos(θ)*S*0.95 + sin(θ)*N)*r_t for θ in [0..π]? Half pipe: arc from θ=0..π where sin positive → above N direction (outside roof). r_t=0.16, arc segments 6. Caps at end: disc at u_end facing along T: add fan of triangles. Tile mesh red? No—tile grey. Merge all tiles into one bmesh, then one object, material tile. 6 facets *13 tiles * (14 samples * 8 verts... ) fine.

Also eave-end drip discs: at each tile end add disc slightly larger r 0.17 with darker grey material? To limit complexity, same material; add a thin torus? skip torus; disc with bump enough. Actually "round end-caps/drip tiles" — add disc mesh per tile end (78 discs) — ok as part of tiles mesh; give caps a darker material via second material index? Could assign material index 1 (dark grey) to cap faces. I'll create tiles mesh with 2 materials: 0 tile, 1 cap darker. Face material assignment in bmesh: face.material_index.

Hip ridges: manual tube along curve with circle cross-section r 0.14 → tip curl. Plus at eave corners, upturned tip with "dragon"? Reference eave corners have upward pointed tips — the hip ridge tip with a ball/point. Add small sphere finial at each of 6 hip tips.

Also corner ridge "chiwen"? skip or small.

Under-eave rafters: cylinders radius 0.06 len 0.55, positioned under eave edge along each facet, tilted: top attached at z_eave-0.15, angled outward-down 20°, perpendicular radial. Per facet 8 rafters. Cylinders oriented along tilted radial dir. Use one bmesh of cylinders? Just add 48 objects? Too many objects fine but keep sensible — merge into one bmesh via transforming per rafter. I'll write add_cylinder_to_bmesh(bm, radius, depth, matrix). Use bmesh.ops.create_cone? create_cone exists: bmesh.ops.create_cone(bm, cap_ends=True, radius1, radius2, depth, segments=8, matrix=...). Yes create_cone with matrix places it. 

Purlin/fascia under eave: hexagonal ring (beam 6-sided tube) at eave underside: skip or thin hex prism radius 4.2 z just under eave, dark red. I'll add a thin hex slab (fascia) radius matching eave mid 4.15, height 0.18 at z 5.28, dark red-brown. Rafters below it? Rafters under eave visible below fascia. OK.

Column count and positions radius R_col=2.55: front at 60/120: (±1.275, 2.21). Good, platform apothem tier2 = 3.1*0.866=2.68 → columns inside plinth radius 0.36: fine.

Plinths r 0.4.

Steps: front at y≈3.1 (tier2 apothem 2.68). Steps y 2.9..3.6.

Frieze panel function shared for frieze and railing (different sizes).

Brackets between beam and eave at corners: 6 hip corner bracket sets: at each column top, outside, carved: 3 stacked block tiers + arc scroll below to beam. Dark wood for outer tier; add small dragon head: cone + sphere combo? I'll make scroll: use bmesh spin? Use Torus half + cone. Simple recognizable: a curved horn made of 3 stacked boxes rotated progressively + sphere tip, dark ochre. Good enough.

Apex finial: lathe profile via bmesh spin: profile (x from axis): (0.0, 0) start at axis? For solid, include axis points. Profile points (r,z):
base slab: (0.55,0),(0.58,0.06),(0.55,0.12),(0.40,0.16),(0.42,0.24) drum1; (0.40,0.30),(0.33,0.33) drum2...(0.26,0.42),(0.18,0.46) drum3, then spire: (0.16,0.55),(0.11,0.72),(0.075,0.9),(0.035,1.08),(0.0,1.18). Revolve via bmesh.ops.spin with axis (0,0,1) around center from profile vertices (create verts at x=r, y=0, z=z; spin 360° steps 24). Faces: create quads between profile consecutive points, then spin. Spin op on selected faces works: build a strip of faces, select, spin. I'll do it.

Materials list:
- mat_red (lacquer): base (0.55,0.10,0.06)?? sRGB values given as floats are sRGB; set color via .color? Principled Base Color is linear? bpy sets colors in... set via tuple directly as linear interpretation issues aside—use exact given sRGB converted? The prompt gives sRGB values; use them directly as approximations (Blender color inputs are linear but visual diff acceptable) — or convert with `mathutils`? There's no direct sRGB→linear in mathutils except Color doesn't convert; I can use `colorsys`? Simpler: use the given values directly; they read fine. Fine.
- mat_carved: (0.35,0.22,0.10).
- mat_stone: (0.62,0.60,0.57) rough .85 + noise bump.
- mat_tile: (0.42,0.45,0.48) rough .6, slight noise.
- mat_finial: (0.5,0.5,0.5).
- mat_dark (shadow lines/caps): (0.30,0.31,0.33).
- mat_cap: (0.35,0.37,0.40).

Noise bump: add TexNoise → Bump → Normal. Set scale.

World: set background color grey 0.5: nodes WorldOutput ← Background (Color (0.5,0.5,0.5), Strength 1.0). With AgX this renders medium grey.

Lights: key: Area light upper-left, e.g., location (-6,-4? upper-left from camera view: camera at +Y; left of frame is -X) location (-5.5, 6.5, 8.5), energy 500 (Blender 4+ uses watts for area? area light energy ~ W). Use large size 6, energy ~ 800? With AgX and cycles, area 6m at distance ~10. Let's set key size 5, energy 1200? Hmm tricky; alternatively use sun + area. I'll use key AreaLight energy 900 at (-6,7,9) rotated toward pavilion; fill AreaLight energy 350 at (6,5,5); plus soft overhead? Add sun 2.0 for definition. Also enable soft shadows default. Add ambient via world strength 1. These are guesses but reasonable.

Camera: lens 58, location (0, 12.6, 5.9), look_at (0,0,3.35). Use track-to or compute rotation via quaternion: use `cam.rotation_euler` from direction: set with `mathutils.Vector` and `cam.rotation_mode='QUATERNION'`, direction = target-loc, use `Rotation` matrix: `mat = track`... Easiest: create empty at target? Use constraints: add Track To constraint to camera targeting an empty; must ensure empty in scene. Or use `bpy.ops.object.camera_add` then set rotation via `from mathutils import Matrix; rot = ...`. I'll add an empty at (0,0,3.3), constraint TRACK_TO with track axis -Z? Camera looks down -Z; use TRACK_TO, track_axis='TRACK_NEGATIVE_Z', up_axis='UP_Y'. Good.

Sampling: 96 adaptive denoise. 768².

Save then render; render must be last statement. save_as_mainfile before render.

Structure code with helper functions. Ensure no crash: guard look names in try/except.

Stone block lines: add horizontal groove on platform riser: thin dark hex ring? Use a second slightly inset darker thin hex prism band between tier1 and tier2? I'll add thin dark hex ring mesh (open?) Simplest: add thin box lines on riser? For a hex prism, adding flat vertical dark strips on each facet riser: for each of 6 facets, 2-3 vertical thin dark boxes slightly offset from face. Facet face distance apothem 3.03; place strips at distance 3.035 height range of tier1 riser, depth 0.01. Looks like block joints. Do for tier1: vertical joints at a positions... I'll add for each facet 2 vertical thin boxes (0.035 wide, depth 0.012, height 0.42) at facet local x offsets ±R*0.55. Plus horizontal thin line separating tiers: thin hex prism radius 3.52 h 0.05 dark at z 0.44? Eh, tiers already separate. Keep vertical joints only.

Number check: objects count maybe 80 — fine.

Rafters angle: under eave mid at radial direction per facet center angle φ=90+k*60, plus offsets across width. Position r=3.95..4.3 at z 5.2, tilt -18° (outward down). matrix from orientation: direction d = (cosφ, sinφ, -tan18°≈-0.32) normalized; cylinder along Z default → align Z to d via quaternion from (0,0,1) to d; then translate. Use mathutils Quaternion rotation.

Barrel tile orientation: computed via mesh generation directly — no object transforms.

Let me now also compute facet hip angles: vertices at 0,60,...,300. Facet k between vertex k and k+1, center angle φ_k = 30+k*60. Front facet with φ=90 → k=1 (between v60 and v120). Open entrance there.

Columns at radius 2.55 at vertex angles.

Beams: between adjacent columns: chord length = 2*2.55*sin30 = 2.55. Beam box: depth (radial) 0.34, height 0.42, width 2.55+overhang 0.3 at ends? Build each beam centered at facet center, aligned horizontal perpendicular to radial dir: position (apothem 2.55*cos30=2.21, z 4.75), rotation z = φ, box dims (chord=2.79, height 0.42, depth 0.36) along x. For each facet k.

Frieze panel below beam: same center, z 3.95..4.55, width 1.9 (between columns), height 0.6, depth 0.06, fretwork dark-ish red.

Spandrel corner brackets at beam corners at columns: small scroll (box rotated 45) — add small triangular prism? Add small L-brackets: two rotated boxes at 45° at panel top corners, carved wood. Keep.

Railing: for facets except φ=90: top rail box at z 2.02 (w chord-0.2=2.35, h 0.09, d 0.14), bottom rail z 1.16, posts at both ends z 1.15..2.06 square 0.14, fretwork panel between z 1.28..1.98 width 1.9 height 0.68. Also mid posts? Add one center post small 0.1.

Column capital: z 4.4..4.62: small disc red r 0.32 h 0.1 + carved box tiers:
tier1: box 0.78² h 0.12 carved; protruding blocks: 4 boxes 0.22 offset x/y; tier2 box 0.62² h 0.10 red; top plate red 0.55² h 0.08. Corner bracket for hip: extra dark arc + knob.

Eave fascia: hex prism radius 4.0 (slightly bigger than facet eave mid 4.1? use 4.12), height 0.22, at z 5.32 — but roof eave mid z 5.5; fascia just below. Radius: facet mid at eave 4.1; hex apothem for radius 4.75? For hex cylinder radius parameter R, apothem=R*cos30=0.866R. Want apothem ≈4.1 → R=4.73. Use hex cylinder radius 4.72, height 0.2, y-offset? rotate same as columns (vertices at k*60). Dark red.

Roof extends beyond fascia to 4.1 apothem — matches.

Hip eave corner radius 4.55 → apothem irrelevant (corners at vertices). Tips curl up to z 6.15.

Wait — hip corner at radius 4.55 vs facet eave mid 4.1 — facet width at eave = chord between corners at r 4.55?? The facet straight edge between two hip tips: chord length = 4.55 (hex). Mid-eave of facet at apothem: 4.55*cos30 = 3.94. I set facet eave mid 4.1 bulge outward — slightly beyond apothem; fine, eave mid slightly bowed out. And z mid-eave = hip z - sag(0.5): hip corner z 5.85 → mid 5.35. OK set hipTipBase z=5.8, sag 0.5 → mid 5.3. Fascia apothem 3.95 → hex radius 4.56, z 5.18 h 0.22. Rafters z 5.05 under.

Let me finalize profile function used by both roof surface and tiles:
hip(u): u in [0..1]: r = 0.45 + (4.55-0.45)*u^0.92? For r vs z relation doesn't need match. z_hip = 7.35 - 1.55*u^0.62; r_hip = 0.45 + 4.1*u^0.95.
At u=1: z=5.8, r=4.55 ✓.
Facet point: lerp hipA/hipB then dip: dip=0.5*u^2.1*(1-a^2); z -= dip; bulge: radial outward offset along bisector dir = 0.28*u^2*(1-a^2); position += dir_bisector * bulge.
dir_bisector at facet center angle φ: (cosφ, sinφ).

Tile profile point P(a_fixed, u) same formula.

Apex coverage: finial base radius 0.58 hides top ring (0.45). Good. Also add apex cap hexagonal plate radius 0.6 z 7.33 red? Finial base covers.

Now counts: roof grid 6 * (24*12 quads) ≈ 1700 faces + tiles ~6*13*(14*6*2 + cap 6) ≈ 6*13*~180 ≈ 14k faces + hip tubes 6*(20*10*2)=2400. All fine.

bmesh spin for finial: build profile faces strip: verts at (r, 0, z0+offset)? Finial positioned at apex center: base z=7.3.

Simpler finial: use bpy.ops.mesh.primitive_cone etc.? Lathe via spin is fine. Implement:
- bm new; create verts for profile (r_i, 0, z_i). Create faces between consecutive profile verts and axis? Include axis points for caps. Profile from axis bottom (0,0,0)? Let's list profile (r,z) relative finial origin:
(0.0,0.0),(0.52,0.0),(0.56,0.05),(0.56,0.10),(0.47,0.14),(0.47,0.19),(0.36,0.23),(0.37,0.30),(0.30,0.34),(0.30,0.40),(0.23,0.44),(0.19,0.50),(0.13,0.66),(0.085,0.84),(0.04,1.02),(0.0,1.12)
That's moulding drums + teardrop. Spin 24 steps. Then offset object z=7.3. Material finial. 

Ground plane: 40x40 at z=-0.02, grey matte (0.45), is_shadow_catcher = True. With world grey background, shadow shows.

Also add contact shadow softness: Cycles area lights give soft shadows.

Render check: keep samples 96.

Edge cases: `scene.view_settings.look` — guard try. `view_transform='AgX'` guard.

Random seed 42; maybe add slight per-column variation? Not needed.

Stone material noise: TexNoise scale 8 → bump 0.15 for granite; tiles noise scale 20 bump 0.1 (or use for roughness variation). Red lacquer: roughness 0.42 base with noise → roughness input via map range. Keep simple: Bump variations only, plus roughness variation for red via noise→ColorRamp? Keep moderate: red rough 0.4, bump small.

Write code carefully.

Helper: make_material(name, base, rough, metallic=0.0, bump_scale=None, noise_scale=...).

Helper hex_prism(name, radius, z0, z1, bevel...) — use bmesh cylinder with 6 segments via create_cone(segments=6), then bevel via modifier? Bevel modifier on bmesh object: add modifier BEVEL width, segments 2, or do chamfer manually in bmesh: after create_cone, add bevel modifier with limit none. Mesh with bevel modifier renders fine unapplied. Platform bottom tier bevel 0.08, tier2 bevel 0.06. Add `bpy.ops` not needed; modifiers via object.modifiers.new.

Note: bevel on n-gon faces of hex prism: fine.

create_cone orientation: default along Z, depth centered at origin — translate z accordingly. Position: bm at origin, create cone matrix translation (0,0,(z0+z1)/2), depth = z1-z0. Then object location 0.

Vertical joint strips: small boxes: bmesh create_box? bmesh.ops.create_cube with size then scale matrix — use create_cube + matrix scale? create_cube size 1 then transform. I'll use primitive via bmesh ops with matrix including scale. Easier: create boxes via `bmesh.ops.create_cube(bm, size=1)` then scale verts — messy. Alternative: use bpy.ops.mesh.primitive_cube_add for simple boxes? Ops in background fine. But mixing many objects... acceptable: use bpy.ops for boxes/cylinders, bmesh for complex. However bpy.ops adds objects to scene and sets active — need care. I'll mostly use bmesh with create_cone and custom quad creation. For boxes: create via create_cube(size=1, matrix=Matrix.Diagonal(scale) @ Matrix.Translation(loc) @ rotation). Matrix composition: M = Matrix.Translation(loc) @ Matrix.Rotation(...) @ Matrix.Diagonal(scale). create_cube accepts matrix param. Yes bmesh.ops.create_cube(bm, size=1.0, matrix=M, calc_uvs=False).

Cylinder create_cone(bm, cap_ends=True, radius1=r, radius2=r2, depth=h, segments=16, matrix=M).

Half-pipe tile: build custom: rings along curve.

Implement everything in one script with functions; final collection linking. Ensure all objects linked: helper `finalize(bm, name, mat, smooth=False)` → create mesh, object, link, set materials.

Materials per face index: assign list; mesh.materials.append each.

Sun light: bpy.ops.object.light_add? Use bmesh-independent ops: lc = bpy.data.lights.new(...); object. Use data API to avoid context issues:
light datablock + object + link. Good.

Camera data API similarly.

World: scene.world = bpy.data.worlds.new; nodes.

Shadow catcher: plane mesh via ops or bmesh; set obj.is_shadow_catcher = True, obj.cycles... in 4.x property `is_shadow_catcher` on object. Guard try/except.

Track To constraint: cam.constraints.new('TRACK_TO').

Compose code now. Watch length — it'll be long (~600 lines). Fine.

Some numeric details:

Platform: tier1 radius 3.55, z 0..0.5, bevel 0.09; tier2 radius 3.12, z 0.5..0.92, bevel 0.07. Floor top 0.92. Plinth discs z 0.92..1.08 r 0.4 h — cylinder 16 seg bevel small. Columns z 1.05..4.55 (taper r .29→.25), 16 seg.

Column base disc slightly wider with bevel: create_cone radius 0.42/0.38? make two stacked: bottom disc r 0.42 h 0.07, top r 0.34 h 0.09.

Beam: z center 4.72, box w 2.85 h 0.42 d 0.36 red. Beam end caps extend past columns slightly.

Bracket set at column top: z from 4.5: 
- plate carved 0.84² h 0.10 at z 4.56..4.66? Overlaps beam zone—beam z 4.51..4.93. Brackets sit on columns supporting beam? In reference brackets under architrave corners. Place bracket tiers below beam between columns top and beam: simpler stack above capital under beam: it's decorative; overlaps fine visually? Avoid interpenetration mess: capital zone z 4.45..4.6: small disc red r0.3.
Then beam 4.55..4.97 (h .42 center 4.76).
Above beam: bracket sets z 4.97..5.45 supporting roof:
- tier A: carved box 0.66² h 0.12 (z 4.97..5.09)
- 3 protruding blocks each direction: boxes 0.16 at z 5.09..5.21 offset ±0.30 outward, carved
- tier B: carved box 0.5² h 0.10 (5.21..5.31)
- blocks 0.13 offset ±0.22 z 5.31..5.42
- top plate red 0.44² 0.07 (5.42..5.49)
Roof eave mid underside ~5.3 at fascia z 5.18 top 5.29 — sits on brackets ✓. Brackets at column tops only (not between).

Dragon scroll at outer corners (hip tips under eave at columns): for each vertex column, on outer side: an arc scroll: 3 boxes rotated + sphere. Position radius ~3.0 from axis at column angle, z ~5.1, hanging below eave. Dark carved material. Construct: for j in 0..2: box 0.22-0.06j offset outward and down along curve; plus final sphere r 0.09 at end. Slight rotate toward outward.

Frieze panels: width 1.85, height 0.62, bottom z 3.82, top 4.44 — hangs below beam (beam bottom 4.55)? gap small; set panel z 3.9..4.5. Columns at panel ends frame it. Fretwork depth 0.06, centered at apothem 2.21 (same as beam). Spandrel: small diagonal scroll at 4 top corners: box 0.3×0.08 rotated ±45°, carved wood, positioned at panel top corners just inside columns.

Railing for non-front facets: top rail z 1.98 h 0.1 depth 0.16; bottom rail z 1.22 h 0.08; posts end square 0.15 at z 1.15..2.1 at ±(chord/2-0.1); fretwork width 2.1 height 0.62 between z 1.32..1.94; center small post 0.11.

Entrance bay: nothing.

Roof surface normals/smooth: shade smooth for roof; flat for beams/platform (but hexagon flat facets → flat shading good; bevel edges smooth? fine as is).

Hip tubes: sample hip(u) plus tip extension extra points:
tip_extra = [(r 4.72, z 5.95), (r 4.82, z 6.12), (r 4.78, z 6.3)] curled? S-curve: after (4.55,5.8): (4.68,5.98), (4.78,6.2) then ball at (4.8,6.34) r 0.12 carved? Reference tips point upward like horns. Hip ridge tube radius: 0.15 mid, tapering 0.11 near tip; plus a pointed knob: cone at tip? Add small cone (radius .13 →0) length .35 at tip pointing along last segment dir. Good.

Hip tube as bmesh tube: N samples=22, circle 10 seg. Compute frames: T from polyline tangents; S = horizontal-ish perpendicular: S = normalize(cross(T, z-axis)); N = cross(S,T). radius(s) profile: 0.16*(1 - 0.3*s^3) with s in 0..1 tip taper. Hip material: tile ridge material — darker blue-grey, mat_hip (0.36,0.38,0.41) rougher. 

Tube for 6 hips + facet surface + tiles merged.

Fascia: hex radius 4.58 (apothem 3.97) h 0.24 z 5.0..5.24, dark red-brown (use carved dark red) — create_cone 6 seg.

Eave shadow board: same hex z 5.24 thin dark? skip.

Rafters: per facet 8, position across facet chord at u_end (eave), from z under fascia 5.0 sticking out/down: direction d=(cosφ, sinφ, -0.35) normalized; center at apothem 3.85 + offset along d*0.0? Length 0.62: from r 3.75 to 4.25. z center ~4.95. radius 0.06, 8 seg, red-dark. Wait rafter ends visible under eave pointing outward and slightly down — yes.

Also add eave tile end caps: included in tiles at u_end 1.02 caps.

Count total objects maybe: platform 2, plinths 12 (merged per column? just add objects ~), columns 6, capitals ~30 boxes — many small objects. Merge capital boxes into one bmesh per column or global. Use global bmesh for "wood red" merged? Simpler: build ALL static red boxes into shared bmesh per material group? That reduces object count drastically. I'll create global bmesh accumulators: bm_red, bm_carved, bm_stone, bm_tile etc. Add geometry via matrices. Finalize into ~10 objects. 

Implement add_box(bm, dims, loc, rot_z or euler, mat_index=0). add_cone(bm, r1,r2,depth,loc,rot?,segments, mat_index).

All geometry built in world coords directly — no object transforms needed except camera.

Rotation support: matrix = Translation @ Rotation(axis, angle). Provide rot_euler optional: matrix = Translation @ Euler.to_matrix() (Euler order default). Use Euler.

Facet beam/panel rotation about Z only.

Columns: create_cone with translate loc and rot none (axis Z) radius taper.

Plinths, capital blocks, beams, rails, posts, spandrels, brackets, scroll boxes, steps (stone), vertical joints (dark, stone-dark material), rafters (red dark → use bm_carved? use separate dark red bm_reddark — I'll reuse carved for rafters? Rafter ends in reference are red. Use red).

Fascia hex: into bm_darkred (make material dark red (0.35,0.09,0.05)).

Hip tips knob spheres: sphere via bmesh create_uvsphere radius .12, into bm_hip.

Finial separate object (one mesh with spin).

Roof surface mesh: build directly; one object with mat_tile single material, smooth.

Tiles mesh: two materials (tile, cap dark). Smooth shading off (flat-ish) but arc smooth: set use_smooth per face — arc faces smooth, cap flat. Just shade all smooth; caps are flat discs with radial tris — smooth would look odd; set cap faces not smooth. Handle via polygon use_smooth selection by material_index: faces with cap material → flat. foreach_set use_smooth on rest.

Normals recalc for custom bmesh faces: bm.normal_update / recalc.

Let me write the code.

Details for roof surface construction:
```
PHI = [30+60*k degrees] facet centers; vertex angles 60k.
def hip_point(angle_rad, u):
    r = 0.45 + (4.55-0.45)*(u**0.95)
    z = 7.35 - 1.55*(u**0.62)
    return Vector((r*cos, r*sin, z))
def facet_point(k, a, u):
    phiA = vertex k, phiB = vertex k+1
    pA = hip_point(angA,u); pB = hip_point(angB,u)
    p = pA.lerp(pB, (a+1)/2)
    phiC = (angA+angB)/2
    dip = 0.5*u**2.1*(1-a*a)
    bulge = 0.30*u**2*(1-a*a)
    p.z -= dip
    p.x += cos(phiC)*bulge; p.y += sin(phiC)*bulge
    return p
```
Grid nu=22 u from 0..1, a=-1..1 na=12. Faces quad. Smooth.

Tile points same function. Tile arc radius 0.16; tile radial offset above surface: along N. Compute P, T=(P(u+δ)-P(u-δ)).normalized; S=normalize(cross(T,(0,0,1))) — if T near vertical S degenerate; concave slope never vertical ✓. N=cross(S,T).normalized; ensure N points outward/up: N=N if N.z>0 else -N... N should have positive dot with horizontal radial? For roof slope pointing outward, N ≈ outward & up ✓ if sign wrong flip. Arc points: θ 0..π: offset = S*cosθ*rT? Arc spanning across: points at P + (S*cosθ*(1.0) + N*sinθ)*rT? Wait cross S,T gives N; arc plane spanned by S and N ✓. Also raise tile slightly: center at P + N*0.02.

Rings: for j in range(M): u_j = 0.10 + (1.03-0.10)*j/(M-1). Arc seg A=6 (7 pts). Vertices grid (M,7). Faces between rings. Cap at last ring: center P_end + T*0.02, disc radius rT: fan faces center+arc pts. Cap slightly larger 0.175. Also start cap? At top tiles merge near apex—hidden under finial, skip start caps.

Tiles at a positions: facet eave chord half-width at u=1: |P(±1)|=4.55 radius; chord half = 4.55*sin30=2.275. Tile spacing 0.345; offsets from -2.14 to 2.14 in horizontal chord distance — but a is lerp param; a=1 ↔ corner. Tile at a=±0.94 would nearly be at corner; place tiles a in np.linspace(-0.88,0.88,13). Convert needed? no, use a directly.

Tile material indices: body 0, cap 1.

Hip tip extension points in hip_point extended:
```
def hip_curve_points(angle): 
   pts=[hip_point(angle,u) for u in linspace(0,1,16)]
   r=4.55; base top p=(r*cos,r*sin,5.8)
   pts += [(4.70c,4.70s,6.02),(4.79c,4.79s,6.22)]
   return pts
```
tube radii: along array, mid 0.17 → 0.12 at tip.

Knob: cone at tip along dir of last segment: length 0.4 radius 0.16→0.02 pointed upward curl — plus sphere r0.1 at base? Add pointed cone, carved? hip material.

Finial z base 7.30 overlapping apex ring 7.35 top? finial base slab z 7.28..7.4 covers roof top ✓. Apex ring at 7.35 with r .45; finial base r .56 ✓.

Steps: box step1 dims (2.4, 0.7, 0.22) loc (0, 3.35, 0.11); step2 (1.9,0.5,0.22) loc (0,3.15,0.33)?? tier1 front face apothem 3.55*cos30=3.07; step2 touches face: y 3.07+0.25=3.32? Overlap ok. step1 y 3.55 z 0..0.22, step2 y 3.25 z 0.22..0.46. Ground 0 ✓. stone.

Vertical joints on tier1 riser: face plane y=... per facet center φ: joints at local offsets ±0.9: positions: face_center=(apothem 3.07*(cosφ,sinφ), z 0.25); offset dir S=(cos(φ+90),sin(φ+90)); each joint box dims (0.05, 0.06, 0.44) located at face + normal*0.0 (slightly proud) rot_z=φ, dark. Also on tier2 riser similar smaller? add same.

Horizontal line between tiers: thin dark hex prism radius 3.56 h 0.05 at z 0.47? partially hidden. skip.

Light gray stone joints color (0.42,0.41,0.39).

World/background + AgX.

Camera framing check: model half-width ~4.8, height 8.8 (finial top 8.4). Square 768. Camera y=13.2, z=6.0, target (0,0,3.6). fov with lens 60mm: sensor 36mm → fov_h = 2*atan(18/60)=33.4°, horizontal half-angle 16.7°; at distance ~13, half-width visible = 13.3*tan16.7 ≈ 4.0 — too tight! Need ~5.6 half-width incl margin. Distance 13.3 too close with 60mm. Options: raise y to 17.5 or reduce lens to 45? Requirement ~50–70mm. Use lens 55, distance 18? half-width needed 5.3 → tan(half)=5.3/d; lens 55: half angle 2*atan(18/55)/... fov=2*atan(36/(2*55))=2*atan(0.327)=36.2°, half 18.1°, tan=0.327; d=5.3/0.327=16.2. Vertical fov same (square sensor crop?) render aspect 1:1, sensor fit auto → vertical fov with 36mm? Blender sensor fit AUTO: for square render, horizontal fit, sensor width 36 → vertical fov same 36.2°, half-height tan 0.327*d. Height needed ~9.3/2=4.65 + margin → fine. Set camera (0, 16.4, 6.3), target (0,0,3.55): elevation atan(2.75/16.4)=9.5°. Slightly low; raise camera z 6.8 → 11.4°. Good. Add margin: maybe (0,17.2,7.0). I'll use 50mm? prompt says 50–70; use 55.

Actually with such distances fine.

Energy lights: key area 6x6 at (-7, 9, 10) energy 1000, fill area 5x5 (7,7,6) energy 400, rim/back small 200 from (0,-8,8)? plus sun 1.2 from (-4,8,9)? Avoid overexposure; test-ish values. AgX medium high contrast handles. I'll set key 900, fill 350, sun 1.5 strength... Sun strength 2.5 maybe. OK.

Also `scene.render.engine='CYCLES'`, samples 96 adaptive, denoise.

Write final code now. Keep try/except around look/AgX. Also guard is_shadow_catcher.

For materials creation, set base color with mathutils Color? just tuples (values are linear-ish; fine).

Bump: 
```
def add_noise_bump(mat, scale, strength):
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].value = scale; tex.inputs['Detail'].value=4
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].value=strength
    nt.links.new(tex.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
```

Stone roughness high.

Let me carefully write helper for euler box matrix:
```
def box_matrix(loc, dims, rot_z=0.0, rot_euler=None):
    M = Matrix.Translation(Vector(loc))
    if rot_euler is not None: M = M @ Euler(rot_euler).to_matrix().to_4x4()
    elif rot_z: M = M @ Matrix.Rotation(rot_z, 4, 'Z')
    M = M @ Matrix.Diagonal(Vector((dims[0],dims[1],dims[2],1.0)))
    return M
def add_box(bm, dims, loc, rot_z=0.0, rot_euler=None, mat_index=0):
    bmesh.ops.create_cube(bm, size=1.0, matrix=box_matrix(...)) ... set face material_index: faces created are selected? create_cube returns geom in result['geom']; iterate faces set index.
```
Capture geom from ops result.

add_cone similar; uvsphere for knobs.

Finalize: create mesh from bm, assign materials, link.

Time to write. Also `random.seed(42)`.

One more: `bpy.ops.wm.read_factory_settings(use_empty=True)` at start after imports.

Ensure polygon count ok.

Code length ~500-700 lines. Go.