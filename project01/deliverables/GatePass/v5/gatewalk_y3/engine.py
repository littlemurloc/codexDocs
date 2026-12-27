"""GateWalkLab/test only. Stage managed pines, ground flags and an optional demo script."""
import json,math,time,shutil,urllib.request,os,re
from pathlib import Path
P=Path(__file__).resolve().parent
LAB=Path('D:/codex/project01/tmp/Y3BridgeLab/GateWalkLab').resolve()
META=json.loads((P/'manifest.json').read_bytes())
SOURCE=json.loads((P/'geometry.json').read_bytes())
LEDGER=LAB.parent/'panel-owned.json'
MAIN=LAB/'maps/test/script/main.lua'
ORIGINAL=(P/'original.lua').read_bytes()
REFERENCE={r['name']:r for r in json.loads((P/'baseline.json').read_bytes())['layout']}
CELLS=[(x,z) for x in range(532,588) for z in range(102,154)]
MAP=LAB/'maps/test/178132852464127475037300493137527357893.gmp'
def call(tool,**args):
    data=json.dumps(dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name=tool,arguments=args))).encode()
    req=urllib.request.Request('http://127.0.0.1:8765/mcp',data,{'Content-Type':'application/json','Accept':'application/json, text/event-stream'})
    http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with http.open(req,timeout=25) as stream:
        raw=stream.read().decode()
    payload=next((s[6:] for s in raw.splitlines() if s.startswith('data: ')),raw)
    return json.loads(json.loads(payload)['result']['content'][0]['text'])
def plan(scene,ids):
    rows=[]
    for o in scene['layout']:
        x,y,h=o['xyz']
        rows.append(dict(name=o['name'],model_id=ids[o['asset']],pos_m=[104+x,.205+h,-144-y],scale=[o['scale']]*3,yaw_deg=o['yaw']))
    return rows
def require(ok,msg):
    if not ok:raise RuntimeError(str(msg))
def guard():
    m=call('get_map_info')
    require(Path(m['project_path']).resolve()==LAB and Path(m['map_path']).resolve()==MAP.parent and
            (m['map_name'],m['terrain_mode'],m['width'],m['height'])==('test',1,177,209) and MAP.is_file(),'Wrong map or editor not ready')
def api(n,**kw):
    guard()
    try:r=call(n,**kw)
    except json.JSONDecodeError as e:
        if n=='save_editor' and e.doc.startswith('已尝试保存编辑器'):return
        raise
    if isinstance(r,dict):require(not r.get('errors') and not r.get('error') and not r.get('skipped'),r)
    return r
def query():
    rows=api('get_scene_decorations')['decorations']
    allrows={r['id']:r for r in rows}
    require(len(rows)==len(allrows),'Duplicate ids')
    managed={}
    for m in META['placements']:
        matches=[r for r in rows if r['name']==m['name']]
        require(len(matches)==1 and matches[0]['id']==m['id'] and int(matches[0]['model_id'])==int(m['model_id']),m['name'])
        row=matches[0]
        require(abs(row['pitch_deg'])+abs(row['roll_deg'])<.001 and max(row['scale'])-min(row['scale'])<.001,'Unexpected tilt or nonuniform scale')
        managed[row['name']]=row
    for name,uid in owned().items():
        matches=[o for o in rows if o['name']==name]
        require(len(matches)==1 and matches[0]['id']==uid and int(matches[0]['model_id'])==META['models']['G3_Pine'],'Managed tree changed externally '+name)
        managed[name]=matches[0]
    require(not any(o['name'].startswith('GW_Tree_') and o['name'] not in managed for o in rows),'Unregistered GW_Tree objects')
    masks={}
    for i in range(0,len(CELLS),220):
        batch=call('terrain_get_grid_flags',cells=[dict(x=x,z=z) for x,z in CELLS[i:i+220]])
        require(not batch['errors'],batch['errors'])
        for c in batch['cells']:masks[c['x'],c['z']]=c['obstacle_mask']
    require(set(masks)==set(CELLS),'Missing grid cells')
    return allrows,managed,masks
def angle(a,b):return abs((a-b+180)%360-180)
def same(a,b):
    return math.dist(a['pos_m'],b['pos_m'])<.002 and math.dist(a['scale'],b['scale'])<.002 and angle(a['yaw_deg'],b['yaw_deg'])<.002
def convert(managed):
    return [dict(name=n,asset=REFERENCE[n]['asset'] if n in REFERENCE else 'G3_Pine',xyz=[o['pos_m'][0]-104,-144-o['pos_m'][2],o['pos_m'][1]-.205],
                 scale=o['scale'][0],yaw=o['yaw_deg']) for n,o in managed.items()]
def validate(rows):
    require(len(rows)==len({r['name'] for r in rows}) and set(REFERENCE)<={r['name'] for r in rows} and len(rows)<=65,'Instance list changed')
    trees=[]
    for r in rows:
        ref=REFERENCE.get(r['name'])
        if ref is None:
            require(bool(re.fullmatch(r'GW_Tree_[0-9a-f]{10}',r['name'])),'Not a panel tree')
            ref={'asset':'G3_Pine'}
        x,y,h=r['xyz']
        require(all(math.isfinite(v) for v in [x,y,h,r['scale'],r['yaw']]),'Non-finite transform')
        require(r['asset']==ref['asset'],r['name'])
        if r['asset']!='G3_Pine':
            require(math.dist(ref['xyz'],r['xyz'])<.002 and abs(r['scale']-ref['scale'])<.002 and angle(r['yaw'],ref['yaw'])<.002,'Fixed structure moved: '+r['name'])
            continue
        require(.55<=r['scale']<=1.6 and 2.8<=abs(x)<=13 and -12<=y<=12 and (y<=-9 or -1.25<=y<=.8 or y>=5.25),'Outside editable tree zones: '+r['name'])
        surface=1.3*min(1,max(0,(abs(x)-8)/4))*min(1,max(0,(y-2)/6))
        require(abs(surface-h)<.01,'Tree base does not match bank height: '+r['name'])
        require(all(math.dist((x,y),pt)>=1.1 for pt in trees),'Overlapping tree trunks')
        trees.append((x,y))
def footprint(rows,legacy=False):
    blocked=set()
    trees=[r for r in rows if r['asset']=='G3_Pine']
    for i,j in CELLS:
        x,y=(i+.5-560)/2,(128-j-.5)/2
        static=any(l<=x<r and b<=y<t for l,b,r,t in SOURCE['block_rects'])
        if static or any(math.dist((x,y),o['xyz'][:2])<max(.45*o['scale'],0 if legacy else .36) for o in trees):
            blocked.add((i,j))
    return blocked
def verify_trunks(rows,blocked):
    for r in rows:
        if r['asset']!='G3_Pine':continue
        x,y,_=r['xyz']
        require((math.floor(560+2*x),math.floor(128-2*y)) in blocked,'No collision at '+r['name'])
    require(not any(557<=i<563 and 108<=j<150 for i,j in blocked),'Blocked gateway')
def flags(mode,cells):
    if cells:api('terrain_set_grid_flags',cells=[dict(x=x,z=z) for x,z in cells],flags=['ground'],mode=mode,size=1)
def move(live,target,changed):
    if changed:
        items=[]
        for n in changed:
            v=target[n]
            items.append(dict(id=live[n]['id'],pos_m=v['pos_m'],absolute_height=v['pos_m'][1],stick_to_ground=False,
                              scale=v['scale'],yaw_deg=v['yaw_deg']))
        api('update_decorations',items=items)
def save():
    prev=MAP.stat().st_mtime_ns
    api('save_editor')
    for _ in range(60):
        if MAP.stat().st_mtime_ns!=prev and MAP.stat().st_size>0:return
        time.sleep(.25)
    raise RuntimeError('No save timestamp confirmation')

def owned():
    return json.loads(LEDGER.read_bytes())['trees'] if LEDGER.exists() else {}
def commit(path,data):
    tmp=path.with_name(path.name+'.gw-'+str(time.time_ns()))
    tmp.write_bytes(data)
    tmp.replace(path)
def digest(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()
def ledger(ids,script):
    commit(LEDGER,json.dumps(dict(trees=ids,lua=digest(script)),indent=2).encode())
def script_for(markers,blocks):
    if markers is None:return ORIGINAL
    x,y=markers['spawn']
    cx,cy,w,h=markers['area']
    mobs=markers['enemies']
    require(1<=len(mobs)<=8,'需要 1 至 8 个刷怪点')
    require(-12<=y<=-9 and abs(x)<=5,'出生点须在桥前空地')
    require(w>=.6 and h>=.6 and abs(cx)+w<=7.5 and 5<=cy-h and cy+h<=12,'触发区须位于城门后方平地')
    points=[(x,y),(cx,cy)]+list(mobs)
    for i,(a,b) in enumerate(points):
        require(math.isfinite(a) and math.isfinite(b) and (math.floor(560+2*a),math.floor(128-2*b)) not in blocks,'标记位于阻挡格')
        if i>=2:
            require(abs(a)<=7.5 and 5<=b<=12 and all(math.dist((a,b),pt)>=1 for pt in points[:i]),'刷怪点须在门后平地并相隔至少 1 米')
    logic=json.loads((MAP.parent/'logicres.json').read_bytes())
    point=logic.get('1024',{}).get('10041',{})
    area=logic.get('2048',{}).get('10042',{})
    native_start=(x,y)==(0,-11) and point.get('pos',{}).get('items')==[[104,0],[0,0],[-133,0]]
    native_area=(cx,cy,w,h)==(0,9,3,2) and area.get('pos',{}).get('items')==[[101,0],[0,0],[-155,0]] and area['width']['items']==[6,0] and area['height']['items']==[4,0]
    def nums(*xs):return ','.join('%.4f'%v for v in xs)
    def pair(a,b):return nums(104+a,-144-b)
    replacements=dict(START='api.get_point_by_res_id(10041)' if native_start else 'at('+pair(x,y)+')',
                      GOAL=pair(cx,cy),AREA='api.get_rec_area_by_res_id(10042)' if native_area else 'nil',
                      BOUNDS=pair(cx-w,cy+h)+','+pair(cx+w,cy-h),
                      ENEMIES=','.join('{'+pair(*pt)+'}' for pt in mobs))
    s=(P/'encounter.lua').read_text(encoding='utf8')
    for k,v in replacements.items():s=s.replace('@'+k+'@',v)
    return s.encode()
def inspect(data):
    rows=data['layout']
    validate(rows)
    before=query()
    allrows,live,masks=before
    current=convert(live)
    validate(current)
    old={c for c,v in masks.items() if v&32}
    require(old==footprint(current),'检测到额外地面阻挡或缺失碰撞，已停止')
    new=footprint(rows)
    verify_trunks(rows,new)
    target={r['name']:r for r in plan(data,META['models'])}
    added=sorted(target.keys()-live.keys())
    removed=sorted(live.keys()-target.keys())
    require(set(removed)<=set(owned()),'禁止删除非插件摆件')
    changed=sorted(n for n in target.keys()&live.keys() if not same(live[n],target[n]))
    prev=MAIN.read_bytes()
    require(prev==ORIGINAL or (LEDGER.exists() and digest(prev)==json.loads(LEDGER.read_bytes())['lua']),'main.lua 已被手动编辑，不覆盖')
    code=script_for(data['markers'],new)
    report=dict(create=added,delete=removed,move=changed,block=sorted(new-old),clear=sorted(old-new),script=code!=prev)
    return before,target,prev,code,report
def add(target,names):
    if not names:return {}
    r=api('add_decoration',items=[dict(target[n],stick_to_ground=False) for n in names])
    made={o['name']:o for o in r['created']}
    require(set(made)==set(names) and len(made)==len(names),'未能完整创建树木')
    move(made,target,names)
    return {n:o['id'] for n,o in made.items()}
def sync(data,apply=False,confirm=None):
    before,target,prev,code,r=inspect(data)
    r['changes']=sum(len(r[k]) for k in ('create','delete','move','block','clear'))+int(r['script'])
    if not apply or not r['changes']:return r
    if confirm is not None:require(json.loads(json.dumps(r))==confirm,'场景变化，请重新预览')
    base,live,masks=before
    ids=owned()
    oldids=ids.copy()
    guard()
    require(query()==before and MAIN.read_bytes()==prev,'场景已变化，请重新预览')
    folder=LAB.parent/'panel-backups'/str(time.time_ns())
    folder.mkdir(parents=True)
    for f in (MAP,MAIN,LEDGER,MAP.parent/'grid.data',MAP.parent/'navimap.data'):
        if f.exists():shutil.copy2(f,folder/f.name)
    (folder/'before.json').write_text(json.dumps(dict(objects=list(base.values()),grid=[[i,j,v] for (i,j),v in masks.items()]),ensure_ascii=False),encoding='utf8')
    expected=masks.copy()
    for k in r['block']:expected[k]|=32
    for k in r['clear']:expected[k]&=~32
    try:
        flags('add',r['block'])
        ids.update(add(target,r['create']))
        move(live,target,r['move'])
        flags('remove',r['clear'])
        if r['delete']:
            api('delete_decorations',ids=[ids.pop(n) for n in r['delete']])
        if code!=prev:
            guard()
            require(MAIN.read_bytes()==prev,'脚本已变化')
            commit(MAIN,code)
        ledger(ids,code)
        end=query()
        require(end[2]==expected and set(end[1])==set(target) and all(same(end[1][n],a) for n,a in target.items()),'回读不匹配')
        keep={i:o for i,o in base.items() if o['name'] not in r['move']+r['delete']}
        require(len(end[0])==len(base)+len(r['create'])-len(r['delete']) and all(end[0].get(i)==a for i,a in keep.items()),'其他摆件发生变化')
        if any(r[k] for k in ('create','delete','move','block','clear')):save()
        require(MAIN.read_bytes()==code,'脚本保存失败')
        r.update(backup=str(folder),verified=True)
        return r
    except Exception as err:
        try:
            guard()
            if MAIN.read_bytes()==code and code!=prev:commit(MAIN,prev)
            found=api('get_scene_decorations')['decorations']
            extra=[o['id'] for o in found if o['name'] in r['create'] and o['id'] not in base and int(o['model_id'])==META['models']['G3_Pine']]
            if extra:api('delete_decorations',ids=extra)
            lost=[n for n in r['delete'] if not any(o['id']==live[n]['id'] for o in found)]
            oldids.update(add({n:dict(name=n,model_id=META['models']['G3_Pine'],**{k:live[n][k] for k in ['pos_m','yaw_deg','scale']}) for n in lost},lost))
            move(live,live,r['move'])
            flags('add',r['clear'])
            flags('remove',r['block'])
            ledger(oldids,prev)
            restored=query()
            require(restored[2]==masks and restored[1].keys()==live.keys() and all(same(restored[1][n],v) for n,v in live.items()),'恢复校验失败')
            save()
        except Exception as exc:
            raise RuntimeError(f'需检查备份 {folder}，{err} / {exc}') from exc
        raise RuntimeError(f'已撤回本次改动，{err}') from err
