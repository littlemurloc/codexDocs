import bpy,sys,math
from pathlib import Path
from mathutils import Vector as V
P=Path(__file__).parent
sc=bpy.context.scene;sc.frame_set(38)
sc.render.engine='CYCLES'
for ob in sc.objects:
 if ob.type=='LIGHT':
  ob.hide_render=False;ob.hide_set(False)
  if ob.data.type=='SUN':
   ob.data.energy=4.2;ob.data.color=(1,.797,.58)
   ob.rotation_euler=V((.76,.39,-.8)).to_track_quat('-Z','Y').to_euler()
  else:ob.data.energy=340
sc.view_settings.exposure=.55
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.93
cp=bpy.context.preferences.addons['cycles'].preferences
cp.compute_device_type='CUDA';cp.get_devices()
for device in cp.devices:device.use=device.type=='CUDA'
sc.cycles.device='GPU' if any(d.use for d in cp.devices) else 'CPU'
sc.cycles.samples=4
sc.cycles.max_bounces=3
sc.cycles.transparent_max_bounces=12
sc.render.resolution_percentage=100
sc.cycles.use_denoising=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.resolution_x=1440;sc.render.resolution_y=810
sc.render.use_compositing=False
def view(label,pt,width,angle,yaw):
 c=bpy.data.objects.new(label,bpy.data.cameras.new(label));sc.collection.objects.link(c)
 c.data.type='ORTHO';c.data.ortho_scale=width;c.data.clip_end=500
 c.rotation_euler=(math.radians(90-angle),0,math.radians(yaw))
 c.location=V(pt)+c.rotation_euler.to_matrix()@V((0,0,148))
 sc.camera=c;sc.render.filepath=str(P/(label+'.png'))
 bpy.ops.render.render(write_still=True)
print('lights',[(o.name,o.data.energy) for o in sc.objects if o.type=='LIGHT'],sc.cycles.device)
version='v8' if 'W8_Fort' in sc.objects else 'v9'
view(version+'-yard',(19.6,22,3.3),51,43,0)
if version=='v9':
 view('v9-field',(0,.1,3),138,54,0)
 view('v9-close',(18,22,2),25,28,-18)
