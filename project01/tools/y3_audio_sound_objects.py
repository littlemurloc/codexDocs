"""Upgrade the installed chapter-one media to playable Y3 AudioKeys."""
import argparse
import base64
from copy import deepcopy
import json
import uuid

import y3_audio_release as r
from y3_audio_release import assets, fingerprint, load, require

STAGE = r.ROOT/'tmp/audio-objects/stage'
BACKUP = r.BACKUP.with_name('ProjectMonster02-audio-objects-v2')
MANIFEST = r.ROOT/'deliverables/y3-audio-objects.json'
V1 = '2a92c94d7e2d4bf6d80463bc69d11a86b28382aa45574f33b24d663f9bf0b7fd'
IDS = {code: key+1000 for code,key in assets.IDS.items()}
FOLDER = 'editor/folderinfo/folderinfo_sound_all.json'
FID = base64.b64encode(uuid.uuid5(uuid.NAMESPACE_URL,'Sanguo_Ch01/soundall').bytes).decode().rstrip('=')
TRIGGERS = 'maps/map3/global_trigger/'
RESULT = TRIGGERS+'trigger/UI/通关结算信息.json'
WAVE = TRIGGERS+'function/new/功能执行/处理波次货币奖励.json'
DRAW = TRIGGERS+'function/new/UI/播放安全区抽取演出.json'
BASE = {
    RESULT: '5f5db162efe9f3b33252d8cbecce4ae5421393370d6e49efcca23cb05a59ba3e',
    WAVE: '6c13b30b8f89bb5f406dc28b3953f5b31ffa1adc7c9372adb0739fa2f5b7034e',
    DRAW: 'a04ee572956b5a8baa57f3d684c5d7606502b3643b5d2cc183b48082a29d198c',
}
CUES = {'J01':65, 'J02':65, 'S79':47, 'S22':47, 'S70':43, 'S09':48}
SCRIPTS = ('main','ui','ids')
EXISTING = {r.CAMP,*BASE} | {f'maps/{name}/{rel}' for name in r.MAPS
    for rel in (FOLDER,'zhlanguage.json',*(f'script/sanguo_audio_{s}.lua' for s in SCRIPTS))}
NEW = {f'maps/{name}/editor_table/soundall/{key}.json' for name in r.MAPS for key in IDS.values()}


def encode(rel, doc):
    text = json.dumps(doc,ensure_ascii=not rel.startswith(TRIGGERS),
                      indent=1 if rel.endswith(FOLDER) else 4,separators=(', ',': '))
    return text.replace('\n','\r\n').encode()


def original(rel):
    data = (r.PROJECT/rel).read_bytes()
    doc = json.loads(data)
    require(encode(rel,doc)==data,'Unexpected formatting: '+rel)
    return doc


def check_media():
    installed = r.receipt(V1)['after']
    for code,key in assets.IDS.items():
        rel = f'editor_table/editorsound/{key}.json'
        require(fingerprint(r.STAGE/rel)==installed[rel] and
                load(r.PROJECT/rel)==load(r.STAGE/rel),rel)
        clip = f"custom/sound/{key}." + ('mp3' if code.startswith('M') else 'wav')
        require(fingerprint(r.PROJECT/clip)==installed[clip],clip)
    for rel in (assets.INDEX,*assets.DEPENDENCIES):
        require(fingerprint(r.PROJECT/rel)==installed[rel],rel)
    return installed


def make_objects(name):
    prefix = f'maps/{name}/'
    folders, lang = original(prefix+FOLDER), original(prefix+'zhlanguage.json')
    parent = next(row['items'][2] for row in folders['f']
                  if row['items'][0]=='/2147483647' and row['items'][3]=='自定义')
    path = '/2147483647/'+parent
    positions = [i for p,i,_,_ in (row['items'] for row in folders['f']) if p==path]
    positions += [i for p,i in (row['items'] for row in folders['d'].values()) if p==parent]
    require(not any(row['items'][2]==FID for row in folders['f']), 'Existing audio folder')
    folders['f'].append({'__tuple__':True,'items':[path,max(positions,default=-1)+1,FID,assets.FOLDER]})
    templates = r.PROJECT/'maps/map3/editor_table/soundall'
    music, effect = (load(templates/f'{sid}.json') for sid in (134239990,134261561))
    require(music['group']==0 and effect['group']==1 and music['type']==effect['type']==0,'2D sound templates')
    for i,(code,key) in enumerate(IDS.items()):
        raw_id = assets.IDS[code]
        title = load(r.PROJECT/f'editor_table/editorsound/{raw_id}.json')['name']
        index = 2038200000+2*i
        require(str(index) not in lang and str(index+1) not in lang and str(key) not in folders['d'],title)
        lang[str(index)],lang[str(index+1)] = title, f'{title} | {raw_id}'
        folders['d'][str(key)] = {'__tuple__':True,'items':[FID,i]}
        bgm = code.startswith('M')
        obj = deepcopy(music if bgm else effect)
        fade = 0.65 if bgm else 0
        obj.update(_ref_=key,key=key,uid=str(key),name=index,description=index+1,
                   fade_in_time=fade,fade_out_time=fade,volume=CUES.get(code,100))
        obj['sound_id_list'][0]['sound_id'] = raw_id
        yield prefix+f'editor_table/soundall/{key}.json',obj
    yield prefix+FOLDER,folders
    yield prefix+'zhlanguage.json',lang


def arg(node,*path):
    for i in path:
        node = node['args_list'][i]
    return node


def native_events():
    camp = original(r.CAMP)
    sound = arg(camp['action'][2],1,0,1)
    require(sound['sub_type']=='PLAY_SOUND_FOR_PLAYER' and arg(sound,1,0)==assets.IDS['M01']
            and arg(sound,2,0) is True,'Camp loop')
    arg(sound,1)['args_list'] = [IDS['M01']]
    yield r.CAMP,camp

    unit = load(r.PROJECT/'maps/map3/unit/134221937.json')
    template = arg(unit['trigger_dict']['1330122754']['action'][0],1,0)
    require(template['action_type']=='PLAY_SOUND_FOR_PLAYER' and template['enable']
            and arg(template,1,0)==134261561 and arg(template,2,0) is False,'Unit sound event')
    result, wave, draw = (original(rel) for rel in (RESULT,WAVE,DRAW))
    outcome = result['sub_trigger']['498086070']['action'][0]
    reward = arg(wave['action'][1],1,0,1,6,1,14,1,0)
    count = arg(draw['action'][0],2,3)
    player = arg(draw['action'][0],2,1,0,0,0)
    require(arg(player,0)['items']==['PLAYER','执行玩家','local'],'Draw player')
    for branch,codes in ((outcome,('J01','J02')), (reward,('S79','S22')), (count,('S70','S09'))):
        require(branch['action_type']=='IF_THEN_ELSE' and branch['enable'],'Conditional')
        for side,code in enumerate(codes,1):
            actions = arg(branch,side)['args_list']
            play = deepcopy(template)
            play['element_id'] = 2103010000000000 + IDS[code]
            arg(play,1)['args_list'] = [IDS[code]]
            if branch is reward:
                require(arg(actions[0],0)['sub_type']=='PICKED_PLAYER','Reward recipient')
                play['args_list'][0] = deepcopy(arg(actions[0],0))
            elif branch is count:
                play['args_list'][0] = deepcopy(player)
            actions.insert(0,play)
    yield RESULT,result
    yield WAVE,wave
    yield DRAW,draw


def stage():
    installed = check_media()
    assets.check_ids(r.PROJECT,IDS)
    before = {rel:fingerprint(r.validate_path(r.PROJECT,rel)) for rel in sorted(EXISTING|NEW)}
    for rel in EXISTING-{f'maps/{name}/{p}' for name in r.MAPS for p in (FOLDER,'zhlanguage.json')}:
        require(before[rel]==(BASE.get(rel) or installed[rel]),'Changed: '+rel)
    changes = {rel:encode(rel,doc) for rel,doc in native_events()}
    scripts = {s:(r.ROOT/f'tools/y3_audio/{s}.lua').read_bytes() for s in ('main','ui')}
    scripts['ids'] = r.config(IDS)
    for name in r.MAPS:
        changes.update({rel:encode(rel,doc) for rel,doc in make_objects(name)})
        changes.update({f'maps/{name}/script/sanguo_audio_{s}.lua':data for s,data in scripts.items()})
    require(changes.keys()==before.keys() and not any(before[k] for k in NEW),'Unexpected inventory')
    for rel,data in changes.items():
        path = r.validate_path(STAGE,rel)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    doc = {'before':before,'after':{k:r.digest(changes[k]) for k in before},'guards':r.guard_files()}
    r.verify(doc,STAGE)
    MANIFEST.write_bytes(json.dumps(doc,indent=2,ensure_ascii=False).encode())
    print('Receipt:',fingerprint(MANIFEST))


def publish(doc, restore=False, backup=BACKUP):
    require(set(doc['after'])==set(doc['before'])==EXISTING|NEW,'File inventory')
    r.publish(doc,restore,stage=STAGE,backup=backup,manifest=MANIFEST,expected_existing=EXISTING,ids=IDS)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command',choices=('stage','apply','verify','restore'))
    parser.add_argument('--receipt')
    args = parser.parse_args()
    if args.command=='stage':
        stage()
    else:
        require(args.receipt and fingerprint(MANIFEST)==args.receipt,'Receipt mismatch')
        doc = load(MANIFEST)
        if args.command!='restore':
            check_media()
        if args.command=='verify':
            r.verify(doc)
        else:
            publish(doc,args.command=='restore')
