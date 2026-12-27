"""Read-only check of the approved ProjectMonster02 Chapter 1 V9 baseline."""
import json, subprocess, sys
from pathlib import Path
if not __debug__: raise RuntimeError('Use python -B without -O')
from deploy import (route,check_scene,read,root,chapter,existing,objects,dependencies,
                    models,effects,index,location,catalogue,out,level,lobby)
route()
assert root.resolve()==root and not (root/chapter).is_symlink()
check_scene((root/objects).read_bytes(),read(root/existing))
rows=read(root/lobby/'tables/阵型区域对照表.json')['table_data']['data']
actual={(x[2],int(x[3]),int(x[4])) for x in rows if x[1]==level}
expected={(side,n,area) for side,areas in [('左边',range(10007,10016)),('右边',[*range(10016,10022),10025,10026,10027])] for n,area in enumerate(areas,1)}
assert actual==expected,actual^expected
d=read(root/dependencies)
assert models<=set(d['editor_model']['items']) and set(effects)<=set(d['editor_effect']['items'])
anim=set(read(out/'migration.json')['animation'])
repo=catalogue((root/index).read_bytes())
total=0
for k in sorted(models):
    for t in ('editormodel','model','resmodel'):
        assert (root/f'editor_table/{t}/{k}.json').is_file(), (k,t)
    model=read(root/f'editor_table/model/{k}.json')
    folder=root/'custom/OriginalRes/model'/(model['name']+'.package')
    meta=read(folder/'meta.json')
    assert meta['id']==k and (folder/meta['source_path']).is_file()
    for t in ('tBaseMap','tMixMap'):
        assert (folder/meta['materials'][0][0]['source_path'][t]).is_file(),(k,t)
    if k in anim:
        assert model['anims']=={'idle1':f'{k}/idle1.anim'}
        for f in ('base.skeleton','idle1.anim','idle1.anim.org'):
            raw=(folder/str(k)/f).read_bytes()
            assert raw and raw==(root/'custom/Char'/str(k)/f).read_bytes(),(k,f)
    items=[i for i in repo.values() if i.findtext('Package')==f'custom_model/{k}']
    assert {'Model','Material','Mesh','Texture'}<={i.findtext('Type') for i in items},k
    for item in items:
        assert (root/location(item)/'resource.meta').is_file()
        src=item.findtext('Annotation/SourcePath')
        if src:assert Path(src).is_file() and Path(src).resolve().is_relative_to(root),src
    total+=len(items)
cmd=['node',str(out/'check-scene.cjs')]
data=json.loads(subprocess.check_output(cmd))
data.update(formation=len(actual),animations=len(anim),resourceRecords=total,clientTest=False)
print(json.dumps(data,indent=2))
