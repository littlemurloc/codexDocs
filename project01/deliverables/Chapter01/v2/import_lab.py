from lab import *
before=p.read('field-before.json')
assert areas()==before['areas'] and terrain()==before['terrain']
r=s.preview()
assert r['create']==8 and not any(r[k] for k in ['delete','move','clear','terrain','block','markers'])
print(r,flush=True)
result=s.apply(r)
save('live.json',result)
assert areas()==before['areas'] and terrain()==before['terrain']
print('applied',result['verified'],s.preview(),flush=True)
print(s.invoke('set_editor_camera',center_m=[0,0,-2],distance_m=107))
