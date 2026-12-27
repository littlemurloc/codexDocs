remove('C1_Beacons')
def tower(x,y,z,s):
 def t(a,b,h):return V((x,y,z))+s*V((a,b,h))
 def bar(a,b,w,h=None,m=wood):beam(t(*a),t(*b),w*s,(w if h is None else h)*s,m)
 def pole(a,b,w,m=wood,n=8):rod(t(*a),t(*b),w*s,m,n)
 for j in [-1,1]:
  for i in [-1,1]:
   a=i*2.41;b=j*2
   bar((a,b,-2.45),(a,b,10.25),.49)
   bar((a,b,-.82),(a,b,1.1),.72,None,stone)
   for h in [1.08,4.87,5.37,6.31,9.22,9.43]:
    bar((a,b,h),(a,b,h+.143),.58,None,iron)
    pole((a,b-.282,h+.07),(a,b-.344,h+.07),.052,bronze)
   bar((a,b,.58),(-a,b,5.22),.22,.3)
   bar((a,b,.58),(a,-b,5.22),.25)
   bar((a,b,3.68),(a*1.46,b,5.54),.23)
   bar((a,b,8.33),(a*1.47,b,9.89),.165)
   bar((a,b,8.33),(a,b*1.45,9.89),.165)
   for k in range(3):
    h=9.45+.26*k;l=.55+.23*k
    bar((a-l,b,h),(a+l,b,h),.36,.24)
    bar((a,b-l,h+.11),(a,b+l,h+.11),.29,.26)
  for h,w in [(1.6,.26),(5.36,.38),(5.8,.3),(9.26,.25),(10.06,.35)]:
   bar((-3.45,2*j,h),(3.45,2*j,h),w,w*.89)
   bar((2.4*j,-2.84,h),(2.4*j,2.84,h),w,w*.85)
  for h in [6.31,7.16,7.37]:
   bar((-3.27,2.54*j,h),(3.27,2.54*j,h),.15)
   bar((3.13*j,-2.61,h),(3.13*j,2.61,h),.15)
  for n in range(-6,7):
   a=n*.52
   bar((a,2.54*j,6.07),(a,2.54*j,7.66 if n%3==0 else 7.26),.152 if n%3==0 else .09)
   if n%3==0:pole((a,2.54*j,7.61),(a,2.54*j,7.75),.132,bronze)
  for n in range(-4,5):bar((j*3.13,n*.5,6.08),(j*3.13,n*.5,7.42),.11)
 for n in range(-8,9):bar((n*.392,-2.76,6.06),(n*.392,2.76,6.06),.38,.16)
 for j in [-1,1]:
  def roof(a,v):
   return t(a*(3.62+.66*v),j*3.5*v,10.33+2.44*(1-v)**1.72+.91*v*abs(a)**3.6+.17*abs(a)**4)
  for n in range(18):
   a=n/9-1;d=(n+1)/9-1
   for k in range(5):
    l=k/5;f=l+.2
    q=[roof(a,l),roof(d,l),roof(d,f),roof(a,f)]
    st=[((n%9)/9,1-l),((n%9+1)/9,1-l),((n%9+1)/9,1-f),((n%9)/9,1-f)]
    if j<0:q.reverse();st.reverse()
    quad(q,tile,st,True)
   e=roof(a,1);h=roof(d,1)
   beam(e-Z*.16*s,h-Z*.16*s,.22*s,.29*s,wood)
   for i in (0,.5):
    p=e.lerp(h,i)
    rod(p-Y*j*s*.12,p+Y*j*s*.17,.123*s,edge,8)
    if j<0:rod(p+Y*j*s*.17,p+Y*j*s*.19,.057*s,bronze,6)
   if n%2==0:beam(e-s*Z*.28,e-Y*j*s*1.41-Z*s*.14,.18*s,.18*s,wood)
  for sign in [-1,1]:
   pts=[roof(sign,i/7) for i in range(8)]
   pipe(pts,[s*.17]*8,edge,7)
   tip=pts[-1]
   pipe([tip,tip+V((.29*sign,.25*j,.18))*s,tip+V((.42*sign,.39*j,.64))*s],[s*.17,s*.12,.017],bronze,7)
   pole((3.36*sign,0,12.46),(3.36*sign,j*2.98,10.69),.16)
   if j<0:
    a=sign*3.58;b=-3.05
    pole((a,b,9.67),(a,b,10.96),.036,iron,5)
    pipe([t(a,b,h) for h in [8.68,8.88,9.49,9.68]],[s*i for i in [.23,.39,.39,.22]],light,10)
    for h in [8.6,9.63]:pole((a,b,h),(a,b,h+.13),.26,iron,10)
    for n in range(8):
     ang=n*pi/4;v=V((cos(ang),sin(ang),0))
     pipe([t(a,b,h)+v*r*s for h,r in [(8.68,.24),(8.88,.405),(9.49,.405),(9.68,.24)]],[s*.023]*4,wood,4)
    pole((a,b,8.61),(a,b,8.14),.048,bronze,5)
 pole((-3.99,0,12.87),(3.99,0,12.87),.234,edge,10)
 for sign in [-1,1]:
  pipe([t(i*sign,0,h) for i,h in [(3.68,12.84),(4.11,13.07),(4.38,13.59)]],[.26*s,.19*s,.047*s],bronze,8)
 for j in [-1,1]:bar((-.82+j*.55,-3.5,-1),(-.82+j*.55,-2.67,6.09),.121)
 for k in range(12):
  b=-3.37+k*.061;h=.07+k*.49
  bar((-1.44,b,h),(-.21,b,h),.104)
tower(34,25,1.59,1.16)
flush('V3_Watchtower',(34,25,0),.028)
tower(8,30,3.54,.77)
flush('V3_Outpost',(8,30,0),.022)
# Woven flag panels, curved in three dimensions, with a stitched sun disc.
remove('C1_Rebels')
def standard(x,y,z,h,w):
 p=V((x,y,z));top=p+Z*h
 rod(p-Z*1.5,top,.176,wood,9,.116)
 for b in [-.2,.17,1.06,w*.64]:rod(top-Z*b,top-Z*(b+.19),.21,bronze,8)
 rod(top,top+Z*1.35,.32,bronze,6,.01)
 def q(a,b):
  f=1-(.12*abs(sin(28*b))+.08*sin(7*b)+.047*sin(b*71))*a**7
  return top+w*V((a*f,.116*sin(8*a+1.3*b)*a,-.04-.635*b+.12*a*sin(7*a+1.07*b)+.042*a))
 for i in range(24):
  for j in range(22):
   if i>=20 and j in [3,7,14,20] or i>21 and j in [9,18]:continue
   m=cloth if j not in (1,20) else bronze
   st=[(a/24,b/22) for a,b in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]]
   quad([q(a,b) for a,b in st],m,[(a,1-b) for a,b in st],True)
 def emblem(r,a):
  return q(.314+r*cos(a),.5+1.48*r*sin(a))-Y*.046
 for i in range(48):
  a=2*pi*i/48;b=2*pi*(i+1)/48
  for l,r in [(.003,.105),(.113,.13),(.151,.16)]:
   quad([emblem(l,a),emblem(l,b),emblem(r,b),emblem(r,a)],ink)
  if i%3==0:poly([emblem(.161,a),emblem(.161,a+pi/12),emblem(.22,a+pi/24)],ink)
 for j in range(2):
  def tip(a,k):return top+w*V((a*1.31,.044*sin(7*a+j),.025-.056*j+.052*sin(a*9+j)-.097*a+k))
  for i in range(18):quad([tip(i/18,0),tip((i+1)/18,0),tip((i+1)/18,.027),tip(i/18,.027)],cloth)
for x,y,h,w in [(39,22,15,10.5),(24,22,8,5.6),(3,24,7,5),(-6,23,4.5,3.1),(49,23,9,6)]:standard(x,y,.4*(y-21),h,w)
flush('V3_SunBanners',(32,22,0))
