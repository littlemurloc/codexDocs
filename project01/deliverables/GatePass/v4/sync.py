"""GateWalkLab/test only. Preview by default. Only transforms and the ground bit are written."""
import argparse, json, math, sys, time, shutil
from pathlib import Path
P=Path(__file__).resolve().parent
V3=P.parent/'v3'
sys.path.insert(0,str(V3))
from check_scene import call,plan
LAB=(P.parents[2]/'tmp/Y3BridgeLab/GateWalkLab').resolve()
META=json.loads((V3/'test_manifest.json').read_bytes())
SOURCE=json.loads((V3/'layout.json').read_bytes())
REFERENCE={r['name']:r for r in json.loads((P/'baseline.json').read_bytes())['layout']}
CELLS=[(x,z) for x in range(532,588) for z in range(102,154)]
MAP=LAB/'maps/test/178132852464127475037300493137527357893.gmp'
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
    return [dict(name=n,asset=REFERENCE[n]['asset'],xyz=[o['pos_m'][0]-104,-144-o['pos_m'][2],o['pos_m'][1]-.205],
                 scale=o['scale'][0],yaw=o['yaw_deg']) for n,o in managed.items()]
def validate(rows):
    require(len(rows)==len(REFERENCE) and {r['name'] for r in rows}==set(REFERENCE),'Instance list changed')
    trees=[]
    for r in rows:
        ref=REFERENCE[r['name']]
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
def diff(before,rows):
    allrows,live,masks=before
    validate(rows)
    current=convert(live)
    validate(current)
    old={c for c,v in masks.items() if v&32}
    require(old==footprint(current) or (old==footprint(current,True) and all(same(live[o['name']],o) for o in META['placements'])),
            'Unexpected live ground flags. Refusing to overwrite manual edits.')
    new=footprint(rows)
    verify_trunks(rows,new)
    target={r['name']:r for r in plan(dict(layout=rows),META['models'])}
    changed=[name for name in target if not same(live[name],target[name])]
    return target,changed,sorted(old-new),sorted(new-old)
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
def sync(rows,apply=False):
    before=query()
    allrows,live,masks=before
    target,changed,remove,add=diff(before,rows)
    result=dict(objects=changed,clear=remove,block=add,checked_cells=len(masks),mode='preview' if not apply else 'apply')
    if not (changed or remove or add):
        result.update(writes=0)
        return result
    if not apply:return result
    directory=LAB.parent/'sync-backups'/str(time.time_ns())
    directory.mkdir(parents=True)
    shutil.copy2(MAP,directory/MAP.name)
    (directory/'before.json').write_text(json.dumps(dict(objects=list(allrows.values()),grid=[[i,j,v] for (i,j),v in masks.items()]),ensure_ascii=False),encoding='utf8')
    expected=dict(masks)
    for c in remove:expected[c]&=~32
    for c in add:expected[c]|=32
    ids={live[n]['id'] for n in changed}
    require(query()==before,'Scene changed during preview')
    try:
        flags('add',add)
        move(live,target,changed)
        flags('remove',remove)
        end=query()
        require(end[2]==expected,'Grid readback differs from expected')
        require(end[0].keys()==allrows.keys() and all(end[0][i]==a for i,a in allrows.items() if i not in ids),'Unexpected change outside selection')
        require(all(same(end[1][n],target[n]) for n in target),'Transform mismatch')
        require(not any(diff(end,rows)[1:]),'Second sync would write')
        save()
        result.update(unchanged_objects=len(allrows)-len(ids),verified=True,backup=str(directory),second_pass_changes=0)
    except Exception:
        actual=query()
        affected=set(add+remove)
        flags('add',sorted(c for c in affected if masks[c]&32 and not actual[2][c]&32))
        move(actual[1],live,[n for n in changed if not same(actual[1][n],live[n])])
        flags('remove',sorted(c for c in affected if not masks[c]&32 and actual[2][c]&32))
        require(query()==before,'Recovery requires backup '+str(directory))
        save()
        raise
    return result
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('layout',type=Path)
    parser.add_argument('--apply',action='store_true')
    opts=parser.parse_args()
    print(json.dumps(sync(json.loads(opts.layout.read_bytes())['layout'],opts.apply),ensure_ascii=False,indent=2))
