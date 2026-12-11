"""Inspect lip continuity throughout the take, with rays through paired lip landmarks."""
from pathlib import Path
import json,math
import numpy as np,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1];s=bpy.context.scene;o=s.objects['body2']
m=np.array(o.matrix_world)
def coords(mesh):
    a=np.empty((len(mesh.vertices),3),'f4');mesh.vertices.foreach_get('co',a.ravel())
    return a@m[:3,:3].T+m[:3,3]
s.frame_set(1);neutral=coords(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
mm=neutral*1000
mesh=o.data
polys=[tuple(f.vertices) for f in mesh.polygons]
local=[i for i,p in enumerate(mm) if abs(p[0])<25 and 729<p[2]<750 and -45<p[1]<-28]
from collections import Counter
edges=Counter(e for p in mesh.polygons for e in p.edge_keys)
localset=set(local)
border=[e for e,c in edges.items() if c!=2 and e[0] in localset and e[1] in localset]
# Nine pairs straddle the visible lips from one corner to the other.
pairs=[]
for x in np.linspace(-14,14,9):
    anchors=[]
    for z in [742.4,736.9]:
        cost=(mm[local,0]-x)**2+(mm[local,2]-z)**2+.20*(mm[local,1]+36)**2
        anchors.append(local[np.argmin(cost)])
    pairs.append(anchors)
# Only the head is needed for ray intersections. Retain internal mouth walls.
head=[p for p in polys if mm[p[0],2]>695]
used=sorted(set(i for p in head for i in p));idx={v:i for i,v in enumerate(used)}
faces=[tuple(idx[i] for i in p) for p in head]
views=[('front',0,0),('L45',45,0),('R45',-45,0),('L85',85,0),('R85',-85,0),('low',12,-19)]
directions=[]
for name,yaw,pitch in views:
    a,b=np.deg2rad([yaw,pitch]);directions.append((name,Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))))
misses=[];by_view=Counter()
for f in range(1,s.frame_end+1):
    s.frame_set(f)
    p=coords(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    tree=BVHTree.FromPolygons(p[used].tolist(),faces)
    for top,bottom in pairs:
        for u in (.25,.5,.75):
            q=Vector(p[top]*u+p[bottom]*(1-u))
            for name,n in directions:
                if tree.ray_cast(q+n*.20,-n,.40)[0] is None:
                    misses.append([f,name,top,bottom,u]);by_view[name]+=1
report={'frames':s.frame_end,'rays':s.frame_end*len(pairs)*3*len(views),'rays_outside_head_projection_by_view':dict(by_view),'note':'An exterior ray between protruding lips can legitimately miss the head in profile. These misses alone do not diagnose a hole.','examples':misses[:12],'lip_edges_with_incidence_other_than_two':border}
(root/'checks/face_review/continuity.json').write_text(json.dumps(report,indent=2))
print(report)

