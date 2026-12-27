from place import *
import zipfile
verify(dest)
with zipfile.ZipFile(P/'Chapter01-Wind7.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f in ['Chapter01-Wind7.blend','placed.json','layout.json','check.json','tracks.json','verified.json','README.md','preview-result.json','comparison.json']:z.write(P/f,f)
 for file in A.glob('*.png'):z.write(file,'assets/'+file.name)
 for k in catalog:
  mid=str(dest[s.prefix+k]['model_id'])
  z.write(A/(k+'.fbx'),'assets/'+k+'/idle1.fbx')
  table=root/'editor_table/model'/(mid+'.json')
  assert read(table)['anims']=={'idle1':mid+'/idle1.anim'}
  z.write(table,'verification/'+k+'.json')
  for f in ['base.skeleton','idle1.anim','idle1.anim.org']:
   a=root/'custom/Char'/mid/f
   b=root/'custom/OriginalRes/model'/(k+'.package')/mid/f
   assert a.read_bytes()==b.read_bytes()
   z.write(a,'Y3/'+k+'/'+f)
with zipfile.ZipFile(P/'Chapter01-Wind7.zip') as z:
 assert z.testzip() is None and len([n for n in z.namelist() if n.endswith('.fbx')])==6
print((P/'Chapter01-Wind7.zip').stat().st_size)
