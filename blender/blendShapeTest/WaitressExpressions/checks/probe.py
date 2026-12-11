import bpy, numpy as np
from pathlib import Path
from collections import Counter
def pts(o):
 m=np.array(o.matrix_world); return np.array([v.co[:] for v in o.data.vertices])@m[:3,:3].T+m[:3,3]
o=bpy.data.objects['body2']; a=pts(o)*1000
print("CENTER",[(i,p.round(2).tolist()) for i,p in enumerate(a) if abs(p[0])<.1 and 726<p[2]<753 and p[1]<-17])
edges=Counter(e for f in o.data.polygons for e in f.edge_keys)
ids={v for e,c in edges.items() if c==1 for v in e}
print('EYE RIM', sorted([(i,p.round(2).tolist()) for i,p in enumerate(a) if i in ids and p[0]>0 and p[2]>759 and p[1]<15],key=lambda r:r[1][0])[:170])
for n in ['eyelishLeft','eyelibrowLeft','eyeLeft']:
 p=pts(bpy.data.objects[n])*1000; print(n,p.min(0),p.max(0))
for i,p in enumerate(a):
 if abs(p[0])<.1 and 718<p[2]<754 and p[1]<-17:
  adj=[j for e in o.data.edges if i in e.vertices[:] for j in e.vertices if j!=i]
  print(i,[j for j in adj if abs(a[j,0])<.1],[(j,a[j].round(1).tolist()) for j in adj if a[j,0]>.1])
print('Eye',[(i,p.round(1).tolist()) for i,p in enumerate(a) if 26<p[0]<31 and 769<p[2]<805 and p[1]<-8])
