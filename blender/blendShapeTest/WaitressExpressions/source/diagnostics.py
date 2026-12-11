from pathlib import Path
import bpy
s=bpy.context.scene
root=Path(__file__).resolve().parents[1]
body=s.objects['body2']
s.frame_set(1)
for obj in s.objects:
    if obj.type!='MESH' or not obj.data.shape_keys: continue
    keys=obj.data.shape_keys
    keys.animation_data_clear()
    for k in list(keys.key_blocks)[1:]: k.value=0
s.render.resolution_percentage=65;s.cycles.samples=10
def snap(name):
    s.render.filepath=str(root/'checks'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
k=body.data.shape_keys.key_blocks['Lid sweep | cry'];k.value=.5
for obj in s.objects:
    if obj.name.startswith('eyelish'):obj.data.shape_keys.key_blocks['02 | Sob'].value=.5
snap('half_blink')
k.value=0
for obj in s.objects:
    if obj.name.startswith('eyelish'):obj.data.shape_keys.key_blocks['02 | Sob'].value=0
k=body.data.shape_keys.key_blocks['Mouth and cheek | cry'];k.value=.5
s.objects['Lower dental arch'].data.shape_keys.key_blocks['02 | Sob'].value=.5
snap('half_jaw')
k.value=0;s.objects['Lower dental arch'].data.shape_keys.key_blocks['02 | Sob'].value=0
k=body.data.shape_keys.key_blocks['Mouth and cheek | grin']
group=body.vertex_groups.new(name='Midline falloff')
for v in body.data.vertices:
    x=(body.matrix_world@v.co).x
    group.add([v.index],max(0,min(1,.5+x/.018)),'REPLACE')
k.vertex_group=group.name;k.value=1
snap('single_corner')
