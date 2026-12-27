"""Run inside Blender with -- <output.json> [--example <example.blend>]."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Matrix
P=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
scene=bpy.context.scene
ref=json.loads((P.parent/'v3/layout.json').read_bytes())
if '--example' in args:
    target=Path(args[args.index('--example')+1]).resolve()
    if target==Path(bpy.data.filepath).resolve() or target.exists():
        raise ValueError("Example output already exists")
    for name,x,y,yaw,size in [('G3_Pine.002',6,-10,123,1.15),('G3_Pine',-9,-11,18,.93)]:
        o=scene.objects[name]
        o.location=(x,y,0)
        o.rotation_euler.z=math.radians(yaw)
        o.scale=(size,)*3
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
if scene.unit_settings.scale_length!=1:raise ValueError("Use metre units")
names={o['name'] for o in ref['layout']}
if names!={o.name for o in scene.objects if o.type=='MESH'}:
    raise ValueError("Only the existing 15 named instances are supported")
rows=[]
for r in ref['layout']:
    obj=scene.objects[r['name']]
    if obj.data.name!=r['asset']:raise ValueError('Changed mesh reference '+obj.name)
    m=obj.matrix_world
    yaw=math.atan2(m[1][0],m[0][0])
    size=m.to_scale().x
    expected=Matrix.Rotation(yaw,3,'Z') @ Matrix.Scale(size,3)
    if max(abs(expected[i][j]-m[i][j]) for i in range(3) for j in range(3))>1e-5:
        raise ValueError('Only Z rotation and positive uniform scale supported '+obj.name)
    rows.append(dict(name=obj.name,asset=obj.data.name,xyz=[round(v,5) for v in m.translation],
                     yaw=round(math.degrees(yaw),4)%360,scale=round(size,5)))
for name,xyz,scale in [('Spawn',(0,-11,0),(1,1,2)),('Encounter',(0,9,0),(3,2,.5))]:
    m=scene.objects[name].matrix_world
    if math.dist(m.translation,xyz)>.001 or math.dist(m.to_scale(),scale)>.001 or m.to_quaternion().angle>.001:
        raise ValueError('Marker changes are unsupported '+name)
if args[0]=='stdout':
    print('GATEPASS_JSON '+json.dumps(dict(layout=rows),allow_nan=False))
else:
    out=Path(args[0])
    out.write_text(json.dumps(dict(layout=rows),indent=2,allow_nan=False),encoding='utf8')
    print('Layout:',len(rows),out)
