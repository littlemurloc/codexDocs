"""Military vault: generate native map3 UI and ECA with project-specific guarded publication."""
import argparse, copy, json, uuid
from collections import defaultdict, Counter
from pathlib import Path
from datetime import datetime
import y3_safezone_skin_switch as s
from y3_safezone_skin_switch import (ex, lit, integer as I, text as T, boolean, tup, walk, ref,
    Nodes, declare, intstr, join, load, sha)
from y3_vault_install import PROJECT as P, PACKAGE, BASE, bind_art, plan, build, DEFAULT, require

M=P/'maps/map3'
D=M/'global_trigger'
FD=D/'function/new/UI'
UI=M/'ui/安全区主界面.json'
TR=D/'trigger/UI/安全区界面风格交互.json'
NAV=FD/'切换安全区外层导航.json'
START=D/'trigger/关卡初始化内容/universe01.json'
HERO=D/'function/new/功能执行/动态创建玩家新队长单位.json'
WIN=D/'function/业务逻辑/存档功能/执行存档-通关信息.json'
WORK=BASE/'tmp/vault-native'
NS='project01/military-vault/v1/'
BASEID=2101219000
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,NS+str(k)))
def icon(k):return icons['vault_'+k]['id']
def val(a):return I(a) if type(a)==int else T(a) if type(a)==str else a
def add(x,y,op='+'):return ex(100002,'MATH_OPERATION',val(x),lit(100016,op),val(y))
def sub(x,y):return add(x,y,'-')
def cat(*args):
    values=[T(str(x)) if type(x) in (str,int) else intstr(x) if x['arg_type']==100002 else x for x in args]
    while len(values)>1:values=[join(values[i],values[i+1]) if i+1<len(values) else values[i] for i in range(0,len(values),2)]
    return values[0]
def rand(end):return ex(100002,'RANDOM_INT',I(1),val(end))
def tab(name,row,column,kind='INTEGER'):
    return ex(dict(INTEGER=100002,STRING=100003,TEXTURE=100115)[kind],'GET_'+kind+'_TABLE_VAR_ND',
              lit(100011,tables['军藏_'+name]['tid']),val(row),val(column))
def rows(name):return tables['军藏_'+name]['table_data']['data'][2:]
def kv(key,kind='INTEGER'):return ex(100002 if kind=='INTEGER' else 100003,'GET_'+kind+'_KV',p,T('军藏_'+key))
def put(k,v):return n.put(p,'军藏_'+k,val(v))
def get(row,col='进度',slot=20,kind='INTEGER'):
    return ex(dict(INTEGER=100002,STRING=100003,BOOLEAN=100001)[kind],'GET_PLAYER_SAVE_TABLE_VALUE_'+kind,
              p,lit(100247,slot),val(row),op_arg=[T(col),None],op_arg_enable=[True,False])
RESOURCES={
    1:('寻宝券','iiRfZgFOUQmOTPiAT0K8vQ','ticket'),
    2:('遗物券','uK7QtVXnXxyOG7JUUmEBLw','spirit'),
    3:('军藏积分','yyfMzXwpXeuzvtGOb0Jv9g','points')}
PAY='8f9f2473383411f09212016b93b697fc'
CREDIT='f07ea05beb8311ef9dd8c9d99dd9e729'
def res(i):return lit(100037,RESOURCES[i][1])
def balance(i):return ex(100002,'F2I',ex(100000,'GET_ROLE_RES',p,res(i)))
def grant(i,amount):
    return n.act('CALL_TRIGGER_FUNC',ex(100177,CREDIT,p,res(i),ex(100000,'I2F',val(amount)),
                 op_arg=[None],op_arg_enable=[False]),call_rt_arg_idxes=[])
def debit(i,cost,success):
    # Evaluate the mutating public deduction function exactly once, after validation.
    paid=ex(100001,PAY,res(i),ex(100000,'I2F',val(cost)),p,
            op_arg=[None],op_arg_enable=[False],call_rt_index=0)
    return iff(eq(paid,boolean(True)),success)
def save(row,value,col='进度'):
    return call('保存记录' if col=='记录' else '保存数值',row,col,value)
def has_record(row):
    data=ex(100011,'GET_PLAYER_SAVE_DATA_TABLE_VALUE',p,lit(100247,20))
    return n.cond('TABLE_HAS_KEY',ex(100011,'GET_TABLE_TABLE_VAR_1D',data,val(row)),T('记录'))
def cmp(a,op,b):
    aa=val(a)
    return n.cmp(aa,op,val(b),{100001:'BOOL_COMPARE',100003:'STRING_COMPARE'}.get(aa['arg_type'],'FLOAT_COMPARE'))
def eq(a,b):return cmp(a,'==',b)
def iff(c,yes,no=()):return n.branch(c if type(c)==list else [c],yes,no)
def setv(v,x):return n.set(v,val(x))
def loop(v,start,end,acts):return n.act('FOR_INT_DO_ACTION',v,val(start),val(end),ex(100022,1,*acts))
def msg(x):return n.notify(p,x)
def field(k):return lit(100070,uid(k))
def label(k,*a):return n.label(p,uid(k),cat(*a))
def vis(k,b):return n.vis(p,uid(k),b)
def enable(k,b):return n.act('SET_UI_COMP_ENABLE',p,field(k),boolean(b))
def pic(k,img):return n.act('SET_UI_COMP_IMAGE_NEW',p,field(k),lit(100115,img) if type(img)==int else img)
def fid(name):return uuid.uuid5(uuid.NAMESPACE_URL,NS+'fn/'+name).hex
def call(name,*args,player=None):return n.call(fid(name),player or p,*map(val,args))
def begin(name,comment,*params):
    global doc,n,p
    full='军藏_'+name
    s.FIDS[full]=fid(name)
    number=BASEID+len(functions)+1
    doc=s.function(template,full,number,[('PLAYER','执行玩家')]+[(('STRING' if k in ['字段','文本值'] else 'INTEGER'),k)for k in params],comment)
    functions[FD/(full+'.json')]=doc
    n=Nodes(number)
    p=ref('PLAYER','执行玩家')
    return [ex(100003,2,tup('STRING',k,'local')) if k in ['字段','文本值'] else ref('INTEGER',k)for k in params]
def local(k,t='INTEGER'):
    v=declare(doc,t,k)
    if t=='STRING':v['sub_type']=2
    return v
def emit(*a):doc['action'].extend(a)
def bykey(v,branches,default=()):
    # Balanced comparisons keep the editor's nesting depth bounded.
    if not branches:return list(default)
    if len(branches)==1:
        k,actions=branches[0]
        return [iff(eq(v,k),actions,default)]
    i=len(branches)//2
    return [iff(cmp(v,'<',branches[i][0]),bykey(v,branches[:i],default),bykey(v,branches[i:],default))]
def total():return add(add(get(11),get(12)),get(13))
def own(i):return get(i,'藏品')
def relic(i):return get(i,'遗物')
def reset_modal():return [vis(k,False) for k in ['确认层','结果层','说明层']]+[put('确认',0)]
def archive(out):
    for path in [P/'archive/archive.json',M/'archive.json']:
        a=load(path);slots=a['archive_slots']
        require('20' not in slots and all(x['value']!='configMilitaryVault' for x in slots.values()),path)
        slots['20']=dict(slots['16'],key=20,name='playerMilitaryVault',value='configMilitaryVault',
                         desc='军藏宝库独立进度、藏品、遗物、阵位与最近50笔记录')
        out[path]=a
    target=P/'archive/init_tables/configMilitaryVault.json'
    require(not target.exists(),target)
    data=[['key','进度','藏品','遗物','携带','待领','记录'],['int']*6+['string']]
    data.extend([[str(i),'0','0','0','0','0','无'] for i in range(1,51)])
    out[target]=dict(column_width={},table_type=0,tid=uid('archive'),table_data=dict(column_desc={},data=data,key=[0]))

# Slot 20. 进度: 1 ticket, 2 relic, 3 points, 4 first single spent, 5 high win remainder,
# 6 access, 7 history head, 8 history length, 11..13 draws, 21..23 pity, 31..34 capped attributes.
def economy():
    for fn,arg in [('保存记录','文本值'),('保存数值','目标值')]:
        row,column,value=begin(fn,'只写军藏存档20。先取得目标值，再按项目存档惯例移除旧键并写入。','行号','字段',arg)
        kwargs=dict(op_arg=[column,None],op_arg_enable=[True,False])
        remove=n.act('REMOVE_PLAYER_SAVE_TABLE_VALUE',p,lit(100247,20),row,**kwargs)
        emit(iff([cmp(row,'>=',1),cmp(row,'<=',50)],[
            iff(has_record(row),[remove]) if fn=='保存记录' else remove,
            n.act('SET_PLAYER_SAVE_TABLE_VALUE',p,lit(100247,20),row,value,**kwargs)]))
    [stage,claim,prev,third]=begin('结算发券','胜利登记，成功领奖后结清一次。只接受第1章已配置难度。',
                                   '难度','领奖','原领奖状态','首达三星')
    normal=local('寻宝券');gold=local('遗物券');cnt=local('高难进度')
    read=lambda c:tab('通关发券',stage,c)
    pending=get(stage,'待领')
    threshold=tab('规则','高难每券胜场','数值')
    emit(iff([cmp(stage,'>=',1),cmp(stage,'<=',len(rows('通关发券')))],[
        iff(eq(claim,0),[iff(eq(pending,0),[iff(eq(prev,0),[save(stage,sub(4,add(third,third)),'待领')],[save(stage,sub(3,add(third,third)),'待领')])])],
        [iff([cmp(pending,'>',0),cmp(threshold,'>',0)],[
            setv(normal,read('常规寻宝券')),setv(gold,0),setv(cnt,add(get(5),read('高难计次'))),
            iff(n.cond('OR',ex(100021,1,eq(pending,2),eq(pending,4))),[setv(normal,add(normal,read('首通寻宝券'))),setv(gold,read('首通遗物券'))]),
            iff([cmp(pending,'>',2),eq(third,1)],[setv(gold,add(gold,read('三星遗物券')))]),
            iff(cmp(cnt,'>=',threshold),[setv(cnt,sub(cnt,threshold)),setv(gold,add(gold,1))]),
            save(stage,0,'待领'),save(5,cnt),grant(1,normal),iff(cmp(gold,'>',0),[grant(2,gold)]),
            put('本次寻宝券',normal),put('本次遗物券',gold),
            n.act('CALL_TRIGGER_FUNC',ex(100177,'c38cdfb8fb6011efbbdf456182e68a34',p,T('green'),
                cat('军藏入库    寻宝券 +',normal,'    遗物券 +',gold),op_arg=[None],op_arg_enable=[False]),call_rt_arg_idxes=[])
        ])])]))
    begin('写入记录','最近50笔操作，满后循环覆盖。')
    head=local('记录位置')
    emit(setv(head,add(get(7),1)),iff(cmp(head,'>',50),[setv(head,1)]),save(head,kv('本笔','STRING'),'记录'),
         iff(has_record(head),[iff(eq(get(head,'记录',kind='STRING'),kv('本笔','STRING')),[
             save(7,head),iff(cmp(get(8),'<',50),[save(8,add(get(8),1))])])]))
    begin('汇总属性','持有量乘以单件整数增量，先合计再封顶。')
    for j,(_,name,den,cap) in enumerate(rows('属性上限')):
        a=local(name);emit(setv(a,0))
        for i,row in enumerate(rows('藏品'),1):
            if int(row[4+j]):emit(setv(a,add(a,add(own(i),tab('藏品',row[0],['生命增量','物攻增量','护甲增量','攻速增量'][j]),'*'))))
        emit(iff(cmp(a,'>',int(cap)),[setv(a,int(cap))]),save(31+j,a))
    begin('战前快照','每次正式关卡进入时为该玩家冻结收藏加成。')
    for j in range(4):emit(put('快照'+str(j),get(31+j)))

def chest(presentation=None):
    pool,num=begin('开启宝箱','锁定池后顺序预抽，全部命中后再扣券。首单独立，分池计算保底。','宝箱','抽数')
    cost=local('消耗');pity=local('保底进度');count=local('池内累计');gain=local('新增积分')
    roll=local('随机值');tier=local('目标档');pick=local('候选序号');item=local('掉落编号');i=local('抽次')
    good=local('有效抽数');first=local('首单');node=local('节点积分')
    poolread=lambda key:tab('宝箱池',pool,key)
    grades=['N','R','SR','SSR','UR']
    choose=[]
    for k in (1,2,3):
        bands=[]
        for g,grade in enumerate(grades,1):
            candidates=[idx for idx,r in enumerate(rows('藏品'),1)if int(r[2])==k and r[3]==grade]
            if candidates:bands.append((g,[setv(pick,rand(len(candidates))),*bykey(pick,[(idx,[setv(item,code)])for idx,code in enumerate(candidates,1)])]))
        choose.append((k,bykey(tier,bands)))
    normal=[setv(roll,rand(10000))]
    for g,grade in enumerate(grades,1):
        normal+=[iff([eq(tier,0),cmp(roll,'<=',poolread(grade))],[setv(tier,g)]),setv(roll,sub(roll,poolread(grade)))]
    preview=[setv(tier,0),setv(item,0),iff(eq(first,1),[setv(tier,4)],
            [iff(cmp(add(pity,1),'>=',poolread('保底抽数')),
                [iff(cmp(rand(10000),'<=',poolread('保底UR万分比')),[setv(tier,5)],[setv(tier,4)])],normal)]),
            *bykey(pool,choose),iff(cmp(item,'>',0),[setv(good,add(good,1)),iff(cmp(tier,'>=',4),[setv(pity,0)],[setv(pity,add(pity,1))]),
            n.act('SET_ENTITY_KV',p,cat('军藏_掉落',i),item)])]
    result=local('记录文字','STRING')
    visual=presentation.draw_state() if presentation else None
    apply=[]
    for idx,(code,name,k,g,*_) in enumerate(rows('藏品'),1):
        feedback=visual(i,idx,name,g) if visual else []
        apply.append((idx,[*feedback,iff(cmp(own(idx),'>=',tab('品质兑换',g,'持有上限')),
            [setv(gain,add(gain,tab('品质兑换',g,'满级折算'))),n.act('SET_ENTITY_KV',p,cat('军藏_结果',i),cat(name,' · 折算 +',tab('品质兑换',g,'满级折算')))],
            [save(idx,add(own(idx),1),'藏品'),n.act('SET_ENTITY_KV',p,cat('军藏_结果',i),cat(name,'  ',own(idx),'/',tab('品质兑换',g,'持有上限')))]),
            n.act('SET_ENTITY_KV',p,cat('军藏_图',i),tab('藏品',code,'展示图标','TEXTURE')),
            iff(eq(num,1),[setv(result,cat(result,' ',name))])]))
    commit=[setv(item,ex(100002,'GET_INTEGER_KV',p,cat('军藏_掉落',i))),*bykey(item,apply),
            iff(eq(num,10),[setv(result,cat(result,'-',item))]),
            setv(count,add(count,1)),setv(gain,add(gain,poolread('每抽积分')))]
    for m in rows('单池累计奖励'):
        commit.append(iff(eq(count,int(m[0])),[setv(node,add(node,tab('单池累计奖励',int(m[0]),'奖励积分')))]))
    emit(setv(first,0),iff(eq(num,1),[setv(cost,poolread('单抽券')),iff(eq(get(4),0),[setv(first,1)])],[setv(cost,poolread('十连券'))]),
        iff([cmp(total(),'>=',poolread('解锁总抽数')),cmp(cost,'>',0),cmp(balance(1),'>=',cost)],[
        setv(pity,get(add(20,pool))),setv(count,get(add(10,pool))),setv(good,0),setv(gain,0),setv(node,0),
        loop(i,1,num,preview),iff(eq(good,num),[debit(1,cost,[
            iff(eq(num,10),[setv(result,intstr(pool))],[setv(result,cat(tab('宝箱池',pool,'名称','STRING'),' ×',num))]),
            *([put('最高档',0)] if presentation else []),loop(i,1,num,commit),
            save(add(10,pool),count),save(add(20,pool),pity),iff(eq(first,1),[save(4,1)]),
            grant(3,add(gain,node)),
            iff(eq(num,10),[put('本笔',cat(result,'-',add(gain,node)))],[put('本笔',cat(result,'    +',add(gain,node),'积分'))]),
            call('写入记录'),
            call('汇总属性'),call('刷新界面'),call('展示结果',num,gain,node)
        ])],[msg('奖池配置异常，本次未扣券')])],[msg('宝箱尚未解锁或寻宝券不足')]))

def relics(presentation=None):
    begin('寻访英魂','仅抽未持有遗物。品阶抽空后剔除该档，集齐不扣券。')
    pool=local('剩余权重');roll=local('随机值');grade=local('品质序号');idx=local('遗物编号')
    bands=[];select=[];initial=[setv(pool,0),setv(grade,0),setv(idx,0)]
    for k,(g,_) in enumerate(rows('遗物品质'),1):
        subtotal=local(g+'可选权重');initial.append(setv(subtotal,0))
        weight=tab('遗物品质',g,'基础权重')
        candidates=[]
        for j,(code,name,rarity,_,_,_) in enumerate(rows('遗物'),1):
            if g!=rarity:continue
            w=tab('遗物',code,'档内权重')
            initial.append(iff(eq(relic(j),0),[setv(subtotal,add(subtotal,w))]))
            candidates.append(iff([eq(idx,0),eq(relic(j),0)],[iff(cmp(roll,'<=',w),[setv(idx,j)],[setv(roll,sub(roll,w))])]))
        initial.append(iff(cmp(subtotal,'>',0),[setv(pool,add(pool,weight))]))
        select.append(iff([eq(grade,0),cmp(subtotal,'>',0)],[iff(cmp(roll,'<=',weight),[setv(grade,k)],[setv(roll,sub(roll,weight))])]))
        bands.append((k,[setv(roll,rand(subtotal)),*candidates]))
    cost=tab('规则','遗物单抽券','数值')
    emit(*initial,iff(cmp(pool,'>',0),[iff([cmp(cost,'>',0),cmp(balance(2),'>=',cost)],[
        setv(roll,rand(pool)),*select,*bykey(grade,bands),
        iff(cmp(idx,'>',0),[debit(2,cost,[save(idx,1,'遗物'),put('遗物',idx),
            call('刷新界面'),put('本笔',cat('寻访英魂    ',kv('遗物名称','STRING'))),call('写入记录'),
            label('提示','新获得  ',kv('遗物名称','STRING'),'    可选择携带位置')])],[msg('抽取失败，未扣券')])
    ],[msg('遗物券不足')])],[msg('遗物已集齐')]))
    [mode]=begin('管理携带','选择空槽放入，替换或卸下时再次确认。只写携带位。','操作')
    item=kv('遗物');slot=kv('槽');old=get(slot,'携带');already=local('所在槽')
    emit(setv(already,0))
    for j in range(1,4):emit(iff(eq(get(j,'携带'),item),[setv(already,j)]))
    remove=[save(slot,0,'携带'),call('刷新界面')]
    replace=[save(slot,item,'携带'),call('刷新界面')]
    confirm=lambda mode,title,description:[put('确认',mode),put('原槽',old),put('候选',item),
        *([vis('兑换预览',True),label('确认生效',''),label('确认操作','确认卸下' if mode==3 else '确认更换')] if presentation else []),
        label('确认标题',title),label('确认信息',description),label('确认明细','仅保存携带位置，遗物机制暂未开放'),put('弹窗',1),vis('确认层',True)]
    emit(iff(eq(relic(item),1),[iff(eq(mode,0),[
        iff(cmp(already,'>',0),[put('槽',already),*confirm(3,'卸下遗物',cat('从第 ',already,' 槽卸下 ',kv('遗物名称','STRING')))],
        [iff(eq(old,0),replace,confirm(2,'更换遗物',cat('用 ',kv('遗物名称','STRING'),' 替换第 ',slot,' 槽的遗物')))])],
        [iff([eq(item,kv('候选')),eq(old,kv('原槽'))],[
            iff([eq(mode,3),eq(already,slot)],remove),
            iff([eq(mode,2),eq(already,0)],replace)])])],[msg('尚未获得该遗物')]))

def exchange(presentation=None):
    [mode]=begin('藏品兑换','按当前存量和属性上限预览，确认时复查。','操作')
    item=kv('藏品');cost=kv('价格');amount=own(item)
    inc=[local('净增'+str(j)) for j in range(4)]
    summary=local('属性变化','STRING')
    preview=[setv(summary,'')]
    for j,(_,name,den,cap) in enumerate(rows('属性上限')):
        delta=inc[j]
        preview.extend([setv(delta,kv('增量'+str(j))),
            iff(cmp(add(get(31+j),delta),'>',int(cap)),[setv(delta,sub(int(cap),get(31+j)))]),
            setv(summary,cat(summary,name,' +',delta,'  '))])
    preview.extend([iff([eq(x,0)for x in inc],[setv(summary,'各项加成已封顶，兑换仅增加持有量')]),
        label('确认标题','兑换  ',kv('藏品名称','STRING')),
        label('确认信息','持有 ',amount,' → ',add(amount,1),'     积分 ',balance(3),' → ',sub(balance(3),cost)),
        label('确认明细',summary,'\n生命、物攻、攻速每 1 点为 0.001%   护甲每 1 点为 0.01'),
        put('候选',item),put('确认',1),put('弹窗',1),vis('确认层',True)])
    if presentation:preview=presentation.exchange_preview(item,cost,amount,inc,summary)
    emit(iff([cmp(cost,'>',0),cmp(balance(3),'>=',cost),cmp(amount,'<',kv('上限')),
              cmp(total(),'>=',tab('宝箱池',kv('池'),'解锁总抽数'))],[
        iff(eq(mode,0),preview,[iff(eq(item,kv('候选')),[debit(3,cost,[
            save(item,add(amount,1),'藏品'),
            put('本笔',cat('兑换 ',kv('藏品名称','STRING'),'    −',cost,' 积分')),call('写入记录'),call('汇总属性'),
            call('刷新界面'),msg('兑换成功')])])])],[msg('未解锁、已满级或积分不足')]))

INK=(32,55,46,255);GOLD=(139,81,33,255);RED=(144,46,28,255);GREEN=(30,117,74,255)
LIGHT=(255,236,185,255);MUTE=(78,89,79,255)
def pos(r):
    x,y,w,h=r
    return (x+w/2,1080-y-h/2,w,h)
def grid(g,i):
    columns=g.get('列数',1)
    return [g['起点'][0]+i%columns*g.get('列距',0),g['起点'][1]+i//columns*g.get('行距',0),*g['尺寸']]
def attach(parent,k,node):
    node['uid']=uid(k)
    require(k not in ui_nodes,k)
    ui_nodes[k]=node
    parent['children'].append(node)
    return node
def layer(parent,k,show=False):
    a=s.node(k,7,k,960,540,1920,1080,visible=show)
    return attach(parent,k,a)
def txt(parent,k,r,word='',size=27,color=INK):
    return attach(parent,k,s.label(k,k,word,*pos(r),size,color))
def img(parent,k,r,id):
    return attach(parent,k,s.image(k,k,id,*pos(r)))
def evt(k):
    events.append(k)
    return [s.event('军藏_'+k+'__'+uid(k)[:8])]
def btn(parent,k,r,word,primary=False,size=30):
    skin,cap,c=(134221605,(123,32,123,32),LIGHT) if primary else (134262507,(28,21,28,21),INK)
    a=s.button(k,k,word,*pos(r),skin,134262507,cap,c,size)
    a['is_scale9_enable']=True
    a['event_list']=evt(k)
    if primary:a['disabled_cap_insets']=tup(28,21,28,21)
    return attach(parent,k,a)
def block(parent,k,r):
    a=s.node(k,1,k,*pos(r));a['swallow_touches']=True
    for state in ('normal','suspend','press','disabled'):
        a[state+'_picture']=134226870
        a[state+'_color']=tup(255,255,255,0)
    if k!='遮罩' and not k.endswith('拦截'):a['event_list']=evt(k)
    return attach(parent,k,a)
def controls(out):
    d=load(UI);out[UI]=d;root=d['children'][0]
    skins=next(x for x in root['children']if x['name']=='风格外观模板')
    for j in range(1,9):
        skin=next(a for a in skins['children']if a['name']=='皮肤'+str(j))
        old=next(a for a in skin['children']if a['name']=='营地兵种入口')
        k='军藏入口'+str(j);b=copy.deepcopy(old);b.update(name='军藏宝库',children=[],event_list=evt(k))
        s.place(b,*pos(L['营地']['皮肤6' if j==6 else '其余七套']))
        for state in ('normal','press','disabled','suspend'):b[state+'_text']=tup('军藏宝库',False)
        attach(skin,k,b)
        entries[old['uid']]=b['uid']
    root=layer(root,'军藏宝库')
    block(root,'遮罩',[0,0,1920,1080]);common=L['公共']
    img(root,'宣纸底板',common['底板'],134239407)
    txt(root,'库名',common['标题'],'军藏宝库',57)
    for i,name in enumerate(['宝箱','藏品图鉴','英魂遗物'],1):
        r=grid(common['页签'],i-1)
        btn(root,'切页'+str(i),r,name)
        txt(root,'当前页'+str(i),[r[0],121,212,28],'◆',21,GOLD)
    btn(root,'关闭',common['关闭'],'×',size=38)
    img(root,'券图',[1194,66,48,48],icon('ticket'))
    txt(root,'券余额',[1246,59,218,62],size=27)
    img(root,'积分图',[1466,65,48,48],icon('points'))
    txt(root,'积分余额',[1510,59,272,62],size=27)
    sel=layer(root,'选池区')
    for i,row in enumerate(rows('宝箱池'),1):
        x,y,w,h=grid(L['选池'],i-1);k=str(i)
        btn(sel,'选池'+k,[x,y,w,h],'')
        img(sel,'缩略图'+k,[x+20,y+24,165,138],row[-2])
        txt(sel,'宝箱名称'+k,[x+176,y+34,220,60],row[1]+'宝箱',36)
        txt(sel,'池状态'+k,[x+170,y+98,224,56],size=23,color=GOLD)
    a=layer(root,'宝箱页');r=L['宝箱']
    img(a,'宝箱插画',r['插画'],icon('scene1'))
    txt(a,'保底',r['保底'],size=30,color=GOLD)
    txt(a,'累计',r['全池进度'],size=27)
    btn(a,'单抽',r['单抽'],'开启一次');btn(a,'十连',r['十连'],'开启十次',True)
    txt(a,'单价',[586,992,440,40],size=22);txt(a,'十价',[1090,992,440,40],size=22)
    btn(a,'概率',[1550,908,152,74],'概率公示',size=24);btn(a,'记录',[1710,908,134,74],'记录',size=25)
    btn(a,'节点',[100,794,320,60],'累计奖励',size=25)
    a=layer(root,'图鉴页');r=L['藏品图鉴']
    txt(a,'图鉴标题',r['标题'],size=35)
    for j in range(12):
        x,y,w,h=grid(r['藏品'],j);k=str(j+1)
        btn(a,'格'+k,[x,y,184,206],'')
        img(a,'藏图'+k,[x+28,y+11,128,128],rows('藏品')[j][-1])
        txt(a,'藏名'+k,[x+5,y+137,174,33],size=22)
        txt(a,'藏量'+k,[x+5,y+168,174,28],size=20,color=GOLD)
    btn(a,'加成',r['收藏加成'],'收藏加成')
    img(a,'藏品特写',[1429,174,300,300],icon('col001'))
    txt(a,'名称',r['名称'],size=36);txt(a,'持有',r['持有'],size=27,color=GOLD)
    for j in range(4):txt(a,'属性'+str(j),grid(r['属性'],j),size=26)
    btn(a,'兑换',r['兑换'],'兑换一件',True)
    txt(a,'兑换价',[1310,971,532,52],size=24,color=GOLD)
    a=layer(root,'遗物页');r=L['英魂遗物']
    txt(a,'携带标题',r['携带标题'],'携带遗物   ·   先选位置，再选遗物。选择已携带的遗物可卸下',27)
    for j in range(3):
        x,y,w,h=grid(r['槽位'],j);k=str(j+1)
        btn(a,'槽'+k,[x,y,w,h],'')
        img(a,'槽图'+k,[x+18,y+18,78,78],icon('ding'))
        txt(a,'槽名'+k,[x+92,y+20,250,74],size=26)
    txt(a,'遗物标题',r['图鉴标题'],size=30)
    for j,g in enumerate(['R','SR','SSR','UR']):
        txt(a,'品阶'+g,grid(r['品质'],j),g,32,[GREEN,(52,89,145,255),(121,77,142,255),RED][j])
    for j,idx in enumerate(order):
        x,y,w,h=grid(r['遗物'],j);k=str(idx)
        img(a,'遗图'+k,[x+3,y+3,86,86],rows('遗物')[idx-1][-1])
        txt(a,'遗态'+k,[x+45,y+49,44,40],'◆',29,LIGHT)
        block(a,'遗选'+k,[x,y,w,h])
    btn(a,'寻访',r['抽取'],'寻访一次   ·   1 券',True)
    btn(a,'遗概率',[510,904,190,78],'概率公示',size=26);btn(a,'遗记录',[710,904,160,78],'记录',size=26)
    img(a,'遗物特写',[1318,182,424,424],icon('rel001'))
    txt(a,'遗物名称',r['名称'],size=39);txt(a,'遗物持有',r['持有'],size=28,color=GOLD)
    txt(a,'机制提示',r['提示'],'仅开放收藏及携带，机制暂未生效',26,MUTE)
    btn(a,'携带',r['携带'],'',True);txt(a,'携带文本',r['携带'],'携带',32,LIGHT)
    txt(root,'提示',[854,986,970,43],size=22,color=RED)
    for k in ['确认层','结果层','说明层']:
        a=layer(root,k);block(a,k+'拦截',[0,0,1920,1080])
        img(a,k+'纸',L['十连结果']['底板'] if k=='结果层' else [300,116,1320,850],134239407)
        if k=='确认层':
            txt(a,'确认标题',[440,238,1040,88],size=48)
            txt(a,'确认信息',[396,382,1128,94],size=33,color=GOLD)
            txt(a,'确认明细',[372,504,1176,162],size=26)
            btn(a,'取消',[520,746,390,96],'取消');btn(a,'确定',[1006,746,390,96],'确定',True)
        elif k=='结果层':
            txt(a,'结果标题',[430,144,1060,90],'开箱所得',44)
            for j in range(10):
                x,y,w,h=grid(L['十连结果']['结果格'],j)
                b=layer(a,'结果'+str(j+1))
                img(b,'所得图'+str(j+1),[x+14,y,176,176],icon('col001'))
                txt(b,'所得名'+str(j+1),[x-28,y+183,260,52],size=21)
            b=layer(a,'单件')
            img(b,'所得单图',[804,326,312,312],icon('col001'))
            txt(b,'所得单名',[566,650,788,78],size=32)
            txt(a,'结果积分',L['十连结果']['积分'],size=30,color=GOLD)
            btn(a,'前往图鉴',L['十连结果']['图鉴'],'前往图鉴');btn(a,'返回',L['十连结果']['返回'],'返回宝箱',True)
        else:
            txt(a,'说明标题',[410,178,1100,94],size=44)
            for i in range(6):txt(a,'说明'+str(i),[352,286+i*81,1216,80],size=23,color=INK if i%2==0 else GOLD)
            btn(a,'上页',[448,824,274,82],'上一页');btn(a,'知道',[769,824,382,82],'知道了',True)
            btn(a,'下页',[1196,824,274,82],'下一页')

def refresh():
    num,gain,node=begin('展示结果','逐抽原序展示，同名藏品按每次入库时的持有量显示。','抽数','积分','节点')
    for i in range(1,11):
        k=str(i)
        emit(iff(eq(num,10),[vis('结果'+k,True),pic('所得图'+k,ex(100115,'GET_TEXTURE_KV',p,T('军藏_图'+k))),
             label('所得名'+k,kv('结果'+k,'STRING'))],[vis('结果'+k,False)]))
    emit(iff(eq(num,1),[vis('单件',True),pic('所得单图',ex(100115,'GET_TEXTURE_KV',p,T('军藏_图1'))),
        label('所得单名',kv('结果1','STRING'))],[vis('单件',False)]),
        label('结果积分','获得积分 +',gain,'    累计节点 +',node,'    当前积分 ',balance(3)),put('弹窗',2),vis('结果层',True))

    begin('刷新界面','显示玩家实际持有和当前选中对象。')
    pool=kv('池');item=kv('藏品');rel=kv('遗物');page=kv('页')
    poolread=lambda key:tab('宝箱池',pool,key)
    emit(label('提示',''),label('积分余额','军藏积分  ',balance(3)),iff(eq(page,3),
        [pic('券图',icon('spirit')),label('券余额','遗物券  ',balance(2))],
        [pic('券图',icon('ticket')),label('券余额','寻宝券  ',balance(1))]))
    for i,k in enumerate(['宝箱页','图鉴页','遗物页'],1):
        emit(iff(eq(page,i),[vis(k,True),vis('当前页'+str(i),True)],[vis(k,False),vis('当前页'+str(i),False)]))
    emit(iff(eq(page,3),[vis('选池区',False)],[vis('选池区',True)]))
    for j in (1,2,3):
        status='池状态'+str(j);limit=tab('宝箱池',j,'解锁总抽数')
        emit(iff(cmp(total(),'<',limit),[label(status,'累计 ',limit,' 抽解锁')],
               [iff(eq(pool,j),[label(status,'◆  已选  ·  ',get(10+j),' 抽')],[label(status,'累计 ',get(10+j),' 抽')])]))
    emit(iff(eq(page,1),[
        pic('宝箱插画',tab('宝箱池',pool,'宝箱插画','TEXTURE')),label('累计','全部宝箱累计  ',total(),' 抽\n通关可获寻宝券'),
        label('单价','消耗寻宝券 × ',poolread('单抽券')),label('十价','消耗寻宝券 × ',poolread('十连券')),
        iff(cmp(total(),'<',poolread('解锁总抽数')),[label('保底','还差 ',sub(poolread('解锁总抽数'),total()),' 抽解锁'),enable('单抽',False),enable('十连',False)],
           [iff(eq(get(4),0),[label('保底','首次单抽必得 SSR    ·    本池保底 ',sub(poolread('保底抽数'),get(add(20,pool))),' 抽')],
            [label('保底','再开 ',sub(poolread('保底抽数'),get(add(20,pool))),' 次必得 SSR 或以上')]),
            *[iff(cmp(balance(1),'>=',poolread(c)),[enable(k,True)],[enable(k,False)]) for k,c in [('单抽','单抽券'),('十连','十连券')]]])
    ]))
    emit(iff(eq(page,2),[call('藏品图鉴')]),iff(eq(page,3),[call('遗物图鉴')]))

    begin('藏品图鉴','按池分组，独立读取当前件数及四项属性。')
    groups=defaultdict(list);details=[]
    for idx,(code,name,k,g,*attrs) in enumerate(rows('藏品'),1):
        j=int(k);cell=str((idx-1)%12+1)
        cap=tab('品质兑换',g,'持有上限');cost=tab('品质兑换',g,'兑换价')
        im=tab('藏品',code,'展示图标','TEXTURE')
        groups[j]+=[pic('藏图'+cell,im),label('藏名'+cell,name),
            iff(eq(item,idx),[label('藏量'+cell,'◆ ',g,'   ',own(idx),'/',cap)],[label('藏量'+cell,g,'   ',own(idx),'/',cap)])]
        acts=[put('上限',cap),put('价格',cost),put('藏品名称',name),pic('藏品特写',im),
              label('名称',g,'  ',name),label('持有','持有  ',own(idx),' / ',cap),
              iff(cmp(own(idx),'>=',cap),[label('兑换价','已满级  ·  重复获得折算 ',tab('品质兑换',g,'满级折算'),' 积分'),enable('兑换',False)],
              [iff(cmp(total(),'<',poolread('解锁总抽数')),[label('兑换价','该宝箱尚未解锁'),enable('兑换',False)],
              [iff(cmp(balance(3),'<',cost),[label('兑换价','需 ',cost,' 积分  ·  还差 ',sub(cost,balance(3))),enable('兑换',False)],
                  [label('兑换价','消耗 ',cost,' 积分'),enable('兑换',True)])])])]
        for i,(_,title,den,_) in enumerate(rows('属性上限')):
            inc=int(attrs[i]);rate=inc/int(den)
            display=f'{rate:.2f}' if i==2 else f'{rate*100:.3f}%'
            acts+=[put('增量'+str(i),inc),label('属性'+str(i),title+'    '+('每件 +'+display if inc else '—'))]
        details.append((idx,acts))
    emit(label('图鉴标题',tab('宝箱池',pool,'名称','STRING'),'藏品    ·    12 件'),
         *bykey(pool,list(groups.items())),*bykey(item,details))
    begin('遗物图鉴','展示剩余数量、当前携带和可抽取品质权重。')
    amount=local('已收藏');equipped=local('已携带');emit(setv(amount,0),setv(equipped,0))
    details=[];slotacts=[];weight=local('剩余总权重')
    emit(setv(weight,0))
    for g,_ in rows('遗物品质'):
        emit(put('剩余'+g,0))
    for idx,(code,name,g,role,w,_) in enumerate(rows('遗物'),1):
        tex=tab('遗物',code,'展示图标','TEXTURE')
        emit(iff(eq(relic(idx),1),[setv(amount,add(amount,1)),vis('遗态'+str(idx),True)],
                 [vis('遗态'+str(idx),False),put('剩余'+g,add(kv('剩余'+g),1))]))
        details.append((idx,[pic('遗物特写',tex),put('遗物名称',name),label('遗物名称',g,'  ',name,'  ·  ',role)]))
        slotacts.append((idx,[put('槽名称',name),n.put(p,'军藏_槽图片',tex)]))
    for g,_ in rows('遗物品质'):
        emit(iff(cmp(kv('剩余'+g),'>',0),[setv(weight,add(weight,tab('遗物品质',g,'基础权重')))]))
    emit(put('总权重',weight))
    for i in range(1,4):
        k=str(i);index=get(i,'携带')
        emit(iff(eq(index,rel),[setv(equipped,i)]),
             iff(eq(index,0),[pic('槽图'+k,icon('ding')),put('槽名称','空位 '+k)],
                 [*bykey(index,slotacts),pic('槽图'+k,ex(100115,'GET_TEXTURE_KV',p,T('军藏_槽图片')))]),
             iff(eq(kv('槽'),i),[label('槽名'+k,'◆ ',kv('槽名称','STRING'))],[label('槽名'+k,kv('槽名称','STRING'))]))
    emit(*bykey(rel,details),label('遗物标题','英魂遗物     ',amount,' / 40     ·     ◆ 已获得'),
         iff(eq(relic(rel),1),[enable('携带',True),iff(eq(equipped,0),[label('遗物持有','已获得    将放入第 ',kv('槽'),' 槽'),label('携带文本','携带')],
             [label('遗物持有','已携带    第 ',equipped,' 槽'),label('携带文本','卸下')])],
             [enable('携带',False),label('遗物持有','未获得'),label('携带文本','未获得')]),
         iff([cmp(amount,'<',40),cmp(balance(2),'>=',1)],[enable('寻访',True)],[enable('寻访',False)]))

def help_pages():
    [mode]=begin('说明与记录','概率、节点、加成和最近50笔操作。翻阅记录不写入任何进度。','类别')
    pool=kv('池');head=local('记录位置');offset=local('偏移')
    emit(vis('说明层',True),vis('上页',False),vis('下页',False))
    for i in range(6):emit(label('说明'+str(i),''))
    acts=[]
    for j,r in enumerate(rows('宝箱池'),1):
        odds='     '.join(f'{g}  {int(x)/100:g}%' for g,x in zip(['N','R','SR','SSR','UR'],r[8:]))
        acts.append((j,[label('说明标题',r[1]+'宝箱 · 概率公示'),label('说明0',odds),
            label('说明1',f'最多 {r[6]} 抽保底    SSR {100-int(r[7])/100:g}%    UR {int(r[7])/100:g}%'),
            label('说明2','同一品质内等概率，抽到 SSR 或 UR 时重置当前池保底。'),
            label('说明3','全池首次成功单抽固定 SSR，十连不会消耗首单资格。'),
            label('说明4','十连按当前池连续开启十次。满级藏品自动折算积分。'),
            label('说明5','寻宝券来自常规通关及首通。')]))
    emit(iff(eq(mode,1),bykey(pool,acts)))
    acts=[label('说明标题','单池累计奖励'),label('说明0','每个宝箱独立累计，达到节点自动发放积分。')]
    for j,r in enumerate(rows('单池累计奖励'),1):
        acts.append(iff(cmp(get(add(10,pool)),'>=',int(r[0])),[label('说明'+str(j),r[0]+' 抽     +'+r[1]+' 积分     已达成')],
                        [label('说明'+str(j),r[0]+' 抽     +'+r[1]+' 积分     未达成')]))
    acts.append(label('说明5','百抽徽记    ',tab('单池累计奖励',100,cat(tab('宝箱池',pool,'名称','STRING'),'徽记'),'STRING')))
    emit(iff(eq(mode,2),acts))
    emit(iff(eq(mode,3),[label('说明标题','收藏加成 · 正式武将'),
         *[label('说明'+str(j),r[1],'    ',get(31+j),' / ',r[3],'    ',('每点 0.01' if j==2 else '每点 0.001%')) for j,r in enumerate(rows('属性上限'))],
         label('说明5','下次进入正式关卡时生效，不作用于士兵。')]))
    acts=[label('说明标题','遗物寻访 · 剩余权重'),label('说明4','当前品阶概率 = 有效权重 ÷ 剩余总权重，同品阶未持有项等概率。'),
          label('说明5','首通、首次三星和高难胜场可获得遗物券。集齐后停止抽取。')]
    for j,(g,w)in enumerate(rows('遗物品质')):
        acts.append(iff(eq(kv('剩余'+g),0),[label('说明'+str(j),g+'   已集齐')],
            [label('说明'+str(j),g,'    ',kv('剩余'+g),' 件    权重 ',w,' / ',kv('总权重'))]))
    emit(iff(eq(mode,4),acts))
    page=kv('记录页')
    # Ten-draw history: pool-id, 10 stable COL indices in order, total points.
    # Plain-text singles, relics, exchanges and earlier history remain readable.
    raw=local('记录原文','STRING');display=local('记录显示','STRING')
    local('记录分段','STRING');doc['var_data'][1]['记录分段']=12
    parts=tup('STRING','记录分段','local')
    part=lambda i:ex(100003,2,parts,val(i))
    size=ex(100002,'LEN_OF_VAR',ex(100081,1,parts))
    idx=local('记录编号');pos=local('记录抽次');key=local('记录藏品键','STRING')
    require(all(row[0]==f'COL{i:03}' for i,row in enumerate(rows('藏品'),1)),'藏品编号与存档不一致')
    pool_id=n.cond('OR',ex(100021,1,*[eq(part(0),str(i))for i in (1,2,3)]))
    decode=[setv(display,cat(tab('宝箱池',ex(100002,'STR_TO_INT',part(0)),'名称','STRING'),' ×10    +',part(11),'积分    ')),
        loop(pos,1,10,[setv(idx,ex(100002,'STR_TO_INT',part(pos))),
            iff(eq(pos,6),[setv(display,cat(display,'\n'))]),
            iff([cmp(idx,'>=',1),cmp(idx,'<=',len(rows('藏品')))],[
                iff(cmp(idx,'<',10),[setv(key,cat('COL00',idx))],[setv(key,cat('COL0',idx))]),
                setv(display,cat(display,'  ',tab('藏品',key,'名称','STRING')))],
                [setv(display,cat(display,'  未知藏品'))])])]
    read_record=iff(has_record(head),[
        setv(raw,get(head,'记录',kind='STRING')),setv(display,raw),
        n.act('SET_VARIABLE_STR_LIST',ex(100167,1,parts),raw,T('-')),
        iff(eq(size,12),[iff(pool_id,decode)])],[setv(display,'此笔历史记录缺失，请以实际入库为准')])
    acts=[label('说明标题','军藏记录    第 ',add(page,1),' 页'),setv(offset,add(page,5,'*')),
          iff(cmp(page,'>',0),[vis('上页',True)]),iff(cmp(add(offset,5),'<',get(8)),[vis('下页',True)]),
          iff(eq(get(8),0),[label('说明0','暂无记录')])]
    for j in range(5):
        acts+=[iff(cmp(add(offset,j),'<',get(8)),[setv(head,sub(get(7),add(offset,j))),
            iff(cmp(head,'<',1),[setv(head,add(head,50))]),read_record,label('说明'+str(j),display)])]
    emit(iff(eq(mode,5),acts))


def navigation(presentation=None):
    begin('打开宝库','只认第一章 N1 胜利或该关历史通关记录，无需领奖，不追发旧券。')
    emit(iff([cmp(get(6),'!=',2),cmp(get(1,'奖励领取状态',9),'>',0)],[save(6,2)]),
        iff(eq(get(6),2),[put('池',1),put('页',1),put('藏品',1),put('遗物',1),put('槽',1),
             put('忙',0),put('弹窗',0),*reset_modal(),*(presentation.on_open() if presentation else []),
             call('刷新界面'),vis('军藏宝库',True),put('开启',1)],
             [msg('军藏宝库未解锁，请先通关第1章 N1 难度')]))
    [code]=begin('交互','只在对应页接受操作，二次确认校验原对象，交易执行期间屏蔽重复入口。','按钮编号')
    page=kv('页');pool=kv('池')
    refresh=[call('刷新界面')]
    options={}
    def route(k,acts,pg=0,modal=0):
        conditions=[eq(kv('弹窗'),modal)]
        if pg:conditions.append(eq(page,pg))
        options[k]=[iff(conditions,acts)]
    route('关闭',[put('开启',0),vis('军藏宝库',False)])
    for j in range(1,4):
        route('切页'+str(j),[put('页',j),*refresh])
        route('选池'+str(j),[iff(cmp(page,'<=',2),[put('池',j),put('藏品',1+(j-1)*12),*refresh])])
        route('槽'+str(j),[put('槽',j),iff(cmp(get(j,'携带'),'>',0),[put('遗物',get(j,'携带'))]),*refresh],3)
    for j in range(1,13):
        route('格'+str(j),[put('藏品',add(add(sub(pool,1),12,'*'),j)),*refresh],2)
    for j in range(1,41):
        route('遗选'+str(j),[put('遗物',j),*refresh],3)
    route('单抽',[call('开启宝箱',pool,1)],1);route('十连',[call('开启宝箱',pool,10)],1)
    route('兑换',[call('藏品兑换',0)],2)
    route('寻访',[call('寻访英魂')],3);route('携带',[call('管理携带',0)],3)
    for k,m,pg in [('概率',1,1),('节点',2,1),('加成',3,2),('遗概率',4,3),('记录',5,1),('遗记录',5,3)]:
        route(k,[put('记录页',0),put('弹窗',3),call('说明与记录',m)],pg)
    for k,step in [('上页',-1),('下页',1)]:
        after=add(kv('记录页'),step)
        route(k,[iff([cmp(after,'>=',0),cmp(add(after,5,'*'),'<',get(8))],[put('记录页',after),call('说明与记录',5)])],modal=3)
    close=[put('弹窗',0),*reset_modal()]
    for k,m in [('知道',3),('取消',1),('返回',2)]:route(k,close,modal=m)
    route('前往图鉴',[*close,put('页',2),*([put('藏品',kv('高亮藏品'))] if presentation else []),*refresh],modal=2)
    route('确定',[put('弹窗',0),vis('确认层',False),
          iff([eq(page,2),eq(kv('确认'),1)],[call('藏品兑换',1)]),
          iff([eq(page,3),cmp(kv('确认'),'>=',2)],[call('管理携带',kv('确认'))]),put('确认',0)],modal=1)
    if presentation:route('跳过',presentation.finish(),modal=4)
    clicks=[k for k in events if not k.startswith('军藏入口')]
    require(set(clicks)==set(options),set(clicks)^set(options))
    emit(iff([n.cond('HAS_KV_ANY',p,T('军藏_开启')),eq(kv('开启'),1),eq(kv('忙'),0)],
        [put('忙',1),*bykey(code,[(i,options[k])for i,k in enumerate(clicks,1)]),put('忙',0)]))
    return clicks

def renumber(o,serial):
    for v in walk(o):
        if 'element_id' in v:
            serial.serial+=1;v['element_id']=serial.serial

END=D/'trigger/UI/通关结算信息.json'
def n1_hook():
    global n,p
    tr=load(END)
    win=tr['sub_trigger']['498086070']['action'][0]
    require(win['action_type']=='IF_THEN_ELSE' and '是否胜利' in str(win['args_list'][0]),'胜利结算入口不匹配')
    yes=win['args_list'][1]['args_list']
    require('胜利' in str(yes[0]) and fid('保存数值') not in str(yes),'胜利结算已变更')
    n=Nodes(BASEID+204);p=ex(100025,'GET_CLIENT_ROLE')
    chapter=ex(100003,'7d5c80a8f8e311efb25ff97912079429',ex(900002,'GET_CURRENT_LEVEL'),
               call_rt_index=0,op_arg=[],op_arg_enable=[])
    difficulty=ex(100002,6,tup('INTEGER','玩家挑战难度'))
    required=[eq(chapter,'1'),eq(difficulty,1),
              eq(ex(100001,'VARIABLE',tup('BOOLEAN','局内招募_正式关卡')),boolean(True)),
              eq(ex(100001,'VARIABLE',tup('BOOLEAN','镜像挑战模式')),boolean(False)),
              cmp(get(6),'!=',2)]
    yes.append(iff(required,[save(6,2),msg('第1章 N1 通关，军藏宝库已开放')]))
    return tr

def hooks(out,clicks):
    global n,p
    nav=load(NAV);out[NAV]=nav
    n=Nodes(BASEID+200)
    def sync(o):
        if isinstance(o,list):
            for a in list(o):
                sync(a)
                if isinstance(a,dict) and a.get('action_type')=='SET_UI_COMP_VISIBLE':
                    key=a['args_list'][2]['args_list'][0]
                    if isinstance(key,str) and key in entries:
                        o.append(n.vis(a['args_list'][0],entries[key],a['args_list'][1]))
        if isinstance(o,dict):
            for a in o.values():sync(a)
    sync(nav['action'])
    p=ref('PLAYER','执行玩家')
    nav['action'][0:0]=[vis('军藏宝库',False),put('开启',0)]
    for key in entries.values():require(str(nav).count(key)==2,key)
    tr=load(TR);out[TR]=tr
    subs=tr['sub_trigger'];sample=subs['2101119108']
    for j,k in enumerate(['入口',*clicks]):
        num=BASEID+300+j;n=Nodes(num);p=ex(100025,'TRIGGER_PLAYER')
        part=copy.deepcopy(sample)
        keys=[key for key in events if key.startswith('军藏入口')] if j==0 else [k]
        part.update(trigger_name='军藏_'+k,trigger_id=num,
             event=[n.node('event_type','TRIGGER_COMPONENT_EVENT',lit(100067,ui_nodes[x]['event_list'][0]['name']))for x in keys],
             action=[call('交互',j) if j else call('打开宝库')])
        renumber(part,n);subs[str(num)]=part
        tr['action'][0]['args_list'][1]['args_list'].append(num)
    # Match the existing store's chapter/difficulty row before registering a pending clear.
    win=load(WIN);out[WIN]=win;n=Nodes(BASEID+201);p=ref('PLAYER','执行玩家')
    target=next(v['args_list']for v in walk(win) if v.get('arg_type')==100022 and v.get('args_list') and
        '原始领奖状态' in str(v['args_list'][0]) and v['args_list'][0].get('action_type')=='SET_VARIABLE')
    row=ex(100002,'ITER_TABLE_KEY_INT')
    prev=ref('INTEGER','原始领奖状态')
    claim=ref('BOOLEAN','领奖行为')
    extra=declare(win,'INTEGER','军藏三星标记')
    third=get(row,'3星奖励领取状态',9,'BOOLEAN')
    yes=eq(claim,boolean(True))
    formal=ex(100001,'VARIABLE',tup('BOOLEAN','局内招募_正式关卡'))
    mirror=ex(100001,'VARIABLE',tup('BOOLEAN','镜像挑战模式'))
    target.insert(1,iff([eq(ex(100003,2,tup('STRING','关卡编号','local')),'1'),
                    cmp(row,'>=',1),cmp(row,'<=',15),eq(row,ex(100002,'STR_TO_INT',ex(100003,2,tup('STRING','难度编号','local'))))],
            [iff(eq(third,boolean(True)),[setv(extra,1)],[setv(extra,0)]),
             iff(yes,[call('结算发券',row,1,prev,extra)],
                 [iff([eq(formal,boolean(True)),eq(mirror,boolean(False))],[call('结算发券',row,0,prev,extra)])])]))
    # Freeze before the stage-zero event, apply only to real owned captains.
    start=load(START);out[START]=start;n=Nodes(BASEID+202)
    group=next(v for v in walk(start['action'][0]) if v.get('action_type')=='PICK_PLAYER_DO_ACTION')['args_list'][0]
    seq=start['action'][1]['args_list'][1]['args_list']
    ix=next(i for i,v in enumerate(seq)if type(v)==dict and v.get('action_type')=='SEND_CUSTOM_EVENT')
    seq.insert(ix,iff([eq(formal,boolean(True)),eq(mirror,boolean(False))],[
        n.act('PICK_PLAYER_DO_ACTION',group,ex(100022,1,call('战前快照',player=ex(100025,'PICKED_PLAYER'))))]))
    hero=load(HERO);out[HERO]=hero;n=Nodes(BASEID+203)
    p=ref('PLAYER','执行玩家');unit=ex(100006,11,tup('UNIT_ENTITY','玩家队伍单位','local'))
    seq=next(v['args_list']for v in walk(hero) if v.get('arg_type')==100022 and
             any(type(x)==dict and x.get('action_type')=='GROUP_ADD_UNIT' and '玩家队伍单位' in str(x) for x in v['args_list']))
    ix=next(i for i,v in enumerate(seq) if v.get('action_type')=='GROUP_ADD_UNIT')
    applies=[]
    for j,(attr,title,den,cap) in enumerate(rows('属性上限')):
        # Engine percentages use 100 for 100%, armor is flat.
        value=ex(100000,'ARITHMETIC_OPERATION',kv('快照'+str(j)),lit(100017,'/'),lit(100000,float(den) if j==2 else int(den)/100))
        applies.append(iff(cmp(kv('快照'+str(j)),'>',0),[n.act('ADD_ATTR',unit,lit(100300,'ATTR_BONUS' if j==2 else 'ATTR_ALL_RATIO'),lit(100042,attr),value)]))
    seq.insert(ix,iff([eq(formal,boolean(True)),eq(mirror,boolean(False)),n.cond('HAS_KV_ANY',p,T('军藏_快照0')),
            n.cond('PLAYER_COMPARE',ex(100025,'OWNER_PLAYER',unit),lit(100035,'=='),p)],
            [iff(n.cond('HAS_KV_ANY',unit,T('军藏_已赋值')),[],[n.put(unit,'军藏_已赋值',I(1)),*applies])]))

def generate():
    global tables,template,icons,functions,ui_nodes,events,entries,order,L
    tables=bind_art(build(DEFAULT))
    require('高难累计奖励' not in load(M/'tables/关卡介绍奖励表.json')['table_data']['data'][0],
            '已迁移至关卡奖励物编，请勿覆盖为旧版直接发券逻辑')
    require(not plan(P,tables),'军藏配表发生变化')
    icons=load(PACKAGE/'y3-icons.json');L=load(PACKAGE/'layout-1920x1080.json')
    order=sorted(range(1,41),key=lambda j:['R','SR','SSR','UR'].index(rows('遗物')[j-1][2]))
    functions={};ui_nodes={};events=[];entries={};template=load(NAV)
    out={}
    archive(out);controls(out);economy();chest();relics();exchange();refresh();help_pages()
    clicks=navigation()
    for path,f in functions.items():
        require(not path.exists(),path)
        # Break shared expression references before assigning per-node IDs.
        out[path]=json.loads(json.dumps(f))
        renumber(out[path],Nodes(f['trigger_id']))
    hooks(out,clicks);out[END]=n1_hook()
    fi=FD/'index.txt';index=load(fi);out[fi]=index
    for path in functions:
        require(path.name not in index,path)
        index[path.name]=max(index.values())+1
    ids=[a['uid']for a in walk(out[UI])if 'uid' in a and 'children'in a]
    keys={a['uid']for a in ui_nodes.values()}
    require(all(ids.count(k)==1 for k in keys),'duplicate controls')
    for path,f in functions.items():
        for v in walk(out[path]):
            if v.get('arg_type')==100070 and v.get('sub_type')==1:require(v['args_list'][0] in keys,v)
            if v.get('arg_type')==100177:require(v['sub_type'] in {o['func_id']for o in functions.values()}|{'c38cdfb8fb6011efbbdf456182e68a34'},v)
    print(len(out),'files',len(functions),'functions',len(keys),'controls',len(events),'buttons')
    return out

def encode(data):
    if data.get('is_func') and data.get('func_name','').startswith('军藏_'):
        return (json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    return json.dumps(data,ensure_ascii='archive_slots' in data or 'children' in data,indent=4,separators=(', ',': ')).encode()

def verified_input(path, *stages):
    """Verify a legacy upgrade input without retaining earlier candidate trees."""
    key=path.relative_to(P).as_posix()
    for stage in stages:
        manifest=WORK/stage/'manifest.json'
        if not manifest.is_file():
            continue
        entry=load(manifest).get(key)
        if entry is not None:
            raw=path.read_bytes()
            require(sha(raw)==entry[1], '版本与发布清单不一致，停止升级 '+key)
            return json.loads(raw)
    raise ValueError('缺少前置版本的发布清单 '+key)

def stage_n1(history=False):
    global template,functions,events,icons,L,ui_nodes,entries,order,tables
    tables=bind_art(build(DEFAULT))
    icons=load(PACKAGE/'y3-icons.json');L=load(PACKAGE/'layout-1920x1080.json')
    order=sorted(range(1,41),key=lambda j:['R','SR','SSR','UR'].index(rows('遗物')[j-1][2]))
    functions={};ui_nodes={};events=[];entries={};template=load(NAV)
    economy();chest();relics();exchange();refresh();help_pages()
    if not history:
        controls({});navigation()
    out={} if history else {END:n1_hook()}
    names=('保存记录','写入记录','开启宝箱','说明与记录') if history else ('打开宝库','结算发券')
    for k in names:
        path=FD/('军藏_'+k+'.json')
        raw=verified_input(path,'.')
        f=json.loads(json.dumps(functions[path]))
        require((f['func_id'],f['trigger_id'])==(raw['func_id'],raw['trigger_id']),path)
        renumber(f,Nodes(f['trigger_id']))
        out[path]=f
    return out

def main():
    import sys
    history='--history' in sys.argv
    builder=(lambda:stage_n1(True)) if history else stage_n1 if '--n1' in sys.argv else generate
    dest=WORK/'history-fix-v1' if history else WORK/'n1' if builder==stage_n1 else WORK
    if '--install' not in sys.argv:
        out=builder()
        files={}
        for path,data in out.items():
            rel=path.relative_to(P).as_posix()
            target=dest/'after'/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            if path.exists():
                original=path.read_bytes()
                before=dest/'before'/rel
                before.parent.mkdir(parents=True,exist_ok=True)
                before.write_bytes(original)
            else:original=None
            raw=encode(data)
            target.write_bytes(raw)
            files[rel]=[sha(original) if original else None,sha(raw)]
        (dest/'manifest.json').write_bytes(s.encode(files))
        return
    files=load(dest/'manifest.json')
    require(not list((P/'lock').glob('*.lock')),'编辑器正在运行')
    targets=builder()
    require(set(files)=={f.relative_to(P).as_posix()for f in targets},'变更范围不一致')
    for path,data in targets.items():
        rel=path.relative_to(P).as_posix()
        require(path.resolve().is_relative_to(P.resolve()),rel)
        require(files[rel]==[sha(path.read_bytes()) if path.exists() else None,sha(encode(data))],rel)
    for path,data in targets.items():
        require(not list((P/'lock').glob('*.lock')),'编辑器正在运行')
        rel=path.relative_to(P).as_posix()
        require(files[rel][0]==(sha(path.read_bytes()) if path.exists() else None),rel)
        tmp=path.with_suffix('.vault_tmp')
        with tmp.open('xb')as f:f.write(encode(data))
        tmp.replace(path)
    for rel,(_,h) in files.items():require(sha((P/rel).read_bytes())==h,rel)
    print('Y3 文件全部回读一致')
if __name__=='__main__':main()
