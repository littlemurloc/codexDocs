"""Migrate chapter vouchers into standard reward modifiers and existing reward lists."""
import sys,json,copy,base64
from collections import Counter
from pathlib import Path
import y3_military_vault as v
import y3_vault_stage_rewards as st
from y3_military_vault import (P,M,UI,WORK,FD,load,walk,require,uid,I,T,ex,lit,tup,cmp,eq,iff,boolean,kv,put,
    balance,sub,add,get,save,label,vis,cat,setv,ref)
from y3_vault_stage_rewards import EVENT,AWARD,CLICK,actions,one
DEST=WORK/'unified-rewards'
ENTRY=P/'maps/EntryMap'
NORMAL='关卡介绍奖励表'
STARS='关卡介绍星级奖励表'
LEGACY='军藏_通关发券'
HIGH='高难累计奖励'
CLAIM='1150812736'
MOD=134289200
TOKEN=MOD+11
SEED=134246713
LANG=M/'zhlanguage.json'
INDEX=M/'tidindexinfo.json'
FOLDER=M/'editor/folderinfo/folderinfo_modifier_all.json'
def prop(i):return M/f'editor_table/modifierall/{i}.json'
def script(i):return M/f'modifier/{i}.json'
def table(m,name):return m/'tables'/(name+'.json')
def encode(f,d):
    if f==AWARD:return v.encode(d)
    raw=json.dumps(d,ensure_ascii=f not in (EVENT,),indent=1 if f==FOLDER else 4,separators=(', ',': '))
    if f.parent==M/'modifier' or (f.exists() and b'\r\n' in f.read_bytes()[:80]):raw=raw.replace('\n','\r\n')
    return raw.encode()
def modifiers(out):
    folder=out[FOLDER]=load(FOLDER);lang=out[LANG]=load(LANG);index=out[INDEX]=load(INDEX)
    parent=one(x['items'][2]for x in folder['f']if x['items'][3]=='货币道具奖励')
    path='/2147483647/'+parent
    key=base64.urlsafe_b64encode(v.uuid.UUID(v.fid('关卡奖励物编')).bytes).decode().strip('=')
    require(key not in str(folder),'existing folder')
    rank=1+max(x['items'][1]for x in folder['f']if x['items'][0]==path)
    folder['f'].append(tup(path,rank,key,'军藏券'))
    source=load(script(SEED))
    ids=set(range(MOD+1,TOKEN+1))
    require(not ids.intersection(int(f.stem)for f in (M/'editor_table').rglob('*.json')if f.stem.isdigit()),'ID已占用')
    for j in range(1,12):
        oid=MOD+j;kind=1 if j<=10 else 2;amount=j if kind==1 else 1
        title=v.RESOURCES[kind][0]+'×'+str(amount)
        desc='用于在军藏宝库中开启宝箱。' if kind==1 else '用于在英魂遗物页寻访未获得的遗物。'
        nameid=2115230000+j*2;descid=nameid+1
        for tid,col,s in [(nameid,'name',title),(descid,'desc','<html><body><p>'+desc+'</p></body></html>')]:
            require(str(tid) not in lang and str(tid) not in index,'文本编号冲突')
            lang[str(tid)]=s
            index[str(tid)]=dict(editor_type='modifier_all',index_type='object_editor',item_key=oid,prop_key=col)
        obj=out[prop(oid)]=load(prop(SEED))
        obj.update(_ref_=oid,key=oid,uid=str(oid),name=nameid,desc=descid,description=descid,modifier_icon=v.icon(v.RESOURCES[kind][2]))
        folder['d'][str(oid)]=tup(key,j-1)
        # Preserve the native OBTAIN / LOSS pair, local-variable maps and trigger-group references.
        raw=json.dumps(source).replace(str(SEED),str(oid))
        for k,old in enumerate(source['trigger_dict']):raw=raw.replace(old,str(2101225000+j*2+k))
        d=out[script(oid)]=json.loads(raw)
        credit=one(x for x in walk(d)if x.get('sub_type')==v.CREDIT)
        credit['args_list'][1:]=[v.res(kind),lit(100000,float(amount))]
        require(set(d['local_variable'])==set(d['trigger_dict'])=={str(x['items'][0])for x in d['trigger_group_info'][0]['group']},title)
def configure(out):
    global main,star
    main,star=[load(table(M,k)) for k in (NORMAL,STARS)]
    old=load(table(M,LEGACY))
    spec=old['table_data']['data'][2:]
    require(len(spec)==15,'旧配置行数')
    for k,d,fields in [(NORMAL,main,[HIGH]),(STARS,star,['1星奖励4','1星奖励5','3星奖励4'])]:
        require(d==load(table(ENTRY,k)),k+'两地图不一致')
        t=d['table_data'];a=t['data']
        for field in fields:
            require(field not in a[0],field)
            t['column_desc'][str(len(a[0]))]=''
            a[0].append(field);a[1].append('modifier_type')
            for r in a[2:]:r.append(0)
        for m in [M,ENTRY]:out[table(m,k)]=d
    for i,r in enumerate(spec,1):
        b=main['table_data']['data'][i+1];s=star['table_data']['data'][i+1]
        require(b[:3]==s[:3]==r[:3]==[str(i),'1',str(i)] and not b[10],'关卡行或常规槽位冲突')
        reg,first,gold,third,high=map(int,r[3:])
        require(1<=reg<=10 and first in (2,8) and gold==1 and third in (0,1) and high in (0,1),r)
        b[10]=MOD+reg;b[-1]=TOKEN if high else 0
        s[-3:]=[MOD+first,TOKEN,TOKEN if third else 0]
def readmod(t,row,key):return ex(100046,'GET_MODIFIER_TABLE_VAR_ND',lit(100011,t['tid']),v.val(row),v.val(key))
def exists(x):return v.n.cond('MODIFIER_CLASS_COMPARE',x,lit(100035,'!='),ex(100046,'NONE_MODIFIER_KEY'))
def modname(x):return ex(100003,'GET_NAME_OF_MODIFIER_KEY',x)
def threshold():return v.tab('规则','高难每券胜场','数值')
def identifier(doc,num):return one(x for x in walk(doc)if x.get('element_id')==num)
def valid(row):return [cmp(row,'>=',1),cmp(row,'<=',15)]
def next_high(row):
    return [exists(readmod(main,row,HIGH)),cmp(threshold(),'>',0),cmp(add(get(5),1),'>=',threshold())]
def preview(click):
    st.set_context(2101225200,ex(100025,'TRIGGER_PLAYER'))
    ui=actions(click['action'][1])
    require('军藏_通关发券' not in str(ui) and load(table(M,LEGACY))['tid'] in str(ui[-1]),'预览入口已变化')
    row=ex(100002,'STR_TO_INT',ex(100003,2,tup('STRING','所选关卡难度编号','local')))
    chapter=ex(100003,2,tup('STRING','跳转的关卡'))
    current=get(row,'奖励领取状态',9)
    third=readmod(star,row,'3星奖励4');high=readmod(main,row,HIGH)
    goal=threshold();count=get(5)
    ui[-1]=iff(eq(chapter,'1'),[iff(valid(row),[
        label('军藏常规','每次通关 ',modname(readmod(main,row,'奖励展示4'))),
        iff(eq(current,0),[label('军藏首通','首通另得 ',modname(readmod(star,row,'1星奖励4')),'  ',modname(readmod(star,row,'1星奖励5')))],
            [iff(eq(current,1),[label('军藏首通','首通奖励待领取')],[label('军藏首通','首通奖励已领取')])]),
        iff(exists(third),[iff(eq(get(row,'3星奖励领取状态',9,'BOOLEAN'),boolean(True)),
            [label('军藏附加','首次三星  ·  遗物券已领取')],[label('军藏附加','首次三星额外获得',modname(third))])],
            [iff([exists(high),cmp(goal,'>',0)],[iff(cmp(add(count,1),'>=',goal),
                [label('军藏附加','高难 ',count,' / ',goal,' 胜  ·  本次通关额外获得',modname(high))],
                [label('军藏附加','高难 ',count,' / ',goal,' 胜  ·  再胜 ',sub(goal,count),' 场获得',modname(high))])],
             [label('军藏附加','本难度无三星券奖励  ·  N11 起累计高难胜场')])]),
        vis(st.PANEL,True)])])
    # Iterate exactly five, three and four fields respectively. Never query an absent column.
    loop=identifier(click,819798373001109)
    i=ref('INTEGER','i')
    loop['args_list'][2]=ex(100002,'TERNARY_OPERATOR_INTEGER',ex(100001,'FLOAT_COMPARE',i,lit(100015,'=='),I(1)),
         I(5),ex(100002,'TERNARY_OPERATOR_INTEGER',ex(100001,'FLOAT_COMPARE',i,lit(100015,'=='),I(3)),I(4),I(3)))
    inner=actions(actions(loop,3)[0])
    instance=ex(1001558,'VARIABLE',tup('UI_PREFAB_INSTANCE','奖励','local'))
    inner.append(v.n.act('SET_UI_COMP_ANIM_SCALE',v.p,ex(100070,'GET_UI_PREFAB_CHILD_BY_PATH',instance,T('关卡奖励')),
        *[lit(100000,f)for f in (.68,.68,.68,.68,.01)],op_arg=[None],op_arg_enable=[False]))
def layout(board):
    for j,(x,w,cols) in enumerate([(158,272,5),(367,138,2),(550,218,4)],1):
        group=one(x for x in walk(board)if x.get('name')==f'{j}星奖励' and 'uid'in x)
        v.s.place(group,x,50.5,w,101,700,614)
        for child in group['children']:
            if child['type']==25:
                v.s.place(child,w/2,36,w,72,w,101)
                child.update(grid_count=tup(0,cols),grid_space=tup(2,0),grid_size=tup(52,72))
            elif child['type']==3:
                width=w-18*j-12
                v.s.place(child,w/2+8*j,88,width,23,w,101)
                if j==2:child['text']=tup('二星首领',False)
            elif child.get('image')==134226870:v.s.place(child,w/2,88,w-4,26,w,101)
            else:v.s.place(child,*child['pos_data']['items'][:2],*child['size']['items'],w,101)
def claim_route(claim):
    p=ex(100025,'GET_CUS_EVENT_PARAM',lit(100240,'执行玩家'))
    st.set_context(2101225201,p)
    claim['var_data'][1]['奖励效果数组']=20
    matched=actions(identifier(claim,1150812736000042))
    row=ex(100002,'ITER_TABLE_KEY_INT')
    state='军藏待领状态'
    claim['var_data'][0]['INTEGER'][state]=-1
    claim['var_data'][1][state]=0
    claim['var_data'][2].append(state)
    pending=ref('INTEGER',state)
    matched.insert(0,iff(valid(row),[setv(pending,get(row,'待领'))],[setv(pending,I(-1))]))
    # Conditional voucher entries use the same array, modifier dispatcher and currency path as existing loot.
    # Rows 1..15 are verified to correspond exactly to chapter 1 N1..N15.
    normal=identifier(claim,1150812736000010)
    entry=actions(identifier(claim,1150812736000011))
    require(entry==[normal],'常规发奖结构已变化')
    firstloop=identifier(claim,1150812736000018)
    sample=one(x for x in walk(firstloop)if x.get('action_type')=='SET_VARIABLE')
    def append(x):
        return iff(exists(x),[v.n.act('SET_VARIABLE',copy.deepcopy(sample['args_list'][0]),x)])
    # Standalone N1-N15 retry without a pending clear may still process legacy loot; never repeat tickets.
    idx=ref('INTEGER','i')
    entry[:]=[iff([eq(idx,4),eq(pending,0)],[],[normal])]
    require(matched[-1]['action_type']=='BREAK_LOOP','结算循环已变化')
    matched.insert(-1,iff([*valid(row),cmp(pending,'>',0)],[
        iff(v.n.cond('OR',ex(100021,1,eq(pending,2),eq(pending,4))),
            [append(readmod(star,row,'1星奖励4')),append(readmod(star,row,'1星奖励5'))]),
        iff([cmp(pending,'>',2),eq(get(row,'3星奖励领取状态',9,'BOOLEAN'),boolean(True))],
            [append(readmod(star,row,'3星奖励4'))]),
        iff(next_high(row),[append(readmod(main,row,HIGH))])
    ]))
    gate=identifier(claim,1150812736000059)
    yes=actions(gate)
    require(yes[0]['action_type']=='LIST_LOOP','发奖列表已变化')
    yes[:0]=[put('领取前寻宝券',balance(1)),put('领取前遗物券',balance(2))]
def settlement(doc):
    st.set_context(2101225202,ref('PLAYER','执行玩家'))
    stage=ref('INTEGER','难度')
    pending=get(stage,'待领');cnt=ref('INTEGER','高难进度')
    normal=ref('INTEGER','寻宝券');gold=ref('INTEGER','遗物券')
    require(set(('高难进度','寻宝券','遗物券')).issubset(doc['var_data'][0]['INTEGER']),'发券变量变化')
    # Keep original pending registration, first-clear detection, and eligibility checks.
    branch=actions(actions(doc['action'][0])[0],2)[0]
    guards=branch['args_list'][0]['args_list']
    require(len(guards)==2 and '高难每券胜场' in str(guards[-1]),'领取条件变化')
    # A disabled high-difficulty milestone must never stop ordinary claims from being consumed.
    guards.pop()
    target=actions(branch)
    require(sum(1 for x in walk(target)if x.get('sub_type')==v.CREDIT)==2,'旧版发奖路径变化')
    receipt=target[-2:]
    require('军藏入库' in str(receipt[0]) and st.REPORT in str(receipt[1]),'回执已变化')
    target[:]=[setv(cnt,get(5)),iff([exists(readmod(main,stage,HIGH)),cmp(threshold(),'>',0)],[setv(cnt,add(cnt,1)),
          iff(cmp(cnt,'>=',threshold()),[setv(cnt,sub(cnt,threshold()))])]),
        save(stage,0,'待领'),save(5,cnt),
        setv(normal,sub(balance(1),kv('领取前寻宝券'))),setv(gold,sub(balance(2),kv('领取前遗物券'))),
        put('本次寻宝券',normal),put('本次遗物券',gold),
        iff(cmp(normal,'>',0),receipt)]
    require(v.CREDIT not in str(doc),'重复发券')

def build():
    v.icons=load(v.PACKAGE/'y3-icons.json')
    v.tables={f.stem:load(f)for f in (M/'tables').glob('军藏_*.json')}
    out={f:load(f)for f in (EVENT,AWARD,UI)}
    modifiers(out);configure(out)
    layout(out[UI])
    triggers=out[EVENT]['sub_trigger']
    preview(triggers[CLICK]);claim_route(triggers[CLAIM]);settlement(out[AWARD])
    legacy=load(table(M,LEGACY))['tid']
    for f in (M/'global_trigger').rglob('*.json'):
        if legacy in (str(out[f]) if f in out else f.read_text('utf8')):raise ValueError(f)
    for f,d in out.items():
        require(f.resolve().is_relative_to(P.resolve()),f)
        if f.exists():
            require(encode(f,load(f))==f.read_bytes(),str(f)+' 文件格式变化')
            original=Counter(x['element_id']for x in walk(load(f))if 'element_id' in x)
            current=Counter(x['element_id']for x in walk(d)if 'element_id' in x)
            require(all(n==1 or n==original[k]for k,n in current.items()),'节点编号重复')
        else:require(f.parent in (prop(1).parent,script(1).parent),f)
    print('reward objects 11, files',len(out))
    return out
def main(install):
    def offline():require(not list((P/'lock').glob('*.lock')),'请先保存并关闭 Y3')
    if install:offline()
    docs=build()
    manifest={}
    for f,d in docs.items():
        r=f.relative_to(P).as_posix()
        old=f.read_bytes() if f.exists() else None
        new=encode(f,d)
        require(json.loads(new)==d and new!=old,r)
        manifest[r]=[v.sha(old)if old is not None else None,v.sha(new)]
        for side,data in [('before',old),('after',new)]:
            if data is None:continue
            file=DEST/side/r
            if install:require(file.read_bytes()==data,r)
            else:
                file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(data)
    path=DEST/'manifest.json'
    if not install:
        path.write_bytes(v.s.encode(manifest));print('staged');return
    require(load(path)==manifest,'上次回读后文件有变化')
    written=[]
    def publish(f,src):
        temp=f.with_suffix('.reward.tmp')
        with temp.open('xb')as stream:stream.write(src.read_bytes())
        temp.replace(f)
    try:
        for r,(before,after) in sorted(manifest.items(),key=lambda i:i[1][0] is not None):
            offline();f=P/r
            require((v.sha(f.read_bytes())if f.exists()else None)==before,r)
            publish(f,DEST/'after'/r);written.append(r)
            require(v.sha(f.read_bytes())==after,r)
    except Exception:
        offline()
        for r in reversed(written):
            f=P/r
            if v.sha(f.read_bytes())==manifest[r][1]:
                if manifest[r][0] is None:
                    require(f.resolve().is_relative_to(M.resolve())and f.parent in (prop(1).parent,script(1).parent),r)
                    f.unlink()
                else:publish(f,DEST/'before'/r)
        raise
    print('installed and verified',len(written))
if __name__=='__main__':main('--install'in sys.argv)
