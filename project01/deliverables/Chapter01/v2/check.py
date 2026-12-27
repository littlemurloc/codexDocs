import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parent
def read(name):return json.loads((P/name).read_bytes())
sc=bpy.context.scene;rec=read('mesh-stats.json');a=read('assets/catalog.json');formation=read('formation.json')
assert len(rec)==len(a)==15 and len(formation['rects'])==18
assert len([o for o in sc.objects if o.type=='CURVE'])==18
assert len([im for im in bpy.data.images if im.packed_file])>=2
assert len([o for o in sc.objects if o.type=='MESH'])==15
sys.path.insert(0,str(P.parent.parent/'GatePass/v7'))
import gatewalk_y3 as addon
addon.register()
b=addon.portable.compile_current(sc)
print('options',sc.gw_level,sc.gw_assets,sc.gw_project,sc.gw_origin[:])
assert b['instances']==read('layout.json')['instances'] and sc.gw_level=='EntryMap' and sc.gw_assets=='//assets/'
assert Path(bpy.path.abspath(sc.gw_assets)).resolve()==(P/'assets').resolve()
assert not sc.gw_project and not b['ground_cells'] and not b.get('markers')
def bounds(o):
 pts=[o.matrix_world@Vector(p) for p in o.bound_box]
 return [op(p[k] for p in pts) for k in range(3) for op in (min,max)]
bpy.context.view_layer.update()
limits={o.data.name:bounds(o) for o in sc.objects if o.type=='MESH'}
total=0
for key,v in a.items():
 f=P/'assets'/v['fbx']
 assert f.is_file() and f.stat().st_size>1000
 assert bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False, use_anim=False)=={'FINISHED'}
 o=bpy.context.selected_objects[0];assert o.name==v['mesh'],(o.name,v)
 assert len(o.data.uv_layers)==1 and len(o.material_slots)==1
 assert len(o.data.polygons)==rec[key]['tris']
 total+=len(o.data.polygons)
 o.location=rec[key]['pos'];bpy.context.view_layer.update()
 diff=max(abs(q-r) for q,r in zip(bounds(o),limits[key]))
 assert diff<.003,(key,diff)
print('FBX PASS',total)
(P/'verified.json').write_text(json.dumps(dict(meshes=len(a),triangles=total,uv=True,materials=True,bounds_tolerance_m=.003,formation_count=18,layout_matches=True,live_import=False),indent=2))
