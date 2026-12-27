from pathlib import Path
exec((Path(__file__).parent/'base.py').read_text(encoding='utf8'))
shutil.copyfile(P/'soil/Field9.png',A/'Field9.png')
o=src['C1_Loess']
assert o.location.length<.001 and len(o.data.loops)<65535
p=Part('Loess',(0,0,0),'Field9',1)
def ground(f,pts,uv,m):
 for a,b in zip(pts,uv):
  assert abs(144*(b[0]-.5)-a.x)<.001 and abs(144*(b[1]-.5)-a.y)<.001
 return uv,still(pts)
p.copy('C1_Loess',ground)
# Shared grid vertices keep slope normals continuous through the side light.
p.v=[v.co.copy() for v in o.data.vertices]
p.f=[tuple(f.vertices) for f in o.data.polygons]
p.w=still(p.v);p.smooth=[True]*len(p.f)
assert len(p.v)==73*84
p.export()
assert catalog['W9_Loess']['triangles']==11952
