import bpy,time,sys
s=bpy.context.scene
for o in s.objects:
 if o.type=='MESH':print(o.name,o.data.name,len(o.data.vertices),[m.name for m in o.data.materials])
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=8
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
for f in range(3):
 s.frame_set(f+1)
 t=time.time()
 s.render.filepath=bpy.path.abspath('//../v4/speed.png')
 bpy.ops.render.render(write_still=True)
 print('time',time.time()-t,flush=True)
