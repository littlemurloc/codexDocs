from pathlib import Path
import bpy,math,random,sys,json
import numpy as np
from math import sin,cos,pi,tau
from mathutils import Vector as V
P=Path(__file__).resolve().parent
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE'
sc.eevee.taa_render_samples=12

sc.render.fps=24;N=192
sc.frame_start=1;sc.frame_end=N
sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=15
sc.render.filepath='//frames/field_'
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.49
sc.view_settings.exposure=.07
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(1234);u=rng.uniform
ob={o.data.name:o for o in sc.objects if o.type=='MESH'}
def group(name):
 c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
fx=group('09 · 风火与烟');leaffx=group('10 · 落柿叶');flow=group('11 · 溪涧')
def obj(n,d,c):
 o=bpy.data.objects.new(n,d);c.objects.link(o);return o
def stroke(o,name,n,func):
 # displacement field sampled in quadrature so the surface returns exactly at frame 193
 if o.data.shape_keys is None:o.shape_key_add(name='Basis')
 for j in [0,1]:
  delta=func(pi*.5*j)
  key=o.shape_key_add(name=name+(' A' if not j else ' B'),from_mix=False)
  key.slider_min=-1.1; key.slider_max=1.1
  key.data.foreach_set('co',np.ascontiguousarray((local+delta).ravel(),np.float32))
  key.driver_add('value').driver.expression=('cos' if not j else 'sin')+'((frame-1)*'+str(n*tau/N)+')'
def coords(o):
 global local,x,y,z
 local=np.zeros((len(o.data.vertices),3),np.float32)
 o.data.vertices.foreach_get('co',local.ravel())
 x,y,z=(local+np.array(o.location)).T
def xyz(a=0,b=0,c=0):return np.stack([x*0+a,x*0+b,x*0+c],1)
def vertexuv(o):
 uv=np.zeros((len(x),2))
 for l in o.data.loops:uv[l.vertex_index]=o.data.uv_layers.active.data[l.index].uv
 return uv
def banners():
 for name in ['V3_SunBanners','C1_Drum']:
  o=ob[name];coords(o);yellow=name.startswith('V3')
  start=np.arange(len(x));valid=np.ones(len(x),bool)
  if yellow:
   assert len(x)%5==0
   loc=np.array([(39,22,10.5),(24,22,5.6),(3,24,5),(-6,23,3.1),(49,23,6)])
   xx,yy,w=loc[start//(len(x)//5)].T
  else:
   # V2 flags emitted sequentially, with loose geometry per face
   b=next(v.index for v in o.data.vertices if v.index>800 and v.co.x+o.location.x < -55.75)
   idx=np.minimum(start//b,1);valid=start<2*b
   xx,yy,w=np.array([(-53.2,-28,7.2),(-56,-23,5)])[idx].T
   print('red banner',b,len(x))
  t=np.clip((x-xx)/w,0,1.34);t*=valid*(t>.044)
  phase=xx*.19-t*6.4+z*.19
  stroke(o,'大风行',4,lambda q:xyz(-w*.039*t*np.cos(phase+q),w*.105*t**1.44*np.sin(phase+q),w*.076*t**1.43*np.cos(phase+q-.7)))
  stroke(o,'旗缘',7,lambda q:xyz(0,w*.028*t**1.41*np.cos(phase*1.46+q),w*.033*t**1.55*np.sin(phase*1.46+q)))
  stroke(o,'阵风',1,lambda q:xyz(-w*.039*t*np.cos(q-xx*.07),0,w*.068*t**1.23*np.sin(q-xx*.07)))
banners()
for name in ['V3_Persimmon','V3_Companion','C1_Flanks','C1_Ridge']:
 o=ob[name];coords(o)
 tree=name.startswith('V3')
 a=np.clip((z-(4 if tree else 6))/(14 if tree else 13),0,1)**1.4
 if not tree:
  a*=np.array([int(f) for f in (vertexuv(o)[:,1]>.25)])*0.16
 else:
  stroke(o,'树梢细颤',6,lambda q: xyz(.12*a*np.sin(x*1.1-y*.64+q),.07*a*np.sin(x*.9+z*.47-q),.109*a*np.cos(q-x*.82+y*.39)))
 stroke(o,'风掠树梢',2,lambda q:xyz(.62*a*np.sin(q-.22*x+.12*y),.25*a*np.cos(q-.21*x),.24*a*np.sin(q-.32*x)))
 stroke(o,'缓摆',1,lambda q:xyz(.61*a*np.sin(q-.102*x),0,.18*a*np.cos(q-.1*x)))
for name in ['V3_Reeds','C1_GrassS','C1_GrassN','C1_Terraces']:
 o=ob[name];coords(o)
 if name=='V3_Reeds':
  a=vertexuv(o)[:,1]**1.7
 else:
  a=np.zeros(len(x))
  for f in o.data.polygons:
   if len(f.vertices)==3:
    ids=list(f.vertices);h=z[ids]
    if max(h)-min(h)>.37 and np.ptp(x[ids])<1.35:
     a[ids[h.argmax()]]=min(.75,np.ptp(h)*.41)
 ph=-.46*x+.12*y
 stroke(o,'芒浪',3,lambda q: xyz(.39*a*np.sin(ph+q),.1*a*np.sin(q-.43*x),-.115*a*np.sin(ph+q)))
 stroke(o,'回风',5,lambda q:xyz(.19*a*np.cos(ph*1.41+q),.052*a*np.sin(q+ph),.07*a*np.sin(q+ph*1.26)))
 stroke(o,'长风',1,lambda q:xyz(.24*a*np.sin(q-.13*x),0,-.08*a*np.sin(q-.13*x)))
o=ob['V3_Rill'];coords(o)
a=np.zeros(len(x))
for f in o.data.polygons:
 if f.material_index:a[list(f.vertices)]=1
stroke(o,'碎银',3,lambda q:xyz(.63*a*np.sin(q-y*.4),.1*a*np.cos(q+x),.048*a*np.sin(q+x*.83+y*1.39)))
stroke(o,'涟漪',6,lambda q:xyz(.14*a*np.sin(q-x*.8),0,.037*np.cos(q-x*1.23+y*.56)))
def drive(sock,expr,i=None):
 c=sock.driver_add('default_value') if i is None else sock.driver_add('default_value',i)
 c.driver.expression=expr
phase='((frame-1)*0.032724923474893676)'
tr=bpy.data.materials['溪水'].node_tree
noise=next(a for a in tr.nodes if a.type=='TEX_NOISE')
source=noise.inputs[0].links[0].from_socket
off=tr.nodes.new('ShaderNodeVectorMath');off.operation='ADD';off.location=(-735,-260)
tr.links.new(source,off.inputs[0]);tr.links.new(off.outputs[0],noise.inputs[0])
drive(off.inputs[1],'-.75*sin('+phase+')-.23*sin(3*'+phase+')',0)
drive(off.inputs[1],'.086*cos(2*'+phase+')',1)
noise.noise_dimensions='4D'
drive(noise.inputs['W'],'.42*cos('+phase+')')
# Travelling highlights fade between two translated noise fields
n2=tr.nodes.new('ShaderNodeTexNoise');n2.location=(-680,-690)
n2.inputs['Scale'].default_value=1.45;n2.inputs['Detail'].default_value=4.2
off2=tr.nodes.new('ShaderNodeVectorMath');off2.operation='ADD';off2.location=(-920,-720)
tr.links.new(source,off2.inputs[0]);tr.links.new(off2.outputs[0],n2.inputs[0])
drive(off2.inputs[1],'-6.3*(((frame-1)/192+0.5)%1)',0)
drive(off.inputs[1],'-6.3*(((frame-1)/192)%1)',0)
mix=tr.nodes.new('ShaderNodeMixRGB');mix.location=(-365,-550)
for l in list(noise.outputs['Fac'].links):tr.links.new(mix.outputs[0],l.to_socket)
tr.links.new(noise.outputs['Fac'],mix.inputs[1]);tr.links.new(n2.outputs['Fac'],mix.inputs[2])
drive(mix.inputs[0],'.5+.5*cos('+phase+')')
exec((P/'particles.py').read_text(encoding='utf8'))
