import bpy,json
from pathlib import Path
P=Path(__file__).parent
sc=bpy.context.scene
for name in ['W7_Fort','W7_Fort_Rig']:
 bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
bpy.ops.import_scene.fbx(filepath=str(P/'assets/W8_Fort.fbx'),anim_offset=0,use_image_search=False)
o=bpy.data.objects['W8_Fort']
o['gw_skip']=True
rig=o.find_armature()
rig.delta_location=(26,22,0)
rig.show_in_front=False
assert not any(b.name.startswith(('Flame_','Ash_')) for b in rig.data.bones)
assert len(rig.data.bones)==45
for node in o.active_material.node_tree.nodes:
 if node.type=='TEX_IMAGE' and not node.image.packed_file:node.image.pack()
marks=bpy.data.collections.new('Y3 · 103000 · 火源定位')
sc.collection.children.link(marks)
for v in json.loads((P/'fires.json').read_bytes()):
 x,h,z=v['pos']
 mark=bpy.data.objects.new(v['name'],None)
 marks.objects.link(mark)
 mark.location=(x,-z,h-.035);mark.empty_display_type='SPHERE';mark.empty_display_size=.24
 mark['Y3_effect_id']=v['entity_id'];mark['scale_y3']=v['scale'][0];mark['gw_skip']=True
sc.frame_set(1)
assert sum(ob.type=='MESH' for ob in sc.objects)==13
sc['note']='Chapter 01 | V8 | 6 native Y3 effects marked by empties'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01-Wind8.blend'),compress=True)
