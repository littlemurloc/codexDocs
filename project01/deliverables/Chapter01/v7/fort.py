from pathlib import Path
exec((Path(__file__).parent/'base.py').read_text(encoding='utf8'))
rng=random.Random(743);u=rng.uniform
def fly(group,i,x0,w):
 chain=[root]
 for k in range(1,8):
  a=k*.19;ph=x0*.19-a*6.4
  def move(t,a=a,ph=ph):
   return (-w*.03*a*(cos(4*t+ph)+cos(t-x0*.07)),w*a**1.4*(.094*sin(4*t+ph)+.024*cos(7*t+ph*1.46)),w*a**1.33*(.072*cos(4*t+ph-.7)+.026*sin(7*t+ph*1.46)+.059*sin(t-x0*.07)))
  chain.append(group.bone('Fly%d_%d'%(i,k),(x0+a*w,group.pos.y,8),move))
 return lambda q:line(chain,(q.x-x0)/w/1.33) if q.x-x0>.31 else {root:1}
p=Part('Fort',(26,22,0),'Fort',6)
waves=[fly(p,i,x,w) for i,(x,w) in enumerate([(39,10.5),(24,5.6),(3,5),(-6,3.1),(49,6)])]
def gold(f,pts,uv,m):
 i=int(f.index*5/len(src['V3_SunBanners'].data.polygons))
 if m=='墨棕':uv=[(.115,.683)]*len(pts)
 if m=='旧铜':uv=[(.55,.73)]*len(pts)
 return [(a*.75,b) for a,b in uv],[waves[i](q) for q in pts]
p.copy('V3_SunBanners',gold)
def tile(uv):return [(.75+a*.25,b*.5) for a,b in uv]
def paint(n):return tile(palette(n))
# Fire beds occupy the breach and the foreground edge of the palisade.
beds=[(15.9,21.1,.13,4.3),(20.2,21.7,.36,5.35),(24.4,21.25,.19,3.55),(43,22,.43,3.45),(13.5,29,2.6,5.6),(26.8,32,4.8,5.1)]
for j,(x,y,z,h) in enumerate(beds):
 for l in range(4):
  q=V((x+(l-1.5)*.96,y+u(-.45,.45),z-.24));w=h*u(.101,.16);height=h*u(.6,1.09)
  a=u(0,tau);f=10+(j*3+l)%7
  def flicker(t,a=a,f=f,h=height):
   return (h*(.11*sin(f*t+a)+.062*cos((f+4)*t-a)+.07*sin(3*t)),.21*cos(4*t+a),h*(.19*cos((f-3)*t+a)+.12*sin(7*t-a)))
  if l%2==0:k=p.bone('Flame_%d_%d'%(j,l),q+V((0,0,height)),flicker)
  for layer,(col,size) in enumerate([(30,1),(31,.86),(32,.68),(33,.47),(34,.29)]):
   def edge(b,d):
    m=b*size
    return q+V((height*(.24*m+.066*sin(m*7+a)*m)+w*(1-.122*layer)*d*(1-b)**.76*(.84+.17*sin(7*b+a)),.23*d*w-.07*layer+.23*m,height*m))
   for s in range(8):
    vs=[(s/8,-1),(s/8,1),((s+1)/8,1),((s+1)/8,-1)]
    if s==7:vs.pop()
    p.poly([edge(b,d) for b,d in vs],paint(col),[blend(root,k,(b*size)**1.6) for b,d in vs])
 for r in range(1):
  q=V((x+u(-1.75,1.65),y-.62,z+h*.71));a=u(0,1);f=2+r%3
  def rise(t,f=f,a=a):
   s=(f*t/tau+a)%1
   if s>.80:
    b=(1-s)/.20
    return (3.8*b,0,6*b,0,0,0,.001)
   b=s/.80
   return (3.8*b+.4*sin(9*b),0,6*b,.22,.35*sin(9*b),0,max(.001,min(1,9*b,8*(1-b))))
  k=p.bone('Ash_%d_%d'%(j,r),q,rise)
  for m in range(6):
   o=q+V((u(-.84,.84),u(-.45,.45),u(-.65,.76)))
   p.poly([o+V(d)*u(.101,.188) for d in [(-1,0,0),(-.4,0,-2),(1,0,0),(.76,0,2.6)]],paint([34,32,33][m%3]),[{k:1}]*4)

def meadow(key,n,packed):
 ns=[]
 for j in range(n):
  x=-60+j*120/(n-1)
  def gust(t,x=x):
   w=.37*sin(4*t-.096*x)+.19*sin(6*t-.16*x)+.108*sin(2*t-.054*x)
   return (w,.08*cos(4*t-.096*x),-.28*w*w)
  ns.append(p.bone('Grass%02d'%j,(x,p.pos.y,0),gust))
 stems=heads=0
 def bind(f,pts,uv,m):
  nonlocal stems,heads
  c=int(8*uv[0][0])+int(8*uv[0][1])*8
  weights=still(pts)
  if 19<=c<=27 and len(pts)==3:
   a,b,d=pts
   if abs(a.z-b.z)<.00002 and d.z>a.z:
    weights[2]=line(ns,(d.x+60)/120)
    stems+=1
   elif c>=25:
    tip=min(pts,key=lambda v:v.z)
    weights=[line(ns,(tip.x+60)/120)]*3
    heads+=1
  return tile(uv) if packed else uv,weights
 p.copy(key,bind)
 print(key,stems,heads,flush=True)
 assert stems>1500
meadow('C1_GrassN',9,True)
p.export()
