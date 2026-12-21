Fix create_cone call sites: tube_seg (line ~87), column create_cone (diameter1=0.30, diameter2=0.24, depth=COL_H), plinth create_cone (diameter1=0.56, diameter2=0.56, depth=0.09). Keep same values, rename keywords to radius1/radius2. Also check other bmesh.ops keywords: create_cone with cap_ends=True is fine; segments fine. `bmesh.ops.transform(bm, verts=..., matrix=...)` fine. `recalc_face_normals` fine.

Note the values: diameter1=0.30 -> radius1=0.30 (don't double). Same numeric values.

Output complete corrected script in one code block. Geometry unchanged otherwise.