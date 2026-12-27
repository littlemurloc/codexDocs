import bpy,sys,json
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'GatePass/v7'))
import gatewalk_y3 as plugin
plugin.register()
sc=bpy.context.scene
o=next(o for o in sc.objects if o.get('gw_asset')=='C1_Autumn')
for v in o.data.vertices:
 y=v.co.y+o.location.y
 if y<23:v.co.y+=.61*(23-y)
o.data.update()
bpy.context.view_layer.update()
areas=json.loads((P/'formation.json').read_bytes())['rects']
for obj in sc.objects:
 if obj.type!='MESH' or obj==sc.camera:continue
 inside=0
 for v in obj.data.vertices:
  x,y,z=v.co+obj.location
  if z>.45 and abs(y)<18 and abs(x)<48:
   if any(l<=x<=r and b<=-y<=t for l,b,r,t in (a['bounds'] for a in areas)):inside+=1
 if inside:print('check',obj.name,inside)
 assert not inside or obj.get('gw_asset')=='C1_Drift'
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
name=o.name;loc=o.location.copy();o.location=(0,0,0);o.name='Export_C1_Autumn';bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(P/'assets/C1_Autumn.fbx'),use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='STRIP')
o.name=name;o.location=loc;o.select_set(False)
stat=json.loads((P/'mesh-stats.json').read_bytes());stat['C1_Autumn']['dimensions']=list(o.dimensions)
(P/'mesh-stats.json').write_text(json.dumps(stat,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01.blend'),compress=True)
cp=bpy.context.preferences.addons['cycles'].preferences
cp.compute_device_type='CUDA';cp.get_devices()
for d in cp.devices:d.use=d.type=='CUDA'
sc.cycles.device='GPU'
def render(c,n,w,h,k):
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.cycles.samples=k
 sc.camera=c;sc.render.filepath=str(P/(n+'.png'));bpy.ops.render.render(write_still=True)
guide=next(c for c in bpy.data.collections if c.name.startswith('05'))
main=sc.camera
guide.hide_render=False;guide.hide_viewport=False
render(sc.objects['阵位俯视'],'Formation',1440,810,5)
guide.hide_render=True;guide.hide_viewport=True
render(main,'Chapter01',1920,1080,12)
render(sc.objects['秋野暮照'],'Autumn',1440,810,6)
