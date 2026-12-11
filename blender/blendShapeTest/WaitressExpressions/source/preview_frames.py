from pathlib import Path
import sys
import bpy
root=Path(__file__).resolve().parents[1]
out=root/'checks'/'preview_frames'
out.mkdir(exist_ok=True)
s=bpy.context.scene
s.frame_set(1)
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=91
s.render.resolution_percentage=80
mode=sys.argv[-1]
if mode=='timeline':
    # Decode the delivered movie to frame images for exact stepping in file:// browsers.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.resolution_x=s.render.resolution_y=512
    s.render.resolution_percentage=100
    s.view_settings.view_transform='Standard'
    s.render.fps=24
    clip=s.sequence_editor_create().sequences.new_movie('Expressions',str(root/'Waitress_expressions.mp4'),1,1)
    assert clip.frame_duration==69
    s.frame_start=1;s.frame_end=69
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=91
    s.render.filepath=str(out/'pose_')
    bpy.ops.render.render(animation=True)
else:
    b=s.objects['body2']
    for o in s.objects:
        if o.name.startswith(('Cheek tear','Spiral_')):
            o.animation_data_clear();o.hide_render=True
        if o.type=='MESH' and o.data.shape_keys:
            o.data.shape_keys.animation_data_clear()
            for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=0
    def block(o,name):return o.data.shape_keys.key_blocks[name]
    side=block(b,'Mouth and cheek | grin')
    g=b.vertex_groups.new(name='One-sided smile')
    for v in b.data.vertices:
        x=(b.matrix_world@v.co).x
        g.add([v.index],max(0,min(1,.5+x/.018)),'REPLACE')
    side.vertex_group=g.name
    actions=[
        ('blink',[block(b,'Lid sweep | cry')]+[block(o,'02 | Sob') for o in s.objects if o.name.startswith('eyelish')],.5),
        ('jaw',[block(b,'Mouth and cheek | cry'),block(s.objects['Lower dental arch'],'02 | Sob')],.5),
        ('smirk',[side],1)]
    s.cycles.samples=8
    for name,keys,peak in actions:
        for i in range(9):
            t=i/8
            for k in keys:k.value=peak*t*t*(3-2*t)
            s.render.filepath=str(out/f'{name}_{i}.jpg');bpy.ops.render.render(write_still=True)
        for k in keys:k.value=0

