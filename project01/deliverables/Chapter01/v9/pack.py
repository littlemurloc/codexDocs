from place import *
import zipfile
verify(dest);saved(dest)
q=read(P/'saved-probe.json')
assert all(q[k]['animations']=={'idle1':8032} for k in ['W9_Fort','W9_Vanguard'])
assert (P/'architecture/W9_Palisade.fbx').read_bytes()==(A/'W9_Palisade.fbx').read_bytes()
assert (P/'soil/Field9.png').read_bytes()==(A/'Field9.png').read_bytes()
zfile=P/'Chapter01-Wind9.zip'
with zipfile.ZipFile(zfile,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for n in ['Chapter01-Wind9.blend','README.md','layout.json','placed.json','effects.json','check.json','tracks.json','verified.json','saved-probe.json','smoke-proof.json','dusk9.lua','compare.html','v8-yard.png','v9-yard.png','v9-field.png','v9-close.png']:
  z.write(P/n,n)
 for k,row in catalog.items():
  n='idle1.fbx' if row['bones'] else k+'.fbx'
  z.write(A/(k+'.fbx'),'assets/'+k+'/'+n)
  mid=str(dest[s.prefix+k]['model_id'])
  z.write(root/'editor_table/model'/(mid+'.json'),'verification/'+k+'.json')
  if row['bones']:
   for f in ['base.skeleton','idle1.anim','idle1.anim.org']:
    a=root/'custom/Char'/mid/f
    b=root/'custom/OriginalRes/model'/(k+'.package')/mid/f
    assert a.read_bytes()==b.read_bytes()
    z.write(a,'Y3/'+k+'/'+f)
 for f in sorted({row['texture'] for row in catalog.values()}|{'CH1Mix.png'}):z.write(A/f,'assets/'+f)
 for f in ['soil/Loess.cs','soil/Bake.ps1','grass/grass.py','grass/verify.py','architecture/build.py','architecture/validate.py','village.py','blades.py','field.py','base.py','check.py','assemble.py','look.py']:
  z.write(P/f,'source/'+f)
with zipfile.ZipFile(zfile) as z:
 assert z.testzip() is None and len([n for n in z.namelist() if n.endswith('.fbx')])==5
 print('verified',len(z.namelist()),zfile.stat().st_size)
