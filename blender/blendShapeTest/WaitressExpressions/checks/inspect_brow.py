import bpy
o=bpy.data.objects["eyelibrowLeft"]
print(o.modifiers[:],len(o.data.vertices),len(o.data.polygons))
for i,v in enumerate(o.data.vertices):
    if i<150:print(i,[round(c*1000,2) for c in o.matrix_world@v.co])
print([p.vertices[:] for p in o.data.polygons][:75])
