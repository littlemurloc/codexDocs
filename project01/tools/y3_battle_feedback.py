"""ProjectMonster02, first gameplay feedback batch. Only 'apply' writes the map."""
import sys, json, uuid, re, os, zipfile
from copy import deepcopy
from contextlib import ExitStack
from pathlib import Path
from datetime import datetime
from collections import Counter
from hashlib import sha256
import y3_safezone_skin_switch as e
from y3_safezone_skin_switch import ex, lit, text, integer, boolean, tup, foreign, walk, ref
from y3_suspend_special import idle, exclusive, replace_locked, require

ROOT = Path(__file__).resolve().parents[1]
PROJECT = e.PROJECT
M = PROJECT/'maps/map3'
WORK = ROOT/'tmp'/'feedback-battle-v1'
STAGE = WORK/'stage'
FN = 'global_trigger/function/new/UI/'
TR = 'global_trigger/trigger/'
U1,U3,U4 = [TR+f'关卡初始化内容/universe0{i}.json' for i in (1,3,4)]
INIT = TR+'New trigger.json'
CYCLE = 'global_trigger/function/new/功能执行/根据拥有技能赋予能力循环机制.json'
SETUP = 'global_trigger/function/new/功能执行/单位赋值和技能.json'
HUD,SCENE,PICK = ('ui/'+s+'.json' for s in ('GameHUD','SceneUI','prefab/伙伴选择面板'))
INDEX = FN+'index.txt'
FACTION,PRICE,LEVEL = '返回武将所属阵营','刷新三选一入口消耗','刷新战场武将等级'
NAMES = [FACTION,PRICE,LEVEL]
BASE = 2101294100
LEVEL_EVENT = BASE+4
NEW = {FN+n+'.json' for n in NAMES}
OLD = {HUD,SCENE,PICK,U1,U3,U4,INIT,CYCLE,SETUP,INDEX}
GROUP = ex(100027,14,tup('PLAYER_GROUP','playerList'))
ROSTER = '仆从列表'
HERO,BOND,GEAR = '仆从卡池等级表','实验羁绊卡牌_货币试验','局内装备池配置表'
RES = ['局内金币','局内木材','局内徽章']
KEYS = ['招募武将','军略','装备补给']
CARDS = '64398572-be74-4605-b834-81d525bc2045'
FAC = ['魏国','蜀国','吴国','群雄']
def uid(k): return str(uuid.uuid5(uuid.NAMESPACE_URL,'project01/battle-feedback/v1/'+k))
for name in NAMES: e.FIDS[name] = uid(name).replace('-','')
e.TYPES.update(FLOAT=(100000,2,0.0), UNIT_ENTITY=(100006,11,0))
def sha(b): return sha256(b).hexdigest()
def args(x): return x['args_list']
def at(x,*indices):
    for i in indices: x=args(x)[i]
    return x
def one(items):
    a,=items
    return a
def named(x,name): return one(i for i in walk(x) if i.get('name')==name)
def sub(d,key):return one(s for s in d['sub_trigger'].values() if s['trigger_name']==key)
def f(v):return lit(100000,v)
def ui(key):return lit(100070,key)
def player_var(kind,key,p):
    index=foreign('9384d061198e11ef967be8c829c05699',100002,p)
    return ex(*e.TYPES[kind][:2],tup(kind,key),index)
def check_bool(n,value,flag=True):return n.cmp(value,'==',boolean(flag),'BOOL_COMPARE')
def section(n,title,body):
    return n.act('STORAGE_BOX',ex(100021,1),ex(100022,1,*body),ex(100022,1),text(title))
def make(template,name,params,comment,returns=None):
    tid=BASE+1+NAMES.index(name)
    doc=e.function(template,name,tid,params,comment,returns)
    return doc,e.Nodes(tid)

def build_faction(template):
    d,n=make(template,FACTION,[('UNIT_NAME','武将类型')],'取物编单位标签，供招募与收藏共用。未标记的单位显示未分类。','STRING')
    hero=ref('UNIT_NAME','武将类型')
    d['action']=[n.branch([n.cond('UNIT_HAS_TAG',hero,text(label))],[n.act(400342,text(label))]) for label in FAC]
    d['action'].append(n.act(400342,text('未分类')))
    return d

def hero_cards(u4,prefab):
    rows=named(prefab,'人物选择')['children']
    require(len(rows)==3,'Unexpected choice count')
    for row in rows:
        # Keep the original card node, key and order. Reuse the matching name ribbon.
        badge=named(row,'阵营')
        ribbon=named(row,'name_bg')
        badge.update(image=ribbon['image'],is_scale9_enable=False,swallow_touches=False)
        e.place(badge,199,379,92,42,250,416.67)
        label=deepcopy(named(ribbon,'昵称'))
        label.update(name='所属阵营',prefab_sub_key=uid(row['name']+'/所属阵营'),text=tup('',False),
                     font=tup('HKSongW9',19),font_color=tup(255,233,174,255),border=True,
                     text_border_width=1,label_effect=tup(False,False,False,False,True,False),
                     swallow_touches=False)
        require(not badge['children'],'Badge has children')
        badge['children'].append(e.place(label,46,20,84,30,92,42))
    source=sub(u4,'子触发器_261')
    hits=[x for x in walk(source) if x.get('action_type')=='SET_UI_COMP_IMAGE_NEW'
          and args(x)[1].get('sub_type')=='GET_UI_COMP_BY_PATH' and args(at(x,1,2))==['阵营']]
    require(len(hits)==2,'Both recruitment paths required')
    for x in hits:
        require(at(x,2)['sub_type']=='22098697996f11f08da329cb2de00b21' and args(at(x,2,0,2))==['职业类型'],'Legacy mapping drift')
        unit=at(x,2,0,1,0)
        require(unit['arg_type']==100116,'Unit type expected')
        x['action_type']='SET_UI_COMP_TEXT'
        args(at(x,1))[2]=text('阵营.所属阵营')
        args(x)[2]=foreign(e.FIDS[FACTION],100003,unit)

def build_level(template):
    d,n=make(template,LEVEL,[('UNIT_ENTITY','武将单位')],'仅在队长面板重建或单位升级时刷新，局内等级与收藏星级独立。')
    u=ref('UNIT_ENTITY','武将单位')
    owner=ex(100025,'OWNER_PLAYER',u)
    panel=ex(100236,'GET_SCENE_UI_KV',u,text('循环机制面板'))
    tag=ex(100070,'GET_UI_COMP_IN_SCENE_UI',panel,text('特殊能力循环机制面板.武将等级'))
    write=n.act('SET_UI_COMP_TEXT',owner,tag,e.join('Lv.',e.intstr(ex(100002,'GET_UNIT_LEVEL',u))))
    d['action']=[n.branch([n.exists(u)],[n.branch([
        n.cond('UNIT_HAS_TAG',u,text('仆从伙伴')), n.cond('ROLE_IN_GROUP',owner,GROUP),
        n.cond('HAS_KV_ANY',u,text('循环机制面板'))],[write])])]
    return d

def level_view(u4,cycle,scene,setup):
    root=one(c for c in scene['children'] if c['uid']=='c0a4e388-ade6-4717-9013-fce8ccd5a402')
    # Keep a single scene root, with independent level and energy children.
    entry=one(root['children'])
    require(one(entry['children'])['name']=='bg','Unexpected scene structure')
    label=deepcopy(named(root,'名称'))
    label.update(name='武将等级',uid=uid('level'),language_key=uid('level'),alignment=tup(2,8),
                 text=tup('',False),font=tup('HKHeiW12',13),font_color=tup(255,223,143,255),
                 swallow_touches=False)
    entry['children'].append(e.place(label,24,-12,86,20,*entry['size']['items']))
    for src,count in [(cycle,2),(setup,1)]:
        toggles=[at(x,2) for x in walk(src) if x.get('action_type')=='SET_UI_COMP_VISIBLE'
                 and at(x,2).get('sub_type')=='GET_UI_COMP_IN_SCENE_UI'
                 and args(at(x,2,1))==['特殊能力循环机制面板']]
        require(len(toggles)==count,'Energy visibility drift')
        for control in toggles:args(control)[1]=text('特殊能力循环机制面板.bg')
    body=args(at(cycle['action'][0],1,1,1))
    require(len(body)==2 and body[1]['action_type']=='SET_UI_COMP_VISIBLE' and '循环机制面板' in str(body[1]),'Scene reset hook')
    n=e.Nodes(BASE+5)
    body.append(n.call(LEVEL,ref('UNIT_ENTITY','执行单位')))
    args(at(setup['action'][5],1,0,1)).append(n.call(LEVEL,ref('UNIT_ENTITY','被赋值的单位')))
    n=e.Nodes(LEVEL_EVENT)
    event=n.node('event_type','GENERIC_UNIT_EVENT',ex(100008,'GENERIC_UNIT_EVENT','ET_UPGRADE_UNIT'))
    listener=deepcopy(sub(u4,'子触发器_272'))
    listener.update(trigger_name='武将升级时刷新场上等级',trigger_id=LEVEL_EVENT,enabled=True,call_enabled=True,
                    event=[event],condition=[],action=[n.call(LEVEL,ex(100006,'GET_UNIT_FROM_EVENT'))],
                    var_data=[{},{},[]],p_trigger_id=u4['trigger_id'],valid=True)
    require(str(LEVEL_EVENT) not in u4['sub_trigger'],'Duplicate listener')
    u4['sub_trigger'][str(LEVEL_EVENT)]=listener
    box=u4['action'][2]
    require(box['enable'] and args(at(box,3))==['局内英雄队长召唤'],'Registration container')
    args(at(box,1)).append(LEVEL_EVENT)

def remove_reopen(u1,u3,init):
    seed=init['action'][1]
    require(seed['action_type']=='SET_RANDOM_SEED' and args(at(seed,0))==[101] and seed['enable'],'Fixed seed drift')
    seed['enable']=False
    phase=sub(u1,'阶段判定')
    block=at(phase['action'][1],1,0,1,8)
    opener=at(block,1,0)
    require(args(at(opener,3))==['开启军略卡牌3选1'] and len(args(at(block,1)))==1,'Phase opener')
    require(args(at(opener,1,0,1,0,0))==[1691204224],'Different event')
    # Preserve mirror branch and all unrelated preparation actions.
    # An offer left open in battle must not appear over the next preparation screen.
    n=e.Nodes(BASE+7)
    args(at(block,1))[:]=[n.act('SET_UI_COMP_VISIBLE',GROUP,boolean(False),ui(CARDS))]
    buy=args(at(sub(u3,'子触发器_249')['action'][0],1))
    require(buy[-1]['action_type']=='SEND_CUSTOM_EVENT' and args(at(buy[-1],0))==[1691204224] and
            buy[-2]['action_type']=='SET_UI_COMP_VISIBLE' and args(at(buy[-2],1))==[False] and args(at(buy[-2],2))==[CARDS],'Success exit changed')
    buy.pop()

def price_view(hud,resources):
    bar=named(hud,'战斗三选一快捷入口')
    for name,res in zip(KEYS,RES):
        b=named(bar,name)
        require(b['size']['items']==[96,96],'Unexpected HUD button size')
        icon=named(b,name+'图标')
        caption=named(b,name+'键位')
        e.place(icon,48,68,26,26,96,96)
        e.place(caption,48,46,74,18,96,96)
        currency,price=deepcopy(icon),deepcopy(caption)
        currency.update(uid=uid(name+'货币'),name=name+'货币',image=resources[res]['icon_id'],swallow_touches=False)
        price.update(uid=uid(name+'消耗'),name=name+'消耗',text=tup('',False),font=tup('HKHeiW12',13),
                     swallow_touches=False,text_border_width=1)
        b['children'].extend([e.place(currency,28,26,16,16,96,96),e.place(price,58,26,42,18,96,96)])

def build_price(template,resources,tables):
    d,n=make(template,PRICE,[('PLAYER','执行玩家')],'按已有报价及折扣显示消耗。仅预览，不抽卡、不扣款、不占用优惠。')
    p=ref('PLAYER','执行玩家')
    def col(kind,table,row,key):
        return ex(e.TYPES[kind][0],'GET_'+kind+'_TABLE_VAR_ND',lit(100011,tables[table]['tid']),row,text(key))
    def local(name):return e.declare(d,'FLOAT',name)
    gold,wood,medal=map(local,['武将金币','军略木材','装备徽章'])
    var=lambda k,s:player_var(k,s,p)
    pool=var('INTEGER','局内-仆从召唤随机池等级')
    price=foreign('96957f5ece185b15bb589f4f81d28f9b',100000,p,col('FLOAT',HERO,pool,'刷新消耗'))
    pending=n.cmp(var('INTEGER','首将招募_报价状态'),'>',integer(0))
    quoted=n.set(gold,var('FLOAT','首将招募_报价徽章'))
    def valid():return [n.cmp(pool,'>=',integer(1)),n.cmp(pool,'<=',integer(len(tables[HERO]['table_data']['data'])-2))]
    purchase=n.branch([pending],[quoted],[n.branch(valid(),[n.set(gold,price)])])
    standard=[check_bool(n,ex(100001,'VARIABLE',tup('BOOLEAN','局内招募_正式关卡'))),
              check_bool(n,ex(100001,'VARIABLE',tup('BOOLEAN','镜像挑战模式')),False)]
    legacy=[n.branch(valid(),[n.set(gold,col('FLOAT',HERO,pool,'刷新消耗'))])]
    offer=[n.set(gold,f(-1.0)),n.branch(standard,[n.branch([check_bool(n,var('BOOLEAN','首将招募_已入队'))],[purchase],[n.set(gold,f(0.0))])],legacy)]
    # The live 45-card and 40-item pools are homogeneous. Check that invariant before publishing.
    first=integer(int(tables[BOND]['table_data']['data'][2][0]))
    amount=foreign('3787f195c031526a82a62f5cfd873b83',100000,p,col('INTEGER',BOND,first,'价格'),col('STRING',BOND,first,'升级机制'))
    equipment=e.kv(p,'装备报价ID_1')
    default=integer(int(tables[GEAR]['table_data']['data'][2][0]))
    gear=lambda row:col('FLOAT',GEAR,row,'徽章价格')
    offer2=[n.branch([check_bool(n,ex(100001,'VARIABLE',tup('BOOLEAN','镜像挑战模式')))],
                    [n.set(wood,f(-1.0))],[n.set(wood,amount)])]
    offer3=[n.branch([n.cmp(equipment,'>',integer(0))],[n.set(medal,gear(equipment))],[n.set(medal,gear(default))])]
    for name,res,value,ops in zip(KEYS,RES,[gold,wood,medal],[offer,offer2,offer3]):
        balance=ex(100000,'GET_ROLE_RES',p,lit(100037,resources[res]['key']))
        if name==KEYS[0]:
            # The legacy recruit button charges badges. Mirror mode never uses the PVE gold quote.
            legacy_key=resources[RES[2]]
            available=local('招募货币余额')
            def resource_icon(currency):
                return n.act('SET_UI_COMP_IMAGE_NEW',p,ui(uid(name+'货币')),lit(100115,currency['icon_id']))
            valid_mode=[check_bool(n,ex(100001,'VARIABLE',tup('BOOLEAN','局内招募_正式关卡'))),
                        check_bool(n,ex(100001,'VARIABLE',tup('BOOLEAN','镜像挑战模式')),False)]
            ops.append(n.branch(valid_mode,[resource_icon(resources[res]),n.set(available,balance)],
                                [resource_icon(legacy_key),n.set(available,ex(100000,'GET_ROLE_RES',p,lit(100037,legacy_key['key'])))]))
            balance=available
        label=uid(name+'消耗')
        def color(*rgb):return n.act('SET_UI_COMP_FONT_COLOR_NORM',p,ui(label),*map(f,(*rgb,100)))
        number=e.intstr(ex(100002,'F2I',value))
        paid=[n.label(p,label,number),n.branch([n.cmp(balance,'<',value)],[color(255,104,86)],[color(255,232,168)])]
        ops.append(n.branch([n.cmp(value,'<',f(0.0))],[n.label(p,label,'—'),color(195,191,181)],[
            n.branch([n.cmp(value,'==',f(0.0))],[n.label(p,label,'免费'),color(157,237,139)],paid)]))
        d['action'].append(section(n,name+' · '+res,ops))
    return d

def bind_price(u1):
    pulse=sub(u1,'每秒显示波次星级奖励')
    loop=at(pulse['action'][0],1,0)
    require(loop['action_type']=='PICK_PLAYER_DO_ACTION' and '0fa922a0' in str(loop),'HUD pulse')
    args(at(loop,1)).append(e.Nodes(BASE+6).call(PRICE,ex(100025,'PICKED_PLAYER')))

def encode(path,d):
    ascii_only=path.startswith('ui/')
    raw=json.dumps(d,ensure_ascii=ascii_only,indent=4,separators=(', ',': ')).encode()
    if path in NEW or b'\r\n' in (M/path).read_bytes():
        raw=raw.replace(b'\n',b'\r\n')
    return raw

def build():
    before={k:(M/k).read_bytes() for k in OLD}
    docs={k:json.loads(v) for k,v in before.items()}
    require(all(encode(k,docs[k])==v for k,v in before.items()),'Unexpected input serialization')
    require(all(not (M/k).exists() for k in NEW),'Already installed')
    guards={}
    def guard(path):
        raw=path.read_bytes()
        guards[path.relative_to(PROJECT).as_posix()]=sha(raw)
        return json.loads(raw)
    require(guard(PROJECT/'header.project')['project_id']==325892266069629093167112916401662219929,'Project')
    resources={pair['items'][1]['name']:pair['items'][1] for pair in guard(PROJECT/'campinfo.json')['role_res_types']}
    require([resources[name]['key'] for name in RES]==['OGgJIytDEfC5bJeSrLCpxb','QhneWCtDEfCIrpeSrLCpxa','Qm2JsytDEfCke5eSrLCpxQ'],'Currency drift')
    tables={k:guard(M/'tables'/(k+'.json')) for k in [HERO,BOND,GEAR,ROSTER]}
    r=lambda k:tables[k]['table_data']['data'][2:]
    require(all(int(row[0])==int(row[1])==i for i,row in enumerate(r(HERO),1)),'Pool key/level mismatch')
    require(len({(row[2],row[11]) for row in r(BOND)})==1 and r(BOND)[0][2]=='实验羁绊','Variable card prices require a range')
    require(len({row[6] for row in r(GEAR)})==1,'Variable equipment prices require a range')
    for row in r(ROSTER):
        tags=guard(M/'editor_table/editorunit'/(str(row[1])+'.json'))['tags']['items']
        require(len(set(tags)&set(FAC))==1 and '仆从伙伴' in tags,row[2])
    for name in ['13_返回羁绊牌实际金币价格','14_返回英雄招募折后徽章','刷新装备三张报价','判断是否符合购买军略卡牌条件','作弊']:
        guard(one((M/'global_trigger').rglob(name+'.json')))
    template=guard(M/FN/'刷新安全区武将选择.json')
    price_view(docs[HUD],resources)
    hero_cards(docs[U4],docs[PICK])
    level_view(docs[U4],docs[CYCLE],docs[SCENE],docs[SETUP])
    remove_reopen(docs[U1],docs[U3],docs[INIT])
    bind_price(docs[U1])
    for d in (build_faction(template),build_price(template,resources,tables),build_level(template)):
        file=d['func_name']+'.json'
        require(file not in docs[INDEX],file)
        docs[INDEX][file]=max(docs[INDEX].values())+1
        docs[FN+file]=d
    after={k:encode(k,v) for k,v in docs.items()}
    require(set(after)==OLD|NEW and all(before[k]!=after[k] for k in OLD),'Scope')
    ids=set()
    funcs=set()
    for path in (M/'global_trigger').rglob('*.json'):
        raw=path.read_text('utf8')
        ids.update(int(i) for i in re.findall(r'"trigger_id"\s*:\s*(\d+)',raw))
        funcs.update(re.findall(r'"func_id"\s*:\s*"([a-f0-9]+)"',raw))
        require(not re.search(r'"element_id"\s*:\s*210129410[1-7]\d{6}',raw),'Element collision')
    require(ids.isdisjoint(range(BASE+1,BASE+8)) and funcs.isdisjoint(e.FIDS[n] for n in NAMES),'Existing ID')
    made=[x['element_id'] for k,d in docs.items() for x in walk(d) if x.get('element_id',0)//1000000 in range(BASE+1,BASE+8)]
    require(len(made)==len(set(made)),'Duplicate inserted IDs')
    for name in NAMES:
        d=docs[FN+name+'.json']
        for x in walk(d):
            if x.get('call_rt_index') is not None:require(x['sub_type'] in funcs,'Unresolved function')
    return before,after,guards

def receipt(before,after,guards):
    return json.dumps({'before':{k:sha(v) for k,v in before.items()},'after':{k:sha(v) for k,v in after.items()},
                       'guards':guards},ensure_ascii=False,sort_keys=True,indent=2).encode()

def stage():
    b,a,g=build()
    for k,v in a.items():
        p=STAGE/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(v)
    manifest=receipt(b,a,g)
    (WORK/'checksums.json').write_bytes(manifest)
    print(len(a),'files',sha(manifest))

def check_idle():
    idle()
    require(not list((PROJECT/'lock').glob('*.lock')),'Y3 lock detected')

def verify(doc):
    for k,h in doc['after'].items():require(sha((M/k).read_bytes())==h,k)
    for k,h in doc['guards'].items():require(sha((PROJECT/k).read_bytes())==h,k)
    print('Verified',len(doc['after']),'map files and',len(doc['guards']),'protected resources')

def apply(token):
    check_idle()
    b,a,g=build()
    manifest=receipt(b,a,g)
    require(token==sha(manifest) and manifest==(WORK/'checksums.json').read_bytes(),'Source/receipt changed')
    require(all((STAGE/k).read_bytes()==v for k,v in a.items()),'Stage changed')
    require(all((M/k).resolve()==M/k for k in a),'Unexpected path')
    archive=Path('C:/Users/littl/Documents/Y3Backups')/('ProjectMonster02-battle-feedback-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip')
    archive.parent.mkdir(parents=True,exist_ok=True)
    paths=[PROJECT/'header.project',*sorted(p for p in M.rglob('*') if p.is_file())]
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for p in paths:z.write(p,p.relative_to(PROJECT).as_posix())
        z.writestr('feedback-checksums.json',manifest)
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and len(z.namelist())==len(paths)+1,'Archive validation')
        require(all(z.read('maps/map3/'+k)==v for k,v in b.items()),'Backup drift')
        require(sha(z.read('header.project'))==g['header.project'],'Header drift')
    print('Backup',archive,flush=True)
    check_idle()
    with ExitStack() as locks:
        out={k:locks.enter_context(exclusive(M/k)) for k in sorted(OLD)}
        require(all(out[k].read()==b[k] for k in OLD),'Concurrent modification')
        require(all(sha((PROJECT/k).read_bytes())==h for k,h in g.items()),'Guard drift')
        created,changed=[],[]
        try:
            for k in sorted(NEW):
                with (M/k).open('xb') as stream:
                    created.append(k)
                    stream.write(a[k])
                require((M/k).read_bytes()==a[k],k)
            for k in sorted(OLD):
                changed.append(k)
                replace_locked(out[k],a[k])
        except BaseException:
            for k in reversed(changed):replace_locked(out[k],b[k])
            for k in created:
                if (M/k).read_bytes()==a[k]:(M/k).unlink()
            raise
    verify(json.loads(manifest))

if __name__=='__main__':
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='apply':apply(sys.argv[2])
    elif sys.argv[1]=='verify':verify(json.loads((WORK/'checksums.json').read_bytes()))

