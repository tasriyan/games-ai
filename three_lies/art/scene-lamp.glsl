// The lamp room, at the top of the ladder. The lamp broke. What stands in its frame now would like to go home.
//   NIGHT 1  a rainbow, too long for the frame, with one foot on the boards on either side of it
//   NIGHT 2  the northern lights, folded up to fit under the roof
//   NIGHT 3  the dawn, lying in the frame at the height at which she would lie on the sea
// None of them is a thing: they are light, so map() doesn't know them. glow() draws them and light() lets them shine on the room.
// x runs to the right, y up from the floor, z out to sea. The room has ten sides, all glass from the sill up.

#define STEPS 130
#define STEPK .9
#define RAYS 17
#define BOUNCES 6
#define TMAX 18.
#define CLAMP 9.
#define PANE .008
#define OPEN(p) (dot(p.xz,p.xz)>6.2)
#define EYE vec3(1.35,6.60,.35)
#define SKYHITS
#define GLOWALL

const vec3 LAMP=vec3(0,1.42,0);                          // the middle of the frame
//OUTSIDE

float hump(float x,float c,float w){ x=(x-c)/w; return exp(-x*x); }
#if NIGHT==1
const vec2 BOW=vec2(.26,.26); const float R0=.99,R1=1.30,LEAN=.16;                          // where her middle is, violet inside, red outside, and how much she turns away
vec3 spectrum(float u){ return vec3(.50,.07,1.)*1.0*hump(u,.05,.11)+vec3(.05,.20,1.)*1.1*hump(u,.23,.11)+vec3(.0,.80,.62)*.8*hump(u,.40,.10)+vec3(.12,1.,.06)*.85*hump(u,.54,.09)+vec3(1.,.82,.02)*.95*hump(u,.69,.08)+vec3(1.,.34,.01)*1.0*hump(u,.82,.08)+vec3(1.,.03,.03)*1.1*hump(u,.96,.10); }
vec3 bend(vec3 p){ p.xz=rot(LEAN)*p.xz; return p; }
vec3 back(vec3 p){ p.xz=p.xz*rot(LEAN); return p; }
float bowR(vec2 q){ q-=BOW; return q.y>0.?length(q):abs(q.x); }                              // round above, straight down to the boards below
#elif NIGHT==2
float foldZ(float x,float k){ return .03+.145*sin(x*4.3+.9+k*2.2)+.060*sin(x*10.5+2.+k)+.16*k-.03; }
float hemY(float x,float k){ return 1.03+.055*sin(x*3.1+1.+k*4.)+.022*sin(x*11.)+.12*k; }
float width(float x,float k){ return hump(x,.12+.28*k,1.05-.2*k); }
vec3 dye(float v){ vec3 c=mix(vec3(.10,1.,.34),vec3(.06,.74,.66),smoothstep(.22,.55,v)); c=mix(c,vec3(.42,.12,1.),smoothstep(.42,.90,v)); return c*exp(-max(v,0.)*1.55)*smoothstep(-.012,.030,v)+vec3(1.,.12,.50)*.55*hump(v,.006,.022); }
#else
#define LINE 1.262                                       // the height of the eye: that is where the sea ends for whoever looks from here
vec3 layers(float v){ return v<0.?vec3(1.,.30,.10)*.85*exp(v*21.)+vec3(.62,.12,.20)*.30*exp(v*6.):vec3(1.,.66,.22)*1.45*exp(-v*15.)+vec3(1.,.34,.16)*.80*hump(v,.10,.075)+vec3(.92,.20,.30)*.50*hump(v,.235,.10)+vec3(.36,.20,.62)*.30*hump(v,.40,.13)+vec3(.10,.24,.62)*.17*hump(v,.58,.17); }
#endif

vec3 side(vec3 p){ float a=atan(p.x,p.z),n=PI/5.; a-=n*round(a/n); float R=length(p.xz); return vec3(sin(a)*R,p.y,cos(a)*R); }      // each side of the room, as if it were the one straight ahead
float groove(float x,float w){ float g=abs(fract(x/w)-.5)*w; return .0045*smoothstep(.007,0.,.5*w-g); }

// ids: 1 floor 2 pale paint 3 roof 4 wood 5 gloss trim 6 glass 9 brass 12 china 18 lemon 30 the moon 34 copper
vec2 shell(vec3 p){
  vec3 s=side(p); vec2 r=vec2(p.y,1.);
  r=U(r,vec2(sdBox(s-vec3(0,.385,2.02),vec3(.80,.385,.1))+groove(s.x+.055,.11),5.));
  r=U(r,vec2(sdBox(s-vec3(0,.785,1.95),vec3(.78,.018,.13))-.004,2.));
  vec3 e=vec3(abs(s.x)-.617,s.y-1.74,s.z-1.90); r=U(r,vec2(sdBox(e,vec3(.030,.95,.045))-.004,2.));
  r=U(r,vec2(min(sdBox(s-vec3(0,1.80,1.90),vec3(.617,.011,.018)),sdBox(vec3(s.x,s.y-1.74,s.z-1.90),vec3(.011,.95,.018))),2.));
  r=U(r,vec2(sdBox(s-vec3(0,2.74,1.94),vec3(.80,.075,.12))-.004,5.));
  r=U(r,vec2((3.98-p.y-.615*s.z)/1.174+groove(s.x,.12),3.));
  if(gShadow<.5) r=U(r,vec2(max(abs(s.z-1.915)-.0015,abs(p.y-1.74)-.95),6.));
  return r; }

vec2 frame(vec3 p){                                      // the brass frame the lamp stood in, its front ribs swung open
  vec3 q=p-LAMP; float b=max(length(q.xz)-.72,p.y-3.3); if(b>.25) return vec2(b,9.);
  float R=length(q.xz),a=atan(q.x,q.z),n=1.83/2.; a-=n*clamp(round(a/n),-2.,2.); float d=length(vec2(length(vec2(max(cos(a)*R,0.),q.y))-.535,sin(a)*R))-.0105;
  d=min(d,sdTorus(q+vec3(0,.385,0),.372,.012)); d=min(d,sdCyl(q-vec3(0,.545,0),.165,.014)-.004); d=min(d,sdCyl(q+vec3(0,.55,0),.150,.022)-.004); d=min(d,sdTorus(q+vec3(0,.60,0),.105,.018));
  vec2 r=vec2(d,9.); r=U(r,vec2(min(sdCyl(p-vec3(0,2.55,0),.072,.58),sdCyl(p-vec3(0,2.12,0),.086,.018)),34.));
  float y=p.y-.42; r=U(r,vec2(max((R-.074-.030*cos(y*9.)*smoothstep(.42,.2,abs(y)))*.8,p.y-.86),5.));
  r=U(r,vec2(min(sdCyl(p-vec3(0,.035,0),.36,.035)-.006,sdCyl(p-vec3(0,.10,0),.25,.030)-.006),5.)); r=U(r,vec2(min(sdTorus(p-vec3(0,.075,0),.345,.010),sdTorus(p-vec3(0,.140,0),.235,.010)),9.));
  return r; }

vec2 things(vec3 p){
  vec2 r=vec2(1e3,4.);
  // a crate, and on it a cup of tea with a slice of lemon
  { vec3 q=p-vec3(1.03,.0,.50); q.xz=rot(.38)*q.xz; float b=sdBox(q-vec3(0,.26,0),vec3(.27,.28,.24)); if(b>.15) r=U(r,vec2(b,4.)); else {
    float f=sdBox(q-vec3(0,.205,0),vec3(.215,.200,.180))+groove(q.y+.03,.133)*1.6; f=min(f,sdBox(vec3(abs(q.x)-.195,q.y-.205,q.z+.186),vec3(.028,.205,.012))); r=U(r,vec2(f,4.));
    vec3 c=q-vec3(-.03,.410,-.02); c.xz=rot(-.9)*c.xz; float R=.034+.020*smoothstep(0.,.075,c.y); float s=max(abs(length(c.xz)-R)-.0026,abs(c.y-.046)-.035)*.85; s=min(s,sdCyl(c-vec3(0,.012,0),.031,.003)); s=min(s,length(vec2(length(c.xy-vec2(.058,.044))-.020,c.z))-.0046);
    s=min(s,sdCyl(c-vec3(0,.003+.10*max(length(c.xz)-.045,0.),0),.088,.0024)*.9); r=U(r,vec2(s,12.)); r=U(r,vec2(sdCyl(c-vec3(0,.062,0),.048,.0006),13.));
#if NIGHT==1
    vec3 l=c-vec3(-.018,.060,-.030); l.xy=rot(-.42)*l.xy; r=U(r,vec2(min(sdCap(l,vec3(0,.02,0),vec3(0,.150,0),.0040),sdEll(l,vec3(.0125,.022,.0125))+.0016*sin(l.y*700.)),19.));                                    // a honey dipper
#else
    vec3 l=c-vec3(-.012,.074,-.046); l.yz=rot(1.05)*l.yz; r=U(r,vec2(sdCyl(l,.030,.0026)-.0008,18.));                                                                                                               // a slice of lemon
#endif
  } }
  // what is left of the lamp
  { vec3 q=p-vec3(.60,.0,1.20); float b=sdBox(q-vec3(-.16,.2,-.05),vec3(.46,.24,.36)); if(b>.15) r=U(r,vec2(b,9.)); else {
    r=U(r,vec2(min(sdCyl(q-vec3(0,.030,0),.135,.028)-.004,min(sdCyl(q-vec3(0,.085,0),.075,.030),sdTorus(q-vec3(0,.118,0),.088,.008))),9.));
    float R=length(q.xz),a=atan(q.x,q.z),top=.30+.050*sin(a*3.+.6)+.045*(abs(fract(a*1.75)-.5)*2.-.5); float g=max(abs(R-.084-.038*sin(clamp((q.y-.12)/.30,0.,1.)*3.14))-.0016,max(q.y-top,.118-q.y))*.7; r=U(r,vec2(g,12.));                                              // milk glass, broken off
    for(int i=ZERO;i<5;i++){ float k=float(i); vec3 c=q-vec3(-.19-.085*k,.012+.006*k,-.14+.12*sin(k*2.3)); c.xz=rot(k*1.7)*c.xz; c.xy=rot(.22*sin(k*3.))*c.xy; float t=max(abs(c.y)-.0016,max(max(c.z-.040,-c.z*.5+c.x*.86-.034),-c.z*.4-c.x*.9-.030)); r=U(r,vec2(t*.8,12.)); } } }
  // the other end of the voice pipe
  { vec3 q=p-vec3(-1.36,1.24,.62); float b=sdBox(p-vec3(-1.40,.70,.68),vec3(.24,.76,.30)); if(b>.15) r=U(r,vec2(b,9.)); else {
    q.xz=rot(-.95)*q.xz; float s=clamp((q.z+.20)/.20,0.,1.),W=.090*pow(1.-s,1.9)+.020; float h=max(abs(length(q.xy)-W)-.0035,max(-q.z-.20,q.z))*.62; h=min(h,length(vec2(length(q.xy)-.109,q.z+.20))-.0065);
    h=min(h,sdCap(q,vec3(0,0,-.01),vec3(0,-.03,.075),.022)); h=min(h,sdCap(q,vec3(0,-.03,.075),vec3(0,-.10,.105),.022)); h=min(h,sdCap(q,vec3(0,-.10,.105),vec3(0,-1.24,.105),.022)); r=U(r,vec2(h,9.)); } }
  return r; }

#if NIGHT==2
float snow(vec3 p){ vec3 s=side(p); float b=sdBox(s-vec3(0,.86,2.10),vec3(.80,.16,.16)); if(b>.1) return b; return max((p.y-.772-(.085+.050*fbm(vec2(atan(p.x,p.z)*7.,3.)))*smoothstep(1.955,2.06,s.z))*.7,1.955-s.z); }       // it has settled on the sill outside
#endif
vec2 map(vec3 p){ vec2 r=shell(p); r=U(r,frame(p)); r=U(r,things(p));
#if NIGHT==2
  r=U(r,vec2(snow(p),47.));
#endif
  return r; }

Mat material(vec3 p,inout vec3 n,vec3 rd,float id,float t){
  Mat m=Mat(vec3(.5),vec3(0),.04,.6,0.);
  if(id<1.5){ float w=.15,k=floor(p.x/w),f=fract(p.x/w),h=hash1(ivec2(int(k),9)); float g=fbm(vec2(p.x*9.+h*40.,p.z*1.1+h*9.)); m.alb=mix(C(150,102,64),C(88,54,34),smoothstep(.25,.75,g))*(.78+.42*h)*(1.-.88*smoothstep(.022,.008,min(f,1.-f))); m.rough=.24+.2*g; m.f0=.045;
#if NIGHT==1
    vec3 q=bend(p); float u=(abs(q.x-BOW.x)-R0)/(R1-R0),far=max(-q.z,0.); if(u>-.2&&u<1.2) m.emit=m.alb*spectrum(clamp(u,-.2,1.2))*(1.5*exp(-far*1.5)*smoothstep(.03,-.03,q.z)+.9*exp(-abs(q.z)*14.));      // where a foot of hers stands, the colours run on over the boards
#endif
  }
  else if(id<2.5){ m.alb=C(224,232,224)*(.92+.12*vnoise(p.xy*9.)); m.rough=.4; }
  else if(id<3.5){ m.alb=C(206,214,204)*(.85+.2*fbm(p.xz*4.)); m.rough=.6; }
  else if(id<4.5){ vec3 q=p-vec3(1.03,0,.50); m.alb=mix(C(176,132,84),C(120,84,52),fbm(vec2(p.x*3.+p.z*3.,p.y*26.))); m.rough=.7; }
  else if(id<5.5){ m.alb=C(24,84,92)*(.92+.14*vnoise(p.xy*6.)); m.rough=.24; m.f0=.05; }
  else if(id<6.5){ m.kind=2.; m.alb=vec3(.985,.99,.99); m.f0=.030; }
  else if(id<9.5){ m.alb=C(238,188,104); m.kind=1.; m.rough=.18+.10*vnoise(p.xy*24.); }
  else if(id<12.5){ m.alb=C(242,242,236); m.f0=.05; m.rough=.05; float y=p.y-.410; if(abs(y-.066)<.0045) m.alb=C(40,76,140); }
  else if(id<13.5){ m.alb=C(150,70,24); m.f0=.03; m.rough=.02; }
  else if(id<18.5){ m.alb=C(250,214,70); m.rough=.35; }
  else if(id<19.5){ m.alb=C(214,160,86); m.rough=.4; }
  else if(id>46.){ m.alb=C(238,243,250); m.rough=.8; m.f0=.02; }
  else { m.alb=C(226,132,88); m.kind=1.; m.rough=.2; }
  return m; }

#if NIGHT==1
vec3 outdoors(){ vec3 m=LUM; m.xz=rot(TURN)*m.xz; return m; }
void light(vec3 p,out vec3 d,out float len,out vec3 e){ // the low sun behind us, or a point of the bow
  vec2 j=rnd2(); if(rnd()<.45){ d=normalize(outdoors()+.014*(vec3(j,rnd())-.5)); len=TMAX; e=LUM_C*1.25/.45;
    vec3 o=bend(p),q=bend(d); float k=-o.z/q.z; if(k>0.){ vec2 w=(o+q*k).xy; float u=(bowR(w)-R0)/(R1-R0); if(w.y>0.&&u>-.1&&u<1.1) e*=.25+2.6*spectrum(u); } return; }                                     // what comes through her is sorted by colour
  float r=mix(R0,R1,j.y),a=PI*j.x; vec3 c=back(vec3(BOW+r*vec2(cos(a),sin(a)),0)),v=c-p; len=length(v); d=v/len; e=spectrum(j.y)*(1.9*PI*.5*(R0+R1)*(R1-R0)/.55)/max(len*len,.03); len-=.004; }

vec3 glow(vec3 ro,vec3 rd,float t){                     // thin sheets of lit drops, one behind the other
  vec3 o=bend(ro),d=bend(rd),c=vec3(0);
  for(int i=ZERO;i<6;i++){ float z=(float(i)-2.5)*.022,k=(z-o.z)/d.z; if(k<0.||k>t) continue; vec2 q=(o+d*k).xy; if(q.y<0.) continue; float r=bowR(q),u=(r-R0)/(R1-R0); if(u<-1.2||u>2.) continue;
    float fall=vnoise(vec2((q.x+q.y*.07)*64.+float(i)*31.,q.y*2.3+float(i)*5.)),w=.36+.62*fbm(q*vec2(4.,2.2)+float(i)*7.)+.42*fall*fall,top=.56+.44*smoothstep(.2,1.2,q.y);
    c+=spectrum(u)*w*top*.112; c+=vec3(.80,.84,.92)*.007*exp(-abs(u-.5)*2.2)*w;
    vec2 s=q*52.+float(i)*13.7,g=floor(s),f=s-g-.5; float h=hash1(ivec2(g)+i*57); f+=.7*(vec2(hash1(ivec2(g)+19),hash1(ivec2(g)+83))-.5); if(h>.86) c+=(spectrum(clamp(u,0.,1.))*2.2+.35)*smoothstep(-.10,.06,u)*smoothstep(1.10,.94,u)*smoothstep(.085,.02,length(f))*(h-.86)*5.; }
  return c; }
#elif NIGHT==2
void light(vec3 p,out vec3 d,out float len,out vec3 e){ // the moon, or a point somewhere on her
  vec3 j=vec3(rnd2(),rnd()); if(rnd()<.22){ vec3 m=LUM; m.xz=rot(TURN)*m.xz; d=normalize(m+.010*(j-.5)); len=TMAX; e=LUM_C*4.2/.22; return; }
  float k=j.z<.72?0.:1.,x=mix(-1.35,1.75,j.x),v=-log(1.-j.y*.93)/2.1; vec3 c=vec3(x,hemY(x,k)+v,foldZ(x,k)),w=c-p; len=length(w); d=w/len;
  e=dye(v)*width(x,k)*(k<.5?1.:.45)*(3.1*2.0/(2.1*exp(-v*2.1)))/(.78*(k<.5?.72:.28)*max(len*len,.03)); len-=.004; }

vec3 glow(vec3 ro,vec3 rd,float t){
  vec3 c=vec3(0); float t0=max((rd.z>0.?-.30-ro.z:.46-ro.z)/rd.z,0.),t1=min((rd.z>0.?.46-ro.z:-.30-ro.z)/rd.z,t); if(t1<=t0) return c; t1=min(t1,t0+4.); float h=(t1-t0)/54.,s=t0+h*rnd();
  for(int i=ZERO;i<54;i++,s+=h){ vec3 p=ro+rd*s; if(p.y<.95||p.y>2.95) continue;
    for(int j=ZERO;j<2;j++){ float k=float(j),x=p.x,v=p.y-hemY(x,k); if(v<-.03) continue; float e=.01,z=foldZ(x,k),g=(foldZ(x+e,k)-z)/e,f=(p.z-z)/sqrt(1.+g*g),w=.017+.020*v; if(abs(f)>w*2.6) continue;
      float u=x*1.+.10*sin(p.y*2.+x*3.),ray=.12+.62*vnoise(vec2(u*21.,k*9.))+.95*pow(vnoise(vec2(u*58.,k*9.+4.)),2.); c+=dye(v)*(exp(-f*f/(w*w))/w)*ray*width(x,k)*(k<.5?1.:.40)*(.65+.7*vnoise(vec2(x*2.6,k+1.)))*h; } }
  return c*.36; }
#else
void light(vec3 p,out vec3 d,out float len,out vec3 e){ // a point somewhere in her: most of them low, where she is gold
  vec3 j=vec3(rnd2(),rnd()); float a=6.2832*j.x,R=.40*sqrt(-log(1.-j.y*.98)),v=j.z<.80?-log(1.-j.z/.80*.985)/7.:log(1.-(j.z-.80)/.20*.95)/9.,q=v>0.?.80*7.*exp(-v*7.)/.985:.20*9.*exp(v*9.)/.95;
  vec3 c=vec3(R*cos(a),LINE+v,R*sin(a)),w=c-p; len=length(w); d=w/len; e=layers(v)*(2.7/q)*3.4/max(len*len,.03); len-=.004; }

vec3 glow(vec3 ro,vec3 rd,float t){
  vec3 c=vec3(0); float a=-dot(ro.xz,rd.xz)/max(dot(rd.xz,rd.xz),1e-4),t0=max(a-1.3,0.),t1=min(a+1.3,t); if(t1<=t0) return c; float h=(t1-t0)/40.,s=t0+h*rnd();
  for(int i=ZERO;i<40;i++,s+=h){ vec3 p=ro+rd*s; float R2=dot(p.xz,p.xz),v=p.y-LINE; if(v>1.3||v<-.6) continue; float x=dot(p.xz,normalize(vec2(-rd.z,rd.x)));
    float ray=v>0.?.60+.80*vnoise(vec2(atan(x,v+.10)*7.,1.))*smoothstep(.02,.22,v)+.30*smoothstep(.12,.0,v):.45+1.1*vnoise(vec2(x*22.,v*90.)); c+=layers(v)*ray*exp(-R2/(.155+.16*max(v,0.)))*h*2.1; }
  // the line itself: the one place where the light is as bright as in the sky, and longer than the room
  float k=(LINE-ro.y)/rd.y,b=a; vec3 p=ro+rd*b; if(b>0.&&b<t+.5){ float v=p.y-LINE,x=dot(p.xz,normalize(vec2(-rd.z,rd.x))); c+=vec3(1.,.80,.42)*(5.5*exp(-abs(v)*310.)*exp(-x*x/.22)+1.3*exp(-abs(v)*70.)*exp(-x*x/.16)+.70*exp(-abs(v)*260.)*exp(-x*x/.70)); }
  return c; }
#endif
