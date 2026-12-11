from pathlib import Path
import bpy,sys,json
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
mode=sys.argv[-1]
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
assert s.frame_end>=69 and 'Mouth and cheek | grin' in bpy.data.objects['body2'].data.shape_keys.key_blocks
for name in ['eyeLeft','eyeRigh']:assert bpy.data.objects[name].type=='MESH'
if mode=='stills':
    for f,name,cam in [(1,'neutral','Portrait - front'),(15,'grin','Portrait - front'),(47,'sob','Portrait - front'),(15,'checks/grin_quarter','Portrait - three quarter'),(47,'checks/sob_quarter','Portrait - three quarter'),(42,'checks/in_between','Portrait - front'),(86,'checks/half_blink','Portrait - front'),(124,'checks/half_jaw','Portrait - front'),(162,'checks/single_corner','Portrait - front')]:
        s.frame_set(f);s.camera=s.objects[cam];s.render.filepath=str(root/(name+'.png'));bpy.ops.render.render(write_still=True)
elif mode=='animation':
    s.frame_end=69  # Original two-expression MP4.
    s.render.resolution_percentage=80
    s.cycles.samples=10
    s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
    s.render.filepath=str(root/'Waitress_expressions.mp4')
    bpy.ops.render.render(animation=True)
elif mode=='realtime':
    bpy.context.preferences.filepaths.save_version=0
    s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=16
    s.frame_set(15)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Waitress_EEVEE.blend'))
elif mode=='verify_eevee':
    assert s.render.engine=='BLENDER_EEVEE_NEXT'
    s.frame_set(47);s.render.resolution_percentage=64;s.render.filepath=str(root/'checks/eevee_sob.png')
    bpy.ops.render.render(write_still=True)


