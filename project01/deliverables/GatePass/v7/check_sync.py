import bpy,json
sc=bpy.context.scene
assert bpy.ops.gatewalk.sync(apply=False)=={'FINISHED'}
result=json.loads(sc['gw_preview'])['result']
print('Preview',result)
assert not any(v for k,v in result.items() if k!='fingerprint')
assert bpy.ops.gatewalk.sync(apply=True)=={'FINISHED'}
print('Confirmed',sc['gw_result'])
