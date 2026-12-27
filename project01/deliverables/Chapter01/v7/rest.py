p=Part('Vanguard',(-26,-20,0),'CH1_Paint',6)
waves=[fly(p,i,x,w) for i,(x,w) in enumerate([(-53.2,7.2),(-56,5)])]
def red(f,pts,uv,m):
 i=f.vertices[0]//1872
 return uv,[waves[i](q) for q in pts] if i<2 else still(pts)
p.copy('C1_Drum',red)

meadow('C1_GrassS',6,False)
p.copy('C1_Drift',lambda f,q,u,m:(u,still(q)))
p.copy('C1_Flanks',lambda f,q,u,m:(u,still(q)))
for j in range(42):
 x=u(-55,-41);y=u(18.42,21.45);h=u(10,15.8);a=(j+u(.08,.92))/42;w=u(.25,.42)
 q=V((x,y,h));travel=u(10,15.7)
 def flutter(t,a=a,h=h,D=travel,j=j):
  f=(a+t/tau*(1+j%2))%1
  if f>.82:
   k=(f-.82)/.18
   return (D*(1-k),0,-(h+.91)*(1-k),0,0,0,.001)
  f=f/.82;r=tau*f
  return (D*f+sin(2*r)*1.4,sin(3*r)*.58,-(h+.91)*f+.61*sin(4*r),.41+.66*cos(5*r),sin(3*r)*.88,sin(3*r)*1.6,max(.001,min(1,9*f,11*(1-f))))
 k=p.bone('Leaf%02d'%j,q,flutter)
 for side in [-1,1]:
  pts=[q+V(d)*w for d in [(-1.62,0,0),(-.41,side*.88,.22),(.51,side*.61,.19),(1.48,0,.07)]]
  p.poly(pts,palette(([30,32,39,37,31,40][j%6] if side==1 else [31,33,40,38,32,41][j%6])),[{k:1}]*4)
p.export()
# Drive the two tree layers with an identical wind field.
def woodwind(part,index,x,y):
 keys=[]
 for j in range(5):
  for k in range(4):
   a=x-10+5*j;z=k*6+3;w=((z-3)/17)**1.21
   def sway(t,w=w,a=a):
    return (w*(.81*sin(2*t-.108*a)+.58*sin(3*t-.22*a+.12*y)+.19*cos(6*t-.55*a)),w*.41*cos(3*t-.24*a),w*(.39*sin(3*t-.35*a)+.16*sin(6*t-.46*a)))
   keys.append(root if k==0 else part.bone('Branch%d_%d_%d'%(index,j,k),(a,y,z),sway))
 def bind(q):
  a=sat((q.x-x+10)/20)*4;b=sat((q.z-3)/18)*3;j=min(int(a),3);k=min(int(b),2)
  ws={}
  for u,g in [(j,1-a+j),(j+1,a-j)]:
   for v,h in [(k,1-b+k),(k+1,b-k)]:
    name=keys[u*4+v];ws[name]=ws.get(name,0)+g*h
  return {k:w for k,w in ws.items() if w>1e-6}
 return bind
for leaves in (True,False):
 p=Part('Canopy' if leaves else 'Boughs',(-51,24,0),'Persimmon' if leaves else 'AutumnAtlas',8 if leaves else 1)
 for i,key in enumerate(['V3_Persimmon','V3_Companion']):
  bind=woodwind(p,i,*src[key].location[:2])
  def tree(f,q,u,m):
   if m.startswith('秋叶')!=leaves:return
   if m=='熟柿':u=[(.82,.25)]*len(q)
   if m=='花萼':u=[(.5,.23)]*len(q)
   return u,[bind(v) for v in q]
  p.copy(key,tree)
 p.export()
p=Part('Rushes',(8,-7,0),'Reeds',8)
for j,x in enumerate(range(-60,69,4)):
 def wave(t,x=x):
  w=.56*sin(4*t-.34*x)+.22*sin(6*t-.55*x)+.19*sin(2*t-.13*x)
  return (w,.11*sin(4*t-.31*x),-.34*w*w)
 p.bone('Reed%02d'%j,(x,21 if x<0 else -30,0),wave)
def reed(f,pts,uv,m):
 x=sum(q.x for q in pts)/len(pts);j=max(0,min(32,round((x+60)/4)))
 for v,(a,b) in zip(pts,uv):v.z+=b*.46
 return uv,[blend(root,'Reed%02d'%j,b**1.58) for a,b in uv]
p.copy('V3_Reeds',reed);p.export()
p=Part('Ripples',(34,-32,0),'CH1_Paint',6)
def stream(x):return -32+2.6*sin(x*.13)+.12*(x-33)
def water(f,q,u,m):
 if f.material_index:return
 x=sum(v.x for v in q)/len(q);v=sum(v.y for v in q)/len(q)-stream(x)
 return palette(49 if abs(v)<3 else 48),still(q)
p.copy('V3_Rill',water)
for j in range(40):
 x=u(12,55);d=u(-3.1,3.1);a=j/40;y=stream(x)+d;v=u(3.1,5.1)
 q=V((x,y,.318))
 def current(t,a=a,x=x,y=y,d=d,v=v,j=j):
  s=(a+(2+j%2)*t/tau)%1
  b=s/.81 if s<=.81 else (1-s)/.19
  return (v*b,stream(x+v*b)-y+d+.12*sin(2*tau*b),.022*sin(2*tau*b),0,0,.14*cos(2*tau*b),.001 if s>.81 else max(.001,min(1,5*b,6*(1-b))))
 k=p.bone('Wave%02d'%j,q,current)
 for l in range(3):
  x0=u(-1.14,1.14);y0=u(-.61,.61)
  o=q+V((x0,y0,.009*l));w=u(.046,.145);size=u(.43,1.42)
  pts=[o+V((s*size,r*w+s*.14,0)) for s,r in [(-1,0),(-.2,-1),(1,0),(.17,1)]]
  p.poly(pts,palette([50,51,52,53][(j+l)%4]),[{k:1}]*4)
p.export()
sc.frame_set(1);sc.frame_end=192
for img in bpy.data.images:
 if img.users and img.source=='FILE' and not img.packed_file and img.size[0]:img.pack()
for ob in sc.objects:ob['gw_skip']=True
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Wind7.blend'),compress=True)
