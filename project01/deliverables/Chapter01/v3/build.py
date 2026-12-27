import bpy,sys,math,bmesh,json,random,os
from pathlib import Path
from mathutils import Vector as V,Matrix
from math import sin,cos,pi,atan2,sqrt
P=Path(__file__).resolve().parent
A=P/'assets'
sc=bpy.context.scene
R=random.Random(517)
u=R.uniform;pick=R.choice
Z=V((0,0,1));X=V((1,0,0));Y=V((0,1,0))
sc.render.engine='CYCLES'
cp=bpy.context.preferences.addons['cycles'].preferences
cp.compute_device_type='CUDA';cp.get_devices()
for device in cp.devices:device.use=device.type=='CUDA'
sc.cycles.device='GPU' if any(d.use for d in cp.devices) else 'CPU'
sc.cycles.samples=8
sc.cycles.max_bounces=5
sc.cycles.transparent_max_bounces=20
sc.render.resolution_percentage=100
sc.cycles.use_denoising=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
bpy.context.preferences.filepaths.save_version=0
def collection(label):
 c=bpy.data.collections.new(label);sc.collection.children.link(c);return c
art=collection('07  ·  秋野新作')
cameras=collection('08  ·  材质校样')
old={o.data.name:o for o in sc.objects if o.type=='MESH'}
def makecam(label,pt,width,angle=30,yaw=0):
 c=bpy.data.objects.new(label,bpy.data.cameras.new(label));cameras.objects.link(c)
 c.data.type='ORTHO';c.data.ortho_scale=width;c.data.clip_end=500
 c.rotation_euler=(math.radians(90-angle),0,math.radians(yaw))
 c.location=V(pt)+c.rotation_euler.to_matrix()@V((0,0,148))
 return c
main=sc.camera
views={'tree':makecam('丹柿 · 树冠',(-46.5,23,9.1),32,23,11),'stone':makecam('青苔 · 溪石',(27,-31,1.2),21,31,-13),'tower':makecam('烽楼 · 关寨',(34,25,9.2),29,23,16)}
def render(camera,name,w,h,samples=7):
 sc.camera=camera;sc.render.filepath=str(P/(name+'.png'))
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.cycles.samples=samples
 bpy.ops.render.render(write_still=True)
if 'before' in sys.argv:
 for k,c in views.items():render(c,'V2_'+k,1120,840,5)
else:
 exec((P/'craft.py').read_text(encoding='utf8'))
