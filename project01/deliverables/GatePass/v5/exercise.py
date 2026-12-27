import bpy,sys,math,json
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import gatewalk_y3 as gw
gw.register()
ctx=bpy.context
sc=ctx.scene
mode=sys.argv[-1]
def edit(mode):
    assert bpy.ops.gatewalk.edit(mode=mode)=={'FINISHED'}
def sync(label):
    assert bpy.ops.gatewalk.sync(apply=False)=={'FINISHED'}
    r=json.loads(sc['gw_preview'])['result']
    (P/(label+'.json')).write_text(json.dumps(r,indent=2))
    assert bpy.ops.gatewalk.sync(apply=True)=={'FINISHED'}
    assert bpy.ops.gatewalk.sync(apply=False)=={'FINISHED'}
    assert json.loads(sc['gw_preview'])['result']['changes']==0
    return r
if mode=='init':
    sc['gatewalk_version']=5
    sc.gw_trial=True
    for n in ['Spawn','Encounter']:
        o=sc.objects[n]
        o.show_name=True
        o.show_in_front=True
        o.lock_rotation=(True,)*3
        o.lock_location=(False,False,True)
    sc.objects['Encounter'].color=(.15,.85,.45,1)
    sc.objects['Spawn'].color=(.1,.5,1,1)
    for k,x in enumerate([-2,2]):
        gw.marker(sc,'GW_Enemy_'+str(k+1), (x,10,.15),(.55,)*3,'SPHERE',(1,.18,.04,1))
    for o in sc.objects:
        if o.type=='MESH':
            o.lock_rotation=(True,True,o.data.name!='G3_Pine')
            if o.data.name!='G3_Pine':o.lock_location=o.lock_scale=(True,)*3
    sc.cursor.location=(5,-10,0)
    for area in ctx.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.show_region_ui=True
            area.spaces.active.overlay.show_overlays=True
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
    ctx.view_layer.update()
    assert len(gw.collect(sc)['layout'])==15
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(P/'GateWalk.blend'))
elif mode=='demo':
    edit('TREE')
    o=ctx.active_object
    o.name='GW_Tree_001234abcd'
    o.rotation_euler.z=math.radians(42)
    o.scale=(1.15,)*3
    sc.objects['Spawn'].location.x=1
    sc.objects['Encounter'].location.y=8
    sc.objects['Encounter'].scale=(2.5,1.5,.5)
    sc.cursor.location=(0,11,0)
    edit('ENEMY')
    ctx.view_layer.update()
    sc.cursor.location=(5,-10,0)
    gw.select(ctx,o)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(P/'Example.blend'))
    r=sync('add')
    assert r['create']==[o.name] and r['block'] and r['script']
elif mode=='move':
    o=sc.objects['GW_Tree_001234abcd']
    o.location=(7,-10,0)
    o.rotation_euler.z=math.radians(100)
    o.scale=(.92,)*3
    r=sync('move')
    assert r['move']==[o.name] and r['block'] and r['clear']
elif mode=='restore':
    r=sync('remove')
    assert len(r['delete'])==1 and r['clear'] and r['script']
elif mode=='reset':
    sc.gw_trial=False
    r=sync('reset')
    assert r['script'] and r['changes']==1
gw.unregister()
print('OK',mode)
