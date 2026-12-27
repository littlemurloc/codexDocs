assetgroups={
 'Persimmon':['V3_Persimmon','V3_Companion','V3_RootRocks'],
 'MossCreek':['V3_MossStones','V3_Shore','V3_Reeds','V3_Rill'],
 'Watchtower':['V3_Watchtower','V3_Outpost','V3_SunBanners']}
targets={'Persimmon':(-46.4,23.4,0),'MossCreek':(27,stream(27)+3.58,0),'Watchtower':(34,25,0)}
# Objects stay at world coordinates in the scene, and each exported part uses a local origin.
manifest={'version':3,'parts':{},'groups':assetgroups,'origin':'Blender world metres','scene':'Chapter01-V3.blend'}
bpy.ops.object.select_all(action='DESELECT')
dep=bpy.context.evaluated_depsgraph_get()
stage=A/'FBX';stage.mkdir(exist_ok=True)
for im in [atlas,reeds,leaves]:im.filepath=str(A/im.name)
for o in created:
 bpy.context.view_layer.update()
 me=o.evaluated_get(dep).data
 count=sum(len(f.vertices)-2 for f in me.polygons)
 assert len(me.uv_layers)==1 and len(me.materials)>0
 bbox=[o.matrix_world@V(p) for p in o.bound_box]
 bounds=[min(p[k] for p in bbox) for k in range(3)]+[max(p[k] for p in bbox) for k in range(3)]
 loc=o.location.copy()
 inputmaps={m.name:[Path(n.image.filepath).name for n in m.node_tree.nodes if n.type=='TEX_IMAGE'] for m in o.data.materials}
 manifest['parts'][o.name]=dict(triangles=count,materials=inputmaps,position=list(loc),bounds=bounds)
 o.select_set(True);bpy.context.view_layer.objects.active=o
 o.location=(0,0,0);bpy.context.view_layer.update()
 assert bpy.ops.export_scene.fbx(filepath=str(stage/(o.name+'.fbx')),object_types={'MESH'},use_selection=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='RELATIVE',use_mesh_modifiers=True,mesh_smooth_type='FACE')=={'FINISHED'}
 o.location=loc;o.select_set(False)
bpy.context.view_layer.update()
manifest['samples_tris']=sum(i['triangles'] for i in manifest['parts'].values())
manifest['total_tris']=manifest['samples_tris']+sum(len(f.vertices)-2 for o in sc.objects if o.type=='MESH' and o.name not in manifest['parts'] for f in o.data.polygons)
print('Model totals',manifest['samples_tris'],manifest['total_tris'],flush=True)
(P/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf8')
for im in [atlas,reeds,leaves]:im.filepath='//assets/'+im.name
sc.camera=main;sc.cycles.samples=14
sc.render.filepath='//V3_field.png'
sc.render.resolution_x=1920;sc.render.resolution_y=1080
for k in ['gw_profile','gw_preview','gw_project','gw_slot','gw_assets','gw_result','gw_config','gw_level','gw_asset','gw_origin']:
 if k in sc:del sc[k]
sc['note']='Chapter 01 / V3 art study. No Y3 sync. Cameras in collection 08.'
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.shading.type='MATERIAL'
   area.spaces.active.overlay.show_overlays=False
for o in sc.objects:
 if o.type=='MESH':o['gw_skip']=True
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01-V3.blend'),compress=True,relative_remap=False)
if 'export' not in sys.argv:
 for k,c in views.items():render(c,'V3_'+k,1120,840,10)
 render(main,'V3_field',1920,1080,10)
