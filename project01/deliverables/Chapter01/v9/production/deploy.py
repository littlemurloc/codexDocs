"""Narrow offline V9 import for ProjectMonster02. Run with Python -B, never -O."""
import ast, hashlib, io, json, os, pickle, re, subprocess, sys, uuid, zipfile, zlib
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET
if not __debug__: raise RuntimeError("Validation disabled")
out=Path(__file__).resolve().parent
v9=out.parent
source=v9.parents[2]/'tmp/Y3BridgeLab/EmbersLab'
root=Path('D:/littl/testTempFile/ProjectMonster02')
chapter=Path('maps/EntryMap')
lobby=Path('maps/map3')
repo=Path('custom/CustomImportRepo.local')
index=repo/'resource.repository'
level='f618ed0f-426a-11ef-9680-e8c829c05699'
backup=out/'before-ProjectMonster02.zip'
manifest=out/'migration.json'
sha=lambda data:hashlib.sha256(data).hexdigest()
def read(p): return json.loads(p.read_bytes())
def dump(d,n=4):return json.dumps(d,indent=n,ensure_ascii=True,separators=(', ',': ')).replace('\n','\r\n').encode()
def guard(p):
    assert not p.is_absolute() and '..' not in p.parts
    for base in [root,source]:
        assert (base/p).resolve().is_relative_to(base.resolve())
    return root/p
def closed():
    tasks=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
    assert not re.search(rb'^"(editor|game_x64h|game_x64)\.exe"',tasks,re.M),'Close Y3 before writing'
def route():
    h=read(root/'header.project')
    assert h['project_name']=='ProjectMonster02' and h['project_id']==325892266069629093167112916401662219929
    assert h['entry_map']==dict(name='map3',id=330915890088131592703835134047003632838)
    assert read(root/chapter/'header.map')['id']==uuid.UUID(level).int
    t=root/lobby/'tables'
    assert read(t/'关卡介绍信息表.json')['table_data']['data'][2][:2]==['1',level]
    slots=[row[4] for row in read(t/'阵型区域对照表.json')['table_data']['data'] if row[1]==level]
    assert len(set(slots))==len(slots)==18
    assert set(slots)|{'10005'}==set(read(root/chapter/'logicres.json')['2048'])
def protected():
    paths=[root/'header.project']
    for folder in (root/lobby,root/chapter,root/'global_trigger'):
        paths.extend(p for p in folder.rglob('*') if p.is_file() and p.relative_to(root) not in updates)
    digest=hashlib.sha256()
    for p in sorted(paths):
        digest.update(p.relative_to(root).as_posix().encode()+b'\0'+hashlib.sha256(p.read_bytes()).digest())
    return [len(paths),digest.hexdigest()]
class Reader(pickle.Unpickler):
    def find_class(self,*args):raise ValueError(args)
def scene(data):return Reader(io.BytesIO(zlib.decompress(data))).load()['resource_object']
def folder(data):return ast.literal_eval(data.split(b'data = ',1)[1].decode())
placed=read(v9/'placed.json')
models={int(v['model_id']) for v in placed.values() if v['type']==16777216}
effects=Counter(int(v['model_id']) for v in placed.values() if v['type']==33554432)
assert len(placed)==23 and len(models)==12 and effects=={103000:6,100622:3,105129:2}
objects=chapter/'resourceobjectdata.data'
existing=chapter/'editor/existingmodelinfo.json'
dependencies=chapter/'cloudresdependence.json'
env=chapter/'envtime.json'
style=chapter/'engineeffectdata.json'
folders=[Path('custom/folder_info')/('custom_'+s+'model_folder_info.py') for s in ('','res_')]
updates={index,*folders,objects,existing,dependencies,env,style}
def check_scene(data,info):
    rows=scene(data)
    assert {k:len(v) for k,v in rows.items()}=={16777216:12,33554432:11}
    assert len(info)==43 and len({tuple(x['items']) for x in info})==43
    assert {(x['items'][0],x['items'][1],x['items'][2]) for x in info[20:]}=={(x['id'],k,x['type']) for k,x in placed.items()}
    assert {x['name'] for group in rows.values() for x in group}==set(placed)
    for kind,group in rows.items():
        for x in group:
            y=placed[x['name']]
            assert kind==x['type']==y['type'] and x['id']==y['id'] and x['entity_id']==int(y['model_id'])
            for k,j in [('pos','pos_m'),('scale','scale')]:
                assert len(x[k])==len(y[j])==3 and max(abs(a-b) for a,b in zip(x[k],y[j]))<.002
def location(i):
    t=i.findtext('Type')
    g=i.findtext('GUID')
    assert str(uuid.UUID(g))==g
    return repo/({'CollisionShape':'Physics','SkinSkeleton':'Skeleton'}.get(t,t))/g[:2]/('{'+g+'}')
def catalogue(data):
    items=ET.fromstring(data).find('Items')
    d={i.findtext('GUID'):i for i in items}
    assert len(d)==len(items)
    return d
def build():
    route()
    for f in ['terrain.json','navimap.data','grid.data','decorationdata.data']:
        assert (root/chapter/f).read_bytes()==(source/chapter/f).read_bytes()
    for f in ['logicres.json','terrainedit.json','header.map']:
        assert read(root/chapter/f)==read(source/chapter/f)
    old={p:guard(p).read_bytes() for p in updates}
    new={}
    def add(p,data=None):
        assert not guard(p).exists() and p not in new and p not in updates
        data=(source/p).read_bytes() if data is None else data
        assert b'EmbersLab' not in data and b'D:/kk_' not in data and b'Y3BridgeLab' not in data,p
        new[p]=data
    def tree(p,meta=None):
        assert (source/p).is_dir() and not guard(p).exists(),p
        files=[f for f in (source/p).rglob('*') if f.is_file()]
        assert files
        for f in files:add(f.relative_to(source),meta if f==source/p/'resource.meta' else None)
    assert not scene(old[objects])
    new[objects]=(source/objects).read_bytes()
    info=read(source/existing)
    assert json.loads(old[existing])==info[:20]
    check_scene(new[objects],info)
    new[existing]=dump(info,1)
    dep=json.loads(old[dependencies])
    for key,ids in [('editor_model',models),('editor_effect',set(effects))]:
        arr=dep[key]['items']
        arr.extend(sorted(ids-set(arr)))
    new[dependencies]=dump(dep)
    clock=json.loads(old[env])
    assert clock=={'init_time':8.0,'time_speed':8.0}
    clock['init_time']=16.75
    new[env]=dump(clock)
    fx=json.loads(old[style])
    assert fx['post_style']['post_style_type']==4
    fx['post_style']['post_style_type']=0
    new[style]=dump(fx)
    for p in folders:
        d=folder(old[p])
        slots=d['d']
        assert models.isdisjoint(slots) and old[p].endswith(b'}}')
        lab=folder((source/p).read_bytes())['d']
        tail=max(v[1] for v in slots.values())
        extra=''
        for j,k in enumerate(sorted(models,key=lab.get),1):
            assert lab[k][0]==2147483647
            slots[k]=(2147483647,tail+j)
            extra+=f', {k}: {slots[k]}'
        new[p]=old[p][:-2]+extra.encode()+b'}}'
        assert folder(new[p])==d
    packages={}
    animated=[]
    for k in sorted(models):
        for cat in ('editormodel','model','resmodel'):
            add(Path('editor_table')/cat/f'{k}.json')
        model=read(source/f'editor_table/model/{k}.json')
        pack=Path('custom/OriginalRes/model')/(model['name']+'.package')
        tree(pack)
        meta=read(source/pack/'meta.json')
        assert meta['id']==k
        packages[f'custom_model/{k}']=(pack,meta)
        if model.get('anims'):
            assert model['anims']=={'idle1':f'{k}/idle1.anim'}
            anim=Path('custom/Char')/str(k)
            tree(anim)
            for f in ('base.skeleton','idle1.anim','idle1.anim.org'):
                assert new[anim/f]==new[pack/str(k)/f]
            animated.append(k)
    assert len(animated)==6
    raw=(source/index).read_bytes()
    lab=catalogue(raw)
    orig=catalogue(old[index])
    subset={g:i for g,i in lab.items() if i.findtext('Package') in packages}
    assert len(subset)==83 and subset.keys().isdisjoint(orig)
    assert all(i.findtext('Package') not in packages for i in orig.values())
    external={x.text for i in subset.values() for x in i.findall('Deps')}-subset.keys()
    assert external=={'2f05a03d-bf8b-4505-ba35-8555423aa8b5','d0db56da-f06a-496b-840f-e3b92317dea4','8bb4df3f-bd3b-430b-aac5-c36aa6e22576','8d2cfbcb-8b4e-472d-92a7-0e313b132966'}
    assert external.isdisjoint(lab)
    lines={ET.fromstring(line).findtext('GUID'):line for line in raw.splitlines() if line.startswith(b'<Item>')}
    extra=[]
    for g,i in subset.items():
        path=location(i)
        line=lines[g]
        side=(source/path/'resource.meta').read_bytes()
        oldpath=i.findtext('Annotation/SourcePath')
        if oldpath:
            pack,meta=packages[i.findtext('Package')]
            name=i.findtext('Name')
            if i.findtext('Type')=='Model':
                rel=pack/meta['source_path']
            else:
                assert i.findtext('Type')=='Texture'
                if name.startswith('Tex_'):
                    rel=pack/(name[4:]+'.png')
                    assert new[rel]==Path(oldpath).read_bytes()
                else:
                    rel=pack/meta['materials'][0][0]['source_path'][name.split('_')[-1]]
                    assert hashlib.md5(new[rel]).hexdigest()==i.findtext('Annotation/MD5')
            assert rel in new and side==line
            side=line=line.replace(oldpath.encode(),str(guard(rel)).encode())
        tree(path,side)
        extra.append(line+b'\n')
    new[index]=old[index].replace(b'</Items>',b''.join(extra)+b'</Items>')
    assert len(catalogue(new[index]))==len(orig)+len(subset)
    for p in updates-{objects,index,*folders}:
        assert old[p]==dump(json.loads(old[p]),1 if p==existing else 4)
    return old,new,animated

def hashes(data):return {p.as_posix():sha(v) for p,v in sorted(data.items())}
def write_json(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def verify(plan):
    route()
    for key,h in plan['after'].items():
        assert sha(guard(Path(key)).read_bytes())==h,key
    check_scene((root/objects).read_bytes(),read(root/existing))
    for p in folders:assert models<=folder((root/p).read_bytes())['d'].keys()
    dep=read(root/dependencies)
    assert models<=set(dep['editor_model']['items']) and set(effects)<=set(dep['editor_effect']['items'])
    resources=catalogue((root/index).read_bytes())
    seen=0
    for g,i in resources.items():
        if i.findtext('Package') not in {f'custom_model/{k}' for k in models}:continue
        seen+=1
        m=ET.parse(root/location(i)/'resource.meta')
        assert m.findtext('GUID')==g
        path=i.findtext('Annotation/SourcePath')
        if path:
            assert m.findtext('Annotation/SourcePath')==path and Path(path).is_file() and Path(path).is_relative_to(root)
    assert seen==83
    assert protected()==plan['preserved']
    print('OK: Chapter 1, 18 slots, 12 models, 6 animation sets, 6 fires, 3 smoke, 2 dust, 83 entries,',plan['preserved'][0],'protected files unchanged')
def swap(p,data,previous):
    dst=guard(p)
    temp=dst.with_name(dst.name+'.ch01-'+uuid.uuid4().hex+'.tmp')
    with temp.open('xb') as f:f.write(data)
    try:
        assert dst.read_bytes()==previous
        os.replace(temp,dst)
    finally:
        if temp.exists():temp.unlink()
def undo(old,written,created):
    for p in reversed(written):
        dst=guard(p)
        if dst.is_file() and sha(dst.read_bytes())==written[p]:
            if p in old:swap(p,old[p],dst.read_bytes())
            else:dst.unlink()
        else:raise RuntimeError(f'File changed, cannot restore {p}')
    for d in sorted(created,key=lambda x:-len(x.parts)):
        if d.is_dir() and not any(d.iterdir()):d.rmdir()
    assert all(guard(p).read_bytes()==data for p,data in old.items())
def main(mode):
    if mode=='verify':return verify(read(manifest))
    if mode=='restore':
        closed()
        plan=read(manifest)
        route()
        assert {k:sha(guard(Path(k)).read_bytes()) for k in plan['after']}==plan['after']
        with zipfile.ZipFile(backup) as z:
            old={p:z.read(p.as_posix()) for p in updates}
            assert hashes(old)==plan['before']
        assert len(plan['after'])==308
        written={Path(k):v for k,v in plan['after'].items()}
        assert all(p in updates or p.parts[0] in ('custom','editor_table') for p in written)
        undo(old,written,[guard(Path(d)) for d in plan['directories']])
        print('Restored pre-migration files')
        return
    assert mode in ('plan','apply')
    old,new,animated=build()
    dirs={d for p in new for d in p.parents if not guard(d).exists()}
    plan={'project':str(root),'level':level,'models':sorted(models),'animation':animated,
          'effects':dict(sorted(effects.items())),'bytes':sum(map(len,new.values())),
          'preserved':protected(),'before':hashes(old),'after':hashes(new),
          'directories':sorted(d.as_posix() for d in dirs)}
    print(mode,len(new),plan['bytes'],plan['preserved'])
    if mode=='plan':
        assert not backup.exists()
        write_json(manifest,plan)
        return
    assert json.loads(json.dumps(plan))==read(manifest)
    assert len(new)==308 and set(old)==updates
    closed()
    with zipfile.ZipFile(backup,'x',zipfile.ZIP_DEFLATED) as z:
        for p,v in old.items():z.writestr(p.as_posix(),v)
        for p in (root/chapter).glob('*.gmp'):z.write(p,p.relative_to(root).as_posix())
        z.write(manifest,'migration.json')
    with zipfile.ZipFile(backup) as z:
        assert z.testzip() is None and all(z.read(p.as_posix())==v for p,v in old.items())
    closed()
    written={}
    created=[]
    try:
        for d in sorted(dirs,key=lambda p:len(p.parts)):
            dst=guard(d)
            dst.mkdir()
            created.append(dst)
        for p,data in new.items():
            if p in updates:continue
            with guard(p).open('xb') as f:
                try:f.write(data)
                except BaseException:
                    f.close()
                    guard(p).unlink()
                    raise
            written[p]=sha(data)
        for p in [index,*folders,dependencies,env,style,existing,objects]:
            swap(p,new[p],old[p])
            written[p]=sha(new[p])
        verify(plan)
    except BaseException:
        undo(old,written,created)
        raise
    write_json(out/'verified-production.json',{'verified':True,'manifest_sha256':sha(manifest.read_bytes()),'backup_sha256':sha(backup.read_bytes()),'protected_files':plan['preserved'][0],'files':len(new),'engine_launch':False})
if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'plan')
