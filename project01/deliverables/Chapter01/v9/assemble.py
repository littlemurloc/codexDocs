from pathlib import Path
import bpy,json,sys,math
from mathutils import Vector as V
P=Path(__file__).parent
sc=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
layout=json.loads((P/'layout.json').read_bytes())
for name in ['W8_Fort','W8_Fort_Rig','W7_Vanguard','W7_Vanguard_Rig','W5_Palisade','01 · 黄土地','残村瓦舍']:
 bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
for key,row in layout.items():
 bpy.ops.import_scene.fbx(filepath=str(P/'assets'/(key+'.fbx')),anim_offset=0,use_image_search=False)
 o=bpy.data.objects[key]
 o['gw_skip']=True
 x,h,z=row['pos_m'];pos=(x,-z,h-.035)
 if row['bones']:
  rig=o.find_armature()
  rig.delta_location=pos;rig.show_in_front=False
  assert not any(b.name.startswith(('Flame_','Ash_')) for b in rig.data.bones)
  assert len(rig.data.bones)==row['bones']
 else:o.location=pos
 for node in o.active_material.node_tree.nodes:
  if node.type=='TEX_IMAGE' and not node.image.packed_file:node.image.pack()
sc.render.fps=24;sc.frame_start=1;sc.frame_end=192;sc.frame_set(1)
assert sum(ob.type=='MESH' for ob in sc.objects)==13
for ob in sc.objects:
 if ob.type=='LIGHT':
  ob.hide_render=False
  if ob.data.type=='SUN':
   ob.data.energy=4.2;ob.data.color=(1,.797,.58)
   ob.rotation_euler=V((.76,.39,-.8)).to_track_quat('-Z','Y').to_euler()
  else:ob.data.energy=340
sc.view_settings.exposure=.55
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.93
marks=bpy.data.collections.new('Y3 · 烟尘定位')
sc.collection.children.link(marks)
for v in json.loads((P/'atmosphere.json').read_bytes()).values():
 x,h,z=v['pos_m']
 mark=bpy.data.objects.new(v['name'],None)
 marks.objects.link(mark)
 mark.location=(x,-z,h-.035);mark.empty_display_type='SPHERE';mark.empty_display_size=.24
 mark['Y3_effect_id']=v['model_id'];mark['scale_y3']=v['scale'][0];mark['gw_skip']=True
assert len(bpy.data.objects['W9_Loess'].data.vertices)==73*84
sc['note']='Chapter 01 | V9 | Native Y3 effects marked by empties'
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01-Wind9.blend'),compress=True)
