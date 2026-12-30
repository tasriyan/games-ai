// The house on stilts from outside, out on the sand or in the sea. NIGHT 1, 2 and 3 are the evenings of the game, 0 is the picture on the
// first page: the blue after sunset, with one set of footprints that goes up to the stairs. None comes back.
//   uTide  steps of tide, as in the room
//   uHome  1 when the guest has gone home: then the sky has its light back and the lamp room is dark

#define STEPS 170
#define STEPK .9
#define RAYS 11
#define BOUNCES 5
#define TMAX 3000.
#define EYE vec3(0)
//OUTSIDE
#define TIDE (NIGHT==0?0.:max(tideAt(max(uTide,0.)),0.))
#if NIGHT==0
#define DEEP .125
#define FOOT 1.
#else
#define DEEP .24                                          // in the dark the footprints are only seen by the water that stands in them
#define FOOT 1.3
#endif
#define PLANE_Y TIDE
#define LAMPS
#define SMOKE
#define SUN vec3(0,1,0)
#define SUN_R .01
#define SUN_E vec3(0)
#define CLAMP 6.

const vec2 PATH0=vec2(-4.5,6.4), PATH1=vec2(5.35,16.75);            // the footprints, from out of the picture to the foot of the stairs
#define BOAT vec3(-4.6,.30+max(TIDE-.18,0.),15.2)         // she floats when there is water under her

vec2 U(vec2 a,vec2 b){ return a.x<b.x?a:b; }

// ids: 1 clapboard 2 roof 3 timber 4 lit window 5 frames 6 door 7 brass 8 lamp glass 9 brick 10 boat outside 11 boat inside 12 tide staff 13 old posts 14 lens
vec2 house(vec3 q){
  float b=sdBox(q-vec3(0,5.,-1.2),vec3(3.6,5.6,5.)); if(b>1.) return vec2(b,3.);
  vec2 r=vec2(1e3,3.);
  // legs, braces, deck
  if(q.y<3.6){
    vec3 l=vec3(abs(abs(q.x)-1.45)-1.45,q.y-1.35,abs(q.z+.1)-2.15); r=U(r,vec2(sdCyl(l,.125,1.4),3.));
    vec3 x=vec3(q.z<0.?q.x:abs(q.x),q.y,abs(q.z+.1)-2.15); r=U(r,vec2(min(sdCap(x,vec3(.05,.55,0),vec3(2.85,2.35,0),.05),sdCap(x,vec3(.05,2.35,0),vec3(2.85,.55,0),.05)),3.));
    float dk=sdBox(q-vec3(0,2.78,-.25),vec3(3.3,.07,2.75)); r=U(r,vec2(dk,3.));
    r=U(r,vec2(sdBox(vec3(q.x,q.y-2.62,abs(q.z+.1)-2.15),vec3(3.25,.10,.07)),3.));
  }
  // rail round the deck, open where the stairs come up
  { vec3 k=q; float o=step(-2.85,k.x)*step(k.x,-1.75)*step(k.z,-2.5);
    vec3 a=vec3(k.x-.55*clamp(round(k.x/.55),-6.,6.),k.y-3.32,k.z+2.93); float f=min(sdBox(a,vec3(.025,.48,.025)),sdBox(vec3(k.x,k.y-3.82,k.z+2.93),vec3(3.3,.035,.05)));
    float gate=abs(k.x+2.3)-.60; f=max(f,-gate);
    vec3 c=vec3(abs(k.x)-3.24,k.y-3.32,k.z-.55*clamp(round(k.z/.55),-5.,4.)); f=min(f,min(sdBox(c,vec3(.025,.48,.025)),sdBox(vec3(abs(k.x)-3.24,k.y-3.82,k.z+.25),vec3(.05,.035,2.7))));
    r=U(r,vec2(f,3.)); }
  // eleven steps down to the sand
  { vec3 s=q-vec3(-2.3,2.72,-3.12); float i=clamp(round(-s.z/.275),0.,10.); vec3 t=vec3(s.x,s.y+.255*i,s.z+.275*i);
    float f=sdBox(t,vec3(.56,.026,.16)); vec3 sr=vec3(abs(s.x)-.57,s.yz-vec2(-1.33,-1.44)); sr.yz=rot(-.747)*sr.yz; f=min(f,sdBox(sr,vec3(.028,.115,2.02)));
    vec3 e=vec3(abs(s.x)-.57,s.y,s.z);
    f=min(f,sdCap(e,vec3(0,1.02,-.02),vec3(0,-1.70,-2.96),.030));
    float j=clamp(round(-s.z/1.1),0.,2.); vec3 w=vec3(e.x,s.y+1.02*j-.5,s.z+1.1*j); f=min(f,sdBox(w,vec3(.022,.52,.022))); f=min(f,sdBox(vec3(e.x,s.y+2.19,s.z+2.93),vec3(.042,.56,.042))-.008);
    r=U(r,vec2(f,3.)); }
  // walls and gable, with overlapping boards
  { vec3 w=q-vec3(.2,4.12,.35); float bd=fract(q.y/.17); float d=sdBox(w,vec3(2.5,1.32,1.75));
    float g=max(max(abs(w.x)-2.5,5.3-q.y),dot(vec2(abs(w.z),q.y-6.82),normalize(vec2(1.62,2.15)))); d=min(d,g)-.012*bd;
    float win=min(sdBox(vec3(abs(q.x-.2)-1.55,q.y-4.32,q.z+1.4),vec3(.42,.55,.10)),sdBox(q-vec3(-2.3,4.32,.45),vec3(.10,.55,.42)));
    win=min(win,sdBox(q-vec3(-2.3,5.95,.35),vec3(.10,.26,.26)));
    float dr=sdBox(q-vec3(.2,3.92,-1.4),vec3(.45,1.02,.10));
    d=max(d,-min(win,dr)); r=U(r,vec2(d*.92,1.));
    r=U(r,vec2(min(sdBox(vec3(abs(q.x-.2)-1.55,q.y-4.32,q.z+1.345),vec3(.42,.55,.012)),min(sdBox(q-vec3(-2.245,4.32,.45),vec3(.012,.55,.42)),sdBox(q-vec3(-2.245,5.95,.35),vec3(.012,.26,.26)))),4.));
    vec3 f1=vec3(abs(q.x-.2)-1.55,q.y-4.32,q.z+1.43); float fr=max(sdBox(f1,vec3(.51,.64,.035)),-sdBox(f1,vec3(.42,.55,.2)));
    fr=min(fr,min(sdBox(f1,vec3(.018,.55,.03)),sdBox(vec3(f1.x,abs(f1.y)-.19,f1.z),vec3(.42,.018,.03))));
    vec3 f2=vec3(q.z-.45,q.y-4.32,q.x+2.33); fr=min(fr,max(sdBox(f2,vec3(.51,.64,.035)),-sdBox(f2,vec3(.42,.55,.2)))); fr=min(fr,min(sdBox(f2,vec3(.018,.55,.03)),sdBox(vec3(f2.x,abs(f2.y)-.19,f2.z),vec3(.42,.018,.03))));
    vec3 f3=vec3(q.z-.35,q.y-5.95,q.x+2.33); fr=min(fr,max(sdBox(f3,vec3(.33,.33,.035)),-sdBox(f3,vec3(.26,.26,.2))));
    vec3 f4=q-vec3(.2,3.92,-1.43); fr=min(fr,max(sdBox(f4,vec3(.54,1.11,.04)),-sdBox(f4,vec3(.45,1.02,.2))));
    r=U(r,vec2(fr,5.));
    vec3 dp=q-vec3(.2,3.92,-1.36); float pd=sdBox(dp,vec3(.45,1.02,.03)); vec2 pp=vec2(abs(dp.x)-.21,abs(dp.y+.35)-.3); pd+=.012*step(sdBox2(pp,vec2(.13,.2)),0.); r=U(r,vec2(pd,6.));
    r=U(r,vec2(sdBox(dp-vec3(0,.55,-.03),vec3(.26,.24,.012)),4.));
    r=U(r,vec2(length(dp-vec3(.34,-.1,-.08))-.035,7.)); }
  // roof
  { vec2 z=vec2(abs(q.z-.35),q.y-6.95); vec2 d=normalize(vec2(2.35,-1.77)); float u=dot(z,d),v=dot(z,vec2(-d.y,d.x)); float row=fract(u/.21);
    float f=max(max(abs(v)-.055-.016*row,u-2.92),max(-u,abs(q.x-.2)-2.86)); r=U(r,vec2(f*.9,2.)); }
  // chimney
  r=U(r,vec2(min(sdBox(q-vec3(-1.45,6.95,1.05),vec3(.23,.85,.23)),sdBox(q-vec3(-1.45,7.78,1.05),vec3(.29,.06,.29))),9.));
  r=U(r,vec2(sdCyl(q-vec3(-1.45,7.97,1.05),.11,.14),9.));
  // the lamp room, with its lens
  { vec3 l=q-vec3(1.35,0,.35); float R=length(l.xz);
    r=U(r,vec2(sdBox(l-vec3(0,6.75,0),vec3(.80,.52,.80))-.01*fract(q.y/.17),1.));
    r=U(r,vec2(min(sdCyl(l-vec3(0,7.31,0),1.02,.045),sdCyl(l-vec3(0,8.72,0),.86,.05)),5.));
    float a=atan(l.x,l.z),n=6.2832/10.; a-=n*round(a/n); vec3 m=vec3(sin(a)*R,l.y-8.02,cos(a)*R); r=U(r,vec2(sdBox(m-vec3(0,0,.70),vec3(.022,.70,.022)),5.));
    float a2=atan(l.x,l.z),n2=6.2832/16.; a2-=n2*round(a2/n2); vec3 rl=vec3(sin(a2)*R,l.y-7.58,cos(a2)*R-.98); r=U(r,vec2(min(sdCyl(rl,.014,.27),sdTorus(l-vec3(0,7.84,0),.98,.02)),3.));
    float ls=sdEll(l-vec3(0,7.98,0),vec3(.34,.50,.34))+.018*sin(l.y*52.); r=U(r,vec2(ls*.7,14.));
    r=U(r,vec2(sdCone(l-vec3(0,9.06,0),.92,.10,.32),2.));
    r=U(r,vec2(min(length(l-vec3(0,9.48,0))-.13,sdCap(l,vec3(0,9.4,0),vec3(0,10.35,0),.018)),7.));
    vec3 v=l-vec3(0,10.2,0); v.xz=rot(.35)*v.xz;
#if NIGHT>0
    v.x=-v.x;                                                      // the smoke drifts to the right, so the fish must look to the left
#endif
    float fish=sdEll(v-vec3(.04,0,0),vec3(.40,.125,.03)); fish=min(fish,max(sdBox(v-vec3(-.44,0,0),vec3(.13,.17,.012)),abs(v.y)-.03-(-.33-v.x)*.62)); r=U(r,vec2(fish*.8,7.)); }
  return r; }

vec2 boat(vec3 q){                                                 // about four metres, lying over on her side
  float b=length(q*vec3(.5,1.,1.))-1.35; if(b>.8) return vec2(b,10.);
  q.xz=rot(.52)*q.xz; q.yz=rot(-.27)*q.yz; q.xy=rot(.035)*q.xy;
  float x=q.x/2.05, w=.80*pow(max(1.-x*x*(x>0.?1.:.80),0.0001),.62), sheer=.40+.17*x*x*(x>0.?1.35:.8);
  float dep=.62*pow(max(1.-x*x*.86,0.001),.45);
  float y=(q.y-sheer)/dep;                                         // 0 at the gunwale, -1 at the keel
  float hw=w*pow(clamp(1.+y,0.0001,1.),.42);
  float side=(abs(q.z)-hw)*.62;
  float outer=max(max(side,q.y-sheer),abs(q.x)-2.05); outer=max(outer,-(q.y-sheer+dep)*.8);
  float inner=max((abs(q.z)-hw+.075)*.62,-(q.y-sheer+dep-.07)); inner=max(inner,abs(q.x)-1.9);
  float lap=.010*fract((q.y-sheer)*6.8);
  float d=max(outer-lap*.6,-inner);
  vec2 r=vec2(d*.8,inner<.03&&q.y<sheer-.01?11.:10.);
  float seat=min(sdBox(q-vec3(-.55,.20,0),vec3(.13,.02,.70)),sdBox(q-vec3(.62,.24,0),vec3(.13,.02,.62))); r=U(r,vec2(max(seat,(abs(q.z)-hw)*.62),11.));
  float keel=sdBox(q-vec3(0,sheer-dep-.03,0),vec3(1.75,.055,.025)); r=U(r,vec2(keel,11.));
  r=U(r,vec2(min(sdCap(q,vec3(-1.35,.46,-.42),vec3(1.55,.50,.10),.024),sdBox(q-vec3(1.72,.51,.13),vec3(.26,.012,.075))),3.));
  return r; }

#if NIGHT==2
float snow(vec3 q){                                       // on both sides of the roof, along the rail, on the steps and on the cap of the lamp room
  float d=1e3; float b=sdBox(q-vec3(0,5.,-1.2),vec3(3.6,5.6,5.)); if(b>1.) return b;
  { vec2 z=vec2(abs(q.z-.35),q.y-6.95),k=normalize(vec2(2.35,-1.77)); float u=dot(z,k),v=dot(z,vec2(-k.y,k.x)),h=.085+.085*fbm(vec2(q.x*1.3,u*1.6+9.))+.05*smoothstep(2.3,2.9,u); h*=smoothstep(.36,.62,fbm(vec2(q.x*.8+4.,u*.7+sign(q.z-.35)*3.))+.18); d=min(d,max(max(v-.055-h,-v),max(max(u-2.95-.03*vnoise(vec2(q.x*5.,1.)),-u),abs(q.x-.2)-2.88))*.7); }
  { float w=.030*vnoise(q.xz*3.)+.028; d=min(d,max(sdBox(q-vec3(0,3.865,-2.93),vec3(3.3,.01,.05))-w,-(abs(q.x+2.3)-.60))); d=min(d,sdBox(vec3(abs(q.x)-3.24,q.y-3.865,q.z+.25),vec3(.05,.01,2.7))-w); d=min(d,sdBox(q-vec3(0,2.86,-2.35),vec3(3.25,.012,.55))-.02-.03*fbm(q.xz*2.)); }
  { vec3 s=q-vec3(-2.3,2.72,-3.12); float i=clamp(round(-s.z/.275),0.,10.); vec3 t=vec3(s.x,s.y+.255*i-.030,s.z+.275*i); float foot=smoothstep(.13,.20,length(vec2(abs(s.x-.08)-.13,t.z)*vec2(1.,.8))); d=min(d,(sdBox(t,vec3(.53,.004,.13))-.022*foot)*.8); }
  { vec3 l=q-vec3(1.35,0,.35); d=min(d,sdCone(l-vec3(0,9.09,0),.93,.11,.32)-.03-.03*vnoise(vec2(atan(l.x,l.z)*3.,l.y*4.))); d=min(d,sdBox(vec3(q.x+1.45,q.y-7.86,q.z-1.05),vec3(.27,.01,.27))-.03); }
  return d; }
#endif
vec2 map(vec3 p){
  vec3 q=p-HOUSE; q.xz=rot(TURN)*q.xz; vec2 r=house(q);
#if NIGHT==2
  r=U(r,vec2(snow(q),15.));
#endif
  r=U(r,boat(p-BOAT));
  // a tide staff by the stairs
  { vec3 s=p-vec3(-1.05,0,19.4); s.xy=rot(.03)*s.xy; r=U(r,vec2(sdBox(s-vec3(0,1.75,0),vec3(.10,1.8,.045)),12.)); r=U(r,vec2(sdCap(s,vec3(0,0,.12),vec3(0,3.9,.12),.07),13.)); }
  // what is left of a jetty, walking out to sea
  { vec3 s=p-vec3(-9.6,0,20.); s.xz=rot(-.16)*s.xz; float i=clamp(round(s.z/2.9),0.,20.); vec3 t=vec3(abs(s.x)-.95,s.y,s.z-2.9*i); float side=s.x>0.?1.:0.; float h=1.25+.8*hash1(ivec2(int(i)*2+int(side),3))-.02*i; t.x+=.10*(hash1(ivec2(int(i),9))-.5); t.xy=rot(.07*(hash1(ivec2(int(i),int(side)+5))-.5)*2.)*t.xy;
    r=U(r,vec2(sdCyl(t-vec3(0,h*.5,0),.12-.012*t.y,h*.5+.1)*.8,13.));
    float bm=hash1(ivec2(int(i),21)); if(bm>.62) r=U(r,vec2(sdBox(vec3(s.x,s.y-1.12,t.z),vec3(1.15,.05,.08)),13.)); }
#if NIGHT>0
  { vec3 s=p-vec3(-9.6,0,20.); s.xz=rot(-.16)*s.xz; float i=clamp(round((s.z-24.)/5.6),0.,11.); vec3 t=vec3(s.x+12.-1.35*i,s.y,s.z-24.-5.6*i); float h=3.1+.7*hash1(ivec2(int(i)+28,5)); r=U(r,vec2(sdCyl(t-vec3(0,h*.5,0),.085,h*.5)*.8,13.)); }
#endif
  return r; }

float prints(vec2 p){                                              // how deep a foot has pressed here
  vec2 d=PATH1-PATH0; float L=length(d); d/=L; vec2 w=p-PATH0; float u=dot(w,d),v=dot(w,vec2(-d.y,d.x)); v+=.22*sin(u*.55+.8);
  if(abs(v)>.5||u<-.5||u>L+.2) return 0.;
  float st=.70,i=round(u/st),sg=mod(i,2.)<.5?1.:-1.; vec2 q=vec2(u-i*st+.05*(hash1(ivec2(int(i),2))-.5),v-sg*.135); q=rot(sg*.13)*q/FOOT;
#if NIGHT>0
  float a=length((q-vec2(.085,0.))/vec2(.118,.078-.10*q.x*q.x)),b=length((q-vec2(-.138,0.))/vec2(.062,.058)),c=min(a,b);     // a boot: sole and heel
#else
  float a=length((q-vec2(.075,0.))/vec2(.150,.090)),b=length((q-vec2(-.125,0.))/vec2(.085,.075)),c=min(a,b);
#endif
  return smoothstep(1.12,.82,c)-.30*smoothstep(1.75,1.2,c)*smoothstep(1.05,1.2,c); }

float ground(vec2 p){                                               // water lies wherever this is below nought
  float big=fbm(p*vec2(.13,.30)+3.7)-.5;
  vec2 d=normalize(PATH1-PATH0),w=p-PATH0; float v=dot(w,vec2(-d.y,d.x));
  float bar=.075*exp(-v*v/7.)+.05*exp(-dot(p-BOAT.xz,p-BOAT.xz)/9.);                         // the firm way across, and where the boat sits
  vec2 u=p-vec2(5.6,20.5); float scour=-.085*exp(-dot(u*vec2(1.,1.15),u*vec2(1.,1.15))/16.);   // a pool the current has dug round the legs
  float h=.020+big*.30+bar+scour;
  float a=vnoise(p*.9+2.)*2.6+vnoise(p*2.7)*1.1, rp=sin(p.y*43.+p.x*7.+a*2.2); rp=1.-abs(rp)*.0-pow(.5+.5*rp,1.6);
  h+=.0062*rp*smoothstep(-.05,.03,h)*(.45+.9*vnoise(p*.55+8.));
  return h+.0012*(vnoise(p*52.)-.5)-DEEP*prints(p); }

#if NIGHT==0
vec3 sky(vec3 rd){
  float e=max(rd.y,0.),az=atan(rd.x,rd.z),g=exp(-pow((az+.42)/.85,2.));
  vec3 c=mix(mix(C(214,118,92),C(255,150,70),g)*1.05,mix(C(178,136,150),C(250,190,130),g),smoothstep(0.,.055,e));
  c=mix(c,C(88,140,168),smoothstep(.03,.19,e)); c=mix(c,C(28,70,124),smoothstep(.14,.40,e)); c=mix(c,C(9,22,58),smoothstep(.34,.85,e));
  // bars of cloud with the last colour on their undersides
  vec2 q=vec2(az*1.7,e*13.); float d=fbm(q+vec2(3.4,1.6)),lo=fbm(q+vec2(3.4,1.38)); float k=smoothstep(.52,.70,d)*smoothstep(.008,.05,e)*smoothstep(.36,.12,e);
  c=mix(c,mix(C(58,74,112),mix(C(232,120,104),C(255,166,96),g),clamp((d-lo)*7.+.42,0.,1.)*smoothstep(.30,.04,e)),k*.85);
  // stars
  vec2 s=vec2(az,asin(clamp(rd.y,-1.,1.)))*230.; vec2 f=fract(s)-.5; float h=hash1(ivec2(floor(s))); f+=.6*(vec2(hash1(ivec2(floor(s))+77),hash1(ivec2(floor(s))+133))-.5);
  c+=vec3(.9,.95,1.)*smoothstep(.962,1.,h)*1.9*smoothstep(.13,.02,length(f))*smoothstep(.17,.42,e);
  return c*.62; }
#elif NIGHT==1
vec3 spectrum(float u){ vec3 c=vec3(0); vec4 k[7]=vec4[7](vec4(.50,.07,1.,.05),vec4(.05,.20,1.1,.23),vec4(.0,.62,.50,.40),vec4(.10,.85,.05,.54),vec4(.95,.78,.02,.69),vec4(1.,.34,.01,.82),vec4(1.1,.03,.03,.96)); for(int i=ZERO;i<7;i++){ float x=(u-k[i].w)/.10; c+=k[i].rgb*exp(-x*x); } return c; }
vec3 sky(vec3 rd){ vec3 c=skyW(rd);
  if(uHome>.5){ float a=acos(clamp(dot(rd,-LUM),-1.,1.)),k=smoothstep(-.02,.05,rd.y+.02); float n=.80+.40*fbm(vec2(atan(rd.x,rd.z)*5.,rd.y*9.)); c=mix(c,c*1.35+C(150,146,136)*.05,smoothstep(.700,.690,a)*k);                           // inside the bow the sky is lighter
    c+=spectrum((a-.700)/.052)*.44*n*k; c+=spectrum(1.-(a-.885)/.075)*.070*n*k; }
  return c; }
#elif NIGHT==2
vec3 sky(vec3 rd){ vec3 c=skyW(rd);
  if(uHome>.5&&rd.y>0.){ float az=atan(rd.x,rd.z),el=asin(clamp(rd.y,-1.,1.));
    for(int i=ZERO;i<4;i++){ float k=float(i),hem=.120+.074*k+(.046-.005*k)*sin(az*(3.1+k*.8)+k*2.1+.6)+.020*sin(az*9.+k*4.)+.05*(az+.1)*(k-1.),x=az+.040*sin(el*14.+k*3.+az*6.),v=el-hem; if(v<-.03) continue;
      float ray=.10+.55*vnoise(vec2(x*46.,k*9.))+1.05*pow(vnoise(vec2(x*120.,k*7.+3.)),2.2),far=exp(-max(v,0.)*(11.5-k*1.4))*smoothstep(-.010,.012,v),on=smoothstep(.30,.72,vnoise(vec2(az*2.9+k*5.3,2.))+.16);
      vec3 q=mix(C(96,255,140),C(60,210,200),smoothstep(.03,.12,v)); q=mix(q,C(132,70,255),smoothstep(.07,.22,v)); c+=q*far*ray*on*(.50-.08*k); c+=C(255,80,170)*.16*exp(-pow((v-.001)/.007,2.))*on*ray; }
    c+=C(80,200,150)*.035*smoothstep(0.,.1,el); }
  return c; }
#else
vec3 sky(vec3 rd){ if(uHome<.5) return skyW(rd);
  float e=max(rd.y,0.),az=atan(rd.x,rd.z),g=exp(-pow((az+.30)/.62,2.));
  vec3 c=mix(C(255,176,82),C(250,120,84),smoothstep(.0,.05,e)); c=mix(mix(C(196,104,100),C(228,120,96),.5),c,.35+.65*g); c=mix(c,mix(C(186,104,128),C(236,130,122),g),smoothstep(.035,.115,e)); c=mix(c,mix(C(84,94,150),C(136,112,160),g),smoothstep(.09,.22,e)); c=mix(c,C(38,66,126),smoothstep(.18,.42,e)); c=mix(c,C(12,24,66),smoothstep(.36,.95,e));
  vec2 q=vec2(az*2.0,e*17.); float d=fbm(q+vec2(5.4,2.6)),lo=fbm(q+vec2(5.4,2.34)),k=smoothstep(.50,.66,d)*smoothstep(.012,.05,e)*smoothstep(.34,.12,e); c=mix(c,mix(C(92,78,120),mix(C(238,112,104),C(255,186,96),g),clamp((d-lo)*7.+.45,0.,1.)),k*.88);
  c+=C(255,190,100)*(1.7*exp(-pow(az+.30,2.)*26.)*exp(-e*44.)+.9*exp(-pow(az+.30,2.)*150.)*exp(-e*80.));                    // just before the sun
  c+=stars(rd,1.)*.35*smoothstep(.24,.5,e); if(rd.y>-.004) c+=boats(az,rd.y)*.30; return c*.86; }
#endif
vec3 sunDisc(vec3 rd){ return vec3(0); }

#if NIGHT==1
#define SMOKES (mix(C(150,140,128),C(196,176,150),smoothstep(0.,4.,y))*.52)
#elif NIGHT==2
#define SMOKES (mix(C(104,120,160),C(150,168,206),smoothstep(0.,4.,y))*.30)
#elif NIGHT==3
#define SMOKES (mix(C(52,54,78),C(70,66,96),smoothstep(0.,4.,y))*(uHome>.5?.9:.22))
#else
#define SMOKES (mix(C(104,98,120),C(168,150,160),smoothstep(0.,4.,y))*.40)
#endif
vec4 smoke(vec3 ro,vec3 rd,float t){
  vec4 r=vec4(0,0,0,1);
  // smoke from the chimney, drawn where the line of sight passes the house
  vec3 c0=vec3(-1.45,8.12,1.05); c0.xz=c0.xz*rot(TURN); c0+=HOUSE; float ts=(c0.z-ro.z)/rd.z;
  if(ts>0.&&ts<t){ vec3 p=ro+rd*ts; float y=p.y-c0.y; if(y>0.&&y<9.){ float x=p.x-c0.x-(.10*y*y*.62+.16*sin(y*1.5+.5)*min(y,1.)); float w=.10+.17*y; float n=fbm(vec2(p.x*1.15-y*.5,p.y*.8)+9.); float k=exp(-x*x/(w*w))*smoothstep(.0,.2,y)*smoothstep(8.,1.6,y)*smoothstep(.12,.52,n)*.85; r=vec4(r.rgb*(1.-k)+SMOKES*k,r.a*(1.-k)); } }
  return r; }
#if NIGHT==1
#define HAZE (C(150,146,134)*.52)
#elif NIGHT==2
#define HAZE (C(66,92,134)*.36)
#elif NIGHT==3
#define HAZE (uHome>.5?C(196,120,110)*.34:C(24,31,58)*.5)
#else
#define HAZE (C(150,140,150)*.36)
#endif
vec4 air(vec3 ro,vec3 rd,float t){ float a=max(exp(-max(t-18.,0.)*.0042),.35); vec4 s=smoke(ro,rd,t); return vec4(HAZE*(1.-a)*s.a+s.rgb,a*s.a); }

void light(vec3 p,out vec3 d,out float len,out vec3 e){            // two front windows, the one at the side, the lamp room, and the sun or the moon
  float u=rnd(),w=1.; vec3 c,nn; float A=1.;
#if NIGHT==1||NIGHT==2
  if(u<.55){ d=normalize(LUM+(NIGHT==1?.010:.008)*(vec3(rnd2(),rnd())-.5)); len=TMAX; e=LUM_C*(NIGHT==1?1.25:2.5)/.55; return; } u=(u-.55)/.45; w=.45;
#endif
  if(u<.22){ w*=.22; vec3 v; c=vec3(1.35,8.0,.35)+.30*(vec3(rnd2(),rnd())-.5); c.xz=c.xz*rot(TURN); c+=HOUSE; v=c-p; len=length(v); d=v/len; e=(NIGHT==0?C(255,170,80)*2.4:uHome>.5?vec3(0):vec3(.90,.95,1.)*(NIGHT==3?60.:5.))/(len*len+.3)/w; len-=.6; return; } u=(u-.22)/.78*3.; w*=.26;
  if(u<1.){ c=vec3(-1.35,4.32,-1.62); nn=vec3(0,0,-1); } else if(u<2.){ c=vec3(1.75,4.32,-1.62); nn=vec3(0,0,-1); } else { c=vec3(-2.52,4.32,.45); nn=vec3(-1,0,0); A=.9; }
  vec2 j=(rnd2()-.5)*vec2(.7,.9); c+=abs(nn.z)>.5?vec3(j.x,j.y,0):vec3(0,j.y,j.x);
  c.xz=c.xz*rot(TURN); nn.xz=nn.xz*rot(TURN); c+=HOUSE; vec3 v=c-p; len=length(v); d=v/len; float k=max(-dot(d,nn),0.);
  e=C(255,176,84)*(7.*A*k/(len*len+.05))/w; len-=.02; }

Mat material(vec3 p,inout vec3 n,vec3 rd,float id,float t){
  Mat m=Mat(vec3(.5),vec3(0),.04,.6,0.);
  if(id<.5){
    if(p.z>66.+6.*fbm(vec2(p.x*.05,2.))){                          // the sea, a long way out
      float z=p.z; m.alb=C(24,60,84)*.5; m.f0=.02; m.rough=.05; float k=clamp(120./z,.05,1.); n=normalize(vec3((vnoise(vec2(p.x*.5,z*.9))-.5)*.22*k,1.,(vnoise(vec2(p.x*.32,z*1.4)+5.)-.5)*.42*k));
      float f=smoothstep(.62,.80,fbm(vec2(p.x*.06,z*.40)))*smoothstep(105.,68.,z); m.alb=mix(m.alb,vec3(.8),f); m.f0*=1.-f; return m; }
#if NIGHT>0
    if(TIDE>.05){ float a=min(1.,TIDE*2.),k=clamp(30./t,.05,1.); m.alb=mix(C(96,86,84),NIGHT==1?C(52,92,92):C(24,56,78),clamp(TIDE*.9,0.,1.))*(NIGHT==1?.6:.45); m.f0=.021; m.rough=0.; vec2 w=p.xz; w.y+=.6*fbm(w*.35); n=normalize(vec3((fbm(vec2(w.x*.9,w.y*1.7))-.48)*.20*k*a,1.,(fbm(vec2(w.x*.7,w.y*2.4)+5.)-.48)*.34*k*a)); return m; }
#endif
    float h=ground(p.xz),e=.012+t*.0006,lv=-.004; vec2 g=(vec2(ground(p.xz+vec2(e,0)),ground(p.xz+vec2(0,e)))-h)/e;
    float wet=smoothstep(.085,.0,h-lv),film=smoothstep(.012,.0,h-lv);
    if(h<lv){ m.alb=mix(C(126,106,90),C(64,62,64),smoothstep(0.,.07,lv-h))*.75; m.f0=.022; m.rough=0.; n=normalize(vec3((vnoise(p.xz*3.1)-.5)*.006,1.,(vnoise(p.xz*3.1+7.)-.5)*.006)); }
    else { m.alb=mix(C(228,204,172),C(168,142,116),wet)*(.84+.30*vnoise(p.xz*60.)); m.f0=mix(.02,.035,film); m.rough=mix(mix(.95,.60,wet),.14,film); n=normalize(vec3(-g.x,1.,-g.y)); }
#if NIGHT==2
    if(h<lv){ float k=smoothstep(.30,.62,fbm(p.xz*2.3)); m.alb=mix(m.alb,C(176,200,226)*.8,k*.8); m.rough=mix(.02,.30,k); m.f0=.035; }                      // the pools have a skin of ice, and frost lies on the sand
    else m.alb=mix(m.alb,vec3(.80,.87,.96),.78*(1.-wet)*smoothstep(.25,.6,fbm(p.xz*1.1+3.)+.15));
#endif
    return m; }
  if(id<1.5){ float w=fbm(p.xy*1.7); m.alb=mix(C(214,222,222),C(170,186,192),w); m.alb*=.88+.12*hash1(floor(p.y/.17)); }
  else if(id<2.5){ m.alb=mix(C(66,70,84),C(44,48,62),vnoise(p.xz*4.)); m.rough=.5; }
  else if(id<3.5){ m.alb=mix(C(120,104,90),C(78,66,58),fbm(p.xy*3.+p.z)); m.alb=mix(m.alb,C(34,52,40),smoothstep(1.7,.9,p.y)*.75); m.rough=mix(.6,.25,smoothstep(1.7,1.2,p.y)); }
  else if(id<4.5){ vec3 q=p-HOUSE; q.xz=rot(TURN)*q.xz; float y=(q.y-3.77)/1.1; float cur=smoothstep(.30,.34,abs(fract((abs(q.z+1.345)<.05?abs(q.x-.2)-1.55:q.z-.45)/.84+.5)-.5)+.10*(1.-y)); m.alb=vec3(.02); m.emit=mix(C(255,196,104),C(255,150,60),clamp(1.-y,0.,1.)*.6)*mix(3.0,1.15,cur)*(.85+.3*vnoise(q.xy*5.)); m.f0=.04; m.rough=.05; }
  else if(id<5.5){ m.alb=C(232,232,226); }
  else if(id<6.5){ m.alb=C(160,44,36); m.rough=.4; }
  else if(id<7.5){ m.alb=C(226,170,84); m.metal=1.; m.rough=.3; }
  else if(id<8.5){ m.alb=C(20,28,38); m.f0=.10; m.rough=.03; }
  else if(id<9.5){ m.alb=C(140,74,60)*(.8+.4*vnoise(p.xy*9.)); }
  else if(id<10.5){ vec3 q=p-BOAT; m.alb=mix(C(226,226,218),C(188,60,44),smoothstep(.02,.0,abs(fract(q.y*1.)-.5)-.0)*0.); float w=fbm(p.xy*4.); m.alb*=.85+.25*w; m.alb=mix(m.alb,C(38,84,116),step(p.y,.36)*.9); m.rough=.4; }
  else if(id<11.5){ m.alb=mix(C(150,112,78),C(112,80,56),fbm(p.xz*vec2(5.,2.)));}
  else if(id<12.5){ float k=floor(p.y/.25); m.alb=mod(k,2.)<.5?C(236,232,220):C(196,46,38); if(p.y<1.5) m.alb*=mix(C(120,140,120),vec3(1.),smoothstep(1.1,1.5,p.y)); }
  else if(id<13.5){ m.alb=mix(C(92,78,68),C(40,44,40),smoothstep(1.2,.3,p.y)); m.rough=.4; }
  else if(id<14.5){ float k=.5+.5*sin((p.y-HOUSE.y)*52.); m.alb=C(190,170,130)*.6; m.f0=.10; m.rough=.12; m.emit=C(255,150,60)*(.35+.9*k)*exp(-pow((p.y-7.98)/.30,2.))*1.5;
#if NIGHT>0
    m.emit=uHome>.5?vec3(0):vec3(.86,.93,1.)*(.7+.6*k)*exp(-pow((p.y-7.98)/.36,2.))*3.4;
#endif
  }
  else { m.alb=C(236,242,250); m.rough=.8; m.f0=.02; m.emit=C(74,98,150)*.16; n=normalize(n+.22*(vec3(vnoise(p.xz*90.),vnoise(p.xy*90.+9.),vnoise(p.yz*90.+5.))-.5)); }
  return m; }
