import sys,json,shutil
from pathlib import Path
import bpy
from mathutils import Vector
P=Path(__file__).resolve().parent
D=P/'Y3';D.mkdir(exist_ok=True)
A=D/'assets';A.mkdir(exist_ok=True)
sys.path.insert(0,str(P.parent.parent/'GatePass/v7'))
import gatewalk_y3 as pl
pl.register()
sc=bpy.context.scene
read=lambda f:json.loads(f.read_bytes())
src=read(P/'assets/catalog.json');out={}
for f in (P/'assets').glob('*.png'):shutil.copyfile(f,A/f.name)
data={o.data.name:o for o in sc.objects if o.type=='MESH'}
groups={'C1_Banks':['GrassS','Drift','Drum'],'C1_North':['GrassN','Flanks'],'C1_Far':['Ridge','Terraces'],'C1_Fort':['Beacons','Rebels','Stockade','Cinders'],'C1_Village':['Hamlet']}
for key in ('C1_Loess','C1_Stream','C1_Autumn'):
 out[key]=src[key]
 shutil.copyfile(P/'assets'/src[key]['fbx'],A/src[key]['fbx'])
for key,ids in groups.items():
 bpy.ops.object.select_all(action='DESELECT')
 for name in ids:
  o=data['C1_'+name];o.select_set(True);bpy.context.view_layer.objects.active=o
 if len(ids)>1:bpy.ops.object.join()
 o=bpy.context.view_layer.objects.active
 bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
 h=o.location.z
 for v in o.data.vertices:v.co.z+=h
 o.location.z=0
 o.name='Export_'+key;o.data.name=key;o['gw_asset']=key
 assert len(o.material_slots)==1
 pos=o.location.copy();o.location=(0,0,0)
 bpy.context.view_layer.update()
 print(key,len(o.data.vertices),len(o.data.loops))
 assert len(o.data.loops)<65535
 out[key]=dict(src['C1_Flanks'],mesh=o.name,fbx=key+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(A/(key+'.fbx')),use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='STRIP')
 o.location=pos;o.select_set(False);o.name=key
profile=read(P/'profile.json');profile['models']={k:dict(model_id=1,shape='none',resolve_by='catalog') for k in out}
sc['gw_profile']=json.dumps(profile,ensure_ascii=False)
sc.gw_assets='//assets/'
bpy.context.view_layer.update()
bundle=pl.portable.compile_current(sc)
assert len(bundle['instances'])==8
for f,j in [(D/'layout.json',bundle),(A/'catalog.json',out)]:f.write_text(json.dumps(j,indent=2,ensure_ascii=False),encoding='utf8')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Embers.blend'),compress=True,relative_remap=False)
def bounds(o):
 pts=[o.matrix_world@Vector(p) for p in o.bound_box]
 return [op(p[k] for p in pts) for k in range(3) for op in (min,max)]
byname={o.data.name:o for o in sc.objects if o.type=='MESH'}
total=0
for k,v in out.items():
 o=byname[k]; box=bounds(o)
 bpy.ops.import_scene.fbx(filepath=str(A/v['fbx']),use_image_search=False,use_anim=False)
 t=bpy.context.selected_objects[0];t.location=o.location.copy()
 bpy.context.view_layer.update()
 assert max(abs(l-r) for l,r in zip(box,bounds(t)))<.003
 assert len(t.material_slots)==len(t.data.uv_layers)==1 and t.name==v['mesh']
 total+=len(t.data.polygons)
assert total==113412
print('roundtrip',total)
