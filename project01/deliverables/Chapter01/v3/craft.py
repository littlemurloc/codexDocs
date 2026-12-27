def image(name):
 im=bpy.data.images.load(str(A/(name+'.png')));im.pack();im.filepath='//assets/'+name+'.png'
 print(name,list(im.size),im.channels)
 return im
atlas=image('AutumnAtlas');leaves=image('Persimmon');reeds=image('Reeds')
def mat(name,img=None,color=(1,1,1),rough=.79,bump=0,glow=0,alpha=False,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True
 tr=m.node_tree;bs=tr.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*color,1)
 bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 bs.inputs['Emission Strength'].default_value=glow
 bs.inputs['Emission Color'].default_value=(*color,1)
 if img:
  tex=tr.nodes.new('ShaderNodeTexImage');tex.image=img;tex.location=(-830,260)
  c=tex.outputs['Color']
  if color!=(1,1,1):
   mult=tr.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1;mult.inputs[2].default_value=(*color,1)
   mult.location=(-530,310);tr.links.new(c,mult.inputs[1]);c=mult.outputs[0]
  tr.links.new(c,bs.inputs['Base Color'])
  if glow:tr.links.new(c,bs.inputs['Emission Color'])
  if bump:
   b=tr.nodes.new('ShaderNodeBump');b.location=(-280,-250);b.inputs['Strength'].default_value=.37;b.inputs['Distance'].default_value=bump
   tr.links.new(c,b.inputs['Height']);tr.links.new(b.outputs[0],bs.inputs['Normal'])
  if alpha:
   m.surface_render_method='DITHERED'
   cut=tr.nodes.new('ShaderNodeMath');cut.operation='GREATER_THAN';cut.inputs[1].default_value=.32;cut.location=(-410,-60)
   tr.links.new(tex.outputs['Alpha'],cut.inputs[0]);tr.links.new(cut.outputs[0],bs.inputs['Alpha'])
 return m
bark=mat('树皮 · 老柿',atlas,(1.1,1,.91),bump=.27)
wood=mat('榆木 · 纵纹',atlas,(1,.94,.82),bump=.14)
tile=mat('青瓦',atlas,(.83,.96,1.04),bump=.21)
stone=mat('青石',atlas,(.8,.93,1.03),.75,.22)
moss=mat('青苔',atlas,(.76,.86,.74),.87,.17)
cloth=mat('黄麻',atlas,(1.21,1.16,.92),.83,.03)
ink=mat('墨棕',None,(.055,.021,.009))
bronze=mat('旧铜',None,(.53,.258,.074),.46,metal=.52)
iron=mat('玄铁',None,(.082,.074,.057),.54,metal=.6)
edge=mat('瓦当',None,(.115,.155,.182),.72)
orange=mat('熟柿',None,(.95,.164,.012),.36,glow=.19)
calyx=mat('花萼',None,(.115,.108,.013))
light=mat('灯火',None,(1,.29,.038),.6,glow=3)
frond=mat('秋叶 · 丹',leaves,(.97,.83,.64),.82,glow=.24,alpha=True)
frond2=mat('秋叶 · 金',leaves,(1.26,1.72,.79),.82,glow=.28,alpha=True)
frond3=mat('秋叶 · 赭',leaves,(.53,.36,.31),.82,glow=.16,alpha=True)
grass=mat('秋芒',reeds,(1.1,1.02,.93),.9,glow=.18,alpha=True)
water=mat('溪水',None,(.034,.255,.27),.19,metal=.27)
def ripple():
 tr=water.node_tree;bs=tr.nodes.get('Principled BSDF');add=tr.nodes.new;link=tr.links.new
 pos=add('ShaderNodeNewGeometry');pos.location=(-1070,0)
 scale=add('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(.43,2.16,.63);scale.location=(-850,0)
 link(pos.outputs['Position'],scale.inputs[0])
 nv=add('ShaderNodeTexNoise');nv.location=(-630,0);link(scale.outputs[0],nv.inputs[0])
 nv.inputs['Scale'].default_value=1.45;nv.inputs['Detail'].default_value=4.2;nv.inputs['Roughness'].default_value=.57
 ramp=add('ShaderNodeValToRGB');ramp.location=(-356,250)
 ramp.color_ramp.elements[0].position=.23;ramp.color_ramp.elements[0].color=(.009,.045,.059,1)
 ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(.129,.45,.393,1)
 ramp.color_ramp.elements.new(.53).color=(.021,.17,.177,1)
 bump=add('ShaderNodeBump');bump.inputs['Distance'].default_value=.073;bump.inputs['Strength'].default_value=.36;bump.location=(-300,-80)
 link(nv.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
 link(nv.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
ripple()
foam=mat('波光',None,(.51,.78,.64),.25,glow=.14)
squares={bark:0,wood:1,tile:2,stone:3,moss:4,cloth:5}
def uv(m,p):
 if m not in squares:return p
 i=squares[m];return ((i%3+.022+.956*p[0])/3,(1-i//3+.023+.954*p[1])/2)
verts=[];faces=[];textures=[];smooth=[];materials=[];ids=[];created=[]
def poly(v,m,t=None,shade=False):
 if m not in materials:materials.append(m)
 ids.append(materials.index(m));smooth.append(shade)
 offset=len(verts);verts.extend(v);faces.append(tuple(range(offset,offset+len(v))))
 if t is None:t=[(.5+.47*cos(2*pi*k/len(v)),.5+.47*sin(2*pi*k/len(v))) for k in range(len(v))]
 textures.extend([uv(m,q) for q in t])
def flush(name,origin,bevel=0):
 me=bpy.data.meshes.new(name);o=bpy.data.objects.new(name,me);art.objects.link(o)
 o.location=origin;me.from_pydata([V(v)-V(origin) for v in verts],[],faces)
 for m in materials:me.materials.append(m)
 um=me.uv_layers.new(name='UVMap');um.data.foreach_set('uv',[n for q in textures for n in q])
 me.polygons.foreach_set('material_index',ids);me.polygons.foreach_set('use_smooth',smooth)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
 bm.to_mesh(me);bm.free();me.update()
 if bevel:
  b=o.modifiers.new('磨边','BEVEL');b.width=bevel;b.segments=1;b.angle_limit=.64;b.harden_normals=True
  b=o.modifiers.new('平面法线','WEIGHTED_NORMAL')
 o['gw_skip']=True
 for a in (verts,faces,textures,smooth,materials,ids):a.clear()
 created.append(o);print('built',name,len(me.polygons),flush=True)
 return o
full=[(0,0),(1,0),(1,1),(0,1)]
def quad(v,m,st=full,shade=False):poly(v,m,st,shade)
def pipe(pts,radii,m,n=8,wobble=0):
 pts=list(map(V,pts));oldring=None;up=None;dist=0
 length=sum((a-b).length for a,b in zip(pts,pts[1:]))
 for j,(p,r) in enumerate(zip(pts,radii)):
  d=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
  if up is None:up=d.orthogonal().normalized()
  up=(up-d*d.dot(up)).normalized();side=d.cross(up)
  ring=[p+r*(up*cos(2*pi*i/n)+side*sin(2*pi*i/n))*(1+wobble*sin(6*pi*i/n+.65*j)+wobble*.59*cos(10*pi*i/n)) for i in range(n)]
  if j==0:poly(ring[::-1],m)
  else:
   d0=dist;dist+=(p-pts[j-1]).length/length
   for i in range(n):
    k=(i+1)%n
    t=[(i/n,d0),((i+1)/n,d0),((i+1)/n,dist),(i/n,dist)]
    quad([oldring[i],oldring[k],ring[k],ring[i]],m,[(v,b) for b,v in t] if m==wood else t,True)
  oldring=ring
 poly(ring,m)
def rod(a,b,r,m=wood,n=6,r2=None):pipe([a,b],[r,r if r2 is None else r2],m,n)
def beam(a,b,w,h=None,m=wood):
 a=V(a);b=V(b);d=(b-a).normalized();h=h or w
 i=d.cross(Z).normalized() if abs(d.z)<.999 else X
 j=d.cross(i);i=i*w*.5;j=j*h*.5
 vs=[-i-j,i-j,i+j,-i+j]
 q=u(.0,.33);t=u(0,.68);wuv=min(.31,max(.06,w/(b-a).length))
 for k,v in enumerate(vs):
  f=vs[(k+1)%4];quad([a+v,a+f,b+f,b+v],m,[(q,t),(q,t+wuv),(1,t+wuv),(1,t)])
 quad([a+v for v in vs[::-1]],m);quad([b+v for v in vs],m)
def fruit(p,w):
 for j in range(4):
  def v(k,l):
   a=k*pi/4;z,r=[(-.92,.18),(-.63,.81),(.05,1),(.61,.82),(.73,.16)][l]
   return p+w*V((r*cos(a),r*sin(a),z))
  for k in range(8):poly([v(k,j),v(k+1,j),v(k+1,j+1),v(k,j+1)],orange,shade=True)
 poly([v(k,0) for k in range(7,-1,-1)],orange);poly([v(k,4) for k in range(8)],calyx)
 for j in range(4):
  a=j*pi/2;d=V((cos(a),sin(a),0))*w;e=Z.cross(d);q=p+Z*w*.83
  quad([q,q+d*.27-e*.22,q+d*.64-Z*.1*w,q+d*.27+e*.22],calyx)
def leafcard(p,d,w,a,m):
 d=d.normalized();i=d.cross(V((u(-.4,.4),-1,u(.38,1.3)))).normalized();i=Matrix.Rotation(a,3,d)@i
 p=p-i*w*.043
 def v(t,z):return p+i*w*(t-.5)+d*w*z+Z*w*(.17*sin(z*pi)-.1*(t-.5)**2)
 for j in (0,.5):
  for k in (0,.5):
   st=[(j,k),(j+.5,k),(j+.5,k+.5),(j,k+.5)]
   quad([v(*q) for q in st],m,st,True)
exec((P/'tree.py').read_text(encoding='utf8'))
exec((P/'rocks.py').read_text(encoding='utf8'))
exec((P/'fort.py').read_text(encoding='utf8'))
exec((P/'show.py').read_text(encoding='utf8'))
