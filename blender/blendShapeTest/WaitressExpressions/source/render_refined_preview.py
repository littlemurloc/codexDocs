"""Render the exact timeline frames represented by all web playback entries."""
from pathlib import Path
import bpy,sys
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=89
s.render.resolution_percentage=80;s.cycles.samples=7;s.render.use_persistent_data=True
out=root/'checks/preview_frames'
frames=[(f,f'pose_{f:04d}') for f in [*range(1,70),*range(184,454)]]
for i,label in enumerate(('blink','jaw','smirk')):
    frames.extend((70+i*38+k*2,f'{label}_{k}') for k in range(9))
for f,key in frames:
    s.frame_set(f);s.render.filepath=str(out/(key+'.jpg'))
    bpy.ops.render.render(write_still=True)
