from install import *
from lab import bundle
prev={o['name']:o for o in read(P/'before.json')}
keep={o['model_id'] for o in bundle['instances'] if o['asset'] in ['C1_Loess','C1_Far','C1_Village']}
dest={k:v for k,v in prev.items() if int(v['model_id']) in keep}
assert len(dest)==3
catalog=read(P/'layout.json')
assert len(catalog)==12 and set(read(P/'check.json'))==set(catalog)
for key,row in catalog.items():
 label='W5_Rush' if key=='W5_Reeds' else key
 idx=read(P/(label+'-engine.json'))['meta']['id']
 if row['bones']:
  assert (root/'custom/Char'/str(idx)/'idle1.anim').stat().st_size>1000
 name=s.prefix+key
 dest[name]=dict(name=name,model_id=idx,pos_m=row['pos_m'],yaw_deg=0,scale=[1,1,1])
assert len(dest)==len(set(int(o['model_id']) for o in dest.values()))==15
def verify(t):
 guard()
 actual={o['name']:o for o in s.objects().values()}
 assert actual.keys()==t.keys(),actual.keys()
 for k,v in t.items():assert p.equal(actual[k],v),(actual[k],v)
 return actual
main=m/'script/main.lua'; wind=m/'script/wind5.lua'
backup=(s.folder/'original-entry/script/main.lua').read_bytes()
content=(P/'wind5.lua').read_bytes()
inject=b"local wind_ok,wind_err=pcall(require,'wind5')\nif not wind_ok then GameAPI.print_to_dialog(3,'[Wind5] '..tostring(wind_err)) end\n"
new=backup.replace(b'---resource block start---',inject+b'---resource block start---')
assert new!=backup
def update(go):
 before,after=(prev,dest) if go else (dest,prev)
 verify(before)
 if go:
  assert main.read_bytes()==backup and (not wind.exists() or wind.read_bytes()==content)
 else:assert main.read_bytes()==new and wind.read_bytes()==content
 try:
  # Confirm all new instances before retiring the previous static groups.
  s.place({**before,**after})
  verify({**before,**after})
  s.check();s.place(after)
  live=verify(after);s.save()
  verify(after)
  if go:
   p.engine.commit(wind,content);p.engine.commit(main,new)
   write('placed.json',live)
  else:p.engine.commit(main,backup)
 except Exception:
  s.check()
  live=s.objects()
  if all(o['name'] in before or o['name'] in after for o in live.values()):
   s.place(before);s.save();verify(before)
  raise
 print('Saved',len(live),'placements',flush=True)
if __name__=='__main__':
 if sys.argv[1]=='install':update(True)
 elif sys.argv[1]=='restore':update(False)
 else:
  v=verify(dest)
  print(len(v),main.read_bytes()==new,wind.read_bytes()==content)
  for k in catalog:
   assert (s.prefix+k).encode() in __import__('zlib').decompress((m/'resourceobjectdata.data').read_bytes())
  print('verified on disk')
