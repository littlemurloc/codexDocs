import bpy,sys,json,math,random
from pathlib import Path
from gatewalk_y3 import portable,layout
P=Path(__file__).resolve().parent
sc=bpy.context.scene
p=json.loads(sc['gw_profile'])
p.update(name='山林前哨',origin_m=[64,.21,-144],grid_origin=[480,128],terrain_mesh='OP_Land',water=[dict(rect=[8,-10,12,-8],height_m=.06)])
p['models']['OP_Land']=dict(model_id=1,shape='none',resolve_by='catalog')
p['blocked_rects']=[[7,-11,13,-7]]
def height(x,y):
    hill=max(0,min(1,(-x-6)/6))*max(0,min(1,(y-3)/5))
    basin=max(0,min(1,(x-6)/2,(14-x)/2,(-y-6)/2,(y+12)/2))
    return round(1.1*hill-.18*basin,3)
for o in sc.objects:
    if o.type=='MESH' and o.data.name=='G3_Pine':
        if 7<=o.location.x<=13 and -11<=o.location.y<=-7:
            o.location.y=-5.9 if o.location.x<10 else -6.35
        o.location.z=height(*o.location[:2])
sc['gw_profile']=json.dumps(p,ensure_ascii=False)
(P/'outpost-profile.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf8')
o=next(i for i in sc.objects if i.get('gw_skip'))
o.name='Export_OP_Land'
o.data.name='OP_Land'
del o['gw_skip']
o['gw_asset']='OP_Land'
mesh=o.data
old=[f.material_index for f in mesh.polygons]
for v in mesh.vertices:
    v.co.x=round(v.co.x)
    v.co.y=round(v.co.y)
    v.co.z=height(v.co.x,v.co.y)
mesh.materials.clear()
mesh.materials.append(sc.objects['西关门楼'].data.materials[0])
uv=mesh.uv_layers.new(name='UVMap')
for f,k in zip(mesh.polygons,old):
    f.material_index=0
    x,y=f.center[:2]
    c=[19,20,21,22,23][k]
    if 7<x<13 and -11<y<-7:c=25
    for j,idx in enumerate(f.loop_indices):
        a=math.pi*j/2
        uv.data[idx].uv=((c%8+.5+.22*math.cos(a))/8,(c//8+.5+.18*math.sin(a))/4)
mesh.update()
o.hide_select=False
bpy.ops.object.select_all(action='DESELECT')
o.select_set(True)
bpy.context.view_layer.objects.active=o
bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(P/'gatewalk_y3/assets/OP_Land.fbx'),use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='RELATIVE')
o.select_set(False)
o.hide_select=True
sc.cursor.location=(4,-9,0)
sc.render.filepath='//Frontier.png'
bpy.context.preferences.filepaths.save_version=0
sc['gw_result']='离线布局已就绪'
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Frontier.blend'))
bpy.ops.render.render(write_still=True)
