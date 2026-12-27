import bpy
from pathlib import Path
P=Path(__file__).resolve().parent
sc=bpy.context.scene
bpy.ops.import_scene.fbx(filepath=str(P/'assets/W6_Hearth.fbx'),anim_offset=0,use_image_search=False)
fire=next(o for o in sc.objects if o.name=='W6_Hearth')
fire.find_armature().delta_location=(24,24,0)
for mat in fire.data.materials:
 for node in mat.node_tree.nodes:
  if node.type=='TEX_IMAGE' and not node.image.packed_file:node.image.pack()
keep=['W5_Standards','W5_Vanguard','W5_Banks','W5_Towers','W5_Palisade','W5_Foothill']
with bpy.data.libraries.load(str(P.parent/'v5/Wind5.blend')) as (a,b):
 b.objects=[n for n in a.objects if n in keep or n in [x+'_Rig' for x in keep]]
for o in b.objects:
 sc.collection.objects.link(o)
 o.hide_set(False);o.hide_render=False
for key in ('C1_Loess','C1_Ridge','C1_Terraces','C1_Hamlet'):
 o=next(o for o in sc.objects if o.type=='MESH' and o.data.name==key)
 o.hide_set(False);o.hide_render=False
for o in list(sc.objects):
 if o.type=='MESH' and o.hide_render:bpy.data.objects.remove(o,do_unlink=True);continue
 if o.type=='ARMATURE':o.show_in_front=False
 if o.type=='MESH':o['gw_skip']=True
sc.frame_set(1)
print([(o.name,o.type) for o in sc.objects if o.type in ('ARMATURE','MESH')])
assert len([o for o in sc.objects if o.type=='ARMATURE'])==8
assert len([o for o in sc.objects if o.type=='MESH'])==16
for o in sc.objects:
 if o.type=='MESH':
  for m in o.data.materials:
   for node in m.node_tree.nodes:
    if node.type=='TEX_IMAGE':assert node.image.packed_file
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   v=area.spaces.active;v.region_3d.view_perspective='CAMERA';v.shading.type='SOLID';v.shading.color_type='TEXTURE';v.overlay.show_overlays=False
sc['note']='Chapter 01 | Wind 6 | Y3 test scene'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01-Wind6.blend'),compress=True)
