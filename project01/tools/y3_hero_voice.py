"""Install one built-in Y3 voice per map3 hero through the existing audio publisher."""
import argparse
import base64
import csv
from copy import deepcopy
import json
import uuid

import y3_audio_release as r
from y3_audio_sound_objects import FOLDER, original, encode
from y3_audio_release import require, fingerprint, load

PREFIX = 'maps/map3/'
STAGE = r.ROOT/'tmp/hero-voice/stage'
BACKUP = r.ROOT/'backups/ProjectMonster02-hero-voice-v1'
MANIFEST = r.ROOT/'deliverables/y3-hero-voice-install.json'
CATALOG = r.ROOT/'deliverables/Y3武将原声选用表.csv'
ROSTER = PREFIX+'tables/仆从列表.json'
FOLDER_ID = base64.b64encode(uuid.uuid5(uuid.NAMESPACE_URL, 'Sanguo_HeroVO/soundall').bytes).decode().rstrip('=')
BASE = {
    'main': '31b82f5885daf85e1022996ed91dccde2b9e6b48d03014e86f5759ebac85af86',
    'ui': '3a2112acd4cae26a250bc755fa6a4ba8da14712baad5e147f7cae8b79ddccfb0',
}
EXISTING = {PREFIX+k for k in (FOLDER,'zhlanguage.json','cloudresdependence.json',
                                'script/sanguo_audio_main.lua','script/sanguo_audio_ui.lua')}
IDS = {i:134302000+i for i in range(1,28)}
NEW = {PREFIX+f'editor_table/soundall/{k}.json' for k in IDS.values()} | {PREFIX+'script/sanguo_audio_voices.lua'}


def build():
    with CATALOG.open(encoding='utf-8-sig', newline='') as f:
        entries = list(csv.DictReader(f))
    voices = {v['武将']:v for v in entries}
    heroes = load(r.PROJECT/ROSTER)['table_data']['data'][2:]
    require(len(voices)==len(entries)==len(heroes)==27 and set(voices)=={v[2] for v in heroes}, 'Hero roster')
    require({int(v[0]) for v in heroes}==set(IDS) and len({v[1] for v in heroes})==27, 'Hero keys')
    require(len({v['Y3声音资源ID'] for v in entries})==27, 'Duplicate voice')
    folder, lang, deps = (original(PREFIX+k) for k in (FOLDER,'zhlanguage.json','cloudresdependence.json'))
    parent = next(row['items'][2] for row in folder['f']
                  if row['items'][0]=='/2147483647' and row['items'][3]=='自定义')
    path = '/2147483647/'+parent
    indices = [i for p,i,_,_ in (row['items'] for row in folder['f']) if p==path]
    indices += [i for p,i in (row['items'] for row in folder['d'].values()) if p==parent]
    require(not any(FOLDER_ID in row['items'] or 'Sanguo_HeroVO' in row['items'] for row in folder['f']), 'Voice folder occupied')
    folder['f'].append({'__tuple__':True,'items':[path,max(indices,default=-1)+1,FOLDER_ID,'Sanguo_HeroVO']})
    template = load(r.PROJECT/PREFIX/'editor_table/soundall/134261561.json')
    require(template['group']==1 and template['type']==0 and len(template['sound_id_list'])==1, '2D template')
    dependencies = set(deps['editor_sound']['items'])
    bindings, changes = [], {}
    for ordinal,unit,name,*_ in heroes:
        i = int(ordinal)
        key, index = IDS[i], 2038210000+2*i
        v = voices[name]
        raw, seconds = int(v['Y3声音资源ID']), float(v['时长秒'])
        require(127000<=raw<128000 and 0<seconds<5 and '_'+name+'_' in v['官方资源名'],name)
        require(str(index) not in lang and str(index+1) not in lang and str(key) not in folder['d'], name)
        lang[str(index)] = f'上阵_{name}'
        lang[str(index+1)] = f"{v['官方资源名']} | {raw}"
        folder['d'][str(key)] = {'__tuple__':True,'items':[FOLDER_ID,i-1]}
        dependencies.add(raw)
        obj = deepcopy(template)
        obj.update(_ref_=key,key=key,uid=str(key),name=index,description=index+1,
                   volume=100,total_time=seconds,fade_in_time=0,fade_out_time=0)
        obj['sound_id_list'][0]['sound_id'] = raw
        rel = PREFIX+f'editor_table/soundall/{key}.json'
        changes[rel] = encode(rel,obj)
        bindings.append(f'    [{unit}] = {{{key}, {seconds}}}, -- {name}')
    deps['editor_sound']['items'] = sorted(dependencies)
    for k, data in ((FOLDER,folder),('zhlanguage.json',lang),('cloudresdependence.json',deps)):
        changes[PREFIX+k] = encode(PREFIX+k,data)
    for module in (*BASE,'voices'):
        data = (r.ROOT/f'tools/y3_audio/{module}.lua').read_bytes()
        if module=='voices':
            require(data.count(b'    -- @roster')==1, 'Roster marker')
            data = data.replace(b'    -- @roster','\n'.join(bindings).encode())
        changes[PREFIX+f'script/sanguo_audio_{module}.lua'] = data
    return changes


def stage():
    r.assets.check_ids(r.PROJECT, IDS)
    require(not BACKUP.exists(), 'Already backed up')
    before = {k:fingerprint(r.validate_path(r.PROJECT,k)) for k in sorted(EXISTING|NEW)}
    require({k for k,v in before.items() if v}==EXISTING, 'Unexpected inventory')
    for module,sha in BASE.items():
        require(before[PREFIX+f'script/sanguo_audio_{module}.lua']==sha,'Changed Lua: '+module)
    doc = dict(before=before, roster=fingerprint(r.PROJECT/ROSTER), guards=r.guard_files())
    changes = build()
    require(changes.keys()==before.keys(), 'Unexpected files')
    for k, data in changes.items():
        dest = r.validate_path(STAGE,k)
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(data)
    doc['after'] = {k:r.digest(changes[k]) for k in before}
    r.verify(doc,STAGE)
    MANIFEST.write_bytes(json.dumps(doc,indent=2,ensure_ascii=False).encode())
    print('Receipt:',fingerprint(MANIFEST))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command',choices=('stage','apply','verify','restore'))
    parser.add_argument('--receipt')
    args = parser.parse_args()
    header = load(r.PROJECT/'header.project')
    require(header['project_id']==325892266069629093167112916401662219929 and header['entry_map']['name']=='map3','Project identity')
    if args.command=='stage':
        stage()
    else:
        require(args.receipt and fingerprint(MANIFEST)==args.receipt, 'Receipt mismatch')
        doc = load(MANIFEST)
        require(set(doc['before'])==set(doc['after'])==EXISTING|NEW,'File inventory')
        require(fingerprint(r.PROJECT/ROSTER)==doc['roster'],'Roster drift')
        if args.command=='verify':
            r.verify(doc)
        else:
            r.publish(doc,args.command=='restore',stage=STAGE,backup=BACKUP,manifest=MANIFEST,
                      expected_existing=EXISTING,ids=IDS)
