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
 assert name.startswith('W6_') and name in read(P/'layout.json')
 row=read(P/'layout.json')[name]
 path=mapping(name,name)
 home=root/'custom/OriginalRes/model'/(name+'.package')
 if not home.exists():
  print('Import',name,flush=True)
  print(call('import_editor_fbx_model',fbx_path=path.as_posix(),resource_map_json=path.with_suffix('.json').as_posix()),flush=True)
  for i in range(70):
   if (home/'meta.json').is_file() and (home/'CH1Mix.png').is_file():break
   time.sleep(.6)
  time.sleep(6)
 meta=read(home/'meta.json')
 idx=meta['id'];mat=meta['materials'][0][0]
 assert not meta['static_import'] and meta['skeleton']
 assert (home/meta['source_path']).read_bytes()==path.read_bytes()
 for k,n in [('tBaseMap',row['texture']),('tMixMap','CH1Mix.png')]:
  assert (home/mat['source_path'][k]).read_bytes()==(A/n).read_bytes()
 assert mat['name'].endswith({1:'M_PBR_Base',6:'M_PBR_Base_DoubleSided_Flag',8:'M_PBR_Base_Clipping_DoubleSided_Flag'}[row['material']])
 # Normalize only new W6 animation filenames before placing them. Keep the original bytes.
 assert name.startswith("W6_") and (root/"editor_table/editormodel"/(str(idx)+".json")).is_file()
 for folder in (home/str(idx),root/'custom/Char'/str(idx)):
  for ext in ['.anim','.anim.org']:
   original=folder/(name+ext);dst=folder/('idle1'+ext)
   if original.exists():
    assert name.encode()+b'_Rig' in original.read_bytes()
    backup=P/'source'/name;backup.mkdir(exist_ok=True,parents=True)
    if not (backup/original.name).exists():shutil.copyfile(original,backup/original.name)
    assert (backup/original.name).read_bytes()==original.read_bytes()
    if not dst.exists():shutil.copyfile(original,dst)
    assert dst.read_bytes()==original.read_bytes()
   elif not original.exists() and dst.is_file() and (P/"source"/name/original.name).exists():
    shutil.copyfile(dst,original)
   assert dst.is_file()
 clips=[f.name for f in (root/'custom/Char'/str(idx)).glob('*.anim')]
 print(idx,clips,flush=True)
 info={}
 print(info,flush=True)
 write(name+'.json',dict(meta=meta,engine=info,tracks=clips))
 assert 'idle1.anim' in clips
 table=root/'editor_table/model'/(str(idx)+'.json')
 d=read(table)
 assert d['name']==name and d['model_id']==idx
 src={name:f"{idx}/{name}.anim"};target={'idle1':f"{idx}/idle1.anim"}
 if d['anims']==src:
  folder=P/'source'/name
  if not (folder/table.name).exists():shutil.copyfile(table,folder/table.name)
  s.check()
  b=table.read_bytes().replace(f'"{name}": "{idx}/{name}.anim"'.encode(),f'"idle1": "{idx}/idle1.anim"'.encode())
  assert json.loads(b)==dict(d,anims=target)
  p.engine.commit(table,b)
 assert read(table)['anims']==target

if __name__=='__main__':
 guard()
 for n in sys.argv[1:]:
  load(n);time.sleep(2)
