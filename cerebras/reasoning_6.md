The user wants final touch-ups:

1) Framing: finial clipped — pull camera back slightly, same elevation, ~6-8% margin above tip, 5-7% below base. Move camera from 18.4 to maybe 19.6-20.0, keep target similar.

2) Gold bracket ornaments: remove floating cones/trumpets, rebuild as clean mirrored corbel pairs at each column top hugging column and one centered bracket at each hip under eave corner. Replace the "carved dragon-scroll spandrels" and chunky strut mess with tidy design.

3) Remove stray red curly squiggles at eave — the rafter ends are red (bm_rafter = bm_reddark, that's fine dark red). The "red curly squiggles" likely come from the dougong protruding blocks poking through the eave, and the scroll corbel cones. Also the rafters might stick too far out. Make rafters shorter/darker, tuck under eave.

Let me redo section 3/4 (frieze spandrels and bracket sets) and rafters cleanly, and move camera back.

Design for gold ornaments:
- At each of the 6 columns: mirrored pair of scroll corbels hugging column top just below the bracket plate, in the facet-perpendicular direction? Actually corbels should fan outward along the two adjacent facet directions. Simple: under column top plate, place two mirrored carved brackets, one on each adjacent facet side, angled outward. Each bracket: a sloped box strut + a small block + knob, mirrored.
- One bracket centered at each hip under eave corner: directly under hip tip direction, a larger corbel block stack connecting column top area to eave.

Simpler coherent approach: remove old scroll corbels entirely. For each column a: mirrored pair of corbels oriented along tangent directions of adjacent facets... To keep in facet planes, easier: per facet, at both beam ends (near columns), we already have que-ti spandrels. For gold set: per facet, add a centered-ish pair? The user asked: "each of the 6 columns gets a tidy mirrored pair of dark ochre-brown scroll corbels hugging the column top and supporting the eave beam, plus one neat bracket centered at each hip under the eave corner."

Implementation:
- Per column (angle a): for side in (-1,1): a corbel rotated mirrored. Place sloped box at column top, offset perpendicular... A mirrored pair relative to the radial axis: rotate around Z at angle a ± spread, with strut tilted. Build with Euler rotation about radial axis? Simplest robust: use add_box with rot_euler=(0, tilt, a + side*spread) such that each leans outward symmetric about radial direction. Spread ~0.45 rad? Actually "hugging the column top" — place them just outside column surface, angled like dougong brackets.

Let me do: for each column angle a, for side (-1, +1):
- strut_angle = a + side*0.0 (radial direction), tilt in the vertical plane containing radial: rotate about axis perpendicular to radial in horizontal plane. If box X along offset direction d = a + side*0.35, and we rotate about Y after rotating? Using rot_euler=(0, ±tilt?...). Easier: build corbel along radial direction with rotation about tangential horizontal axis.

Define for column a: radial dir R, tangential dir T. Mirrored pairs should lean toward the two adjacent facets (left/right of column as seen from outside). So corbels tilt in planes rotated a±0.5 rad about Z, tilting down-outward.

Use matrix approach:
M = Translation(pos) @ Rotation(z_ang, 4, 'Z') @ Rotation(tilt, 4, 'Y') then scale diagonal (along local X radial-ish, Y, Z). Side mirror: tilt sign mirrored.

Position: p = column_pos + dir(a + side*0.42)*0.28, z = DG_A - 0.05. Tilt: side*0.5? For mirrored look use tilt = side*0.42? Actually mirrored means tilt in opposite directions.

Also add 2-tier block stack under each: small stepped boxes + knob sphere at outer end, all carved wood.

Hip corner bracket: at each vert angle a, under eave corner, centered on radial: a solid 2-step corbel: base box at eave underside (z ~6.15), smaller box above, connecting visually down toward column/bracket top. Plus downward knob. Keep symmetric.

Rafter ends: shorten depth to 0.42, radius 0.060, place at z 5.9 ap 2.95, dark color (bm_rafter is bm_reddark — good). Ensure they don't poke past eave edge. They stick out under eave which is intended ("dark wood rafter ends beneath"). Fine.

Red squiggles along eave edge: likely the old scroll corbel cones sticking out beyond tile caps. Remove those entirely (they were the "carved dragon-scroll spandrels" plus the cone beaks). Also old "chunky que-ti" strut boxes with rot_euler containing phi might stick out. Keep que-ti struts but ensure they lie in facet plane and are short. The que-ti uses Rotation(phi,'Z') @ Rotation(ang,'Y') — after rotating Z by phi, local X is along facet tangent, so rotating about Y gives strut in vertical-tangent plane... wait that means strut leans along tangent, in facet plane. Good. But its position base at tangent offset ±(FRIEZE_W/2+0.10)=±1.05 from center, column at ±1.275 from center. Strut length 0.66 — fits. Keep but reduce depth to avoid poking out radially: 0.10 thick, fine.

Also tile end-caps: keep.

Camera: move to y=19.8, z=8.0? "same elevation" — elevation was atan((7.6-4.35)/18.4) ≈ 10°. Keep same angle: increase distance ~8%: y=19.9, z=7.9 (keep target z 4.35). Distance increase needed to fit ~85% height. Previously content spanned nearly full; finial tip ~ APEX_Z -0.18 + 1.78 ≈ 10.5 world; bottom 0. Framing: need to raise apparent margins. Distance 18.4→19.9 gives ~7.5% smaller. Good.

Finial position unchanged (good).

Let me also double check finial tip: APEX_Z=8.90, fin_obj.location z = 8.72; top = 8.72+1.78 = 10.50. Base bottom y=0. Model height 10.5. At 55-58mm lens from 20 units with 768px... will frame fine.

Write the full script with modifications:
- remove old scroll corbel block
- new gold bracket section
- rafters tweaks
- camera tweak

Ensure code valid. Also the user says keep everything else.