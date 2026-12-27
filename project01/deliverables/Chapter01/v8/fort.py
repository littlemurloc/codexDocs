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
