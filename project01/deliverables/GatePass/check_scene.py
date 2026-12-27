"""Read-only checker for GateWalkLab/test or the original scene sample."""
import json, urllib.request, pathlib, math, collections
P=pathlib.Path(__file__).resolve().parent
def call(tool,**args):
    data=json.dumps(dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name=tool,arguments=args))).encode()
    req=urllib.request.Request('http://127.0.0.1:8765/mcp',data,{'Content-Type':'application/json','Accept':'application/json, text/event-stream'})
    http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with http.open(req,timeout=60) as stream:
        raw=stream.read().decode()
    payload=next((s[6:] for s in raw.splitlines() if s.startswith('data: ')),raw)
    return json.loads(json.loads(payload)['result']['content'][0]['text'])
def plan(scene,ids):
    rows=[]
    for o in scene['layout']:
        x,y,h=o['xyz']
        rows.append(dict(name=o['name'],model_id=ids[o['asset']],pos_m=[104+x,.19+h,-144-y],scale=[o['scale']]*3,yaw_deg=o['yaw']))
    return rows
def run():
    info=call('get_map_info')
    project=pathlib.Path(info['project_path']).name
    assert project in ('MonsterGateLab','GateWalkLab') and info['map_name']=='test',info
    assert (info['width'],info['height'])==(177,209)
    src=json.loads((P/'layout.json').read_bytes())
    lab=json.loads((P/'test_manifest.json').read_bytes())
    scene=call('get_scene_decorations')
    by_name={a['name']:a for a in scene['decorations']}
    for row in plan(src,lab['models']):
        actual=by_name[row['name']]
        assert int(actual['model_id'])==row['model_id']
        for k in ('pos_m','scale'):
            assert math.dist(row[k],actual[k])<.002,(row,actual)
        assert abs(row['yaw_deg']-actual['yaw_deg'])<.002
    heights=lab['hill_cells']
    if project=='GateWalkLab':
        heights=json.loads((P/'walk_heights.json').read_bytes())['cells']
    else:
        heights=[dict(c,detail_height=int(c['detail_height'])) for c in heights]
    sample=call('terrain_get_block',cells=[dict(x=c['x'],z=c['z']) for c in heights])
    actual_heights={(o['x'],o['z']):o['detail_height'] for o in sample}
    assert len(sample)==len(heights) and all(abs(actual_heights[c['x'],c['z']]-c['detail_height'])<.001 for c in heights)
    cells=[dict(x=x,z=z) for x in range(532,588) for z in range(102,154)]
    masks={}
    for k in range(0,len(cells),220):
        batch=call('terrain_get_grid_flags',cells=cells[k:k+220])
        assert not batch['errors']
        for c in batch['cells']:masks[c['x'],c['z']]=c['obstacle_mask']
    assert len(masks)==len(cells)
    expected=set()
    for x,z in masks:
        u,v=(x+.5-560)/2,(128-z-.5)/2
        if any(a<=u<c and b<=v<d for a,b,c,d in src['block_rects']) or any(math.hypot(u-o['xyz'][0],v-o['xyz'][1])<.45*o['scale'] for o in src['layout'] if o['asset']=='GP_Pine'):
            expected.add((x,z))
    assert all(masks[k]&32 for k in expected)
    assert all(masks[x,z]==0 for x in range(557,563) for z in range(108,150))
    start=(560,150);goal=(560,110)
    q=collections.deque([(start,0)]);seen={start}
    while q:
        (x,z),steps=q.popleft()
        if (x,z)==goal:break
        for pt in [(x+1,z),(x-1,z),(x,z+1),(x,z-1)]:
            if pt not in seen and masks.get(pt)==0:
                seen.add(pt);q.append((pt,steps+1))
    else:raise RuntimeError('No grid route')
    print(json.dumps(dict(map=info['map_name'],decorations=scene['count'],verified_instances=len(src['layout']),hill_samples=len(sample),checked_cells=len(masks),expected_blocked=len(expected),clear_corridor=252,grid_route_m=steps*.5)))
if __name__=='__main__':run()
