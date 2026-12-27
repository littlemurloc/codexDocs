from pathlib import Path
exec((Path(__file__).parent/'base.py').read_text(encoding='utf8'))
rng=random.Random(743);u=rng.uniform
p=Part('Reeds',(8,-7,0),'Reeds',8)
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
