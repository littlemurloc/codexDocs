from load8 import *
import io,pickle,zlib,math
class Reader(pickle.Unpickler):
 def find_class(self,*a):raise ValueError(a)
def disk():
 return Reader(io.BytesIO(zlib.decompress((m/'resourceobjectdata.data').read_bytes()))).load()['resource_object']
prev=read(P.parent/'v7/placed.json')
oldkey=s.prefix+'W7_Fort'
newkey=s.prefix+'W8_Fort'
catalog=read(P/'layout.json')
idx=read(P/'W8_Fort.json')['meta']['id']
dest={k:v for k,v in prev.items() if k!=oldkey}
dest[newkey]=dict(name=newkey,model_id=idx,pos_m=catalog['W8_Fort']['pos_m'],yaw_deg=0,scale=[1,1,1])
assert len(dest)==12 and list(catalog)==['W8_Fort']
main=m/'script/main.lua'
new=(P/'before/main.lua').read_bytes()
assert new==(s.folder/'original-entry/script/main.lua').read_bytes()
effect=103000
fx=33554432
spots=read(P/'surface.json')
fires={}
for key,h,scale in [('Breach',1.03,1.58),('Logs',1.18,1.13),('Timber',.66,.91),('East',2.91,.87),('House',2.948,1.31),('Eaves',6.99,.96)]:
 v=spots[key];n='C8_'+key
 fires[n]=dict(type=fx,name=n,model_id=effect,pos_m=[v['x'],h,-v['y']],scale=[scale]*3,yaw_deg=0)
def scene():
 guard()
 assert main.read_bytes()==new
 live=s.objects()
 q={o['name']:o for o in live.values()}
 assert len(q)==len(live)
 return q
def verify(t):
 live=scene()
 assert live.keys()==t.keys(),(set(live)-set(t),set(t)-set(live))
 for k,v in t.items():
  assert p.equal(live[k],v) and live[k]['type']==v.get('type',16777216),(live[k],v)
 return live
def remove_fx(q):
 rows=[dict(type=fx,unit_id=v['id']) for k,v in q.items() if k in fires and v['type']==fx and int(v['model_id'])==effect]
 if rows:print(s.invoke('entity_delete_block',entities=rows),flush=True)
def validate():
 live=verify({**dest,**fires})
 d=disk()
 assert len(d[16777216])==12 and len(d[fx])==6
 for v in d[fx]:
  w=fires[v['name']]
  assert v['entity_id']==effect and v['editor_component']['placed_visibility'] and math.dist(v['pos'],w['pos_m'])<.002 and math.dist(v['scale'],w['scale'])<.002,v
 assert {v['name'] for v in d[16777216]}==set(dest)
 assert read(root/'editor_table/model'/f'{idx}.json')['anims']=={'idle1':f'{idx}/idle1.anim'}
 assert effect in read(m/'cloudresdependence.json')['editor_effect']['items']
 write('placed.json',live);write('fires.json',d[fx])
 print('Saved',len(dest),'models +',len(d[fx]),'native effects',flush=True)
def install():
 assert read(P/'tracks.json')['W8_Fort']['animated_translations']==44
 load('W8_Fort')
 live=scene()
 assert set(prev)<=set(live)<=set(prev)|set(fires)
 for k,v in prev.items():assert p.equal(v,live[k])
 for k in set(live)-set(prev):assert live[k]['type']==fx and int(live[k]['model_id'])==effect
 missing=[dict(type=fx,entity_id=effect,effect_id=effect,model_id=effect,pos=v['pos_m'],rotation=[0,0,0],scale=v['scale'],stick_to_ground=False,name=k) for k,v in fires.items() if k not in live]
 if missing:
  r=s.invoke('entity_create_block',entities=missing)
  print(r,flush=True);assert r['applied']==len(missing)
 q=scene()
 assert q.keys()==(prev|fires).keys()
 fixes=[]
 for k,v in fires.items():
  assert int(q[k]['model_id'])==effect and q[k]['type']==fx
  if not p.equal(q[k],v):fixes.append(dict(id=q[k]['id'],pos_m=v['pos_m'],absolute_height=v['pos_m'][1],stick_to_ground=False,scale=v['scale']))
 if fixes:print(s.invoke('update_decorations',items=fixes),flush=True)
 verify(prev|fires)
 s.place(prev|dest)
 verify(prev|dest|fires)
 s.check();s.place(dest)
 verify(dest|fires)
 s.save()
 for _ in range(60):
  try:
   if len(disk().get(fx,[]))==6 and effect in read(m/'cloudresdependence.json')['editor_effect']['items']:break
  except (ValueError,OSError,zlib.error,EOFError):pass
  time.sleep(.5)
 validate()
def restore():
 live=scene()
 assert set(live)<=set(prev)|set(dest)|set(fires) and set(prev)-{oldkey}<=set(live)
 for k,v in live.items():
  if k not in fires:assert p.equal((prev|dest)[k],v)
 remove_fx(live)
 s.check();s.place(prev);verify(prev);s.save()
 assert not disk().get(fx)
if __name__=='__main__':
 if sys.argv[1]=='install':install()
 elif sys.argv[1]=='restore':restore()
 else:validate()
