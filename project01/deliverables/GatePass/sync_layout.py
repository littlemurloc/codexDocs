"""Update existing test objects only. A second pass must not write anything."""
from check_scene import call, plan, P
import json, math, sys
from pathlib import Path

lab=(P.parents[1]/"tmp/Y3BridgeLab/GateWalkLab").resolve()
def guard():
    info=call("get_map_info")
    if Path(info['project_path']).resolve()!=lab or info['map_name']!='test':
        raise RuntimeError("Wrong map. No writes allowed.")
def state():
    guard()
    return {x["id"]:x for x in call("get_scene_decorations")["decorations"]}
def diff(actual,desired):
    changes=[]
    if len({x['name'] for x in desired})!=len(desired):raise ValueError("Duplicate instance name")
    for row in desired:
        found=[x for x in actual.values() if x['name']==row['name']]
        if len(found)!=1 or int(found[0]['model_id'])!=row['model_id']:
            raise ValueError("Missing or ambiguous instance: "+row['name'])
        a=found[0]
        item={'id':a['id']}
        if math.dist(row['pos_m'],a['pos_m'])>.002:
            item.update(pos_m=row['pos_m'],absolute_height=row['pos_m'][1],stick_to_ground=False)
        if abs(row['yaw_deg']-a['yaw_deg'])>.002:item['yaw_deg']=row['yaw_deg']
        if math.dist(row['scale'],a['scale'])>.002:item['scale']=row['scale']
        if len(item)>1:changes.append(item)
    return changes
def apply(items):
    if not items:return
    guard()
    result=call('update_decorations',items=items)
    if result.get('errors'):raise RuntimeError(result)
def run(test):
    base=state()
    desired=plan(json.loads((P/'layout.json').read_bytes()),json.loads((P/'test_manifest.json').read_bytes())['models'])
    work=diff(base,desired)
    if not test:
        print(json.dumps(work,indent=2));return
    if work:raise RuntimeError("Scene already edited. Probe cancelled.")
    # Keep tree axis fixed so that collision stays aligned.
    pine=next(a for a in desired if a['name']=='GP_Pine.001')
    alternate=[dict(pine,scale=[.8]*3)]
    change=diff(base,alternate)
    if len(change)!=1:raise RuntimeError(change)
    try:
        apply(change)
        mid=state()
        repeat=diff(mid,alternate)
        if repeat:raise RuntimeError(repeat)
        apply(repeat)
        altered=[k for k,v in mid.items() if base.get(k)!=v]
        if altered!=[change[0]['id']]:raise RuntimeError(altered)
    finally:
        apply(diff(state(),[pine]))
    end=state()
    if end!=base:raise RuntimeError("Restoration did not match all original records")
    print(json.dumps(dict(before=len(base),after=len(end),managed=len(desired),
        unique_models=len({x['model_id'] for x in desired}),first_update=change,
        second_update=repeat,restored=True),indent=2))
if __name__=='__main__':run(sys.argv[1:]==['--probe'])
