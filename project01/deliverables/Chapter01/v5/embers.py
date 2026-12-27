# Drifting leaf cards disappear beneath the ground and reappear inside the crown.
rng=random.Random(82);u=rng.uniform
p=Part('Leaves',(-43,21,0),'CH1_Paint',6)
for j in range(32):
 x=u(-56,-43);y=u(19.2,22);h=u(9,15);a=u(0,1);w=u(.12,.26)
 q=V((x,y,h))
 def flutter(t,a=a,h=h):
  f=(a+t/tau)%1;r=tau*f
  if f>.86:
   k=(f-.86)/.14
   return (10*(1-k),0,-(h+1.6)*(1-k),0,0,0,.0001)
  f=f/.86
  return (10*f+sin(3*r)*1.1,sin(2*r)*.68,-(h+1.6)*f+.46*sin(4*r),1.2+cos(6*r),sin(4*r)*1.9,sin(3*r)*1.8,max(.0001,min(1,14*f,14*(1-f))))
 k=p.bone('Leaf%02d'%j,q,flutter)
 pts=[q+V(d)*w for d in [(-1.5,0,0),(-.4,-.72,.21),(1.44,0,0),(.3,.76,.15)]]
 p.poly(pts,palette(rng.choice([30,31,32,39,44])),[{k:1}]*4)
p.export()
zones=[]
c=src['C1_Cinders']
for j,(x,y) in enumerate([(16,23),(20,25),(24,24),(44,31),(14,31),(26,34)]):
 z=min(v.co.z+c.location.z for v in c.data.vertices[j*192:(j+1)*192])
 zones.append([x,z+.035,-y])
(P/'flame.json').write_text(json.dumps(zones))
p=Part('Sparks',(24,24,0),'CH1_Paint',6)
for j in range(36):
 x,z,y=zones[j%6]
 q=V((x+u(-1.51,1.51),-y+u(-1.3,1.3),z+u(.15,1.36)));a=u(0,1);w=u(.027,.057)
 def spark(t,a=a,j=j):
  f=(a+(2+j%3)*t/tau)%1
  if f>.82:
   k=(1-f)/.18
   return (3*k,0,6*k,0,0,0,.0001)
  f=f/.82
  return (3*f+.36*sin(10*f),.32*sin(16*f),6*f,.2,.5*sin(18*f),0,max(.0001,min(1,8*f,8*(1-f))))
 k=p.bone('Ember%02d'%j,q,spark)
 for _ in range(2):
  d=q+V((u(-.54,.54),0,u(-.31,.31)))
  p.poly([d+V(v)*w for v in [(-1,0,0),(0,0,-2),(1,0,0),(.5,0,2.6)]],palette(rng.choice([63,33,31])),[{k:1}]*4)
p.export()
for k in ('C1_Loess','C1_Ridge','C1_Terraces','C1_Hamlet'):
 src[k].hide_set(False);src[k].hide_render=False
sc.frame_set(1);sc.frame_end=192
for img in bpy.data.images:
 if img.users and img.source=='FILE' and not img.packed_file and img.size[0]:img.pack()
for ob in sc.objects:ob['gw_skip']=True
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Wind5.blend'),compress=True)
