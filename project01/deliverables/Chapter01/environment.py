from geometry import *
import geometry as geo
# Ground, creek and distant hills
n=144
for j in range(-72,73):
 for i in range(-72,73):
  geo.verts.append((i,j,H(i,j)))
for j in range(n):
 for i in range(n):
  k=i+j*145;geo.faces.append((k,k+1,k+146,k+145))
field=finish('C1_Loess','01 · 黄土地',land,G)
for f in field.data.polygons:f.use_smooth=True
for i in range(10,71):
 for j in range(-5,5):
  def q(t,r):return (t,stream(t)+r,-.34+.042*sin(t*1.5+r*2))
  face([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],49 if abs(j)<3 else 48)
for i in range(460):
 x=u(12,64);y=stream(x)+u(-4,4)
 face([(x,y,-.28),(x+u(.36,1.9),y+.08,-.28),(x+.3,y+u(.12,.25),-.28)],pick([50,51,52,53]))
for i in range(200):
 x=u(9,63);y=stream(x)+pick([-1,1])*u(2.5,5.8);s=u(.22,1.73)
 lump((x,y,H(x,y)+.22*s),(s,s*u(.66,1.07),s*u(.57,1.04)),pick([8,9,10,11,12,54]),.27)
for _ in range(44):
 x=u(6,12);y=stream(x)+u(-4.7,4.7);s=u(1.1,2.9)
 lump((x,y,.28),(s,s*.89,s*u(.58,1.18)),pick([9,10,11,12,54]))
finish('C1_Stream','02 · 暮色溪岸',land)
def tuft(x,y,z,h,gold=True):
 for _ in range(5):
  a=u(0,6.28);w=h*u(.039,.096);b=u(.47,1.14)*h
  dx=cos(a)*w;dy=sin(a)*w
  base=V((x+u(-.3,.3)*h,y+u(-.3,.3)*h,z-.04))
  tip=base+V((b*(.29-sin(a)*.64),b*.58*cos(a),b))
  side=V((dx,dy,0));col=pick([22,23,24,24,25,26] if gold else [19,20,21,22,23])
  face([base-side,base+side,tip],col);face([base+side,base-side,tip],col)
  if gold and u(0,1)<.16 and h>.7:rod(tip,tip+V((.27*h,0,.35*h)),h*.055,pick([25,26,27]),.01,3)
for sign in [-1,1]:
 for _ in range(145):
  x=u(-61,61);y=sign*u(20.8,25.8)
  if sign<0 and x>7 and abs(y-stream(x))<5:continue
  for j in range(8):
   tx=x+u(-1.3,1.3);ty=y+u(-1.2,1.2)
   tuft(tx,ty,H(tx,ty),u(.87,2.18),True)
 for _ in range(1850):
  x=u(-60,60);y=sign*u(18,39)
  if x>7 and abs(y-stream(x))<4:continue
  if sign==1 and y>27 and x<-11:continue
  if abs(y)<20 and abs(x)<48:continue
  tuft(x,y,H(x,y),u(.28,1.65),u(0,1)<.71)
 for _ in range(280):
  x=u(-62,62);y=sign*u(20,39)
  if x>7 and abs(y-stream(x))<4.5:continue
  k=u(.14,1.2)
  lump((x,y,H(x,y)),(k,k*.8,k*.68),pick([9,10,11,12,13]))
 finish('C1_Grass'+('N' if sign>0 else 'S'),'秋芒 · '+('北坡' if sign>0 else '南岸'),wild)
for i in range(1000):
 x=u(-57,57);y=u(-20,20)
 if abs(x)<47 and abs(y)<17:
  if i%3:continue
  h=u(.09,.27)
 else:h=u(.24,.59)
 if i%3:tuft(x,y,H(x,y),h,False)
 else:
  for k in range(4):
   a=x+u(-.8,.8);b=y+u(-.6,.6)
   lump((a,b,H(a,b)),(h*.45,h*.33,h*.17),pick([5,6,7,13,14]))
for k in range(390):
 x=u(-57,-13);y=u(12,26);z=H(x,y)+.04
 if y<18 and x>-32:continue
 face([(x,y,z),(x+.34,y+.09,z+.02),(x+.26,y+.2,z+.12)],pick([29,30,31,32,44]))
finish('C1_Drift','碎石与落叶',land)
def pine(x,y,s):
 z=H(x,y)-.37
 rod((x,y,z),(x+.7,y,z+s),s*.051,2,.08)
 for j in range(4):
  a=j*2.4;h=z+s*(.36+.17*j)
  q=V((x+cos(a)*s*.25,y+sin(a)*s*.19,h))
  rod((x+.33,y,h-.12*s),q,s*.033,2,s*.017)
  for _ in range(6):
   size=s*u(.11,.23);p=q+V((u(-.15,.15)*s,u(-.14,.14)*s,u(.03,.12)*s))
   lump(p,(size,size*.82,size*.62),pick([16,17,17,18,18,19]))
for i in range(30):
 x=u(-66,63);y=u(37,56)
 pine(x,y,u(5,13))
for i in range(55):
 x=u(-68,68);y=u(42,62);s=u(4,13)
 lump((x,y,H(x,y)),(s,s*.77,s*1.4),pick([8,9,10,17,54,55]))
finish('C1_Ridge','远岭与松林',wild)
for j in range(3):
 y=24+j*5.25
 for i in range(23):
  x=-60+2.15*i+j*2;v=y+1.5*sin(x*.23+j*.35);z=H(x,v)+.25
  for l in range(2):
   lump((x,v,z+l*.73),(1.45,1.2,.82),pick([9,10,11,12,13]))
  for a in range(11):
   xx=x+u(-1,1);yy=v+u(.25,5)
   tuft(xx,yy,max(z+1.09,H(xx,yy)),u(.88,1.75))
  box((x,v+2.5,z-.18),(2.3,5,2.45),pick([22,23,24]),.04)
finish('C1_Terraces','层田与垒石',wild)
def autumn(x,y,s):
 z=H(x,y)-.55
 p=V((x,y,z));q=p+V((-.14*s,0,.32*s));r=q+V((.08*s,0,.23*s))
 rod(p,q,s*.114,[1,2,2,3],s*.077,9);rod(q,r,s*.081,[1,2,2,3],s*.052)
 for i in range(8):
  a=2.4*i
  root=p+V((s*.26*cos(a),s*.24*sin(a),.34))
  rod(p+V((0,0,2)),root,s*.066,2,.12)
  start=q if i%3==0 else r
  mid=start+V((s*.29*cos(a),s*.25*sin(a),u(.07,.22)*s))
  end=mid+V((s*.18*cos(a-.6),s*.15*sin(a-.6),u(.13,.31)*s))
  rod(start,mid,s*.044,[1,2,2,3],s*.023)
  rod(mid,end,s*.028,2,s*.013)
  for j in range(4):
   pt=end+V((s*u(-.17,.17),s*u(-.15,.15),s*u(-.1,.16)))
   rod(mid,pt,s*.016,2,.055,5)
   k=u(.093,.185)*s
   lump(pt,(k*1.27,k,k*.78),pick([28,29,30,45]))
   for b in range(9):
    p2=pt+V((u(-k,k),u(-k,k),u(-.36,.88)*k))
    lump(p2,(k*.54,k*.45,k*.41),pick([29,30,30,31,32,44]) if p2.z>pt.z else pick([28,29,30]))
   if j%2:
    for a2 in range(5):lump(pt+V((u(-k,k),u(-k,k),-.68*k)),(.24,.24,.27),32)
autumn(-46,23,15);autumn(-57,26,10)
finish('C1_Autumn','丹柿古树',wild)
for x,y,s in [(-58,10,9),(-54,-14,9),(-50,-23,7),(56,14,10),(59,-12,8),(53,-23,7),(-19,30,10),(-12,35,8)]:
 pine(x,y,s)
 for j in range(9):
  a=x+u(-4,4);b=y+u(-3,3);k=u(.6,2.2)
  lump((a,b,H(a,b)),(k,k*.9,k*.86),pick([9,10,11,12]))
finish('C1_Flanks','侧翼山石',wild)
