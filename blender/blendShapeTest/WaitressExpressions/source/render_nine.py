from pathlib import Path
import bpy,sys,json
root=Path(__file__).resolve().parents[1]
clips=json.loads((root/'source/nine_clips.json').read_text(encoding='utf8'))
out=root/'checks/preview_frames'
s=bpy.context.scene
mode=sys.argv[-1]
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=89
s.render.resolution_percentage=80
s.cycles.samples=7
if mode=='peaks':
    frames=[c['peak'] for c in clips]
elif mode=='eevee':
    frames=[clips[-1]['peak']]
else:
    frames=range(clips[0]['start'],clips[-1]['end']+1)
s.render.use_persistent_data=True
for f in frames:
    s.frame_set(f)
    s.render.filepath=str((root/'checks' if mode=='eevee' else out)/(f'eevee_wink.jpg' if mode=='eevee' else f'pose_{f:04d}.jpg'))
    bpy.ops.render.render(write_still=True)
