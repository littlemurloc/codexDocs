"""Camp feedback: vault navigation, roster filtering, and first-clear previews."""
import json, re, sys, uuid, zipfile
from datetime import datetime
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
import y3_battle_feedback as b
from y3_battle_feedback import (e, ROOT, M, PROJECT, sha, require, idle, exclusive, replace_locked,
                                walk, named, one, sub, args, at, ex, lit, text, foreign, ref, tup, boolean)
from y3_safezone_skin_switch import place

WORK = ROOT/'tmp'/'feedback-camp-v1'
STAGE = WORK/'stage'
UI = 'ui/安全区主界面.json'
MAIN = b.TR+'UI/安全区主界面.json'
INIT = b.TR+'UI/初始化主要事件处理.json'
DETAIL = 'global_trigger/function/业务逻辑/UI刷新&表现处理/动态刷新界面-伙伴详细信息面板.json'
SKILLS = b.FN+'刷新安全区英雄技能全览.json'
TREE = 'editor/uiprefabtreegroupinfo.json'
PRE = 'ui/prefab/关卡奖励.json'
ROW = '首通奖励条目'
NEW = {'ui/prefab/'+ROW+'.json'}
OLD = {UI,MAIN,INIT,DETAIL,SKILLS,TREE}
TAB = ['全部',*b.FAC]
KEY = '安全区内页_武将阵营'
BASE = 2101294200
P = ex(100025,'TRIGGER_PLAYER')
def uid(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,'project01/camp-feedback/v1/'+name))
def focus(d,key):return one(x for x in walk(d) if str(x.get('uid','')).startswith(key))
def copy_ui(src,name):
    t=deepcopy(src)
    require(not t['children'],name)
    t.update(name=name,uid=uid(name))
    return t

def vault(v):
    parts={t['name']:t for t in walk(v) if 'pos_data' in t}
    def move(key,x,y,w,h,font=None):
        t=place(parts[key],x,y,w,h)
        if font: t['font']['items'][1]=font
        return t
    base=deepcopy(parts['池底1'])
    for k in range(1,4):
        y=806-206*(k-1)
        back=place(copy_ui(base,f'军藏导航底{k}'),253,y,396,184)
        v['children'].insert(v['children'].index(parts[f'常页{k}']),back)
        for name in ['常页','切页','页签底','亮页']:
            move(name+str(k),253,y,396,184,38 if name in ['常页','亮页'] else None)
        parts[f'页隔{k}']['visible']=False
        x=547+244*(k-1)
        for label in ['池底','选池','已选池底']: move(label+str(k),x,992,230,90)
        move(f'缩略图{k}',x-72,992,70,61)
        move(f'池红点{k}',x+102,1024,20,20)
        for label in ['宝箱名称','已选池名']:move(label+str(k),x+34,1008,148,36,24)
        for label in ['池状态','已选状态']:move(label+str(k),x+34,973,152,28,16)
        parts[f'金指针{k}']['visible']=False
        x=599+257*(k-1)
        for label in ['槽底','亮槽底','槽']:move(label+str(k),x,780,242,108)
        for label in ['槽名','亮槽名']:move(label+str(k),x+37,780,152,58,19)
        move(f'槽图{k}',x-76,780,68,68)
        move(f'槽号底{k}',x-101,813,30,30)
        move(f'槽号{k}',x-101,813,30,30,19)
    move('图鉴红点',430,676,25,25)
    move('携带标题',589,884,212,58,34)
    move('槽说明',966,882,528,54,23)
    move('遗物金线',855,690.5,750,1)
    move('遗物标题',649,652,338,58,26)
    move('遗物说明',1033,651,392,48,22)
    for rank in ('R','SR','SSR','UR'):
        name='品阶'+rank
        move(name,509,parts[name]['pos_data']['items'][1],60,62,22)
    # Slot numbers are not sorted by rank. Keep the original column and row for every layer.
    centers={str(i):parts[f'遗选{i}']['pos_data']['items'][:2] for i in range(1,41)}
    for key,t in parts.items():
        match=re.fullmatch(r'(?:遗图|遗暗|遗选框|遗选|编号底|编号)(\d+)(?:金边|边|角[0-3])?',key)
        if not match or match[1] not in centers:continue
        cx,cy=centers[match[1]]
        x,y=t['pos_data']['items'][:2]
        w,h=t['size']['items']
        move(key,580+round((cx-211.5)/106)*70+round((x-cx)*.66,2),cy+round((y-cy)*.66,2),
             round(w*.66),round(h*.66),15 if t['type']==3 else None)
    move('寻访',651,121.5,342,81)
    move('寻访券',538,122,48,48)
    move('寻访字',689,121.5,237,81,24)
    move('遗概率',950,121,202,76)
    move('遗记录',1153,121,154,76)

def camp_tabs(ui,d):
    parent=focus(ui,'553c965d')
    v=focus(ui,'35d7e6f8')
    place(focus(parent,'de1f3e01'),224,447,382,684,1800,878)
    s=sub(d,'子切页按钮-角色')
    n=e.Nodes(BASE+1)
    require(s['trigger_id']==1029603849 and sum(args(x).count(s['trigger_id']) for x in walk(d['action']) if 'args_list' in x)==1,'Missing event registration')
    old,clear,box,loop,finish=s['action']
    body=args(at(loop,1))
    require(len(body)==25 and at(body[2],2)['sub_type']=='GET_UNIT_NAME_TABLE_VAR_ND','Roster loop drift')
    faction=foreign(e.FIDS[b.FACTION],100003,at(body[2],2))
    selected=e.kv(P,KEY,'STRING')
    setup,highlight=[],[]
    for i,label in enumerate(TAB):
        value=text(label if i else '')
        def add(src,key,w,h,dy=0):
            obj=place(copy_ui(named(v,src),key+label),
                      76+i*74,822+dy,w,h,1800,878)
            parent['children'].append(obj)
            return obj
        back=add('池底1','阵营底',72,48)
        back['cap_insets']=tup(16,14,16,14)
        add('常页1','阵营文字',72,48).update(text=tup(label,False),font=tup('HKSongW9',21))
        badge=add('页签底1','阵营选中',72,48)
        badge.update(cap_insets=tup(18,14,18,14),visible=i==0)
        # The selected caption is embedded in the highlight, with no second click surface.
        caption=copy_ui(named(v,'亮页1'),'阵营亮字'+label)
        caption.update(text=tup(label,False),font=tup('HKSongW9',21))
        badge['children'].append(place(caption,36,24,72,48,72,48))
        button=add('切页1','选择阵营',72,48)
        evt='武将收藏_阵营_'+label
        button['event_list'][0]['name']=evt
        s['event'].append(n.node('event_type','TRIGGER_COMPONENT_EVENT',lit(100067,evt)))
        setup.append(n.branch([n.cmp(ex(100070,'GET_UI_COMP_FROM_EVENT'),'==',lit(100070,button['uid']),'ANY_COMPARE')],
                              [n.put(P,KEY,value)]))
        highlight.append(n.branch([n.cmp(selected,'==',value,'STRING_COMPARE')],
                                  [n.vis(P,badge['uid'],True)],[n.vis(P,badge['uid'],False)]))
    # A row click reparents the shared frame to that row. Park it before destroying old rows.
    frame=at(box,1,1,2)
    park=n.act('SET_UI_COMP_PARENT',P,frame,lit(100070,parent['uid']),
               op_arg=[boolean(True)]*3,op_arg_enable=[True]*3)
    setup.extend([n.vis(P,frame,False),park])
    # Two legacy pages share the subpage event. Evaluate the mode once, outside the roster loop.
    whole=e.declare(s,'BOOLEAN','完整刷新旧页签')
    previous=[t['uid'] for t in walk(ui) if any(v.get('name')==at(s['event'][0],0,0) for v in t.get('event_list',[]))]
    require(len(previous)==2,'Shared legacy tabs changed')
    main_tab=n.cond('OR',ex(100021,1,*(n.cmp(ex(100070,'GET_UI_COMP_FROM_EVENT'),'==',lit(100070,k),'ANY_COMPARE') for k in previous)))
    equipment=body.pop(20)
    matches=n.cond('OR',ex(100021,1,n.cmp(selected,'==',text(''),'STRING_COMPARE'),
                           n.cmp(faction,'==',selected,'STRING_COMPARE')))
    args(at(loop,1))[:]=[n.branch([b.check_bool(n,whole)],[equipment]),n.branch([matches],list(body))]
    s['action']=[n.branch([main_tab],[n.set(whole,boolean(True)),old,
                 n.branch([n.cond('HAS_KV_ANY',P,text(KEY))],[],[n.put(P,KEY,text(''))])],setup),
                 b.section(n,'阵营标签高亮',highlight),clear,n.branch([b.check_bool(n,whole)],[box]),loop,finish]

def detail(ui,d,skills):
    n=e.Nodes(BASE+2)
    rows=args(at(d['action'][2],1))
    require(at(rows[1],1,0)==focus(ui,'39309f3a')['uid'] and at(rows[2],1,0)==focus(ui,'b48fe699')['uid'],'Detail drift')
    args(rows[1])[2]=foreign(e.FIDS[b.FACTION],100003,ref('UNIT_NAME','伙伴单位类型'))
    rows[2]=n.vis(at(rows[1],0),at(rows[2],1),False)
    for k in range(1,7):
        target=named(named(ui,f'{k}星技能入口'),'解锁状态')['uid']
        role='主动' if k%2 else '被动'
        labels={f'{k}星':role+'技能',f'{k}星已解锁':role+' · 已解锁',f'{k}星未解锁':f'{role} · 升至{k}星解锁'}
        for x in walk(skills):
            if x.get('action_type')=='SET_UI_COMP_TEXT' and at(x,1,0)==target:
                args(x)[2]=text(labels.pop(at(x,2,0)))
        require(not labels,'Missing skill status')


def reward_prefab(original,tree):
    doc=deepcopy(original)
    old=doc['key']
    doc.update(name=ROW,key=uid(ROW))
    group=one(z['group'] for z in walk(tree) if 'group' in z and any(j.get('items')==[old,original['name']] for j in z['group']))
    group.insert(group.index(tup(old,original['name']))+1,tup(doc['key'],ROW))
    root=doc['data']
    root.update(name=ROW,prefab_key=doc['key'])
    place(root,960,540,204,32)
    panel=one(root['children'])
    place(panel,102,16,204,32,204,32)
    panel['children']=[c for c in panel['children'] if c['name'] in ('image','frame','text')]
    for z in [panel,*panel['children']]:
        z['prefab_sub_key']=uid('reward/'+z['name'])
    place(named(panel,'image'),19,16,28,28,204,32)
    place(named(panel,'frame'),19,16,32,32,204,32)
    t=place(named(panel,'text'),121,16,164,30,204,32)
    t.update(text=tup('',False),font=tup('MSYH',16),font_min_size=14,alignment=tup(1,8))
    return doc

def reward(ui,d,doc):
    n=e.Nodes(BASE+3)
    s=sub(d,'challengeIndex_2')
    clearing=args(at(s['action'][2],1))
    valid=args(at(s['action'][3],1,1,1,0,1,0,3,0,3,0,1))
    require(len(valid)==10 and valid[9]['action_type']=='SET_UI_COMP_ANIM_SCALE','Reward loop drift')
    require(at(valid[3],1,2)['op_arg_enable'][0] and at(valid[3],1,2)['op_arg'][0]['sub_type']=='INT_TO_STR','Missing reward index')
    for i,center in enumerate([130,350,570],1):
        col=place(named(ui,f'{i}星奖励'),center,83,216,134,700,660)
        grid=place(named(col,'通关奖励列表'),108,51,212,102,216,134)
        grid.update(grid_size=tup(204,32),grid_space=tup(0,2),grid_margin=[4,0,4,0],
                    grid_count=tup(0,1),scroll_bar_enable=True)
        title=place(one(c for c in col['children'] if c['name'].startswith('title')),108+i*9,119,84,28,216,134)
        title['text']=tup('一二三'[i-1]+'星首通',False)
        stars=[c for c in col['children'] if c['name'].startswith('image_28')]
        require(len(stars)==i,'Missing star')
        for j,star in enumerate(stars):place(star,108-43-9*i+j*18,119,16,16,216,134)
        empty=place(copy_ui(title,f'首通空档{i}'),108,52,198,38,216,134)
        empty.update(text=tup('暂无额外奖励',False),font=tup('MSYH',16),font_color=tup(93,86,65,255))
        col['children'].insert(col['children'].index(grid),empty)
        clearing.append(n.vis(P,empty['uid'],True))
        acts=args(at(valid[i-1],1))
        create=at(one(acts),1)
        require(create['sub_type']=='CREATE_UI_PREFAB_INSTANCE' and at(create,2,0)==grid['uid'],'Wrong tier')
        args(create)[1]=lit(1001556,doc['key'])
        acts.append(n.vis(P,empty['uid'],False))
    for name,x in [('首通奖励分金296',240),('首通奖励分金438',460)]:
        place(named(ui,name),x,83,1,119,700,660)
    # Keep both hover bindings and the original data lookup. The row is already its native size.
    require(valid[6]['action_type']=='SET_UI_COMP_VISIBLE','Reward text')
    del valid[9]
    del valid[6]

def encode(k,d):
    if k==TREE:
        return json.dumps(d,ensure_ascii=True,indent=1,separators=(', ',': ')).replace('\n','\r\n').encode()
    if k in NEW:
        return json.dumps(d,ensure_ascii=True,indent=4,separators=(', ',': ')).replace('\n','\r\n').encode()
    return b.encode(k,d)

def build():
    before={k:(M/k).read_bytes() for k in OLD}
    docs={k:json.loads(v) for k,v in before.items()}
    for k,v in before.items():require(encode(k,docs[k])==v,'Unexpected input serialization '+k)
    require(all(not (M/k).exists() for k in NEW),'Already installed')
    guards={}
    def guard(path):
        raw=path.read_bytes()
        guards[path.relative_to(PROJECT).as_posix()]=sha(raw)
        return json.loads(raw)
    require(guard(PROJECT/'header.project')['project_id']==325892266069629093167112916401662219929,'Project')
    first=json.loads((b.WORK/'checksums.json').read_bytes())
    for k,h in first['after'].items():
        require(sha((M/k).read_bytes())==h,'First batch drift '+k)
        guards['maps/map3/'+k]=h
    for k in first['guards']:
        require(sha((PROJECT/k).read_bytes())==first['guards'][k],k)
        guards[k]=first['guards'][k]
    guard(M/b.FN/'军藏_刷新界面.json')
    t=guard(M/'tables/关卡介绍星级奖励表.json')['table_data']['data']
    for r in t[2:]:
        for i in range(1,4):
            require(sum(bool(v) for h,v in zip(t[0],r) if h.startswith(str(i)+'星奖励'))<=3,'Preview exceeds three rows')
    vault(focus(docs[UI],'35d7e6f8'))
    camp_tabs(docs[UI],docs[MAIN])
    detail(docs[UI],docs[DETAIL],docs[SKILLS])
    prefab=reward_prefab(guard(M/PRE),docs[TREE])
    docs[one(NEW)]=prefab
    reward(docs[UI],docs[INIT],prefab)
    after={k:encode(k,v) for k,v in docs.items()}
    require(set(after)==OLD|NEW and all(before[k]!=after[k] for k in OLD),'Scope')
    for path in (M/'global_trigger').rglob('*.json'):
        require(not re.search(rb'"element_id"\s*:\s*210129420[1-3]\d{6}',path.read_bytes()),'Element collision')
    made=[x['element_id'] for k,d in docs.items() for x in walk(d) if x.get('element_id',0)//1000000 in range(BASE+1,BASE+4)]
    require(len(made)==len(set(made)),'Duplicate inserted IDs')
    return before,after,guards

def receipt(before,after,guards):
    return json.dumps({'before':{k:sha(v) for k,v in before.items()},'after':{k:sha(v) for k,v in after.items()},
                       'guards':guards},ensure_ascii=False,sort_keys=True,indent=2).encode()

def stage():
    b,a,g=build()
    for k,v in a.items():
        p=STAGE/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(v)
    manifest=receipt(b,a,g)
    (WORK/'checksums.json').write_bytes(manifest)
    print(len(a),'files',sha(manifest))

def check_idle():
    idle()
    require(not list((PROJECT/'lock').glob('*.lock')),'Y3 lock detected')

def verify(doc):
    for k,h in doc['after'].items():require(sha((M/k).read_bytes())==h,k)
    for k,h in doc['guards'].items():require(sha((PROJECT/k).read_bytes())==h,k)
    print('Verified',len(doc['after']),'map files and',len(doc['guards']),'protected resources')

def apply(token):
    check_idle()
    b,a,g=build()
    manifest=receipt(b,a,g)
    require(token==sha(manifest) and manifest==(WORK/'checksums.json').read_bytes(),'Source/receipt changed')
    require(all((STAGE/k).read_bytes()==v for k,v in a.items()),'Stage changed')
    require(all((M/k).resolve()==M/k for k in a),'Unexpected path')
    archive=Path('C:/Users/littl/Documents/Y3Backups')/('ProjectMonster02-camp-second-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip')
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
        out={k:locks.enter_context(exclusive(M/k)) for k in sorted(OLD)}
        require(all(out[k].read()==b[k] for k in OLD),'Concurrent modification')
        require(all(sha((PROJECT/k).read_bytes())==h for k,h in g.items()),'Guard drift')
        created,changed=[],[]
        try:
            for k in sorted(NEW):
                with (M/k).open('xb') as stream:
                    created.append(k)
                    stream.write(a[k])
                require((M/k).read_bytes()==a[k],k)
            for k in sorted(OLD):
                changed.append(k)
                replace_locked(out[k],a[k])
        except BaseException:
            for k in reversed(changed):replace_locked(out[k],b[k])
            for k in created:
                if (M/k).read_bytes()==a[k]:(M/k).unlink()
            raise
    verify(json.loads(manifest))

if __name__=='__main__':
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='apply':apply(sys.argv[2])
    elif sys.argv[1]=='verify':verify(json.loads((WORK/'checksums.json').read_bytes()))

