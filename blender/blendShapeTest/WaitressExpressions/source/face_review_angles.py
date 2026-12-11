from pathlib import Path
import bpy,sys,math
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
mode=sys.argv[-1]
directory=root/'checks'/'face_review'/mode
directory.mkdir(exist_ok=True,parents=True)
s.cycles.samples=4;s.render.resolution_percentage=50;s.render.use_persistent_data=True
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=89
cam=s.camera
at=Vector((0,-.006,.749))
for frame in ([196,347,373] if mode=='before' else [15,47,86,124,162,196,224,256,288,316,347,373,406,436]):
    for label,deg,height in [('front',0,0),('L45',45,0),('R45',-45,0),('L85',85,0),('R85',-85,0),('low',12,-.24)]:
        center=Vector((0,-.006,.780)) if frame in (86,288,347) else at
        a=math.radians(deg)
        cam.location=center+Vector((.64*math.sin(a),-.64*math.cos(a),height))
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=.121
        s.frame_set(frame);s.render.filepath=str(directory/f'{frame}_{label}.jpg')
        bpy.ops.render.render(write_still=True)
