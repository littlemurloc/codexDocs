from pathlib import Path
import json
import bpy
from mathutils import Vector
from math import radians,sin,cos
root=Path(__file__).resolve().parents[1]
out=root/'checks/face_review/transitions';out.mkdir(exist_ok=True)
s=bpy.context.scene;s.cycles.samples=3;s.render.resolution_percentage=40;s.render.use_persistent_data=True
s.render.image_settings.file_format='JPEG'
cam=s.camera
configs=[(196,[190,193,201,205,209],45,0),(316,[308,312,320,325,329],-45,0),(373,[368,371,377,383,389],12,-18),(347,[339,343,351,357,360],0,0)]
for peak,frames,yaw,pitch in configs:
    az,el=radians(yaw),radians(pitch);center=Vector((0,-.004,.779 if peak==347 else .746))
    cam.location=center+.60*Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.104
    for f in frames:
        s.frame_set(f);s.render.filepath=str(out/f'{peak}_{f}.jpg');bpy.ops.render.render(write_still=True)
