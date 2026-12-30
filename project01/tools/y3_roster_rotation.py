"""Generate and verify the map3 PvE roster/bench patch. Only apply writes the project."""
from copy import deepcopy
import json, re, sys, uuid
import y3_feedback_retest as r
from y3_feedback_retest import (M,ROOT,PROJECT,sha,require,b,e,walk,sub,args,at,ex,lit,
    text,integer as I,boolean as B,tup,ref,one,STAGE_ID,MIRROR)

WORK=ROOT/'tmp/roster-rotation'
BASE=2101296100
FD='global_trigger/function/new/'
DO=FD+'功能执行/'
BD=FD+'实验羁绊军略/'
IDX=DO+'index.txt'
CREATE=DO+'动态创建玩家新队长单位.json'
HUD=b.FN+'刷新主HUD英雄列表与详情.json'
CLICK=b.TR+'UI/主HUD英雄信息.json'
CARDS=FD+'参数返回/返回【N个技能】随机卡牌技能池表.json'
BOND={x:next((M/BD).glob(str(x)+'_*.json')).relative_to(M).as_posix() for x in [19,20,21,22,30]}
OLD={IDX,CREATE,HUD,CLICK,CARDS,b.U4,b.HUD,*BOND.values()}
FIND='待命_查找本局武将'
SLOTS='待命_计算剩余招募名额'
MOVE='待命_切换小队出战状态'
SWAP='待命_处理备战上下阵'
CHECK='待命_核验本次招募选择'
HAS='待命_是否已持有该武将'
NAMES=[FIND,SLOTS,MOVE,SWAP,CHECK,HAS]
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'project01/y3/roster-v1/'+k))
for k in NAMES:e.FIDS[k]=uid(k).replace('-','')
P=ref('PLAYER','执行玩家')
TP=ex(100025,'TRIGGER_PLAYER')
NONE=ex(100006,'NONE_UNIT')
ROW=ex(100002,'ITER_TABLE_KEY_INT')
UNIT=ex(100006,'FOR_EACH_SELECTED_UNIT')
LIVE=ex(100001,'VARIABLE',tup('BOOLEAN','局内招募_正式关卡'))
WAIT='局内待命'
BUTTON='主HUD_备战下阵'
TITLE='ea3c8980-6bd0-5f57-9787-282edc40ffd2'
PANEL='698724ba-627a-5f70-9f93-d543328491f0'
GRID='267bded3-1f41-4cf2-b5bd-3e38d67597e4'
LIMIT='8f416b0b9b6711f1b1f4bbedd4def87d'
ACTIVE='0b87c2a29b6a11f1bb48bbedd4def87d'
FIRST='a59bedc194a011f1aa6ec596ba0dbd93'
REFRESH='f785748f2bea52478f6f4a25274a68ff'
AREA='75c7f80e5ee511f190188baaa41133a1'
BOARD='342aa6139aae11f1bf14ad17605e3274'
LOCK='cdfb90cf7a8311f195011da7dafc7da7'
e.TYPES.update(TABLE=(100011,'VARIABLE',None),UNIT_GROUP=(100026,14,None))
def arr(k,s,p=P):return b.player_var(k,s,p)
def group(p=P):return arr('UNIT_GROUP','玩家队伍',p)
def roster(p=P):return arr('TABLE','玩家队伍信息-表',p)
def count(p=P):return ex(100002,'GET_COUNT',group(p))
def size(t):return ex(100002,'GET_TABLE_LENGTH',t)
def full(p=P):return b.foreign(LIMIT,100001,p,B(True))
def mixed(n,p=P):return n.cmp(size(roster(p)),'>=',arr('INTEGER','英雄队长上阵数量上限',p))
def free(p=P):return b.foreign(e.FIDS[SLOTS],100002,p)
def find(p,k):return b.foreign(e.FIDS[FIND],100006,p,k)
def kind(u):return ex(100116,'GET_UNIT_KEY_OF_UNIT',u)
def owner(u):return ex(100025,'OWNER_PLAYER',u)
def unit(s):return ref('UNIT_ENTITY',s)
def integer(s):return ref('INTEGER',s)
def logic(n,op,*cc):return n.cond(op,ex(100021,1,*cc))
def yes(n,v,val=True):return b.check_bool(n,v,val)
def live(n):return [yes(n,LIVE),yes(n,MIRROR,False)]
def tag(n,u):return n.cond('UNIT_HAS_TAG',u,text(WAIT))
def no_tag(n,u):return n.cond('BOOL_NOT',ex(100001,'UNIT_HAS_TAG',u,text(WAIT)))
def same(n,a,z):return n.cmp(a,'==',z,'UNIT_COMPARE')
def own(n,u,p=P):return n.cmp(owner(u),'==',p,'PLAYER_COMPARE')
def cell(t,j,key='单位'):return ex(100006,'GET_UNIT_ENTITY_TABLE_VAR_ND',t,j,text(key))
def kv(u,k):return e.kv(u,k,'UNIT_ENTITY')
def msg(n,s):return n.act('DISPLAY_INFO_TO_PLAYER',P,text(s),B(False))
def traverse(n,t,body):return n.act('TRAVERSE_TABLE_NEW',t,ex(100022,1,*body),op_arg=[B(True)],op_arg_enable=[True])
def pick(n,t,body):return n.act('PICK_UNIT_DO_ACTION',t,ex(100022,1,*body))
def replace(o,v):o.clear();o.update(v)
def mk(t,k,ps,desc,ret=None):
    ix=BASE+NAMES.index(k)
    return e.function(t,k,ix,[('PLAYER','执行玩家'),*ps],desc,ret),e.Nodes(ix)

def lookups(t):
    d,n=mk(t,FIND,[('UNIT_NAME','武将类型')],'按本局持有表查找，包含待命武将。只在招募或轮换时检查。','UNIT_ENTITY')
    u=e.declare(d,'UNIT_ENTITY','记录单位')
    result=e.declare(d,'UNIT_ENTITY','查找结果')
    d['action']=[n.set(result,NONE),traverse(n,roster(),[n.set(u,cell(roster(),ROW)),
        n.branch([n.exists(u)],[n.branch([own(n,u),n.cmp(kind(u),'==',ref('UNIT_NAME','武将类型'),'UNIT_CLASS_COMPARE')],
             [n.set(result,u),n.act('BREAK_LOOP')])])]),n.act(400342,result)]
    yield d
    d,n=mk(t,SLOTS,[],'只限本局持有数量，场上名额仍按每位玩家的英雄队长上阵数量上限。','INTEGER')
    d['action']=[n.act(400342,ex(100002,'MATH_OPERATION',I(10),lit(100016,'-'),size(roster())))]
    yield d
    d,n=mk(t,CHECK,[('UNIT_NAME','所选类型'),('INTEGER','报价模式')],'按本次报价记录核验。持有状态变化时作废旧报价，不把招募误作升级。','BOOLEAN')
    tab=arr('TABLE','首将招募_待选武将表')
    k=ref('UNIT_NAME','所选类型')
    m=integer('报价模式')
    record=ex(100116,'GET_UNIT_NAME_TABLE_VAR_ND',tab,ROW,text('单位类型'))
    repeated=ex(100001,'GET_BOOLEAN_TABLE_VAR_ND',tab,ROW,text('本次升级'))
    ok=e.declare(d,'BOOLEAN','仍可选择')
    policy=n.branch([n.cmp(m,'==',I(1))],[n.set(ok,B(True))],[
        n.branch([yes(n,repeated)],[n.set(ok,has(P,k))],
           [n.branch([n.cmp(free(),'>',I(0)),yes(n,has(P,k),False)],[n.set(ok,B(True))])])])
    d['action']=[n.set(ok,B(False)),traverse(n,tab,[n.branch([n.cmp(record,'==',k,'UNIT_CLASS_COMPARE')],[policy,n.act('BREAK_LOOP')])]),n.act(400342,ok)]
    yield d

def move_team(t):
    d,n=mk(t,MOVE,[('UNIT_ENTITY','队长'),('INTEGER','目标阵位')],'目标阵位为零时全队待命，正数时唤醒原队伍并回到指定格。保留等级、装备与自动施法。')
    u=unit('队长');slot=integer('目标阵位')
    active=lambda:n.cmp(slot,'>',I(0))
    point=deepcopy(at(t['action'][1],1,0,0,1))
    at(point,0)['op_arg'][0]=slot
    def teleport(x,dest):return n.act('FORCE_TRANSMIT_UNIT',x,dest,op_arg=[B(True)],op_arg_enable=[False])
    def park(x):return [n.act('UNIT_ADD_TAG',x,text(WAIT)),teleport(x,ex(100004,'FLOAT_TO_POINT',I(99999),I(99999))),
                        n.act('SET_UNIT_IS_SLEEPING',x,B(True))]
    def wake(x):return [n.act('SET_UNIT_IS_SLEEPING',x,B(False)),n.act('UNIT_REMOVE_TAG',x,text(WAIT)),teleport(x,point)]
    squad=ex(100026,'GET_UNIT_GROUP_KV',u,text('带领小队'))
    def soldiers(actions):
        return n.branch([n.cond('HAS_KV_ANY',u,text('带领小队'))],[
          n.branch([n.cmp(squad,'!=',ex(100026,'NONE_UNIT_GROUP'),'GROUP_COMPARE')],[
            pick(n,squad,[n.branch([n.exists(UNIT)],[n.branch([own(n,UNIT),same(n,kv(UNIT,'所属英雄'),u)],actions)])])])])
    face=n.call('89c809fa5e4711f19055cf8a8a26621f',u)
    at(face,0).update(op_arg=[B(True)],op_arg_enable=[True])
    field=[*wake(u),n.put(u,'归属阵型编号',slot),n.act('GROUP_ADD_UNIT',u,group()),soldiers(wake(UNIT)),face]
    rest=[n.branch([n.cond('UNIT_IN_GROUP',u,group())],[n.act('REMOVE_UNIT_ENTITY_IN_GROUP',group(),u)]),
          n.put(u,'归属阵型编号',I(0)),soldiers(park(UNIT)),*park(u)]
    pool=arr('TABLE','卡牌技能池-表')
    def setlock(value):return n.act('SET_TABLE_VALUE_ND',pool,ROW,text('是否上锁'),value)
    sync=traverse(n,pool,[n.branch([same(n,cell(pool,ROW,'归属单位'),u)],[
        n.branch([active()],[setlock(e.kv(u,'自动施法','BOOLEAN'))],[setlock(B(True))])])])
    d['action']=[n.branch([*live(n),n.cmp(STAGE_ID,'==',I(1)),n.exists(u),n.cmp(slot,'>=',I(0)),n.cmp(slot,'<=',I(9))],[
        n.branch([own(n,u)],[
            b.section(n,'① 只切换小队在场状态，保留原始单位与装备',[n.branch([active()],field,rest)]),
            b.section(n,'② 仅同步该武将的技能卡锁，不动已抽取记录',[sync])])])]
    return d

def swap_team(t):
    d,n=mk(t,SWAP,[('UNIT_ENTITY','待命武将'),('BOOLEAN','仅下阵')],'备战操作。空位优先，满编接替当前选中阵位，单独下阵至少留一人。')
    out=e.declare(d,'UNIT_ENTITY','原选中武将')
    slot=e.declare(d,'INTEGER','目标位置')
    changed=e.declare(d,'BOOLEAN','阵容变化')
    inc=unit('待命武将')
    remove=ref('BOOLEAN','仅下阵')
    dest=ex(100002,'GET_INTEGER_KV',out,text('归属阵型编号'))
    def cancel():
        clear=n.act('SET_VARIABLE',ex(100028,1,*args(arr('UNIT_ENTITY','局内点选单位'))),NONE)
        return [clear,n.act('CANCEL_MOUSE_FOLLOWER',P),n.act('SELECT_UNIT',P,NONE)]
    # A fallen captain must stay registered for the existing revive path.
    off=n.branch([n.cmp(count(),'>',I(1))],[*cancel(),n.call(MOVE,P,out,I(0)),n.set(changed,B(True))],
                 [msg(n,'至少保留一名上阵武将。')])
    # A request can only refer to a bench member previously bound to this player's roster.
    enter=n.branch([n.exists(inc)],[n.branch([own(n,inc),tag(n,inc),same(n,find(P,kind(inc)),inc),
        n.cond('IS_UNIT_ALIVE',inc),yes(n,ex(100001,'UNIT_HAS_TAG',inc,text('已死亡')),False)],[
         n.branch([yes(n,full())],[n.set(slot,dest)],[n.set(slot,b.foreign(FIRST,100002,group()))]),
         n.branch([n.cmp(slot,'>=',I(1)),n.cmp(slot,'<=',I(9))],[
            *cancel(),n.branch([yes(n,full())],[n.call(MOVE,P,out,I(0))]),
            n.call(MOVE,P,inc,slot),n.set(changed,B(True))],[msg(n,'未找到有效阵位。')])
    ])])
    start=[*live(n),n.cmp(STAGE_ID,'==',I(1)),yes(n,arr('BOOLEAN','首将招募_已入队')),
           yes(n,arr('BOOLEAN','首将招募_提交中'),False),n.cond('HAS_KV_ANY',P,text('主HUD_选中英雄'))]
    refresh=[n.call(AREA,P,text('重置')),n.call(AREA,P,text('刷新占位')),n.call(LOCK,B(True)),
        n.branch([yes(n,ex(100001,'GET_UI_COMP_VISIBLE',P,b.ui(GRID)))],[n.call(BOARD,P,B(True))]),
        n.branch([yes(n,remove)],[n.call(REFRESH,P,NONE,B(True))],[
            n.call(REFRESH,P,inc,B(True)),n.act('SELECT_UNIT',P,inc),
            n.act('NEW_CAMERA_LINEAR_MOVE_TIME',P,ex(100004,'UNIT_ENTITY_POINT',inc),b.f(0.0),lit(100217,0))])]
    other=e.declare(d,'BOOLEAN','另有可战队长')
    alive=pick(n,group(),[n.branch([n.exists(UNIT)],[n.branch([
        n.cmp(UNIT,'!=',out,'UNIT_COMPARE'),n.cond('IS_UNIT_ALIVE',UNIT),
        yes(n,ex(100001,'UNIT_HAS_TAG',UNIT,text('已死亡')),False)],[n.set(other,B(True)),n.act('BREAK_LOOP')])])])
    prevent=n.branch([yes(n,other)],[off],[msg(n,'至少保留一名可战武将。')])
    normal=n.branch([yes(n,remove)],[n.set(other,B(False)),alive,prevent],[enter])
    valid=n.branch([logic(n,'OR',yes(n,ex(100001,'UNIT_HAS_TAG',out,text('已死亡')),False),
            logic(n,'AND',yes(n,remove,False),yes(n,full(),False)))],[normal],
        [msg(n,'阵亡武将需等待复活，请选择其他武将。')])
    d['action']=[n.branch(start,[
        n.set(out,kv(P,'主HUD_选中英雄')),n.set(changed,B(False)),
        n.branch([n.exists(out)],[n.branch([own(n,out),n.cond('UNIT_IN_GROUP',out,group())],[
            b.section(n,'① 核验实际阵位后再移出原队长',[valid]),
            b.section(n,'② 对阵图只刷新已打开的面板，详情切到上阵武将',[n.branch([yes(n,changed)],refresh)])])])])]
    return d

def patch_creation(t):
    n=e.Nodes(BASE+10)
    body=args(at(t['action'][1],1,1,1))
    require(body[5]['action_type']=='GROUP_ADD_UNIT' and body[12]['action_type']=='CALL_TRIGGER_FUNC','Creation structure')
    u=unit('玩家队伍单位')
    standby=e.declare(t,'BOOLEAN','新将进入待命')
    # Keep the original unit creation, star bonuses, item/ability bindings and registration.
    args(at(body[11],1,0,1,0,1,0,0))[:]=[logic(n,'OR',n.cond('UNIT_IN_GROUP',u,group()),yes(n,standby))]
    body[5]=n.branch([yes(n,standby,False)],[body[5]])
    body[8]=n.branch([yes(n,standby,False)],[body[8]])
    body.insert(12,n.branch([yes(n,standby)],[n.call(MOVE,P,u,I(0)),msg(n,'阵容已满，新武将进入待命。')]))
    old=t['action']
    k=ref('UNIT_NAME','创建的单位类型')
    old.insert(1,n.set(standby,B(False)))
    old.insert(2,n.branch(live(n),[
        n.branch([logic(n,'OR',n.cmp(free(),'<=',I(0)),n.exists(find(P,k)),n.cmp(STAGE_ID,'!=',I(1)))],
            [n.set(integer('阵型编号count'),I(0))],[
             n.branch([yes(n,full())],[n.set(standby,B(True)),
                n.branch([n.cmp(integer('阵型编号count'),'==',I(0))],[n.set(integer('阵型编号count'),I(1))])])])]))

def patch_bonds(docs):
    n=e.Nodes(BASE+11)
    pool,allow,give,factions,extra=[docs[BOND[x]] for x in (19,20,21,22,30)]
    belongs=at(pool['action'][1],1,1,1,0,0,2)
    require(at(belongs,0)['sub_type']==ACTIVE,'Roster eligibility')
    # Existing direct recruit takes only new types. Paid offers can mix both groups.
    args(belongs)[0]=b.foreign(e.FIDS[HAS],100001,P,ref('UNIT_NAME','正在检查武将'))
    gate=args(at(allow['action'][8],1,1,1))
    require(at(gate[3],0,0,0,0,0)==9,'Direct gate')
    replace(at(gate[3],0,0,0),free())
    del gate[1:3]
    del allow['var_data'][0]['TABLE']['已占阵位'],allow['var_data'][1]['已占阵位']
    allow['var_data'][2].remove('已占阵位')
    allow['func_comment']='直招按本局剩余名额及未持有的武将类型预检，双将需两个空位。'
    draw=at(give['action'][0],1,4,3,0,1,0)
    require(at(draw,0,0,0)['sub_type']==FIRST,'Grant gate')
    replace(at(draw,0,0,0),free())
    replace(at(draw,1,1,1,2,0,0,0),has(P,ref('UNIT_NAME','抽中武将')))
    # The dominant faction is still determined by deployed captains.
    for j in range(12,16):
        cond=at(factions['action'][1],1,j,1,0,0)
        base=at(cond,0)
        args(cond)[:]=[logic(n,'OR',base,logic(n,'AND',mixed(n),n.cmp(size(b.foreign(pool['func_id'],100011,P,I(j+19),B(True))),'>',I(0))))]
    args(at(extra['action'][1],0)).pop() # remove old grid vacancy requirement
    keep=at(extra['action'][1],1,0,3,0,1,0,0)
    k=at(keep,0,0)
    args(keep)[1]=yes(n,b.foreign(e.FIDS[CHECK],100001,P,k,integer('报价模式')))
    extra['func_comment']='按原报价逐项复核持有和名额，保留免费加选，已选槽及失效槽不再出现。'

def has(p,k):return b.foreign(e.FIDS[HAS],100001,p,k)
def owned_fn(t):
    d,n=mk(t,HAS,[('UNIT_NAME','待查类型')],'局内持有包括上阵和待命，不能用出战组代替。','BOOLEAN')
    d['action']=[n.branch([n.exists(find(P,ref('UNIT_NAME','待查类型')))],[n.act(400342,B(True))]),n.act(400342,B(False))]
    return d

def patch_market(u):
    n=e.Nodes(BASE+12)
    offer=sub(u,'子触发器_261')['action'][0]
    buy=sub(u,'子触发器_263')['action'][0]
    build=at(offer,1,0,1,0,1)
    p=at(build,2,1,0,0,0,0,0)
    require(p['sub_type']=='GET_CUS_EVENT_PARAM','Offer context')
    # Mode 3 remains pure upgrade at 10. Mixed mode uses old paid mode 2.
    args(at(build,2,1,0,0))[:]=[n.cmp(free(p),'<=',I(0))]
    loop=at(build,3,1,1,2,0,3)
    mode=at(loop,4,1,1,1,2,1,0)
    candidate=ref('UNIT_NAME','招募_正在检查武将')
    require(at(mode,1,0,0,0,0)['sub_type']==ACTIVE,'Paid candidate')
    args(at(mode,1,0,0))[:]=[yes(n,has(p,candidate))]
    args(at(mode,2,0,0))[:]=[logic(n,'OR',mixed(n,p),yes(n,has(p,candidate),False))]
    booked=at(loop,5,1,1)
    args(at(loop,5,1)).append(n.act('SET_TABLE_VALUE_ND',at(booked,0),at(booked,1),text('本次升级'),has(p,at(booked,3))))
    display=at(offer,1,0,1,1,1,0,1,4,2,1,1)
    hint=at(display,15)
    k=at(display,0,2,0)
    require(k['sub_type']=='GET_UNIT_NAME_TABLE_VAR_ND' and at(hint,1,0,2,0)=='局内等级 +1','Indicator')
    args(at(hint,0))[:]=[yes(n,has(p,k))]
    hidden=at(hint,2,0)
    args(at(hint,1,0))[2]=text('升级+1')
    args(at(hint,2))[:]=[n.branch([yes(n,full(p))],[
        n.act('SET_UI_COMP_TEXT',p,at(hidden,2),text('待命')),n.vis(p,at(hidden,2),True)],[hidden])]
    title=at(offer,1,0,1,1,1,0,1,7,2,0,2,0)
    require(at(title,2,0,0)=='招募武将 · 金币 ','Offer title')
    alt=n.act('SET_UI_COMP_TEXT',p,at(title,1),e.join('招募或升级 · 金币 ',at(title,2,1)))
    args(at(offer,1,0,1,1,1,0,1,7,2,0,2))[0]=n.branch([mixed(n,p)],[alt],[title])
    validate=at(buy,1,0,1,1)
    tests=at(validate,0,1,0)
    require(len(args(tests))==3,'Quote checks')
    choice=ref('UNIT_NAME','招募_所选武将')
    # Recheck even on the original free offer. Confirm only a row of this player's live quote.
    args(tests)[1:]=[logic(n,'AND',n.cmp(arr('INTEGER','首将招募_报价状态',TP),'>=',I(2)),yes(n,arr('BOOLEAN','首将招募_已入队',TP)))]
    args(at(validate,0)).append(yes(n,b.foreign(e.FIDS[CHECK],100001,TP,choice,arr('INTEGER','首将招募_报价状态',TP))))
    grant=at(validate,1,0,1,5)
    require(at(grant,2,1,1)['sub_type']==ACTIVE,'Create check')
    args(at(grant,0))[:]=[yes(n,has(TP,choice))]
    old=at(grant,1,0)
    hero=find(TP,choice)
    args(at(grant,1))[:]=[n.branch([n.cond('UNIT_IN_GROUP',hero,group(TP))],[old],[
        n.act('ADD_UNIT_LEVEL',hero,I(1)),n.set(ref('BOOLEAN','招募_入队成功'),B(True)),n.call(REFRESH,TP,NONE,B(True))])]
    args(at(grant,2,1))[1]=has(TP,choice)

def patch_hud(ui,fn,events):
    n=e.Nodes(BASE+13)
    root=one(x for x in walk(ui) if x.get('uid')==PANEL)
    title=one(x for x in walk(root) if x.get('uid')==TITLE)
    e.place(title,225,210,244,22,450,220)
    title['font']=tup('HKSongW9',15)
    slots=[o for o in root['children'] if o['name'].isdigit()]
    require(len(slots)==10,'HUD capacity')
    for btn in slots:
        badge=deepcopy(b.named(btn,'阵亡'))
        badge.update(name='待命',uid=uid('badge'+btn['name']),text=tup('待命',False),
                     font_color=tup(255,231,159,255),visible=False)
        btn['children'].append(badge)
    button=deepcopy(slots[0])
    button.update(name='下阵',uid=uid(BUTTON),visible=False,normal_color=tup(85,42,24,240))
    e.place(button,395,207,58,24,450,220)
    button['event_list'][0]['name']=BUTTON
    label=deepcopy(title)
    label.update(name='下阵文字',uid=uid('下阵文字'),text=tup('下阵',False),font_color=tup(255,226,163,255))
    e.place(label,29,12,56,22,58,24)
    button['children']=[label]
    root['children'].append(button)
    # Keep the active-only selection pass. Render bench slots in recruitment order after the active list.
    first,second=fn['action'][:2]
    u=unit('当前英雄')
    waiting=e.declare(fn,'INTEGER','待命头像序号')
    idx=e.declare(fn,'INTEGER','本次绘制位置')
    qty=integer('有效数量')
    panel=ref('UI_COMP','当前头像')
    group_check=at(second,1,1,1,2,1,0,0)
    require(at(group_check,0)['condition_type']=='UNIT_IN_GROUP','HUD team filter')
    args(group_check)[:]=[logic(n,'OR',at(group_check,0),tag(n,u))]
    render=args(at(second,1,1,1,2,1,0,1,0,1,0,1,0,1))
    require(len(render)==12,'HUD layout')
    # All portrait bindings, tint cache and selection must use the same display slot.
    for x in walk(render[1:]):
        if x.get('items')==['INTEGER','有效数量','local']:x['items'][1]='本次绘制位置'
    args(at(render[10],0)).append(no_tag(n,u))
    badge=ex(100070,'GET_UI_COMP_BY_PATH',P,panel,text('待命'))
    tone=at(render[9],1,0)
    args(at(tone,0))[:]=[logic(n,'OR',at(tone,0,0),tag(n,u))]
    args(at(render[9],1)).append(n.branch([tag(n,u)],[n.vis(P,badge,True)],[n.vis(P,badge,False)]))
    render[0]=n.branch([tag(n,u)],[n.set(waiting,ex(100002,'INT_PLUS_ONE',waiting)),n.set(idx,waiting)],
                        [render[0],n.set(idx,qty)])
    # Use the first pass' real active count, even when a bench record precedes an active hero.
    seq=args(at(second,1))
    seq.insert(0,n.set(waiting,qty))
    seq.insert(3,n.set(qty,waiting))
    last=e.declare(fn,'INTEGER','当前出战人数')
    seq.insert(0,n.set(last,qty))
    title_text=e.join(e.join('上阵 ',e.intstr(last)),e.join(e.join('/',e.intstr(arr('INTEGER','英雄队长上阵数量上限'))),
              e.join('    已招 ',e.join(e.intstr(qty),'/10'))))
    seq.append(n.branch([yes(n,ref('BOOLEAN','强制重绘'))],[
        n.branch(live(n),[n.label(P,TITLE,title_text),n.vis(P,uid(BUTTON),True)],
                  [n.label(P,TITLE,'英雄队伍'),n.vis(P,uid(BUTTON),False)])]))
    click=events['sub_trigger']['2099947403']
    old=args(at(click['action'][0],1,1,1,1,1))
    req=unit('请求英雄')
    old[:]=[n.branch([tag(n,req)],[n.call(SWAP,TP,req,B(False))],list(old))]
    # Dedicated UI listener follows the same registration as the working portrait listeners.
    new_id=BASE+14
    child=deepcopy(click)
    child.update(trigger_name='备战：下阵当前武将',trigger_id=new_id,var_data=[{}, {}, []],
                 event=[n.node('event_type','TRIGGER_COMPONENT_EVENT',ex(100067,'STR_TO_UI_EVENT',text(BUTTON)))],
                 action=[n.branch([n.exists(ex(100070,'GET_UI_COMP_FROM_EVENT'))],[n.call(SWAP,TP,NONE,B(True))])])
    events['sub_trigger'][str(new_id)]=child
    events['action'].append(new_id)

def patch_cards(t):
    n=e.Nodes(BASE+15)
    block=at(t['action'][2],1,0)
    row=cell(arr('TABLE','卡牌技能池-表'),ROW,'归属单位')
    actions=args(at(block,1))
    # Non-hero skill cards with no owner retain their original route.
    keep=e.declare(t,'BOOLEAN','本行允许发牌')
    actions[:]=[n.set(keep,B(True)),n.branch([n.exists(row)],[n.branch([tag(n,row)],[n.set(keep,B(False))])]),
                n.branch([yes(n,keep)],list(actions))]

def encode(k,doc):
    data=json.dumps(doc,ensure_ascii=k.startswith('ui/'),indent=4,separators=(', ',': ')).encode()
    if not (M/k).exists() or b'\r\n' in (M/k).read_bytes():data=data.replace(b'\n',b'\r\n')
    return data

def build():
    before={k:(M/k).read_bytes() for k in OLD}
    docs={k:json.loads(d) for k,d in before.items()}
    for k,raw in before.items():require(encode(k,docs[k])==raw,'Encoding drift '+k)
    guardpaths=[b.U1,b.U3,b.CYCLE,b.SETUP,b.PICK,b.INIT,'globaltriggervariable.json',
        DO+'创建英雄队伍单位.json',DO+'备战阶段阵型区域处理.json',DO+'是否锁定队伍行动状态.json',
        b.FN+'刷新备战阶段刷新对阵9宫格单位信息.json',b.FN+'刷新单方队长总血量与次数.json',
        FD+'条件判断/判断新上阵队长是否达到上限..json',b.FN+'刷新装备英雄行.json',
        FD+'镜像挑战/02_清理战场队伍.json','tables/仆从列表.json']
    guards={'maps/map3/'+k:sha((M/k).read_bytes()) for k in guardpaths}
    head=(PROJECT/'header.project').read_bytes()
    require(json.loads(head)['project_id']==325892266069629093167112916401662219929,'Project mismatch')
    guards['header.project']=sha(head)
    t=docs[CREATE]
    fresh=[*lookups(t),owned_fn(t),move_team(t),swap_team(t)]
    index=docs[IDX]
    for fn in fresh:
        key=fn['func_name']+'.json'
        require(key not in index and not (M/DO/key).exists(),'Already installed '+key)
        docs[DO+key]=fn
        index[key]=max(index.values())+1
    docs[IDX]=dict(sorted(index.items()))
    patch_creation(t)
    patch_market(docs[b.U4])
    patch_bonds(docs)
    patch_hud(docs[b.HUD],docs[HUD],docs[CLICK])
    patch_cards(docs[CARDS])
    known=set()
    for path in (M/'global_trigger').rglob('*.json'):
        data=path.read_bytes()
        require(not re.search(rb'"(?:trigger_id|element_id)"\s*:\s*21012961[01]\d',data),'ID exists')
        known.update(x.decode() for x in re.findall(rb'"func_id"\s*:\s*"([0-9a-f]{32})"',data))
    fresh_ids={v['func_id'] for v in fresh}
    require(len(fresh_ids)==len(fresh) and not known&fresh_ids,'Function identity')
    made=[]
    for k,d in docs.items():
        for x in walk(d):
            if BASE<=x.get('element_id',0)//1000000<BASE+20:made.append(x['element_id'])
            fid=x.get('sub_type')
            if isinstance(fid,str) and re.fullmatch('[0-9a-f]{32}',fid):
                require(fid in known|fresh_ids,'Missing function '+k+' '+fid)
    require(len(made)==len(set(made)),'Repeated new element')
    ids=[x['uid'] for x in walk(docs[b.HUD]) if x.get('uid')]
    require(len(ids)==len(set(ids)),'Repeated UID')
    after={k:encode(k,d) for k,d in docs.items()}
    require(all(after[k]!=before[k] for k in OLD),'No-op')
    return before,after,guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,WORK)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=WORK,prefix='ProjectMonster02-roster-rotation-')
    elif sys.argv[1]=='verify':r.verify(json.loads((WORK/'checksums.json').read_bytes()))

