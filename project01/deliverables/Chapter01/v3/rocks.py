def stream(x):return -32+2.6*sin(x*.13)+.12*(x-33)
def grad(x,y):return .52-.51*min(1,max(0,(5.5-abs(y-stream(x)))/2.8))
def reef(x,y,z,s,d,h,yaw=0,cover=True,steps=9):
 t=2*pi/steps
 initial=[u(.79,1.15) for _ in range(steps)]
 slope=u(-.25,.28);shift=u(-.34,.25)
 rings=[];offs=u(-.16,.16)
 for r,(w,high) in enumerate([(.67,-.37),(1,.17),(.91,.63),(.68,.92),(.35,1)]):
  ring=[]
  for i in range(steps):
   a=t*i+offs+u(-.065,.065)
   c=initial[i]*w*u(.91,1.11);dx=c*cos(a)+shift*high;dy=c*sin(a)
   ht=h*(high+dx*slope+u(-.105,.105)*(1-r*.17))
   q=V((s*dx,d*dy,ht))
   ring.append(V((x,y,z))+Matrix.Rotation(yaw,3,Z)@q)
  rings.append(ring)
 for j in range(4):
  for i in range(steps):
   l=(i+1)%steps
   pts=[rings[j][i],rings[j][l],rings[j+1][l],rings[j+1][i]]
   k=moss if cover and (j==3 or (j==2 and sin((i+offs)*t)>-.51 and u(0,1)<.87)) else stone
   if j<3:
    a=.81*(i%3)/3+.063;b=.15+j*.21;delta=.26
    st=[(a,b),(a+delta,b),(a+delta,b+.21),(a,b+.21)]
   else:st=[(.5+.27*(p.x-x)/s,.5+.32*(p.y-y)/d) for p in pts]
   quad(pts,k,st,True)
 poly(rings[-1],moss if cover else stone,[(.5+.27*(p.x-x)/s,.5+.32*(p.y-y)/d) for p in rings[-1]],True)
 poly(rings[0][::-1],stone)
def clear_parts(o,condition):
 bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if condition(v.co+o.location)],context='VERTS')
 bm.to_mesh(o.data);bm.free();o.data.update()
clear_parts(old['C1_GrassS'],lambda p:p.x>5 and p.y< -17.6)
clear_parts(old['C1_GrassN'],lambda p:p.x< -21 and p.y<24.1)
remove('C1_Stream')
for x in range(10,71):
 for j in range(-5,5):
  def point(t,r):return V((t,stream(t)+r,.205+.029*sin(t*1.51+r*2)))
  quad([point(x,j),point(x+1,j),point(x+1,j+1),point(x,j+1)],water,shade=True)
for _ in range(290):
 x=u(11,67);y=stream(x)+u(-4.15,4.15);q=V((x,y,.243))
 l=u(.18,1.18);width=u(.006,.026)
 quad([q,q+l*V((.44,0,.004))-Y*width,q+l*X+Y*u(-.04,.06),q+.38*l*X+Y*width],foam)
flush('V3_Rill',(34,-32,0))
for j in [-1,1]:
 for _ in range(55):
  x=u(10,61);y=stream(x)+j*u(3.1,5.18)
  size=u(.22,1.17)
  reef(x,y,grad(x,y)-.14,size*1.3,size*.77,size*u(.58,1.21),u(-.6,.6),u(0,1)<.51,6)
for _ in range(13):
 x=u(7,12);y=stream(x)+u(-4.3,4.5);r=u(1.3,2.47)
 reef(x,y,.05,r*1.35,r*.97,r*.9,u(-.54,.49),True,8)
flush('V3_Shore',(34,-32,0))
for dx,dy,s,d,h,rot in [(-3.56,1.18,2.5,1.64,2.24,.33),(-1.2,.3,2.45,1.38,3.24,-.27),(1.06,-.19,1.82,1.5,2.21,.28),(2.98,.2,1.28,.9,1.18,-.48),(-2.03,-1.08,1.71,1.24,1.21,.17),(1.13,-1.31,1.19,1.05,.93,-.63),(4.44,.48,1.46,.8,1.26,.18)]:
 x=27+dx;y=stream(x)+3.58+dy
 reef(x,y,.09,s,d,h,rot,True,12)
for j in range(18):
 x=u(20,33);y=stream(x)+u(1.19,3.1);size=u(.13,.66)
 reef(x,y,.13,size*1.25,size*.78,.83*size,u(-1,1),j%3==0,7)
flush('V3_MossStones',(27,stream(27)+3.58,0))
def reed(x,y,z,k,a):
 e=V((cos(a),sin(a),0));base=V((x,y,z))+.17*k*e
 for j in range(2):
  q=base+Z*(.47*k*j)+X*(.06*k*j*j);r=base+Z*(.47*k*(j+1))+X*(.06*k*(j+1)**2)
  quad([q-e*.5*k,q+e*.5*k,r+e*.5*k,r-e*.5*k],grass,[(0,j/2),(1,j/2),(1,j/2+.5),(0,j/2+.5)],True)
for _ in range(180):
 x=u(5,62);y=stream(x)+u(4.6,8.8)
 if y>-20.1:continue
 h=u(.83,2.27)
 for a in [-.57,.6]:reed(x,y,grad(x,y)-.09,h*u(.81,1.23),a+u(-.29,.29))
for _ in range(97):
 x=u(6,61);y=stream(x)-u(4.5,6.3)
 reed(x,y,.36,u(.72,1.66),u(-.75,.75))
for _ in range(132):
 x=u(-56,-19);y=u(19.1,23.4)
 reed(x,y,-.1+max(0,(y-21)*.38),u(1.01,2.09),u(-.58,.58))
flush('V3_Reeds',(10,-5,0))
for j in range(19):
 x=u(-54,-40);y=u(19.34,22.6);r=u(.39,1.61)
 reef(x,y,0,1.3*r,.82*r,.87*r,u(-1,1),j%3!=0,7)
flush('V3_RootRocks',(-46,21,0))
