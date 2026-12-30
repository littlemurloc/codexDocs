"""Map3 battle UI follow-up. Keep phase, payment, audio and hero stats independent."""
import sys, json, uuid, re
from copy import deepcopy
import y3_feedback_retest as r
from y3_feedback_retest import (b,e,at,args,named,sub,one,walk,require,M,PROJECT,ROOT,sha,
                               ex,tup,integer,text,boolean,STAGE_ID)
WORK=ROOT/'tmp'/'battle-ui-followup'
BASE=2101294700
LEVEL=b.FN+b.LEVEL+'.json'
TALK=b.FN+'单位说话.json'
LINES='global_trigger/function/new/参数返回/返回【台词文本】根据角色.json'
GRID=b.FN+'刷新备战阶段刷新对阵9宫格单位信息.json'
SPEECH='tables/单位台词表.json'
TRIGGER='击杀气泡_已展示场次'
DRAW=1691204224
CAPTAINS={134222862:('刀兵',134270627,134227935),134230974:('弓兵',134281982,134258370),
          134267990:('枪兵',134278489,134241280),134233924:('盾兵',134236300,134279935),
          134222406:('骑兵',134278285,134233289)}
JEWELS=[134231814,134268765]
def unit(key):return f'editor_table/editorunit/{key}.json'
FILES={b.U1,b.U3,LEVEL,b.SCENE,b.HUD,r.WAVE,*map(unit,CAPTAINS)}
def uid(label):return str(uuid.uuid5(uuid.NAMESPACE_URL,'project01/battle-ui-followup/'+label))
def restore_draw(u3):
    buy=args(at(sub(u3,'子触发器_249')['action'][0],1))
    require(len(buy)==5 and buy[4]['action_type']=='SET_UI_COMP_VISIBLE' and
            not buy[4]['enable'] and at(buy[4],2,0)==b.CARDS,'Purchase path drift')
    refresh=sub(u3,'子触发器_274')['action'][5]
    require(refresh['action_type']=='SEND_CUSTOM_EVENT' and refresh['enable'] and
            at(refresh,0,0)==DRAW and at(refresh,1)['sub_type']=='TRIGGER_PLAYER','Manual draw event')
    buy.append(e.Nodes(BASE).act('SEND_CUSTOM_EVENT',*args(refresh)))

def rewards(w):
    found=set()
    for x in walk(w):
        if x.get('action_type')!='SET_UI_COMP_TEXT' or '羁绊结算_' not in str(x):continue
        formatter=at(x,2,1)
        require(formatter['sub_type']=='ANY_VAR_TO_STR' and at(x,2,0,0)=='+','Reward formatter')
        value=at(formatter,0)
        found.add(at(value,0)['items'][1])
        args(at(x,2))[1]=ex(100003,'FLOAT_TO_STR_NEW',value,integer(0),op_arg=[None],op_arg_enable=[False])
    require(found=={'羁绊结算_'+k+'奖励' for k in ('金币','木头','徽章')},'Reward columns')

def emblems(hud):
    root=named(hud,'战斗次数血量')
    for i,side in enumerate(root['children']):
        icon=named(side,'icon')
        gem=named(icon,'head')
        require(gem['image']==[134281832,134248413][i] and icon['image']==134224710,'Old HUD crests')
        # The 200px start button occludes the inner ends of both bars.
        e.place(icon,10 if not i else 490,25,62,68,500,50)
        icon.update(swallow_touches=False,is_scale9_enable=False,visible=True)
        gem.update(image=JEWELS[i],swallow_touches=False,is_scale9_enable=False,visible=True)
        e.place(gem,31,29,48,48,62,68)
        caption=r.clone(named(side,'progress_percent_label'),'阵线标识')
        caption.update(uid=uid(side['name']),text=tup('我敌'[i],False),font=tup('HKSongW9',22),
                       font_color=tup(255,246,207,255),border=True,text_border_width=1,
                       label_effect=tup(False,False,False,False,True,False))
        gem['children'].append(e.place(caption,24,24,34,32,48,48))
        e.place(named(side,['重试','剩余波次'][i]),109 if not i else 391,25,124,30,500,50)

def badge(scene,level):
    panel=one(z for z in scene['children'] if z['uid']=='c0a4e388-ade6-4717-9013-fce8ccd5a402')['children'][0]
    number=named(panel,'武将等级')
    require(panel['children'][-1] is number and len(panel['children'])==2,'Level path changed')
    # The energy scroll ends at x=93.57 in its parent. A sibling does not disappear with bg.
    disk=dict(type=4,name='等级底章',uid=uid('等级底章'),image=134246678,children=[],event_list=[],
              prefab_sub_key=None,scene_ui_name=None,swallow_touches=False,visible=False,is_scale9_enable=False)
    disk['language_key']=disk['uid']
    dims=panel['size']['items']
    panel['children'].insert(1,e.place(disk,110,22,26,26,*dims))
    number.update(font=tup('HKHeiW12',13),font_color=tup(60,35,12,255),border=False,text_border_width=0,
                  label_effect=tup(False,False,False,False,False,False))
    e.place(number,110,22,24,20,*dims)
    body=args(at(level['action'][0],1,0,1))
    label=one(body)
    require(at(label,2,0,0)=='Lv.' and at(label,2,1,0)['sub_type']=='GET_UNIT_LEVEL','Level formatting')
    args(label)[2]=at(label,2,1)
    binding=deepcopy(at(label,1))
    args(binding)[1]=text('特殊能力循环机制面板.等级底章')
    body.insert(0,e.Nodes(BASE+1).vis(at(label,0),binding,True))

def bubble(u,talk,lines):
    death=sub(u,'子触发器_225')
    require(death['trigger_id']==1459212972 and 'ET_UNIT_DIE' in str(death['event']) and
            'AI单位' in str(death['condition']) and '镜像挑战模式' in str(death['condition']),'Death context')
    require([v['items'][0] for v in talk['func_param_list']]==['说话的单位','对话内容','对象','对话显示时长','NPC对话框'],'Speech options')
    n=e.Nodes(BASE+2)
    killer=ex(100006,'KILLER_UNIT')
    owner=ex(100025,'OWNER_PLAYER',killer)
    serial=ex(100002,6,tup('INTEGER','装备战斗场次序号'))
    require(at(sub(u,'阶段判定')['action'][2],1,0,1,2,1,0)==serial,'Round serial')
    e.declare(death,'STRING','本次击杀台词')
    # Native map3 STRING reads use subtype 2. VARIABLE is cleared on save.
    line=ex(100003,2,tup('STRING','本次击杀台词','local'))
    last=e.declare(death,'INTEGER','已说话场次')
    say=n.call(talk['func_id'],killer,line)
    at(say,0).update(op_arg=[None,b.f(2.2),None],op_arg_enable=[False,True,False])
    display=n.branch([n.cmp(last,'!=',serial)],[
        n.set(line,b.foreign(lines['func_id'],100003,killer,text('击杀台词'))),
        n.branch([n.cmp(line,'!=',text(''),'STRING_COMPARE')],[n.put(killer,TRIGGER,serial),say])])
    check=n.branch([n.cond('IS_UNIT_ALIVE',killer),n.cond('UNIT_HAS_TAG',killer,text('仆从伙伴')),
                    n.cond('ROLE_IN_GROUP',owner,b.GROUP),
                    b.check_bool(n,ex(100001,'UNIT_HAS_TAG',killer,text('已死亡')),False)],[
        n.set(last,integer(-1)),
        n.branch([n.cond('HAS_KV_ANY',killer,text(TRIGGER))],[n.set(last,e.kv(killer,TRIGGER))]),display])
    cue=n.branch([n.cmp(STAGE_ID,'==',integer(2)),n.exists(killer)],[check])
    # Capture the last kill before the victory function switches the phase to 4.
    require(at(death['action'][1],3,0)=='判断阶段变更','Unexpected death handler')
    death['action'].insert(1,b.section(n,'玩家武将本场首次亲手击杀 · 读取单位台词表，仅显示气泡',[cue]))

def build():
    original={k:(M/k).read_bytes()for k in FILES}
    docs={k:json.loads(raw) for k,raw in original.items()}
    def encode(k,d):return b.encode(b.HUD if k.startswith('editor_table/') else k,d)
    for k,raw in original.items():require(encode(k,docs[k])==raw,'Serialization drift '+k)
    guards={}
    def guard(path):
        data=path.read_bytes()
        guards[path.relative_to(PROJECT).as_posix()]=sha(data)
        return json.loads(data) if path.suffix!='.lua' else None
    require(guard(PROJECT/'header.project')['project_id']==325892266069629093167112916401662219929,'Project')
    for k in [r.WIN,r.FAIL,r.WB,r.ANIMS,b.CYCLE,b.SETUP,b.U4,b.TR+'游戏业务/作弊.json',
              b.FN+'刷新单方队长总血量与次数.json','globaltriggervariable.json']:guard(M/k)
    for name in ['EntryMap','map3']:
        for mod in ['main','battle','voices']:guard(PROJECT/f'maps/{name}/script/sanguo_audio_{mod}.lua')
    data=guard(M/SPEECH)['table_data']['data']
    roster=guard(M/'tables/仆从列表.json')['table_data']['data'][2:]
    require(len(roster)==27 and data[0][6]=='击杀台词' and
            all(one(row[6] for row in data[2:] if row[1]==key) for _,key,*_ in roster),'Missing kill lines')
    grid=guard(M/GRID)
    require(sum(x.get('sub_type')=='GET_ICON' for x in walk(grid))>=2,'Grid source')
    deps=guard(M/'cloudresdependence.json')['editor_icon']['items']
    for key in [134224710,134246678,*JEWELS,*[v[-1] for v in CAPTAINS.values()]]:
        require(key in deps and guard(PROJECT/f'editor_table/editoricon/{key}.json')['key']==key,'Missing art')
    for captain,(tag,soldier,texture) in CAPTAINS.items():
        doc=docs[unit(captain)]
        require({'阵型队长',tag,'AI单位'}<=set(doc['tags']['items']) and
                guard(M/unit(soldier))['icon']==texture and doc['is_mini_map_show'] and
                not doc['use_simple_mini_map_icon'],'Captain identity')
        doc.update(icon=texture,mini_map_icon=texture,enemy_mini_map_icon=texture,separate_enemy_icon=True)
    for path in (M/'global_trigger').rglob('*.json'):
        require(not re.search(rb'"(?:element_id|trigger_id)"\s*:\s*210129470[012]',path.read_bytes()),'Existing ID')
    restore_draw(docs[b.U3])
    rewards(docs[r.WAVE])
    emblems(docs[b.HUD])
    badge(docs[b.SCENE],docs[LEVEL])
    bubble(docs[b.U1],guard(M/TALK),guard(M/LINES))
    after={k:encode(k,d)for k,d in docs.items()}
    require(all(after[k]!=original[k]for k in FILES),'No-op')
    for k in (b.HUD,b.SCENE):
        ids=[x['uid']for x in walk(docs[k]) if x.get('uid')]
        require(len(ids)==len(set(ids)),'UID collision')
    ids=[x['element_id']for d in docs.values()for x in walk(d)if x.get('element_id',0)//1000000 in range(BASE,BASE+3)]
    require(len(ids)==len(set(ids)),'Element ID collision')
    return original,after,guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,WORK)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=WORK,prefix='ProjectMonster02-battle-ui-followup-')
    elif sys.argv[1]=='verify':r.verify(json.loads((WORK/'checksums.json').read_bytes()))
