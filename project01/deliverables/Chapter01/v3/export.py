import bpy,sys,json
from pathlib import Path
P=Path(__file__).resolve().parent;A=P/'assets'
from mathutils import Vector as V
doc=json.loads((P/'manifest.json').read_bytes())
sc=bpy.context.scene
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.update()
for im in bpy.data.images:
 if im.name in ('Persimmon.png','Reeds.png','AutumnAtlas.png'):
  assert im.packed_file and im.has_data or im.packed_file and im.size[0]>0
  im.filepath='//assets/'+im.name
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01-V3.blend'),compress=True,relative_remap=False)
for im in bpy.data.images:
 if im.name in ('Persimmon.png','Reeds.png','AutumnAtlas.png'):im.filepath=str(A/im.name)
for key,record in doc['parts'].items():
 o=sc.objects[key]
 for m in o.data.materials:
  tr=m.node_tree;bs=tr.nodes.get('Principled BSDF')
  t=next((node for node in tr.nodes if node.type=='TEX_IMAGE'),None)
  if not t:continue
  record["materials"][m.name]=[t.image.name]
  tr.links.new(t.outputs['Color'],bs.inputs['Base Color'])
  if t.image.name in ['Persimmon.png','Reeds.png']:tr.links.new(t.outputs['Alpha'],bs.inputs['Alpha'])
 for mod in list(o.modifiers):o.modifiers.remove(mod)
 o.location=(0,0,0);o.select_set(True);bpy.context.view_layer.objects.active=o
 bpy.context.view_layer.update()
 f=A/'FBX'/(key+'.fbx')
 assert bpy.ops.export_scene.fbx(filepath=str(f),object_types={'MESH'},use_selection=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='RELATIVE',use_mesh_modifiers=True,mesh_smooth_type='FACE')=={'FINISHED'}
 o.select_set(False)
 data=f.read_bytes()
 for im in set(t for files in record['materials'].values() for t in files):assert im.encode() in data,(key,im)
 record['fbx_triangles']=sum(len(p.vertices)-2 for p in o.data.polygons)
doc['fbx_samples_tris']=sum(d['fbx_triangles'] for d in doc['parts'].values())
bpy.ops.wm.read_factory_settings(use_empty=True)
for key,record in doc['parts'].items():
 f=A/'FBX'/(key+'.fbx')
 bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False,use_anim=False)
 o=bpy.context.selected_objects[0];o.location=record['position'];bpy.context.view_layer.update()
 assert o.name==key and len(o.data.uv_layers)==1 and len(o.data.polygons)==record['fbx_triangles'] and len(o.material_slots)==len(record['materials']),key
 bbox=[o.matrix_world@V(p) for p in o.bound_box]
 limits=[min(p[k] for p in bbox) for k in range(3)]+[max(p[k] for p in bbox) for k in range(3)]
 diff=max(abs(a-b) for a,b in zip(limits,record['bounds']))
 assert diff<.085,(key,diff)
 found={n.image.name.split('.png')[0]+'.png' for m in o.data.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.size[0]>0}
 assert found==set(t for ts in record['materials'].values() for t in ts),(key,found)
 print('CHECKED',key,len(o.data.polygons),diff,found)
doc['fbx_roundtrip']=True
(P/'manifest.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
print(doc['fbx_samples_tris'])
