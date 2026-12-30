// What lies outside the glass: the sand or the water over it, what is left of a jetty, a line of marker poles, and a sky.
// SKY says which night it is: 1 rain and sun at once, 2 a hard frost, 3 a morning that doesn't come.
// Every sky lacks one light. The renderer uses this file to light the room, and the page uses it to draw the window while you look.
// EYE is where the scene's own nought stands above the sand, HOUSE and TURN are where the house stands on it. uTime is in seconds, 0 for a still.

const vec3 HOUSE=vec3(5.3,0,23.5); const float TURN=.40;
vec3 toW(vec3 v){ v.xz=v.xz*rot(TURN); return v; }

float tideAt(float k){ return k<1.?mix(-.004,.05,k):k<2.?mix(.05,.22,k-1.):k<3.?mix(.22,.55,k-2.):.55+(k-3.)*.44; }      // how high the water stands above the sand

float gSkyIn=0.;                                        // set while the sky is looked up in something that mirrors it: 1 the sea, which draws the stars out long and faint, 2 wet sand, which has only the glow
vec3 stars(vec3 rd,float much){                          // two sizes of them, thinning out towards the horizon
  if(gSkyIn>1.5) return vec3(0); vec2 a=vec2(atan(rd.x,rd.z),asin(clamp(rd.y,-1.,1.))*(gSkyIn>.5?.30:1.)); vec3 c=vec3(0);
  for(int k=0;k<2;k++){ float n=k==0?150.:330.; vec2 s=a*n,i=floor(s),f=s-i-.5; ivec2 q=ivec2(i)+k*911; float h=hash1(q); f+=.6*(vec2(hash1(q+77),hash1(q+133))-.5);
    float tw=.75+.25*sin(uTime*(1.5+3.*hash1(q+5))+h*900.); c+=mix(vec3(.72,.84,1.),vec3(1.,.90,.76),hash1(q+31))*smoothstep(1.-.055*much,1.,h)*smoothstep(k==0?.16:.24,.03,length(f))*tw*(k==0?1.:.55); }
  return c*smoothstep(.0,.10,rd.y)*(gSkyIn>.5?.55:1.); }

#if SKY==1
// The sun is low and behind the house; over the sea hangs a wall of rain. Between the two there ought to be something.
const vec3 LUM=vec3(-.612,.176,-.771);
const vec3 LUM_C=vec3(1.,.70,.40)*2.9;
vec3 skyLight(vec3 rd){ float e=rd.y; if(e<0.) return C(206,158,104)*.62; vec3 c=mix(C(202,200,176),C(92,108,124),smoothstep(0.,.15,e)); return mix(c,C(120,134,146),smoothstep(.2,.8,e)); }
vec3 skyW(vec3 rd){
  float e=max(rd.y,0.),az=atan(rd.x,rd.z),t=uTime*.010; vec2 q=vec2(az*3.2+t,e*10.);
  float n=fbm(q*vec2(1.,.8)+vec2(2.7,0.)),m=fbm(q*vec2(2.4,2.)+vec2(7.1-t,3.));
  vec3 c=mix(C(78,92,112),C(40,52,72),smoothstep(.30,.68,n)); c=mix(c,C(128,136,142),smoothstep(.50,.82,m)*.38*smoothstep(.02,.2,e)); c=mix(c,C(150,140,132),smoothstep(.16,.6,e)*.30);
  float shaft=fbm(vec2(az*15.+e*5.+t*3.,e*1.3)),veil=smoothstep(.34,.66,shaft)*smoothstep(.30,.0,e); c=mix(c,C(152,150,142),veil*.50);                  // rain falling out of it, with the light on it
  c=mix(c,C(222,206,164),smoothstep(.040,.0,e-.012*fbm(vec2(az*9.,1.)))*.85);
  return c*.66; }
#elif SKY==2
// A full moon, frost on everything, and not another light in the sky, although one was promised.
#define MOON_AT vec2(-.275,.158)
const vec3 LUM=vec3(-.2681,.1560,.9507);
const vec3 LUM_C=vec3(.62,.78,1.)*.34;
vec3 skyLight(vec3 rd){ float e=abs(rd.y); vec3 c=mix(C(62,86,128),C(16,26,58),smoothstep(0.,.5,e)); return c*(rd.y<0.?1.1:1.)*.9+C(190,214,250)*.9*smoothstep(.985,1.,dot(rd,LUM)); }
vec3 skyW(vec3 rd){
  float e=max(rd.y,0.),az=atan(rd.x,rd.z); vec3 c=mix(C(66,92,134),C(26,42,84),smoothstep(0.,.13,e)); c=mix(c,C(10,18,48),smoothstep(.10,.42,e)); c=mix(c,C(4,8,26),smoothstep(.34,.9,e));
  vec2 p=vec2(az-MOON_AT.x,asin(clamp(rd.y,-1.,1.))-MOON_AT.y); float r=length(p);
  float w=exp(-pow(dot(p-vec2(-.30,.10),vec2(.80,.60))/.11,2.)); c+=C(120,140,190)*w*.14*smoothstep(.35,.75,fbm(p*9.+3.))*smoothstep(.03,.2,e);                                       // the Milky Way, faint beside the moon
  c+=stars(rd,1.)*1.15*smoothstep(.018,.16,r); float d=smoothstep(.0172,.0160,r); vec2 u=p/.0166; float sea=smoothstep(.42,.62,fbm(u*1.5+vec2(3.1,8.2)));
  c=mix(c,vec3(1.,.985,.93)*mix(3.0,1.75,sea)*(.80+.20*sqrt(max(1.-dot(u,u),0.))),d); c+=C(196,216,255)*(.30*exp(-r*42.)+.085*exp(-r*11.))*(1.-d);
  c+=C(200,190,220)*.030*exp(-pow((r-.105)/.012,2.)); return c*.80; }
#else
// Twenty to six in the morning, and the stars are all still there. Far out the fishing boats have their lamps lit and wait.
const vec3 LUM=vec3(0,1,0);
const vec3 LUM_C=vec3(0);
vec3 skyLight(vec3 rd){ float e=abs(rd.y); return mix(C(22,28,52),C(8,11,28),smoothstep(0.,.5,e))*(rd.y<0.?.5:1.)*.9; }
const vec4 BOATS[3]=vec4[3](vec4(-.545,.0085,1.,0.),vec4(-.418,.0060,.72,1.),vec4(-.318,.0105,1.,2.));      // direction, height of the lamp, how bright, which
vec3 boats(float az,float y){ vec3 c=vec3(0); for(int i=0;i<3;i++){ vec4 b=BOATS[i]; vec2 p=vec2(az-b.x,y-b.y-.0006*sin(uTime*.7+b.w*2.)); float r=length(p); c+=C(255,190,110)*b.z*(5.*smoothstep(.0026,.0011,r)+.26*exp(-r*190.)+.05*exp(-r*50.)); } return c; }
vec3 skyW(vec3 rd){
  float e=max(rd.y,0.),az=atan(rd.x,rd.z); vec3 c=mix(C(24,31,58),C(12,17,40),smoothstep(0.,.12,e)); c=mix(c,C(5,7,22),smoothstep(.08,.5,e));
  vec2 p=vec2(az+.47,rd.y-.10); float u=dot(p,vec2(.86,.51)),v=dot(p,vec2(-.51,.86)),w=exp(-pow(v/(.060+.03*sin(u*9.)),2.)),f=.62*fbm(p*11.+5.)+.38*fbm(p*41.+9.); c+=C(120,128,176)*w*.34*smoothstep(.30,.74,f)*(1.-.6*smoothstep(.5,.7,fbm(p*vec2(16.,16.)+40.))*exp(-pow(v/.025,2.)));
  c+=stars(rd,1.9)*1.25; c+=stars(vec3(rd.x,rd.y,rd.z)*mat3(.8,-.6,0.,.6,.8,0.,0.,0.,1.),1.3)*w*.8*smoothstep(.02,.1,rd.y);
  if(rd.y>-.004) c+=boats(az,rd.y); return c*.86; }
#endif

float sandH(vec2 p){ float big=fbm(p*vec2(.13,.30)+3.7)-.5,h=.020+big*.30; float a=vnoise(p*.9+2.)*2.6; h+=.0062*(1.-pow(.5+.5*sin(p.y*43.+p.x*7.+a*2.2),1.6))*smoothstep(-.05,.03,h); return h; }

float posts(vec3 o,vec3 d,out vec3 n,out float cap){     // the old jetty going out, and a line of marker poles. cap is how far below its top a post was hit
  float best=1e9; n=vec3(0,0,-1); cap=9.; vec3 s=o-vec3(-9.6,0,20.),v=d; s.xz=rot(-.16)*s.xz; v.xz=rot(-.16)*v.xz; float a=dot(v.xz,v.xz);
  for(int i=0;i<40;i++){
    float k=float(i<28?i/2:i-28),r=i<28?.12:.085; vec2 c=i<28?vec2(i%2==0?-.95:.95,2.9*(k+8.)):vec2(-12.+k*1.35,24.+k*5.6);
    vec2 m=s.xz-c; float b=dot(m,v.xz),q=b*b-a*(dot(m,m)-r*r); if(q<0.) continue;
    float t=(-b-sqrt(q))/a; if(t<0.||t>best) continue; float y=s.y+v.y*t,h=i<28?1.25+.8*hash1(ivec2(i,3)):3.1+.7*hash1(ivec2(i,5)); if(y>h||y<-.2) continue; best=t; cap=h-y; n=vec3(m+v.xz*t,0).xzy; }
  n.xz=n.xz*rot(-.16); n=normalize(n);
  return best; }

const vec3 LANTERN=vec3(1.35,8.05,.35);                  // the room at the top of the house, which lights the sand when nothing else does
vec3 lamplight(vec3 p,vec3 n){ vec3 v=toW(LANTERN)+HOUSE-p; float l=dot(v,v); return vec3(1.,.93,.82)*26.*max(dot(n,v),0.)/(l*sqrt(l))*smoothstep(130.,20.,sqrt(l)); }

vec3 beyond(vec3 ro,vec3 rd){
  vec3 d=toW(rd),o=toW(ro+EYE)+HOUSE,pn,qn; float lv=tideAt(max(uTide,0.)),cap;
  float tp=d.y<-1e-4?(max(lv,0.)-o.y)/d.y:1e9,tq=posts(o,d,pn,cap);
#if SKY==1
  vec3 far=C(168,162,146)*.62; float mist=.0085;
#elif SKY==2
  vec3 far=C(66,92,134)*.62; float mist=.0032;
#else
  vec3 far=C(24,31,58)*.80; float mist=.0030;
#endif
  if(tq<tp){                                             // a post
    vec3 p=o+d*tq,c=mix(C(126,104,84),C(74,72,62),smoothstep(1.3,.2,p.y-max(lv,0.)))*(.8+.4*vnoise(vec2(atan(pn.x,pn.z)*6.,p.y*3.)));
#if SKY==1
    c*=LUM_C*max(dot(pn,LUM),0.)*.42+.16;
#elif SKY==2
    if(cap<.10) c=vec3(.80,.86,.95)*(.12+.25*max(dot(vec3(0,.8,0)+pn,LUM),0.)); else c*=vec3(.045,.058,.085)+.30*pow(clamp(1.+dot(pn,d),0.,1.),3.)*LUM_C;                                      // each with a cap of snow
#else
    c=c*(lamplight(p,pn)*.42+vec3(.006,.008,.014));
#endif
    return mix(c,far,1.-exp(-max(tq-12.,0.)*mist)); }
  if(tp>8e8) return skyW(d);
  vec3 p=o+d*tp,n,c; float h=sandH(p.xz); bool sea=p.z>66.+6.*fbm(vec2(p.x*.05,2.));
  float k=clamp(40./tp,.06,1.),T=uTime;
  float sh=1.;
#if SKY==1
  { vec3 q; float z; if(posts(p+vec3(0,.02,0),LUM,q,z)<1e8) sh=.10; }                                          // long shadows, away from the sun
#endif
  if(sea||h<lv){                                         // water: ripples that run in, less of them on what is left in a pool
    float a=lv>.04||sea?1.:.12; vec2 w=p.xz; w.y+=.35*fbm(w*.35+T*.05);
    n=normalize(vec3((fbm(vec2(w.x*.9+T*.10,w.y*1.6+T*.42))-.48)*.13*k*a,1.,(fbm(vec2(w.x*.7-T*.07,w.y*2.3+T*.60)+5.)-.48)*.22*k*a));
    vec3 r=reflect(d,n); r.y=abs(r.y); float F=.02+.98*pow(1.-max(dot(-d,n),0.),5.),z; gSkyIn=1.; c=skyW(r); gSkyIn=0.; float t2=posts(p,r,qn,z);
#if SKY==1
    if(t2<1e8) c=C(150,116,84)*(LUM_C*max(dot(qn,LUM),0.)*.42+.16);
    float deep=clamp((lv-h)*2.2+float(sea),0.,1.); vec3 under=mix(C(120,104,80),C(34,92,96),deep)*(.17+.36*sh*max(dot(n,LUM),0.));
    float foam=smoothstep(.60,.80,fbm(vec2(p.x*.16+T*.03,p.z*.62+T*.22)))*smoothstep(95.,58.,p.z)*float(sea); c=mix(mix(under,c,F*.85),vec3(.80,.74,.62),foam*.75*sh);
    c+=LUM_C*.05*sh*smoothstep(.70,.95,vnoise(vec2(w.x*3.,w.y*7.+T*1.4)))*k*a;
#elif SKY==2
    if(t2<1e8) c=vec3(.010,.013,.020);
    float g=pow(max(dot(r,LUM),0.),900.)*10.+pow(max(dot(r,LUM),0.),70.)*.34; c=mix(C(8,14,30)*.5,c,F)+vec3(.86,.93,1.)*g*(a>.5?.55:.10);
    if(a<.5&&!sea) c=mix(c,C(150,176,214)*.20,.55*smoothstep(.35,.65,fbm(p.xz*2.3)));                       // the pools have a skin of ice
#else
    if(t2<1e8){ vec3 q=p+r*t2; c=C(110,92,76)*lamplight(q,qn)*.42; } c=mix(C(6,9,18)*.6,c,F); c+=lamplight(p,vec3(0,1,0))*.020*(.4+1.2*vnoise(vec2(w.x*2.,w.y*5.+T)));
    if(d.y>-.6){ float az=atan(d.x,d.z),fall=clamp(-d.y/.085,0.,1.); for(int i=0;i<3;i++){ vec4 b=BOATS[i]; float x=az-b.x+(vnoise(vec2(p.z*.9+T*1.3,b.w*9.))-.5)*.006*(.3+fall); c+=C(255,180,100)*b.z*.55*smoothstep(.0032,.0005,abs(x))*smoothstep(1.,.0,fall)*smoothstep(.25,.7,vnoise(vec2(p.x*.4,p.z*1.1+T*1.1))); } }
#endif
  } else {                                               // sand
    float wet=smoothstep(.085,.0,h-lv); vec2 e=vec2(.02,0); vec2 g=vec2(sandH(p.xz+e.xy)-h,sandH(p.xz+e.yx)-h)/e.x; n=normalize(vec3(-g.x,1.,-g.y)); vec3 alb=mix(C(228,204,172),C(168,142,116),wet); gSkyIn=2.;
#if SKY==1
    c=alb*(LUM_C*max(dot(n,LUM),0.)*.62*sh+vec3(.13,.15,.18)); c=mix(c,skyW(reflect(d,vec3(0,1,0))),.34*wet*pow(1.-max(-d.y,0.),4.));
#elif SKY==2
    alb=mix(alb,vec3(.80,.87,.97),.72*(1.-wet)); float gl=smoothstep(.985,1.,hash1(ivec2(floor(p.xz*26.))))*smoothstep(26.,4.,tp); c=alb*(LUM_C*max(dot(n,LUM),0.)*1.5+vec3(.034,.050,.088)); c+=vec3(.8,.9,1.)*gl*.35;
    c=mix(c,skyW(reflect(d,n)),.30*wet*pow(1.-max(-d.y,0.),4.));
#else
    c=alb*(lamplight(p,n)*.60+vec3(.0035,.0045,.009)); c=mix(c,skyW(reflect(d,vec3(0,1,0))),.34*wet*pow(1.-max(-d.y,0.),4.));
#endif
  }
  gSkyIn=0.; return mix(c,far,1.-exp(-max(tp-25.,0.)*mist)); }
