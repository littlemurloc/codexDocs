import bpy,sys,json,zipfile,collections
from pathlib import Path
from gatewalk_y3 import portable,pipeline,layout
P=Path(__file__).resolve().parent
sc=bpy.context.scene
bpy.context.view_layer.update()
job=portable.project_job(sc)
s=pipeline.Session(job,lambda *args,**kw:(_ for _ in ()).throw(RuntimeError('No editor access')))
bundle=job['bundle']
print('checked',s.root,s.m,len(bundle['instances']),len(bundle['ground_cells']),bundle['path_m'],len(s.dest))
print('terrain',collections.Counter(s.dest.values()))
print('models',s.models())
assert len(s.dest)==221 and len(bundle['instances'])==30
assert len([q for q in s.dest.values() if q[1] is not None])==6
assert len(set(v[0] for v in s.dest.values()))>4
pipeline.write(P/'job.json',job)
pipeline.write(P/'layout.json',bundle)
(P/'preview.html').write_text(layout.preview(bundle),encoding='utf8')
a=layout.export(bundle,P)
a.replace(P/'Frontier-layout.zip')
with zipfile.ZipFile(P/'Frontier-layout.zip') as z:assert z.testzip() is None and 'terrain.json' in z.namelist()
print('PASS')
