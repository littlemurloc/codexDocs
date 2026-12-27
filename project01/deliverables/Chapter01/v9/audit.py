from place import *
import math,zlib
d=saved(dest)
live=verify(dest)
test_lua()
assert module.read_bytes()==content
b=zlib.decompress((m/'resourceobjectdata.data').read_bytes())
assert all(k.encode() in b for k in dest)
assert all(k.encode() not in b for k in prev if k not in dest)
assert main.read_bytes()==new
for name,row in catalog.items():
 idx=dest[s.prefix+name]['model_id']
 table=read(root/'editor_table/model'/(str(idx)+'.json'))
 if not row['bones']:continue
 assert table['anims']=={'idle1':str(idx)+'/idle1.anim'},(name,table['anims'])
 assert table['skeleton'].replace(chr(92),'/')==str(idx)+'/base.skeleton'
 folder=root/'custom/Char'/str(idx)
 if row['bones']:
  anim=(folder/'idle1.anim').read_bytes()
  assert int.from_bytes(anim[16:20],'little')==row['bones']+1 and name.encode()+b'_Rig' in anim
  assert int.from_bytes(anim[20:24],'little')==8033
  assert (folder/'base.skeleton').stat().st_size>100
routes=[]
for i in range(3):
 def center(r):
  x,y,z,w=r['bounds'];return ((x+z)/2,(y+w)/2)
 x,y=center(form['rects'][i]);X,Y=center(form['rects'][i+9])
 cells=[]
 for a in range(math.floor(x*2)+224,math.floor(X*2)+225):
  t=((a-224+.5)/2-x)/(X-x)
  row=math.floor((y+t*(Y-y))*2)+224
  for c in range(row-2,row+3):cells.append(dict(x=a,z=c))
 group=[]
 for batch in p.chunks(cells):group+=s.invoke('terrain_get_grid_flags',cells=batch)['cells']
 assert len(group)==len(cells)
 routes.append(dict(count=len(group),blocked=sum(1 for q in group if q['obstacle_mask'])))
print('grid',routes)
assert routes==read(P.parent/'v8/verified.json')['grid']
result=dict(native_effects=len(d[fx]),models=len(d[16777216]),items=len(live),new_models=len(catalog),animated=sum(1 for r in catalog.values() if r['bones']),formation=len(areas()),terrain=len(terrain()),grid=routes,level=form['uuid'],project=root.name)
assert len(d[fx])==11 and len([v for v in d[fx] if v['entity_id']==103000])==6
assert all(live[k]['id']==v['id'] for k,v in prev.items() if v['type']==fx)
result['native_ids']=sorted({o['entity_id'] for o in d[fx]})
result['triangles_replaced']=sum(x['triangles'] for x in catalog.values())
write('verified.json',result)
write('effects.json',d[fx])
print(result)
