"""Inspect connected components and sample the visible face surface."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import ROOT, camera, configure, light, still

obj = bpy.data.objects["material"]
mesh = obj.data
coords = np.empty((len(mesh.vertices), 3), np.float32)
mesh.vertices.foreach_get("co", coords.ravel())
world = np.array(obj.matrix_world)
xyz = coords @ world[:3, :3].T + world[:3, 3]
edges = np.empty((len(mesh.edges), 2), np.int32)
mesh.edges.foreach_get("vertices", edges.ravel())
parents = list(range(len(xyz)))


def root(n):
    while parents[n] != n:
        parents[n] = parents[parents[n]]
        n = parents[n]
    return n


for a, b in edges.tolist():
    ar, br = root(a), root(b)
    if ar != br:
        parents[br] = ar
ids = np.array([root(i) for i in range(len(xyz))])
unique, counts = np.unique(ids, return_counts=True)
components = []
for index in sorted(range(len(unique)), key=lambda i: -counts[i])[:24]:
    vertices = xyz[ids == unique[index]]
    components.append({"count": len(vertices), "min": vertices.min(0).tolist(),
                       "max": vertices.max(0).tolist()})
tree = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
inv = obj.matrix_world.inverted()
direction = inv.to_3x3() @ Vector((0, 1, 0))
lines = {}
for zz in [.43,.46,.48,.49,.50,.51,.515,.52,.525,.53,.54,.55,.57,.59,.61,.64,.65,.66,.67,.68,.69,.70,.71,.72,.74,.75,.76,.78,.80,.84]:
    row = []
    for xx in np.arange(-.21, .211, .01):
        loc, normal, idx, dist = tree.ray_cast(inv @ Vector((xx,-2,zz)), direction)
        row.append(round((obj.matrix_world @ loc).y, 4) if loc else None)
    lines[str(zz)] = row
(ROOT / "checkpoints" / "face_probe.json").write_text(json.dumps({"x_origin": -.21, "x_step": .01, "depth_samples": lines, "components": components, "uv": list(mesh.uv_layers.keys())}, indent=2))
scene = configure(800, 800, 20)
at = (0, -.10, .635)
cam = camera("Face close", (0, -3, .635), at, .63)
light("Key", (-1,-2,1.9), at, 160, (1,.88,.78), 1.7)
light("Fill", (1,-1.5,.85), at, 70, (.75,.85,1), 1.5)
still(scene, "01_face_close.png", cam)
