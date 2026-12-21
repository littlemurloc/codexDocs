"""Incremental map3 display patch and approved high-difficulty threshold change."""
import sys, copy, json
from collections import Counter
import y3_military_vault as v
import y3_vault_jade_v2 as j
from y3_military_vault import (M,P,UI,FD,WORK,load,walk,uid,require,lit,I,T,tup,ex,ref,field,txt,img,layer,
   rows,tab,get,own,kv,cmp,eq,iff,vis,label,add,sub,setv,local,INK,GOLD,MUTE,RED,GREEN)
DEST=WORK/'feedback-v3'
CHEST=FD/'军藏_开启宝箱.json'
INFO=FD/'军藏_说明与记录.json'
RULE=M/'tables/军藏_规则.json'
OTHER=P/'maps/EntryMap/tables/军藏_规则.json'
ATTR=['生命上限','物理攻击','物理护甲','攻击速度']
COL=['生命增量','物攻增量','护甲增量','攻速增量']
def context(doc):
    v.doc=doc
    v.p=ref('PLAYER','执行玩家')
    v.n=v.Nodes(doc['trigger_id'])
    v.n.serial+=40000
def layout(ui):
    index={x['uid']:x for x in walk(ui) if 'children'in x and 'uid'in x}
    def node(k):return index[uid(k)]
    def move(k,x,y,w,h,size=None):
        a=node(k)
        v.s.place(a,*v.pos((x,y,w,h)))
        if size:a['font']['items'][1]=size
    results=node('结果层');help=node('说明层')
    require(uid('收获属性0')not in index,'新版已安装')
    move('结果标题',510,84,900,69,42);move('结果线',323,160,1274,1)
    for i in range(11):
        solo=i==10;k='单' if solo else str(i+1)
        d=298 if solo else 140
        x,y=(811,213) if solo else (350+i%5*270,187+i//5*225)
        key='所得图'+k
        move(key+'金边',x-2,y-2,d+4,d+4);move(key+'边',x,y,d,d)
        t=d//32;move(key,x+t,y+t,d-2*t,d-2*t)
        z=round(.238*d)
        for b,(xx,yy) in enumerate(((x,y),(x+d-z,y),(x+d-z,y+d-z),(x,y+d-z))):
            move(key+'角'+str(b),xx,yy,z,z)
        z=76 if solo else 47;move(key+'标',x-7,y-7,z,z)
        for pre in ('新签','新字'):move(pre+k,x+d-42,y-5,48,32)
        width=420 if solo else 256
        move('所得名'+k,x+(d-width)/2,y+d+6,width,38,30 if solo else 25)
        for pre in ('所得量','折算'):move(pre+k,x+(d-width)/2,y+d+43,width,32,25 if solo else 21)
    j.strip(results,'属性上分隔',[323,638,1274,1])
    for i,name in enumerate(ATTR):
        x=324+i*318;k=str(i)
        if i:j.strip(results,'属性隔'+k,[x,652,1,100],(168,134,75,120))
        txt(results,'收获属性'+k,[x+8,645,302,36],name,23,INK)
        txt(results,'收获前后'+k,[x+8,683,302,36],size=24,color=GOLD)
        txt(results,'收获提升'+k,[x+8,720,302,36],size=23,color=GREEN)
    move('积分线',323,767,1274,1)
    move('积分明细',315,779,1290,40,23);move('结果积分',322,821,1276,47,28)
    bonus=layer(help,'收藏面板')
    for i,(a,x,w)in enumerate([('收藏属性',389,221),('累计贡献',657,210),('实际生效',893,205),('属性上限',1120,195),('进度',1330,191)]):
        txt(bonus,'收藏列'+str(i),[x,286,w,48],a,25,INK)
    j.strip(bonus,'收藏标题线',[388,344,1144,2])
    for i,name in enumerate(ATTR):
        y=359+i*92;k=str(i)
        txt(bonus,'属性名称'+k,[389,y,221,48],name,27,INK)
        for head,x,width,c in [('累计值',657,210,GOLD),('生效值',893,205,GREEN),('上限值',1120,195,MUTE),('进度值',1330,191,GREEN)]:
            txt(bonus,head+k,[x,y,width,48],size=25,color=c)
        j.strip(bonus,'收藏轨'+k,[413,y+58,1094,10],(202,189,153,170))
        bar=j.strip(bonus,'收藏进度'+k,[413,y+58,2,10],(34,119,87,255))
        v.s.place(bar,413,1080-y-63,2,10);bar['anchor']=tup(0.,.5)
    txt(bonus,'收藏种数',[385,730,1150,39],size=25,color=GOLD)
    txt(bonus,'作用说明',[385,773,1150,36],'下次进入正式关卡时生效，仅作用于己方正式武将。',22,MUTE)
    for prefix,n in [('开箱',5),('英魂',4)]:
        page=layer(help,prefix+'概率面板')
        width=1160//n
        for i,g in enumerate(j.GRADES[-n:]):
            x=380+i*width
            img(page,prefix+g+'图',[x+width/2-44,296,88,88],j.badge(g))
            txt(page,prefix+g+'率',[x+4,395,width-8,62],size=32,color=INK)
            txt(page,prefix+g+'注',[x+4,463,width-8,42],size=22,color=GOLD)
        j.strip(page,prefix+'概率分隔',[398,532,1124,2])
        for i in range(4):
            txt(page,prefix+'规则'+str(i),[375,553+61*i,1170,55],size=25,color=(GREEN,INK,INK,MUTE)[i])
def frac(num,den):
    def fl(x):return lit(100000,float(x)) if isinstance(x,(int,float))else ex(100000,'I2F',x)
    return ex(100000,'ARITHMETIC_OPERATION',fl(num),lit(100017,'/'),fl(den))
def decimal(num,den,places):
    return ex(100003,'FLOAT_TO_STR_NEW',frac(num,den),I(places),op_arg=[None],op_arg_enable=[False])
def percent(num,den):return v.cat(decimal(add(num,100,'*'),den,2),'%')
def value(num,i):
    return v.cat(decimal(num,100 if i==2 else 1000,2 if i==2 else 3),'' if i==2 else '%')
def chest(doc):
    context(doc)
    seq,=[o['args_list']for o in walk(doc)if o.get('arg_type')==100022 and any(isinstance(x,dict)and x.get('element_id')==2101219007001611 for x in o['args_list'])]
    at=next(i for i,x in enumerate(seq)if x.get('element_id')==2101219007001611)
    require(seq[at]['args_list'][0]['sub_type']==v.fid('汇总属性'),'汇总节点已变化')
    before=[];after=[]
    for i in range(4):
        k=str(i);old=local('抽前'+ATTR[i]);current=local('抽后'+ATTR[i])
        before.append(setv(old,get(31+i)))
        after.extend([setv(current,get(31+i)),
            label('收获前后'+k,value(old,i),' → ',value(current,i)),
            iff(cmp(current,'>',old),[label('收获提升'+k,'+',value(sub(current,old),i))],
             [iff(cmp(current,'>=',int(rows('属性上限')[i][3])),[label('收获提升'+k,'已封顶')],[label('收获提升'+k,'无变化')])])])
    seq[at:at+1]=before+[seq[at]]+after
def bonus():
    count=local('收藏种数')
    acc=[local('原始'+a)for a in ATTR]
    a=[setv(x,0)for x in [count,*acc]]
    num=local('当前持有')
    for idx,row in enumerate(rows('藏品'),1):
        a+=[setv(num,own(idx)),iff(cmp(num,'>',0),[setv(count,add(count,1)),*[
            setv(acc[i],add(acc[i],add(num,tab('藏品',row[0],COL[i]),'*'))) for i in range(4)]])]
    a.append(label('收藏种数','藏品已收集  ',count,' / 36'))
    for i,(_,name,den,cap) in enumerate(rows('属性上限')):
        cap=int(cap);now=get(31+i);k=str(i)
        require(name==ATTR[i]and int(den)==(100 if i==2 else 100000)and cap>0,'属性单位变化')
        a.extend([label('累计值'+k,value(acc[i],i)),label('生效值'+k,value(now,i)),label('上限值'+k,value(I(cap),i)),
             iff(cmp(now,'>=',cap),[label('进度值'+k,'已封顶')],[label('进度值'+k,percent(now,cap))]),
             iff(cmp(now,'>',0),[vis('收藏进度'+k,True),v.n.act('SET_UI_COMP_SIZE',v.p,field('收藏进度'+k),
               ex(100002,'F2I',frac(add(add(now,1094,'*'),cap-1),cap)),I(10))],[vis('收藏进度'+k,False)])])
    return a
def odds():
    pool=kv('池')
    def col(k):return tab('宝箱池',pool,k)
    ur=col('保底UR万分比')
    a=[label('说明标题',tab('宝箱池',pool,'名称','STRING'),'宝箱 · 常规概率')]
    for g in j.GRADES:
        a.extend([label('开箱'+g+'率',percent(col(g),10000)),
            iff(cmp(col(g),'>',0),[label('开箱'+g+'注',g)],[label('开箱'+g+'注',g,' · 不产出')])])
    return a+[
        label('开箱规则0','最多 ',col('保底抽数'),' 抽保底　　保底时 SSR ',percent(sub(10000,ur),10000),'　UR ',percent(ur,10000)),
        label('开箱规则1','各池保底独立计算。抽到 SSR 或 UR 后，当前池重新计数。'),
        iff(eq(get(4),0),[label('开箱规则2','首次单抽必得 SSR，十连保留首次单抽资格。')],[label('开箱规则2','首次单抽奖励已领取。满级重复转为军藏积分。')]),
        label('开箱规则3','同品质藏品等概率。寻宝券来自常规通关和首次通关。')]
def spirit():
    total=kv('总权重')
    a=[label('说明标题','英魂遗物 · 当前概率')]
    for g,_ in rows('遗物品质'):
        n=kv('剩余'+g)
        a.append(iff([cmp(n,'>',0),cmp(total,'>',0)],[
            label('英魂'+g+'率',percent(tab('遗物品质',g,'基础权重'),total)),label('英魂'+g+'注',g,' · 剩余 ',n,' 件')],
            [label('英魂'+g+'率','0.00%'),label('英魂'+g+'注',g,' · 已集齐')]))
    return a+[
        iff(cmp(total,'>',0),[label('英魂规则0','每次寻访获得一件未拥有的遗物。')],[label('英魂规则0','已全部收集，停止寻访并保留剩余遗物券。')]),
        label('英魂规则1','集齐一个品质后，其余品质的概率按剩余权重重新分配。'),
        label('英魂规则2','首通、首次三星和高难累计胜利可获得遗物券。'),
        label('英魂规则3','第一章 N11～N15 每累计 ',tab('规则','高难每券胜场','数值'),' 胜获得一张，可跨难度累计。')]
def info(doc):
    context(doc)
    seq=doc['action']
    toggles=[]
    for index,mode,panel,producer in [(9,1,'开箱概率面板',odds),(11,3,'收藏面板',bonus),(12,4,'英魂概率面板',spirit)]:
        action=seq[index]
        cond,yes,no=action['args_list']
        require('类别' in str(cond) and cond['args_list'][0]['args_list'][2]['args_list']==[mode] and not no['args_list'],'说明页路由变化')
        yes['args_list']=[vis(panel,True),*producer()]
        toggles.append(vis(panel,False))
    seq[9:9]=toggles
def build():
    v.ui_nodes={}
    v.tables={p.stem:load(p) for p in (M/'tables').glob('军藏_*.json')}
    docs={p:load(p)for p in [UI,CHEST,INFO,RULE,OTHER]}
    require(docs[RULE]==docs[OTHER],'两图规则不同')
    for p in [RULE,OTHER]:
        r,=[x for x in docs[p]['table_data']['data'] if x[0]=='高难每券胜场']
        require(r[1]=='4','高难规则已变化')
        r[1]='3'
    require(docs[RULE]==load(v.BASE/'deliverables/军藏宝库-v01/tables/军藏_规则.json'),'离线配表不同')
    layout(docs[UI]);chest(docs[CHEST]);info(docs[INFO])
    ids=Counter(o['uid']for o in walk(docs[UI]) if 'uid'in o and 'children'in o)
    for k,o in v.ui_nodes.items():
        require(ids[uid(k)]==1,k)
        w,h=o['size']['items'];x,y=o['pos_data']['items'][:2]
        require(0<=x-w/2 and x+w/2<=1920 and 0<=y-h/2 and y+h/2<=1080,k)
    for p in (CHEST,INFO):
        nodes=list(walk(docs[p]))
        serial=[o['element_id']for o in nodes if 'element_id'in o]
        require(len(set(serial))==len(serial),p)
        require(all(ids[o['args_list'][0]]==1 for o in nodes if o.get('arg_type')==100070 and o.get('sub_type')==1),p)
    return docs
def encode(p,d):
    if p in (RULE,OTHER):
        original=p.read_bytes()
        require(original.count(b'"4"')==1,p)
        return original.replace(b'"4"',b'"3"')
    require(v.encode(load(p))==p.read_bytes(),p)
    return v.encode(d)
def publish(install):
    def check():require(not list((P/'lock').glob('*.lock')),'请先关闭编辑器')
    if install:check()
    docs=build();manifest={}
    for path,d in docs.items():
        require(path.resolve().is_relative_to(P.resolve()/'maps'),path)
        before=path.read_bytes();after=encode(path,d)
        require(json.loads(after)==d and before!=after,path)
        r=path.relative_to(P).as_posix();manifest[r]=[v.sha(before),v.sha(after)]
        for side,raw in [('before',before),('after',after)]:
            target=DEST/side/r
            if install:require(target.read_bytes()==raw,r)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
    file=DEST/'manifest.json'
    if not install:file.write_bytes(v.s.encode(manifest));print('staged',len(docs));return
    require(load(file)==manifest,'文件已变化')
    def write(r,side):
        path=P/r;tmp=path.with_suffix('.feedback.tmp')
        with tmp.open('xb')as fh:fh.write((DEST/side/r).read_bytes())
        tmp.replace(path)
    done=[]
    try:
        for r,(old,new) in manifest.items():
            check();require(v.sha((P/r).read_bytes())==old,r)
            write(r,'after');done.append(r);require(v.sha((P/r).read_bytes())==new,r)
    except Exception:
        check()
        for r in reversed(done):
            if v.sha((P/r).read_bytes())==manifest[r][1]:write(r,'before')
        raise
    print('installed and verified',len(done))
if __name__=='__main__':publish('--install' in sys.argv)
