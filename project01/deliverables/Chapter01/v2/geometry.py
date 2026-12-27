import bpy,bmesh,math,sys,json,random,os,time,shutil
from pathlib import Path
import numpy as np
from mathutils import Vector as V
from math import sin,cos,pi,atan2,sqrt
R=random.Random(803);u=R.uniform;pick=R.choice
P=Path(__file__).resolve().parent;A=P/'assets'
form=json.loads((P/'formation.json').read_bytes())
sc=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def coll(n):
 c=bpy.data.collections.new(n);sc.collection.children.link(c);return c
land=coll("01  荒原与溪谷"); fort=coll("02  黄巾余寨"); wild=coll("03  秋林与梯田"); fore=coll("04  战场遗物"); guides=coll("05  阵位参考 · 不导出"); rig=coll("06  灯光与视角")
def sat(v):return min(1,max(0,v))
def stream(x):return -32+2.6*sin(x*.13)+.12*(x-33)
def H(x,y):
 edge=max(0,abs(x)-51)
 n=max(y-21,0)
 return (min(n*.39,6)+.30*n*sin(x*.13+y*.07)*.34+max(0,n-18)*.48+edge*.25+max(0,-y-22)*.16)*(1+.16*sin(.31*x+.4*y)+.066*cos(.62*y-.56*x))*(1-sat((x-1)/12)*sat((-y-21)/5)*sat((y+45)/6))+sat((x-1)/12)*sat((-y-21)/3)*sat((y+47)/5)*(.52-.51*sat((5.5-abs(y-stream(x)))/2.8))
def noise(n,m,rng):
 q=rng.random((m+1,m+1),dtype=np.float32)-.5
 x=np.arange(n,dtype=np.float32)*m/n;i=x.astype('i');f=x-i;f=f*f*(3-2*f)
 q=q[:,i]*(1-f)+q[:,i+1]*f
 return (q[i]*(1-f[:,None])+q[i+1]*f[:,None]).astype('f')
def texture(name,a):
 n=a.shape[0];im=bpy.data.images.new(name,n,n,alpha=False,float_buffer=False)
 buf=np.ones((n,n,4),'f');a=np.clip(a/255,0,1)
 buf[:,:,:3]=a
 im.pixels.foreach_set(buf.ravel());im.update()
 im.filepath_raw=str(A/(name+'.png'));im.file_format='PNG';im.save()
 im=bpy.data.images.load(im.filepath_raw,check_existing=False);im.pack()
 m=bpy.data.materials.new(name);m.use_nodes=True;tree=m.node_tree
 bs=tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.89
 t=tree.nodes.new('ShaderNodeTexImage');t.image=im;t.location=(-430,360)
 tree.links.new(t.outputs[0],bs.inputs['Base Color'])
 return m
def ground_tex(n=2048):
 rng=np.random.default_rng(726)
 y,x=np.mgrid[0:n,0:n].astype('f')/n*144-72
 a,b,c,d,e,f,g=[noise(n,v,rng) for v in [10,23,54,111,240,553,1024]]
 mid=a*.32+b*.26+c*.16+d*.11+e*.09+f*.06+g*.04
 grain=rng.random((n,n),dtype=np.float32)-.5
 edge=np.maximum((np.abs(x)-41)/10,(np.abs(y)-12)/9)
 green=np.clip((edge+mid*4.2+.33*grain-.46)*1.55,0,1)
 patch=np.clip(.27+mid*3.4+f*.14+grain*.31,0,1)
 green=np.maximum(green,patch*.42)
 scorched=np.exp(-((x-21)**2/98+(y-22)**2/48))*(.85+c*.62+f*.34)
 track=np.zeros_like(x)
 for k in range(28):
  bias=rng.uniform(-18,18)
  dy=y-bias-np.sin(x*.062+k)*1.2-rng.uniform(-.23,.23)*x
  mask=np.clip(.7+b*.67+d*.79+g*.4,0,1)*np.exp(-((x-rng.uniform(-34,34))/rng.uniform(7,26))**2)
  track+=mask*(np.exp(-(np.abs(dy)-.86)**2/.016)*-46+np.exp(-(np.abs(dy)-.61)**2/.028)*15+np.exp(-dy*dy*.77)*7)
 for k in range(18):
  fx=rng.uniform(-45,45);fy=rng.uniform(-16,16)
  dist=(x-fx)**2+((y-fy)*1.48)**2
  track-=np.exp(-dist/4)*np.clip(11+e*24+grain*8,0,28)
 stripe=np.zeros_like(x)
 for k in [-11,0,12]:
  yy=y-k+np.sin(x*.083+k)*.83+mid*.78+np.sin(x*.29)*.15
  stripe+=np.exp(-yy**2/12)*12-np.exp(-((np.abs(yy)-1.2)**2)/.036)*np.clip((a+c+.1)*36,0,21)
 fade=1-.18*np.clip(edge-.34,0,1)
 light=track-scorched*90+mid*106+grain*11+g*10+f*14+stripe+7*e+np.where((g>.32)&(grain>.13),28,0)
 rgb=np.stack([(base+light*power+green*delta)*fade for base,power,delta in [(166,1,-71),(123,.91,-22),(75,.71,-38)]],2)
 return texture('CH1_Field',rgb)
G=ground_tex()
colors='211f25 33282a 49302a 62412e 815238 99663c bb8754 d8a466 2e3840 444952 505757 626560 807766 938779 b19b77 dbbc91 243639 2e4845 385449 4c6150 626835 86833b 9e903d b49d49 ceac51 e6bc65 f7d891 ffe4aa 701f1d a7241d c5421e e96921 f99e24 ffd451 ffea86 671523 961b1e c42921 e64226 d3831b e8a11c ffc328 fbd855 724017 8e3921 a24b22 404752 182330 22565e 307775 449992 87b396 b2d9be e9f5ce 597379 728995 78603c af7335 d29c47 e9c57b e99a6d f9932d e9581e ffdb6a'.split()
def atlas():
 n=512;rng=np.random.default_rng(245)
 a=np.array([[int(c[t:t+2],16) for t in (0,2,4)] for c in colors]).reshape(8,8,3).repeat(64,0).repeat(64,1)
 v=noise(n,112,rng)*11+noise(n,39,rng)*24+noise(n,245,rng)*9
 return texture('CH1_Paint',a+v[:,:,None])
M=atlas()
meshes=[];catalog={}
def begin():
 global verts,faces,inks
 verts=[];faces=[];inks=[]
def face(points,col):
 idx=len(verts);verts.extend(points);faces.append(tuple(range(idx,idx+len(points))));inks.append(col)
def shape(points,fs,col):
 i=len(verts);verts.extend(points)
 for idx,f in enumerate(fs):
  faces.append(tuple(i+j for j in f));inks.append(col[idx%len(col)] if isinstance(col,list) else col)
def box(p,size,col,ang=0):
 x,y,z=p;w,d,h=[q*.5 for q in size]
 vs=[(x+a*cos(ang)-b*sin(ang),y+a*sin(ang)+b*cos(ang),z+k) for k in [-h,h] for a,b in [(-w,-d),(w,-d),(w,d),(-w,d)]]
 shape(vs,[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],col)
def rod(a,b,r,c,s=None,n=7):
 if n==7:n=5 if r>.155 else 4
 a=V(a);b=V(b);v=(b-a).normalized()
 i=v.orthogonal().normalized();j=v.cross(i);s=r if s is None else s
 ring=[i*cos(k*2*pi/n)+j*sin(k*2*pi/n) for k in range(n)]
 shape([p+t*d for p,t in [(a,r),(b,s)] for d in ring],[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)],c)
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.verts.index_update()
ico=[v.co.copy() for v in bm.verts];tri=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free()
def chip(p,size,col):
 x,y,z=p;s,t,h=size
 shape([(x-s,y,z),(x,y-t,z),(x+s,y,z),(x,y+t,z),(x+.13*s,y-.21*t,z+h)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],col)
def lump(p,size,col,rough=.19):
 x,y,z=p;s,t,h=size
 shape([(x+a*s*u(1-rough,1+rough),y+b*t*u(1-rough,1+rough),z+c*h*u(1-rough,1+rough)) for a,b,c in ico],tri,col)
def finish(key,label,group,mat=None):
 me=bpy.data.meshes.new(key);me.from_pydata(verts,[],faces);me.materials.append(mat or M)
 uv=me.uv_layers.new(name='UVMap');data=[]
 if mat==G:
  for f in faces:
   for idx in f:data.extend((verts[idx][0]/144+.5,verts[idx][1]/144+.5))
 else:
  for f,c in zip(faces,inks):
   x=c%8+.5;y=c//8+.5
   for k in range(len(f)):
    a=2*pi*k/len(f)+pi*.25;data.extend(((x+.39*cos(a))/8,(y+.39*sin(a))/8))
 uv.data.foreach_set('uv',data);me.update()
 o=bpy.data.objects.new(label,me);group.objects.link(o);o['gw_asset']=key
 center=V((0,0,0)) if mat==G else V(tuple(round((max(v[i] for v in verts)+min(v[i] for v in verts))*.5,3) for i in (0,1))+(0,))
 me.transform(__import__('mathutils').Matrix.Translation(-center));o.location=center
 meshes.append(o)
 catalog[key]=dict(fbx=key+'.fbx',mesh='Export_'+key,base=(mat or M).name+'.png',mix='CH1Mix.png',material='1')
 print(key,len(faces),flush=True);begin();return o
begin()
