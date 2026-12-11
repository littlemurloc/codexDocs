"""Import FBX into an empty scene and compare against the source animation."""
from pathlib import Path
import bpy, json, numpy as np, sys
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
rig='--action-rig' in sys.argv
folder=root/'Maya'/'ActionRig' if rig else root/'Maya'
prefix='maya_action' if rig else 'maya'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
bpy.ops.import_scene.fbx(filepath=str(folder/'Waitress_Expressions.fbx'),anim_offset=0,use_image_search=False)
expected=json.loads((root/'checks'/f'{prefix}_weights.json').read_text())
samples=np.load(root/'checks'/f'{prefix}_geometry.npz')
meshes=[o for o in scene.objects if o.type=='MESH']
assert len(meshes)==20
report={'meshes':len(meshes),'targets':0,'max_weight_error':0.,'max_world_error_m':0.,'geometry_samples':len(samples.files)}
for obj in meshes:
    if obj.name not in expected:continue
    keys=obj.data.shape_keys
    actual=[k.name for k in list(keys.key_blocks)[1:]]
    assert actual==expected[obj.name+'_channels'],(obj.name,actual)
    report['targets']+=len(actual)
    for frame,values in enumerate(expected[obj.name],1):
        scene.frame_set(frame)
        diff=max(abs(k.value-v) for k,v in zip(list(keys.key_blocks)[1:],values))
        if diff>report['max_weight_error']:report.update(max_weight_error=diff,worst_weight=[obj.name,frame])
for label in samples.files:
    name,frame=label.rsplit('_',1)
    scene.frame_set(int(frame))
    o=scene.objects[name]
    eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    local=np.empty((len(eo.data.vertices),3),'f4')
    eo.data.vertices.foreach_get('co',local.ravel())
    m=np.array(eo.matrix_world)
    world=local @ m[:3,:3].T+m[:3,3]
    error=float(np.max(np.linalg.norm(world-samples[label],axis=1)))
    if error>report['max_world_error_m']:report.update(max_world_error_m=error,worst_geometry=label)
for f in [1,39,66,69,86,124,162,183]:
    scene.frame_set(f)
    for name in ['Tear_L','Tear_R']:
        o=scene.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords=np.array([v.co[:] for v in o.data.vertices])
        assert np.ptp(coords,axis=0).max()<1e-6,(f,name)
report['texture_sizes']={i.name:list(i.size) for i in bpy.data.images if i.source=='FILE'}
assert any(v==[1024,1024] for v in report['texture_sizes'].values())
assert any(v==[2048,2048] for v in report['texture_sizes'].values())
print(json.dumps(report))
(root/'checks'/f'{prefix}_roundtrip.json').write_text(json.dumps(report,indent=2))
assert report['max_weight_error']<.001 and report['max_world_error_m']<.00005
sys.path.insert(0,str(root.parent/'source'))
from studio import configure,camera,light
scene=configure(480,480,12);scene.render.film_transparent=False
at=(0,.005,.783);scene.camera=camera('Check front',(0,-.65,.783),at,.183)
light('Key',(-.22,-.36,1.06),at,9,(1,.92,.83),.32)
light('Fill',(.25,-.22,.83),at,3.5,(.83,.91,1),.28)
light('Rim',(.12,.24,1.01),at,9,(1,.82,.7),.29)
for frame in [196,406,436]:
    scene.frame_set(frame);scene.render.filepath=str(root/'checks'/f'{prefix}_fbx_{frame}.png')
    bpy.ops.render.render(write_still=True)


