def remove(key):
 o=old[key];bpy.data.objects.remove(o,do_unlink=True)
def persimmon(origin,s):
 p=V(origin)
 def pt(x,y,z):return p+s*V((x,y,z))
 trunk=[pt(*q) for q in [(0,0,-.92),(-.22,-.17,.84),(-1.34,.07,3.38),(-1.36,.38,4.55),(-.36,.58,6.47),(-.1,.18,7.55),(-.82,.29,9.39),(-.21,.14,11.08),(.89,.75,12.57)]]
 pipe(trunk,[r*s for r in [1.97,1.56,1.23,1.18,1.07,.92,.66,.39,.18]],bark,14,.082)
 for j in range(10):
  t=j*2.399;d=V((cos(t),sin(t),0))*s
  pipe([trunk[2],trunk[1]+d*.95,p+1.7*d+.18*Z,p+d*u(2.8,4.2)-.29*Z],[s*k for k in [.43,.65,.51,.06]],bark,7,.11)
 for j in range(11):
  a=j*2.39+.16
  d=V((cos(a),.79*sin(a),0));e=V((-sin(a),cos(a)*.75,0))
  l=trunk[[3,4,4,5,5,6,6,7,7,8,8][j]]
  ext=s*(8.75-.5*j)*u(.84,1.13)
  mid=l+ext*(d*.39+e*u(-.22,.18))+Z*s*u(.9,2.4)
  elbow=l+ext*(d*.67+e*u(-.18,.14))+Z*s*u(1.9,3.2)
  end=l+ext*d+Z*s*u(3.2,4.5)
  k=s*(1-j*.051)
  pipe([l,l.lerp(mid,.45)+Z*.47*k,mid,elbow,end],[k*r for r in [.78,.72,.48,.32,.073]],bark,9,.11)
  for b in range(5):
   base=mid.lerp(elbow,b*.46) if b<=2 else elbow.lerp(end,(b-2)*.48)
   offset=e*(-1 if b%2 else 1)*s*u(1.2,2.7)+d*s*u(.5,1.8)
   tip=base+offset+Z*s*u(.87,2.37)
   tip.y=max(tip.y,21.46)
   bend=base.lerp(tip,.51)+Z*s*u(-.55,.47)
   pipe([base,bend,tip],[s*.216,s*.122,s*.035],bark,6,.07)
   for h in range(3 if s>.75 else 2):
    theta=h*2.1+a+u(-.34,.34)
    v=V((cos(theta),sin(theta)*.81,u(.12,.94)))
    node=tip+s*(v*u(.55,1.31)+Z*u(-.21,.61))
    node.y=max(node.y,22.06)
    rod(tip,node,s*.065,bark,4,s*.025)
    for r in range(3):
     t=theta+u(-1.2,1.2)
     dv=V((cos(t),sin(t)*.85,u(-.5,1.05)))
     if node.y<22.9:dv.y=max(dv.y,-.19)
     leafcard(node,dv,s*u(1.56,2.88),u(-.94,.91),pick([frond,frond,frond2,frond3]))
   if (j<7 and b%2==1) or (b==2 and j%2==0):
    start=tip if b==1 else bend
    for bit in range(2 if b!=3 else 1):
     f=start+s*V((bit*.64-.28,u(-.51,-.19),u(-1.66,-.96)-.22*bit))
     rod(start,f+Z*s*.08,s*.049,bark,4,s*.025)
     fruit(f,s*u(.29,.398))
remove('C1_Autumn')
persimmon((-46.4,23.4,.93),1)
flush('V3_Persimmon',(-46.4,23.4,0))
persimmon((-57,26.7,2),.64)
flush('V3_Companion',(-57,26.7,0))
