"""Export evaluated Blender meshes, local morph deltas and animation samples for the offline viewer."""
from pathlib import Path
import base64, gzip, json
import numpy as np
import bpy

root = Path(__file__).resolve().parents[1]
scene = bpy.context.scene
scene.frame_set(1)
objects = [o for o in scene.objects if o.type == 'MESH' and (not o.hide_render or o.name.startswith(('Cheek tear','Spiral_')))]
scene_data = {'objects': [], 'textures': {}, 'materials': {}, 'timeline': []}
blob = bytearray()

def store(a, dtype):
    array = np.ascontiguousarray(a, dtype=dtype)
    while len(blob) % 4:
        blob.append(0)
    offset = len(blob)
    blob.extend(array.tobytes())
    return [offset, array.size]

def property_array(seq, prop, size, dtype):
    array = np.empty((len(seq), size), dtype=dtype)
    seq.foreach_get(prop, array.ravel())
    return array

def evaluated(o):
    return o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data

def positions(o, mesh):
    world = np.array(o.matrix_world, dtype=np.float32)
    return property_array(mesh.vertices,'co',3,'f4') @ world[:3,:3].T + world[:3,3]

def normals(o, mesh):
    v = property_array(mesh.corner_normals,'vector',3,'f4') @ np.linalg.inv(np.array(o.matrix_world)[:3,:3])
    return v / np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-10)

def sample(o):
    keys = o.data.shape_keys
    return [k.value for k in list(keys.key_blocks)[1:]] if keys else []

for f in range(1,scene.frame_end+1):
    scene.frame_set(f)
    scene_data['timeline'].append({o.name: [not o.hide_render, sample(o)] for o in objects if o.data.shape_keys})
scene.frame_set(1)
for o in objects:
    if o.data.shape_keys:
        o.data.shape_keys.animation_data_clear()
        for k in list(o.data.shape_keys.key_blocks)[1:]:
            k.value=0
    o.animation_data_clear()
    o.hide_viewport=False
    o.hide_set(False)

for o in objects:
    mesh=evaluated(o)
    mesh.calc_loop_triangles()
    vertex_ids=property_array(mesh.loops,'vertex_index',1,'i4').ravel()
    uv=(property_array(mesh.uv_layers.active.data,'uv',2,'f4') if mesh.uv_layers.active else np.zeros((len(mesh.loops),2),'f4'))
    base=positions(o,mesh)
    n0=normals(o,mesh)
    faces=property_array(mesh.loop_triangles,'loops',3,'i4')
    materials=property_array(mesh.loop_triangles,'material_index',1,'i4').ravel()
    # Keep separate corners for hard edges and UV seams.
    item={'name':o.name,'pos':store(base,'<f4'),'vid':store(vertex_ids,'<u4'),'uv':store(uv,'<f4'),
          'normal':store(n0,'<f4'),'parts':[],'keys':[]}
    for mi in np.unique(materials):
        m=o.data.materials[int(mi)]
        if m.name not in scene_data['materials']:
            bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            inp=bs.inputs['Base Color']; image=None
            if inp.is_linked and inp.links[0].from_node.type=='TEX_IMAGE':
                image=inp.links[0].from_node.image
            if image and image.name not in scene_data['textures']:
                scene_data['textures'][image.name]='data:image/png;base64,'+base64.b64encode(image.packed_file.data).decode()
            scene_data['materials'][m.name]={'color':list(inp.default_value)[:3], 'texture': image.name if image else None,
                                              'rough':bs.inputs['Roughness'].default_value}
        item['parts'].append([m.name,store(faces[materials==mi],'<u4')])
    for k in (list(o.data.shape_keys.key_blocks)[1:] if o.data.shape_keys else []):
        k.value=1
        bpy.context.view_layer.update()
        target=evaluated(o)
        dp=positions(o,target)-base
        dn=normals(o,target)-n0
        # Per-vertex position deltas and face-corner normal deltas have separate sparsity.
        vi=np.flatnonzero(np.max(abs(dp),axis=1)>1e-7)
        ni=np.flatnonzero(np.max(abs(dn),axis=1)>2e-4)
        item['keys'].append({'name':k.name,'vi':store(vi,'<u4'),'dp':store(dp[vi],'<f4'),
                             'ni':store(ni,'<u4'),'dn':store(dn[ni],'<f4')})
        k.value=0
        bpy.context.view_layer.update()
    scene_data['objects'].append(item)
scene_data['binary']=base64.b64encode(gzip.compress(blob,compresslevel=6,mtime=0)).decode()
(root/'checks'/'web_scene.json').write_text(json.dumps(scene_data,separators=(',',':')),encoding='utf-8')
print('Web scene:',len(objects),'meshes,',len(blob),'geometry bytes')

