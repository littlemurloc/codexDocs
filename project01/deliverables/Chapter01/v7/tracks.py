# Check our own exported translation keys in the tester's local motion clips.
from place import *
import struct,numpy as np
out={}
for name,row in catalog.items():
 if not row['bones']:continue
 idx=dest[s.prefix+name]['model_id']
 b=(root/'custom/Char'/str(idx)/'idle1.anim').read_bytes()
 count,duration=struct.unpack_from('<II',b,16)
 assert count==row['bones']+1 and duration==8033
 i=36;dynamic=[];diffs=[]
 for bone in range(count):
  size=b[i];key=b[i+1:i+size+1].decode('ascii');i+=size+3
  for component in ('scale','position'):
   n=struct.unpack_from('<I',b,i)[0];i+=4
   assert n==242
   frames=np.array(list(struct.iter_unpack('<Hfff',b[i:i+14*n])))
   assert frames[0,0]==0 and frames[-1,0]==duration and np.all(np.diff(frames[:,0])>0)
   assert np.isfinite(frames).all()
   if component=='position':
    delta=frames[:,1:]-frames[0,1:]
    if np.max(np.abs(delta))>1e-5:dynamic.append(key)
    diffs.append(float(np.max(np.abs(delta[-1]))))
   i+=n*14
  assert struct.unpack_from('<H',b,i)[0]==242
  i+=3+10*242
 assert len(dynamic)>0 and 'Root' not in dynamic
 out[name]=dict(id=idx,clip='idle1',tracks=count,animated_translations=len(dynamic),sample_count=n,ms=duration,moving=dynamic,max_local_seam=max(diffs))
 print(name,count,len(dynamic),round(max(diffs),6))
for k,expected in {'W7_Fort':{'Fly':35,'Flame_':12,'Ash_':6,'Grass':9},'W7_Vanguard':{'Fly':14,'Grass':6,'Leaf':42},'W7_Canopy':{'Branch':30},'W7_Boughs':{'Branch':30},'W7_Rushes':{'Reed':33},'W7_Ripples':{'Wave':40}}.items():
 for prefix,n in expected.items():
  assert sum(1 for b in out[k]['moving'] if b.startswith(prefix))==n,(k,prefix,n)
 out[k]['groups']=expected
write('tracks.json',out)
