from load7 import *
prev=read(P.parent/'v6/placed.json')
drop={k for k in prev if k.startswith(s.prefix+'W6_') or k in [s.prefix+'W5_'+n for n in ('Standards','Vanguard','Foothill')]}
dest={name:o for name,o in prev.items() if name not in drop}
assert len(dest)==6
catalog=read(P/'layout.json')
assert set(catalog)==set(read(P/'check.json')) and len(catalog)==6
for key,row in catalog.items():
 idx=read(P/(key+'.json'))['meta']['id']
 assert (root/'custom/Char'/str(idx)/'idle1.anim').stat().st_size>1000
 name=s.prefix+key
 dest[name]=dict(name=name,model_id=idx,pos_m=row['pos_m'],yaw_deg=0,scale=[1,1,1])
assert len(set(int(o['model_id']) for o in dest.values()))==12
def verify(t):
 guard()
 actual={o['name']:o for o in s.objects().values()}
 assert actual.keys()==t.keys(),actual.keys()
 for k,v in t.items():assert p.equal(actual[k],v),(actual[k],v)
 return actual
main=m/'script/main.lua'
new=(s.folder/'original-entry/script/main.lua').read_bytes()

def update(go):
 before,after=(prev,dest) if go else (dest,prev)
 verify(before)
 assert main.read_bytes()==new
 if go:
  for key in catalog:load(key)
  assert set(read(P/'tracks.json'))==set(catalog)
  if not (P/'before.data').exists():shutil.copyfile(m/'resourceobjectdata.data',P/'before.data')
 try:
  s.place({**before,**after})
  verify({**before,**after})
  s.check();s.place(after)
  live=verify(after);s.save()
  verify(after)
  assert main.read_bytes()==new
  if go:
   for key in catalog:load(key)
   write('placed.json',live)
 except Exception:
  s.check()
  if all(o['name'] in before or o['name'] in after for o in s.objects().values()):
   s.place(before);s.save();verify(before)
  raise
 print('Saved',len(live),'placements',flush=True)
if __name__=='__main__':
 if sys.argv[1]=='install':update(True)
 elif sys.argv[1]=='restore':update(False)
 else:print('checked',len(verify(dest)),main.read_bytes()==new)
