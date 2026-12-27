for c in (fx,flow,leaffx):
 for o in c.objects:o['gw_skip']=True
sc['note']='Chapter 01  ·  八秒风场循环  ·  24 fps  ·  1–192'
for f,n in [(1,'秋风'),(49,'掠草'),(97,'扬旗'),(145,'余烬')]:sc.timeline_markers.new(n,frame=f)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   v=area.spaces.active;v.region_3d.view_perspective='CAMERA';v.shading.type='SOLID';v.shading.color_type='TEXTURE'
   v.overlay.show_overlays=False
sc.camera=bpy.data.objects['交战全景']
sc.frame_set(1)
sc.render.use_persistent_data=True
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Embers-Wind.blend'),compress=True)
if 'final' in sys.argv:
 sc.render.filepath=str(P/'frames/field_')
 bpy.ops.render.render(animation=True)
 sc.frame_set(193);sc.render.filepath=str(P/'seam.png');bpy.ops.render.render(write_still=True)
if 'preview' in sys.argv:
 sc.render.resolution_x=1280;sc.render.resolution_y=720
 for f in (1,38,100,193):
  sc.frame_set(f);sc.render.filepath=str(P/('look'+str(f)+'.png'));bpy.ops.render.render(write_still=True)
