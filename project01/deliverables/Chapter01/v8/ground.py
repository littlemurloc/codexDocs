from pathlib import Path
import bpy, json
from mathutils import Vector
P=Path(__file__).parent
sc=bpy.context.scene
samples={}
for name,x,y in [('Breach',20.2,22.4),('Logs',16.65,22.52),('Timber',24.8,22.05),('East',42.6,21.12),('House',13.5,30.65),('Eaves',26.8,28.5)]:
 h={}
 for o in sc.objects:
  if o.type!='MESH' or o.name not in ['W5_Palisade','残村瓦舍','01 · 黄土地','层田与垒石']:continue
  inv=o.matrix_world.inverted()
  a=[]
  for dx,dy in [(0,0),(.35,0),(-.35,0),(0,.35),(0,-.35)]:
   hit,v,_,_=o.ray_cast(inv@Vector((x+dx,y+dy,40)), inv.to_3x3()@Vector((0,0,-1)))
   if hit:a.append(round((o.matrix_world@v).z+.035,3))
  if a:h[o.name]=a
 print(name,h)
 samples[name]=dict(x=x,y=y,h=h)
(P/'surface.json').write_text(json.dumps(samples,indent=2,ensure_ascii=False),encoding='utf8')
