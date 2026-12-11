import bpy
s=bpy.context.scene
for o in s.objects:
 if o.type=='MESH':
  print('MESH',o.name,len(o.data.vertices),o.hide_render, [(m.name,m.type) for m in o.modifiers],[m.name for m in o.data.materials],o.data.uv_layers.active and o.data.uv_layers.active.name)
for m in bpy.data.materials:
 if m.use_nodes:
  bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if bs:
   c=bs.inputs['Base Color']
   print('MAT',m.name,c.default_value[:],[(l.from_node.name,l.from_node.type) for l in c.links], [(n.name,n.image.name if n.image else None) for n in m.node_tree.nodes if n.type=='TEX_IMAGE'])
