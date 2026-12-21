"""Jade vault v2. Incremental publication over map3, using only imported Y3 assets."""
import copy,json,sys
from collections import Counter,defaultdict
import y3_military_vault as v
from y3_military_vault import (P,M,FD,WORK,TR,UI,uid,lit,I,T,ex,walk,sha,load,require,tup,
    img,txt,layer,block,rows,icon,INK,GOLD,RED,GREEN,LIGHT,MUTE,begin,local,emit,
    tab,kv,put,cat,add,sub,cmp,eq,iff,bykey,call,setv,pic,vis,label,enable,field,
    get,own,relic,total,balance)
DEST=WORK/'jade-v2'
GRADES=('N','R','SR','SSR','UR')
CORNERS=(134265726,134251923,134250153,134273081,134281494)
COLORS=('#996D46','#228365','#3561A0','#8047A6','#D68A1E')
BADGES=load(v.PACKAGE.parent/'safezone-jade-insignia-v01/y3-icons.json')
PAPER=134239407
JADE=134221605
PALE=134262507
WHITE=134226870
GILT=(182,144,80,215)
DARK=(12,49,40,255)
def badge(g):return BADGES['quality_'+g.lower()]['id']
def rgb(g):return [*bytes.fromhex(COLORS[GRADES.index(g)][1:]),255]
def strip(a,k,r,c=GILT):
    b=img(a,k,r,WHITE);b['color']=list(c);return b
def sheet(a,k,r,on=False):
    b=img(a,k,r,JADE if on else PALE)
    b.update(cap_insets=tup(*( (52,24,52,24) if on else (28,21,28,21))),is_scale9_enable=True)
    return b
def button(a,k,r,text='',style='light',size=28):
    red=style=='red'
    image,cap,color={ 'light':(PALE,(28,21,28,21),INK),'dark':(JADE,(91,27,91,27),LIGHT),
                      'red':(134221947,(0,0,0,0),LIGHT)}[style]
    b=v.s.button(k,k,text,*v.pos(r),image,PALE,cap,color,size)
    b.update(event_list=v.evt(k),is_scale9_enable=not red,disabled_cap_insets=tup(28,21,28,21))
    if not text:
        b['touch_scale']=tup(1.,1.)
        b['disabled_picture']=image;b['disabled_cap_insets']=tup(*cap)
        b['disabled_color']=tup(98,103,99,238)
    return v.attach(a,k,b)
def pay_button(a,key,r,style,kind,caption,value):
    x,y,w,h=r
    button(a,key,r,'',style)
    mid=x+w//2;size=min(52,h-26)
    img(a,key+'费用图',[mid-141,y+(h-size)//2,size,size],icon(kind))
    txt(a,value,[mid-90,y,84,h],size=26,color=LIGHT)
    txt(a,key+'字',[mid-5,y,154,h],caption,31,LIGHT)
def frame(a,k,x,y,d,tex,g='N',tag=True):
    # Solid grade rim under the square art. Embossed corners and badge render above it.
    strip(a,k+'金边',[x-2,y-2,d+4,d+4],(202,161,88,255))
    strip(a,k+'边',[x,y,d,d],rgb(g))
    t=max(3,d//32)
    img(a,k,[x+t,y+t,d-2*t,d-2*t],tex)
    z=round(d*.238)
    for j,(xx,yy) in enumerate([(x,y),(x+d-z,y),(x+d-z,y+d-z),(x,y+d-z)]):
        img(a,k+'角'+str(j),[xx,yy,z,z],CORNERS[GRADES.index(g)])['rotation']=90.*j
    if tag:
        z=min(76,max(45,round(d*.33)))
        img(a,k+'标',[x-8,y-8,z,z],badge(g))
def selection(a,k,x,y,d):
    img(a,k,[x-9,y-9,d+18,d+18],904162).update(is_scale9_enable=True,cap_insets=tup(16,16,16,16),visible=False)
def modal(root,k,r):
    a=layer(root,k)
    block(a,k+'拦截',[0,0,1920,1080])
    strip(a,k+'暗幕',[0,0,1920,1080],(7,19,23,177))
    if r:img(a,k+'纸',r,PAPER)
    return a
def layout():
    root=layer({'children':[]},'军藏宝库')
    block(root,'遮罩',[0,0,1920,1080])
    img(root,'宣纸底板',[15,14,1890,1052],PAPER)
    txt(root,'库名',[58,45,324,81],'军藏宝库',59,DARK)
    strip(root,'顶栏金线',[61,143,1798,2])
    for i,name in enumerate(['宝箱','藏品图鉴','英魂遗物'],1):
        k=str(i);x=432+244*(i-1);r=[x,50,230,75]
        txt(root,'常页'+k,r,name,33,DARK)
        b=layer(root,'当前页'+k)
        sheet(b,'页签底'+k,r,True);txt(b,'亮页'+k,r,name,33,LIGHT)
        block(root,'切页'+k,r)
        strip(root,'页隔'+k,[x+236,67,1,40])
    img(root,'图鉴红点',[867,49,25,25],134249431)['visible']=False
    img(root,'券图',[1187,60,53,53],icon('ticket'))
    txt(root,'券余额',[1242,53,214,68],size=26)
    strip(root,'币隔',[1467,67,1,40])
    img(root,'积分图',[1479,62,49,49],icon('points'))
    txt(root,'积分余额',[1530,53,247,68],size=26)
    button(root,'关闭',[1793,50,74,72],'×',size=40)
    a=layer(root,'选池区')
    for j,row in enumerate(rows('宝箱池'),1):
        k=str(j);y=182+(j-1)*206;r=[55,y,396,184]
        sheet(a,'池底'+k,r)
        txt(a,'宝箱名称'+k,[223,y+32,208,61],row[1]+'宝箱',32)
        txt(a,'池状态'+k,[208,y+96,228,48],size=23,color=GOLD)
        b=layer(a,'当前池'+k)
        sheet(b,'已选池底'+k,r,True)
        txt(b,'已选池名'+k,[223,y+32,208,61],row[1]+'宝箱',32,LIGHT)
        txt(b,'已选状态'+k,[203,y+96,235,48],size=23,color=LIGHT)
        txt(b,'金指针'+k,[409,y+58,30,54],'›',41,LIGHT)
        img(a,'缩略图'+k,[68,y+21,161,141],row[-2])
        img(a,'池红点'+k,[419,y+4,23,23],134249431)['visible']=False
        block(a,'选池'+k,r)
    strip(a,'进度金线',[82,893,337,1])
    a=layer(root,'宝箱页')
    img(a,'宝箱插画',[470,154,1392,603],icon('scene1'))
    txt(a,'累计',[56,812,395,68],size=32,color=RED)
    txt(a,'解锁进度',[53,912,400,68],size=25,color=GREEN)
    sheet(a,'进度底',[478,755,1382,131])
    txt(a,'保底',[494,767,696,55],size=32,color=RED)
    strip(a,'保底轨',[543,836,388,15],(197,185,147,207))
    bar=strip(a,'保底条',[543,836,2,15],(28,118,87,255))
    v.s.place(bar,543,1080-843.5,2,15);bar['anchor']=tup(0.,.5)
    txt(a,'保底值',[950,817,178,51],size=25)
    strip(a,'进度隔',[1195,776,1,86])
    txt(a,'本池累计',[1206,768,374,58],size=29,color=GOLD)
    txt(a,'徽记',[1206,826,374,37],size=22,color=GREEN)
    button(a,'节点',[1590,782,236,75],'累计奖励 ›',size=26)
    pay_button(a,'单抽',[490,912,440,94],'dark','ticket','开启一次','单价')
    pay_button(a,'十连',[940,911,565,95],'red','ticket','开启十次','十价')
    button(a,'概率',[1515,925,181,70],'概率公示',size=25)
    button(a,'记录',[1710,925,138,70],'记录',size=25)
    gallery(root);spirits(root);dialogs(root)
    return root
def gallery(root):
    a=layer(root,'图鉴页')
    txt(a,'收集进度',[60,810,383,70],size=32,color=GOLD)
    button(a,'加成',[81,912,345,82],'收藏加成','dark')
    strip(a,'藏品分隔',[472,188,1,800]);strip(a,'详情分隔',[1292,188,1,800])
    txt(a,'图鉴标题',[502,166,760,69],size=36)
    for j in range(12):
        x=520+j%4*197;y=262+j//4*252;k=str(j+1)
        frame(a,'藏图'+k,x,y,138,icon('col001'))
        strip(a,'藏暗'+k,[x,y,138,138],(18,28,30,162))
        selection(a,'藏选'+k,x,y,138)
        img(a,'新藏'+k,[x+119,y-6,25,25],134249431)
        txt(a,'藏名'+k,[x-23,y+148,184,40],size=23)
        txt(a,'藏量'+k,[x-21,y+187,180,36],size=21,color=GOLD)
        txt(a,'满级'+k,[x+107,y+186,42,35],'✓',25,GREEN)
        block(a,'格'+k,[x-19,y-8,176,235])
    frame(a,'藏品特写',1452,203,256,icon('col001'))
    txt(a,'名称',[1320,471,519,61],size=36)
    txt(a,'持有',[1320,537,519,46],size=27,color=GOLD)
    for i in range(8):
        strip(a,'刻底'+str(i),[1364+i*55,600,49,12],(197,189,161,210))
        strip(a,'刻度'+str(i),[1364+i*55,600,49,12],(33,125,86,255))
    txt(a,'预览标题',[1330,640,500,48],'再兑换一件 · 实际提升',27)
    txt(a,'收益',[1320,696,520,109],size=24,color=GREEN)
    txt(a,'兑换价',[1317,827,526,53],size=24,color=GOLD)
    pay_button(a,'兑换',[1299,902,563,96],'red','points','兑换一件','积分价')
def spirits(root):
    a=layer(root,'遗物页')
    txt(a,'携带标题',[62,167,283,58],'携带遗物',34)
    txt(a,'槽说明',[414,171,745,54],'先选目标槽，再从下方选择遗物',24,MUTE)
    for j in range(3):
        k=str(j+1);x=70+397*j;r=[x,238,375,124]
        sheet(a,'槽底'+k,r)
        txt(a,'槽名'+k,[x+122,276,228,53],size=25)
        b=layer(a,'槽亮'+k)
        sheet(b,'亮槽底'+k,r,True)
        txt(b,'亮槽名'+k,[x+122,276,228,53],size=25,color=LIGHT)
        img(a,'槽图'+k,[x+28,255,90,90],icon('ding'))
        strip(a,'槽号底'+k,[x+11,246,34,34],DARK)
        txt(a,'槽号'+k,[x+11,246,34,34],k,22,LIGHT)
        block(a,'槽'+k,r)
    strip(a,'遗物金线',[76,389,1140,1]);strip(a,'遗物分隔',[1264,182,1,802])
    txt(a,'遗物标题',[71,399,515,58],size=30)
    txt(a,'遗物说明',[623,405,596,49],'角标数字对应已携带的槽位',23,MUTE)
    for j,g in enumerate(GRADES[1:]):
        txt(a,'品阶'+g,[60,483+j*107,94,80],g,30,rgb(g))
    for j,idx in enumerate(v.order):
        x=170+j%10*106;y=478+j//10*107;k=str(idx)
        g=rows('遗物')[idx-1][2]
        require(g==GRADES[j//10+1],'遗物品质行未对齐')
        frame(a,'遗图'+k,x,y,83,rows('遗物')[idx-1][-1],g,False)
        strip(a,'遗暗'+k,[x,y,83,83],(31,33,34,175))
        selection(a,'遗选框'+k,x,y,83)
        b=layer(a,'遗态'+k)
        strip(b,'编号底'+k,[x+55,y+55,31,31],DARK)
        txt(b,'编号'+k,[x+55,y+55,31,31],size=22,color=LIGHT)
        block(a,'遗选'+k,[x-6,y-6,95,95])
    button(a,'寻访',[93,918,390,81],'','dark')
    img(a,'寻访券',[149,932,52,52],icon('spirit'))
    txt(a,'寻访字',[204,918,243,81],size=28,color=LIGHT)
    button(a,'遗概率',[516,921,202,76],'概率公示',size=25)
    button(a,'遗记录',[744,921,154,76],'记录',size=25)
    txt(root,'提示',[878,915,380,92],size=20,color=RED)
    frame(a,'遗物特写',1410,205,300,icon('rel001'))
    txt(a,'遗物名称',[1288,531,548,63],size=37)
    txt(a,'遗物定位',[1300,599,524,55],size=26,color=GREEN)
    txt(a,'遗物持有',[1280,663,564,89],size=26,color=GOLD)
    strip(a,'遗物提示线',[1356,779,412,1])
    txt(a,'机制提示',[1300,789,524,69],'仅收藏与携带，遗物机制暂未开放',23,MUTE)
    button(a,'携带',[1285,903,561,95],'','red')
    txt(a,'携带文本',[1362,903,407,95],'携带',32,LIGHT)

def dialogs(root):
    a=modal(root,'确认层',[403,134,1114,816])
    txt(a,'确认标题',[510,204,900,80],size=45)
    strip(a,'确认线',[527,299,866,1])
    b=layer(a,'兑换预览')
    frame(b,'确认图',865,338,190,icon('col001'))
    txt(b,'确认生效',[536,731,848,45],'收藏加成下次进入正式关卡生效',23,MUTE)
    txt(a,'确认信息',[487,542,946,70],size=30,color=GOLD)
    txt(a,'确认明细',[480,619,960,103],size=26,color=GREEN)
    button(a,'取消',[596,795,280,84],'取消')
    button(a,'确定',[907,795,487,84],'','red')
    txt(a,'确认操作',[975,795,351,84],size=28,color=LIGHT)
    a=modal(root,'结果层',[196,49,1528,981])
    txt(a,'结果标题',[510,95,900,74],'开箱所得',45)
    strip(a,'结果线',[323,177,1274,1])
    for j in range(11):
        single=j==10;k='单' if single else str(j+1)
        x,y,d=(790,234,340) if single else (333+j%5*270,210+j//5*263,174)
        b=layer(a,'单件' if single else '结果'+k)
        frame(b,'所得图'+k,x,y,d,icon('col001'))
        c=layer(b,'首获'+k)
        strip(c,'新签'+k,[x+d-46,y-6,54,36],RED)
        txt(c,'新字'+k,[x+d-46,y-6,54,36],'新',23,LIGHT)
        txt(b,'所得名'+k,[x-46,y+d+7,d+92,38],size=30 if single else 25)
        txt(b,'所得量'+k,[x-46,y+d+47,d+92,32],size=24 if single else 21,color=GREEN)
        txt(b,'折算'+k,[x-46,y+d+47,d+92,32],size=24 if single else 21,color=RED)
    strip(a,'积分线',[323,747,1274,1])
    txt(a,'积分明细',[315,756,1290,53],size=25,color=GOLD)
    txt(a,'结果积分',[322,806,1276,56],size=30,color=RED)
    button(a,'前往图鉴',[515,887,381,85],'前往图鉴')
    button(a,'返回',[991,887,403,85],'返回宝箱','dark')
    a=modal(root,'说明层',[300,116,1320,850])
    txt(a,'说明标题',[410,178,1100,94],size=44)
    for i in range(6):txt(a,'说明'+str(i),[352,286+i*81,1216,80],size=23,color=INK if i%2==0 else GOLD)
    button(a,'上页',[448,824,274,82],'上一页');button(a,'知道',[769,824,382,82],'知道了','dark')
    button(a,'下页',[1196,824,274,82],'下一页')
    a=modal(root,'演出层',None)
    img(a,'演出场景',[0,61,1920,958],icon('scene1'))
    strip(a,'收暗',[0,0,1920,1080],(4,18,24,124))
    b=layer(a,'箱光')
    for j in range(12):
        strip(b,'光束'+str(j),[957,130+(j%3)*36,6,820-j%3*72],(255,205,93,70))['rotation']=15.*j
    c=layer(a,'亮相')
    frame(c,'亮相图',776,356,368,icon('col001'))
    sheet(c,'亮相底',[686,766,548,92],True)
    txt(c,'亮相名',[691,766,538,92],size=38,color=LIGHT)
    button(a,'跳过',[1647,72,196,78],'跳过 ›')
def tint(k,c):
    return v.n.act('SET_UI_IMAGE_COLOR_HEX',v.p,field(k),T(c) if isinstance(c,str) else c,lit(100000,100.))
def style(k,grade):
    return [tint(k+'边',COLORS[GRADES.index(grade)]),pic(k+'标',badge(grade)),
            *[pic(k+'角'+str(j),CORNERS[GRADES.index(grade)]) for j in range(4)]]
def toggle(k,condition):return iff(condition,[vis(k,True)],[vis(k,False)])
def tex(key):return ex(100115,'GET_TEXTURE_KV',v.p,T('军藏_'+key))
def string(key):return kv(key,'STRING')
def has(key):return v.n.cond('HAS_KV_ANY',v.p,T('军藏_'+key))
def on_open():
    return [vis('演出层',False),iff(has('未读数'),[],[put('未读数',0),
            *[put('未读池'+str(i),0) for i in range(1,4)],*[put('未读'+str(i),0)for i in range(1,37)]])]
def draw_state():
    # All writes here are transient, made only inside the already paid commit loop.
    def feedback(i,idx,name,g):
        grade=GRADES.index(g);key=str(idx);pool='未读池'+str(1+(idx-1)//12)
        def setkey(k,value):return v.n.act('SET_ENTITY_KV',v.p,cat('军藏_'+k,i),v.val(value))
        cap=tab('品质兑换',g,'持有上限')
        return [setkey('展示名',name),setkey('品签',lit(100115,badge(g))),
            setkey('边色',COLORS[grade]),setkey('角饰',lit(100115,CORNERS[grade])),
            iff(cmp(grade+1,'>',kv('最高档')),[put('最高档',grade+1),put('高亮序号',i),put('高亮藏品',idx)]),
            iff(eq(own(idx),0),[setkey('新得',1),put('未读'+key,1),put('未读数',add(kv('未读数'),1)),
                                 put(pool,add(kv(pool),1))],[setkey('新得',0)]),
            iff(cmp(own(idx),'>=',cap),[setkey('持有量',''),setkey('折算',cat('折算 +',tab('品质兑换',g,'满级折算'),' 积分'))],
                [setkey('持有量',cat('持有 ',add(own(idx),1),' / ',cap)),setkey('折算','')])]
    return feedback
def finish():return [vis('演出层',False),vis('结果层',True),put('弹窗',2)]
def results():
    num,gain,node=begin('展示结果','仅显示成功结算的结果。按原始顺序展示，演出取最早的最高品质。','抽数','积分','节点')
    stamp=local('本次累计')
    def reward(k,i):
        return [pic(k,tex('图'+i)),tint(k+'边',string('边色'+i)),pic(k+'标',tex('品签'+i)),
                *[pic(k+'角'+str(j),tex('角饰'+i)) for j in range(4)]]
    def display(k,i):
        return [*reward('所得图'+k,i),label('所得名'+k,string('展示名'+i)),label('所得量'+k,string('持有量'+i)),
            label('折算'+k,string('折算'+i)),toggle('首获'+k,eq(kv('新得'+i),1))]
    for j in range(1,11):
        k=str(j)
        emit(iff(eq(num,10),[vis('结果'+k,True),*display(k,k)],[vis('结果'+k,False)]))
    emit(iff(eq(num,1),[vis('单件',True),*display('单','1')],[vis('单件',False)]))
    base=add(num,tab('宝箱池',kv('池'),'每抽积分'),'*')
    emit(label('积分明细','基础 +',base,'       满级折算 +',sub(gain,base),'       累计节点 +',node),
        label('结果积分','本次共得 +',add(gain,node),' 积分      当前积分 ',balance(3)),
        pic('演出场景',tab('宝箱池',kv('池'),'宝箱插画','TEXTURE')),
        *bykey(kv('高亮序号'),[(i,[*reward('亮相图',str(i)),label('亮相名',string('展示名'+str(i)))])for i in range(1,11)]))
    def scale(k,a,b,d):
        return v.n.act('SET_UI_COMP_ANIM_SCALE',v.p,field(k),*[lit(100000,float(x))for x in (a,a,b,b,d)],
                       op_arg=[lit(100313,3)],op_arg_enable=[True])
    def timer(sec,actions):
        return v.n.act('RUN_ONCE_TIMER_NO_SAVE',lit(100000,sec),
           ex(100022,1,iff([eq(kv('开启'),1),eq(kv('弹窗'),4),eq(stamp,total())],actions)),local_var=tup({},{}))
    emit(setv(stamp,total()),put('弹窗',4),vis('结果层',False),vis('箱光',False),vis('亮相',False),
         vis('演出层',True),scale('演出场景',1.,1.07,.73),
         timer(.20,[vis('箱光',True),scale('箱光',.16,1.08,.55)]),
         timer(.68,[vis('亮相',True),scale('亮相',.56,1.,.38)]),timer(1.48,finish()))
def gains(inc,summary):
    count=local('可提升项数')
    out=[setv(summary,''),setv(count,0)]
    for j,(_,name,den,cap) in enumerate(rows('属性上限')):
        delta=inc[j]
        denom=int(den) if j==2 else int(den)//100
        f=ex(100000,'ARITHMETIC_OPERATION',ex(100000,'I2F',delta),lit(100017,'/'),lit(100000,float(denom)))
        value=ex(100003,'FLOAT_TO_STR_NEW',f,I(2 if j==2 else 3),op_arg=[None],op_arg_enable=[False])
        out.extend([setv(delta,kv('增量'+str(j))),
             iff(cmp(add(get(31+j),delta),'>',int(cap)),[setv(delta,sub(int(cap),get(31+j)))]),
             iff(cmp(delta,'>',0),[iff(eq(count,2),[setv(summary,cat(summary,'\n'))]),
                 setv(summary,cat(summary,name,' +',value,'' if j==2 else '%','  ')),setv(count,add(count,1))])])
    out.append(iff([cmp(x,'<=',0) for x in inc],[setv(summary,'属性已封顶，仅增加持有量')]))
    return out
def exchange_preview(item,cost,amount,inc,summary):
    return [*gains(inc,summary),vis('兑换预览',True),label('确认标题','兑换  ',string('藏品名称')),
        label('确认信息','持有 ',amount,' → ',add(amount,1),'      军藏积分 ',balance(3),' → ',sub(balance(3),cost)),
        label('确认明细',summary),label('确认操作',cost,' 积分 · 确认兑换'),label('确认生效','收藏加成下次进入正式关卡生效'),
        put('候选',item),put('确认',1),put('弹窗',1),vis('确认层',True)]
def refresh():
    begin('刷新界面','页签与宝箱选中态、全池解锁、分池保底及累计奖励。')
    pool=kv('池');page=kv('页')
    cnt=get(add(10,pool));pity=get(add(20,pool))
    def prop(name):return tab('宝箱池',pool,name)
    limit=prop('保底抽数')
    emit(label('提示',''),label('积分余额','军藏积分 ',balance(3)),iff(eq(page,3),
        [pic('券图',icon('spirit')),label('券余额','遗物券 ',balance(2))],
        [pic('券图',icon('ticket')),label('券余额','寻宝券 ',balance(1))]))
    for j,k in enumerate(['宝箱页','图鉴页','遗物页'],1):
        emit(toggle(k,eq(page,j)),toggle('当前页'+str(j),eq(page,j)))
    emit(toggle('选池区',cmp(page,'<=',2)))
    for j in (1,2,3):
        k=str(j);threshold=tab('宝箱池',j,'解锁总抽数')
        emit(toggle('当前池'+k,eq(pool,j)),
             iff(cmp(total(),'<',threshold),[label(x+k,'累计 ',threshold,' 抽解锁')for x in ['池状态','已选状态']],
                [label(x+k,'累计 ',get(10+j),' 抽')for x in ['池状态','已选状态']]))
    progress=ex(100002,'F2I',ex(100000,'ARITHMETIC_OPERATION',ex(100000,'I2F',add(388,pity,'*')),
                lit(100017,'/'),ex(100000,'I2F',limit)))
    emit(iff(eq(page,1),[
        pic('宝箱插画',tab('宝箱池',pool,'宝箱插画','TEXTURE')),label('累计','全池累计  ',total(),' 抽'),
        iff(cmp(total(),'>=',tab('宝箱池',3,'解锁总抽数')),[label('解锁进度','✓  全部宝箱已解锁')],
            [iff(cmp(total(),'>=',tab('宝箱池',2,'解锁总抽数')),[label('解锁进度','再开 ',sub(tab('宝箱池',3,'解锁总抽数'),total()),' 次解锁镇军')],
                [label('解锁进度','再开 ',sub(tab('宝箱池',2,'解锁总抽数'),total()),' 次解锁战功')])]),
        label('单价','×',prop('单抽券')),label('十价','×',prop('十连券')),label('保底值',pity,' / ',limit),
        iff(cmp(pity,'>',0),[vis('保底条',True),v.n.act('SET_UI_COMP_SIZE',v.p,field('保底条'),progress,I(15))],[vis('保底条',False)]),
        iff(cmp(cnt,'>=',100),[label('本池累计','本池累计 ',cnt,' 抽'),label('徽记','徽记 · ',tab('单池累计奖励',100,cat(tab('宝箱池',pool,'名称','STRING'),'徽记'),'STRING'))],
            [label('本池累计','本池累计 ',cnt,' / 100'),label('徽记','节点积分自动发放')]),
        iff(cmp(total(),'<',prop('解锁总抽数')),[label('保底','还差 ',sub(prop('解锁总抽数'),total()),' 抽解锁'),enable('单抽',False),enable('十连',False)],
           [iff(eq(get(4),0),[label('保底','首次单抽必得 SSR')],
              [iff(eq(pool,3),[label('保底','最多再开 ',sub(limit,pity),' 次，必得 SSR 或以上')],
                  [label('保底','最多再开 ',sub(limit,pity),' 次，必得 SSR')])]),
            *[iff(cmp(balance(1),'>=',prop(c)),[enable(k,True)],[enable(k,False)]) for k,c in [('单抽','单抽券'),('十连','十连券')]]])
        ]),iff(eq(page,2),[call('藏品图鉴')]),iff(eq(page,3),[call('遗物图鉴')]),
        toggle('图鉴红点',cmp(kv('未读数'),'>',0)),
        *[toggle('池红点'+str(i),cmp(kv('未读池'+str(i)),'>',0)) for i in (1,2,3)])

def collection():
    begin('藏品图鉴','按池显示不同藏品收集数和未读状态。详情预览兑换后的实际属性变化。')
    pool=kv('池');item=kv('藏品');amount=local('收集种类')
    groups=defaultdict(list);details=[]
    inc=[local('净增'+str(i))for i in range(4)];summary=local('属性变化','STRING')
    emit(setv(amount,0))
    for idx,(code,name,k,g,*attrs) in enumerate(rows('藏品'),1):
        j=int(k);cell=str((idx-1)%12+1);unread='未读'+str(idx);unreadpool='未读池'+str(j)
        cap=tab('品质兑换',g,'持有上限');cost=tab('品质兑换',g,'兑换价')
        im=tab('藏品',code,'展示图标','TEXTURE')
        groups[j]+=[pic('藏图'+cell,im),*style('藏图'+cell,g),label('藏名'+cell,name),
            iff(cmp(own(idx),'>',0),[setv(amount,add(amount,1)),vis('藏暗'+cell,False)],[vis('藏暗'+cell,True)]),
            toggle('满级'+cell,cmp(own(idx),'>=',cap)),toggle('藏选'+cell,eq(item,idx)),
            label('藏量'+cell,own(idx),' / ',cap),toggle('新藏'+cell,eq(kv(unread),1))]
        details.append((idx,[put('上限',cap),put('价格',cost),put('藏品名称',name),
            iff(eq(kv(unread),1),[put(unread,0),put(unreadpool,sub(kv(unreadpool),1)),put('未读数',sub(kv('未读数'),1)),vis('新藏'+cell,False)]),
            *[put('增量'+str(i),int(attrs[i])) for i in range(4)],
            pic('藏品特写',im),*style('藏品特写',g),pic('确认图',im),*style('确认图',g),
            label('名称',name),label('持有','持有  ',own(idx),' / ',cap),label('积分价',cost),
            put('满级折算',tab('品质兑换',g,'满级折算'))]))
    emit(label('图鉴标题',tab('宝箱池',pool,'名称','STRING'),'宝箱 · 藏品'),
         *bykey(pool,list(groups.items())),*bykey(item,details),label('收集进度','收集进度  ',amount,' / 12'))
    cap=kv('上限');cost=kv('价格')
    for i in range(8):
        emit(toggle('刻底'+str(i),cmp(cap,'>',i)),toggle('刻度'+str(i),cmp(own(item),'>',i)))
    emit(iff(cmp(own(item),'>=',cap),[label('兑换价','已满级'),label('兑换字','已满级'),vis('预览标题',False),
        label('收益','重复获得将折算 ',kv('满级折算'),' 积分'),enable('兑换',False)],
        [vis('预览标题',True),*gains(inc,summary),label('收益',summary),label('兑换字','兑换一件'),
        iff(cmp(total(),'<',tab('宝箱池',pool,'解锁总抽数')),[label('兑换价','该宝箱尚未解锁'),enable('兑换',False)],
          [iff(cmp(balance(3),'<',cost),[label('兑换价','还差 ',sub(cost,balance(3)),' 积分'),enable('兑换',False)],
            [label('兑换价','下次进入正式关卡生效'),enable('兑换',True)])])]))
def relic_page():
    begin('遗物图鉴','区分已获得、已携带、当前候选。选中槽位与列表角标对应。')
    rel=kv('遗物');slot=kv('槽')
    amount=local('已收藏');equipped=local('已携带');weight=local('剩余总权重')
    emit(setv(amount,0),setv(equipped,0),setv(weight,0))
    details=[];slotacts=[]
    for g,_ in rows('遗物品质'):emit(put('剩余'+g,0))
    for idx,(code,name,g,role,w,_) in enumerate(rows('遗物'),1):
        im=tab('遗物',code,'展示图标','TEXTURE');k=str(idx)
        emit(iff(eq(relic(idx),1),[setv(amount,add(amount,1)),vis('遗暗'+k,False)],
                 [vis('遗暗'+k,True),put('剩余'+g,add(kv('剩余'+g),1))]),
             toggle('遗选框'+k,eq(rel,idx)),vis('遗态'+k,False))
        for i in range(1,4):
            emit(iff(eq(get(i,'携带'),idx),[vis('遗态'+k,True),label('编号'+k,i)]))
        details.append((idx,[pic('遗物特写',im),*style('遗物特写',g),pic('确认图',im),*style('确认图',g),put('遗物名称',name),
            label('遗物名称',name),label('遗物定位',g,'    ·    ',role)]))
        slotacts.append((idx,[put('槽名称',name),v.n.put(v.p,'军藏_槽图片',im)]))
    for g,_ in rows('遗物品质'):
        emit(iff(cmp(kv('剩余'+g),'>',0),[setv(weight,add(weight,tab('遗物品质',g,'基础权重')))]))
    emit(put('总权重',weight))
    for i in range(1,4):
        k=str(i);index=get(i,'携带')
        emit(iff(eq(index,rel),[setv(equipped,i)]),
            iff(eq(index,0),[pic('槽图'+k,icon('ding')),put('槽名称','空位 '+k)],
                [*bykey(index,slotacts),pic('槽图'+k,tex('槽图片'))]),
            label('亮槽名'+k,string('槽名称')),label('槽名'+k,string('槽名称')),
            iff(eq(slot,i),[vis('槽亮'+k,True),put('将替换',string('槽名称'))],[vis('槽亮'+k,False)]))
    cost=tab('规则','遗物单抽券','数值')
    emit(*bykey(rel,details),label('遗物标题','英魂遗物     ',amount,' / 40'),
        iff(eq(relic(rel),1),[enable('携带',True),iff(eq(equipped,0),
            [iff(eq(get(slot,'携带'),0),[label('遗物持有','将放入第 ',slot,' 槽'),label('携带文本','携带至第 ',slot,' 槽')],
                [label('遗物持有','将替换第 ',slot,' 槽 · ',string('将替换')),label('携带文本','更换遗物')])],
            [label('遗物持有','已携带    第 ',equipped,' 槽'),label('携带文本','卸下')])],
            [enable('携带',False),label('遗物持有','未获得'),label('携带文本','未获得')]),
        iff(cmp(amount,'>=',40),[enable('寻访',False),label('寻访字','已集齐')],
             [label('寻访字','×',cost,'   寻访一次'),iff(cmp(balance(2),'>=',cost),[enable('寻访',True)],[enable('寻访',False)])]))
def vetted(f):
    return v.verified_input(f,'currency-v1','history-fix-v1','n1','.')
def build():
    v.tables={f.stem:load(f) for f in (M/'tables').glob('军藏_*.json')}
    require(not v.plan(P,v.bind_art(v.build(v.DEFAULT))),'配表变化，请先核对')
    v.icons=load(v.PACKAGE/'y3-icons.json')
    v.order=sorted(range(1,41),key=lambda j:GRADES.index(rows('遗物')[j-1][2]))
    v.functions={};v.template=load(v.NAV);v.events=[];v.ui_nodes={}
    out={}
    a=out[UI]=vetted(UI);children=a['children'][0]['children']
    j,=[i for i,x in enumerate(children) if x['uid']==uid('军藏宝库')]
    children[j]=layout()
    ids=[x['uid']for x in walk(a) if 'uid'in x and 'children'in x]
    keys={x['uid']for x in v.ui_nodes.values()}
    require(all(ids.count(k)==1 for k in keys),'UI引用不唯一')
    for key,b in v.ui_nodes.items():
        w,h=b['size']['items'];x,y=b['pos_data']['items'][:2]
        require(0<=x-w/2 and x+w/2<=1920 and 0<=y-h/2 and y+h/2<=1080,key)
        if b.get('image',0)>134000000:require((P/'editor_table/editoricon'/f"{b['image']}.json").exists(),key)
    tr=out[TR]=vetted(TR);subs=tr['sub_trigger'];index=v.BASEID+300
    clicks=[subs[str(index+i)]['trigger_name'][3:] for i in range(1,81)]+['跳过']
    require(Counter(clicks)==Counter(v.events),'按钮事件与子触发不匹配')
    v.events=clicks
    for i,k in enumerate(clicks,1):
        number=index+i;event=v.ui_nodes[k]['event_list'][0]['name']
        if k=='跳过':
            require(str(number) not in subs,number)
            subtrigger=copy.deepcopy(subs[str(index+77)])
            subtrigger.update(trigger_name='军藏_跳过',trigger_id=number)
            subtrigger['event'][0]['args_list'][0]=lit(100067,event)
            subtrigger['action'][0]['args_list'][0]['args_list'][1]=I(i)
            v.renumber(subtrigger,v.Nodes(number))
            subs[str(number)]=subtrigger
            tr['action'][0]['args_list'][1]['args_list'].append(number)
        require(subs[str(number)]['event'][0]['args_list'][0]['args_list']==[event],k)
    presentation=sys.modules[__name__]
    v.economy();v.chest(presentation);v.relics(presentation);v.exchange(presentation)
    results();refresh();collection();relic_page();v.help_pages();v.navigation(presentation)
    for f,doc in v.functions.items():
        old=vetted(f)
        require((old['func_id'],old['trigger_id'])==(doc['func_id'],doc['trigger_id']),f)
        if f.stem[3:] not in ('交互','打开宝库','管理携带','开启宝箱','藏品兑换','展示结果','刷新界面','藏品图鉴','遗物图鉴'):continue
        d=out[f]=json.loads(json.dumps(doc));v.renumber(d,v.Nodes(d['trigger_id']))
        for x in walk(d):
            if x.get('arg_type')==100070 and x['sub_type']==1:require(x['args_list'][0]in keys,(f,x))
    print('UI',len(keys),'buttons',len(clicks),'files',len(out))
    return out
def main(install):
    publish(install,build,DEST)

def publish(install,build,DEST):
    def offline():require(not list((P/'lock').glob('*.lock')),'编辑器正在使用项目')
    if install:offline()
    docs=build()
    manifest={}
    for f,doc in docs.items():
        require(f.resolve().is_relative_to(M.resolve()),f)
        r=f.relative_to(P).as_posix()
        data=(json.dumps(doc,ensure_ascii=True,indent=4,separators=(', ',': ')).encode()
              if f.name=='uianim.json' else v.encode(doc))
        before=f.read_bytes()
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
        temp=dest.with_suffix('.jade_v2_tmp')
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
