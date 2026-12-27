from pathlib import Path
import bpy, sys, math, json, numpy as np
from mathutils import Vector as V
P=Path(__file__).resolve().parent
N='W9_Palisade'
C=P.parents[1]
row=json.loads((P/'layout.json').read_bytes())[N]
assert row['pos_m']==[23,.035,-24] and row['material']==1 and row['bones']==0
assert (P/row['texture']).read_bytes()==(C/'v3/assets/AutumnAtlas.png').read_bytes()
def inspect(packed):
    obj,=bpy.context.scene.objects
    assert obj.name==N and obj.type=='MESH' and not obj.animation_data and not obj.modifiers
    me=obj.data
    assert len(me.materials)==len(me.uv_layers)==1
    node,=[n for n in obj.active_material.node_tree.nodes if n.type=='TEX_IMAGE']
    assert node.image and tuple(node.image.size)==(1536,1024)
    if packed:assert node.image.packed_file
    assert len(me.loops)<65535 and len(me.loop_triangles)==row['triangles']<20000
    xyz=np.array([tuple(obj.matrix_world@v.co) for v in me.vertices])
    assert np.isfinite(xyz).all()
    coords=np.array([list(uv.uv) for uv in me.uv_layers.active.data])
    assert coords.min()>0 and coords.max()<1
    ids=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',ids.ravel())
    a,b,c=xyz[ids.T]
    amin=np.min(np.linalg.norm(np.cross(b-a,c-a),axis=1))*.5
    print('meshes 1, packed',packed,'loops',len(me.loops),'min area',amin,flush=True)
    assert amin>1e-8
    return xyz
bpy.ops.wm.open_mainfile(filepath=str(P/(N+'.blend')),load_ui=False)
original=inspect(True)
assert tuple(bpy.data.objects[N].location)==(23.,24.,0.)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(P/(N+'.fbx')),anim_offset=0,use_image_search=False)
xyz=inspect(False)+[23,24,0]
error=float(np.max(np.abs(xyz-original)))
assert error<.0001,error
x,y,z=xyz.T
for rect in json.loads((C/'v2/formation.json').read_bytes())['rects']:
    l,b,h,t=rect['bounds']
    assert not np.any((x>=l)&(x<=h)&(-y>=b)&(-y<=t)&(z>.45))
assert y.min()>18
print('PASS',row,'error',error,'bounds',xyz.min(axis=0),xyz.max(axis=0))
if '--preview' in sys.argv:
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=2;sc.cycles.max_bounces=1
    sc.render.resolution_x=1344;sc.render.resolution_y=620;sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new('Dusk');sc.world.color=(.43,.47,.55)
    sc.view_settings.view_transform='Standard'
    bpy.ops.object.light_add(type='SUN',location=(0,0,14))
    sun=bpy.context.object;sun.data.energy=3.3;sun.data.angle=.19
    sun.rotation_euler=V((.55,.44,-.8)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam=sc.camera=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=14
    target=V((42-23,21-24,2.55))
    cam.location=target+V((5,-20,8))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.image_settings.file_format='JPEG';sc.render.filepath=str(P/'review.jpg')
    bpy.ops.render.render(write_still=True)
