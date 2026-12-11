"""Measure visible iris placement at side-look peaks using the textured eye and occluding lids."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1];s=bpy.context.scene
img=next(n.image for n in s.objects['eyeLeft'].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
w,h=img.size;pixels=np.empty(w*h*4,'f4');img.pixels.foreach_get(pixels);pixels=pixels.reshape(h,w,4)
def geometry(o):
    ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ob.data;mesh.calc_loop_triangles()
    pts=np.array([list(ob.matrix_world@v.co) for v in mesh.vertices])
    tris=np.array([t.vertices[:] for t in mesh.loop_triangles]);loops=np.array([t.loops[:] for t in mesh.loop_triangles])
    return mesh,pts,tris,loops,BVHTree.FromPolygons(pts,tris,all_triangles=True)
out={}
for f in [1,285,288,340,344,347,353,357,373,436]:
    s.frame_set(f)
    occluders=[geometry(o)[-1] for o in [s.objects[k] for k in ['body2','eyelishLeft','eyelishRight']]]
    for name in ['eyeLeft','eyeRigh']:
        if f==436 and name=='eyeLeft':continue
        mesh,p,tris,loops,tree=geometry(s.objects[name]);uv=np.array([v.uv[:] for v in mesh.uv_layers.active.data])
        side=1 if name=='eyeLeft' else -1
        opening=[];pigment=[]
        for x in np.arange(10,49,.9)*side:
            for z in np.arange(770,803,.85):
                origin=Vector((x*.001,-.1,z*.001));ray=Vector((0,1,0))
                hit,_,i,dist=tree.ray_cast(origin,ray)
                if hit is None or any(b.ray_cast(origin,ray,dist)[0] is not None for b in occluders):continue
                opening.append(x)
                a,b,c=p[tris[i]];normal=np.cross(b-a,c-a);length=normal@normal
                if length<1e-23:continue
                u=np.cross(np.asarray(hit)-a,c-a)@normal/length
                v=np.cross(b-a,np.asarray(hit)-a)@normal/length
                tex=np.array([1-u-v,u,v])@uv[loops[i]]
                pix=pixels[int((tex[1]%1)*h)%h,int((tex[0]%1)*w)%w,:3]
                if pix.mean()<.38:pigment.append(x)
        if pigment and opening:
            ext=np.percentile(opening,[1,99]);relative=(np.mean(pigment)-ext[0])/max(ext[1]-ext[0],1e-6)
            out[f'{f}:{name}']={'iris_horizontal_fraction':round(float(relative),3),'visible_pigment_samples':len(pigment)}
path=root/'checks/face_review'/('gaze_'+sys.argv[-1]+'.json')
path.write_text(json.dumps(out,indent=2));print(out)
