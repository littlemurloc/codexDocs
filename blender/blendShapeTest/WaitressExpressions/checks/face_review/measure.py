import bpy
import numpy as np
o=bpy.data.objects['body2']
p=np.array([list(o.matrix_world@v.co) for v in o.data.vertices])*1000
for i in range(735,769,2):
 a=p[(abs(p[:,0])<10)&(abs(p[:,2]-i)<1.3)]
 if len(a):print(i,a[:,1].min(),np.round(a[a[:,1].argmin()],1))
print([(s.name) for s in o.material_slots])
for n in ['eyeLeft','eyeRigh']:
 o=bpy.data.objects[n];q=np.array([list(o.matrix_world@v.co) for v in o.data.vertices])*1000
 print(n,q.min(0),q.max(0))
