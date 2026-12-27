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
def baseline():
 guard()
 old=read(P.parent/'v2/Y3/verified.json')['items']
 live=s.objects()
 assert len(old)==len(live)==8 and all(p.equal(live[o['id']],o) and live[o['id']]['name']==o['name'] for o in old)
 backup=root.parent/'Wind5-original'
 if not backup.exists():
  shutil.copytree(m,backup,ignore=shutil.ignore_patterns('script','global_trigger','editor_table','ui','ui_prefab','archive'))
  write('before.json',old)
def mapping(name,basename):
 row=read(P/'layout.json')[name]
 path=A/(basename+'.fbx')
 if basename!=name:shutil.copyfile(A/(name+'.fbx'),path)
 labels=read(P.parent.parent/'GatePass/v7/gatewalk_y3/textures.json')
 tex={k:(A/(row['texture'] if v=='PassColor.png' else 'CH1Mix.png')).as_posix() for k,v in labels.items()}
 mesh=dict(name=name,mesh_name=name,index=0,material=str(row['material']),textures=tex)
 d=dict(name=basename,model_name=basename,resource_name=basename,physic=False,static_import=not bool(row['bones']),meshes=[mesh])
 if row['bones']:
  d['animations']={'idle1':dict(name='idle1',path=path.as_posix(),file_path=path.as_posix(),fbx_path=path.as_posix(),loop=True)}
 p.write(path.with_suffix('.json'),d)
 return path
def check(name,basename):
 row=read(P/'layout.json')[name]
 base=root/'custom/OriginalRes/model'/(basename+'.package')
 meta=read(base/'meta.json')
 mid=int(meta['id']); mat=meta['materials'][0][0]
 print(mid,meta['static_import'],meta['skeleton'],mat,flush=True)
 assert bool(meta['static_import'])!=bool(row['bones'])
 motion={}
 if row['bones']:
  assert meta['skeleton'] and (root/'custom/Char'/meta['skeleton']).is_file()
  assert basename.startswith('W5_') and base.name==basename+'.package'
  folders=[base/str(mid),root/'custom/Char'/str(mid)]
  track=folders[0]/('idle1.anim' if (folders[0]/'idle1.anim').exists() else basename+'.anim')
  buf=track.read_bytes()
  assert b'CHAR::ANIM' in buf[:18] and len(buf)>2000 and abs(int.from_bytes(buf[20:24],'little')-8000)<100
  assert name.encode()+b'_Rig' in buf
  for folder in folders:
   assert (folder/track.name).read_bytes()==buf
   for suffix in ['.anim','.anim.org']:
    f=folder/(track.stem+suffix); alias=folder/('idle1'+suffix)
    if not alias.exists():
     with alias.open('xb') as out:out.write(f.read_bytes())
    assert alias.read_bytes()==f.read_bytes()
  motion=dict(alias='idle1',source=track.name,bytes=len(buf),header_ms=int.from_bytes(buf[20:24],'little'),tracks=int.from_bytes(buf[16:20],'little'))
  print(motion,flush=True)
 write(basename+'-engine.json',dict(meta=meta,animation_files=motion))
 for key,f in [('tBaseMap',row['texture']),('tMixMap','CH1Mix.png')]:
  assert (base/mat['source_path'][key]).read_bytes()==(A/f).read_bytes()
 assert mat['name'].endswith({1:'M_PBR_Base',6:'M_PBR_Base_DoubleSided_Flag',8:'M_PBR_Base_Clipping_DoubleSided_Flag'}[row['material']])
 assert (base/meta['source_path']).read_bytes()==(A/(basename+'.fbx')).read_bytes()
 return mid
def install(name,basename):
 base=root/'custom/OriginalRes/model'/(basename+'.package')
 if not base.exists():
  path=mapping(name,basename)
  print('Import',basename,flush=True)
  try:print(str(call('import_editor_fbx_model',fbx_path=path.as_posix(),resource_map_json=path.with_suffix('.json').as_posix()))[:600],flush=True)
  except json.JSONDecodeError as e:print(e.doc[:500],flush=True)
  for _ in range(36):
   if (base/'meta.json').is_file() and (base/'CH1Mix.png').exists():break
   time.sleep(.75)
  time.sleep(4)
 return check(name,basename)
if __name__=='__main__':
 baseline()
 for key in sys.argv[1:]:
  names=key.split('=')
  install(names[0],names[-1])
  time.sleep(3)
