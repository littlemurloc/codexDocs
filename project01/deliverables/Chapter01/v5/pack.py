from place import *
import zipfile
files=['Wind5.blend','wind5.lua','flame.json','before.json','placed.json','tracks.json','layout.json','check.json','verified.json','README.md']
out=P/'Chapter01-Wind5.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in files:z.write(P/f,f)
 for f in A.glob('*.png'):z.write(f,'assets/'+f.name)
 for name,row in catalog.items():
  label='W5_Rush' if name=='W5_Reeds' else name
  fn=label+'-engine.json';d=read(P/fn)
  z.write(P/fn,'verification/'+fn)
  z.write(A/(label+'.fbx'),'assets/'+label+'.fbx')
  if row['bones']:
   mid=str(d['meta']['id'])
   for f in ['idle1.anim','idle1.anim.org','base.skeleton']:
    src=root/'custom/Char'/mid/f
    assert src.read_bytes()==(root/'custom/OriginalRes/model'/(label+'.package')/mid/f).read_bytes()
    z.write(src,'Y3/'+label+'/'+f)
with zipfile.ZipFile(out) as z:
 assert z.testzip()==None
 assert len([n for n in z.namelist() if n.endswith('.fbx')])==12
 assert len([n for n in z.namelist() if n.endswith('.anim')])==8
print('verified package',out.stat().st_size)
