from pathlib import Path
import json,sys,time,shutil
P=Path(__file__).resolve().parent;A=P/'assets'
sys.path.insert(0,str(P.parent/'v2'))
from lab import s,root,m,p,areas,terrain,form
read=p.read
def write(name,d):p.write(P/name,d)
def call(tool,**kw):
 s.check()
 return s.invoke(tool,**kw)
def guard():
 s.check()
 assert s.call('get_editor_camera')['map_cells']==[112,112]
 assert areas()==read(P.parent/'v2/field-before.json')['areas']
 assert terrain()==read(P.parent/'v2/field-before.json')['terrain']
def mapping(name,basename):
 row=read(P/'layout.json')[name]
 path=A/(basename+'.fbx')
 if basename!=name:shutil.copyfile(A/(name+'.fbx'),path)
 labels=read(P.parent.parent/'GatePass/v7/gatewalk_y3/textures.json')
 tex={k:(A/(row['texture'] if v=='PassColor.png' else 'CH1Mix.png')).as_posix() for k,v in labels.items()}
 mesh=dict(name=name,mesh_name=name,index=0,material=str(row['material']),textures=tex)
 d=dict(name=basename,model_name=basename,resource_name=basename,physic=False,static_import=not bool(row['bones']),meshes=[mesh])
 p.write(path.with_suffix('.json'),d)
 return path
def load(name):
 assert name.startswith('W9_') and name in read(P/'layout.json')
 row=read(P/'layout.json')[name]
 path=mapping(name,name)
 if row['bones']:
  src=path
  path=A/name/'idle1.fbx'
  path.parent.mkdir(exist_ok=True)
  shutil.copyfile(src,path)
  data=read(src.with_suffix('.json'))
  data['animations']={'idle1':dict(name='idle1',path=path.as_posix(),file_path=path.as_posix(),fbx_path=path.as_posix(),loop=True)}
  p.write(path.with_suffix('.json'),data)
 home=root/'custom/OriginalRes/model'/(name+'.package')
 assert not home.with_name('idle1.package').exists()
 if not home.exists():
  print('Import',name,flush=True)
  print(call('import_editor_fbx_model',fbx_path=path.as_posix(),resource_map_json=path.with_suffix('.json').as_posix()),flush=True)
  for i in range(230):
   if home.with_name('idle1.package').exists():time.sleep(1);continue
   if (home/'meta.json').is_file() and (home/'CH1Mix.png').is_file() and 'tBaseMap' in read(home/'meta.json')['materials'][0][0]['source_path']:break
   time.sleep(.6)
  time.sleep(3)
 meta=read(home/'meta.json')
 idx=meta['id'];mat=meta['materials'][0][0]
 assert bool(meta['static_import'])!=bool(row['bones'])
 assert (home/meta['source_path']).read_bytes()==path.read_bytes()
 for k,n in [('tBaseMap',row['texture']),('tMixMap','CH1Mix.png')]:
  assert (home/mat['source_path'][k]).read_bytes()==(A/n).read_bytes()
 assert mat['name'].endswith({1:'M_PBR_Base',6:'M_PBR_Base_DoubleSided_Flag',8:'M_PBR_Base_Clipping_DoubleSided_Flag'}[row['material']])

 table=root/'editor_table/model'/(str(idx)+'.json')
 clips=read(table).get('anims',{})
 print(idx,clips,flush=True)
 write(name+'.json',dict(meta=meta,tracks=clips))
 if not row['bones']:
  assert read(table)['name']==name
  return
 for k,v in clips.items():
  assert (root/'custom/Char'/v).stat().st_size>1000
 assert clips=={'idle1':f'{idx}/idle1.anim'} and read(table)['name']==name
 assert (home/str(idx)/'idle1.anim').read_bytes()==(root/'custom/Char'/str(idx)/'idle1.anim').read_bytes()
if __name__=='__main__':
 guard()
 for n in sys.argv[1:]:load(n)
