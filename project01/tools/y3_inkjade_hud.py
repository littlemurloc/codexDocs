"""Build C HUD with verified Y3 imports. Stage and apply use the project's guarded release."""
import json,sys,uuid,hashlib
from copy import deepcopy as cp
from pathlib import Path
import y3_roster_rotation as q
from y3_roster_rotation import b,e,r,M,PROJECT,ROOT,at,args,ref,ex,lit,tup,text,I,B,yes,require,one,TP,NONE,STAGE_ID
from y3_roster_view import math
P=q.P
H=b.HUD
W='ui/动态白板(勿删).json'
A='uianim.json'
U=b.TR+'关卡初始化内容/universe02.json'
TEAM='ui/prefab/英雄队伍信息02.json'
CARD='ui/prefab/技能卡片.json'
AN='664388ab-e361-4338-ac10-5b5749b4af6f'
EQ='ui/装备三选一.json'
FILES=(H,W,A,EQ,b.U1,CARD,TEAM,q.CLICK,q.HUD,U)
WORK=ROOT/'tmp/ink-live'
SKIN=ROOT/'deliverables/InkJade'
ids={}
WHITE=(255,255,255,255)
GOLD=(244,211,142,255)
LIGHT=(255,246,222,255)
MUTE=(218,194,153,255)
DARK=(10,20,30,255)
FIRST=2101306200
def imports(guards):
    receipt={}
    for m in json.loads((SKIN/'manifest.json').read_bytes()):
        f=SKIN/m['file'];key=f.stem
        name='hud_inkjade_v1_'+key
        pkg=PROJECT/'custom/OriginalRes/icon'/(name+'.package')
        meta=json.loads((pkg/'meta.json').read_bytes())
        icon=PROJECT/f"editor_table/editoricon/{meta['id']}.json"
        info=json.loads(icon.read_bytes())
        assert meta['source_path']==info['res_name']==name+'.png' and info['key']==meta['id']
        assert r.sha(f.read_bytes())==r.sha((pkg/meta['source_path']).read_bytes())==m['sha256']
        assert info['size']==str(m['width'])+'X'+str(m['height'])
        for file in (pkg/'meta.json',pkg/meta['source_path'],icon):guards[file.relative_to(PROJECT).as_posix()]=r.sha(file.read_bytes())
        ids[key]=info['key']
        receipt[key]=dict(id=info['key'],name=name,sha256=m['sha256'])
    assert len(set(ids.values()))==12
    return receipt
def children(o):
    yield o
    for c in o.get('children',[]):yield from children(c)
def n(o,k):return one(a for a in o['children'] if a['name']==k)
def size(o):return o.get('size',tup(1920,1080))['items']
def place(p,k,x,y,w,h):
    return e.place(n(p,k) if isinstance(k,str) else k,x,y,w,h,*size(p))
def color(o,k,c):o[k]=list(c) if isinstance(o.get(k),list) else tup(*c)
def img(o,k):
    o.update(image=ids[k] if isinstance(k,str) else k,is_scale9_enable=False,cap_insets=tup(0,0,0,0),size_adaptive=False)
    color(o,'color',WHITE)
    return o
def label(o,s,c=LIGHT,txt=None):
    o.update(font=tup('HKSongW9',s),alignment=tup(2,8),border=False,shadow=False,gradient=False,label_effect=tup(*([False]*6)))
    color(o,'font_color',c)
    if txt is not None:o['text']=tup(txt,False)
    return o
def button(o,k,txt='',sz=22):
    o.update(font=tup('HKSongW9',sz),alignment=tup(2,8),is_scale9_enable=False,pressed_status_added=True,hover_status_added=True,disabled_status_added=True,touch_scale=tup(.97,.97))
    for state,c in zip(('normal','suspend','press','disabled'),(WHITE,(255,246,213,255),(187,179,159,255),(132,136,142,255))):
        o[state+'_picture']=ids[k]
        o[state+'_cap_insets']=tup(0,0,0,0)
        o[state+'_text']=tup(txt,False)
        color(o,state+'_color',c);color(o,state+'_font_color',LIGHT)
    return o
def extra(p,k,x,y,w,h,typ=4):
    o=dict(type=typ,uid=str(uuid.uuid5(uuid.NAMESPACE_URL,'map3/inkjade1/'+p['uid']+'/'+k)),name=k,children=[],event_list=[],swallow_touches=False,prefab_sub_key=None,scene_ui_name=None)
    p['children'].insert(0,o)
    return place(p,o,x,y,w,h)
def top(h):
    main=n(h,'main')
    mini=place(main,'mini_map',185,117,335,194)
    img(mini,'panel')
    n(mini,'image_30')['visible']=False
    t=place(main,'time_bg',960,985,1920,190)
    img(place(t,'image_25',237,140,448,62),'ink')
    img(extra(t,'菜单底板',1691,140,422,62),'ink')
    img(place(t,'时间底',960,118,380,143),'chapter')
    place(t,'player_attr_list',239,140,367,45)
    for item in n(t,'player_attr_list')['children']:
        label(place(item,'value',67,18,72,30),18)
    for key,x,y,width,sz in [('Chapter',921,131,110,24),('Difficulty',1019,131,72,23),('Boss_Rime_Text',897,96,56,17),('Boss_Rime',943,96,38,17),('time',1006,96,76,18)]:
        label(place(t,key,x,y,width,32),sz,GOLD if y==131 else LIGHT)
    n(t,'time_text')['visible']=False
    limit=place(t,'timeLimit',237,92,390,30)
    label(limit,18);limit.update(border=True,label_effect=tup(False,False,False,False,True,False),text_border_width=1)
    place(main,'LOGO',1380,985,115,27)
    pause=place(t,'暂停/恢复按钮',1568,140,112,44)
    for k in ['暂停','恢复']:button(place(pause,k,56,22,112,44),'ink',k,20)
    for k,x,name in [('exit_btn',1815,'退出'),('setting_btn',1692,'设置')]:button(place(t,k,x,140,112,44),'ink',name,20)
    meter=place(h,'战斗次数血量',960,1016,1000,104)
    for enemy in [False,True]:
        side='enemy' if enemy else 'ally'
        group=place(meter,'敌方血量' if enemy else '我方血量',817 if enemy else 183,52,346,104)
        bar=place(group,'bar_progress',173,67,338,42)
        img(place(bar,'progress_bg_img',169,21,338,42),'hp_'+side)
        # Preserve native progress references and reversal, darken the unfilled part.
        color(n(bar,'progress_bg_img'),'color',(78,80,88,255))
        fg=place(bar,'progress_bar_img',169,21,314,28)
        fg['image']=ids['fill_'+side]
        label(place(bar,'progress_percent_label',169,21,256,28),18)
        icon=place(group,'icon',304 if enemy else 42,19,38,38)
        img(icon,'portrait')
        head=place(icon,'head',19,19,33,33)
        label(place(head,'阵线标识',16.5,16.5,30,30),16)
        x=214 if enemy else 132
        img(extra(group,'次数底板',x,19,160,34),'ink')
        label(place(group,'剩余波次' if enemy else '重试',x,19,140,28),17,GOLD)
    star=place(h,'波次星级奖励',960,901,426,70)
    img(extra(star,'星级计时底板',213,35,452,78),'ink')
    # Reuse the width, pointer travel and dynamic timing from universe01.
    for i in range(1,4):img(n(star,str(i)+'星徽记底'),'ink')
    place(n(main,'右下'),'buff_list_1',262,932,260,44)
def commands(h):
    g=place(h,'战斗三选一快捷入口',1647,141,494,104)
    img(extra(g,'抽选底板',247,52,494,104),'panel')
    for i,k in enumerate(['招募武将','军略','装备补给']):
        o=button(place(g,k,92+i*155,52,146,83),'socket')
        place(o,k+'图标',29,56,24,24)
        label(place(o,k+'键位',88,56,82,28),19)
        place(o,k+'货币',47,26,19,19)
        label(place(o,k+'消耗',89,26,64,23),17,GOLD)
    g=place(h,'卡牌按钮区域',1647,54,494,70)
    img(extra(g,'卡池底板',247,35,494,71),'panel')
    for i,k in enumerate(['卡牌刷新按钮','卡牌卡池按钮']):
        old=n(g,k)['normal_picture']
        a=button(place(g,k,130+i*234,35,220,54),'ink','     '+['刷新军略','我的卡池'][i],20)
        img(extra(a,'入口图标',41,27,42,42),old)
    phase=n(n(h,'阶段UI'),'阶段_1')
    ok=button(place(phase,'阶段确认按钮',1751,244,266,76),'cinnabar','开始挑战',28)
    n(ok,'image_17')['visible']=False
    button(place(phase,'布阵入口',1507,244,195,76),'jade','布阵  [B]',24)
    button(place(n(n(h,'阶段UI'),'阶段_2'),'阶段确认按钮',1651,239,215,64),'jade','胜利',23)
    board=place(phase,'上阵面板',960,552,818,490)
    img(n(board,'bg'),'panel')
    n(board,'对决')['scale']=tup(.64,.64)
    img(n(n(board,'bg'),'image_21'),'ink')
    label(n(n(n(board,'bg'),'image_21'),'我方'),23)
    for k in ('我方','敌方'):label(n(board,k),23,GOLD)
    for o in children(board):
        if o['name']=='frameIMG':img(o,'socket')
    button(n(board,'exit'),'jade','确认布阵',23)
    # The card list is traversed by ECA. No decoration may be inserted as a list item.
    scroll=place(h,'scroll_view_skill',960,130,786,212)
    scroll.update(margin=10.,size_change_according_children=False)
    scroll.update(visible=False,bg_image=ids['panel'],bg_color=tup(255,255,255,235),cap_insets=tup(20,18,20,18))
def roster(h):
    # Keep the modal pickers above the roster. The 436 px native chat has priority on the left.
    place(h,'cards3in1',981,540,1000,500)['scale']=tup(.87,.87)
    place(h,'路线选择3in1',982,540,1000,500)['scale']=tup(.94,.94)
    host=place(h,'英雄信息区',960,540,1920,1080)
    host.update(swallow_touches=False,clip_enabled=False)
    p=place(host,'英雄队伍头像',960,82,764,360)
    p.update(swallow_touches=False,clip_enabled=False)
    img(place(p,'背景',382,180,764,360),'panel')['visible']=False
    img(extra(p,'单排底板',382,240,764,240),'panel')
    def line(k,x,y,w,h):
        a=place(p,k,x,y,w,h);color(a,'color',(190,156,88,140))
    line('统计分隔',314,316,1,27)
    line('队伍标题底板',382,281,708,1)
    line('队伍分隔',382,149,708,1)
    label(place(p,'标题',166,317,286,36),18,GOLD)
    label(place(p,'操作说明',416,317,192,36),17)
    for k,y in [('上阵',213),('待命',88)]:
        label(place(p,k+'行',72,y,96,32),22,GOLD if k=='上阵' else MUTE)
        line(k+'行底',132,y,2,56)
    for k in ('上阵','下阵'):
        o=button(place(p,k,687,317,126,53),'jade' if k=='上阵' else 'cinnabar')
        label(place(o,k+'文字',63,26,102,38),23)
    label(place(p,'空位提示',432,81,440,36),19,MUTE)
    for k in ('队伍分隔','待命行','待命行底','空位提示'):n(p,k)['visible']=False
    for i in range(10):
        s=place(p,str(i+1),193+123*(i%5),207 if i<5 else 82,106,118)
        place(s,'头像',53,70,66,66)
        img(place(s,'头像边框',53,70,74,80),'portrait')
        img(place(s,'选中框',53,65,92,93),'selected')
        label(place(s,'姓名',53,12,104,24),19)
        place(s,'阵亡',53,70,66,30)
    for i,(k,txt,x,y) in enumerate([('待命展开','展开',564,317),('待命收起','收起',564,317),('待命下页','下一页',74,46),('待命上页','上一页',74,46)]):
        bt=extra(p,k,x,y,108,46,1)
        p['children'].remove(bt);p['children'].append(bt)
        button(bt,'jade' if i<2 else 'ink',txt,19)
        bt.update(visible=i==0,swallow_touches=True,event_list=[dict(action_list=[],enabled=True,name='战斗HUD_'+k,not_wait_network=False,sound_id=None,type=30)])
    details=place(host,'scroll_view_team2',255,811,470,300)
    assert len(details['children'])==10
    for d in details['children']:
        place(details,d,235,150,470,300)
        img(extra(d,'武将信息底板',235,150,470,300),'panel')
        fr=place(d,'bgFrame',96,150,166,272)
        place(fr,'bg',83,118,168,302)
        place(d,'sequence_animation_select',96,150,160,252)
        attr=place(d,'attr_list',320,205,268,170)
        n(attr,'image_32')['visible']=False
        label(place(attr,'name',66,145,126,36),24,GOLD)
        for j,key in enumerate(('attack','defence','attack_speed','move_speed')):
            a=place(attr,key,68+(j%2)*130,64-(j//2)*25,127,25)
            place(a,'attr_icon',10,13,17,17)
            label(place(a,'label_24',40,13,42,24),16,MUTE)
            label(place(a,'attr_value',91,13,68,24),16)
        exp=place(d,'exp',320,201,252,6)
        label(place(exp,'等级',178,64,68,28),17,GOLD)
        hp=place(d,'main_hp_bar',320,222,252,21)
        label(place(hp,'hp_value',126,10,230,21),15)
        place(hp,'hp_recover',230,10,45,19)
        place(d,'main_mp_bar',320,190,252,9)
        for k,yy in [('skill',102),('equits',40)]:
            a=place(d,k,343 if k=='skill' else 304,yy,250 if k=='skill' else 136,75 if k=='skill' else 60)
            a['scale']=tup(.76,.76) if k=='skill' else tup(.88,.88)
            label(extra(d,('技能' if k=='skill' else '道具')+'标题',212,yy,50,28,3),18,MUTE,'技能' if k=='skill' else '道具')
            if k=='equits':
                for o in a['children']:img(n(o,'equip_bg_img'),'socket')
        auto=place(d,'自动战斗',387,40,35,35)
        label(place(auto,'title',57,18,46,27),17,GOLD,'自动')
def eca_roster(doc):
    t=doc[q.HUD];u=doc[q.CLICK]
    new=e.Nodes(FIRST)
    seq=args(at(t['action'][1],1))
    render=args(at(seq[4],1,2,1,0,1,0,1,0,1,0,1))
    assert at(render[4],1,0)['action_type']=='SET_UI_COMP_VISIBLE'
    path=lambda k:e.path(P,q.PANEL,k)
    vis=lambda k:ex(100001,'GET_UI_COMP_VISIBLE',P,path(k))
    expanded=e.declare(t,'BOOLEAN','显示待命行')
    page=e.declare(t,'BOOLEAN','显示待命次页')
    bench=q.integer('待命人数');idx=q.integer('本次绘制位置');active=q.integer('当前出战人数')
    row=math(idx,'-',active)
    show=e.declare(t,'BOOLEAN','本页可见')
    slot=ref('UI_COMP','当前头像')
    # The two persistent controls mirror each player's local UI state. No new save keys.
    seq[4:4]=[new.set(expanded,vis('待命收起')),new.set(page,vis('待命上页')),
      new.branch([new.cmp(bench,'<=',I(5))],[new.set(page,B(False))])]
    # Use the existing indices for selection and KV binding even on page two.
    render[4]=new.branch([new.cmp(ex(100001,'GET_UI_COMP_VISIBLE',P,slot),'!=',show,'BOOL_COMPARE')],[new.vis(P,slot,show)])
    render[4:4]=[new.set(show,B(True)),new.branch([q.tag(new,q.unit('当前英雄'))],[
        new.set(show,B(False)),new.branch([yes(new,expanded),q.logic(new,'OR',
          q.logic(new,'AND',yes(new,page,False),new.cmp(row,'<=',I(5))),
          q.logic(new,'AND',yes(new,page),new.cmp(row,'>',I(5))))],[new.set(show,B(True))])])]
    layout=at(render[7],1,3)
    assert at(layout,0,0)['condition_type']=='UNIT_HAS_TAG'
    def pos(col,yy):
        xx=math(I(193),'+',math(math(col,'-',I(1)),'*',I(123)))
        return new.act('SET_UI_COMP_POSITION_NO_TRANS',P,slot,ex(100000,'I2F',xx),b.f(float(yy)))
    args(at(layout,1))[:]=[new.branch([new.cmp(row,'>',I(5))],[pos(math(row,'-',I(5)),82)],[pos(row,82)])]
    # Keep support for higher deployment limits in special modes.
    for o in q.walk(at(layout,2)):
        if o.get('action_type')=='SET_UI_COMP_POSITION_NO_TRANS':
            at(o,3)['args_list']=[207.]
            for a in q.walk(at(o,2)):
                if a.get('args_list')==[100]:a['args_list']=[123]
    seq.extend([new.branch([yes(new,expanded),new.cmp(bench,'>',I(5))],[
       new.branch([yes(new,page)],[new.vis(P,path('待命上页'),True),new.vis(P,path('待命下页'),False)],
            [new.vis(P,path('待命上页'),False),new.vis(P,path('待命下页'),True)])],
       [new.vis(P,path('待命上页'),False),new.vis(P,path('待命下页'),False)]),
       new.branch([yes(new,expanded,False)],[new.vis(P,path('空位提示'),False)])])
    # Keep all row visibility writes conditional when refreshing unchanged selections.
    def change(control,flag):
        return new.branch([yes(new,vis(control),not flag)],[new.vis(P,path(control),flag)])
    for branch in (at(seq[-2],1,0,1),at(seq[-2],1,0,2),at(seq[-2],2),at(seq[-1],1)):
        for j,original in enumerate(args(branch)):
            assert original['action_type']=='SET_UI_COMP_VISIBLE'
            args(branch)[j]=change(at(original,2,2,0),at(original,1,0))
    # A panel offset moves the unchanged active row and header as a unit.
    for i,k in enumerate(('待命展开','待命收起','待命下页','待命上页')):
        tid=FIRST+1+i;g=e.Nodes(tid)
        c=cp(u['sub_trigger']['2101302302'])
        c.update(trigger_id=tid,trigger_name='备战队伍：'+k,var_data=[{},{},[]],
          event=[g.node('event_type','TRIGGER_COMPONENT_EVENT',ex(100067,'STR_TO_UI_EVENT',text('战斗HUD_'+k)))])
        action=[]
        def toggle(key,flag):action.append(g.vis(TP,e.path(TP,q.PANEL,key),flag))
        if i<2:
            for s in ['背景','队伍分隔','待命行','待命行底','待命收起']:toggle(s,i==0)
            for s in ['单排底板','待命展开']:toggle(s,i==1)
            action.append(g.act('SET_UI_COMP_POSITION_NO_TRANS',TP,b.ui(q.PANEL),b.f(960.),b.f(202. if i==0 else 82.)))
        toggle('待命上页',i==2);toggle('待命下页',i==3)
        action.append(g.call(q.REFRESH,TP,NONE,B(True)))
        c['action']=[g.branch([g.cmp(STAGE_ID,'==',I(1)),yes(g,ex(100001,'GET_UI_COMP_VISIBLE',TP,e.path(TP,q.PANEL,k)))],action)]
        assert str(tid) not in u['sub_trigger']
        u['sub_trigger'][str(tid)]=c;u['action'].append(tid)
    for arg in args(u['sub_trigger']['2099947409']['action'][0])[2:6]:
        assert args(arg)==[1.5];args(arg)[0]=1.04

def battle(doc):
    h=doc[H];w=doc[W]
    n(n(doc[EQ],'equipment_offers'),'bg')['scale']=tup(.885,.885)
    card=doc[CARD]['data'];inner=n(card,'技能卡片')
    card['size']=tup(145,188)
    place(card,inner,72.5,94,145,188)
    img(place(inner,'bg',72.5,94,145,188),'socket')
    n(n(inner,'bg'),'img')['visible']=False
    icon=place(inner,'skillIcon',72,125,88,88)
    place(icon,'icon',44,44,88,88)
    place(icon,'frame',44,44,90,90)
    name=place(inner,'skillName',72,65,132,26)
    n(name,'bg')['visible']=False
    label(place(name,'text',66,13,132,26),17,GOLD)
    desc=place(inner,'skillDes',72,29,128,44)
    n(desc,'bg')['visible']=False
    label(place(desc,'text',64,22,128,44),12)
    head=place(inner,'head',28,158,40,40)
    place(head,'icon',20,20,35,35)
    ring=img(place(head,'frame',20,20,40,42),'portrait')
    place(ring,'text',20,8,25,20)
    level=place(inner,'level',96,170,100,20);level['scale']=tup(.72,.72)
    place(inner,'quality',124,94,18,18)
    for key in ('block','cardBackImg'):place(inner,key,72.5,94,145,188)
    u=doc[U]['sub_trigger']
    for tid,vals in [('137880265',[0.,94.,0.,103.,0.]),('423092938',[0.,103.,0.,94.,0.]),('1144513224',[32.,94.,0.,94.,.22]),('300589782',[70.,0.,0.,0.,.24])]:
        act=one(o for o in q.walk(u[tid]['action']) if o.get('action_type')=='SET_UI_COMP_ANIM_POS')
        assert len(args(act))==7
        for a,v in zip(args(act)[2:],vals):assert a['sub_type']==1;args(a)[0]=v
    for a in args(u['137880265']['action'][2])[2:6]:
        assert args(a)==[1.5];args(a)[0]=1.045
    seq=doc[b.U1]['sub_trigger']['1252758182']['action'][4]
    maker=e.Nodes(FIRST+6)
    for i in range(3):
        branch=at(seq,1,0,1,i)
        assert at(branch,0,0,2)==I(i+1)
        rows=args(at(branch,1))
        assert at(rows[1],2)==b.ui(n(n(h,'阶段UI'),'阶段_2')['uid'])
        rows.append(maker.vis(at(rows[1],0),n(h,'scroll_view_skill')['uid'],i==1))
    # The grid keeps all dynamic item indices and retains the automatic-cast switch.
    report=place(w,'战斗阶段队伍信息',1690,526,416,474)
    img(place(report,'bg',208,237,416,474),'panel')
    label(place(n(report,'bg'),'label_14',208,440,300,38),24,GOLD,'战 斗 队 伍')
    body=place(report,'队伍信息展示',208,213,396,410)
    grid=place(body,'grid_view',198,205,396,410)
    grid.update(grid_size=tup(384,72),grid_space=tup(4,7),grid_margin=[6.,6.,6.,6.])
    team=doc[TEAM]['data'];team['size']=tup(384,72)
    a=place(team,'英雄队伍信息',192,36,384,72)
    img(place(a,'bg',192,36,384,70),'ink')
    face=place(a,'icon01',44,36,46,46)
    label(place(face,'text01',93,23,88,32),18)
    unit=place(a,'icon02',176,36,34,34)
    label(place(unit,'text01',74,17,76,31),16,MUTE)
    label(place(unit,'text02',140,17,57,32),17,GOLD)
    place(a,'自动开关',345,36,38,38)
    info=place(w,'单位选择信息展示',1690,877,416,188)
    img(place(info,'bg',208,94,416,188),'panel')
    place(info,'bg_4',208,95,360,1)
    face=place(info,'头像信息',208,140,80,80)
    label(place(face,'text',40,13,148,24),18,GOLD)
    place(info,'属性信息',208,73,276,39)
    place(info,'技能信息',208,31,250,40)
    wave=n(w,'波次奖励演出')
    img(n(wave,'青玉波次奖励卷面'),'panel')
    label(n(wave,'波次奖励档位'),29,GOLD)
    label(n(wave,'实际战斗用时'),19,LIGHT)
    for a in children(wave):
        if a['name'].endswith('到账数额'):label(a,21,GOLD)
    button(n(wave,'本波确认继续'),'cinnabar','确认继续',25)
    # Chat stays native. Only its top-level translation changes, including its input channel.
    c=n(w,'chat_box')
    c['pos_data']=tup(232.,435.,232/1920*100,435/1080*100,0,0)
    cut=place(w,'插画特写',255,807,470,296)
    cut.update(clip_enabled=True,swallow_touches=False)
    anim=w['anim_data'][AN]
    assert doc[A][AN]==anim
    for k,x,y,width,height in [('立绘',101,148,162,296),('bg',224,148,310,196),('bar',204,32,386,53),('skill',255,119,82,82)]:
        obj=place(cut,k,x,y,width,height)
        track=one(t for t in anim['dt'] if t['name']==obj['uid'])
        for prop in track['dt']:
            if prop['tp'] in (1,9):
                assert list(prop['dt'])==['0']
                prop['dt']['0']['val']=[100*x/470,100*y/296,x,y] if prop['tp']==1 else tup(width,height)
    place(cut,'video',235,148,430,290)
    place(n(cut,'skill'),'icon',41,41,82,82)
    bar=img(n(cut,'bar'),'ink')
    label(place(bar,'text',193,26,320,40),24,GOLD)
    doc[A][AN]=cp(anim)
    place(w,'战力提升展示',960,804,417,73)
    place(w,'阶段提示',960,687,500,300)
    place(w,'跑马灯',960,844,878,56).update(clip_enabled=True)
    place(w,'人物信息提示',1282,649,332,660)
def validate(old,doc):
    h,w=doc[H],doc[W]
    for k in (H,W,CARD,TEAM,EQ):
        def index(o):
            field='prefab_sub_key' if 'data' in o else 'uid'
            items=[v for v in children(o.get('data',o)) if v.get(field)]
            out={v[field]:v for v in items}
            assert len(out)==len(items),(k,'duplicate ID')
            return out
        before,after=index(old[k]),index(doc[k])
        for uid,a in before.items():
            for field in ['type','name','event_list','prefab_sub_key']:
                assert a.get(field)==after[uid].get(field),(k,a['name'],field)
        if k in (TEAM,CARD):assert list(before)==list(after)
    chat=cp(n(w,'chat_box'));chat['pos_data']=n(old[W],'chat_box')['pos_data']
    assert chat==n(old[W],'chat_box')
    assert doc[A][AN]==w['anim_data'][AN]
    assert all(a==old[A][key] for key,a in doc[A].items() if key!=AN)
    assert n(h,'scroll_view_skill')['children']==[] and len(n(n(h,'英雄信息区'),'scroll_view_team2')['children'])==10
    assert n(h,'scroll_view_skill')['visible']==False
    panel=n(n(h,'英雄信息区'),'英雄队伍头像')
    c=doc[q.CLICK];assert len(c['action'])==len(set(c['action']))==14
    for i in range(1,5):
        t=c['sub_trigger'][str(FIRST+i)]
        assert t['p_trigger_id']==c['trigger_id'] and t['trigger_id'] in c['action']
        event=at(t['event'][0],0,0,0)
        assert len([v for v in children(panel) for a in v.get('event_list',[]) if a['name']==event and a['enabled']])==1
    for key in (q.CLICK,q.HUD,U,b.U1):
        from collections import Counter
        cnt=lambda t:Counter(v['element_id']for v in q.walk(t) if 'element_id'in v)
        prev,now=cnt(old[key]),cnt(doc[key])
        assert not [i for i,m in now.items() if m>max(prev[i],1)],key
    for key in (q.CLICK,q.HUD,U,b.U1):
        before=old[key].get('sub_trigger',{})
        changed={k for k,v in before.items() if doc[key]['sub_trigger'][k]!=v}
        exp={q.CLICK:{'2099947409'},q.HUD:set(),U:{'137880265','423092938','1144513224','300589782'},b.U1:{'1252758182'}}
        assert changed==exp[key],(key,changed)
    assert not set(ids.values())-set(int(x) for x in __import__('re').findall(r'134\d{6}',str([doc[k]for k in (H,W,TEAM,CARD)])))
    print('Original UIDs, prefab bindings, UI events, timeline, new handlers, old triggers, 12 image references and native chat verified.')
def encode(k,o):
    if k==A:return json.dumps(o,ensure_ascii=True,indent=4,separators=(', ',': ')).replace('\n','\r\n' if b'\r\n' in (M/k).read_bytes() else '\n').encode()
    return q.encode(k,o)
def build():
    guards={k:r.sha((PROJECT/k).read_bytes()) for k in ['header.project','maps/map3/'+q.CREATE]}
    imports(guards)
    before={k:(M/k).read_bytes()for k in FILES}
    old={k:json.loads(v)for k,v in before.items()}
    for k,v in old.items():assert encode(k,v)==before[k],k
    doc=cp(old)
    top(doc[H]);commands(doc[H]);roster(doc[H]);eca_roster(doc);battle(doc)
    validate(old,doc)
    return before,{k:encode(k,v) for k,v in doc.items()},guards
if __name__=='__main__':
    if sys.argv[1]=='stage':
        r.stage(build,WORK)
        (ROOT/'deliverables/InkJade-Y3-icons.json').write_text(json.dumps(imports({}),indent=2),'utf8')
    if sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=WORK,prefix='ProjectMonster02-InkJade-HUD-')
    if sys.argv[1]=='verify':r.verify(json.loads((WORK/'checksums.json').read_bytes()))

