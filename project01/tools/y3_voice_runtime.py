"""Bring both existing Y3 audio entry points up to the same VO revision."""
import argparse
import json

import y3_hero_voice as v
from y3_hero_voice import r, load, require, fingerprint, encode, original, FOLDER

STAGE = r.ROOT/'tmp/voice-runtime/stage'
BACKUP = v.BACKUP.with_name('ProjectMonster02-hero-voice-v2')
MANIFEST = v.MANIFEST.with_name('y3-voice-runtime.json')
ENTRY = 'maps/EntryMap/'
TABLES = (FOLDER, 'zhlanguage.json', 'cloudresdependence.json')
NEW = {ENTRY+rel.removeprefix(v.PREFIX) for rel in v.NEW}
EXISTING = {ENTRY+k for k in TABLES} | {
    f'maps/{name}/script/sanguo_audio_{module}.lua'
    for name in r.MAPS for module in ('main','battle','ui' if name=='EntryMap' else 'voices')
}


def stage():
    require(fingerprint(v.MANIFEST)=='3de53fad675b6f3a687d8620bda196f4acedca7fb98e04edf663154067827b32','Voice baseline')
    baseline = load(v.MANIFEST)
    r.verify(baseline)
    require(not BACKUP.exists(),'Already installed')
    before = {k:fingerprint(r.validate_path(r.PROJECT,k)) for k in sorted(EXISTING|NEW)}
    require({k for k,val in before.items() if val}==EXISTING,'File collision')
    for module,sha in v.BASE.items():
        require(before[ENTRY+'script/sanguo_audio_'+module+'.lua']==sha,module)
    for name in r.MAPS:
        require(before[f'maps/{name}/script/sanguo_audio_battle.lua']==
                'e35244209f2b1ed2213c33e66fe291128bae55848102b73fc2e942bb19d52f06','Battle drift')
    guards = r.guard_files()
    folders, lang, deps = [original(ENTRY+k) for k in TABLES]
    src = r.PROJECT/v.PREFIX
    index, names = load(src/FOLDER), load(src/'zhlanguage.json')
    group = next(row for row in index['f'] if row['items'][2]==v.FOLDER_ID)
    parent, pos, _, _ = group['items']
    require(any(row['items'][2]==parent.split('/')[-1] for row in folders['f']), 'Wrong parent')
    require(not any(row['items'][:2]==[parent,pos] or row['items'][2]==v.FOLDER_ID for row in folders['f']), 'Folder collision')
    require(not any(row['items']==[parent.split('/')[-1],pos] for row in folders['d'].values()),'Position collision')
    folders['f'].append(group)
    changes = {}
    sounds = set(deps['editor_sound']['items'])
    for key in v.IDS.values():
        k = str(key)
        require(k not in folders['d'],'Occupied object')
        folders['d'][k] = index['d'][k]
        rel = f'editor_table/soundall/{k}.json'
        obj = load(src/rel)
        changes[ENTRY+rel] = (src/rel).read_bytes()
        sounds.add(obj['sound_id_list'][0]['sound_id'])
        for field in ('name','description'):
            ref = str(obj[field])
            require(ref not in lang,'Language collision')
            lang[ref] = names[ref]
    deps['editor_sound']['items'] = sorted(sounds)
    for rel,data in zip(TABLES,(folders,lang,deps)):
        changes[ENTRY+rel] = encode(ENTRY+rel,data)
    lua = r.ROOT/'tools/y3_audio'
    voice = (lua/'voices.lua').read_bytes()
    marker = b'return function(A, start, stop)'
    bindings = (src/'script/sanguo_audio_voices.lua').read_bytes().split(marker)[0]
    require(voice.count(marker)==1 and bindings.count(b'] = {')==27,'Missing roster')
    for name in r.MAPS:
        prefix = f'maps/{name}/script/sanguo_audio_'
        changes[prefix+'voices.lua'] = bindings+marker+voice.split(marker)[1]
        changes[prefix+'main.lua'] = (lua/'main.lua').read_bytes().replace(b'@audio_map',name.encode())
        changes[prefix+'battle.lua'] = (lua/'battle.lua').read_bytes()
    changes[ENTRY+'script/sanguo_audio_ui.lua'] = (src/'script/sanguo_audio_ui.lua').read_bytes()
    require(changes.keys()==before.keys(),'Change inventory')
    for rel,data in changes.items():
        out = r.validate_path(STAGE,rel)
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(data)
    doc = dict(before=before,after={k:r.digest(changes[k]) for k in before},guards=guards)
    r.verify(doc,STAGE)
    MANIFEST.write_bytes(json.dumps(doc,ensure_ascii=False,indent=2).encode())
    print(fingerprint(MANIFEST))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command',choices=('stage','apply','verify','restore'))
    parser.add_argument('--receipt')
    args = parser.parse_args()
    header = load(r.PROJECT/'header.project')
    require(header['project_id']==325892266069629093167112916401662219929 and header['entry_map']['name']=='map3','Wrong project')
    if args.command=='stage':
        stage()
    else:
        require(args.receipt and fingerprint(MANIFEST)==args.receipt,'Receipt mismatch')
        doc = load(MANIFEST)
        require(set(doc['before'])==set(doc['after'])==EXISTING|NEW,'Inventory mismatch')
        if args.command=='verify':
            r.verify(doc)
        else:
            if args.command=='apply':
                r.verify(load(v.MANIFEST))
            # These are the same keys already allocated in map3, not new project IDs.
            r.publish(doc,args.command=='restore',stage=STAGE,backup=BACKUP,
                      manifest=MANIFEST,expected_existing=EXISTING,ids={})
