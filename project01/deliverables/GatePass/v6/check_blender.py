"""Exercise both modes without a game process or network access."""
import bpy,json,sys,zipfile,shutil,math
from pathlib import Path
from gatewalk_y3 import portable,layout,engine
sc=bpy.context.scene
P=Path(__file__).resolve().parent
def deny(*a,**kw):raise RuntimeError('No editor requests permitted')
engine.call=deny
assert bpy.ops.gatewalk.export(write=False)=={'FINISHED'}
bundle=portable.compile_current(sc)
print(sc['gw_result'])
name=Path(bpy.data.filepath).stem
sc.gw_output=str(P/'exports'/name)
assert bpy.ops.gatewalk.export(write=True)=={'FINISHED'}
out=Path(sc.gw_output)
zip_path=max(out.glob('Y3-*.zip'),key=lambda f:f.stat().st_mtime_ns)
dest=out/(name+'.zip')
zip_path.replace(dest)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None and len(z.namelist())==6
    data=json.loads(z.read('layout.json'))
    assert len(data['instances'])==len(bundle['instances'])
    assert len(json.loads(z.read('ground.json'))['cells'])==len(data['ground_cells'])
    assert len(json.loads(z.read('placements.json'))['items'])==len(data['instances'])
    for f in ['preview.html','layout.json','profile.json']:z.extract(f,out)
if name=='Outpost':
    assert len(data['instances'])==29 and len(data['ground_cells'])==377
    assert not any('参考地面' in r['name'] for r in data['instances'])
    assert any(r['yaw_deg']==19 and r['cells']>60 for r in data['instances'])
    assert any(24<=i-96<=31 and j==124 for i,j in data['path'])
    for asset,x,y in [('G3_Pine',6,-7),('G3_Wall',-9,-10)]:
        sc.gw_asset=asset
        sc.cursor.location=(x,y,0)
        assert bpy.ops.gatewalk.place(action='ADD')=={'FINISHED'}
        bpy.context.view_layer.update()
        more=portable.compile_current(sc)
        assert len(more['instances'])==30
        assert bpy.ops.gatewalk.place(action='REMOVE')=={'FINISHED'}
    assert portable.compile_current(sc)==bundle
    sc.gw_config=str(out/'profile.json')
    assert portable.compile_current(sc)==bundle
elif name=='GateWalk':
    old=json.loads((P.parent/'v5/initial.json').read_bytes())
    expected={(x,z) for x,z,f in old['grid'] if f&32}
    assert set(bundle['ground_cells'])==expected and len(expected)==888
    for r in bundle['instances']:
        found=next(o for o in old['objects'] if o['name']==r['name'])
        assert math.dist(r['pos_m'],found['pos_m'])<.001 and int(found['model_id'])==r['model_id']
    assert bundle['path_m']==20
elif name=='Example':
    assert len(data['instances'])==16 and len(data['ground_cells'])==892 and data['markers']['spawn']==[105,-133]
print('PASS',name)
