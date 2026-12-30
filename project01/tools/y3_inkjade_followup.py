"""Small, guarded follow-up for the HUD already imported into map3."""
import sys, subprocess, zipfile
from contextlib import ExitStack
from datetime import datetime
from collections import Counter
from y3_inkjade_hud import *

WORK2=ROOT/'tmp/ink-live-fix'
LOBBY=b.TR+'UI/安全区主界面.json'
INIT=b.TR+'UI/初始化界面事件.json'
TABLE='tables/单位总属性展示详情表.json'
ZHANG='ability/134271608.json'
PATCH=(H,W,TEAM,b.U1,INIT,LOBBY,TABLE,ZHANG)
CHAPTER=PROJECT/'maps/EntryMap'
GMP='327119510227746885242211699620585690777.gmp'
ENV='envtime.json'
def elem(t,key):
    return one(o for o in q.walk(t) if o.get('element_id')==key)

def pin_right(parent,key,x,y,width,height):
    obj=place(parent,key,x,y,width,height)
    pw,ph=size(parent)
    obj.update(open_adapter=True,adapter_option=[False,False,False,True,
        ph-y-height/2,y-height/2,x-width/2,pw-x-width/2])
    return obj

def edges(h,w):
    # Leave the scroll view's live items intact. Each actual card owns its frame.
    scroll=n(h,'scroll_view_skill')
    scroll.update(bg_image=999,bg_color=tup(255,255,255,0))
    main=n(h,'main')
    t=n(main,'time_bg')
    place(t,'菜单底板',1650,140,376,62)
    for key,x in zip(('暂停/恢复按钮','setting_btn','exit_btn'),(1532,1650,1768)):
        place(t,key,x,140,112,44)
    place(t,'image_25',243,140,420,62)
    place(t,'player_attr_list',249,140,367,45)
    n(main,'mini_map')['visible']=False
    g=pin_right(h,'战斗三选一快捷入口',1673,141,458,104)
    place(g,'抽选底板',229,52,458,104)
    for i,k in enumerate(('招募武将','军略','装备补给')):
        o=place(g,k,85+i*144,52,138,83)
        place(o,k+'图标',25,56,24,24)
        place(o,k+'键位',83,56,82,28)
        place(o,k+'货币',43,26,19,19)
        place(o,k+'消耗',85,26,64,23)
    g=pin_right(h,'卡牌按钮区域',1673,54,458,70)
    place(g,'卡池底板',229,35,458,71)
    for i,k in enumerate(('卡牌刷新按钮','卡牌卡池按钮')):
        o=place(g,k,120+i*218,35,208,54)
        place(o,'入口图标',36,27,40,40)
    phase=n(n(h,'阶段UI'),'阶段_1')
    pin_right(phase,'布阵入口',1540,244,182,76)
    pin_right(phase,'阶段确认按钮',1770,244,252,76)
    info=place(w,'单位选择信息展示',226,112,416,188)
    info.update(open_adapter=True,adapter_option=[False,True,True,False,874.,18.,18.,1486.])

def compact(h,w,team):
    report=pin_right(w,'战斗阶段队伍信息',1766,535,272,320)
    bg=place(report,'bg',136,160,272,320)
    label(place(bg,'label_14',136,297,228,24),16,GOLD,'战斗队伍          自动')
    body=place(report,'队伍信息展示',136,148,256,272)
    grid=place(body,'grid_view',128,136,256,272)
    grid.update(grid_size=tup(248,50),grid_space=tup(0,3),grid_margin=[4.,4.,4.,4.])
    team['size']=tup(248,50)
    row=place(team,'英雄队伍信息',124,25,248,50)
    place(row,'bg',124,25,248,50)
    face=place(row,'icon01',30,25,36,36)
    label(place(face,'text01',74,18,70,28),16)
    troop=place(row,'icon02',144,25,28,28)
    n(troop,'text01')['visible']=False
    label(place(troop,'text02',49,14,38,26),16,GOLD)
    place(row,'自动开关',219,25,36,36)
    # Only show the current stars and remaining time, below the chapter seal.
    star=place(h,'波次星级奖励',960,916,146,28)
    plate=place(star,'星级计时底板',73,14,146,28)
    color(plate,'color',(230,232,228,190))
    for i in (1,2,3):
        key=str(i)+'星'
        n(star,key+'徽记底')['visible']=False
        n(star,key)['visible']=False
        o=place(star,key+'当前档',73 if i==1 else 42,14,62,22)
        o['font']=tup('MSYH',15)
        color(o,'font_color',(228,199,141,240))
    for key in ('波次用时进度','降档刻线1','降档刻线2'):
        n(star,key)['visible']=False
    pos=place(star,'降档指针',104,14,60,24)
    n(pos,'降档指针箭头')['visible']=False
    clock=place(pos,'距降档倒计时',30,12,60,22)
    clock['font']=tup('MSYH',15)
    color(clock,'font_color',(239,232,209,245))

def phase_ui(t,h):
    maker=e.Nodes(2101306601)
    phase=t['sub_trigger']['1252758182']['action']
    wave=at(phase[1],1,0,1,4,0,0,0)
    assert wave==ex(100002,6,tup('INTEGER','当前进程所在波次编号'))
    prep=args(at(phase[1],1,0,1,5,1,0,1))
    wait=prep[7]
    assert at(wait,1,0,0)['sub_type']==q.BOARD
    picked=at(wait,1,0,0,0)
    # Cancel a stale manual board even when it was still open at battle start.
    for i in (1,2):
        branch=args(at(phase[4],1,0,1,i,1))
        branch.insert(2,maker.vis(picked,q.GRID,False))
    btn=n(n(n(h,'阶段UI'),'阶段_1'),'布阵入口')
    pulse=maker.act('SET_UI_COMP_ANIM_SCALE',picked,b.ui(btn['uid']),
        *[b.f(v) for v in (1.07,1.07,1.,1.,.46)],op_arg=[lit(100313,3)],op_arg_enable=[True])
    # The first-recruit handler still opens the board if recruitment finishes later.
    grid=ex(100001,'GET_UI_COMP_VISIBLE',picked,b.ui(q.GRID))
    guarded=maker.branch([maker.cmp(STAGE_ID,'==',I(1)),maker.cmp(wave,'==',I(1)),
                           yes(maker,grid,False)],[at(wait,1,0)])
    args(at(wait,1))[0]=guarded
    prep[7]=maker.branch([maker.cmp(wave,'==',I(1))],[wait],
        [maker.vis(picked,q.GRID,False),pulse])
    tm=t['sub_trigger']['2114108012']['action']
    rows=args(at(tm[1],1,0,1,3,1,7,1))
    assert [x['element_id'] for x in rows[:2]]==[2114108012994001,2114108012994002]
    # No per-second position writes or updates to invisible star tracks.
    for br in rows[3:6]:
        for side in (1,2):
            pair=args(at(br,side))
            assert len(pair)==2 and pair[1]['action_type']=='SET_UI_COMP_VISIBLE'
            pair.pop()
    del rows[:2]

def fix_tips(t):
    # Three require icons already declare hide_tips on exit. Keep the static handler.
    req=args(at(t['action'][21],2))
    assert req[-1]['element_id']==1496309785807318
    req.pop()
    # Both equipment events need the same callback, but registering the same name
    # twice on the same slot is rejected by Y3.
    enter=elem(t,1496309785808019)
    assert at(enter,1,0)==23 and at(enter,2,0)=='show_equits_tips'
    alias='show_equits_tips_23'
    args(enter)[2]=text(alias)
    events=t['sub_trigger']['369320130']['event']
    assert len(events)==1 and at(events[0],0,0,0)=='show_equits_tips'
    events.append(e.Nodes(2101306602).node('event_type','TRIGGER_COMPONENT_EVENT',ex(100067,'STR_TO_UI_EVENT',text(alias))))

def attributes(t,table,w,h):
    data=table['table_data']['data']
    attrs=json.loads((M/'attr.json').read_bytes())['c']
    assert attrs==json.loads((PROJECT/'attr.json').read_bytes())['c']
    assert len(attrs)==12 and len(data)==51
    current=[v['items'][0] for v in attrs]
    old=[v for v in data[2:] if len(v[2])==22]
    assert Counter(v[1] for v in old)=={'战斗数值':12,'经济数值':19,'光环数值':8}
    assert not set(current).intersection(v[2] for v in old)
    builtins=[v for v in data[2:] if len(v[2])!=22]
    assert {v[2] for v in builtins}==set('attack_phy hp_max defense_phy hit_rate dodge_rate critical_chance critical_dmg extra_dmg dmg_reduction hp_rec'.split())
    # Preserve native row keys. Only the detail panel reads this table.
    groups=('战斗数值','阵位兵种','阵营技能')
    data[2:]=builtins+[[str(50+j),groups[1 if j<7 else 2],key]+[None]*(len(data[0])-3) for j,key in enumerate(current)]
    view=n(w,'单位详细属性面板')
    for key,caption in zip(('战斗数值','经济数值','光环数值'),groups):
        col=n(view,key)
        n(n(col,'title'),'label_12')['text']=tup(caption,False)
    target=t['sub_trigger']['119022116']
    for eid,group in zip((10,19,28),groups):
        args(elem(target,119022116000000+eid))[2]=text(group)
    g=e.Nodes(2101306603)
    unit=e.declare(target,'UNIT_ENTITY','详情目标单位')
    toggle,clear,fill=target['action']
    default=q.arr('UNIT_ENTITY','playerHeroList',TP)
    getters=[x for x in q.walk(fill) if x.get('sub_type')=='GET_UNIT_ATTR']
    assert len(getters)==9
    for get in getters:
        assert at(get,0)==default
        args(get)[0]=cp(unit)
    panel=at(toggle,2)
    def select(key):
        selected=ex(100006,'GET_UNIT_ENTITY_KV',TP,text(key))
        return g.branch([g.cond('HAS_KV_ANY',TP,text(key))],
            [g.branch([g.exists(selected)],[g.set(unit,selected)])])
    hud_visible=ex(100001,'GET_UI_COMP_VISIBLE',TP,b.ui(n(h,'英雄信息区')['uid']))
    target['action']=[g.branch([yes(g,ex(100001,'GET_UI_COMP_VISIBLE',TP,panel))],
        [g.vis(TP,panel,False)],[
            g.set(unit,default),
            g.branch([yes(g,hud_visible),g.cmp(STAGE_ID,'==',I(1))],
                     [select('主HUD_选中英雄'),select('主HUD_待命预览')]),
            g.branch([g.exists(unit)],[clear,fill,g.vis(TP,panel,True)])])]

def zhang(t):
    actions=t['trigger_dict']['58232837']['action']
    bonus=actions[2]
    assert at(bonus,0,0)['element_id']==893440004974059
    mod=at(bonus,0,0,0,0)
    assert mod['sub_type']=='GET_LAST_MODIFIER_INSTANCE' and at(mod,1,0)==134224490
    g=e.Nodes(2101306604)
    actions[2]=g.branch([g.exists(mod)],[bonus])

def pack(k,v):
    if k not in (TABLE,ZHANG):return encode(k,v)
    s=json.dumps(v,ensure_ascii=True,indent=4,separators=(', ',': '))
    return (s.replace('\n','\r\n') if b'\r\n' in (M/k).read_bytes() else s).encode()

def buildfix():
    guards={'header.project':r.sha((PROJECT/'header.project').read_bytes())}
    imports(guards)
    before={k:(M/k).read_bytes() for k in PATCH}
    for k in (set(FILES)-set(before))|{'attr.json','ui/互动栏.json','tables/关卡介绍信息表.json',q.HUD,q.CREATE}:
        guards['maps/map3/'+k]=r.sha((M/k).read_bytes())
    for f in [PROJECT/'attr.json',*[CHAPTER/k for k in ('header.map','todtemplate.json','engineeffectdata.json',GMP.replace('.gmp','trigger.gmp'))]]:
        guards[f.relative_to(PROJECT).as_posix()]=r.sha(f.read_bytes())
    old={k:json.loads(v) for k,v in before.items()}
    doc=cp(old)
    edges(doc[H],doc[W])
    compact(doc[H],doc[W],doc[TEAM]['data'])
    phase_ui(doc[b.U1],doc[H])
    fix_tips(doc[INIT])
    attributes(doc[LOBBY],doc[TABLE],doc[W],doc[H])
    zhang(doc[ZHANG])
    for k in before:
        assert pack(k,old[k])==before[k],k
        assert old[k]!=doc[k],k
        if k.startswith('ui/'):
            fingerprint=lambda obj:[(i.get('uid'),i.get('prefab_sub_key'),i['name'],i.get('event_list'))for i in children(obj.get('data',obj))]
            assert fingerprint(old[k])==fingerprint(doc[k])
        if k in (b.U1,LOBBY,INIT,ZHANG):
            count=lambda obj:Counter(i['element_id']for i in q.walk(obj) if 'element_id'in i)
            prev=count(old[k])
            assert all(qty<=max(1,prev[num])for num,qty in count(doc[k]).items())
    assert n(doc[W],'chat_box')==n(old[W],'chat_box')
    return before,{k:pack(k,v) for k,v in doc.items()},guards

def chapter_patch():
    route=json.loads((M/'tables/关卡介绍信息表.json').read_bytes())['table_data']['data'][2]
    assert route[0]=='1' and uuid.UUID(route[1]).int==int(GMP[:-4])==json.loads((CHAPTER/'header.map').read_bytes())['id']
    before={k:(CHAPTER/k).read_bytes() for k in [ENV,GMP]}
    assert json.loads(before[ENV])=={'init_time':16.75,'time_speed':8.0}
    env=before[ENV].replace(b'16.75',b'17.5').replace(b'8.0',b'0.0')
    assert json.loads(env)=={'init_time':17.5,'time_speed':0}
    pkg=subprocess.check_output(['node',str(ROOT/'tools/y3_inkjade_clock.cjs')],cwd=ROOT)
    return before,{ENV:env,GMP:pkg}

def combined():
    old,new,guards=buildfix()
    a,c=chapter_patch()
    return ({**{'maps/map3/'+k:v for k,v in base.items()},**{'maps/EntryMap/'+k:v for k,v in scene.items()}}
            for base,scene in [(old,a),(new,c)]),guards

def verify(after_play=False):
    plan=json.loads((WORK2/'release.json').read_bytes())
    for k,v in {**plan['after'],**plan['guards']}.items():
        if after_play and k=='maps/EntryMap/'+GMP:
            assert r.sha((WORK2/'stage'/k).read_bytes())==v
        else:assert r.sha((PROJECT/k).read_bytes())==v,k
    subprocess.run(['node',str(ROOT/'tools/y3_inkjade_clock.cjs'),'after-play' if after_play else 'verify'],check=True,cwd=ROOT)
    print('Verified',len(plan['after']),'targets and',len(plan['guards']),'dependencies')

def release(token=None):
    if token:r.check_idle()
    (before,after),guards=combined()
    manifest=r.receipt(before,after,guards)
    if token is None:
        for k,v in after.items():
            f=WORK2/'stage'/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
        (WORK2/'release.json').write_bytes(manifest)
        print(len(after),'files',r.sha(manifest));return
    assert token==r.sha(manifest) and manifest==(WORK2/'release.json').read_bytes()
    assert all((WORK2/'stage'/k).read_bytes()==v and (PROJECT/k).resolve()==PROJECT/k for k,v in after.items())
    backup=Path('C:/Users/littl/Documents/Y3Backups')/('ProjectMonster02-InkJade-followup-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip')
    with zipfile.ZipFile(backup,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for f in [PROJECT/'header.project',*sorted(p for p in M.rglob('*') if p.is_file()),CHAPTER/ENV,CHAPTER/GMP,CHAPTER/'header.map']:
            z.write(f,f.relative_to(PROJECT).as_posix())
        z.writestr('release.json',manifest)
    with zipfile.ZipFile(backup) as z:
        assert z.testzip() is None and all(z.read(k)==v for k,v in before.items())
        assert r.sha(z.read('header.project'))==guards['header.project']
    print('Backup',backup,flush=True)
    r.check_idle()
    with ExitStack() as stack:
        files={k:stack.enter_context(r.exclusive(PROJECT/k)) for k in sorted(after)}
        assert all(files[k].read()==v for k,v in before.items())
        assert all(r.sha((PROJECT/k).read_bytes())==v for k,v in guards.items())
        assert not list((PROJECT/'lock').glob('*.lock'))
        changed=[]
        try:
            for k in sorted(after):
                changed.append(k)
                r.replace_locked(files[k],after[k])
        except BaseException:
            for k in reversed(changed):r.replace_locked(files[k],before[k])
            raise
    verify()

if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='stage':release()
    elif sys.argv[1]=='apply':release(sys.argv[2])
    elif sys.argv[1]=='verify':verify()
    elif sys.argv[1]=='after-play':verify(True)
