from pathlib import Path
exec((Path(__file__).parent/'base.py').read_text(encoding='utf8'))
rng=random.Random(743);u=rng.uniform
p=Part('Hearth',(24,24,0),'CH1_Paint',6)
# Fire beds occupy the breach and the foreground edge of the palisade.
beds=[(15.9,21.1,.13,4.3),(20.2,21.7,.36,5.35),(24.4,21.25,.19,3.55),(43,22,.43,3.45),(13.5,29,2.6,5.6),(26.8,32,4.8,5.1)]
for j,(x,y,z,h) in enumerate(beds):
 for l in range(4):
  q=V((x+(l-1.5)*.96,y+u(-.45,.45),z-.24));w=h*u(.101,.16);height=h*u(.6,1.09)
  a=u(0,tau);f=10+(j*3+l)%7
  def flicker(t,a=a,f=f,h=height):
   return (h*(.11*sin(f*t+a)+.062*cos((f+4)*t-a)+.07*sin(3*t)),.21*cos(4*t+a),h*(.19*cos((f-3)*t+a)+.12*sin(7*t-a)))
  k=p.bone('Flame_%d_%d'%(j,l),q+V((0,0,height)),flicker)
  for layer,(col,size) in enumerate([(30,1),(31,.86),(32,.68),(33,.47),(34,.29)]):
   def edge(b,d):
    m=b*size
    return q+V((height*(.24*m+.066*sin(m*7+a)*m)+w*(1-.122*layer)*d*(1-b)**.76*(.84+.17*sin(7*b+a)),.23*d*w-.07*layer+.23*m,height*m))
   for s in range(8):
    vs=[(s/8,-1),(s/8,1),((s+1)/8,1),((s+1)/8,-1)]
    if s==7:vs.pop()
    p.poly([edge(b,d) for b,d in vs],palette(col),[blend(root,k,(b*size)**1.6) for b,d in vs])
 for r in range(4):
  q=V((x+u(-1.75,1.65),y-.62,z+h*.48));a=u(0,1);f=2+r%3
  def rise(t,f=f,a=a):
   s=(f*t/tau+a)%1
   if s>.80:
    b=(1-s)/.20
    return (3.2*b,0,5*b,0,0,0,.001)
   b=s/.80
   return (3.2*b+.4*sin(9*b),0,5*b,.22,.35*sin(9*b),0,max(.001,min(1,9*b,8*(1-b))))
  k=p.bone('Ash_%d_%d'%(j,r),q,rise)
  for m in range(3):
   o=q+V((u(-.84,.84),u(-.45,.45),u(-.65,.76)))
   p.poly([o+V(d)*u(.065,.135) for d in [(-1,0,0),(-.4,0,-2),(1,0,0),(.76,0,2.6)]],palette([34,32,33][m]),[{k:1}]*4)
if 'full' in sys.argv:
 catalog['W6_Hearth']=json.loads((P/'layout.json').read_bytes())['W6_Hearth']
else:p.export()
if 'full' in sys.argv:exec((P/'grove.py').read_text(encoding='utf8'))
