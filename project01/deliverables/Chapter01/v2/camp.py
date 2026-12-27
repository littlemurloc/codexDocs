from environment import *
def banner(x,y,h,w,red=False):
 z=H(x,y)
 rod((x,y,z-1),(x,y,z+h),.15,[2,3,4],.11)
 rod((x,y,z+h),(x,y,z+h+1),.29,14,.01)
 for dz in [.15,.55,w*.64]:rod((x,y,z+h-dz),(x,y,z+h-dz+.14),.19,6)
 def flag(i,j):
  a=i/30;b=j/20
  return (x+w*a*(1-(.27*abs(sin(j*1.75))+.12*sin(6*b))*a**6),y+w*.11*sin(7*a+2*b)*a,z+h-.18+w*(-b*.65+a*(.1*sin(a*8+b)+.05)))
 for i in range(0,30,2):
  for j in range(0,20,2):
   if i>23 and j in [2,8,14,18]:continue
   c=(36 if red else 41)
   if j in [0,18] or i==0:c=35 if red else 39
   if j==2 or j==16:c=37 if red else 40
   points=[flag(i,j),flag(i+2,j),flag(i+2,j+2),flag(i,j+2)]
   face(points[::-1],c);face(points,c)
 def uvflag(i,j):return V(flag(i,j))+V((0,-.12,0))
 for j in range(32):
  a=j*pi/16;b=(j+1)*pi/16
  for r1,r2 in [(.01,3.96),(4.6,5.16)]:
   pts=[uvflag(9+r*cos(t),10+r*sin(t)) for r,t in [(r1,a),(r2,a),(r2,b),(r1,b)]]
   face(pts,26 if red else 3);face(pts[::-1],26 if red else 3)
  if j%2==0:
   pts=[uvflag(9+r*cos(t),10+r*sin(t)) for r,t in [(5.45,a),(6.66,(a+b)/2),(5.45,b)]]
   face(pts,39 if red else 3);face(pts[::-1],39 if red else 3)
 for b in [0,1]:
  for i in range(14):
   def q(t,k):return (x+w*t/11,y+.5*sin(.62*t+b)+.14*b,z+h-.4-.4*b-.13*t+.58*sin(.72*t+b)+k)
   face([q(i,0),q(i+1,0),q(i+1,.32),q(i,.32)],37 if red else 40)
def roof(x,y,z,w,d,h):
 for side in [-1,1]:
  for i in range(18):
   def tile(t,v):
    return V((x+w*(t/18-.5),y+side*d*v*.5,z+h*((1-v)**1.67+.21*((t-9)/9)**4)))
   for t in (0,.5):
    pts=[tile(i,t),tile(i+1,t),tile(i+1,t+.5),tile(i,t+.5)]
    face(pts if side>0 else pts[::-1],pick([8,9,10,46]))
    rod(pts[0],pts[3],.073,10,None,4)
   rod(tile(i,1),tile(i+1,1),.15,2,None,4)
   if i%3==0:
    end=tile(i,1)
    rod(end-V((0,0,.58)),end,.13,5,None,4)
  rod((x-w*.5,y+side*d*.5,z),(x+w*.5,y+side*d*.5,z),.22,3)
 rod((x-w*.56,y,z+h+.25),(x+w*.56,y,z+h+.25),.29,1)
def tower(x,y,s):
 z=H(x,y);floor=z+6*s
 for i in [-1,1]:
  for j in [-1,1]:
   a=x+i*s*2.3;b=y+j*s*2
   rod((a,b,z-2.1),(a,b,floor+3.7*s),.28,[2,3,4],.23)
   rod((a,b,z+.14),(a-4.6*s*i,b,floor),.19,3)
   rod((a,b,z+.14),(a,b-4*s*j,floor),.17,3)
   for k in [.24,.67,1.15,3.45]:
    rod((a,b,floor+k*s),(a-i*4.6*s,b,floor+k*s),.12,4)
    rod((a,b,floor+k*s),(a,b-4*j*s,floor+k*s),.12,3)
   for k in [-.45,1.3,3.1]:rod((a,b,floor+k*s),(a,b,floor+k*s+.3),.32,6)
 for i in range(14):box((x+(i-6.5)*s*.39,y,floor),(s*.38,5*s,.3),pick([3,4,5]))
 roof(x,y,floor+s*3.58,7.15*s,6.5*s,2*s)
for x in range(-10,61):
 y=23.2+1.6*cos(x*.24)
 if 16<=x<=22:continue
 z=H(x,y);k=u(2.2,4.4) if x>7 else u(.8,2.2)
 if x>=8:
  box((x,y,z+.12),(1.14,1.8,3.1),pick([5,12,13,56]))
  for i in range(2):
   p=V((x+.46*i,y-.74,z-.61));q=p+V((u(-.34,.34),u(-.46,.46),k+1.2))
   rod(p,q,.264,pick([1,2,3,4]));rod(q,q+V((.01,0,u(.51,1.03))),.27,5,.012)
  if x%3==0:
   for h in [1.6,1.84,2.22]:box((x,y-1.36,z+h),(.19,.19,.32),6)
  for h in [1.7,2.3]:box((x,y-1.16,z+h),(1.18,.25,.21),2)
 else:
  for j in range(3):
   lump((x,y,z+.53*j),(.81,.81,.51),pick([9,10,11,12]))
for x in [16,18,21,23,25,42]:
 y=23;z=H(x,y)
 for _ in range(8):
  rod((x+u(-2,2),y+u(-1,1),z),(x+u(-2,2),y+u(-2,2),z+u(.3,2.2)),.18,1)
finish('C1_Stockade','断垣与木栅',fort)
tower(34,25,1.23);tower(8,30,.8)
finish('C1_Beacons','烽候望楼',fort)
for x,y in [(14,35),(24,32),(34,38),(44,32),(53,34),(-3,39)]:
 z=H(x,y)
 box((x,y,z-.2),(8,5.5,6),12)
 for k in [-3.6,-1.1,1.1,3.6]:box((x+k,y-2.8,z+1.2),(.32,.23,3.3),2)
 for side in [-1,1]:
  box((x+side*2.42,y-2.86,z+1.4),(1.94,.19,1.65),2)
  for off in [-.56,-.2,.2,.56]:box((x+side*2.42+off,y-2.98,z+1.4),(.22,.06,1.35),pick([5,6,7,39]))
 box((x,y-2.8,z+1),(2,.21,3.4),1);roof(x,y,z+2.68,9.5,7,2.45)
finish('C1_Hamlet','残村瓦舍',fort)
for x,y,h,w in [(39,22,15,10.5),(24,22,8,5.6),(3,24,7,5),(-6,23,4.5,3.1),(49,23,9,6)]:banner(x,y,h,w)
finish('C1_Rebels','黄巾军 · 风旗',fort)
for x,y in [(16,23),(20,25),(24,24),(44,31),(14,31),(26,34)]:
 z=H(x,y)
 for j in range(12):
  a=x+u(-1.8,1.8);b=y+u(-1.4,1.4);h=u(.78,3.06)
  base=V((a,b,z));s=V((.22*h,0,0));q=base+V((.29*h,0,h))
  mid=base+V((u(-.17,.21)*h,0,.54*h))
  face([base-s,base+s,mid+s*.54,mid-s*.54],pick([30,31,62]))
  face([mid-s*.54,mid+s*.54,q],pick([31,62]))
  o=base-V((0,.04,0))
  face([o-s*.63,o+s*.63,mid+V((.11,-.08,.09))],63)
 for _ in range(24):
  p=V((x+u(-2,2),y+u(-2,2),z+u(1,6)))
  face([p,p+V((.092,0,0)),p+V((.16,0,.25))],63)
finish('C1_Cinders','未熄余火',fort)
banner(-53.2,-28,11,7.2,True);banner(-56,-23,9,5,True)
def wheel(p,k):
 a=V(p);ring=[a+V((cos(i*pi/12)*k,0,sin(i*pi/12)*k)) for i in range(24)]
 for i,q in enumerate(ring):
  rod(q,ring[i-1],.26,[2,3,4])
  if i%2==0:rod(a,q,.11,4)
 rod(a-V((0,.5,0)),a+V((0,.48,0)),.43,2)
wheel((-34,-27,2.87),2.9)
for i in range(10):
 x=-28+u(-4,6);y=-29+u(-1,3)
 a=V((x,y,H(x,y)-.7));b=a+V((u(1.5,4),u(-.7,.5),u(3.4,7)))
 rod(a,b,.088,2)
 rod(b,b+(b-a).normalized(),.23,55,.015,4)
for i in [-1,1]:
 rod((-42+i*2.6,-25,0),(-42+i*2.6,-25,6),.24,3)
 rod((-42+i*2.6,-27,.5),(-42+i*2.6,-25,4.2),.21,3)
rod((-45,-25,3.65),(-39,-25,3.65),.21,2)
rod((-42,-26,3.65),(-42,-24,3.65),2.24,[35,36,36,35],None,24)
for i in [-1,1]:
 rod((-42,-25+i,3.65),(-42,-25+i*1.05,3.65),2.09,15,None,28)
 for j in range(24):lump((-42+1.92*cos(j*pi/12),-25+i*1.06,3.65+1.92*sin(j*pi/12)),(.11,.105,.11),4)
finish('C1_Drum','汉军 · 战鼓与断车',fore)
