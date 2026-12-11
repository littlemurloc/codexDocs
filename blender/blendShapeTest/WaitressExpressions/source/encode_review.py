from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1];out=root/'checks/preview_frames'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.resolution_x=s.render.resolution_y=512;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.render.fps=24;s.frame_end=69
seq=s.sequence_editor_create().sequences.new_image('Review',str(out/'pose_0001.jpg'),1,1)
for i in range(2,70):seq.elements.append(f'pose_{i:04d}.jpg')
s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath=str(root/'Waitress_expressions.mp4');bpy.ops.render.render(animation=True)
