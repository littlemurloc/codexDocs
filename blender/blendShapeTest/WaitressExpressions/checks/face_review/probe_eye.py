from pathlib import Path
import bpy, numpy as np
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene;s.frame_set(1)
for n in ['eyeLeft','eyeRigh']:
 o=s.objects[n];o.data.calc_loop_triangles();a=bpy.data.images.get('Map #9');print(n,'mat',[(m.name) for m in o.data.materials],[(u.name) for u in o.data.uv_layers])
 print('sample',np.array([list(o.matrix_world@v.co) for v in o.data.vertices])[:4])
