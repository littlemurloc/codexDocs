import bpy,numpy as np,json,math
from pathlib import Path
P=Path(__file__).resolve().parent
sc=bpy.context.scene
assert sc.frame_end==192 and sc.render.fps==24
data={o.data.name:o for o in sc.objects if o.type=='MESH'}
names=['V3_SunBanners','C1_Drum','V3_Persimmon','V3_Reeds','C1_GrassS','Fire','V3_Rill']
def snap(f):
 sc.frame_set(f);bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get()
 result={}
 for name in names:
  o=data[name].evaluated_get(dep)
  a=np.zeros((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel())
  result[name]=a
 for c in bpy.data.collections:
  if c.name.startswith(('09','10','11')):
   for o in c.objects:
    if o.type=='MESH' and not o.data.shape_keys:result[o.name]=np.asarray(o.matrix_world).copy()
 return result
first=snap(1);step=snap(33);last=snap(193)
err=max(np.max(abs(first[k]-last[k])) for k in first)
print('seam',err,'animated elements',len(first))
motion={k:float(np.max(np.linalg.norm(first[k]-step[k],axis=1))) for k in names}
print('movement',motion)
assert all(x>.02 for x in motion.values()) and err<.0002
for name in ['Persimmon.png','AutumnAtlas.png','Reeds.png']:
 im=bpy.data.images[name];assert im.packed_file and im.size[0]>0
invalid=[]
for objects in [bpy.data.materials,bpy.data.lights,bpy.data.objects,bpy.data.shape_keys]:
 for ob in objects:
  for o in [ob,getattr(ob,'node_tree',None)]:
   if o and o.animation_data:invalid.extend([(o.name,d.data_path) for d in o.animation_data.drivers if not d.driver.is_valid])
print('invalid',len(invalid),invalid[:5])
assert not invalid
(P/'animation-check.json').write_text(json.dumps(dict(seam_delta=float(err),max_displacement_m=motion,invalid_drivers=invalid,loop_frames=192),indent=2))
