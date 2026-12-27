import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from camp import *
def obj(n,dt,c=rig):
 o=bpy.data.objects.new(n,dt);c.objects.link(o);return o
def cam(n,angle,w,target):
 c=obj(n,bpy.data.cameras.new(n));c.data.type='ORTHO';c.data.ortho_scale=w
 c.rotation_euler=(math.radians(90-angle),0,0)
 c.location=V(target)+c.rotation_euler.to_matrix()@V((0,0,132));c.data.clip_end=410
 return c
sc.camera=cam('交战全景',39,112,(0,4.5,0))
mood=cam('秋野暮照',34,111,(0,8,0))
for x,y in [(16,23),(20,25),(24,24),(44,31),(14,31),(26,34)]:
 o=obj('余火映照',bpy.data.lights.new('余火','POINT'));o.location=(x,y-1.8,H(x,y)+2.1)
 o.data.energy=1050;o.data.color=(1,.17,.016);o.data.shadow_soft_size=2
bs=M.node_tree.nodes.get('Principled BSDF')
nodes=M.node_tree.nodes
uv=nodes.new('ShaderNodeTexCoord');sp=nodes.new('ShaderNodeSeparateXYZ')
M.node_tree.links.new(uv.outputs['UV'],sp.inputs[0])
def gt(v,a):
 q=nodes.new('ShaderNodeMath');q.operation='GREATER_THAN';q.inputs[1].default_value=a
 M.node_tree.links.new(v,q.inputs[0]);return q.outputs[0]
q=nodes.new('ShaderNodeMath');q.operation='MULTIPLY'
for idx,k in enumerate([gt(sp.outputs['X'],.625),gt(sp.outputs['Y'],.875)]):M.node_tree.links.new(k,q.inputs[idx])
M.node_tree.links.new(q.outputs[0],bs.inputs['Emission Strength'])
bs.inputs['Emission Color'].default_value=(1.55,.31,.011,1)
plan=cam('阵位俯视',90,118,(0,0,0))
detail=cam('黄巾残寨',29,55,(27,22,5))
sun=obj('金秋斜照',bpy.data.lights.new('落日','SUN'));sun.rotation_euler=V((.94,-.48,-.92)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=5.4;sun.data.color=(1,.79,.54);sun.data.angle=.095
sc.world=bpy.data.worlds.new('薄暮');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.46,.61,.85,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.72
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
try:
 cp=bpy.context.preferences.addons['cycles'].preferences
 cp.compute_device_type='CUDA';cp.get_devices()
 for d in cp.devices:d.use=d.type=='CUDA'
 if any(d.use for d in cp.devices):sc.cycles.device='GPU'
except Exception as exc:print(exc)
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_x=1440;sc.render.resolution_y=810;sc.render.resolution_percentage=100
sc.render.filepath=str(P/'draft.png')
if 'draft' in sys.argv:
 sc.camera=sc.camera
 bpy.ops.render.render(write_still=True)
else:
 exec((P/'deliver.py').read_text(encoding='utf8'))
