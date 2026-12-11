"""Build one Maya-friendly take with morph deformers, in an isolated Blender process."""
from pathlib import Path
import json, sys
import numpy as np
import bpy
from mathutils import Matrix

root = Path(__file__).resolve().parents[1]
action_rig = '--action-rig' in sys.argv
out = root / 'Maya' / 'ActionRig' if action_rig else root / 'Maya'
textures = out / 'textures'
textures.mkdir(parents=True,exist_ok=True)
s = bpy.context.scene
s.frame_set(1)
meshes = [o for o in s.objects if o.type=='MESH' and (not o.hide_render or o.name.startswith(('Cheek tear','Spiral_')))]
shape_names = {'Mouth and cheek | grin':'Grin_MouthCheek','Lid sweep | grin':'Grin_Eyelids',
               'Mouth and cheek | cry':'Sob_MouthCheek','Lid sweep | cry':'Sob_Eyelids',
               'Single corner':'SingleCorner','01 | Grin':'Grin','02 | Sob':'Sob'}
names = {'Cheek tear -1':'Tear_R','Cheek tear 1':'Tear_L','Upper dental arch':'Teeth_Upper',
         'Lower dental arch':'Teeth_Lower','eyelibrowRight':'Brow_R','eyelibrowLeft':'Brow_L',
         'eyelishRight':'Lashes_R','eyelishLeft':'Lashes_L','eyeLeft':'Eye_L','eyeRigh':'Eye_R','body2':'Body'}
def world_points(obj,mesh):
    xyz=np.empty((len(mesh.vertices),3),dtype='f4')
    mesh.vertices.foreach_get('co',xyz.ravel())
    mat=np.array(obj.matrix_world,dtype='f4')
    return np.ascontiguousarray(xyz@mat[:3,:3].T + mat[:3,3])
def evaluated(obj):
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())

weights={}
samples={}
capture={1,10,15,39,40,43,47,58,65,66,69}
clips=json.loads((root/'source/nine_clips.json').read_text(encoding='utf8'))
capture.update(c['peak'] for c in clips)
end=s.frame_end
for frame in range(1,end+1):
    s.frame_set(frame)
    for obj in meshes:
        keys=obj.data.shape_keys
        if keys:
            values=[k.value if not obj.hide_render else 0. for k in list(keys.key_blocks)[1:]]
            if obj.name.startswith('Spiral_'):values.append(float(not obj.hide_render))
            weights.setdefault(obj.name,[]).append(values)
        if frame in capture and not obj.hide_render:
            samples[f'{names.get(obj.name,obj.name)}_{frame}']=world_points(obj,evaluated(obj).data)

s.frame_set(1)
for obj in meshes:
    obj.animation_data_clear()
    obj.hide_viewport=False
    obj.hide_render=False
    obj.hide_set(False)
    if obj.data.shape_keys:
        obj.data.shape_keys.animation_data_clear()
        for k in list(obj.data.shape_keys.key_blocks)[1:]: k.value=0
bpy.context.view_layer.update()
if action_rig:
    sys.path.insert(0,str(root/'source'))
    from facial_control_regions import partition_body
exports=[]
expected={}
for obj in meshes:
    oldname=obj.name
    name=names.get(oldname,oldname)
    obj.name='Source_'+oldname
    neutral=bpy.data.meshes.new_from_object(evaluated(obj),preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    neutral.name=name+'Mesh'
    mat=obj.matrix_world.copy()
    neutral.transform(mat)
    dest=bpy.data.objects.new(name,neutral)
    s.collection.objects.link(dest)
    exports.append(dest)
    if not obj.data.shape_keys:continue
    # Invisible tears collapse to a point inside the skull. Ordinary blend-shape
    # channels then reproduce their original visible meshes, including the first drop.
    spiral=oldname.startswith('Spiral_')
    original_base=world_points(obj,evaluated(obj).data)
    if oldname.startswith('Cheek tear') or spiral:
        for v in neutral.vertices:v.co=(0,.008,.775)
    base=dest.shape_key_add(name='Basis',from_mix=False)
    channels=[]; source_indices=[]
    for index,oldkey in enumerate(list(obj.data.shape_keys.key_blocks)[1:]):
        oldkey.value=1
        bpy.context.view_layer.update()
        xyz=world_points(obj,evaluated(obj).data)
        alias=shape_names.get(oldkey.name,oldkey.name.replace('Tear | ','Drop_'))
        if spiral:xyz=xyz-original_base+np.array([0,.008,.775],dtype='f4')
        targets = partition_body(alias,original_base,xyz) if action_rig and name=='Body' else [(alias,xyz)]
        for target_name, coords in targets:
            k=dest.shape_key_add(name=target_name,from_mix=False)
            k.data.foreach_set('co',np.ascontiguousarray(coords,dtype='f4').ravel())
            channels.append(k)
            source_indices.append(index)
        oldkey.value=0
    if spiral:
        k=dest.shape_key_add(name='Display',from_mix=False)
        k.data.foreach_set('co',original_base.ravel());channels.append(k);source_indices.append(index+1)
    for frame in range(1,end+1):
        values=np.array(weights[oldname][frame-1])[source_indices]
        for k,v in zip(channels,values):
            k.value=v;k.keyframe_insert(data_path='value',frame=frame)
        expected.setdefault(name,[]).append(values.tolist())
    expected[name+'_channels']=[k.name for k in channels]
    for fc in neutral.shape_keys.animation_data.action.fcurves:
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'

# Remove unassigned image links left by the source material. Preserve its base tint.
for m in bpy.data.materials:
    if m.use_nodes:
        for node in list(m.node_tree.nodes):
            if node.type=='TEX_IMAGE' and not node.image:m.node_tree.nodes.remove(node)
for im in bpy.data.images:
    if not im.packed_file:continue
    dest=textures/(Path(bpy.path.abspath(im.filepath)).name if im.filepath else im.name+'.png')
    dest.write_bytes(im.packed_file.data)
    im.filepath=str(dest)
s.frame_start=1;s.frame_end=end;s.render.fps=24;s.frame_set(1)
# Establish frame-accurate references for the three standalone diagnostic peaks.
for f,n in [(86,'Body'),(124,'Body'),(124,'Teeth_Lower'),(162,'Body')]:
    s.frame_set(f)
    ob=s.objects[n]
    samples[f'{n}_{f}']=world_points(ob,evaluated(ob).data)
s.frame_set(1)
group=bpy.data.objects.new('Waitress',None)
s.collection.objects.link(group)
bpy.ops.object.select_all(action='DESELECT')
for dest in exports:
    dest.parent=group;dest.select_set(True)
group.select_set(True)
bpy.context.view_layer.objects.active=group
s.name='Waitress_Expressions'
bpy.ops.export_scene.fbx(filepath=str(out/'Waitress_Expressions.fbx'),use_selection=True,
    object_types={'EMPTY','MESH'},use_mesh_modifiers=False,add_leaf_bones=False,
    path_mode='COPY',embed_textures=True,axis_forward='-Z',axis_up='Y',
    bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_step=1,
    bake_anim_simplify_factor=.1,bake_anim_use_all_bones=False)
prefix='maya_action' if action_rig else 'maya'
np.savez_compressed(root/'checks'/f'{prefix}_geometry.npz',**samples)
(root/'checks'/f'{prefix}_weights.json').write_text(json.dumps(expected),encoding='utf8')
print('Exported',len(exports),'mesh objects and',sum(len(v) for k,v in expected.items() if k.endswith('_channels')),'channels')




