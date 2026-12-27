import uuid
def write(p,data):
 p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def guide_mat(name,c):
 m=bpy.data.materials.new(name);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*c,1)
 bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=.9
 return m
cyan=guide_mat('我方 · 参考线',(.045,.75,.83));gold=guide_mat('敌方 · 参考线',(1,.33,.055))
for area in form['rects']:
 x,z,X,Z=area['bounds']; assert -48<x<X<48 and -18<z<Z<18
 line=bpy.data.curves.new('阵位 '+str(area['id']),'CURVE');line.dimensions='3D';line.bevel_depth=.085;line.bevel_resolution=1
 sp=line.splines.new('POLY');sp.points.add(3);sp.use_cyclic_u=True
 for a,(i,j) in zip(sp.points,[(x,-z),(X,-z),(X,-Z),(x,-Z)]):
  a.co=(i,j,.11,1);assert H(i,j)==0
 line.materials.append(cyan if x<0 else gold)
 g=obj(area['name']+' · '+str(area['id']),line,guides);g['gw_skip']=True
guides.hide_render=True;guides.hide_viewport=True
profile=dict(version=1,name='第一章 · 黄巾余烬',origin_m=[0,.035,0],grid_origin=[224,224],cell_m=.5,bounds=[-72,-72,72,72],blocked_rects=[],models={key:dict(model_id=1,shape='none',resolve_by='catalog') for key in catalog})
sc['gw_profile']=json.dumps(profile,ensure_ascii=False)
sys.path.insert(0,str(P.parent.parent/'GatePass/v7'))
import gatewalk_y3 as plugin
plugin.register()
sc.gw_assets='//assets/'
sc.gw_level='EntryMap';sc.gw_origin=(0,.035,0);sc.gw_slot='chapter01';sc.gw_project='';sc.gw_asset='C1_Drum'
sc['gw_level']='EntryMap'
sc['gw_slot']='chapter01'
sc['gw_project']=''
sc['gw_result']='第一章 · 仅离线 | 请选择独立测试副本'
sc['source_map_uuid']=form['uuid']
sc['note']='静态美术层 · 仅用于核对，不替换原战斗阵位或原关卡逻辑'
write(P/'profile.json',profile);write(A/'catalog.json',catalog)
sys.path.insert(0,str(P.parent.parent/'GatePass/v7/gatewalk_y3'))
import layout
bundle=layout.compile_scene(profile,dict(layout=[dict(name=o.name,asset=o.data.name,xyz=list(o.location),scale=1,yaw=0) for o in meshes]))
bundle['terrain']=[]
write(P/'layout.json',bundle)
assert not bundle['ground_cells'] and not bundle['markers']
info={}
for o in meshes:
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 name=o.name;loc=o.location.copy();o.location=(0,0,0);key=o.data.name
 o.name='Export_'+key
 bpy.context.view_layer.update()
 assert bpy.ops.export_scene.fbx(filepath=str(A/catalog[key]['fbx']),use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='STRIP')=={'FINISHED'}
 o.name=name;o.location=loc;o.select_set(False)
 info[key]=dict(tris=sum(len(f.vertices)-2 for f in o.data.polygons),pos=list(loc),dimensions=list(o.dimensions))
write(P/'mesh-stats.json',info)
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':
   v=a.spaces.active;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=7;v.overlay.show_overlays=False
   v.shading.type='SOLID';v.shading.color_type='TEXTURE';v.shading.show_cavity=True;v.shading.cavity_type='WORLD'
for img in bpy.data.images:
 if img.packed_file:img.filepath='//assets/'+Path(img.filepath).name
sc.cycles.samples=10;sc.render.resolution_x=1920;sc.render.resolution_y=1080
sc.render.filepath='//Chapter01.png'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01.blend'),compress=True)
def render(c,n):
 sc.camera=c;sc.render.filepath=str(P/(n+'.png'));bpy.ops.render.render(write_still=True)
render(sc.camera,'Chapter01')
sc.render.resolution_x=1440;sc.render.resolution_y=810;sc.cycles.samples=5
render(mood,'Autumn')
guides.hide_render=False;guides.hide_viewport=False
render(plan,'Formation')
