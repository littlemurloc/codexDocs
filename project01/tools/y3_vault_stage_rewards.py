"""Chapter reward preview and claim receipts in the existing map3 controls."""
from collections import Counter
import sys,json
import y3_military_vault as v
from y3_military_vault import (M,D,UI,WORK,P,uid,load,walk,require,ex,tup,eq,cmp,iff,
    vis,label,tab,get,kv,put,add,sub,boolean)
import y3_vault_jade_v2 as jade

DEST=WORK/'stage-rewards'
EVENT=D/'trigger/UI/初始化主要事件处理.json'
REFRESH=D/'function/业务逻辑/UI刷新&表现处理/动态刷新界面-关卡选择界面.json'
REPORT='964a7e59-1ce1-5d95-baea-65bb3f3c129e'
PANEL='军藏通关预览'
CLICK='819798373'
AWARD=v.FD/'军藏_结算发券.json'
def one(seq):
    a,=seq
    return a
def ui(board):
    def node(prefix):
        return one(x for x in walk(board) if x.get('uid','').startswith(prefix) and 'children'in x)
    stage=node('1002b2')
    require(stage['size']['items']==[1274,614] and uid(PANEL) not in str(board),PANEL)
    # Keep all twelve visible difficulty cells and the original confirmation target.
    for prefix,x,y in [('955d70',270,257),('c8479b',270,92),('f4b4da',270,73)]:
        a=node(prefix);v.s.place(a,x,y,*a['size']['items'],540,424)
    for prefix,x,y in [('ea2609',829,99),('cb94ec',1150,99),('e271a6',984,99)]:
        a=node(prefix);v.s.place(a,x,y,*a['size']['items'],1274,614)
    root=v.s.node(PANEL,7,PANEL,997,174,526,70,visible=False)
    v.s.place(root,997,174,526,70,1274,614);root['uid']=uid(PANEL)
    stage['children'].append(root)
    def append(a,x,y,w,h):
        require(x-w/2>=0 and x+w/2<=526 and y-h/2>=0 and y+h/2<=70,a['name'])
        a['uid']=uid(a['name'])
        root['children'].append(v.s.place(a,x,y,w,h,526,70))
    def txt(name,x,y,w,size,color,text=''):
        a=v.s.label(name,name,text,x,y,w,29,size,color)
        a['font']=tup('MSYH',size)
        append(a,x,y,w,29)
    def image(name,x,y,key):
        append(v.s.image(name,name,v.icon(key),x,y,28,28),x,y,28,28)
    image('军藏寻宝图',22,53,'ticket')
    txt('军藏常规',131,53,185,19,v.GREEN)
    txt('军藏首通',376,53,293,18,v.GOLD)
    image('军藏遗物图',22,17,'spirit')
    txt('军藏附加',279,17,480,18,v.INK)
    return {n['uid']for n in [root,*root['children']]}
def preview():
    # Use the same selected chapter and difficulty as the original reward grid.
    chapter=ex(100003,2,tup('STRING','跳转的关卡'))
    difficulty=ex(100003,2,tup('STRING','所选关卡难度编号','local'))
    row=ex(100002,'STR_TO_INT',difficulty)
    def number(k):return tab('通关发券',row,k)
    done=get(row,'奖励领取状态',9)
    stars=get(row,'3星奖励领取状态',9,'BOOLEAN')
    threshold=tab('规则','高难每券胜场','数值')
    wins=get(5)
    high=iff(cmp(add(wins,1),'>=',threshold),
         [label('军藏附加','高难 ',wins,' / ',threshold,' 胜  ·  本次通关额外获得遗物券 ×1')],
         [label('军藏附加','高难 ',wins,' / ',threshold,' 胜  ·  再胜 ',sub(threshold,wins),' 场获得遗物券 ×1')])
    bonus=iff(cmp(number('三星遗物券'),'>',0),[
        iff(eq(stars,boolean(True)),[label('军藏附加','首次三星  ·  遗物券已领取')],
            [label('军藏附加','首次三星额外获得遗物券 ×',number('三星遗物券'))])],
        [iff(eq(number('高难计次'),1),[high],
             [label('军藏附加','本难度无三星券奖励  ·  N11 起累计高难胜场')])])
    first=iff(eq(done,0),[label('军藏首通','首通另得 寻宝券 ×',number('首通寻宝券'),'  遗物券 ×',number('首通遗物券'))],
        [iff(eq(done,1),[label('军藏首通','首通奖励待领取')],[label('军藏首通','首通奖励已领取')])])
    return [vis(PANEL,False),iff(eq(chapter,'1'),[
        iff([cmp(row,'>=',1),cmp(row,'<=',len(v.rows('通关发券')))],[
            label('军藏常规','每次通关 寻宝券 ×',number('常规寻宝券')),first,bonus,vis(PANEL,True)])])]
def actions(node,i=1):return node['args_list'][i]['args_list']
def patch_award(doc):
    # This branch already set the transient quantities following the two currency operations.
    branch=one(a['args_list'] for a in walk(doc['action']) if a.get('arg_type')==100022
        and any(x.get('action_type')=='SET_ENTITY_KV' and '本次遗物券' in str(x) for x in a['args_list']))
    require(branch[-1]['action_type']=='CALL_TRIGGER_FUNC' and '军藏入库' in str(branch[-1]),'入库消息已变')
    def receipt(*s):return v.n.label(v.p,REPORT,v.cat(*s))
    branch.append(iff(cmp(kv('本次遗物券'),'>',0),
        [receipt('已入库   寻宝券 +',kv('本次寻宝券'),'    遗物券 +',kv('本次遗物券'))],
        [receipt('已入库   寻宝券 +',kv('本次寻宝券'))]))
def set_context(number,player):
    v.n=v.Nodes(number);v.p=player
def build():
    require('高难累计奖励' not in load(M/'tables/关卡介绍奖励表.json')['table_data']['data'][0],
            '已改用原关卡奖励表和奖励物编，不再重装旧发券方案')
    v.icons=load(v.PACKAGE/'y3-icons.json')
    v.tables={f.stem:load(f)for f in (M/'tables').glob('军藏_*.json')}
    require(not v.plan(P,v.bind_art(v.build(v.DEFAULT))),'发券配置变化')
    for name in ('关卡介绍奖励表','关卡介绍星级奖励表'):
        levels=load(M/('tables/'+name+'.json'))['table_data']['data'][2:]
        require([x[:3]for x in levels[:15]]==[x[:3]for x in v.rows('通关发券')],name)
    require(REPORT in str(load(M/'ui/通关记录界面.json')),'战报字段已变')
    out={f:load(f) for f in (UI,REFRESH,EVENT,AWARD)}
    for f,doc in out.items():require(v.encode(doc)==f.read_bytes(),f)
    keys=ui(out[UI])
    f=out[REFRESH];set_context(2101224101,v.ref('PLAYER','执行玩家'))
    require('TRIGGER_UI_EVENT' in str(f) and 'challengeIndex' in str(f),'关卡刷新已变')
    f['action'].insert(0,vis(PANEL,False))
    subs=out[EVENT]['sub_trigger'];click=subs[CLICK]
    set_context(2101224102,ex(100025,'TRIGGER_PLAYER'))
    guard=click['action'][1]
    require(guard['action_type']=='IF_THEN_ELSE' and '1002b2c6' in str(guard['args_list'][0]),'关卡选择已变')
    actions(guard).extend(preview())
    set_context(2101224103,v.ref('PLAYER','执行玩家'))
    patch_award(out[AWARD])
    for path,d in out.items():
        ids=Counter(x['element_id'] for x in walk(d) if 'element_id'in x)
        old=Counter(x['element_id'] for x in walk(load(path)) if 'element_id'in x)
        require(all(ids[k]==n for k,n in old.items()),'原节点丢失')
        require(all(n==1 or old[k]==n for k,n in ids.items()),'新增ID重复')
        require(json.loads(json.dumps(d))==d,'回读')
    print('preview controls',len(keys),'files',len(out))
    return out
if __name__=='__main__':jade.publish('--install' in sys.argv,build,DEST)
