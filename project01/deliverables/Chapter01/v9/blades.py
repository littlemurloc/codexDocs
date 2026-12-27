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

exec((P/'grass/grass.py').read_text('utf8'))
meadow('C1_GrassN',9,True)
p.export()
p=Part('Vanguard',(-26,-20,0),'CH1_Paint',6)
waves=[fly(p,i,x,w) for i,(x,w) in enumerate([(-53.2,7.2),(-56,5)])]
def red(f,pts,uv,m):
 i=f.vertices[0]//1872
 return uv,[waves[i](q) for q in pts] if i<2 else still(pts)
p.copy('C1_Drum',red)

meadow('C1_GrassS',6,False)
def drift(f,q,uv,m):
 c=int(uv[0][0]*8)+8*int(uv[0][1]*8)
 if c in range(19,28):return
 if abs(q[0].x)<42 and abs(q[0].y)<17 and c in (5,6,7,13,14):return
 return uv,still(q)
p.copy('C1_Drift',drift)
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

assert all(info['triangles']<21845 for info in catalog.values())
