from load6 import *
prev=read(P.parent/'v5/placed.json')
drop={s.prefix+'W5_'+key for key in ['Sparks','Leaves','Reeds','Ripples','Canopy','Boughs']}
dest={name:o for name,o in prev.items() if name not in drop}
assert len(dest)==9
catalog=read(P/'layout.json')
assert set(catalog)==set(read(P/'check.json')) and len(catalog)==6
for key,row in catalog.items():
 idx=read(P/(key+'.json'))['meta']['id']
 assert (root/'custom/Char'/str(idx)/'idle1.anim').stat().st_size>1000
 name=s.prefix+key
 dest[name]=dict(name=name,model_id=idx,pos_m=row['pos_m'],yaw_deg=0,scale=[1,1,1])
assert len(set(int(o['model_id']) for o in dest.values()))==15
def verify(t):
 guard()
 actual={o['name']:o for o in s.objects().values()}
 assert actual.keys()==t.keys(),actual.keys()
 for k,v in t.items():assert p.equal(actual[k],v),(actual[k],v)
 return actual
main=m/'script/main.lua'
new=(s.folder/'original-entry/script/main.lua').read_bytes()
inject=b"local wind_ok,wind_err=pcall(require,'wind5')\nif not wind_ok then GameAPI.print_to_dialog(3,'[Wind5] '..tostring(wind_err)) end\n"
backup=new.replace(b'---resource block start---',inject+b'---resource block start---')
assert new!=backup
def sync_idle():
 guard()
 for name in catalog:load(name)
def update(go):
 before,after=(prev,dest) if go else (dest,prev)
 verify(before)
 assert main.read_bytes()==(backup if go else new)
 try:
  s.place({**before,**after})
  verify({**before,**after})
  s.check();s.place(after)
  live=verify(after);s.save()
  verify(after)
  if go:
   sync_idle()
   assert main.read_bytes()==backup
   p.engine.commit(main,new)
   write('placed.json',live)
  else:p.engine.commit(main,backup)
 except Exception:
  s.check()
  live=s.objects()
  if all(o['name'] in before or o['name'] in after for o in live.values()):
   s.place(before);s.save();verify(before)
   if go and main.read_bytes()==new:p.engine.commit(main,backup)
  raise
 print('Saved',len(live),'placements',flush=True)
if __name__=='__main__':
 if sys.argv[1]=='install':update(True)
 elif sys.argv[1]=='restore':update(False)
 elif sys.argv[1]=='sync':sync_idle()
 else:print('checked',len(verify(dest)),main.read_bytes()==new)
