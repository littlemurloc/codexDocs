"""Generate and round-trip a modular gate scene. Run in factory-startup Blender."""
import bpy, math, json, random, sys
from pathlib import Path
from math import sin, cos, tau, pi
from mathutils import Vector, Matrix
P=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.samples=10
sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1280,900,100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
rng=random.Random(170)
palette='482923 813326 BA4226 EC6829 F2B34C FFE19A 1B3039 2D5157 49777A 7FADA0 494A4E 73716B 969084 BDB49D E3D6B4 292329 154039 206151 408061 759659 98AB62 B3B16B C09A61 DDBD81 336B77 469395 89D1BB 93362B C32C29 855033 A26B3F D59D59'.split()
img=bpy.data.images.new('PassColor',width=256,height=256,alpha=False)
pix=[]
for y in range(256):
 for x in range(256):
  h=palette[x//32+8*(y//64)]
  pix.extend([int(h[j:j+2],16)/255 for j in (0,2,4)]+[1])
img.pixels[:]=pix
img.filepath_raw=str(P/'PassColor.png')
img.file_format='PNG'
img.save()
img=bpy.data.images.load(str(P/'PassColor.png'),check_existing=False)
mat=bpy.data.materials.new('PassPaint')
mat.use_nodes=True
tree=mat.node_tree
tex=tree.nodes.new('ShaderNodeTexImage')
tex.image=img
bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
tree.links.new(tex.outputs[0],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=.82
V=[];F=[];C=[]
def part(v,f,c):
 k=len(V);V.extend(v)
 for j,t in enumerate(f):
  F.append(tuple(k+i for i in t));C.append(c if isinstance(c,int) else c[j%len(c)])
def box(x,y,z,w,d,h,c,rot=0):
 a=cos(rot);b=sin(rot)
 part([(x+i*w*a/2-j*d*b/2,y+j*d*a/2+i*w*b/2,z+k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c)
def ring(x,y,z,r,t,h,c,n=10,off=0):
 part([(x+rr*cos(tau*i/n+off),y+rr*sin(tau*i/n+off),zz) for rr,zz in [(r,z),(t,z+h)] for i in range(n)],[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],c)
def beam(p,q,w,c):
 a,b=Vector(p),Vector(q);rot=(b-a).to_track_quat('Z','Y')
 k=len(V);box(0,0,0,w,w,(b-a).length,c)
 V[k:]=[tuple(rot@Vector(v)+(a+b)/2) for v in V[k:]]
def finish(name):
 mesh=bpy.data.meshes.new('GP_'+name)
 mesh.from_pydata(V,[],F);mesh.update()
 mesh.materials.append(mat)
 uv=mesh.uv_layers.new(name='UVMap')
 for face,c in zip(mesh.polygons,C):
  for j,idx in enumerate(face.loop_indices):
   a=tau*j/len(face.loop_indices)
   uv.data[idx].uv=((c%8+.5+.22*cos(a))/8,(c//8+.5+.18*sin(a))/4)
 V.clear();F.clear();C.clear()
 return mesh
def roof(width,depth,z,h):
 # Curved eaves and a raised ridge
 for side in (-1,1):
  def pt(i,t):
   return (width*i*(1-.22*t),depth*side*(1-t),z+h*(.44*t+.56*t*t)+.48*abs(i)**5*(1-.56*t))
  for k in range(-12,12):
   for j in range(4):
    p,q,r,s=pt(k/12,j/4),pt((k+1)/12,j/4),pt((k+1)/12,(j+1)/4),pt(k/12,(j+1)/4)
    part([p,q,r,s],[(0,1,2,3) if side<0 else (3,2,1,0),(3,2,1,0) if side<0 else (0,1,2,3)],7 if k%3 else 6)
    beam(p,s,.075,8)
    if j==0:beam(p,q,.16,4);beam(Vector(p)-Vector((0,0,.15)),Vector(q)-Vector((0,0,.15)),.18,1)
   if side==1:beam(pt(k/12,1),pt((k+1)/12,1),.22,8)
  beam(pt(1,0),pt(1,1),.17,8);beam(pt(-1,0),pt(-1,1),.17,8)
  a=pt(side,1)
  beam(a,(a[0]+side*.38,0,a[2]+.41),.18,4)
 for side in (-1,1):
  part([(side*width*.78,-depth,z),(side*width*.78,depth,z),(side*width*.78,0,z+h)],[(0,1,2),(2,1,0)],1)
for s in (-1,1):
 x=s*3.35
 box(x,0,1.8,2.25,3,3.6,11)
 for i in range(6):
  for j in (-1,1):
   for t in (-1,1):box(x+j*.55,1.5*t,.3+i*.6,1.06,.14,.55,rng.choice([11,12,12,13]))
 for y in (-1.52,1.52):
  for u in (2.38,4.25):
   ring(s*u,y,0,.35,.31,.48,13,8)
   ring(s*u,y,.47,.21,.18,3.84,2,10)
   for ht in (.52,3.45,4.06):ring(s*u,y,ht,.25,.25,.12,4)
   box(s*u,y,4.22,.76,.56,.22,1)
  box(x,y*1.09,2.45,.92,.09,2.12,28)
  for dx in (-.42,.42):box(x+dx,y*1.1,2.45,.045,.1,2.1,4)
  for dz in (-.3,.3):
   for side in (-1,1):beam((x,y*1.13,2.45+dz),(x+side*.28,y*1.13,2.45),.065,4)
  ring(s*1.72,y,2.92,.06,.06,.8,0)
  ring(s*1.72,y,2.84,.17,.29,.20,3)
  ring(s*1.72,y,3.04,.29,.19,.36,3)
  ring(s*1.72,y,2.76,.14,.14,.1,4)
  ring(s*1.72,y,2.50,.045,.065,.26,28)
for y in (-1.52,1.52):
 box(0,y,3.93,9.42,.37,.53,1)
 box(0,y,4.24,9.8,.42,.12,4)
 box(0,y*1.16,3.96,2.64,.14,.90,4)
 box(0,y*1.2,3.96,2.49,.17,.77,6)
 for x in (-.68,0,.68):ring(x,y*1.28,3.77,.12,.065,.39,4,6)
box(0,0,4.45,9.4,3.8,.38,0)
roof(5.45,2.38,4.72,1.32)
box(0,0,6.05,6.68,2.26,1.53,1)
for y in (-1.14,1.14):
 for i in range(-3,4):
  box(i*.88,y,6.19,.66,.13,.84,5)
  for dx in (-.23,0,.23):box(i*.88+dx,y*1.07,6.19,.056,.09,.88,0)
  box(i*.88+.44,y,6.14,.14,.29,1.46,2)
 box(0,y,6.72,7.6,.64,.17,4)
roof(4.48,1.95,6.95,1.53)
gate=finish('Gate')
for i in range(7):
 for j in range(8):
  box((j-3.5)*1.125,0,.21+i*.42,1.11,2,.412,rng.choice([11,12,12,13]))
box(0,0,3.01,9,2.17,.18,10)
for i in range(8):
 for y in (-.82,.82):
  box((i-3.5)*1.125,y,3.38,.72,.53,.59,12)
  box((i-3.5)*1.125,y,3.71,.82,.65,.13,7)
wall=finish('Wall')
for i in range(20):box(0,(i-9.5)*.4,.065,4.12,.385,.13,[29,30,31][i%3])
for s in (-1,1):
 x=1.94*s
 for j in range(-2,3):
  box(x,j*1.93,.5,.21,.21,1.0,1)
  box(x,j*1.93,1.04,.26,.26,.12,4)
  ring(x,j*1.93,1.10,.15,.045,.15,7,4)
 for z in (.38,.92):box(x,0,z,.14,7.93,.13,2)
bridge=finish('Bridge')
ring(0,0,0,.28,.10,4.27,29,8)
for i,(r,z) in enumerate([(1.55,1.25),(1.28,2.13),(1.04,3.05),(.72,3.92)]):
 ring(.07*sin(i),.08*cos(i),z,r*.83,r,.23,16+i%2,9,i)
 ring(.07*sin(i),.08*cos(i),z+.23,r,.045,1.53,[16+i//2,17+i//2,18+i//2],9,i)
pine=finish('Pine')
# A raised grass island with a low stream, flat bridge and outer sloping banks.
def ground_z(x,y):
 return round(max(0,min(1,(abs(x)-8)/5))*max(0,min(1,(y-2)/6))*1.7,3)
for i in range(-14,14):
 for j in range(-13,13):
  stream=-8<=j<-2
  c=25 if stream else rng.choice([19,19,20,20,20])
  if not stream and -2<=i<2:c=rng.choice([22,23,23])
  pts=[(x,y,-.13 if stream else ground_z(x,y)) for x,y in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]
  part(pts,[(0,1,2),(0,2,3)],c)
  if stream and rng.random()<.36:box(i+.5,j+.5,-.121,rng.uniform(.32,1.6),.044,.012,26)
for y in (-8,-2):box(0,y,-.17,28,.08,.34,22)
for y in (-13,13):
 for i in range(-14,14):
  part([(i,y,-.5),(i+1,y,-.5),(i+1,y,ground_z(i+1,y)),(i,y,ground_z(i,y))],[(0,1,2,3) if y<0 else (3,2,1,0)],29)
for x in (-14,14):
 for j in range(-13,13):
  def sideheight(y):return -.13 if -8<=j<-2 else ground_z(x,y)
  part([(x,j,-.5),(x,j+1,-.5),(x,j+1,sideheight(j+1)),(x,j,sideheight(j))],[(0,1,2,3) if x>0 else (3,2,1,0)],29)
for i in range(105):
 x=rng.choice((-1,1))*rng.uniform(2.7,13.5);y=rng.choice((-8.5,-1.5))+rng.uniform(-.42,.42)
 ring(x,y,-.06,rng.uniform(.16,.54),.11,rng.uniform(.20,.52),rng.choice([10,11,12,13]),6,i)
for i in range(180):
 x=rng.choice((-1,1))*rng.uniform(2.8,13.5);y=rng.uniform(-12.75,12.75)
 if -8<y<-2 or 2<y<4:continue
 for j in range(3):
  ring(x+.08*j,y,ground_z(x,y)-.08,.085,.013,rng.uniform(.2,.52),rng.choice([18,19,21,23]),4)
land=finish('Bank')
assets=[pine,gate,wall,bridge,land]
layout=[]
def place(mesh,x,y,yaw=0,scale=1):
 ob=bpy.data.objects.new(mesh.name,mesh);sc.collection.objects.link(ob)
 ob.location=(x,y,ground_z(x,y));ob.rotation_euler.z=math.radians(yaw);ob.scale=(scale,)*3
 layout.append(dict(asset=mesh.name,name=ob.name,xyz=list(ob.location),yaw=yaw,scale=scale))
place(land,0,0);place(gate,0,3)
for sign in (-1,1):place(wall,sign*9,3)
place(bridge,0,-5)
for i,(x,y) in enumerate([(-11,-10),(-7,-11),(10,-10),(6,-.4),(-8,.1),(-12,7),(-8,10),(6,9),(11,9),(12,.1)]):
 place(pine,x,y,37*i%360,[1.12,.72,.86,1,.87][i%5])
def marker(name,pos,size):
 ob=bpy.data.objects.new(name,None);sc.collection.objects.link(ob)
 ob.empty_display_type='CUBE' if size else 'SINGLE_ARROW'
 ob.location=pos;ob.scale=size or (1,1,2)
marker('Spawn',(0,-11,0),None);marker('Encounter',(0,9,0),(3,2,.5))
data=dict(layout=layout,spawn=[0,-11],encounter=[-3,7,3,11],heights=[[x,y,ground_z(x,y)] for x in range(-14,15,2) for y in range(-12,13,2)],block_rects=[[-14,-8,-1.9,-2],[1.9,-8,14,-2],[-13.5,1.5,-2.24,4.5],[2.24,1.5,13.5,4.5]],sizes={})
bpy.context.view_layer.update()
for m in assets:
 ob=bpy.data.objects.new('Export_'+m.name,m);sc.collection.objects.link(ob)
 bpy.context.view_layer.update()
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 data['sizes'][m.name]=list(ob.dimensions)
 bpy.ops.export_scene.fbx(filepath=str(P/(m.name+'.fbx')),use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',bake_anim=False,use_triangles=True,path_mode='RELATIVE')
 bpy.data.objects.remove(ob,do_unlink=True)
(P/'layout.json').write_text(json.dumps(data,indent=2))
def camera(name,loc,aim,scale):
 cam=bpy.data.cameras.new(name);ob=bpy.data.objects.new(name,cam);sc.collection.objects.link(ob)
 ob.location=loc;ob.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
 cam.type='ORTHO';cam.ortho_scale=scale;sc.camera=ob
camera('Overview',(16,-45,33),(0,0,1),43)
world=bpy.data.worlds.new('Dawn');world.use_nodes=True;sc.world=world
world.node_tree.nodes.get('Background').inputs[0].default_value=(.52,.67,.84,1)
light=bpy.data.lights.new('Sun','SUN');light.energy=3.5;light.angle=.14;light.color=(1,.84,.66)
sun=bpy.data.objects.new('Sun',light);sc.collection.objects.link(sun);sun.rotation_euler=(.58,-.49,-.3)
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  a.spaces.active.region_3d.view_perspective='CAMERA'
  a.spaces.active.shading.color_type='TEXTURE'
img.pack();sc.render.filepath='//Overview.png'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'GatePass.blend'))
# Import into isolated objects, compare extents in meters and check UVs.
checks={}
for m in assets:
 before=set(sc.objects)
 bpy.ops.import_scene.fbx(filepath=str(P/(m.name+'.fbx')))
 added=list(set(sc.objects)-before)
 assert len(added)==1
 o=added[0];bpy.context.view_layer.update()
 bounds=[o.matrix_world@Vector(p) for p in o.bound_box]
 dims=[max(p[i] for p in bounds)-min(p[i] for p in bounds) for i in range(3)]
 checks[m.name]=dict(size=dims,uv=len(o.data.uv_layers),faces=len(o.data.polygons))
 print('CHECK',m.name,checks[m.name],data['sizes'][m.name])
 assert max(abs(a-b) for a,b in zip(dims,data['sizes'][m.name]))<.001 and o.data.uv_layers
 bpy.data.objects.remove(o,do_unlink=True)
(P/'fbx_verify.json').write_text(json.dumps(checks,indent=2))
bpy.ops.render.render(write_still=True)
