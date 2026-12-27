from lab import *
before=p.read('field-before.json')
assert before['areas']==areas() and before['terrain']==terrain()
ref=p.read(s.folder/'original-entry/logicres.json')
assert all(ref['2048'][k]==v for k,v in areas().items())
assert s.state and len(s.state['objects'])==8
dest=s.desired(s.models())
actual={o['name']:o for o in s.objects().values()}
assert actual.keys()==dest.keys() and all(p.equal(actual[k],v) for k,v in dest.items())
report=s.apply(s.preview())
assert report['writes']==0
ids={k:i['id'] for k,i in s.models().items()}
assert len(set(ids.values()))==8 and all(ids.values())
for item in bundle['instances']:item['model_id']=ids[item['asset']]
for k,item in bundle['profile']['models'].items():item['model_id']=ids[k]
save('Y3/layout.json',bundle)
save('Y3/verified.json',dict(project=root.name,level=m.name,uuid=form['uuid'],models=ids,items=list(actual.values()),terrain_samples_unchanged=len(before['terrain']),formation_unchanged=len(areas()),repeat_writes=report['writes'],triangles=p.read('verified.json')['triangles']))
print('passed',ids,report)
print('view',s.invoke('get_editor_camera'))
print('saved file',s.gmp,s.gmp.stat().st_size)
