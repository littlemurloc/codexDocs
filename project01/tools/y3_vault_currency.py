"""Stage and publish the currency integration on the verified vault + N1 + history build."""
import copy,json,sys
from collections import Counter
import y3_military_vault as v
import y3_vault_cheat as cheat
from y3_military_vault import P,D,FD,WORK,RESOURCES,ex,lit,I,T,load,sha,require,walk,iff,eq,cmp,setv
DEST=WORK/'currency-v1'
CAMP=P/'campinfo.json'
SLOT=P/'archive/init_tables/configPlayerCurrencyInfo.json'
BOOT=D/'trigger/New trigger.json'
PUBLIC=D/'function/业务逻辑/存档功能/执行存档-货币.json'
PAYMENT=D/'function/业务逻辑/条件检查合法性/检测【局外】货币扣除是否成功.json'
VERSION='军藏货币迁移版'
NAMES=('结算发券','开启宝箱','寻访英魂','藏品兑换','展示结果','刷新界面','藏品图鉴','遗物图鉴')

def encode(f,a):
    if f in (CAMP,SLOT):return json.dumps(a,ensure_ascii=True,indent=4,separators=(', ',': ')).encode()
    return v.encode(a)

def definitions(out):
    camp=out[CAMP]=load(CAMP)
    resources=camp['role_res_types']
    prototype=resources[-1]['items'][1]
    require(prototype['name']=='练兵材料' and prototype['is_coin'],CAMP)
    config=out[SLOT]=load(SLOT)
    grid=config['table_data']['data']
    require(grid[0][12]=='玩家账号等级' and grid[2][0]=='1',SLOT)
    for name,key,icon in RESOURCES.values():
        require(not any(x['items'][0]==key or x['items'][1]['name']==name for x in resources),name)
        resources.append(v.tup(key,dict(prototype,key=key,name=name,default=0.0,icon_id=v.icon(icon))))
    for j,name in enumerate([r[0] for r in RESOURCES.values()]+[VERSION],13):
        require(all(row[j] is None for row in grid) and name not in grid[0],name)
        grid[0][j]=name
        grid[1][j]='int' if name==VERSION else 'float'
        grid[2][j]='0'

def currency_box(a):
    boxes=[x for x in walk(a) if x.get('action_type')=='STORAGE_BOX' and x['enable'] and
           any(y.get('action_type')=='ROLE_SET_RES' and 'AjoR2kAWEfCQUtk7L0BqqT' in str(y) for y in x['args_list'][1]['args_list'] if isinstance(y,dict))]
    require(len(boxes)==1,BOOT)
    return boxes[0]['args_list'][1]['args_list']

def extend(a,actions):
    ids=[x['element_id'] for x in walk(a) if 'element_id' in x]
    start=a['trigger_id']
    serial=v.Nodes(start)
    serial.serial=max(i for i in ids if i//1000000==start)
    fresh=json.loads(json.dumps(actions))
    v.renumber(fresh,serial)
    require(serial.serial//1000000==start,'节点编号超出范围')
    return fresh

def public(out):
    a=out[PUBLIC]=load(PUBLIC)
    require(a['func_id']==v.CREDIT and load(PAYMENT)['func_id']==v.PAY,'公共函数已变化')
    src=a['action'][9]
    require('食物材料' in str(src) and len(a['action'])==12,PUBLIC)
    extra=[]
    for i,(name,_,_) in RESOURCES.items():
        branch=copy.deepcopy(src)
        args=branch['args_list']
        args[0]['args_list'][0]['args_list'][2]=v.res(i)
        assign=args[1]['args_list'][0]
        require(assign['action_type']=='SET_VARIABLE' and '货币字段名称' in str(assign),name)
        assign['args_list'][1]=T(name)
        args[1]['args_list']=[assign]
        extra.append(branch)
    a['action'][10:10]=extend(a,extra)

def bootstrap(out):
    a=out[BOOT]=load(BOOT)
    steps=currency_box(a)
    require(len(steps)==15 and VERSION not in str(a),BOOT)
    n=v.n=v.Nodes(a['trigger_id'])
    p=v.p=ex(100025,'PICKED_PLAYER')
    pending=v.declare(a,'INTEGER','军藏货币待迁移')
    slot=lit(100247,8)
    table=ex(100011,'GET_TABLE_TABLE_VAR_1D',ex(100011,'GET_PLAYER_SAVE_DATA_TABLE_VALUE',p,slot),I(1))
    def has(name):return n.cond('TABLE_HAS_KEY',table,T(name))
    def opts(name):return dict(op_arg=[T(name),None],op_arg_enable=[True,False])
    def current(name):return ex(100000,'GET_PLAYER_SAVE_TABLE_VALUE_FLOAT',p,slot,I(1),**opts(name))
    def write(name,x):return n.act('SET_PLAYER_SAVE_TABLE_VALUE',p,slot,I(1),x,**opts(name))
    def remove(name):return n.act('REMOVE_PLAYER_SAVE_TABLE_VALUE',p,slot,I(1),**opts(name))
    # Initialize missing fields and replace zero defaults only before the marker is set.
    # Keep existing non-zero balances on an interrupted first login. Never add legacy amounts.
    migrate=[];restore=[];checks=[]
    for i,(name,_,_) in RESOURCES.items():
        old=ex(100000,'I2F',v.get(i))
        migrate.append(iff(has(name),[iff(eq(current(name),lit(100000,0.0)),[remove(name),write(name,old)])],
                            [write(name,old)]))
        checks.append(has(name))
        restore.append(n.act('ROLE_SET_RES',p,v.res(i),current(name)))
    migrate.append(iff(checks,[iff(has(VERSION),[remove(VERSION)]),write(VERSION,I(1))]))
    actions=[setv(pending,1),iff(has(VERSION),[iff(cmp(v.get(1,VERSION,8),'>=',1),[setv(pending,0)])]),
             iff(eq(pending,1),migrate),*restore]
    steps.extend(extend(a,actions))

def build():
    v.tables=v.bind_art(v.build(v.DEFAULT))
    v.icons=load(v.PACKAGE/'y3-icons.json');v.L=load(v.PACKAGE/'layout-1920x1080.json')
    v.order=sorted(range(1,41),key=lambda j:['R','SR','SSR','UR'].index(v.rows('遗物')[j-1][2]))
    v.functions={};v.template=load(v.NAV)
    v.economy();v.chest();v.relics();v.exchange();v.refresh()
    out={}
    definitions(out);public(out);bootstrap(out)
    for name in NAMES:
        f=FD/('军藏_'+name+'.json')
        original=v.verified_input(f,'history-fix-v1','n1','.')
        new=json.loads(json.dumps(v.functions[f]))
        v.renumber(new,v.Nodes(new['trigger_id']))
        require(all(original[k]==new[k] for k in original if k!='action'),name)
        out[f]=new
    a=out[cheat.TARGET]=v.verified_input(cheat.TARGET,'numpad8')
    steps=cheat.branch(a)
    require(all(v.fid('保存数值') in str(x) for x in steps[-5:-2]),'旧补给分支已变化')
    for old,new in zip(steps[-5:-2],cheat.additions(a)[:3]):
        old['args_list']=new['args_list']
    for f,doc in out.items():
        require(f.resolve().is_relative_to(P.resolve()) and encode(f,load(f))==f.read_bytes(),f)
        def duplicates(d):
            c=Counter(x['element_id'] for x in walk(d) if 'element_id' in x)
            return {k:v for k,v in c.items() if v>1}
        require(duplicates(load(f))==duplicates(doc),f)
    return out

def main(install):
    def offline():require(not list((P/'lock').glob('*.lock')),'请先关闭编辑器')
    if install:offline()
    docs=build()
    manifest={}
    for f,doc in docs.items():
        r=f.relative_to(P).as_posix()
        data=encode(f,doc);before=f.read_bytes()
        manifest[r]=[sha(before),sha(data)]
        require(before!=data and json.loads(data)==doc,r)
        for side,raw in [('before',before),('after',data)]:
            dest=DEST/side/r
            if install:require(dest.read_bytes()==raw,r)
            else:
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(raw)
    if not install:
        (DEST/'manifest.json').write_bytes(v.s.encode(manifest))
        print('staged',len(manifest))
        return
    require(manifest==load(DEST/'manifest.json'),'候选已变化')
    def publish(r,side):
        dest=P/r
        raw=(DEST/side/r).read_bytes()
        temp=dest.with_suffix('.currency_tmp')
        with temp.open('xb') as stream:stream.write(raw)
        temp.replace(dest)
    written=[]
    try:
        for r,(old,new) in manifest.items():
            offline()
            require(sha((P/r).read_bytes())==old,r)
            publish(r,'after');written.append(r)
            require(sha((P/r).read_bytes())==new,r)
    except Exception:
        offline()
        for r in reversed(written):
            if sha((P/r).read_bytes())==manifest[r][1]:publish(r,'before')
        raise
    print('installed and verified',len(written))
if __name__=='__main__':main('--install' in sys.argv)
