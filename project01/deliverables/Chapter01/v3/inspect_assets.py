import bpy,sys,json
from pathlib import Path
P=Path(__file__).resolve().parent
sc=bpy.context.scene
doc=json.loads((P/'manifest.json').read_bytes())
for name in ['AutumnAtlas.png','Reeds.png','Persimmon.png']:
 im=bpy.data.images[name];print(im.name,im.filepath,im.size[:],bool(im.packed_file))
 assert im.packed_file and im.size[0] and Path(bpy.path.abspath(im.filepath)).resolve()==P/'assets'/name
for name in doc['parts']:assert sc.objects[name].type=='MESH'
rs=[r['bounds'] for r in json.loads((P.parent/'formation.json').read_bytes())['rects']]
assert len(rs)==18
for name in doc['parts']:
 o=sc.objects[name]
 count=0
 for v in o.data.vertices:
  x,y,z=o.matrix_world@v.co
  if -18<y<18 and any(l<=x<=r and a<=-y<=b for l,a,r,b in rs):count+=1
 print(name,'in deployment',count)
print('view',sc.camera.name,sc.camera.location[:],sc.camera.data.ortho_scale)
