from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1];s=bpy.context.scene;s.cycles.samples=12;s.render.resolution_percentage=65
for f,n in [(86,'half_blink'),(124,'half_jaw'),(162,'single_corner')]:
    s.frame_set(f);s.render.filepath=str(root/'checks'/(n+'.png'));bpy.ops.render.render(write_still=True)
