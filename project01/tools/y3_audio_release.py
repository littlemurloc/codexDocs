"""Assemble and install the reviewed chapter-one audio overlay, with rollback."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import shutil

import y3_audio_assets as assets
from y3_suspend_special import exclusive, idle, replace_locked, require

ROOT, PROJECT, TEMP = assets.ROOT, assets.PROJECT, assets.OUTPUT
STAGE = TEMP / 'stage'
BACKUP = Path.home() / 'Documents/Y3Backups/ProjectMonster02-audio-ch01-v1'
MANIFEST = ROOT / 'deliverables/y3-audio-install.json'
CAMP = 'maps/map3/global_trigger/trigger/关卡初始化内容/关卡3-安全区.json'
MAPS = ('map3', 'EntryMap')
OLD = {
    CAMP: 'f9a8bca7209822523952f84cea804b4ab74302721c80146b95d3403e03e887d1',
    'maps/map3/script/main.lua': 'd5f74959fead29e2f9d2f49729ef28b038e9294e937ee09dd0b8fc3dfdfec3b1',
    'maps/EntryMap/script/main.lua': '410e5d875e478b9cc68b21d2aafd3772962a1887b1e5ad8a624b201b4f8da8ec',
}


def digest(data):
    return sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    return digest(path.read_bytes()) if path.is_file() else None


def validate_path(root, rel):
    path = root / rel
    require(path.resolve() == path and path.is_relative_to(root) and '..' not in path.parts, rel)
    require(not path.exists() or path.is_file() and path.stat().st_nlink == 1, rel)
    return path


def guard_files():
    paths = ['setting.json', 'header.project', 'archive/archive.json', 'archive/archive_storage.json',
             'maps/map3/globaltriggervariable.json', 'maps/map3/customevent.json']
    paths += ['maps/map3/' + key for key in load(ROOT/'deliverables/y3-special-suspension.json')['after']]
    for name in MAPS:
        paths += [f'maps/{name}/tables/{table}.json' for table in
                  ('单位技能配置表', '关卡怪物部署表-关卡1-出怪表', '波次货币奖励表')]
    return {k: digest((PROJECT/k).read_bytes()) for k in paths}


def config(sound_ids=None):
    ids = load(TEMP/'ids.json')
    require(ids == assets.IDS, 'Resource ID drift')
    expected = None
    for name in MAPS:
        for table, col in [('关卡怪物部署表-关卡1-出怪表', 1), ('波次货币奖励表', 2)]:
            rows = load(PROJECT/f'maps/{name}/tables/{table}.json')['table_data']['data'][2:]
            pairs = [(int(r[col]), int(r[col+1])) for r in rows]
            if expected is None:
                expected = sorted(pairs)
            require(sorted(pairs) == expected, table)
    waves = [max(w for d,w in expected if d==key) for key in range(1,16)]
    require(expected == [(d,w) for d,n in enumerate(waves,1) for w in range(1,n+1)], 'Wave gap')
    lines = ['-- Generated from the resource index and verified wave tables.',
             'return {', '    waves = {' + ', '.join(map(str,waves)) + '},', '    ids = {']
    lines.extend(f'        {k} = {v},' for k,v in (sound_ids or ids).items())
    return ('\n'.join(lines + ['    },','}', ''])).encode()


def stage():
    before = load(TEMP/'assets_before.json')
    require(len(before) == 589 and {k for k,v in before.items() if v} == set(assets.SHARED), 'Asset paths')
    before.update(OLD)
    for k,v in before.items():
        require(fingerprint(validate_path(PROJECT,k)) == v, 'Drift: '+k)
    original = (PROJECT/CAMP).read_bytes()
    doc = json.loads(original)
    play = doc['action'][2]['args_list'][1]['args_list'][0]['args_list'][1]
    require(play['sub_type']=='PLAY_SOUND_FOR_PLAYER' and play['args_list'][2]['args_list']==[True], CAMP)
    sound = play['args_list'][1]
    require(sound == {'arg_type':100084,'args_list':[134239990],'sub_type':1}, 'Changed camp cue')
    sound['args_list'][0] = assets.IDS['M01']
    raw = original.replace(b'134239990', str(assets.IDS['M01']).encode())
    require(json.loads(raw)==doc, 'Camp edit not isolated')
    changes = {CAMP:raw}
    scripts = {'ids':config()}
    for module in ('main','ui','battle'):
        scripts[module] = (ROOT/f'tools/y3_audio/{module}.lua').read_bytes()
    for name in MAPS:
        prefix = f'maps/{name}/script/'
        for module, data in scripts.items():
            key = prefix+'sanguo_audio_'+module+'.lua'
            require(not (PROJECT/key).exists(), key)
            before[key] = None
            changes[key] = data
        key = prefix+'main.lua'
        orig = (PROJECT/key).read_bytes()
        marker = b'---require your logic here---\r\n'
        require(orig.startswith(marker), key)
        hook = (b"local ok_audio, audio_err = pcall(require, 'sanguo_audio_main')\r\n"
                b"if not ok_audio then print('[SanguoAudio] ' .. tostring(audio_err)) end\r\n")
        changes[key] = orig.replace(marker,marker+hook,1)
    for rel,data in changes.items():
        path = validate_path(STAGE,rel)
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
    after = {k:digest(validate_path(STAGE,k).read_bytes()) for k in before}
    manifest = {'before':before,'after':after,'guards':guard_files()}
    MANIFEST.write_bytes(json.dumps(manifest,indent=2,ensure_ascii=False).encode())
    print(len(after), 'files. Receipt:', fingerprint(MANIFEST))


def receipt(key):
    require(fingerprint(MANIFEST) == key, 'Manifest drift')
    doc = load(MANIFEST)
    require(doc['before'].keys()==doc['after'].keys() and len(doc['after'])==600, 'File inventory')
    return doc


def verify(doc,root=None):
    root = PROJECT if root is None else root
    for k,v in doc['after'].items():
        require(fingerprint(validate_path(root,k))==v,'Payload mismatch: '+k)
    print('Verified',len(doc['after']),root)


def publish(doc,restore=False, *, stage=None, backup=None, manifest=None,
            expected_existing=None, ids=assets.IDS):
    stage, backup, manifest = stage or STAGE, backup or BACKUP, manifest or MANIFEST
    before,after = doc['before'],doc['after']
    existing=[k for k,v in before.items() if v]
    new_files=[k for k,v in before.items() if not v]
    require(set(existing)==(expected_existing or set(assets.SHARED)|set(OLD)),'Unexpected overwrite')
    idle()
    if restore:
        verify(doc)
        require(fingerprint(backup/manifest.name)==fingerprint(manifest),'Backup receipt')
    else:
        verify(doc,stage)
        assets.check_ids(PROJECT,ids)
        require(not backup.exists(), 'Backup exists')
        require(guard_files()==doc['guards'],'Changed protected files')
    source = backup if restore else stage
    target = before if restore else after
    with ExitStack() as stack:
        streams, original, payload = {}, {}, {}
        for k in existing:
            path = validate_path(PROJECT,k)
            streams[k] = stack.enter_context(exclusive(path))
            original[k]=streams[k].read()
            require(digest(original[k])==(after if restore else before)[k], 'Concurrent change: '+k)
            payload[k]=validate_path(source,k).read_bytes()
            require(digest(payload[k])==target[k], 'Payload drift: '+k)
        if not restore:
            backup.mkdir(parents=True)
            for k,data in original.items():
                p=validate_path(backup,k)
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:
                    f.write(data)
                require(fingerprint(p)==before[k],'Backup failed: '+k)
            shutil.copyfile(manifest,backup/manifest.name)
        idle()
        written,created=[],[]
        try:
            if not restore:
                for k in new_files:
                    p=validate_path(PROJECT,k)
                    p.parent.mkdir(parents=True,exist_ok=True)
                    with p.open('xb') as f:
                        created.append(k)
                        f.write(validate_path(stage,k).read_bytes())
                    require(fingerprint(p)==after[k],'New file drift: '+k)
                require(guard_files()==doc['guards'],'Protected files changed during install')
            for k in existing:
                written.append(k)
                replace_locked(streams[k],payload[k])
        except BaseException:
            for k in reversed(written):
                replace_locked(streams[k],original[k])
            for k in created:
                p=validate_path(PROJECT,k)
                if fingerprint(p)==after[k]:p.unlink()
            raise
    if restore:
        for k in new_files:
            p=validate_path(PROJECT,k)
            require(fingerprint(p)==after[k],'Preserving edited asset: '+k)
            p.unlink()
        require(all(fingerprint(PROJECT/k)==v for k,v in before.items()),'Restore incomplete')
    else:
        verify(doc)
        require(guard_files()==doc['guards'],'Protected file drift')
    print('Recovered' if restore else 'Installed',len(new_files),'new;',len(existing),'existing. Backup:',backup)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=('stage','apply','verify','restore'))
    parser.add_argument('--receipt')
    args=parser.parse_args()
    if args.command=='stage':
        stage()
    elif args.command=='verify':
        verify(receipt(args.receipt))
    else:
        publish(receipt(args.receipt),args.command=='restore')
