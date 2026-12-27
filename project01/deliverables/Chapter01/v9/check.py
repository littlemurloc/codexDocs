from pathlib import Path
import bpy,numpy as np,json
P=Path(__file__).resolve().parent
data=json.loads((P/'layout.json').read_bytes());rects=json.loads((P.parent/'v2/formation.json').read_bytes())['rects']
import sys
results=json.loads((P/'check.json').read_bytes()) if (P/'check.json').exists() else {}
for name,row in data.items():
 if '--' in sys.argv and name not in sys.argv:continue
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;sc.render.fps=24
 bpy.ops.import_scene.fbx(filepath=str(P/'assets'/(name+'.fbx')),anim_offset=0,use_image_search=False)
 o,=[v for v in sc.objects if v.type=='MESH']
 assert len(o.data.polygons)==row['triangles'] and len(o.data.uv_layers)==len(o.material_slots)==1
 assert any(n.type=='TEX_IMAGE' and n.image and n.image.size[0] for n in o.active_material.node_tree.nodes)
 def coords(i):
  sc.frame_set(i);ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());xyz=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',xyz.ravel())
  world=np.asarray(ob.matrix_world);return xyz@world[:3,:3].T+world[:3,3]
 start=coords(1);err=0;motion=0;hits=set()
 if row['bones']:
  arm,=[v for v in sc.objects if v.type=='ARMATURE']
  assert len(arm.data.bones)==row['bones'] and o.find_armature()==arm
  assert all(0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.0002 for v in o.data.vertices)
  print(arm.animation_data.action.name,arm.animation_data.action.frame_range,sc.render.fps)
  assert np.allclose(arm.animation_data.action.frame_range,(1,193),atol=.02)
  err=np.max(np.abs(start-coords(193)))
  assert err<.001
 for frame in (range(1,193,6) if row['bones'] else [1]):
  xyz=coords(frame);motion=max(motion,np.linalg.norm(xyz-start,axis=1).max())
  x,y,z=xyz.T;X,H,Z=row['pos_m'];x=x+X;y=Z-y
  for r in rects:
   l,b,h,t=r['bounds']
   if np.any((x>=l)&(x<=h)&(y>=b)&(y<=t)&(z>.45)):hits.add(r['id'])
 assert not hits,(name,hits)
 if row['bones']:assert motion>.05,(name,motion)
 results[name]=dict(seam_m=float(err),motion_m=float(motion),inside=list(hits),mesh=o.name)
 print(name,results[name],flush=True)
 (P/'check.json').write_text(json.dumps(results,indent=2))
(P/'check.json').write_text(json.dumps(results,indent=2))
