"""Scoped native camp VO and troop material icon migration."""
import argparse
import json
import uuid
from contextlib import ExitStack

import y3_audio_release as r
import y3_safezone_skin_switch as e
from y3_suspend_special import idle, exclusive, replace_locked, require

BASE = 'maps/map3/'
UI = BASE+'global_trigger/trigger/UI/安全区主界面.json'
DIR = BASE+'global_trigger/function/new/UI/'
INDEX = DIR+'index.txt'
NAME = '播放安全区武将原声'
FUNC = DIR+NAME+'.json'
FID = uuid.uuid5(uuid.NAMESPACE_URL,'project01/camp/voice/v1').hex
TID = 2101287200
DRAW = DIR+'播放安全区抽取演出.json'
STAGE = r.ROOT/'tmp/camp-feedback/stage'
BACKUP = r.ROOT/'backups/ProjectMonster02-camp-feedback-v1'
RECEIPT = r.ROOT/'deliverables/y3-camp-feedback.json'
ICONS = {'attack_phy':134253572, 'hp_max':134242906}
BUSY = '安全区原声_播放中'
SERIAL = '安全区抽取演出_序号'
MODE = '安全区抽取演出_待收尾'
ROWS = BASE+'tables/队伍小兵清单.json'
HEROES = BASE+'tables/仆从列表.json'
ITEMS = [134254665,134250506,134226636,134243599,134269273,134242901,134249971,
         134269323,134228695,134281469,134273408,134257576,134239953,134261212,134267075]


def item(key):
    return BASE+f'editor_table/editoritem/{key}.json'


def encode(rel, doc):
    data = json.dumps(doc, ensure_ascii='/editoritem/' in rel, indent=4, separators=(', ',': '))
    if '/editoritem/' in rel and b'\r\n' not in (r.PROJECT/rel).read_bytes():
        return data.encode()
    return data.replace('\n','\r\n').encode()


def timer(n, delay, *actions):
    return n.act('RUN_ONCE_TIMER_NO_SAVE', e.lit(100000,delay),e.ex(100022,1,*actions),
                 local_var=e.tup({},{}))


def make_voice(draw, rows):
    e.FIDS[NAME] = FID
    fn = e.function(draw,NAME,TID,[('PLAYER','执行玩家'),('INTEGER','武将行号')],
                    '按仆从列表行号播放官方上阵语音。仅用于主动点将和招募亮相。')
    n = e.Nodes(TID)
    player = e.ref('PLAYER','执行玩家')
    row = e.ref('INTEGER','武将行号')
    fn['action'].append(n.branch([n.cond('HAS_KV_ANY',player,e.text(BUSY))],[],
                                 [n.put(player,BUSY,e.integer(0))]))
    plays = []
    for index, unit, name, *_ in rows:
        key = 134302000+int(index)
        for m in r.MAPS:
            root = r.PROJECT/'maps'/m
            script = (root/'script/sanguo_audio_voices.lua').read_text('utf8')
            require(f'[{unit}] = {{{key},' in script, name)
            obj = r.load(root/f'editor_table/soundall/{key}.json')
            require(obj['key']==key and 0<obj['total_time']<5,name)
        play = n.act('PLAY_SOUND_FOR_PLAYER',player,e.lit(100084,key),e.boolean(False),
                     op_arg=[None]*3,op_arg_enable=[False]*3)
        release = timer(n,round(obj['total_time']+0.15,3),n.put(player,BUSY,e.integer(0)))
        plays.append(n.branch([n.cmp(row,'==',e.integer(int(index)))],
                              [n.put(player,BUSY,e.integer(1)),play,release]))
    fn['action'].append(n.branch([n.cmp(e.kv(player,BUSY),'==',e.integer(0))],plays))
    return fn


def hook(ui):
    sub = ui['sub_trigger']
    n = e.Nodes(TID+1)
    p = e.ex(100025,'TRIGGER_PLAYER')
    detail = sub['1868464650']['action']
    call = detail[0]['args_list'][0]
    require(call['sub_type']=='333716fae0695723825b7e84cb1bd711' and len(detail)==1,'Detail handler')
    detail.append(n.call(FID,p,call['args_list'][1]))
    select = sub['117711631']['action'][0]['args_list'][1]['args_list']
    leader = select[0]['args_list'][1]
    require(leader['sub_type']=='ee95908c993011f1a6b00fea6c511829' and leader['call_rt_index']==1,'Formation lookup')
    # Same lookup as the accepted selection, but return the save row instead of the unit key.
    select.insert(1,n.call(FID,p,e.foreign(leader['sub_type'],100002,*leader['args_list'],index=0)))
    for trigger,count in [('1415479820',1),('1549697549',10)]:
        success = sub[trigger]['action'][1]['args_list'][1]['args_list']
        draw = success[-1]['args_list'][0]
        require(draw['sub_type']=='21952383b1c153c0805fc6a9fe318a8e'
                and draw['args_list'][1:]==[e.integer(1),e.integer(count)],'Draw handler')
        # Capture the actual winner and serial before the event context expires.
        variables = sub[trigger]['var_data']
        require('亮相行号' in variables[0]['INTEGER'],'Winner')
        player = e.declare(sub[trigger],'PLAYER','原声玩家')
        serial = e.declare(sub[trigger],'INTEGER','原声序号')
        row = e.ref('INTEGER','亮相行号')
        success.extend([n.set(player,p),n.set(serial,e.kv(player,SERIAL)),
                        timer(n,1.30,n.branch([n.cmp(e.kv(player,SERIAL),'==',serial),
                                               n.cmp(e.kv(player,MODE),'==',e.integer(1))],
                                              [n.call(FID,player,row)]))])


def guards():
    keys = (set(r.guard_files())-{UI})|{ROWS,HEROES,DRAW,BASE+'cloudresdependence.json'}
    return {k:r.fingerprint(r.PROJECT/k) for k in sorted(keys)}


def stage():
    before = {k:r.fingerprint(r.validate_path(r.PROJECT,k)) for k in [FUNC,INDEX,UI,*map(item,ITEMS)]}
    require(before[UI]=='520e443a8fde5af2963c4380a7274fee59a08ef3d82fa3106f3971834739d928','Camp changed')
    require(not before[FUNC] and not BACKUP.exists(),'Already installed')
    doc = dict(before=before,guards=guards())
    data = {k:r.load(r.PROJECT/k) for k in before if k!=FUNC}
    for k,d in data.items():
        require(r.digest(encode(k,d))==before[k],k)
    rows = r.load(r.PROJECT/HEROES)['table_data']['data'][2:]
    require(len(rows)==27 and {int(x[0]) for x in rows}==set(range(1,28)),'Roster')
    data[FUNC] = make_voice(r.load(r.PROJECT/DRAW),rows)
    idx = data[INDEX]
    require(NAME+'.json' not in idx,'Index collision')
    idx[NAME+'.json'] = max(idx.values())+1
    hook(data[UI])
    deps = r.load(r.PROJECT/(BASE+'cloudresdependence.json'))['editor_icon']['items']
    troop = r.load(r.PROJECT/ROWS)['table_data']['data'][7:]
    require([row[4] for row in troop]==ITEMS,'Troop table changed')
    for row in troop:
        obj = data[item(row[4])]
        require(row[1]=='子' and obj['key']==row[4] and obj['icon'] in (130821,130823,130826,130837,130839,130842),'Item changed')
        icon = ICONS[row[8]]
        require(icon in deps and (r.PROJECT/f'editor_table/editoricon/{icon}.json').is_file(),'Missing icon')
        obj['icon'] = icon
    for k,d in data.items():
        dest = r.validate_path(STAGE,k)
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(encode(k,d))
    doc['after'] = {k:r.fingerprint(STAGE/k) for k in before}
    RECEIPT.write_bytes(json.dumps(doc,ensure_ascii=False,indent=2).encode())
    print(r.fingerprint(RECEIPT))


def apply(receipt):
    require(receipt==r.fingerprint(RECEIPT),'Wrong receipt')
    doc = r.load(RECEIPT)
    require(set(doc['after'])==set(doc['before'])=={UI,INDEX,FUNC,*map(item,ITEMS)},'Inventory')
    idle()
    require(not list((r.PROJECT/'lock').glob('*.lock')),'Editor lock')
    r.verify(doc,STAGE)
    with ExitStack() as locks:
        streams, old = {}, {}
        for k,sha in doc['before'].items():
            if k==FUNC:
                continue
            streams[k] = locks.enter_context(exclusive(r.validate_path(r.PROJECT,k)))
            old[k] = streams[k].read()
            require(r.digest(old[k])==sha,k)
        require(BACKUP.resolve()==BACKUP,'Backup path')
        BACKUP.mkdir(parents=True)
        for k,raw in {**old,RECEIPT.name:RECEIPT.read_bytes()}.items():
            path = r.validate_path(BACKUP,k)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as out:
                out.write(raw)
            require(path.read_bytes()==raw,k)
        idle()
        require(not list((r.PROJECT/'lock').glob('*.lock')),'Editor lock')
        require(all(r.fingerprint(r.PROJECT/k)==sha for k,sha in doc['guards'].items()),
                'Protected file changed')
        fn = r.validate_path(r.PROJECT,FUNC)
        written = []
        created = False
        try:
            for k,sha in doc['after'].items():
                raw = r.validate_path(STAGE,k).read_bytes()
                require(r.digest(raw)==sha,k)
                if k==FUNC:
                    with fn.open('xb') as f:
                        created = True
                        f.write(raw)
                else:
                    written.append(k)
                    replace_locked(streams[k],raw)
        except BaseException:
            for k in reversed(written):
                replace_locked(streams[k],old[k])
            if created and r.fingerprint(fn)==doc['after'][FUNC]:
                fn.unlink()
            raise
    r.verify(doc)
    require(guards()==doc['guards'],'Guard drift')


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('command',choices=['stage','apply','verify'])
    ap.add_argument('--receipt')
    args = ap.parse_args()
    header = r.load(r.PROJECT/'header.project')
    require(header['project_id']==325892266069629093167112916401662219929 and header['entry_map']['name']=='map3','Wrong project')
    if args.command=='stage':
        stage()
    elif args.command=='apply':
        apply(args.receipt)
    else:
        r.verify(r.load(RECEIPT))
