from pathlib import Path
exec((Path(__file__).parent/'base.py').read_text(encoding='utf8'))
rng=random.Random(917);u=rng.uniform
p=Part('Hamlet',(25,35.4894,0),'Fort')
def col(k):return (.75+(k%8+.5)/32,(k//8+.5)/16)
def tex(k,a,b):
 if type(k)==int:return col(k)
 i,j={'roof':(2,1),'elm':(1,1),'rock':(0,0),'moss':(1,0),'bark':(0,1),'straw':(2,0)}[k]
 return ((i+.015+.97*a)/4,(j+.018+.964*b)/2)
def face(v,k,st=None,reverse=False,smooth=False):
 if st is None:st=[(0,0),(1,0),(1,1),(0,1)]
 t=[tex(k,*a) for a in st]
 if reverse:v=v[::-1];t=t[::-1]
 p.poly(v,t,still(v),smooth)
def cuboid(o,d,k,angle=0):
 x,y,z=o;w,b,h=[v*.5 for v in d]
 vs=[(x+i*cos(angle)+j*sin(angle),y+r,z-i*sin(angle)+j*cos(angle)) for j in [-h,h] for i,r in [(-w,-b),(w,-b),(w,b),(-w,b)]]
 for ix in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:
  c=u(.01,.4);f=u(.02,.5)
  uv=[(c,f),(c+.57,f),(c+.57,f+.45),(c,f+.45)]
  if h>w:uv=uv[1:]+uv[:1]
  face([vs[i] for i in ix],k,uv)
def ridge(a,b,r,k,n=6):
 a=V(a);b=V(b);v=(b-a).normalized()
 e=v.orthogonal().normalized();f=v.cross(e)
 ring=[r*(e*cos(tau*i/n)+f*sin(tau*i/n)) for i in range(n)]
 for i in range(n):face([a+ring[i-1],a+ring[i],b+ring[i],b+ring[i-1]],k,[(0,.15),(0,.3),(.9,.3),(.9,.15)],smooth=True)
 for center,sg in [(a,True),(b,False)]:
  face([center+t for t in ring],k,[(.5,.5)]*n,sg)
def house(x,y,z,index):
 def box(a,b,c,w,d,h,k,angle=0):cuboid((x+a,y+b,z+c),(w,d,h),k,angle)
 # Stone footings and deep wooden frame.
 box(0,0,-.38,8,5.5,5.8,'rock')
 for i in range(11):
  box((i-5)*.74,-2.785,-.59,.733,.28,u(.8,1.14),'moss' if (i+index)%5==0 else 'rock')
 for a in [-3.9,-1.28,1.28,3.9]:
  box(a,-2.87,.99,.23,.31,3.96,'elm')
  box(a,-2.88,-.34,.38,.39,.51,'rock')
 for h,w in [(-.13,.19),(2.19,.23),(2.52,.27)]:
  box(0,-2.85,h,8.57,.34,w,'elm')
 for side in [-1,1]:
  for b in [-2.75,0,2.63]:box(side*4,b,1.1,.21,.2,3.6,'elm')
  for t in range(6):
   b=-2.2+t*.88
   box(side*4.015,b,.88,.085,.81,2.44,'elm')
  box(side*4.1,0,1.94,.21,5.53,.16,2)
  a=side*2.57
  box(a,-2.81,1.12,2.24,.115,1.89,1)
  box(a,-2.9,1.18,1.82,.085,1.32,[6,39,5,7][(index+side)%4])
  for j in [-1,1]:box(a+j*.995,-2.985,1.17,.145,.12,1.58,'elm')
  for j in range(-3,4):box(a+j*.248,-2.99,1.17,.054,.1,1.4,2)
  for j in [-1,0,1]:box(a,-3,.99+j*.415,1.89,.09,.054,2)
  for h in [.42,1.89]:box(a,-2.99,h,2.28,.26,.156,'elm')
  if (index+side)%3==0:box(a,-3.09,.97,2.3,.12,.23,'bark',side*.29)
 # Paired planked doors and a short awning.
 box(0,-2.84,.5,2.29,.19,3.2,1)
 for i in range(8):box((i-3.5)*.26,-2.968,.51,.248,.1,2.85,'elm')
 for sign in [-1,1]:
  for h in [-.46,1.43]:box(sign*.53,-3.045,h,.98,.094,.11,1)
  box(sign*.15,-3.061,.72,.11,.09,.23,6)
 for h,b,w in [(-.82,-3.09,2.51),(-1.10,-3.54,2.96)]:box(0,b,h,w,.93,.32,'rock')
 for i in range(-4,5):box(i*.93,-2.79,2.37,.14,1.45,.21,'elm')
 # Lifted eaves on the same footprint, keeping the north-east fire at the roof edge.
 def tile(a,b,s):return V((x+4.75*a,y+s*3.5*b,z+2.68+2.45*((1-b)**1.67+.21*a**4)))
 for s in [-1,1]:
  for i in range(20):
   a=(i-10)/10;c=a+.1
   for j in range(5):
    lo=j/5;hi=(j+1)/5
    st=[((i%10)/10,1-lo),((i%10+1)/10,1-lo),((i%10+1)/10,1-hi),((i%10)/10,1-hi)]
    face([tile(a,lo,s),tile(c,lo,s),tile(c,hi,s),tile(a,hi,s)],'roof',st,s==-1,True)
   e=tile(a,1,s);f=tile(c,1,s)
   face([e,f,f-V((0,0,.21)),e-V((0,0,.21))],'elm',reverse=s<0)
   if s<0:
    r=(e+f)*.5
    ridge(r-V((0,-.13,.065)),r+V((0,-.145,-.065)),.106,9,5)
  for a in [-1,1]:
   for j in range(5):ridge(tile(a,j/5,s),tile(a,(j+1)/5,s),.128,8,5)
 for j in range(10):ridge(tile(j*.2-1,0,1),tile((j+1)*.2-1,0,1),.216,9,6)
 for sign in [-1,1]:
  a=tile(sign,0,1)
  ridge(a,a+V((sign*.37,0,.42)),.176,8)
  ridge(a+V((0,0,-.07)),a+V((0,0,.24)),.117,6)
 # Bed of split logs and a broken slat leaning against the yard wall.
 if index in (0,3,5):
  for j in range(3):box(3.23,-3.12-j*.36,-.51,.96,.28,.27,'bark')
  box(3.36,-3.29,-.28,.97,.32,.24,'bark')
for i,(x,y) in enumerate([(14,35),(24,32),(34,38),(44,32),(53,34),(-3,39)]):
 n=y-21;z=(min(n*.39,6)+.30*n*sin(x*.13+y*.07)*.34+max(0,n-18)*.48+max(0,abs(x)-51)*.25)*(1+.16*sin(.31*x+.4*y)+.066*cos(.62*y-.56*x))
 house(x,y,z,i)
p.export()
