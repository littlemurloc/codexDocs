def mat(label,col,power=0,alpha=1):
 m=bpy.data.materials.new(label);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*col,1)
 bs.inputs['Emission Color'].default_value=(*col,1);bs.inputs['Emission Strength'].default_value=power
 bs.inputs['Alpha'].default_value=alpha
 return m
def mesh(label,points,faces,mats,indices=None,uv=None):
 me=bpy.data.meshes.new(label);me.from_pydata(points,[],faces)
 for m in mats:me.materials.append(m)
 if indices is not None:me.polygons.foreach_set('material_index',np.array(indices,dtype=np.int32))
 if uv is not None:me.uv_layers.new(name='UV').data.foreach_set('uv',np.array(uv,dtype=np.float32).ravel())
 me.update();return me
def wave_target(item,k,expr,axis=None):
 d=item.driver_add(k) if axis is None else item.driver_add(k,axis)
 d.driver.expression=expr
flame=mat('焰 · 琥珀',(1,.157,.006),1.92)
core=mat('焰 · 流金',(1,.47,.021),3.84)
red=mat('焰 · 朱砂',(.88,.064,.003),.92)
hot=mat('飞火',(1,.3,.024),7.1)
points=[];faces=[];indices=[];factor=[];jphase=[]
c=ob['C1_Cinders'];c.hide_render=True;c.hide_set(True);c.hide_viewport=True
zones=[]
for i,(cx,cy) in enumerate([(16,23),(20,25),(24,24),(44,31),(14,31),(26,34)]):
 vs=[v.co+c.location for v in c.data.vertices[i*192:(i+1)*192]]
 z0=min(v.z for v in vs)
 zones.append((cx,cy,z0))
 for j in range(15):
  x0=cx+u(-2.13,2.13);y0=cy+u(-1.17,1.17);h=u(1.14,3.95);w=h*u(.094,.177);p0=u(0,tau)
  for k,(h0,w0,material) in enumerate([(1,1,2),(.82,.77,0),(.52,.53,1)]):
   first=len(points)
   for n in range(8):
    f=n/7
    for sign in [-1,1]:
     points.append((x0+h*.26*f+sign*w*w0*(1-f)**.81,y0-.065*k,z0+h*f*h0))
     factor.append(h*f*h0);jphase.append(p0)
    if n:
     a=first+2*n;faces.append((a-2,a-1,a+1,a));indices.append(material)
o=obj('焚寨 · 迎风火舌',mesh('Fire',points,faces,[flame,core,red],indices),fx)
coords(o);a=np.array(factor);ph=np.array(jphase)-a*1.82
stroke(o,'卷焰',9,lambda q:xyz(.139*a*np.sin(ph+q),.08*a*np.cos(ph+q),.206*a*np.cos(ph*.31+q)))
stroke(o,'火星',14,lambda q:xyz(.099*a*np.cos(ph*1.19+q),0,.167*a*np.sin(q+ph*.57)))
stroke(o,'热流',5,lambda q:xyz(.15*a*np.sin(q-x*.5),0,.245*a*np.sin(q+ph*.18)))
for j,lamp in enumerate([o for o in sc.objects if o.type=='LIGHT' and o.data.type=='POINT']):
 wave_target(lamp.data,'energy',f'1360+420*sin(9*{phase}+{j*1.9})+318*cos(14*{phase}+{j})+180*sin(21*{phase})')
 lamp.data.use_shadow=False
for j,(x0,y0,z0) in enumerate([(34,25,1.59),(8,30,3.54)]):
 s=1.16 if j==0 else .77
 for i in [-1,1]:
  lamp=obj('塔灯 · 暖光',bpy.data.lights.new('灯影','POINT'),fx)
  lamp.location=(x0+i*3.58*s,y0-3.56*s,z0+9.18*s)
  lamp.data.color=(1,.32,.065);lamp.data.shadow_soft_size=1.0;lamp.data.use_shadow=False
  wave_target(lamp.data,'energy',f'115+24*sin(4*{phase}+{j+i})+17*cos(9*{phase})')
def inst(label,me,c):
 o=obj(label,me,c);o.visible_shadow=False;o['gw_skip']=True;return o
def motion(o,t,location,scale,rotation):
 for i,q in enumerate(location):wave_target(o,'location',q.replace('@',t),i)
 for i,q in enumerate(rotation):wave_target(o,'rotation_euler',q.replace('@',t),i)
 for i in range(3):wave_target(o,'scale',scale.replace('@',t),i)
def progress(n):return '(((frame-1)*'+str(n)+'/192+'+str(round(u(0,1),5))+')%1)'
spark=mesh('Ember',[(0,0,-.17),(.072,0,0),(0,0,.23),(-.06,0,.01)],[(0,1,2,3)],[hot])
for i in range(106):
 cx,cy,cz=zones[i%6];t=progress(rng.choice([2,3,4]))
 x0=cx+u(-2,2);y0=cy+u(-1.6,1);h=u(4.5,11.5);dx=u(1.5,7.8);amp=u(.17,.84)
 o=inst('余烬',spark,fx)
 motion(o,t,[f'{x0:.4f}+{dx:.3f}*@**1.5+{amp:.3f}*sin(12*@)',f'{y0:.3f}+.6*sin(8*@)',f'{cz+.4:.3f}+{h:.3f}*@'],f'{u(.48,1.12):.3f}*sin(pi*@)**.52*(.8+.2*cos(32*@))',['-.53','.42+.65*sin(11*@)','0'])
leafmats=[mat('飞叶 · 朱',(.8,.066,.007),.26),mat('飞叶 · 金',(1,.37,.015),.31),mat('飞叶 · 绯',(.46,.036,.009),.12)]
leafmeshes=[mesh('Leaf',[(-.51,0,0),(-.12,-.19,0),(.5,0,.086),(-.12,.19,0),(-.09,0,.09)],[(i,(i+1)%4,4) for i in range(4)],[m]) for m in leafmats]
for i in range(42):
 x0=u(-54,-40.4);y0=u(17.8,23.9);dx=u(6,24);dy=u(-12.5,-3.7);h=u(8.5,16)
 t=progress(1 if i%4 else 2)
 o=inst('落叶',rng.choice(leafmeshes),leaffx)
 motion(o,t,[f'{x0:.3f}+{dx:.3f}*@+1.02*sin(13*@)',f'{y0:.3f}{dy:+.3f}*@+.98*cos(15*@)',f'.12+{h:.3f}*(1-@)**1.35+.62*sin(20*@)*sin(pi*@)'],f'{u(.42,.92):.3f}*min(1,12*@,12*(1-@))',[f'{u(7,19):.4f}*@','1.18*sin(15*@)',f'{u(-12,12):.4f}*@'])
# soft, turbulence-eroded smoke plumes, with an independent phase per puff
smoke=mat('硝烟 · 薄灰',(.115,.107,.101),.14)
smoke.surface_render_method='BLENDED'
tr=smoke.node_tree;bs=tr.nodes.get('Principled BSDF');link=tr.links.new
def node(t,x,y):
 n=tr.nodes.new(t);n.location=(x,y);return n
co=node('ShaderNodeTexCoord',-1150,120)
ns=node('ShaderNodeTexNoise',-740,-70);ns.inputs['Scale'].default_value=4.4;ns.inputs['Detail'].default_value=5;ns.inputs['Roughness'].default_value=.59
link(co.outputs['Generated'],ns.inputs[0])
dist=node('ShaderNodeVectorMath',-770,240);dist.operation='DISTANCE';dist.inputs[1].default_value=(.5,.5,0)
link(co.outputs['UV'],dist.inputs[0])
def calc(a,b,op,x,y):
 n=node('ShaderNodeMath',x,y);n.operation=op
 for k,v in enumerate([a,b]):
  if isinstance(v,(float,int)):n.inputs[k].default_value=v
  else:link(v,n.inputs[k])
 return n.outputs[0]
fall=calc(.47,dist.outputs['Value'],'SUBTRACT',-510,320)
mix=calc(fall,ns.outputs['Fac'],'MULTIPLY',-295,250)
alpha=calc(mix,.91,'MULTIPLY',-130,260)
link(alpha,bs.inputs['Alpha'])
quad=mesh('Smoke',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],[smoke],uv=[(0,0),(1,0),(1,1),(0,1)])
for i in range(46):
 x0,y0,z0=zones[i%6];t=progress(1 if i%3 else 2)
 o=inst('烟缕',quad,fx)
 motion(o,t,[f'{x0+u(-1,1):.3f}+{u(6,12):.3f}*@**1.48+.42*sin(9*@)',f'{y0+u(-1,.5):.3f}+2*@',f'{z0+1.21:.3f}+{u(12,19):.3f}*@'],f'{u(4.5,7.9):.3f}*sin(pi*@)**.68',['.89','0',f'{u(-1,1):.3f}+1.8*@'])
exec((P/'save.py').read_text(encoding='utf8'))
