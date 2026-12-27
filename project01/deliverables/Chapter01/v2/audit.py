from lab import *
import re,zlib
from collections import Counter
b=zlib.decompress((m/'resourceobjectdata.data').read_bytes())
assert all(name.encode() in b for name in s.state['objects'])
assert areas()==p.read('field-before.json')['areas'] and terrain()==p.read('field-before.json')['terrain']
assert (m/'script/main.lua').read_bytes()==(s.folder/'original-entry/script/main.lua').read_bytes()
log=Path('client.log').read_text(encoding='utf-8-sig')
assert 'valid centers 18' in log
results=[]
for i in range(3):
 def center(r):
  x,y,z,w=r['bounds']
  return ((x+z)/2,(y+w)/2)
 x,y=center(form['rects'][i]);X,Y=center(form['rects'][i+9])
 cells=[]
 for a in range(math.floor(x*2)+224,math.floor(X*2)+225):
  t=((a-224+.5)/2-x)/(X-x)
  row=math.floor((y+t*(Y-y))*2)+224
  for c in range(row-2,row+3):cells.append(dict(x=a,z=c))
 group=[]
 for batch in p.chunks(cells):group+=s.invoke('terrain_get_grid_flags',cells=batch)['cells']
 assert len(group)==len(cells)
 mask=Counter(q['obstacle_mask'] for q in group)
 trace=[[float(k)/2,float(a),float(b)] for k,a,b in re.findall(r'\[Embers\] sample (\d+) '+str(i+1)+r' ([-.\d]+) ([-.\d]+)',log)]
 results.append(dict(row=i+1,start=[x,y],target=[X,Y],samples=trace,grid=len(group),masks=dict(mask),ground_obstacles=sum(v for k,v in mask.items() if k&32)))
 print('row',i+1,len(group),mask)
old=Path('global_trigger/trigger/关卡初始化内容/关卡1-医院.json')
errors=re.findall(r'\[Error\].*?SPLIT_TAG__\(1, 1846132867, (\d+)',log)
assert all(k.encode() in (s.folder/'original-entry'/old).read_bytes() for k in errors)
v=p.read('Y3/verified.json')
v.update(disk_instances=8,main_restored=True,runtime_rectangles=18,walkers_arrived=int(re.search(r'finished (\d+)',log)[1]),limit_seconds=24,lanes=results,legacy_init_errors=errors,legacy_init_file=old.as_posix(),audio_phase_warning='ea_var_is_none' in log)
save('Y3/verified.json',v)
print('init errors',errors)
