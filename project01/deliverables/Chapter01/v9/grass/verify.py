"""Run in factory-startup Blender with --disable-autoexec --python-exit-code 1."""
from pathlib import Path
import bpy, math, random, json
from math import sin, cos, tau, pi
from mathutils import Vector as V
import numpy as np

here = Path(__file__).resolve().parent
chapter = here.parents[1]
bpy.ops.wm.open_mainfile(filepath=str(chapter/'v3/Chapter01-V3.blend'), load_ui=False, use_scripts=False)
src = {o.data.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
# Load actual functions without the asset-copying or export code.
base = (chapter/'v8/base.py').read_text(encoding='utf8')
exec(base[base.index('def palette'):base.index(' def export')])
fort = (chapter/'v8/fort.py').read_text(encoding='utf8')
exec(fort[fort.index('def tile'):fort.index('def meadow')])
exec((here/'grass.py').read_text(encoding='utf8'))
rects = json.loads((chapter/'v2/formation.json').read_bytes())['rects']
clear = max(abs(r['bounds'][i]) for r in rects for i in (1,3))
for suffix, n, packed, pos in [('N',9,True,(26,22,0)), ('S',6,False,(-26,-20,0))]:
    key = 'C1_Grass'+suffix
    p = Part(key,pos)
    meadow(key,n,packed)
    assert list(p.anim) == ['Grass%02d'%i for i in range(n)]
    mesh = bpy.data.meshes.new(key+'_test')
    mesh.from_pydata(p.v,[],p.f)
    assert len(mesh.loops)==len(p.uv)==len(p.w)==len(p.v)<=32000
    assert len(mesh.loop_triangles)<=10800
    assert 3*len(mesh.loop_triangles)<=32000
    mesh.uv_layers.new().data.foreach_set('uv',np.asarray(p.uv,'f').ravel())
    assert not mesh.validate()
    assert min(t.area for t in mesh.loop_triangles)>1e-8
    uv = np.asarray(p.uv)
    if packed:
        uv = (uv-[.75,0])*[4,2]
    assert uv.min()>0 and uv.max()<1
    o=src[key]
    raw=np.array([v.co+o.location for v in o.data.vertices])
    xyz=np.array(p.v)+np.array(p.pos)
    rocks=0
    for f in o.data.polygons:
        tex=np.array([o.data.uv_layers.active.data[i].uv[:] for i in f.loop_indices])
        u,v=tex[0]
        if 9<=int(u*8)+8*int(v*8)<=13:
            ids=list(p.f[rocks])
            assert np.allclose(xyz[ids],raw[list(f.vertices)],atol=1e-5,rtol=0)
            assert np.allclose(uv[ids],tex)
            assert all(p.w[i]=={root:1} for i in ids)
            rocks+=1
    assert rocks == (2018 if packed else 1210)
    assert all(0<len(w)<=3 and min(w.values())>0 and abs(sum(w.values())-1)<1e-6 for w in p.w)
    weights=np.array([[w.get(k,0) for k in p.anim] for w in p.w])
    assert weights.sum(axis=1).max()>.7
    motion=0
    gap=100
    for i in range(193):
        delta=weights @ np.array([fn(tau*i/192) for _,fn in p.anim.values()])
        if i==0: start=delta
        motion=max(motion,np.linalg.norm(delta-start,axis=1).max())
        frame=xyz+delta
        assert (frame.min(0)>=raw.min(0)-1e-5).all() and (frame.max(0)<=raw.max(0)+1e-5).all()
        gap=min(gap,(frame[:,1]*(1 if packed else -1)).min()-clear)
    seam=np.abs(delta-start).max()
    assert seam<1e-6 and gap>0 and motion>.05
    print(f'PASS {key} clearance>={gap:.3f}m motion={motion:.3f}m seam={seam:.2g}',flush=True)
