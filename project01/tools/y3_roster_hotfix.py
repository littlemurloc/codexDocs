"""Repair confirmation and make reserve controls explicit on map3's roster patch."""
import json,sys,re
from copy import deepcopy
import y3_roster_rotation as q
from y3_roster_rotation import (M,b,r,e,sub,at,args,walk,one,require,ref,ex,lit,I,B,
    text,tup,sha,P,TP,unit,integer,arr,roster,yes,live,uid,group,size,tag,kind)

WORK=q.ROOT/'tmp/roster-confirm'
HAS=q.DO+q.HAS+'.json'
TARGETS={HAS,b.U4,q.CREATE,b.HUD,q.HUD}
ID=2101301100

def active(p,k):
    return b.foreign(q.ACTIVE,100001,p,k)

def repair_owned(t):
    # Match the project's proven single-result predicate. Do not test a nested
    # function return for existence or return from inside an IF body.
    n=e.Nodes(ID)
    found=e.declare(t,'BOOLEAN','已经持有')
    u=e.declare(t,'UNIT_ENTITY','本行武将')
    k=ref('UNIT_NAME','待查类型')
    t['action']=[n.set(found,active(P,k)),
      n.branch([yes(n,found,False)],[
        q.traverse(n,roster(),[n.set(u,q.cell(roster(),q.ROW)),
          n.branch([n.exists(u)],[n.branch([q.own(n,u),
            n.cmp(k,'==',kind(u),'UNIT_CLASS_COMPARE')],[n.set(found,B(True)),n.act('BREAK_LOOP')])])])]),
      n.act(400342,found)]

def repair_creation(t):
    n=e.Nodes(ID+1)
    # Free first hero uses the original slot finder and creation actions.
    gate=t['action'][2]
    args(at(gate,0)).append(n.cmp(size(roster()),'>',I(0)))
    checks=args(at(gate,1,0,0,0,0))
    require(checks[1]['condition_type']=='TYPE_IS_EXIST','creation predicate')
    checks[1]=yes(n,q.has(P,ref('UNIT_NAME','创建的单位类型')))

def report(n,p,label,k):
    name=ex(100003,'GET_UNIT_NAME_BY_TYPE',k)
    return n.act('PRINT_MESSAGE_ACTION_TO_DIALOG',lit(100175,3),
        e.join(e.join('[武将招募] '+label+' ',name),
               e.join(e.join(' 上阵=',e.intstr(q.count(p))),e.join(' 持有=',e.intstr(size(roster(p)))))))

def repair_buy(t):
    n=e.Nodes(ID+2)
    k=ref('UNIT_NAME','招募_所选武将')
    mode=integer('招募_确认模式')
    ok=ref('BOOLEAN','招募_入队成功')
    before=e.declare(t,'INTEGER','创建前持有数')
    u=e.declare(t,'UNIT_ENTITY','核对待命武将')
    validate=at(t['action'][0],1,0,1,1)
    choices=args(at(validate,0,1,0))
    # Only paid offers (including a bond's extra pick) use the mixed-offer checker.
    validator=args(at(validate,0)).pop()
    require(at(validator,0)['sub_type']==e.FIDS[q.CHECK],'offer check')
    args(at(choices[1],0)).append(validator)
    args(at(choices[0],0)).append(n.cmp(q.count(TP),'==',I(0)))
    actions=args(at(validate,1,0,1))
    grant,finish=actions[5:7]
    old_upgrade=at(grant,1,0,1,0)
    original_create=at(grant,2,0)
    confirm=at(grant,2,1)
    args(confirm)[1]=active(TP,k)
    # No upgrade of a stale selection and no credit for a missing unit.
    def valid_reserve(body):
        return n.branch([n.exists(u)],[n.branch(
          [q.own(n,u,TP),tag(n,u),n.cmp(k,'==',kind(u),'UNIT_CLASS_COMPARE')],body)])
    reserve_level=[n.set(u,q.find(TP,k)),valid_reserve([
        n.act('ADD_UNIT_LEVEL',u,I(1)),n.set(ok,B(True)),n.call(q.REFRESH,TP,q.NONE,B(True))])]
    upgrade=n.branch([yes(n,active(TP,k))],[old_upgrade],reserve_level)
    # The creator appends one row. Only that NEW row can count as a bench grant.
    check_reserve=n.branch([n.cmp(mode,'>=',I(2)),yes(n,ok,False),
        n.cmp(size(roster(TP)),'==',ex(100002,'INT_PLUS_ONE',before))],[
          n.set(u,q.cell(roster(TP),size(roster(TP)))),valid_reserve([n.set(ok,B(True))])])
    create=[n.set(before,size(roster(TP))),original_create,confirm,check_reserve]
    do_upgrade=e.declare(t,'BOOLEAN','本次执行升级')
    actions[5:6]=[n.set(do_upgrade,B(False)),n.branch([n.cmp(mode,'>=',I(2))],
        [n.set(do_upgrade,q.has(TP,k))]),n.branch([yes(n,do_upgrade)],[upgrade],create)]
    success=args(at(finish,1))
    close=success[3]
    # A free first pick never enters the optional paid bonus reroll function.
    bonus=e.declare(t,'BOOLEAN','本次保留加选')
    keep_call=at(close,0,0,0)
    require(keep_call['sub_type']=='92fb5b928d25595da71afab068e002e7','bonus')
    args(at(close,0))[:]=[yes(n,bonus,False)]
    success[3:4]=[n.set(bonus,B(False)),n.branch([n.cmp(mode,'>=',I(2))],
        [n.set(bonus,keep_call)]),close]
    # Invalidate the selected type along with the price and current quotation.
    clear=n.act('SET_VARIABLE',ex(100028,1,*args(arr('UNIT_NAME','局内-3选1仆从召唤选择',TP))),
                ex(100116,'NONE_UNIT_KEY'))
    args(at(close,1)).insert(2,clear)
    success.append(n.branch([n.cmp(mode,'==',I(1))],[report(n,TP,'首将已确认',k)],
        [report(n,TP,'招募或升级完成',k)]))
    fail=args(at(finish,2))
    fail.append(report(n,TP,'未入队，报价作废',k))
    # Failure refunds once. Do not leave a clickable stale confirmation open.
    for a in args(at(validate,2))[0:5]:
        c=deepcopy(a)
        c['element_id']=n.node('action_type',0)['element_id']
        fail.append(c)

def repair_hud(ui,t):
    n=e.Nodes(ID+3)
    root=one(x for x in walk(ui) if x.get('uid')==q.PANEL)
    back=b.named(root,'队伍标题底板')
    e.place(back,225,207,378,28,450,220)
    title=b.named(root,'标题')
    e.place(title,185,207,263,23,450,220)
    title['font']=tup('HKSongW9',16)
    btn=b.named(root,'下阵')
    e.place(btn,357,207,86,25,450,220)
    skin=deepcopy(back)
    skin.update(name='下阵底板',uid=uid('下阵底板'),swallow_touches=False)
    e.place(skin,43,12.5,86,25,86,25)
    label=b.named(btn,'下阵文字')
    e.place(label,43,12.5,82,23,86,25)
    label.update(swallow_touches=False,font=tup('HKSongW9',16),text=tup('下阵',False))
    btn['children'].insert(0,skin)
    for j in range(1,11):
        slot=b.named(root,str(j))
        badge=b.named(slot,'待命')
        # One hit target per portrait. Its decorative strip and text never swallow clicks.
        strip=deepcopy(back)
        strip.update(name='待命底板',uid=uid('待命底板'+str(j)),swallow_touches=False,visible=False)
        e.place(strip,37,45,74,24,74,82)
        e.place(badge,37,45,72,22,74,82)
        badge.update(swallow_touches=False,font=tup('HKSongW9',13),text=tup('待命·上阵',False))
        slot['children'].insert(slot['children'].index(badge),strip)
    seq=args(at(t['action'][1],1))
    render=at(seq[3],1,2,1,0,1,0,1,0,1,0,1)
    mark=at(render,9,1,2)
    badge=at(mark,1,0,2)
    strip=ex(100070,'GET_UI_COMP_BY_PATH',P,ref('UI_COMP','当前头像'),text('待命底板'))
    def caption(s):return n.act('SET_UI_COMP_TEXT',P,badge,text(s))
    last=integer('当前出战人数')
    cap=arr('INTEGER','英雄队长上阵数量上限')
    args(at(mark,1)).extend([n.vis(P,strip,True),
        n.branch([n.cmp(last,'>=',cap)],[caption('待命·换将')],[caption('待命·上阵')])])
    args(at(mark,2)).append(n.vis(P,strip,False))
    head=seq[7]
    show=at(head,1,0)
    title_node=at(show,1,0)
    # Address the actual panel's children exactly as the ten avatar slots are addressed.
    button=e.path(P,q.PANEL,'下阵')
    for side in (1,2):
        args(at(show,side,0))[1]=e.path(P,q.PANEL,'标题')
        args(at(show,side,1))[2]=button
    idle=ex(100002,'MATH_OPERATION',integer('有效数量'),lit(100016,'-'),last)
    args(title_node)[2]=e.join(e.join('上阵 ',e.intstr(last)),e.join(e.join('/',e.intstr(cap)),
        e.join(e.join('   待命 ',e.intstr(idle)),e.join('   已招 ',e.join(e.intstr(integer('有效数量')),'/10')))))
    # Recover on the periodic refresh too, even if the initial forced redraw ran before UI creation.
    visible=ex(100001,'GET_UI_COMP_VISIBLE',P,button)
    seq[7]=n.branch([*live(n),n.cmp(q.STAGE_ID,'==',I(1)),n.cmp(last,'>',I(0))],[
        n.branch([q.logic(n,'OR',yes(n,ref('BOOLEAN','强制重绘')),yes(n,visible,False))],
                 args(at(show,1)))],[n.branch([yes(n,visible)],args(at(show,2)))])
    # The list doesn't need a detail widget to display a reserve portrait.
    check=at(seq[3],1,2,1,0,1,0,1,0,0)
    args(check)[:]=[q.logic(n,'OR',at(check,0),tag(n,unit('当前英雄')))]

def build():
    src=json.loads((q.WORK/'checksums.json').read_bytes())
    r.verify(src)
    before={k:(M/k).read_bytes() for k in TARGETS}
    docs={k:json.loads(v) for k,v in before.items()}
    for k,v in docs.items():require(q.encode(k,v)==before[k],k)
    repair_owned(docs[HAS])
    repair_creation(docs[q.CREATE])
    repair_buy(sub(docs[b.U4],'子触发器_263'))
    repair_hud(docs[b.HUD],docs[q.HUD])
    ids=[x['element_id'] for d in docs.values() for x in walk(d) if ID<=x.get('element_id',0)//1000000<ID+4]
    require(len(set(ids))==len(ids)>30,'element IDs')
    for p in (M/'global_trigger').rglob('*.json'):
        require(not re.search(rb'"(?:trigger_id|element_id)"\s*:\s*210130110[0-3]',p.read_bytes()),str(p))
    keys=[x['uid'] for x in walk(docs[b.HUD]) if x.get('uid')]
    require(len(set(keys))==len(keys),'UID collision')
    guards=dict(src['guards'])
    guards.update({'maps/map3/'+k:v for k,v in src['after'].items() if k not in TARGETS})
    active_path=q.FD+'条件判断/判断3选1新增队长类型是否属于队伍类型范围内.json'
    guards['maps/map3/'+active_path]=sha((M/active_path).read_bytes())
    return before,{k:q.encode(k,d) for k,d in docs.items()},guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,WORK)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=WORK,prefix='ProjectMonster02-roster-confirm-')
    elif sys.argv[1]=='verify':r.verify(json.loads((WORK/'checksums.json').read_bytes()))
