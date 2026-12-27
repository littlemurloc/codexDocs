from load9 import *
import io,pickle,zlib,math
class Reader(pickle.Unpickler):
 def find_class(self,*a):raise ValueError(a)
def disk():
 return Reader(io.BytesIO(zlib.decompress((m/'resourceobjectdata.data').read_bytes()))).load()['resource_object']
prev=read(P.parent/'v8/placed.json')
fx=33554432
catalog=read(P/'layout.json')
assert set(catalog)==set(read(P/'check.json'))=={'W9_Loess','W9_Fort','W9_Vanguard','W9_Hamlet','W9_Palisade'}
drop={k for k,v in prev.items() if int(v['model_id']) in [134268957,134271633] or k in {s.prefix+i for i in ['W5_Palisade','W7_Vanguard','W8_Fort']}}
assert len(drop)==5
dest={k:v for k,v in prev.items() if k not in drop}
for key,row in catalog.items():
 idx=read(P/(key+'.json'))['meta']['id']
 n=s.prefix+key
 dest[n]=dict(name=n,model_id=idx,pos_m=row['pos_m'],yaw_deg=0,scale=[1,1,1])
assert len(dest)==18
sites=[
 ('Smoke_Breach',100622,20.3,2.12,-22.62,1.04),
 ('Smoke_Eaves',100622,26.75,7.84,-28.68,.78),
 ('Smoke_House',100622,13.64,3.76,-30.78,.63),
 ('Dust_West',105129,-42.2,.16,-19.95,.61),
 ('Dust_East',105129,39.5,.16,19.65,.52)]
added={}
for suffix,k,x,h,z,r in sites:
 n='C9_'+suffix
 added[n]=dict(name=n,type=fx,model_id=k,pos_m=[x,h,z],scale=[r]*3,yaw_deg=0)
dest.update(added)
main=m/'script/main.lua'
module=m/'script/dusk9.lua'
backup=(P.parent/'v8/before/main.lua').read_bytes()
content=(P/'dusk9.lua').read_bytes()
inject=b"local dusk_ok, dusk_err = pcall(require, 'dusk9')\nif not dusk_ok then print('[Dusk9] ' .. tostring(dusk_err)) end\n"
new=backup.replace(b'---resource block start---',inject+b'---resource block start---')
assert new!=backup
def models_only(layout):
 rows={k:v for k,v in layout.items() if v.get('type',16777216)==16777216}
 assert all(k.startswith(s.prefix) for k in rows)
 s.check()
 s.place(rows)
def scene():
 guard()
 live=s.objects()
 q={v['name']:v for v in live.values()}
 assert len(q)==len(live)
 return q
def verify(t):
 live=scene()
 assert live.keys()==t.keys(),(set(live)-set(t),set(t)-set(live))
 for k,v in t.items():
  assert p.equal(live[k],v) and live[k]['type']==v.get('type',16777216),(live[k],v)
 return live
def saved(t):
 d=disk()
 assert len(d[16777216])==12 and len(d[fx])==len(t)-12
 assert {v['name'] for rows in d.values() for v in rows}==set(t)
 for rows in d.values():
  for v in rows:
   w=t[v['name']]
   assert v['entity_id']==int(w['model_id']) and v['editor_component']['placed_visibility']
   assert math.dist(v['pos'],w['pos_m'])<.002 and math.dist(v['scale'],w['scale'])<.002,v
 assert {v['entity_id'] for v in d[fx]}<=set(read(m/'cloudresdependence.json')['editor_effect']['items'])
 return d
def commit(t):
 s.save()
 for _ in range(50):
  try:
   saved(t)
   break
  except (AssertionError,KeyError,ValueError,zlib.error,EOFError,OSError):time.sleep(.5)
 return saved(t)
def test_lua():
 sys.path.insert(0,str(P.parents[2]/'tmp/lua_runtime'))
 from lupa.lua54 import LuaRuntime
 l=LuaRuntime()
 l.compile(new);l.compile(content)
 l.execute("""Fix32=function(x) return x end
 GameAPI={get_client_role=function() return 1 end,
 set_day_and_night_time=function(t) started=t end,
 set_post_effect=function(role,mode,...) selected=mode end}
 function new_global_trigger(id,name,event,active)
 assert(id==52789 and event=='ET_GAME_INIT' and active)
 return {} end""")
 l.execute(content).on_event()
 assert l.globals().started==16.75 and l.globals().selected==0
def install(resume=False):
 original=read(P/'original.json') if resume else verify(prev)
 if resume:verify(prev|{k:v for k,v in dest.items() if k not in added})
 else:saved(prev)
 assert main.read_bytes()==backup and (not module.exists() or module.read_bytes()==content)
 assert set(read(P/'tracks.json'))=={'W9_Fort','W9_Vanguard'}
 test_lua()
 for key in catalog:load(key)
 b=P/'before';b.mkdir(exist_ok=True)
 for n in ['resourceobjectdata.data','editor/existingmodelinfo.json','cloudresdependence.json','logicres.json','userresource.json',s.gmp.name,'script/main.lua','envtime.json','engineeffectdata.json']:
  if not (b/Path(n).name).exists():shutil.copyfile(m/n,b/Path(n).name)
 if not resume:write('original.json',original)
 for uid in sorted(set(v['model_id'] for v in added.values())):
  assert s.call('get_official_editor_effect',ID=uid)['名称']==read(P/'ambient.json')[str(uid)]['名称']
 try:
  if not module.exists():p.engine.commit(module,content)
  before=prev|{k:v for k,v in dest.items() if k not in added}
  models_only(before)
  verify(before)
  entries=[dict(type=fx,entity_id=v['model_id'],effect_id=v['model_id'],model_id=v['model_id'],pos=v['pos_m'],rotation=[0,0,0],scale=v['scale'],stick_to_ground=False,name=k) for k,v in added.items()]
  r=s.invoke('entity_create_block',entities=entries)
  print(r,flush=True);assert r['applied']==len(entries)
  q=scene();fix=[]
  for k,v in added.items():
   assert q[k]['type']==fx and int(q[k]['model_id'])==v['model_id']
   fix.append(dict(id=q[k]['id'],pos_m=v['pos_m'],absolute_height=v['pos_m'][1],stick_to_ground=False,scale=v['scale']))
  print(s.invoke('update_decorations',items=fix),flush=True)
  verify(prev|dest)
  models_only(dest)
  verify(dest)
  assert main.read_bytes()==backup
  p.engine.commit(main,new)
  commit(dest)
  write('placed.json',verify(dest))
  print('Saved',len(dest),flush=True)
 except Exception:
  restore()
  raise
def restore():
 q=scene()
 assert set(q)<=set(prev)|set(dest) and set(prev)-drop<=set(q)
 assert main.read_bytes() in [new,backup]
 rows=[]
 for k,v in q.items():
  if k in added:
   assert v['type']==fx and int(v['model_id'])==added[k]['model_id']
   rows.append(dict(type=fx,unit_id=v['id']))
  else:assert p.equal((prev|dest)[k],v)
 if rows:print(s.invoke('entity_delete_block',entities=rows),flush=True)
 models_only(prev);verify(prev)
 if main.read_bytes()==new:p.engine.commit(main,backup)
 commit(prev);print('V8 restored')
if __name__=='__main__':
 if sys.argv[1]=='install':install()
 elif sys.argv[1]=='restore':restore()
 elif sys.argv[1]=='check':verify(prev);saved(prev);test_lua();print('ready')
 else:verify(dest);saved(dest);print('verified')
