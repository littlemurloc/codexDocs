"""Build the offline sample from the five original scene meshes."""
import bpy,math,random,json
from pathlib import Path
from mathutils import Vector
from gatewalk_y3 import portable as ui,layout
P=Path(__file__).resolve().parent
sc=bpy.context.scene
for key in list(sc.keys()):
    if key.startswith(('gatewalk','gw_')):del sc[key]
sc['gw_profile']=json.dumps(layout.profile(P/'gatewalk_y3/outpost.json'),ensure_ascii=False)
sc.name='山林前哨'
for o in list(sc.objects):
    if o.type not in ('CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
for m in bpy.data.meshes:
    if m.name.startswith('G3_'):m.use_fake_user=True
def place(key,name,x,y,yaw=0,s=1):
    obj=bpy.data.objects.new(name,bpy.data.meshes[key])
    sc.collection.objects.link(obj)
    obj.location=(x,y,0)
    obj.scale=(s,s,s)
    obj.rotation_euler.z=math.radians(yaw)
    obj['gw_asset']=key
    obj['gw_created']=True
    return obj
place('G3_Gate','西关门楼',-2,2)
place('G3_Wall','西侧折墙',-10.68,.55,19)
place('G3_Wall','东侧折墙',6.67,3.45,19)
place('G3_Wall','南侧短墙',1.8,-4,-11,.88)
place('G3_Wall','东侧短墙',12.4,-1.45,90,.72)
trees=[(-14,9,1.1),(-12.8,6.4,.68),(-10.6,9,.87),(-7.7,6.6,.77),(-6.1,9.8,1.1),
       (6.6,9.5,.89),(10,8,.76),(12.4,9.8,1.14),(14,7.2,.81),(13.6,4.6,.68),
       (-13.4,-4.2,.91),(-10.3,-3.1,.72),(-8.2,-6.1,.98),(-13.8,-9.6,1.06),(-11.2,-9.9,.79),
       (-5.1,-8.3,.68),(-3.9,-6,.73),(8.1,-7.4,.87),(10.5,-9.4,1.09),(13.8,-8.3,.8),
       (6.5,-1.5,.81),(8.6,.1,1.03),(-5.8,-.6,.66),(2.55,-.38,.66)]
for n,(x,y,k) in enumerate(trees):place('G3_Pine','松林_%02d'%(n+1),x,y,53*n%360,k)
ui.mark(sc,'START',3,-10)
ui.mark(sc,'AREA',1.5,8.5)
for pt in [(-.5,9.6),(1.5,10),(3.5,9.6)]:ui.mark(sc,'ENEMY',*pt)
sc.cursor.location=(8,-5,0)
cam=sc.camera
cam.location=(12,-43,41)
cam.rotation_euler=(Vector((0,0,1.1))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=41
sc.render.resolution_x=1000
sc.render.resolution_y=740
sc.cycles.samples=5
sc.render.filepath='//Outpost.png'
sc.render.use_file_extension=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.09,.16,.19,1)
# The ground below is an ignored Blender guide, so no unrelated terrain model gets exported.
rng=random.Random(108)
points=[]
polys=[]
colors=[]
road=[(3,-10),(-2.4,-7.3),(-3.3,-3.4),(-2,1.8),(-1.5,4.3),(1.5,8.5)]
def dist(x,y):
    d=99
    for (a,b),(c,f) in zip(road,road[1:]):
        t=min(1,max(0,((x-a)*(c-a)+(y-b)*(f-b))/((c-a)**2+(f-b)**2)))
        d=min(d,math.hypot(x-a-t*(c-a),y-b-t*(f-b)))
    return d
for j in range(25):
    for i in range(33):
        points.append((i-16+(rng.uniform(-.29,.29) if 0<i<32 else 0),j-12+(rng.uniform(-.29,.29) if 0<j<24 else 0),-.04))
for j in range(24):
    for i in range(32):
        n=j*33+i
        polys.append((n,n+1,n+34,n+33))
        d=dist(i-15.5,j-11.5)
        colors.append(rng.choice([3,3,4]) if d<1.45+rng.random()*.55 else rng.choice([0,0,1,1,2]))
mesh=bpy.data.meshes.new('Guide')
mesh.from_pydata(points,[],polys)
for n,col in enumerate([(.055,.093,.049),(.063,.10,.051),(.071,.11,.058),(.19,.125,.065),(.165,.104,.053)]):
    mat=bpy.data.materials.new('参考地面_%d'%n)
    mat.diffuse_color=(*col,1)
    mat.roughness=1
    mat.use_nodes=True
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=1
    mesh.materials.append(mat)
for poly,idx in zip(mesh.polygons,colors):poly.material_index=idx
ob=bpy.data.objects.new('参考地面（不导出）',mesh)
ob['gw_skip']=True
ob.hide_select=True
sc.collection.objects.link(ob)
bpy.context.view_layer.update()
assert bpy.ops.gatewalk.export(write=False)=={'FINISHED'}
print(sc['gw_result'])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Outpost.blend'))
bpy.ops.render.render(write_still=True)
