def fly(group,i,x0,w):
 chain=[root]
 for k in range(1,8):
  a=k*.19;ph=x0*.19-a*6.4
  def move(t,a=a,ph=ph):
   return (-w*.03*a*(cos(4*t+ph)+cos(t-x0*.07)),w*a**1.4*(.094*sin(4*t+ph)+.024*cos(7*t+ph*1.46)),w*a**1.33*(.072*cos(4*t+ph-.7)+.026*sin(7*t+ph*1.46)+.059*sin(t-x0*.07)))
  chain.append(group.bone('Fly%d_%d'%(i,k),(x0+a*w,group.pos.y,8),move))
 return lambda q:line(chain,(q.x-x0)/w/1.33) if q.x-x0>.31 else {root:1}
p=Part('Standards',(26,22,0),'AutumnAtlas',6)
waves=[fly(p,i,x,w) for i,(x,w) in enumerate([(39,10.5),(24,5.6),(3,5),(-6,3.1),(49,6)])]
def gold(f,pts,uv,m):
 i=int(f.index*5/len(src['V3_SunBanners'].data.polygons))
 if m=='墨棕':uv=[(.115,.683)]*len(pts)
 if m=='旧铜':uv=[(.55,.73)]*len(pts)
 return uv,[waves[i](q) for q in pts]
p.copy('V3_SunBanners',gold);p.export()
p=Part('Vanguard',(-26,-20,0))
waves=[fly(p,i,x,w) for i,(x,w) in enumerate([(-53.2,7.2),(-56,5)])]
def red(f,pts,uv,m):
 i=f.vertices[0]//1872
 return uv,[waves[i](q) for q in pts] if i<2 else still(pts)
p.copy('C1_Drum',red)
for key in ['C1_GrassS','C1_Drift']:p.copy(key,lambda f,q,u,m:(u,still(q)))
p.export()
def woodwind(part,id,x,y):
 keys=[]
 for j in range(5):
  for k in range(4):
   a=x-10+5*j;z=k*6+3;w=((z-3)/17)**1.38
   def sway(t,w=w,a=a):
    return (w*(.55*sin(t-.102*a)+.44*sin(2*t-.22*a+.12*y)+.09*cos(6*t-.55*a)),w*.24*cos(2*t-.21*a),w*(.25*sin(2*t-.32*a)+.08*sin(6*t-.46*a)))
   keys.append(root if k==0 else part.bone('Branch%d_%d_%d'%(id,j,k),(a,y,z),sway))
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
p=Part('Ripples',(34,-32,0))
for j in range(16):
 p.bone('Rill%d'%j,(10+j*4,-32,0),lambda t,j=j:(.58*sin(3*t-j*.66),.09*sin(2*t-j),.026*cos(4*t-.63*j)))
def ripple(f,q,u,m):
 x=sum(v.x for v in q)/len(q)
 if f.material_index:
  j=(f.index*13)%16
  return palette(51+f.index%3),[{'Rill%d'%j:1}]*len(q)
 return palette(49 if abs(sum(v.y for v in q)/len(q)+32-2.6*sin(x*.13)-.12*(x-33))<3 else 48),still(q)
p.copy('V3_Rill',ripple);p.export()
p=Part('Banks',(25,-28,0),'AutumnAtlas')
for k in ['V3_MossStones','V3_Shore','V3_RootRocks']:
 p.copy(k,lambda f,q,u,m:(u,still(q)))
p.export()
p=Part('Towers',(24,25,0),'AutumnAtlas')
for k in ['V3_Watchtower','V3_Outpost']:
 def wall(f,q,u,m):
  uv={'旧铜':(.56,.73),'玄铁':(.115,.683),'瓦当':(.86,.65),'灯火':(.85,.24)}
  return ([uv[m]]*len(q) if m in uv else u),still(q)
 p.copy(k,wall)
p.export()
p=Part('Palisade',(23,24,0))
p.copy('C1_Stockade',lambda f,q,u,m:(u,still(q)))
p.export()
p=Part('Foothill',(0,20,0))
for k in ['C1_GrassN','C1_Flanks']:p.copy(k,lambda f,q,u,m:(u,still(q)))
p.export()
exec((P/'embers.py').read_text(encoding='utf8'))
