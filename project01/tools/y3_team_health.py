"""Feedback 10. Generate map3 HUD-only team health updates from the deployed ECA."""
import json, sys, uuid, re
import y3_feedback_retest as r
from y3_feedback_retest import (M,ROOT,PROJECT,sha,b,e,require,at,args,one,walk,
    named,sub,ex,lit,text,tup,integer,boolean,ref,PICKED,STAGE_ID,MIRROR,NUMBER)
from y3_battle_feedback import f,foreign,check_bool,section,ui
WORK=ROOT/'tmp'/'team-health-v1'
NAME='刷新单方队长总血量与次数'
FILE=b.FN+NAME+'.json'
LEGACY=b.FN+'执行战斗血条扣血.json'
PAIR='global_trigger/function/new/镜像挑战/07_取得双方队长组.json'
SOURCE='20b07af6102f580285935906ea3146b0'
FID=e.FIDS[NAME]=uuid.uuid5(uuid.NAMESPACE_URL,'project01/hud/team-health/v1').hex
BASE=2101294500
OLD={b.U1,b.HUD,r.WIN,r.FAIL,b.INDEX}
BARS=['2416d121-ff38-441d-8426-907d541877c2','29c052db-8cd4-4f0c-8d49-c536557d85a5']
TITLES=['重试','剩余波次']
CAPS=['主HUD_我方开战生命上限','主HUD_敌方开战生命上限']
TOTAL=ref('INTEGER','最终波次数')
LIMIT=ex(100002,6,tup('INTEGER','本关死亡次数上限'))
def counter(i):return str(uuid.uuid5(uuid.NAMESPACE_URL,FID+'/'+TITLES[i]))
def calc(x,op,y):return ex(100000,'ARITHMETIC_OPERATION',x,lit(100017,op),y)
def diff(x,y):return ex(100002,'MATH_OPERATION',x,lit(100016,'-'),y)
def mark(hud):
    root=named(hud,'战斗次数血量')
    for i,side in enumerate(root['children']):
        gauge=named(side,'bar_progress')
        require(gauge['uid']==BARS[i] and side['size']['items']==[500,50],'Layout changed')
        label=named(gauge,'progress_percent_label')
        label.update(size=tup(142,30),text=tup('0%',False),swallow_touches=False)
        tag=r.clone(label,TITLES[i])
        tag.update(uid=counter(i),font=tup('MSYH',16),font_color=tup(255,232,174,255),
                   text=tup('',False),visible=False)
        side['children'].append(e.place(tag,407 if i else 93,25,126,30,500,50))
    ids=[x['uid'] for x in walk(hud) if x.get('uid')]
    require(len(ids)==len(set(ids)),'Duplicate HUD ID')

def meter(template):
    d=e.function(template,NAME,BASE,[('PLAYER','执行玩家'),('BOOLEAN','敌方'),('INTEGER','关卡总波数'),
        ('BOOLEAN','记录开战上限'),('BOOLEAN','本方已败')],
        '仅统计本场队长。按生命总和计算百分比，重试不含当前机会，剩余波次含未通过的当前波。')
    n=e.Nodes(BASE)
    p=ref('PLAYER','执行玩家')
    enemy=ref('BOOLEAN','敌方')
    total=ref('INTEGER','关卡总波数')
    reset=ref('BOOLEAN','记录开战上限')
    lost=ref('BOOLEAN','本方已败')
    def local(kind,key):return e.declare(d,kind,key)
    hp,cap,rate=[local('FLOAT',key) for key in ('存活生命合计','全队生命上限','血量百分比')]
    bar=local('UI_COMP','本方血条')
    tag=local('UI_COMP','次数文字')
    left=local('INTEGER','剩余次数')
    u=ex(100006,'FOR_EACH_SELECTED_UNIT')
    row=ex(100002,'GET_INTEGER_KV',u,text('敌人单位信息表编号'))
    table=ex(100011,'VARIABLE',tup('TABLE','敌人单位信息-表'))
    wave=ex(100002,'GET_INTEGER_TABLE_VAR_ND',table,row,text('归属波次'))
    eligible=local('BOOLEAN','属于本场')
    def side(i):
        return [n.set(bar,ui(BARS[i])),n.set(tag,ui(counter(i)))]
    def snapshot(i):
        key=CAPS[i]
        return [n.branch([check_bool(n,reset)],[n.put(p,key,cap)],[
            n.branch([n.cmp(STAGE_ID,'!=',integer(1)),n.cond('HAS_KV_ANY',p,text(key))],[
                n.set(cap,e.kv(p,key,'FLOAT'))])])]
    d['action']=[n.branch([check_bool(n,enemy)],side(1),side(0)),
        n.set(hp,f(0.0)),n.set(cap,f(0.0)),n.set(rate,f(0.0))]
    # The source groups contain the captains only. PvE's separate enemy table also contains soldiers.
    choose=n.branch([check_bool(n,enemy),check_bool(n,MIRROR,False)],[
        n.set(eligible,boolean(False)),
        n.branch([n.cond('HAS_KV_ANY',u,text('敌人单位信息表编号'))],[
            n.branch([n.cmp(row,'>',integer(0)),n.cmp(row,'<=',ex(100002,'GET_TABLE_LENGTH',table))],[
                n.branch([n.cmp(wave,'==',NUMBER)],[n.set(eligible,boolean(True))])])])],
        [n.set(eligible,boolean(True))])
    maximum=ex(100000,'GET_UNIT_ATTR',u,lit(100301,'ATTR_RESULT'),lit(100042,'hp_max'))
    alive=n.branch([n.cond('IS_UNIT_ALIVE',u),check_bool(n,ex(100001,'UNIT_HAS_TAG',u,text('已死亡')),False)],
                   [n.set(hp,calc(hp,'+',ex(100000,'GET_HP_CUR',u)))])
    visit=n.branch([n.exists(u)],[choose,n.branch([check_bool(n,eligible)],[
        n.set(cap,calc(cap,'+',maximum)),alive])])
    foreach=n.act('PICK_UNIT_DO_ACTION',foreign(SOURCE,100026,p,enemy),ex(100022,1,visit))
    d['action'].append(section(n,'① 备战按现有阵容，战斗沿用本次开战上限。阵亡者贡献零生命',[
        n.branch([check_bool(n,lost,False)],[
            foreach,n.branch([check_bool(n,enemy)],snapshot(1),snapshot(0)),
            n.branch([n.cmp(cap,'>',f(0.0)),n.cmp(hp,'>',f(0.0))],[
                n.set(rate,calc(calc(hp,'*',f(100.0)),'/',cap)),
                n.branch([n.cmp(rate,'>',f(100.0))],[n.set(rate,f(100.0))])])])]))
    percent=ex(100003,'FLOAT_TO_STR_NEW',rate,integer(0),op_arg=[None],op_arg_enable=[False])
    d['action'].append(section(n,'② 更新血条和百分比，不触发受击动画',[
        n.act('SET_UI_COMP_LOADINGBAR_CURRENT_VALUE',p,bar,rate),
        n.act('SET_UI_COMP_TEXT',p,ex(100070,'GET_UI_COMP_BY_PATH',p,bar,text('progress_percent_label')),e.join(percent,'%'))]))
    deaths=b.player_var('INTEGER','玩家本关累计死亡次数',p)
    # During a defeat callback the counter already includes the lost attempt.
    d['action'].append(section(n,'③ 重试扣除正在使用的一次，胜利等待期间移除已通过的本波',[
        n.branch([check_bool(n,MIRROR)],[n.vis(p,tag,False)],[
            n.branch([check_bool(n,enemy)],[
                n.set(left,diff(total,NUMBER)),
                n.branch([n.cmp(STAGE_ID,'!=',integer(4))],[n.set(left,ex(100002,'INT_PLUS_ONE',left))])],
                [n.set(left,diff(diff(LIMIT,deaths),integer(1)))]),
            n.branch([n.cmp(left,'<',integer(0))],[n.set(left,integer(0))]),
            n.branch([check_bool(n,enemy)],[n.act('SET_UI_COMP_TEXT',p,tag,e.join('剩余波次 ×',e.intstr(left)))],
                     [n.act('SET_UI_COMP_TEXT',p,tag,e.join('重试 ×',e.intstr(left)))]),n.vis(p,tag,True)])]))
    return d

def hook(docs,legacy):
    n=e.Nodes(BASE+1)
    def call(enemy,p=PICKED,reset=False,lost=False,total=TOTAL):
        return n.call(NAME,p,boolean(enemy),total,boolean(reset),boolean(lost))
    def both(reset=False,win=False):
        return [call(False,reset=reset),call(True,reset=reset,lost=win)]
    def group(actions):return n.act('PICK_PLAYER_DO_ACTION',b.GROUP,ex(100022,1,*actions))
    u=docs[b.U1]
    require('最终波次数' in u['var_data'][2],'Missing parent variable')
    phase=sub(u,'阶段判定')
    tick=sub(u,'每秒显示波次星级奖励')
    loop=at(tick['action'][0],1,0)
    require(loop['action_type']=='PICK_PLAYER_DO_ACTION' and at(loop,0)==b.GROUP and
            at(tick['event'][0],0,0)==1.0 and len(args(at(loop,1)))==2,'Pulse changed')
    args(at(loop,1)).extend(both())
    # After all pre-battle HP modifiers, before the chance to eliminate a captain at opening.
    combat=args(at(phase['action'][2],1,0,1,4,1))
    require(at(combat[-1],0)['sub_type']=='efc92842734e548193f47949f4059371' and
            at(combat[2],0)['sub_type']=='218e67589efc55f19bddd629c6b98a9f','Opening order changed')
    combat.insert(-1,group(both(True)))
    prep=at(phase['action'][4],1,0,1,0)
    require(at(prep,0,0,2,0)==1 and at(phase['action'][4],1,0,0)==b.GROUP,'Prep binding')
    args(at(prep,1)).append(n.branch([n.cmp(STAGE_ID,'==',integer(1))],both()))
    victory=args(at(docs[r.WIN]['action'][0],1))
    defeat=args(at(docs[r.FAIL]['action'][0],1))
    require(at(victory[2],0)['sub_type']==at(defeat[1],0)['sub_type']==legacy and
            at(victory[0],1,0)==4 and at(victory[2],0,1,2)==TOTAL,'Unexpected win/loss route')
    victory[2]=group(both(win=True))
    # Before the recovery action resets HP. Defeat does not consume an enemy wave.
    defeat[1]=call(False,p=ref('PLAYER','执行玩家'),lost=True,total=integer(0))

def build():
    require(not (M/FILE).exists(),'Already installed')
    before={k:(M/k).read_bytes() for k in OLD}
    docs={k:json.loads(v) for k,v in before.items()}
    require(all(b.encode(k,docs[k])==v for k,v in before.items()),'Input format')
    guards={}
    def guard(path):
        data=path.read_bytes()
        guards[path.relative_to(PROJECT).as_posix()]=sha(data)
        return json.loads(data)
    require(guard(PROJECT/'header.project')['project_id']==325892266069629093167112916401662219929,'Project')
    for k in (r.ANIMS,r.WB,r.WAVE,r.CLOCK,b.U4,'globaltriggervariable.json',b.TR+'关卡初始化内容/map1.json'):
        guard(M/k)
    require(guard(M/PAIR)['func_id']==SOURCE,'Team source')
    template=guard(M/LEGACY)
    legacy=template['func_id']
    seen=set()
    for path in (M/'global_trigger').rglob('*.json'):
        raw=path.read_bytes()
        if legacy.encode() in raw:seen.add(path.relative_to(M).as_posix())
        require(not re.search(rb'"(?:element_id|trigger_id)"\s*:\s*210129450[01]',raw) and FID.encode() not in raw,'ID collision')
    require(seen=={LEGACY,r.WIN,r.FAIL},'Old bar writer reference changed')
    index=docs[b.INDEX]
    require(NAME+'.json' not in index,'Duplicate name')
    index[NAME+'.json']=max(index.values())+1
    mark(docs[b.HUD])
    docs[FILE]=meter(template)
    hook(docs,legacy)
    ids=[x['element_id'] for d in docs.values() for x in walk(d) if x.get('element_id',0)//1000000 in (BASE,BASE+1)]
    require(len(ids)==len(set(ids)),'Duplicate ECA elements')
    after={k:b.encode(LEGACY if k==FILE else k,v) for k,v in docs.items()}
    require(set(after)==OLD|{FILE} and all(v!=after[k] for k,v in before.items()),'Scope')
    return before,after,guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,WORK)
    elif sys.argv[1]=='verify':r.verify(json.loads((WORK/'checksums.json').read_bytes()))
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=WORK,prefix='ProjectMonster02-team-health-')
