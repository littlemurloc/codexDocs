using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using static System.Math;
using V=System.Numerics.Vector3;

// World-space albedo shader. Coordinates are Blender metres, +Y is north.
public static class Loess {
 const int N=4096;
 const double K=N/144.0;
 static readonly V[] paint=new V[N*N];
 static readonly float[] grass=new float[N*N],burn=new float[N*N];
 static readonly Random rng=new Random(990782);
 static double U()=>rng.NextDouble();
 static double S(double a)=>a<0?0:a>1?1:a;
 static double H(double a)=>a*a*(3-2*a);
 static double gate(double a,double b,double t)=>H(S((t-a)/(b-a)));
 static double sq(double x)=>x*x;
 static double bell(double x)=>Abs(x)>3?0:Exp(-x*x);
 static V mix(V a,V b,double t)=>a+(b-a)*(float)S(t);
 static V tint(double q)=>new V(1,.86f,.64f)*(float)q;
 static readonly float[] table=Init();
 static float[] Init(){
   Random r=new Random(8934);var a=new float[1024*1024];
   for(int j=0;j<a.Length;j++)a[j]=(float)(2*r.NextDouble()-1);return a;
 }
 static double n(double x,double y){
   int i=(int)Floor(x),j=(int)Floor(y);
   double a=H(x-i),b=H(y-j);
   int l=i&1023,r=(i+1)&1023,t=(j&1023)<<10,d=((j+1)&1023)<<10;
   return (table[t+l]*(1-a)+table[t+r]*a)*(1-b)+(table[d+l]*(1-a)+table[d+r]*a)*b;
 }
 static List<(double x,double y,double s)> fires=new List<(double,double,double)>();
 public static void Fire(double x,double y,double s)=>fires.Add((x,y,s));
 static (double x,double y)[] homes={ (14,35),(24,32),(34,38),(44,32),(53,34),(-3,39) };
 static (double x,double y,double s)[] towers={(34,25,1.16),(8,30,.77)};
 // SDF for the footprint and a softer second lobe under the eaves
 static double contact(double x,double y,double wobble){
   if(y<15||y>49||x< -18||x>66)return 0;
   double ao=0;
   foreach(var h in homes){
     double a=Max(0,Abs(x-h.x)-3.95),b=Max(0,Abs(y-h.y)-2.8);
     if(a>7||b>7)continue;
     double d=Max(0,Sqrt(a*a+b*b)+.16*wobble);
     ao=Max(ao,.30*bell(d/.73)+.24*bell(d/2.35));
   }
   foreach(var h in towers){
     double a=Abs(x-h.x)/h.s,b=Abs(y-h.y)/h.s;
     ao=Max(ao,.23*bell(a/3.5)*bell(b/3.1)+.4*bell((a-2.41)/.74)*bell((b-2)/.74));
   }
   if(y<31){
     double a=x<19?Max(0,Max(-10-x,x-15.25)):Max(0,Max(23-x,x-60.3));
     double b=y-23.2-1.6*Cos(.24*x)+(x>7?.36:0);
     double d=Sqrt(a*a+b*b)+.13*wobble;
     ao=Max(ao,.34*bell(d/1.22)+.17*bell(d/2.67));
   }
   return ao;
 }
 // Local axes, half-length, heading, curvature, gauge, strength.
 static (double x,double y,double L,double theta,double bend,double gauge,double ink)[] ways={
   (-40,-8,16,.34,2.3,1.79,.94),(-33,-6.4,10,.46,1.4,1.74,.55),
   (-21,4,14,.35,-2.6,1.92,.74),(-4,11,18,.14,1.76,1.8,.83),
   (13,15,13,.61,2.3,1.8,1),(14.5,14.3,10,.78,1.3,1.84,.64),
   (36,6,19,-.47,-2.2,1.85,.92),(43,4,13,-.63,-1.23,1.7,.58),
   (22,-10,17,.24,2.8,1.73,.89),(6,-11,13,-.08,1.9,1.84,.67),
   (-15,-13,12,-.24,1.2,1.84,.83),(-43,13,13,-.13,-1.7,1.83,.78),
   (-8,-2,9,-.32,1.12,1.64,.46),(12,2,8,.41,-.74,1.8,.31)
 };
 static double tracks(double x,double y,double lump,double grit,double fine,out double path){
   path=0;if(Abs(y)>25||Abs(x)>63)return 0;
   double light=0;
   foreach(var w in ways){
     double dx=x-w.x,dy=y-w.y;
     if(Abs(dx)>w.L+2||Abs(dy)>w.L+2)continue;
     double c=Cos(w.theta),s=Sin(w.theta),t=(dx*c+dy*s)/w.L;
     if(Abs(t)>=1)continue;
     double v=(-dx*s+dy*c-w.bend*t*t-.17*Sin(5*t+w.x))/Sqrt(1+sq(2*w.bend*t/w.L));
     if(Abs(v)>4.5)continue;
     double fade=w.ink*gate(1,.48,Abs(t));
     double p=fade*bell(v/1.9);path=Max(path,p);
     light+=p*(8+3*lump);
     double d=Abs(v)-.5*w.gauge+.044*lump+.031*grit+.02*fine;
     if(Abs(d)>.7)continue;
     double a=t*w.L,seed=w.x+Sign(v)*113;
     double wear=gate(-.43,.54,.16+.71*n(a*.48,seed)+.44*n(a*1.4,seed+23)+.3*grit+.29*fine);
     double q=d/(.98+.22*lump+.12*grit);
     double ridge=(v>0?1:-1);
     light+=fade*((.26+.74*wear)*(-12*bell(q/.27)-23*bell(q/.106))
           +wear*(-12*bell((q-.049*ridge)/.052)+21*bell((q+.166*ridge)/.079)
           +12*bell((q-.219*ridge)/.105)-8*bell((q+.29*ridge)/.07)));
   }
   return light;
 }
 static void ground(int j){
   double y=72-(j+.5)/K;
   for(int i=0;i<N;i++){
     int k=j*N+i;
     double x=(i+.5)/K-72;
     double a=x+2.7*n(.086*x,.08*y)+.57*n(.44*x, .54*y)+.12*n(x*2,y*2);
     double b=y+2.2*n(.095*y+72,.107*x)+.61*n(.37*x,.39*y)+.12*n(y*2+40,x*2);
     double broad=n(.061*a,.066*b),clay=n(.123*b+39,.128*a);
     double wash=n(.25*a-.12*b,.35*b+.12*a),bed=n(.58*a,.81*b);
     double clod=n(1.33*a,1.97*b),grit=n(x*4.03+y*.89,y*5.5-x*1.3);
     double fine=n(10*x,11*y),grain=table[((i*9277)^(j*43379))&1048575];
     double rim=gate(9,23,Max(Abs(y)+1.9*wash+clay,Abs(x)-29+2*wash));
     double moss=.42*broad+.32*clay+.32*wash+.21*bed+.16*clod+.14*grit+.09*fine;
     double g=gate(.34,.91,rim*.79+moss);
     double straw=gate(-.4,.64,n(.18*a,.28*b+18)+.48*bed+.32*grit+.24*wash);
     double sand=gate(-.32,.55,.5*clay-.31*broad+.38*wash+.27*bed+.14*clod+.14*grit);
     double path,track=tracks(x,y,clod,grit,fine,out path);
     double stream=gate(3,13,x)*gate(7.4,2.9,Abs(y+32-2.6*Sin(x*.13)-.12*(x-33))+.42*bed+.23*grit);
     g*=1-.83*path;
     double heat=0;
     if(y>11&&y<42&&x>1&&x<53)foreach(var f in fires){
       double d=Sqrt(sq((x-f.x)/1.19)+sq(y-f.y))/(1.44+f.s);
       heat=Max(heat,gate(1.66,.19,d+.15*wash+.145*bed+.094*clod+.079*grit+.063*fine));
     }
     double ao=contact(x,y,bed+grit*.43);
     grass[k]=(float)(g*(1-stream)*(1-heat)*(1-ao));
     burn[k]=(float)heat;
     double flakes=gate(.46,.78,.6*grit+.52*fine+.21*grain+.28*clod);
     double tone=9*broad+6*clay+6*wash+5*bed+5*clod+6*grit+5*fine+4*grain+10*flakes;
     V earth=mix(new V(134,94,60),new V(158,119,77),sand);
     earth=mix(earth,mix(new V(88,84,43),new V(152,119,56),straw),g*.91);
     earth=mix(earth,new V(74,72,55),stream*.86);
     earth=mix(earth,new V(105,62,37),heat*1.24);
     earth=mix(earth,new V(54,46,43),gate(.27,.98,heat));
     paint[k]=(earth+tint(tone+track))*(float)((1-ao*.83)*(1-.12*gate(28,65,Abs(y))));
   }
 }

 // Local shaped pigment marks with analytic coverage for sub-texel edges.
 static void dab(double x,double y,double r,double w,double t,V color,double alpha,int mode){
   double co=Cos(t),si=Sin(t),u=Abs(r*co)+Abs(w*si)+1,v=Abs(r*si)+Abs(w*co)+1;
   for(int j=Max(0,(int)(y-v));j<=Min(N-1,y+v);j++)
   for(int i=Max(0,(int)(x-u));i<=Min(N-1,x+u);i++){
     double dx=i-x,dy=j-y,a=(dx*co+dy*si)/r,b=(dy*co-dx*si)/w;
     if(Abs(a)>1.1||Abs(b)>1.3)continue;
     int k=j*N+i;
     if(mode==0){
       double m=1-a*a-b*b;
       if(m>0)paint[k]=mix(paint[k],color,m*m*alpha);
     }else if(mode==1){
       double m=1-Abs(b+.17*a*a)-.86*Abs(a);
       if(m>-.65)paint[k]=mix(paint[k],color,alpha*S(.46+m*w));
     }else{
       double m=Max(Max(Abs(b+.17*a),Abs(.88*a-.32*b)),Max(Abs(.67*a+.73*b),Abs(.51*a-.83*b)));
       if(m>1.22)continue;
       double side=(dy-.62*dx)/w;
       double q=m>.84?(side<0?14:-28):(side>.36?-16:side<-.45?9:0);
       if(m<.7&&a-.52*b<.18)q+=7;
       paint[k]=mix(paint[k],color+tint(q),alpha*S(.45+(1-m)*w));
     }
   }
 }
 static void scatter(){
   for(int l=0;l<47000;l++){
     double x=U()*N,y=U()*N;
     int k=(int)x+N*(int)y;
     double g=grass[k],hot=burn[k],t=-.3+1.45*n(x/112,y/97)+U()*.85;
     double r=2+U()*U()*17;
     V c=paint[k]+tint(U()*33-17);
     dab(x,y,r*2,r*.99,t,c,.53,0);
     for(int m=0;m<6;m++){
       double a=(U()-U())*r*1.5,b=(U()-U())*r*.65;
       double z=r*(.1+.43*U());
       dab(x+a*Cos(t)-b*Sin(t),y+a*Sin(t)+b*Cos(t),z*1.4,z*.44,t+.45*U(),c+tint(U()*15-7),.32,1);
     }
     if(U()<.08+.67*g){
       for(int m=0;m<6+g*16;m++){
         double xx=x+(U()-U())*21,yy=y+(U()-U())*15;
         double L=1.8+U()*U()*6,W=.58+U()*.86,ang=t+1.9*(U()-U());
         V leaf=mix(new V(90,71,36),new V(218,171,82),U())+tint(-hot*54);
         dab(xx+.4,yy+1,L,W+.5,ang,new V(53,41,24),.46,1);
         dab(xx,yy,L,W,ang,leaf,.48+.39*U(),1);
       }
     }
   }
   for(int l=0;l<11500;l++){
     double x=U()*N,y=U()*N;
     double edge=gate(9,21,Max(Abs(y/K-72),Abs(x/K-72)-30));
     double big=U(),size=1+Pow(big,6)*(3.9+edge*6.5);
     int count=3+(int)(U()*14);
     for(int m=0;m<count;m++){
       double xx=x+(U()-U())*(size*4+16),yy=y+(U()-U())*(size*3+12);
       if(xx<0||xx>=N||yy<0||yy>=N)continue;
       int k=(int)xx+N*(int)yy;
       double r=m==0?size:.48+U()*U()*(1+size*.5),w=r*(.44+U()*.49),theta=U()*3.14;
       V c=mix(paint[k],new V(114,102,86),U()*.78)+tint(-24+U()*48-burn[k]*29);
       dab(xx+.32*r,yy+.46*w,r*1.94,w*1.91,theta,new V(48,31,22),.66,0);
       dab(xx,yy,r,w,theta,c,.66+.24*U(),2);
     }
   }
 }
 public static byte[] Bake(){
   if(fires.Count!=6)throw new Exception("Expected 6 fires");
   Parallel.For(0,N,new ParallelOptions{MaxDegreeOfParallelism=3},ground);
   scatter();
   var pixels=new byte[N*N*3];
   for(int i=0;i<paint.Length;i++){
     V p=paint[i]+new V(.5f);
     pixels[3*i]=(byte)Min(255,Max(0,p.Z));
     pixels[3*i+1]=(byte)Min(255,Max(0,p.Y));
     pixels[3*i+2]=(byte)Min(255,Max(0,p.X));
   }
   return pixels;
 }
}
