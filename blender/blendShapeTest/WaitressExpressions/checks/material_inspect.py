import bpy
o=bpy.data.objects["eyelibrowLeft"]
for s in o.material_slots:
 m=s.material;print(m.name,m.diffuse_color[:],[(n.name,n.type) for n in m.node_tree.nodes]);bs=m.node_tree.nodes.get("Principled BSDF");print(bs.inputs['Base Color'].default_value[:])
print('custom normals',o.data.has_custom_normals)
for n in ['body2','eyelibrowLeft','eyelibrowRight']:print(n,[m.name for m in bpy.data.objects[n].modifiers])
