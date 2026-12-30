"""Playtest corrections and manual PvE wave acknowledgement for map3."""
import json, re, sys, uuid, zipfile
from datetime import datetime
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
import y3_camp_second as c
from y3_camp_second import (b,e,ROOT,M,PROJECT,sha,require,idle,exclusive,replace_locked,
                            walk,named,one,sub,args,at,ex,lit,text,ref,tup,boolean,place,focus)
from y3_battle_feedback import integer,encode
WORK=ROOT/'tmp'/'feedback-retest-v1'
STAGE=WORK/'stage'
UI,ROW,U1,MAIN=c.UI,one(c.NEW),b.U1,c.MAIN
FAC=b.FN+b.FACTION+'.json'
WIN='global_trigger/function/new/实验羁绊军略/23_执行本波PVE胜利结算.json'
FAIL='global_trigger/function/new/功能执行/队伍全阵亡结果处理.json'
WAVE='global_trigger/function/new/功能执行/处理波次货币奖励.json'
CLOCK=b.TR+'UI/通关结算信息.json'
WB='ui/动态白板(勿删).json'
ANIMS='uianim.json'
OLD={UI,ROW,FAC,MAIN,WIN,FAIL,WAVE,CLOCK,WB,U1,ANIMS}
LIST='刷新收藏武将阵营名单'
NEW={b.FN+LIST+'.json'}
OLD.add(b.INDEX)
e.FIDS[LIST]=uid_list=uuid.uuid5(uuid.NAMESPACE_URL,'project01/ack/roster').hex
BASE=2101294300
ROLL='0241802c-5ba5-57e9-a00d-29e715fca2f4'
EVENT='本波结算_确认继续'
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'project01/ack/'+key))
def clone(t,name):
    z=deepcopy(t)
    z.update(children=[],uid=uid(name),name=name,event_list=[],swallow_touches=False)
    return z
def font(t,pt,rgba):
    t.update(font=tup('HKSongW9',pt),font_color=tup(*rgba,255),text_border_color=tup(0,0,0,0),
             text_border_width=0,text_shadow_color=tup(0,0,0,0),shadow=False)
    return t
INK=(13,54,45)
GOLD=(255,235,180)
def style(ui,row):
    v=focus(ui,'35d7e6f8')
    def image(name,res,x,y,w,h,pw=1920,ph=1080,color=None):
        z=clone(named(v,'缩略图1'),name)
        z['image']=res
        if color:z['color']=color
        return place(z,x,y,w,h,pw,ph)
    for i,(icon,title) in enumerate(zip([134270517,134232858,134259178],['宝箱','藏品图鉴','英魂遗物']),1):
        y=806-206*(i-1)
        for key,col in [('常页',INK),('亮页',GOLD)]:
            t=font(named(v,key+str(i)),34,col)
            t['text']=tup(title,False)
            place(t,316,y,188,62)
        pieces=[image(f'军藏玉边{i}',134226870,150,y,124,124,color=[185,148,80,255]),
                image(f'军藏墨底{i}',134226870,150,y,120,120,color=[11,32,29,255]),
                image(f'军藏主图{i}',icon,150,y,116,98 if i==1 else 116)]
        for k,(dx,dy) in enumerate([(-46,46),(46,46),(46,-46),(-46,-46)]):
            corner=clone(named(v,'遗物特写角'+str(k)),f'军藏包角{i}_{k}')
            pieces.append(place(corner,150+dx,y+dy,32,32))
        for dy in (-40,40):
            pieces.append(image(f'军藏栏线{i}_{dy}',134226870,316,y+dy,140,1,color=[180,144,79,195]))
            jewel=image(f'军藏菱纹{i}_{dy}',134226870,316,y+dy,7,7,color=[207,170,96,255])
            jewel['rotation']=45.0
            pieces.append(jewel)
        idx=v['children'].index(named(v,'切页'+str(i)))
        v['children'][idx:idx]=pieces
    # One continuous jade rail. No compressed nine-slice frames around individual characters.
    parent=focus(ui,'553c965d')
    tabs=parent['children']
    rail=place(clone(named(v,'页签底1'),'武将阵营横栏'),224,821,382,58,1800,878)
    tabs.insert(tabs.index(named(parent,'阵营底全部')),rail)
    for i,label in enumerate(c.TAB):
        x=80+i*72
        base=named(parent,'阵营底'+label)
        base.update(image=134226870,is_scale9_enable=False,cap_insets=tup(0,0,0,0),color=[201,173,111,147],visible=i>0)
        place(base,x-36,821,1,22,1800,878)
        place(font(named(parent,'阵营文字'+label),22,(225,226,202)),x,821,70,42,1800,878)
        highlight=named(parent,'阵营选中'+label)
        highlight.update(image=134226870,is_scale9_enable=False,cap_insets=tup(0,0,0,0),color=[238,203,133,255])
        place(highlight,x,821,66,38,1800,878)
        place(font(named(highlight,'阵营亮字'+label),23,INK),33,19,66,38,66,38)
        place(named(parent,'选择阵营'+label),x,821,72,48,1800,878)
    for i in range(1,4):
        col=named(ui,f'{i}星奖励')
        font(named(col,f'首通空档{i}'),16,(110,96,72))
        font(one(x for x in col['children'] if x['name'].startswith('title')),18,INK)
    t=font(named(row,'text'),17,(37,60,48))
    t.update(font_min_size=14,alignment=tup(2,8))
    place(t,119,16,166,30,204,32)

def faction(d,groups):
    n=e.Nodes(BASE+1)
    e.declare(d,'STRING','阵营名称')
    out=ex(100003,2,tup('STRING','阵营名称','local'))
    actor=ref('UNIT_NAME','武将类型')
    # UNIT_HAS_TAG uses the live unit path. Neither of these screens requires an entity.
    d['func_comment']='招募与收藏共用。按物编武将类型匹配阵营，未入册的单位显示未分类。'
    d['action']=[n.set(out,text('未分类'))]
    for name in b.FAC:
        tests=[n.cmp(actor,'==',lit(100116,k),'UNIT_CLASS_COMPARE') for k in groups[name]]
        require(tests,name)
        d['action'].append(n.branch([n.cond('OR',ex(100021,1,*tests))],[n.set(out,text(name))]))
    d['action'].append(n.act(400342,out))

def filters(d,index,template):
    s=sub(d,'子切页按钮-角色')
    regs=one(args(x) for x in walk(d['action']) if s['trigger_id'] in x.get('args_list',[]))
    first=s['action'][0]
    setup=args(at(first,2))
    require(len(setup)==7 and len(s['event'])==6,'Unexpected tabs')
    n=e.Nodes(BASE+2)
    events=s['event'][1:]
    s['event']=s['event'][:1]
    doc=e.function(template,LIST,BASE+2,[('PLAYER','执行玩家'),('BOOLEAN','完整刷新旧页签')],
                   '打开收藏时同步阵容。切换阵营时只重建名单，点击和升星均传原表行号。')
    for key in s['var_data'][2]:
        if key!='完整刷新旧页签':
            kind=one(k for k,v in s['var_data'][0].items() if key in v)
            doc['var_data'][0].setdefault(kind,{})[key]=s['var_data'][0][kind][key]
            doc['var_data'][1][key]=s['var_data'][1][key]
            doc['var_data'][2].append(key)
    doc['action']=[n.branch([b.check_bool(n,ref('BOOLEAN','完整刷新旧页签'))],args(at(first,1))[1:],setup[5:]),*s['action'][1:]]
    for item in walk(doc['action']):
        if item.get('sub_type')=='TRIGGER_PLAYER':
            item.update(ref('PLAYER','执行玩家'))
    s.update(action=[n.call(LIST,c.P,boolean(True))],var_data=[{},{},[]])
    ids=[]
    for i,(label,evt) in enumerate(zip(c.TAB,events)):
        tid=BASE+10+i
        require(str(tid) not in d['sub_trigger'],'Duplicate event')
        k=e.Nodes(tid)
        require(at(setup[i],0,0,2,0)==c.uid('选择阵营'+label),'Unexpected click target')
        new=deepcopy(s)
        new.update(trigger_id=tid,trigger_name='武将收藏_选择'+label,event=[evt],
                   action=[at(setup[i],1,0),k.call(LIST,c.P,boolean(False))])
        d['sub_trigger'][str(tid)]=new
        ids.append(tid)
    offset=regs.index(s['trigger_id'])+1
    regs[offset:offset]=ids
    require(LIST+'.json' not in index,'Already registered')
    index[LIST+'.json']=max(index.values())+1
    return doc

STAGE_ID=ex(100002,6,tup('INTEGER','当前游戏进程阶段'))
NUMBER=ex(100002,6,tup('INTEGER','当前进程所在波次编号'))
PAID=ex(100002,6,tup('INTEGER','波次奖励_已结算波'))
MIRROR=ex(100001,'VARIABLE',tup('BOOLEAN','镜像挑战模式'))
GROUP=b.GROUP
PICKED=ex(100025,'PICKED_PLAYER')
def modal(ui,wb):
    roll=focus(wb,ROLL)
    source=focus(ui,'35d7e6f8')
    shade=clone(named(source,'遮罩'),'波次结算遮罩')
    shade['swallow_touches']=True
    for mode in ('normal','suspend','press','disabled'):
        shade[mode+'_color']=tup(5,19,22,105)
    roll['children'].insert(0,shade)
    btn=place(clone(focus(ui,'9a9af869'),'本波确认继续'),960,387,246,67)
    btn.update(visible=True,swallow_touches=True,font=tup('HKSongW9',28))
    for mode in ('normal','suspend','press','disabled'):btn[mode+'_text']=tup('确认继续',False)
    btn['event_list']=deepcopy(named(source,'切页1')['event_list'])
    btn['event_list'][0]['name']=EVENT
    roll['children'].append(btn)
    # Keep the original opening and hold all tracks at their fully open pose.
    anim=one(a for a in wb['anim_data'].values() if a['anim_name']=='战斗_波次奖励卷轴揭晓')
    require(anim['max_frame']==60 and not anim['lp'],'Changed wave scroll')
    # Only ECA controls the root. A late animation key must never reopen a dismissed result.
    anim['dt']=[track for track in anim['dt'] if track['name']!=ROLL]
    for track in anim['dt']:
        for prop in track['dt']:
            frames=prop['dt']
            keep={k:v for k,v in frames.items() if int(k)<=26}
            last=keep[max(keep,key=int)]
            prop['dt']={**keep,'60':deepcopy(last)}
    # No animation is needed when a wave has no reward or the party was defeated.
    for part in roll['children']:
        if 'opacity' in part:part['opacity']=1.0
    return roll

def waves(docs):
    u,w,win,fail,clk=[docs[k] for k in (U1,WAVE,WIN,FAIL,CLOCK)]
    roll=modal(docs[UI],docs[WB])
    def key(name):return named(roll,name)['uid']
    def by_player(n,actions):return n.act('PICK_PLAYER_DO_ACTION',GROUP,ex(100022,1,*actions))
    def show(n,headline,note):
        return by_player(n,[*[n.vis(PICKED,key(k),False) for k in ('快档朱印','徽章奖励','木头奖励','金币奖励')],
                            n.label(PICKED,key('波次奖励档位'),headline),n.label(PICKED,key('实际战斗用时'),note),n.vis(PICKED,ROLL,True)])
    n=e.Nodes(BASE+3)
    view=args(at(w['action'][1],1,0,1,6,1,14,1))
    require(view[-1]['action_type']=='PLAY_UI_COMP_ANIM_NEW' and at(view[-2],2,0)==ROLL,'Wave UI changed')
    view[-2:-2]=[n.vis(PICKED,key(k),True) for k in ('徽章奖励','木头奖励','金币奖励')]
    # A win enters 4, a retry 5 and a terminal loss 6. Existing phase IDs 0..3 remain unchanged.
    # Reuse the original transition actions exactly once after confirmation.
    grant,progress,increment,next_wave,last_wave=win['action']
    require(at(next_wave,1,0,1,0)==1 and at(last_wave,1,0,1,0)==3,'Transition drift')
    require(at(grant,1,0,0,0,0)==6 and at(grant,2,0,0,0,0)==1,'Award routing')
    win['action']=[n.branch([n.cmp(STAGE_ID,'<',integer(4)),b.check_bool(n,MIRROR,False)],[
        n.set(STAGE_ID,integer(4)),grant,progress,
        n.branch([n.cmp(PAID,'!=',NUMBER)],[show(n,'本波胜利','确认后继续')])])]
    win['func_comment']='普通胜利和羁绊自动过波共用。先结算一次，阶段4等待确认，由 universe01 的本波结算按钮推进。'
    n=e.Nodes(BASE+4)
    counted,meter,check=fail['action']
    lose=at(check,1,0)
    retry=args(at(check,2)).pop()
    require(at(lose,0,0)==1990730222 and at(retry,1,0)==1,'Defeat routing')
    args(at(check,1))[:]=[n.set(STAGE_ID,integer(6)),show(n,'挑战失败','本关挑战次数已用完，确认后查看战报')]
    args(at(check,2)).extend([n.set(STAGE_ID,integer(5)),show(n,'本波失利','确认后返回备战，重新挑战本波')])
    # A mirror battle retains its immediate transition. The recovery work stays shared.
    for side,event in [(1,lose),(2,retry)]:
        branch=args(at(check,side))
        immediate=n.act('SEND_CUSTOM_EVENT',*args(event))
        branch[-2:]=[n.branch([b.check_bool(n,MIRROR)],[immediate],branch[-2:])]
    fail['action']=[n.branch([n.cmp(STAGE_ID,'<',integer(4))],[counted,meter,check])]
    n=e.Nodes(BASE+5)
    tick=args(at(clk['action'][3],2))
    require(len(tick)==1 and at(tick[0],0,0)['items'][1]=='游戏时长-秒','Match clock changed')
    tick[:]=[n.branch([n.cmp(STAGE_ID,'<',integer(4))],list(tick))]
    phase=sub(u,'阶段判定')
    for index in (0,1,3):
        args(at(phase['action'][index],1,0,1)).append(n.vis(GROUP,ROLL,False))
    # Block phase-button shortcuts during the pending result, including skip-wave paths.
    button=sub(u,'子触发器_218')
    button['condition'].append(n.cmp(STAGE_ID,'<',integer(4)))
    tid=BASE+6
    listener=deepcopy(button)
    n=e.Nodes(tid)
    listener.update(trigger_id=tid,trigger_name='本波结算_确认后推进或重试',
        event=[n.node('event_type','TRIGGER_COMPONENT_EVENT',lit(100067,EVENT))],
        condition=[n.cmp(STAGE_ID,'>=',integer(4)),n.cmp(STAGE_ID,'<=',integer(6)),b.check_bool(n,MIRROR,False)],
        action=[n.vis(GROUP,ROLL,False),
                n.branch([n.cmp(STAGE_ID,'==',integer(4))],[increment,next_wave,last_wave],
                         [n.branch([n.cmp(STAGE_ID,'==',integer(5))],[retry],[n.set(STAGE_ID,integer(3)),lose])])])
    require('最终波次数' in u['var_data'][0]['INTEGER'],'Missing parent final wave')
    require(str(tid) not in u['sub_trigger'],'Existing gate')
    u['sub_trigger'][str(tid)]=listener
    registered=one(args(x) for x in walk(u['action']) if button['trigger_id'] in x.get('args_list',[]))
    registered.insert(registered.index(button['trigger_id'])+1,tid)

def sync_scroll(docs):
    board,registry=docs[WB],docs[ANIMS]
    timeline_id=one(k for k,v in board['anim_data'].items() if v['anim_name']=='战斗_波次奖励卷轴揭晓')
    timeline=board['anim_data'][timeline_id]
    require(board['ui_anims'].count(timeline_id)==1 and timeline['group']==board['uid'],'Unregistered scroll')
    play=one(x for x in walk(docs[WAVE]) if x.get('action_type')=='PLAY_UI_COMP_ANIM_NEW' and x.get('enable'))
    require(at(play,1,0)==timeline_id and at(play['op_arg'][1],0)==timeline['max_frame']==60,'Unexpected playback')
    require(registry[timeline_id]['anim_name']==timeline['anim_name'],'Animation ID changed')
    require(all(t['name']!=ROLL and all(a['tp']!=5 for a in t['dt']) for t in timeline['dt']),'Auto hide track')
    require(all(a['dt']['60']['val']==1 for t in timeline['dt'] for a in t['dt'] if a['tp']==4),'Fade out')
    registry[timeline_id]=deepcopy(timeline)

def encode_target(k,v):
    return encode(WB if k==ANIMS else FAC if k in NEW else k,v)

def build_scroll():
    before={ANIMS:(M/ANIMS).read_bytes()}
    require(sha(before[ANIMS])=='25dba8c42c000fc6ae0e3b9a5ed8080e6817e061148462cd964ed03efee582cb','Animation registry changed')
    previous=json.loads((ROOT/'tmp/feedback-retest-v1/checksums.json').read_bytes())
    verify(previous)
    guards=dict(previous['guards'])
    guards.update({'maps/map3/'+k:v for k,v in previous['after'].items()})
    docs={k:json.loads((M/k).read_bytes()) for k in (WB,WAVE,ANIMS)}
    original=deepcopy(docs[ANIMS])
    require(encode_target(ANIMS,original)==before[ANIMS],'Registry format')
    sync_scroll(docs)
    require(sum(v!=docs[ANIMS][k] for k,v in original.items())==1,'Unexpected scope')
    return before,{ANIMS:encode_target(ANIMS,docs[ANIMS])},guards

def build():
    if OLD=={ANIMS}:return build_scroll()
    before={k:(M/k).read_bytes() for k in OLD}
    docs={k:json.loads(v) for k,v in before.items()}
    for k,v in before.items():require(encode_target(k,docs[k])==v,'Serialization drift '+k)
    require(all(not (M/k).exists() for k in NEW),'Already installed')
    guards={}
    def guard(p):
        raw=p.read_bytes()
        guards[p.relative_to(PROJECT).as_posix()]=sha(raw)
        return json.loads(raw)
    require(guard(PROJECT/'header.project')['project_id']==325892266069629093167112916401662219929,'Project')
    groups={k:[] for k in b.FAC}
    for row in guard(M/'tables/仆从列表.json')['table_data']['data'][2:]:
        tags=guard(M/'editor_table/editorunit'/f'{row[1]}.json')['tags']['items']
        groups[one(set(tags)&set(b.FAC))].append(int(row[1]))
    for k in [b.U4,b.PICK,c.DETAIL,b.FN+'刷新安全区武将选择.json','globaltriggervariable.json','tables/波次货币奖励表.json',
              WIN.replace('23_执行本波PVE胜利结算','24_尝试羁绊自动过波')]:guard(M/k)
    for icon in [134270517,134232858,134259178,134265726,134226870,134233071,134221605]:
        guard(PROJECT/'editor_table/editoricon'/f'{icon}.json')
    faction(docs[FAC],groups)
    style(docs[UI],docs[ROW])
    docs[one(NEW)]=filters(docs[MAIN],docs[b.INDEX],docs[FAC])
    waves(docs)
    sync_scroll(docs)
    after={k:encode_target(k,v) for k,v in docs.items()}
    require(set(after)==OLD|NEW and all(before[k]!=after[k] for k in OLD),'Scope')
    for path in (M/'global_trigger').rglob('*.json'):
        raw=path.read_bytes()
        require(not re.search(rb'"(?:element_id|trigger_id)"\s*:\s*21012943(?:0[1-6]|1[0-4])',raw) and uid_list.encode() not in raw,'ID collision')
    made=[x['element_id'] for d in docs.values() for x in walk(d) if BASE<x.get('element_id',0)//1000000<BASE+15]
    require(len(made)==len(set(made)),'Duplicate inserted IDs')
    return before,after,guards

def receipt(before,after,guards):
    return json.dumps({'before':{k:sha(v) for k,v in before.items()},'after':{k:sha(v) for k,v in after.items()},
                       'guards':guards},ensure_ascii=False,sort_keys=True,indent=2).encode()

def stage(builder=None,work=None):
    work=work or WORK
    b,a,g=(builder or build)()
    for k,v in a.items():
        p=work/'stage'/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(v)
    manifest=receipt(b,a,g)
    (work/'checksums.json').write_bytes(manifest)
    print(len(a),'files',sha(manifest))

def check_idle():
    idle()
    require(not list((PROJECT/'lock').glob('*.lock')),'Y3 lock detected')

def verify(doc):
    for k,h in doc['after'].items():require(sha((M/k).read_bytes())==h,k)
    for k,h in doc['guards'].items():require(sha((PROJECT/k).read_bytes())==h,k)
    print('Verified',len(doc['after']),'map files and',len(doc['guards']),'protected resources')

def apply(token,*,builder=None,work=None,prefix=None):
    work=work or WORK
    check_idle()
    b,a,g=(builder or build)()
    old,new=set(b),set(a)-set(b)
    require(old<=set(a) and all(not (M/k).exists() for k in new),'Invalid write set')
    manifest=receipt(b,a,g)
    require(token==sha(manifest) and manifest==(work/'checksums.json').read_bytes(),'Source/receipt changed')
    require(all((work/'stage'/k).read_bytes()==v for k,v in a.items()),'Stage changed')
    require(all((M/k).resolve()==M/k for k in a),'Unexpected path')
    prefix=prefix or ('ProjectMonster02-scroll-hold-' if OLD=={ANIMS} else 'ProjectMonster02-feedback-retest-')
    archive=Path('C:/Users/littl/Documents/Y3Backups')/(prefix+datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip')
    archive.parent.mkdir(parents=True,exist_ok=True)
    paths=[PROJECT/'header.project',*sorted(p for p in M.rglob('*') if p.is_file())]
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for p in paths:z.write(p,p.relative_to(PROJECT).as_posix())
        z.writestr('feedback-checksums.json',manifest)
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and len(z.namelist())==len(paths)+1,'Archive validation')
        require(all(z.read('maps/map3/'+k)==v for k,v in b.items()),'Backup drift')
        require(sha(z.read('header.project'))==g['header.project'],'Header drift')
    print('Backup',archive,flush=True)
    check_idle()
    with ExitStack() as locks:
        out={k:locks.enter_context(exclusive(M/k)) for k in sorted(old)}
        require(all(out[k].read()==b[k] for k in old),'Concurrent modification')
        require(all(sha((PROJECT/k).read_bytes())==h for k,h in g.items()),'Guard drift')
        created,changed=[],[]
        try:
            for k in sorted(new):
                with (M/k).open('xb') as stream:
                    created.append(k)
                    stream.write(a[k])
                require((M/k).read_bytes()==a[k],k)
            for k in sorted(old):
                changed.append(k)
                replace_locked(out[k],a[k])
        except BaseException:
            for k in reversed(changed):replace_locked(out[k],b[k])
            for k in created:
                if (M/k).read_bytes()==a[k]:(M/k).unlink()
            raise
    verify(json.loads(manifest))

if __name__=='__main__':
    if '--scroll-only' in sys.argv:
        OLD,NEW={ANIMS},set()
        WORK=ROOT/'tmp/feedback-scroll-hold'
        STAGE=WORK/'stage'
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='apply':apply(sys.argv[2])
    elif sys.argv[1]=='verify':verify(json.loads((WORK/'checksums.json').read_bytes()))

