from pathlib import Path
import bpy,sys,math,json,shutil,random
import numpy as np
from mathutils import Vector as V
from math import sin,cos,tau,pi
P=Path(__file__).resolve().parent; A=P/'assets'
sc=bpy.context.scene;sc.name='idle1'; sc.render.fps=24; sc.frame_start=1;sc.frame_end=193
src={o.data.name:o for o in sc.objects if o.type=='MESH'}
for k in ['CH1Mix','CH1_Paint','Persimmon','Reeds','AutumnAtlas']:
 f=k+'.png';shutil.copyfile(P.parent/('v2/Y3/assets' if k.startswith('CH') else 'v3/assets')/f,A/f)
for o in list(sc.objects):o.hide_set(True);o.hide_render=True
bpy.context.preferences.filepaths.save_version=0
catalog={}
def deselect():bpy.ops.object.select_all(action='DESELECT')
def new(n,data):
 o=bpy.data.objects.new(n,data);sc.collection.objects.link(o);return o
def active(o):bpy.context.view_layer.objects.active=o;o.select_set(True)
def palette(n):
 return [((n%8+.5+.25*cos(i*tau/5))/8,(n//8+.5+.25*sin(i*tau/5))/8) for i in range(32)]
def sat(t):return max(0,min(t,1))
def blend(a,b,t):
 t=sat(t);return {k:v for k,v in [(a,1-t),(b,t)] if v>.00001}
def line(ns,t):
 q=sat(t)*(len(ns)-1);i=min(len(ns)-2,int(q));return blend(ns[i],ns[i+1],q-i)
root='Root'
class Part:
 def __init__(self,name,pos,tex='CH1_Paint',mat=1):
  self.name='W5_'+name;self.pos=V(pos);self.tex=tex+'.png';self.mat=mat
  self.v=[];self.f=[];self.uv=[];self.w=[];self.anim={};self.smooth=[]
 def bone(self,key,p,fn):
  self.anim[key]=(V(p)-self.pos,fn)
  return key
 def poly(self,pts,uv,wt,shade=False):
  self.f.append(tuple(range(len(self.v),len(self.v)+len(pts))))
  self.v.extend([V(p)-self.pos for p in pts]);self.uv.extend(uv[:len(pts)])
  self.w.extend(wt);self.smooth.append(shade)
 def copy(self,key,func):
  o=src[key];me=o.data;u=me.uv_layers.active.data
  for f in me.polygons:
   pts=[me.vertices[i].co+o.location for i in f.vertices]
   uv=[u[i].uv[:] for i in f.loop_indices];m=me.materials[f.material_index].name
   row=func(f,pts,uv,m)
   if row:self.poly(pts,*row,f.use_smooth)
 def export(self):
  n=self.name;me=bpy.data.meshes.new(n);o=new(n,me)
  me.from_pydata(self.v,[],self.f);me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(self.uv,'f').ravel())
  me.polygons.foreach_set('use_smooth',self.smooth);me.update()
  assert len(me.loops)<65535 and len(self.w)==len(me.vertices)
  m=bpy.data.materials.new(n+'_Mat');m.use_nodes=True;me.materials.append(m)
  tr=m.node_tree;img=tr.nodes.new('ShaderNodeTexImage');img.image=bpy.data.images.load(str(A/self.tex),check_existing=True)
  bs=tr.nodes['Principled BSDF'];tr.links.new(img.outputs['Color'],bs.inputs['Base Color'])
  if self.mat==8:tr.links.new(img.outputs['Alpha'],bs.inputs['Alpha'])
  deselect();active(o);sc.frame_set(1)
  if self.anim:
   rig=new(n+'_Rig',bpy.data.armatures.new(n+'_Skeleton'));active(rig)
   bpy.ops.object.mode_set(mode='EDIT')
   eb=rig.data.edit_bones
   for k,p in [(root,V((0,0,0)))]+[(k,v[0]) for k,v in self.anim.items()]:
    b=eb.new(k);b.head=p;b.tail=p+V((0,.36,0))
    if k!=root:b.parent=eb[root]
   bpy.ops.object.mode_set(mode='OBJECT');o.parent=rig
   o.modifiers.new('Skin','ARMATURE').object=rig
   vg={k:o.vertex_groups.new(name=k) for k in [root,*self.anim]}
   for i,ws in enumerate(self.w):
    assert 0<len(ws)<=4 and abs(sum(ws.values())-1)<.0001
    for k,w in ws.items():vg[k].add([i],w,'REPLACE')
   for k,(p,fn) in self.anim.items():
    bone=rig.pose.bones[k];bone.rotation_mode='XYZ'
    for i in range(0,193,2):
     a=fn(tau*i/192);bone.location=a[:3];bone.keyframe_insert('location',frame=i+1)
     if len(a)>6:
      bone.scale=(a[6],)*3;bone.keyframe_insert('scale',frame=i+1)
     if len(a)>3:
      bone.rotation_euler=a[3:6];bone.keyframe_insert('rotation_euler',frame=i+1)
   act=rig.animation_data.action;act.name='idle1'
   sc.frame_set(1)
  bpy.context.view_layer.update()
  assert bpy.ops.export_scene.fbx(filepath=str(A/(n+'.fbx')),use_selection=True,object_types={'MESH','ARMATURE'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,use_armature_deform_only=True,bake_anim=bool(self.anim),bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_step=1,bake_anim_simplify_factor=0.0,use_triangles=True,path_mode='STRIP',mesh_smooth_type='FACE')=={'FINISHED'}
  if self.anim:act.name=n+'_idle1';rig.location=self.pos
  else:o.location=self.pos
  catalog[n]=dict(pos_m=[self.pos.x,.035+self.pos.z,-self.pos.y],material=self.mat,texture=self.tex,bones=len(self.anim)+1 if self.anim else 0,triangles=sum(len(f)-2 for f in self.f))
  print(n,catalog[n],flush=True)
  (P/'layout.json').write_text(json.dumps(catalog,indent=2))
def still(pts):return [{root:1}]*len(pts)
p=Part('Reeds',(8,-7,0),'Reeds',8)
for j,x in enumerate(range(-60,69,4)):
 p.bone('Reed%02d'%j,(x,21 if x<0 else -30,0),lambda t,x=x:(.31*sin(3*t-.38*x)+.14*sin(5*t-.56*x)+.18*sin(t-.13*x),.08*sin(3*t-x*.32),-.085*(1+sin(3*t-.38*x))))
def reed(f,pts,uv,m):
 x=sum(q.x for q in pts)/len(pts);j=max(0,min(32,round((x+60)/4)))
 return uv,[blend(root,'Reed%02d'%j,b**1.65) for a,b in uv]
p.copy('V3_Reeds',reed);p.export()
if 'first' not in sys.argv:exec((P/'rest.py').read_text(encoding='utf8'))
