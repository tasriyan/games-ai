// The keeper's room. Lamp in the middle, stove on the left, the sea behind the glass, and at the top of the ladder a round door
// with somebody's light coming round the edge of it. NIGHT says which night it is, and with it what is out of place:
//   1  rain and sun: a red coat drips into a basin, the lemons are candles, a pail stands on the chair by the fire
//   2  hard frost: the milk has frozen out of its jug, a pane is broken and snow lies on the chair by the window, violet ice in the basin
//   3  no morning: the honey is sealed, a cup stands on the ladder, the cat has a bit of wool
// x runs to the right, y up from the floor, z out to sea. The back wall is at z=2.

#define STEPS 150
#define STEPK .9
#define RAYS 17
#define BOUNCES 6
#define TMAX 14.
#define CLAMP 8.
#define PANE .008
#define OPEN(p) (p.z>2.42)
#define EYE vec3(0,2.85,.1)

const vec3 LAMP=vec3(-.25,2.40,.45), DOOR=vec3(2.42,2.42,1.1), STOVE=vec3(-2.12,0,1.28), ARM=vec3(-1.16,0,.66), PLATE=vec3(1.41,2.06,1.989), BASIN=vec3(1.300,0,1.745);
const vec2 WIN=vec2(.025,1.64), WINH=vec2(.925,.78);
#if NIGHT==2
#define DRY vec3(-1.16,.512,.66)
#else
#define DRY vec3(.70,.512,1.24)
#endif
#define CAT (uFlood>.5?DRY:vec3(-1.72,.040,.90))          // asleep by the stove, or on a chair when the water is in
#define SURFACE .34                                       // how deep the water stands in the room when it does
#if NIGHT==1
#define LAMP_C (vec3(1.,.71,.43)*62.)
#define DAY 3.4
#elif NIGHT==2
#define LAMP_C (vec3(1.,.71,.43)*78.)
#define DAY 1.7
#else
#define LAMP_C (vec3(1.,.70,.41)*90.)
#define DAY 1.
#endif
#define FIRE_C (vec3(1.,.38,.11)*56.)
#define MOON_C (vec3(.86,.93,1.)*120.)

//OUTSIDE

// ── the room ───────────────────────────────────────────────────────────────────────────────────────────────────
// ids: 1 floor 2 wall boards 3 ceiling 4 dark wood 5 gloss trim 6 glass 7 iron 8 fire 9 brass 10 red paint 11 cushion 12 china 13 card 14 lamp globe 15 clock
// 16 almanac 17 tide board 18 lemon 19 honey pot 20 milk jug 21 blue coat 22 yellow coat 23 round door 24 the light behind it 25 ladder 26 plate of rules
// 27 rug 28 basket 29 log 30 cat 31 stone 32 water 33 string 34 copper 35 table 36 silver 37 black 39 labels 40 cap 41 water in the basin 42 the tide board's pointer
// 43 water in the pail 44 zinc 45 sealing wax 46 frozen milk 47 snow 48 violet ice 49 wool 50 egg

float groove(float x,float w){ float g=abs(fract(x/w)-.5)*w; return .0045*smoothstep(.007,0.,.5*w-g); }

float shard(vec2 w){ vec2 c=w-vec2(.23125,-.52); return sdBox2(c,vec2(.231,.260)-.012-.020*vnoise(w*30.)-.016*abs(fract(w.x*9.+w.y*5.)-.5)); }      // the hole in the missing pane

vec2 shell(vec3 p){
  float ou=p.z-2.2; vec2 r=vec2(max(p.y,ou),1.);
  float L=max(p.x+2.75,ou)+groove(p.z,.115),R=max(3.-p.x,ou)+groove(p.z,.115),b=sdBox(p-vec3(.125,1.6,2.1),vec3(3.2,1.9,.1)),hole=sdBox2(p.xy-WIN,WINH);
  b=max(b,-hole)+groove(p.x+.02,.115); r=U(r,vec2(min(min(L,R),min(b,p.z+2.7)),2.));
  r=U(r,vec2(min(sdBox(p-vec3(.125,.07,1.99),vec3(3.2,.07,.014)),sdBox(vec3(p.x+2.74,p.y-.07,p.z),vec3(.014,.07,2.1))),5.));                      // skirting
  // the roof from inside, with its rafters
  if(p.y>1.6){ float d1=(4.32-p.y-.8*p.z)/1.2806,d2=(4.88-p.y+.8*p.z)/1.2806,dc=max(min(d1,d2),ou); r=U(r,vec2(dc+groove((p.z-.8*p.y)/1.2806,.13),3.));
    float x=p.x-.1-.92*round((p.x-.1)/.92); r=U(r,vec2(max(sdBox2(vec2(x,min(d1,d2)),vec2(.032,.082)),p.z-1.99),4.)); r=U(r,vec2(sdBox(p-vec3(.1,3.10,.45),vec3(2.95,.075,.06))-.004,4.)); }
  // window: casing, sill, sash, glass
  { vec2 w=p.xy-WIN; float z=p.z;
    r=U(r,vec2(max(sdBox(vec3(w,z-1.985),vec3(WINH+.085,.014)),-hole)-.003,5.));
    r=U(r,vec2(sdBox(p-vec3(WIN.x,.838,1.90),vec3(1.06,.015,.155))-.003,5.));
    if(p.z>1.8){ float s=max(max(abs(z-2.07)-.022,-sdBox2(w,WINH-.045)),hole-.01); float mx=w.x-.4625*clamp(round(w.x/.4625),-1.,1.),my=abs(w.y)-.26;
      s=min(s,max(min(sdBox2(vec2(mx,z-2.07),vec2(.010,.016)),sdBox2(vec2(my,z-2.07),vec2(.010,.016))),hole)); r=U(r,vec2(s,5.));
      if(gShadow<.5){ float g=max(abs(z-2.075)-.0015,hole);
#if NIGHT==2
        g=max(g,-shard(w));
#endif
        r=U(r,vec2(g,6.)); } } else r=U(r,vec2(2.03-p.z,5.)); }
  // the bottom of the lamp room, coming down through the roof
  { vec3 q=p-DOOR; float s=sdBox(p-vec3(2.385,3.19,1.6),vec3(.665,1.41,.5))-.004; if(s<.4){ s+=q.z<.01?groove(p.x+.02,.115):groove(p.z,.115); s=max(s,-sdDisc(q,.462,.07)); }
    r=U(r,vec2(s,5.)); }
  return r; }

vec2 roundDoor(vec3 p){
  vec3 q=p-DOOR; float R=length(q.xy); vec2 r=vec2(sdRing(q+vec3(0,0,.004),.478,.030),9.);
  r=U(r,vec2(sdDisc(q-vec3(0,0,.066),.47,.004),24.));
  vec3 k=q-vec3(0,0,.034); float d=sdDisc(k,.434,.020); d=min(d,min(sdRing(k+vec3(0,0,.02),.385,.010),min(sdRing(k+vec3(0,0,.02),.27,.008),sdRing(k+vec3(0,0,.02),.155,.007))));
  float a=atan(q.y,q.x),n=6.2832/18.; a-=n*round(a/n); d=min(d,length(vec3(cos(a)*R-.328,sin(a)*R,k.z+.022))-.0125);
  d=max(d,-sdBox(q,vec3(.082,.0085,.2))); r=U(r,vec2(d,23.));
  float f=max(sdBox(k+vec3(0,0,.022),vec3(.105,.030,.007)),-sdBox(q,vec3(.082,.0085,.2))); r=U(r,vec2(f-.002,9.));
  return r; }

float cup(vec3 c,float turn){                             // a cup on its saucer
  c.xz=rot(turn)*c.xz; float R=.030+.018*smoothstep(0.,.07,c.y); float s=max(abs(length(c.xz)-R)-.0024,abs(c.y-.042)-.032)*.85; s=min(s,sdCyl(c-vec3(0,.011,0),.028,.003)); s=min(s,(length(vec2(length(c.xy-vec2(.052,.040))-.018,c.z))-.0042));
  return min(s,sdCyl(c-vec3(0,.004+.10*max(length(c.xz)-.04,0.),0),.078,.0022)*.9); }
#define TREAD vec3(2.35,.7315,.606)                        // the third tread, where the cup is left

vec2 ladder(vec3 p){
  vec3 q=p-vec3(2.42,0,.36); q.yz=rot(.330)*q.yz; q.y-=1.02; vec2 r=vec2(sdBox(vec3(abs(q.x)-.25,q.y,q.z),vec3(.019,1.06,.036))-.003,25.);
  float k=clamp(round((q.y+.80)/.27),0.,6.); vec3 g=q-vec3(0,-.80+.27*k,0); g.yz=g.yz*rot(.330); r=U(r,vec2(sdBox(g,vec3(.236,.0095,.056))-.003,25.));
#if NIGHT==3
  r=U(r,vec2(cup(p-TREAD,2.2),12.));
#endif
  return r; }

vec2 pipe(vec3 p){                                       // the brass voice pipe
  vec3 q=p-vec3(1.94,1.42,1.0); float b=sdBox(q-vec3(.1,.0,.4),vec3(.45,.45,.65)); if(b>.2) return vec2(b,9.);
  float s=clamp(q.z/.20,0.,1.),R=.096*pow(1.-s,1.9)+.020; float h=max(abs(length(q.xy)-R)-.0035,max(-q.z,q.z-.20))*.62; h=min(h,(length(vec2(length(q.xy)-.116,q.z))-.0065));
  h=min(h,sdCap(q,vec3(0,0,.19),vec3(0,.02,.29),.022)); h=min(h,sdCap(q,vec3(0,.02,.29),vec3(0,.09,.34),.022)); h=min(h,sdCap(q,vec3(0,.09,.34),vec3(0,.42,.34),.022));
  h=min(h,sdCyl(q-vec3(0,.33,.34),.045,.010)); return vec2(h,9.); }

vec2 plate(vec3 p){
  vec3 q=p-PLATE; vec2 r=vec2(sdBox(q,vec3(.200,.141,.004))-.002,26.); return U(r,vec2(length(vec3(abs(q.x)-.184,abs(q.y)-.125,q.z+.007))-.0068,9.)); }

vec2 chair(vec3 q,float lame){                           // faces +z. The lame one has lost the leg at -x,+z
  float b=sdBox(q-vec3(0,.5,0),vec3(.23,.52,.24)); if(b>.12) return vec2(b,10.);
  float ax=abs(q.x); vec2 r=vec2(sdBox(q-vec3(0,.440,0),vec3(.205,.014,.205))-.007,10.);
  float gone=lame*step(q.x,0.),y0=mix(.215,.395,gone),yh=mix(.215,.045,gone);
  float fl=sdBox(vec3(ax-.175,q.y-y0,q.z-.175),vec3(.017,yh,.017))-.003; if(gone>.5) fl=max(fl,-(q.y-.352-.018*sin(q.x*260.)-.014*sin(q.z*310.+1.))*.7);
  vec3 bk=vec3(ax-.175,q.y,q.z+.18+.10*max(q.y-.45,0.)); float bl=sdBox(bk-vec3(0,.49,0),vec3(.018,.49,.018))-.003; r=U(r,vec2(min(fl,bl),10.));
  float zb=q.z+.18+.10*max(q.y-.45,0.)+.05*(q.x*q.x-.03); float sl=min(sdBox(vec3(q.x,q.y-.915,zb),vec3(.17,.045,.009)),min(sdBox(vec3(q.x,q.y-.755,zb),vec3(.17,.026,.008)),sdBox(vec3(q.x,q.y-.605,zb),vec3(.17,.026,.008)))); r=U(r,vec2(sl-.003,10.));
  float st=min(sdCap(vec3(q.x,q.y-.17,q.z+.18),vec3(-.17,0,0),vec3(.17,0,0),.010),sdCap(vec3(q.x-.175,q.y-.21,q.z),vec3(0,0,-.17),vec3(0,0,.17),.010));
  if(lame<.5) st=min(st,min(sdCap(vec3(q.x+.175,q.y-.21,q.z),vec3(0,0,-.17),vec3(0,0,.17),.010),sdCap(vec3(q.x,q.y-.25,q.z-.175),vec3(-.17,0,0),vec3(.17,0,0),.010)));
  r=U(r,vec2(st,10.));
  r=U(r,vec2(sdBox(q-vec3(0,.482,.012),vec3(.160,.010,.160))-.020-.010*smoothstep(.2,0.,length(q.xz)),11.));
  return r; }

vec2 firewood(int i,out vec3 a,out vec3 b){               // from, to, and how thick; the second number is where it was split, if it was
  if(i==0){ a=vec3(-.06,.06,.05); b=vec3(-.12,.435,.10); return vec2(.043,0.); } if(i==1){ a=vec3(.05,.06,.06); b=vec3(.07,.475,.11); return vec2(.044,.28); }
  if(i==2){ a=vec3(.0,.06,-.05); b=vec3(-.045,.40,-.09); return vec2(.040,.34); } a=vec3(.08,.05,-.03); b=vec3(.14,.375,-.02); return vec2(.034,0.); }
vec4 wood(vec3 k,vec3 a,vec3 b,float r,float split){      // distance, how far along, distance from the heart, how far to the split side
  vec3 n=normalize(b-a),u=k-a,s=normalize(cross(n,vec3(.75,.1,.5))),t=cross(n,s); float h=dot(u,n),L=length(b-a); u-=n*h; float x=dot(u,s),y=dot(u,t),R=length(u);
  float d=R-r-.0030*vnoise(vec2(atan(x,y)*6.,h*42.)); if(split>0.) d=max(d,(x-r*split-.0012*sin(y*300.+h*9.))*.9); vec2 e=vec2(d,abs(h-L*.5)-L*.5);
  return vec4((length(max(e,0.))+min(max(e.x,e.y),0.)-.0012)*.9,h-L,R,split>0.?x-r*split:-1.); }

vec2 stove(vec3 p){
  vec3 q=p-STOVE; float b=sdBox(q-vec3(.26,.62,-.02),vec3(.92,.66,.76)); if(b>.25) return vec2(b,7.);
  vec2 r=vec2(sdBox(q-vec3(.16,.022,-.04),vec3(.70,.018,.58))-.006,31.);
  float y=q.y-.58,R=.268-.34*y*y,rr=length(q.xz); float d=max(rr-R,abs(y)-.36)*.85; vec3 f=q; f.xz=rot(.42)*f.xz;            // f looks out of its door along -z
  d=max(d,-sdBox(f-vec3(0,.52,-.26),vec3(.112,.092,.10)));
  d=min(d,min(sdCyl(q-vec3(0,.955,0),.250,.012)-.006,sdCyl(q-vec3(0,.215,0),.245,.016)-.005)); d=min(d,sdTorus(q-vec3(0,.735,0),.262,.010));
  float a=atan(q.x,q.z),n=6.2832/3.; a-=n*round(a/n); vec3 g=vec3(sin(a)*rr,q.y,cos(a)*rr); d=min(d,sdCap(g,vec3(0,.21,.15),vec3(0,.05,.225),.022));
  float fr=max(sdBox(f-vec3(0,.52,-.262),vec3(.130,.110,.012)),-sdBox(f-vec3(0,.52,-.26),vec3(.108,.088,.10)))-.003; fr=min(fr,sdCap(vec3(f.x-.046*clamp(round(f.x/.046),-2.,2.),f.y-.52,f.z+.258),vec3(0,-.09,0),vec3(0,.09,0),.0055)); d=min(d,fr);
  d=min(d,sdCap(f,vec3(.150,.52,-.262),vec3(.150,.47,-.285),.009));
  r=U(r,vec2(d,7.)); r=U(r,vec2(sdBox(f-vec3(0,.52,-.155),vec3(.12,.10,.006)),8.));
  // kettle
  { vec3 k=q-vec3(-.02,1.058,-.03); k.xz=rot(.5)*k.xz; float e=max(sdEll(k,vec3(.112,.088,.112)),-k.y-.075); e=min(e,sdCyl(k-vec3(0,.078,0),.052,.006)-.004); e=min(e,length(k-vec3(0,.102,0))-.013); e=smin(e,sdCap(k,vec3(.08,-.02,0),vec3(.175,.062,0),.016),.02);
    float h=length(vec2(length(k.xy-vec2(0,.05))-.108,k.z))-.0075; h=max(h,-(k.y-.055)); e=min(e,h); r=U(r,vec2(e*.9,34.)); }
  // wood basket, with the leg of a chair in it
  { vec3 k=q-vec3(.66,.045,.20); float R2=.150+.045*smoothstep(0.,.30,k.y)+.004*sin(k.y*95.)*sin(atan(k.x,k.z)*18.); float s=max(abs(length(k.xz)-R2)-.008,abs(k.y-.15)-.15)*.8; s=min(s,sdTorus(k-vec3(0,.30,0),.197,.012)); r=U(r,vec2(s,28.));
    float l=1.; vec3 a,b; for(int n=ZERO;n<4;n++){ vec2 w=firewood(n,a,b); l=min(l,wood(k,a,b,w.x,w.y).x); } r=U(r,vec2(l,29.)); }
  return r; }

// The cat, asleep in a ring with her chin on her own tail. Her frame: x to the right as you look at her, z away from you.
vec3 catHead(vec3 q){ vec3 h=q-vec3(-.022,.079,-.150); h.xz=rot(.34)*h.xz; h.yz=rot(.20)*h.yz; h.xy=rot(.15)*h.xy; return h; }
float tailAt(vec2 c,out vec2 at){ float a=atan(c.y,c.x); a=clamp(a>1.75?a-6.2832:a,-2.72,.25); float R=.196-.016*smoothstep(-2.0,-2.72,a); at=R*vec2(cos(a),sin(a)); return a; }
float catEar(vec3 h){                                     // a thin shell with a round tip, cupped towards the front
  vec3 e=vec3(abs(h.x)-.034,h.y-.038,h.z-.004); e.xy=rot(.34)*e.xy; e.yz=rot(-.20)*e.yz; e.z+=11.*e.x*e.x-.004-1.2*max(e.y,0.)*max(e.y,0.);
  float x=sqrt(e.x*e.x+.000036),t=-smin(-(x*.885+e.y*.465-.0205),e.y+.014,.010); return max(t,abs(e.z)-.0026)-.0024; }
float cat(vec3 p){
  vec3 q=p-CAT; q.xz=rot(.226)*q.xz; float b=sdBox(q-vec3(0,.1,0),vec3(.24,.14,.25)); if(b>.12) return b;
  vec2 c=q.xz-vec2(.012,.032); float R=length(c),a=atan(c.y,c.x),y=q.y;
  float th=.062+.016*exp(-pow((a-.45)/.95,2.))+.004*cos(a-2.6);
  float d=length(vec2(R-.096,(y-.064)*.95))-th; d=smin(d,sdEll(q-vec3(.010,.056,.034),vec3(.112,.062,.104)),.040);                               // the back, round in a ring
  d=smin(d,sdEll(q-vec3(.104,.066,-.050),vec3(.060,.063,.072)),.022);                                                                           // haunch
  d=smin(d,sdEll(q-vec3(-.098,.066,-.052),vec3(.048,.060,.066)),.026);                                                                          // shoulder
  d=smin(d,min(sdCap(q,vec3(.112,.024,-.100),vec3(.050,.019,-.142),.0175),sdCap(q,vec3(-.100,.026,-.100),vec3(-.050,.020,-.146),.0180)),.014);  // a hind foot and a forefoot
  vec3 h=catHead(q); float e=1.;
  if(length(h)<.16){
    vec3 m=vec3(abs(h.x),h.y,h.z);
    e=sdEll(h-vec3(0,.002,.004),vec3(.055,.047,.052)); e=smin(e,sdEll(m-vec3(.027,-.012,-.016),vec3(.027,.025,.028)),.020);                      // skull and cheeks
    e=smin(e,sdEll(h-vec3(0,-.010,-.046),vec3(.020,.016,.020)),.018); e=smin(e,length(m-vec3(.0088,-.0165,-.0590))-.0112,.006);                 // muzzle
    e=smin(e,length(h-vec3(0,-.0275,-.0500))-.0095,.007); e=smin(e,sdEll(h-vec3(0,-.0075,-.0690),vec3(.0062,.0042,.0045)),.003);                // chin and nose
    e=smin(e,catEar(h),.007); }
  d=smin(d,e,.010);
  vec2 at; float ta=tailAt(c,at); float t=length(vec3(c.x-at.x,y-.021,c.y-at.y))-(.0195-.0050*smoothstep(-1.0,-2.72,ta)); d=smin(d,t,.006);
  float fur=vnoise(vec2(a*17.,R*170.+y*150.))*.7+.3*vnoise(vec2(a*40.,R*330.+y*300.)); d-=.0022*(fur-.5)*smoothstep(.0,.012,e+.004)+.0007*(vnoise(h.xy*330.)-.5);
  return d*.78; }
float whiskers(vec3 p){                                   // only worth it from close by
  vec3 h=p-CAT; h.xz=rot(.226)*h.xz; h=catHead(h); if(length(h)>.14) return length(h)-.12; h.x=abs(h.x);
  float d=1.; for(int i=ZERO;i<3;i++){ float k=float(i)-1.; vec3 u=vec3(.013,-.0165-.0035*k,-.066),v=vec3(.068,-.020-.016*k,-.056+.006*k),m=(u+v)*.5+vec3(0,.004,-.004); d=min(d,min(sdCap(h,u,m,.0005),sdCap(h,m,v,.0004))); }
  return d; }

vec2 table(vec3 p){
  vec3 q=p-vec3(-.25,0,.45); float b=sdBox(q-vec3(0,.47,0),vec3(.46,.50,.46)); if(b>.2) return vec2(b,35.);
  vec2 r=vec2(sdCyl(q-vec3(0,.735,0),.430,.012)-.006,35.); float y=q.y-.40; r=U(r,vec2(min(sdCyl(q-vec3(0,.695,0),.13,.03),max(length(q.xz)-.034-.014*cos(y*21.)*smoothstep(.32,.1,abs(y)),abs(y)-.32)*.8),35.));
  float rr=length(q.xz),a=atan(q.x,q.z),n=6.2832/3.; a-=n*round(a/n); vec3 g=vec3(sin(a)*rr,q.y,cos(a)*rr); r=U(r,vec2(min(sdCap(g,vec3(0,.16,.02),vec3(0,.10,.17),.022),sdCap(g,vec3(0,.10,.17),vec3(0,.022,.30),.020)),35.));
  if(q.y>.6){
    r=U(r,vec2(cup(q-vec3(-.255,.753,.03),.6),12.));
#if NIGHT<3
    r=U(r,vec2(cup(q-vec3(.225,.753,.13),-2.3),12.));
#else
    { vec3 e=q-vec3(.232,.753,.105); float R=length(e.xz); float s=min(sdCyl(e-vec3(0,.003+.12*max(R-.055,0.),0),.088,.0024)*.9,sdCyl(e-vec3(0,.010,0),.021-.4*min(e.y-.004,.012),.007)-.001);                 // breakfast: a plate, an egg cup, an egg with its top off, a spoon
      s=min(s,(max(abs(length(e-vec3(0,.049,0))-.0245)-.0018,e.y-.052))*.9); s=min(s,sdCyl(e-vec3(0,.022,0),.0055,.010)); r=U(r,vec2(s,12.));
      float g=max(sdEll(e-vec3(0,.052,0),vec3(.0212,.0285,.0212)),e.y-.0655-.0012*sin(atan(e.x,e.z)*9.)); g=max(g,-sdEll(e-vec3(0,.066,0),vec3(.0155,.0075,.0155))); r=U(r,vec2(g*.9,50.));
      vec3 o=e-vec3(-.058,.012,-.030); o.xz=rot(.7)*o.xz; r=U(r,vec2(max(sdEll(o,vec3(.0190,.0080,.0125)),-sdEll(o-vec3(0,.0045,0),vec3(.0172,.0076,.0110)))*.9,50.4)); vec3 l=e-vec3(.018,.0120,-.062); l.xz=rot(.35)*l.xz; r=U(r,vec2(min(sdEll(l-vec3(-.040,.001,0),vec3(.015,.0035,.0105)),sdCap(l,vec3(-.026,.001,0),vec3(.050,.004,0),.0021)),36.)); }
#endif
    vec3 t=q-vec3(-.035,.835,.175); t.xz=rot(.35)*t.xz; float e=max(sdEll(t,vec3(.105,.082,.105)),-t.y-.074); e=min(e,sdCyl(t-vec3(0,.076,0),.045,.005)-.004); e=min(e,length(t-vec3(0,.099,0))-.013);
    e=smin(e,sdCap(t,vec3(-.085,-.03,0),vec3(-.150,.015,0),.0165),.022); e=smin(e,sdCap(t,vec3(-.150,.015,0),vec3(-.182,.062,0),.0105),.018); e=min(e,max(length(vec2(length(t.xy-vec2(.105,.005))-.052,t.z))-.0085,-(t.x-.085))); r=U(r,vec2(e*.9,12.));
    vec3 d=q-vec3(.055,.757,-.205); float R=length(d.xz); r=U(r,vec2(min(sdCyl(d-vec3(0,.002+.35*max(R-.085,0.),0),.112,.0022),length(vec2(R-.112,d.y-.012))-.0040)*.9,36.));
    for(int i=ZERO;i<6;i++){ float k=float(i); vec3 c=d-vec3(.022*sin(k*2.4),.0070+.0021*k,.016*cos(k*1.7)); c.xz=rot(-.55+k*.41-.9*step(4.5,k))*c.xz; r=U(r,vec2(sdBox(c,vec3(.044,.0006,.0275))-.0002,13.)); }
  }
  return r; }

vec2 sill(vec3 p){
  vec3 q=p-vec3(.1,.98,1.88); float b=sdBox(q,vec3(.92,.26,.17)); if(b>.15) return vec2(b,12.); vec2 r=vec2(1e3,0.);
  { vec3 k=p-vec3(-.52,.856,1.875); float e=sdEll(k-vec3(0,.085,0),vec3(.150,.082,.118)); float s=max(max(e,-sdEll(k-vec3(0,.090,0),vec3(.143,.079,.111))),k.y-.075)*.8; s=min(s,sdCyl(k-vec3(0,.006,0),.05,.006)); r=U(r,vec2(s,12.));
    float l=1e3; for(int i=ZERO;i<5;i++){ float j=float(i); vec3 c=k-(i<3?vec3(.062*sin(j*2.1+.4),.066,.046*cos(j*2.1+.4)):vec3(-.035+.075*(j-3.),.108,.012-.02*(j-3.))); c.xz=rot(j*1.3)*c.xz; c.xy=rot(j*.5-.6)*c.xy; float one=smin(sdEll(c,vec3(.040,.031,.031)),length(c-vec3(.041,0,0))-.007,.012);
#if NIGHT==1
      if(i==4){ vec3 u=k-vec3(.040,.108,-.008); one=max(one,u.y-.0095-.0012*vnoise(u.xz*160.)); one=max(one,-sdEll(u-vec3(0,.0105,0),vec3(.022,.0045,.018))); }                                              // this one has been burnt halfway down
#endif
      l=min(l,one); } r=U(r,vec2(l*.9,18.));
#if NIGHT==1
    r=U(r,vec2(min(min(sdCap(k,vec3(-.035,.136,.012),vec3(-.034,.153,.010),.0015),sdCap(k,vec3(-.034,.153,.010),vec3(-.027,.162,.007),.0014)),sdCap(k,vec3(.062,.092,-.022),vec3(.066,.100,-.044),.0014)),33.));
    r=U(r,vec2(min(sdCap(k,vec3(.040,.112,-.008),vec3(.041,.128,-.009),.0016),sdCap(k,vec3(.041,.128,-.009),vec3(.047,.134,-.012),.0017)),37.));
    { float a=1.; for(int i=ZERO;i<4;i++){ float j=float(i); a=min(a,sdCap(k,vec3(.040+.026*cos(j*1.7+3.6),.116,-.008+.022*sin(j*1.7+3.6)),vec3(.040+.033*cos(j*1.7+3.6),.100-.012*sin(j*2.7),-.008+.029*sin(j*1.7+3.6)),.0030)); } r=U(r,vec2(a,18.)); }                  // where the wax ran down
#endif
  }
  { vec3 k=p-vec3(.075,.856,1.875); float R=length(k.xz),s=max(R-.050-.006*smoothstep(.02,.05,k.y)+.012*smoothstep(.085,.10,k.y),abs(k.y-.055)-.055)-.003; 
#if NIGHT<3
    s=max(s,-max(R-.0445,.101-k.y)); r=U(r,vec2(s,19.)); r=U(r,vec2(sdCap(k,vec3(.004,.05,.0),vec3(.052,.196,-.022),.0042),29.4)); }
#else
    r=U(r,vec2(s,19.)); { vec3 u=k-vec3(-.014,.074,-.0610); u.yz=rot(-.25)*u.yz; float a=atan(u.x,u.y),W=.0172+.0016*sin(a*5.+1.)+.0010*sin(a*9.); float e=sdEll(u,vec3(W,W,.0050)); e=smin(e,length(vec2(length(u.xy)-.0112,u.z+.0036))-.0016,.002); e=min(e,sdCap(k,vec3(-.018,.062,-.0585),vec3(-.026,.018,-.0560),.0030)); e=min(e,sdCap(k,vec3(-.008,.060,-.0590),vec3(-.004,.026,-.0565),.0026)); r=U(r,vec2(e*.8,45.)); }          // sealed, and the seal is whole
    float w=.012*sin(atan(k.x,k.z)*11.); float c=max(R-.056-.030*smoothstep(.112,.080,k.y)-w*smoothstep(.108,.080,k.y),max(k.y-.119,.078+.004*sin(atan(k.x,k.z)*7.)-k.y)); c=max(c,-(max(R-.050-.030*smoothstep(.112,.080,k.y),k.y-.113))); r=U(r,vec2(c*.55,11.)); r=U(r,vec2(sdTorus(k-vec3(0,.098,0),.055,.0035),33.)); }
#endif
  { vec3 k=p-vec3(.52,.856,1.875); float R=length(k.xz),y=k.y; float prof=.050+.022*sin(clamp((y-.005)/.17,0.,1.)*3.1)-.004*smoothstep(.10,.15,y)+.010*smoothstep(.145,.185,y); vec3 l=k; float lip=.030*smoothstep(.13,.185,y)*smoothstep(.030,.0,abs(l.z))*step(l.x,0.); prof+=lip;
    float s=max(max(R-prof,-(R-prof+.0045)),max(y-.185,-y))*.75; s=min(s,sdCyl(k-vec3(0,.006,0),.048,.006)); s=min(s,max(length(vec2(length((k.xy-vec2(.070,.098))*vec2(1.,.80))-.046,k.z))-.0075,-(k.x-.050))*.85); r=U(r,vec2(s,20.));
#if NIGHT==2
    { vec3 u=k-vec3(0,.205,0); u.xy=rot(.10)*u.xy; r=U(r,vec2((sdCyl(u,.0440-.010*smoothstep(.0,.05,u.y),.046)-.006-.0035*vnoise(vec2(atan(u.x,u.z)*3.,u.y*60.))-.002*vnoise(u.xz*90.))*.8,46.)); }                                   // the milk has frozen and grown out of the jug
#endif
  }
  return r; }

#if NIGHT==1
#define HOUR 155.
#define MINUTE 60.
#elif NIGHT==2
#define HOUR 205.
#define MINUTE 300.
#else
#define HOUR 170.
#define MINUTE 240.
#endif
vec2 wallThings(vec3 p){
  float b=sdBox(p-vec3(-1.26,1.05,1.95),vec3(.40,1.18,.09)); if(b>.2) return vec2(b,9.);
  vec3 q=p-vec3(-1.40,1.98,1.965); vec2 r=vec2(sdRing(q+vec3(0,0,.030),.205,.020),9.); r=U(r,vec2(sdDisc(q,.204,.034),15.));
  { vec2 h=q.xy; float a1=radians(HOUR),a2=radians(MINUTE); vec2 u=vec2(sin(a1),cos(a1)),v=vec2(sin(a2),cos(a2)); float d1=max(sdBox2(vec2(dot(h,vec2(u.y,-u.x)),dot(h,u)-.040),vec2(.0070,.068)),abs(q.z+.040)-.0018),d2=max(sdBox2(vec2(dot(h,vec2(v.y,-v.x)),dot(h,v)-.058),vec2(.0045,.108)),abs(q.z+.045)-.0018); r=U(r,vec2(min(min(d1,d2),sdDisc(q+vec3(0,0,.044),.013,.006)),37.)); }
  { vec3 k=p-vec3(-1.40,1.44,1.992); float c=.05*pow(max(-(k.y+.05)/.13,0.),2.)*.35; r=U(r,vec2(sdBox(k+vec3(0,0,c),vec3(.150,.195,.003))*.9,16.)); r=U(r,vec2(sdBox(k-vec3(0,.200,-.006),vec3(.154,.014,.007))-.002,10.)); }
  // the tide gauge: a painted board, a brass float that climbs it, and the cord that goes down through the floor
  { vec3 k=p-vec3(-1.075,1.18,1.988); r=U(r,vec2(sdBox(k,vec3(.056,.735,.008))-.002,17.)); r=U(r,vec2(min(sdDisc(p-vec3(-1.075,1.985,1.955),.046,.010),sdDisc(p-vec3(-1.075,1.985,1.955),.012,.03)),9.));
    r=U(r,vec2(min(sdCap(p,vec3(-1.115,1.985,1.955),vec3(-1.115,0.,1.955),.0028),sdCap(p,vec3(-1.037,1.985,1.955),vec3(-1.037,.46+.18*clamp(uTide,0.,8.),1.955),.0028)),33.));
    if(uTide>-.5){ vec3 f=p-vec3(-1.075,.46+.18*min(uTide,8.),1.955); float e=sdBox(f,vec3(.060,.0085,.010))-.002; e=min(e,length(f-vec3(.055,0,0))-.024); r=U(r,vec2(e,41.8)); r=U(r,vec2(length(f+vec3(.104,0,.012))-.046,42.2)); } }
  return r; }

float cloth(vec3 q,float fat){                           // a coat on a hook. q starts at the hook and hangs down
  float y=-q.y,w=.060+.125*smoothstep(.02,.15,y)+.050*smoothstep(.25,.98,y),dp=.040+.026*smoothstep(.0,.2,y)+.030*smoothstep(.3,.98,y)*fat;
  float a=atan(q.x/w,-q.z/dp),f=.012*smoothstep(.16,.8,y)*(sin(a*8.+1.6*sin(y*4.))+.5*sin(a*15.+y*3.))+.004*sin(q.x*26.+y*13.);
  float d=(length(vec2(q.x/w,q.z/dp))-1.)*min(w,dp)*.75-f*.7; d=max(d,y-.97-.003*sin(q.x*34.)); d=max(d,.012-y);
  float s=sign(q.x); vec3 k=vec3(abs(q.x),q.yz); float e=sdCap(k,vec3(.150,-.155,.0),vec3(.222,-.43,-.012),.050); e=smin(e,sdCap(k,vec3(.222,-.43,-.012),vec3(.232,-.70,-.030),.046),.03); e=max(e,-(k.y+.715)); e-=.004*sin(y*44.+s)*smoothstep(.1,.3,y);
  d=smin(d,e,.030); d=min(d,length(vec2(length(q.xz*vec2(.8,1.1))-.058,q.y+.045+.10*q.z))-.017);
  return d*.8; }

vec2 coats(vec3 p){
  float b=sdBox(p-vec3(1.55,1.17,1.86),vec3(.58,.66,.17)); if(b>.2) return vec2(b,21.);
  vec2 r=vec2(sdBox(p-vec3(1.55,1.735,1.986),vec3(.47,.052,.012))-.003,5.); vec3 h=vec3(p.x-1.55-.245*clamp(round((p.x-1.55)/.245),-1.,1.),p.y-1.700,p.z-1.97);
  r=U(r,vec2(min(sdCap(h,vec3(0),vec3(0,-.012,-.055),.0065),min(sdCap(h,vec3(0,-.012,-.055),vec3(0,.018,-.072),.0065),length(h-vec3(0,.022,-.073))-.0105)),9.));
  r=U(r,vec2(min(sdBox(p-vec3(1.183,1.742,1.971),vec3(.098,.0216,.0018)),sdBox(p-vec3(1.917,1.742,1.971),vec3(.098,.0216,.0018))),39.));
#if NIGHT==1
  r=U(r,vec2(cloth(p-vec3(1.305,1.700,1.900),1.),21.));
#endif
  r=U(r,vec2(cloth((p-vec3(1.795,1.700,1.900))*vec3(-1,1,1),.7),22.));
#if NIGHT==1
  { vec3 k=p-vec3(1.305,0.,1.836); k.y-=.722; float x=k.x-.052*clamp(round(k.x/.052),-3.,3.); r=U(r,vec2(length(vec3(x,(k.y+.004*sin(k.x*90.))*.72,k.z-.012*cos(k.x*40.)))-.0052,6.5)); }        // drops at the hem
  { float yb=-.10-.155*clamp(round((1.700-p.y-.10)/.155),0.,3.)-.03; vec3 k=p-vec3(1.305,1.700+yb,1.806-.024*clamp((1.6-p.y)/.8,0.,1.)); r=U(r,vec2(length(vec3(abs(k.x)-.030,k.y,k.z*1.6))-.0095,9.)); }                                                       // two rows of buttons
#endif
  { vec3 k=p-vec3(1.55,1.655,1.880); float e=smin(sdEll(k,vec3(.108,.050,.092)),sdCyl(k+vec3(0,.030,0),.088,.018),.02); e=min(e,max(sdEll(k-vec3(0,-.044,-.070),vec3(.080,.010,.062)),k.z+.02)); r=U(r,vec2(e*.9,40.)); r=U(r,vec2(sdEll(k-vec3(0,-.012,-.092),vec3(.016,.013,.006)),9.)); }
  return r; }

vec2 basin(vec3 p){                                      // enamel, put there by somebody tidy
  vec3 q=p-BASIN-(uFlood>.5?vec3(-.22,SURFACE-.045,-.75):vec3(0)); float b=sdBox(q-vec3(0,.24,0),vec3(.20,.27,.20)); if(b>.15) return vec2(b,12.);
  float R=length(q.xz),W=.118+.052*smoothstep(0.,.105,q.y)+.018*smoothstep(.094,.108,q.y); float s=max(abs(R-W)-.0030,abs(q.y-.055)-.053)*.8; s=min(s,sdCyl(q-vec3(0,.006,0),.118,.005)); s=min(s,length(vec2(R-.190,q.y-.108))-.0052);
  vec2 r=vec2(s,12.); 
#if NIGHT==2
  r=U(r,vec2(max(q.y-.056-.006*smoothstep(.11,.0,R)-.003*vnoise(q.xz*40.),R-W+.002)*.8,48.)); return r; }
#else
  r=U(r,vec2(max(abs(q.y-.048)-.001,R-W+.002),41.)); if(uFlood<.5){ vec3 k=q-vec3(.012,.36,.050); r=U(r,vec2(length(k*vec3(1.,.62,1.))-.0085,6.5)); } return r; }
#endif

#define PAIL (ARM+vec3(.0,.506,.0))
vec2 pail(vec3 p){                                       // under the place where the roof lets the rain in
  vec3 q=p-PAIL; float b=sdBox(q-vec3(0,.12,0),vec3(.17,.16,.17)); if(b>.12) return vec2(b,44.);
  float R=length(q.xz),W=.092+.155*q.y,s=max(abs(R-W)-.0028,abs(q.y-.105)-.105)*.9; s=min(s,sdCyl(q-vec3(0,.006,0),.090,.005)); s=min(s,length(vec2(R-.1250,q.y-.210))-.0052); s=min(s,length(vec2(R-W,q.y-.060))-.0046);
  vec3 h=q-vec3(0,.196,0); h.xz=rot(.9)*h.xz; s=min(s,min(length(vec3(abs(h.x)-.127,h.y+.004,h.z))-.011,1.)); h.yz=rot(1.42)*h.yz; s=min(s,max(length(vec2(length(h.xy)-.133,h.z))-.0034,-h.y)); vec2 r=vec2(s,44.);
  return U(r,vec2(max(abs(q.y-.178)-.001,R-W+.002),43.)); }

float strewn(vec2 p){ vec2 q=(p-vec2(.47,1.62))*vec2(1.,1.16); q=rot(-.35)*q; float a=atan(q.y,q.x); return length(q*vec2(.80,1.05))/(.40+.05*sin(a*3.+1.)+.03*sin(a*7.))+.62*(fbm(p*15.)-.47); }      // less than one where snow lies on the boards

float drift(vec3 p){                                     // snow that has come in at the broken pane: on the sill, on the chair, on the floor
  float d=1e3;
  { vec3 q=p-vec3(.30,.856,1.905); float b=sdBox(q-vec3(0,.05,0),vec3(.33,.08,.15)); if(b<.12){ float w=.30*(fbm(q.xz*11.)-.5),e=length(vec2(q.x/.245,(q.z-.125)/.205))+w,g=length(vec2((q.x+.16)/.15,(q.z-.125)/.165))+w;
      float h=max(.080*(1.-e*e),.046*(1.-g*g)); d=min(d,max(max((q.y-h)*.58,-q.y-.012),abs(q.z)-.150)); } else d=min(d,b); }
  { vec3 q=p-vec3(.70,0,1.24); q.xz=rot(.30)*q.xz; float b=sdBox(q-vec3(0,.70,-.03),vec3(.25,.34,.25)); if(b<.12){ vec3 k=q-vec3(0,.532,.010); k.y+=.034*smoothstep(.02,.27,length(k.xz+vec2(.03,-.02)))-.016*fbm(q.xz*8.+4.); d=min(d,(sdBox(k,vec3(.148,.012,.148))-.058)*.85);
      float t=sdCap(vec3(q.x,q.y-.966-.010*vnoise(vec2(q.x*30.,2.)),q.z+.231),vec3(-.165,0,0),vec3(.165,0,0),.014+.006*vnoise(vec2(q.x*22.,7.))); d=min(d,t*.8); } else d=min(d,b); }
  { vec3 q=p-vec3(.47,0,1.62); float b=sdBox(q,vec3(.70,.07,.50)); if(b<.12){ float l=strewn(p.xz); d=min(d,(q.y-.062*smoothstep(1.04,.30,l)*(.70+.55*fbm(q.xz*6.))+.003)*.55); } else d=min(d,b); }
  return d; }

float wool(vec3 p){                                      // a tangle of it under the cat's paw
  vec3 q=p-CAT; q.xz=rot(.226)*q.xz; q-=vec3(-.108,.008,-.176); float b=length(q)-.055; if(b>.03) return b; float d=1.;
  for(int i=ZERO;i<7;i++){ float k=float(i); vec3 h=q-vec3(.010*sin(k*2.4),.006+.004*sin(k*1.7),.008*cos(k*2.1)); h.xz=rot(k*.9)*h.xz; h.xy=rot(.55*sin(k*3.1))*h.xy; d=min(d,length(vec2(length(h.xz)-.013-.004*sin(k*5.),h.y))-.0013); }
  d=min(d,min(sdCap(q,vec3(.012,.002,-.006),vec3(-.022,-.004,-.020),.0012),sdCap(q,vec3(-.022,-.004,-.020),vec3(-.040,-.005,-.008),.0012))); return d*.8; }

vec2 CARD(int i){ float k=float(i); return vec2(-1.0+mod(k*1.73,2.9),-1.35+mod(k*.87,1.75)); }                          // where the calling cards drift when the water is in

vec2 map(vec3 p){
#ifdef ONLYCAT
  { vec2 r=vec2(p.y,1.); r=U(r,vec2(sdBox(p-STOVE-vec3(.16,.022,-.04),vec3(.70,.018,.58))-.006,31.)); r=U(r,vec2(cat(p),30.)); if(uFine>.5&&gShadow<.5) r=U(r,vec2(whiskers(p),33.)); return r; }
#endif
  vec2 r=shell(p);
  if(uFlood>.5&&gShadow<.5&&gDry<.5){ r=U(r,vec2(p.y-SURFACE,32.));
    if(p.y<SURFACE+.25) for(int i=ZERO;i<9;i++){ float k=float(i); vec2 c=CARD(i); vec3 q=p-vec3(c.x,SURFACE+.0016,c.y); q.xz=rot(k*2.1)*q.xz; r=U(r,vec2(sdBox(q,vec3(.062,.0008,.039))-.0003,13.)); } }
  { float b=sdBox(p-DOOR,vec3(.6,.55,.12)); r=U(r,b>.2?vec2(b,9.):roundDoor(p)); }
  { float b=sdBox(p-vec3(2.42,1.0,.72),vec3(.3,1.05,.42)); r=U(r,b>.2?vec2(b,25.):ladder(p)); }
  r=U(r,pipe(p)); r=U(r,plate(p)); r=U(r,stove(p)); r=U(r,vec2(cat(p),30.)); if(uFine>.5&&gShadow<.5) r=U(r,vec2(whiskers(p),33.)); r=U(r,table(p)); r=U(r,sill(p)); r=U(r,wallThings(p)); r=U(r,coats(p));
#if NIGHT<3
  r=U(r,basin(p));
#endif
 
  { vec3 q=p-ARM; q.xz=rot(1.02)*q.xz; r=U(r,chair(q,0.)); } { vec3 q=p-vec3(.70,0,1.24); q.xz=rot(.30)*q.xz; r=U(r,chair(q,0.)); }
  // stove pipe
  { vec3 q=p-STOVE; r=U(r,vec2(min(sdCyl(q-vec3(0,2.3,.0),.064,1.35),min(sdCyl(q-vec3(0,1.02,0),.075,.018),sdCyl(q-vec3(0,1.72,0),.071,.022))),7.)); }
#if NIGHT==1
  r=U(r,pail(p));
#elif NIGHT==2
  r=U(r,vec2(drift(p),47.));
#else
  if(uFlood<.5) r=U(r,vec2(wool(p),49.));
#endif
  // the lamp
  { vec3 q=p-LAMP; float R=length(q)-.125; r=U(r,vec2(R,14.)); r=U(r,vec2(min(sdCyl(q-vec3(0,.132,0),.052,.016)-.003,min(length(q+vec3(0,.134,0))-.016,min(sdCap(q,vec3(0,.14,0),vec3(0,1.,0),.0055),sdTorus(q-vec3(0,.165,0),.024,.006)))),9.)); }
  // a rug that has been walked on
  { vec3 q=p-vec3(-.12,.0,.34); float e=length(q.xz*vec2(1.,1.36)); r=U(r,vec2(max((e-1.18)*.7,q.y-.010-.0015*sin(e*55.)),27.)); }
  return r; }

float puddle(vec2 p){ vec2 q=(p-vec2(1.33,1.66))*vec2(1.,1.35); float a=atan(q.y,q.x); return .285+.035*sin(a*3.+1.)+.022*sin(a*5.+.4)-length(q); }      // more than nought where it is wet

Mat material(vec3 p,inout vec3 n,vec3 rd,float id,float t){
  Mat m=Mat(vec3(.5),vec3(0),.04,.6,0.);
  if(id<1.5){                                            // oiled boards running to the window
    float w=.158,k=floor(p.x/w),f=fract(p.x/w); float e=floor((p.z+hash1(ivec2(int(k),3))*2.1)/2.1),h=hash1(ivec2(int(k),int(e)+9)); vec2 g=vec2(p.x*9.+h*40.,p.z*1.1+h*9.); float gr=fbm(g+vec2(1.6*fbm(g*.35),0.));
    m.alb=mix(C(150,102,64),C(88,54,34),smoothstep(.25,.75,gr))*(.78+.42*h); float gap=smoothstep(.022,.008,min(f,1.-f)); float ends=smoothstep(.004,.0015,abs(fract((p.z+hash1(ivec2(int(k),3))*2.1)/2.1)-.0)*2.1); m.alb*=1.-.88*max(gap,ends); m.rough=.26+.22*gr; m.f0=.045*(1.-gap);
#if NIGHT==2
    { float l=strewn(p.xz),c=.6*vnoise(p.xz*52.)+.4*vnoise(p.xz*21.+7.),dust=smoothstep(0.,.22,(1.7-l)*.62+c-.80); m.alb=mix(m.alb,C(232,238,246),dust*.9); m.rough=mix(m.rough,.8,dust); }          // and a dusting round it
#endif
    float d=puddle(p.xz);
#if NIGHT>1
    d=-1.;
#endif
    if(d>0.){ float q=smoothstep(0.,.02,d); m.alb*=mix(1.,.42,q); m.f0=mix(m.f0,.03,q); m.rough=mix(m.rough,.0,smoothstep(.0,.012,d)); n=normalize(n+vec3((vnoise(p.xz*9.)-.5)*.02,0.,(vnoise(p.xz*9.+4.)-.5)*.02)); } else m.alb*=1.-.35*smoothstep(-.05,0.,d); }
  else if(id<2.5){ float w=fbm(p.xy*vec2(5.,1.)+p.z*3.); m.alb=C(212,228,226)*(.90+.16*w); m.rough=.5; }
  else if(id<3.5){ m.alb=C(222,214,192)*(.86+.2*fbm(vec2(p.x*1.3,(p.z-p.y)*6.))); m.rough=.6; }
  else if(id<4.5){ m.alb=mix(C(104,68,46),C(60,38,28),fbm(vec2(p.x*2.+p.z*3.,p.y*14.+p.z*9.))); m.rough=.5; }
  else if(id<5.5){ m.alb=C(24,84,92)*(.92+.14*vnoise(p.xy*6.)); m.rough=.24; m.f0=.05; }
  else if(id<6.2){ m.kind=2.; m.alb=vec3(.985,.99,.99); m.f0=.035; }
  else if(id<6.8){ m.alb=vec3(.55,.65,.7); m.f0=.25; m.rough=.02; }
  else if(id<7.5){ m.alb=C(44,43,46)*(.8+.4*vnoise(p.xy*40.)); m.f0=.07; m.rough=.42; }
  else if(id<8.5){ vec3 q=p-STOVE; q.xz=rot(.42)*q.xz; float y=(q.y-.42)/.2; float f=fbm(vec2(q.x*16.,q.y*9.-2.)); m.alb=vec3(.02); m.emit=mix(C(255,92,22),C(255,206,110),smoothstep(.34,.70,f+.25*(1.-y)))*(gSpec>.5?mix(4.5,1.1,smoothstep(.2,1.1,y+f*.4)):0.); }
  else if(id<9.5){ m.alb=C(238,188,104); m.kind=1.; m.rough=.20+.12*vnoise(p.xy*24.); }
  else if(id<10.5){ m.alb=C(190,50,36)*(.86+.22*vnoise(p.xz*14.+p.y*9.)); m.rough=.28; m.f0=.045;
    vec3 c=p-ARM; c.xz=rot(1.02)*c.xz; if(c.x<-.14&&c.x>-.21&&c.z>.14&&c.z<.21&&c.y<.425) m.alb=C(224,186,130)*(.85+.25*fbm(vec2(p.y*9.,p.x*60.))); }                                             // a new leg, not painted yet
  else if(id<11.5){ float s=step(.5,fract(p.x*17.+p.z*9.)); m.alb=mix(C(236,222,190),C(196,150,84),s*.65); m.rough=.9; m.f0=.02; if(p.z>1.7) m.alb=C(238,232,216); }
  else if(id<12.5){ m.alb=C(242,242,236); m.f0=.05; m.rough=.05; float y=p.y-.753; if((p.y<.2&&p.y>.101)||(uFlood>.5&&p.y<SURFACE+.075&&p.y>SURFACE+.056)) m.alb=C(30,62,140); if(p.z<1.4&&abs(y-.062)<.004) m.alb=C(40,76,140); if(p.z<1.4&&y>.075&&abs(y-.098)<.007) m.alb=C(40,76,140); if(p.z>1.7&&abs(p.y-.915)<.006) m.alb=C(40,76,140); }
  else if(id<13.5){ m.alb=C(246,240,224); m.rough=.7; m.f0=.02;
    if(n.y>.8&&uFlood<.5){ vec3 d=p-vec3(-.25,0,.45)-vec3(.055,.757,-.205); float k=5.; vec2 c=d.xz-vec2(.022*sin(k*2.4),.016*cos(k*1.7)); c=rot(-.55+k*.41-.9)*c; vec2 uv=vec2(c.x/.088+.5,.5-c.y/.055); if(uv.x>0.&&uv.x<1.&&uv.y>0.&&uv.y<1.&&p.y>.7735) m.alb*=atl(vec4(0,672,352,220),uv).rgb; }
    else if(n.y>.8) for(int i=ZERO;i<9;i++){ vec2 c=CARD(i),q=rot(float(i)*2.1)*(p.xz-c); vec2 uv=vec2(q.x/.124+.5,.5-q.y/.078); if(uv.x>0.&&uv.x<1.&&uv.y>0.&&uv.y<1.) m.alb*=atl(vec4(float(i%3)*352.,672.+220.*float(i/3),352,220),uv).rgb; } }
  else if(id<14.5){ float c=max(-dot(n,rd),0.); m.alb=vec3(.8); m.emit=gSpec>.5&&gPane<.5?vec3(1.,.70,.40)*mix(2.2,5.6,c):vec3(0); }
  else if(id<15.5){ vec3 q=p-vec3(-1.40,1.98,1.965); m.alb=C(248,244,230); m.rough=.4; if(n.z<-.8) m.alb*=atl(vec4(0,0,512,512),vec2(q.x/.41+.5,.5-q.y/.41)).rgb; }
  else if(id<16.5){ vec3 q=p-vec3(-1.40,1.44,1.992); m.alb=C(248,240,220); m.rough=.8; m.f0=.02; if(n.z<-.5) m.alb*=atl(vec4(512,0,512,666),vec2(q.x/.30+.5,.5-q.y/.39)).rgb; }
  else if(id<17.5){ vec3 q=p-vec3(-1.075,1.18,1.988); m.alb=atl(vec4(1936,0,112,1764),vec2(q.x/.116+.5,.5-q.y/1.474)).rgb; m.rough=.35; }
  else if(id<18.5){ m.alb=C(250,206,40)*(.85+.25*vnoise(p.xy*160.)); m.rough=.35; m.f0=.05; n=normalize(n+.18*(vec3(vnoise(p.xy*260.),vnoise(p.yz*260.),vnoise(p.xz*260.))-.5)); }
  else if(id<19.5){ vec3 q=p-vec3(.075,.856,1.875); m.alb=C(214,142,48); m.rough=.12; m.f0=.05; vec2 uv=vec2(atan(q.x,-q.z)*.055/.080+.5,.5-(q.y-.045)/.042); if(uv.x>0.&&uv.x<1.&&uv.y>0.&&uv.y<1.) m.alb=C(248,240,220)*atl(vec4(1344,1000,256,136),uv).rgb; }
  else if(id<20.5){ float y=p.y-.856; m.alb=C(240,240,234); if(fract(y/.026+.2)<.5&&y>.012&&y<.172) m.alb=C(44,92,164); m.alb*=1.-.28*smoothstep(.45,.75,fbm(p.xy*30.))*smoothstep(-.2,.8,n.y); m.rough=.16; m.f0=.05; }
  else if(id<21.5){ m.alb=C(176,28,34)*(.75+.35*fbm(p.xy*vec2(60.,46.))); float wet=smoothstep(1.35,.85,p.y); m.alb*=1.-.45*wet; m.rough=mix(.85,.26,wet); m.f0=mix(.02,.05,wet); if(abs(p.x-1.305-.004)<.0022&&p.z<1.85) m.alb*=.45; }
  else if(id<22.5){ m.alb=C(250,190,24)*(.88+.18*vnoise(p.xy*7.)); m.rough=.36; m.f0=.05; if(abs(p.x-1.795)<.0025&&p.z<1.87) m.alb*=.5; }
  else if(id<23.5){ vec2 q=p.xy-DOOR.xy; float R=length(q); m.alb=C(92,96,104)*(.8+.35*fbm(q*22.)); m.kind=1.; m.rough=.34; if(abs(R-.328)<.014||abs(R-.385)<.012||abs(R-.27)<.010||abs(R-.155)<.009){ m.alb=C(206,166,104); m.rough=.25; } }
  else if(id<24.5){ m.alb=vec3(.1); m.emit=gSpec>.5?vec3(.90,.95,1.)*(t>9.?6.:13.):vec3(0); }
  else if(id<25.5){ m.alb=mix(C(186,140,92),C(128,88,54),fbm(vec2(p.x*22.,p.y*3.+p.x*4.))); m.rough=.42; if(abs(p.x-2.42)<.235) m.alb*=.8+.35*smoothstep(.0,.16,abs(p.x-2.42)); }
  else if(id<26.5){ vec3 q=p-PLATE; float k=atl(vec4(1040,0,816,576),vec2(q.x/.404+.5,.5-q.y/.286)).r; m.alb=mix(C(30,22,14),C(238,188,104),k); m.kind=k>.5?1.:0.; m.rough=.24; }
  else if(id<27.5){ vec2 q=(p.xz-vec2(-.12,.34))*vec2(1.,1.36); float e=length(q)*9.4,k=floor(e); int h=int(k)%6; m.alb=h==0?C(196,148,78):h==1?C(34,66,92):h==2?C(222,204,168):h==3?C(150,50,42):h==4?C(222,204,168):C(40,78,100); m.alb*=.70+.45*fbm(vec2(atan(q.y,q.x)*60.*.2*k,e*3.)); m.rough=.95; m.f0=.02; }
  else if(id<28.5){ m.alb=mix(C(184,134,76),C(120,78,42),vnoise(vec2(atan(p.x+1.46,p.z-1.48)*30.,p.y*90.))); m.rough=.8; }
  else if(id>29.3&&id<29.5){ m.alb=C(206,160,104); m.rough=.5; }                                                                                                                                     // the honey dipper
  else if(id<29.5){ vec3 k=p-STOVE-vec3(.66,.045,.20),a,b; vec4 w=vec4(9); for(int n=ZERO;n<4;n++){ vec2 f=firewood(n,a,b); vec4 c=wood(k,a,b,f.x,f.y); if(abs(c.x)<abs(w.x)) w=c; } m.rough=.9;
    if(w.y>-.0030) m.alb=mix(C(226,192,140),C(180,134,84),smoothstep(.2,.9,.5+.5*sin(w.z*980.+4.*vnoise(k.xz*60.)))*.75)*(w.z>.0355?.55:1.);                                          // sawn through: the rings, and the bark round them
    else if(w.w>-.0040) m.alb=mix(C(214,172,116),C(170,122,74),vnoise(vec2(k.x*260.+k.z*190.,k.y*14.)));                                                                       // split: the grain
    else m.alb=mix(C(118,92,72),C(56,42,34),fbm(vec2(atan(k.x,k.z)*16.,k.y*34.))); }
  else if(id<30.5){ vec3 q=p-CAT; q.xz=rot(.226)*q.xz; vec2 c=q.xz-vec2(.012,.032),at; float a=atan(c.y,c.x),R=length(c),ta=tailAt(c,at); vec3 h=catHead(q);
    bool head=length(h/vec3(1.,1.05,1.05))<.070&&h.z<.030,tail=length(vec3(c.x-at.x,q.y-.021,c.y-at.y))<.0222&&!head; float hx=abs(h.x);
    float w=fbm(q.xz*11.+q.y*4.); float st=tail?smoothstep(-.1,.5,sin(ta*21.+w*2.)):head?smoothstep(.2,.8,sin(hx*230.-1.2))*smoothstep(.012,.026,h.y)*smoothstep(.044,.030,hx)+.8*smoothstep(.4,.9,sin(h.y*300.+h.x*0.+hx*120.))*smoothstep(.030,.040,hx)*smoothstep(.020,.004,h.y):
      smoothstep(-.05,.65,sin(a*12.+3.2*w+(R-.1)*14.))*smoothstep(.055,.110,R+.35*q.y)*smoothstep(.022,.060,q.y);
    float f=.7*vnoise(vec2(a*17.,R*170.+q.y*150.))+.3*vnoise(vec2(a*40.,R*330.+q.y*300.)); if(head) f=vnoise(h.xy*330.);
    m.alb=mix(C(214,150,88),C(134,78,42),clamp(st,0.,1.)*.85)*(.72+.46*f);
    vec3 white=C(244,234,216)*(.84+.2*f); float feet=min(length((q-vec3(.046,.019,-.146))*vec3(1.,1.,1.2)),length((q-vec3(-.044,.020,-.150))*vec3(1.,1.,1.2)));
    m.alb=mix(m.alb,white,smoothstep(.030,.022,feet)*(tail?0.:1.)); m.alb=mix(m.alb,white,smoothstep(.024,.008,q.y)*(tail?.25:.7)); if(tail) m.alb=mix(m.alb,white,smoothstep(-2.50,-2.62,ta));
    if(head){ float mz=length((h-vec3(0,-.020,-.056))/vec3(.0225,.0170,.030)); m.alb=mix(m.alb,white,smoothstep(1.12,.92,mz)); m.alb=mix(m.alb,white,.8*smoothstep(.0045,.0020,abs(length(vec2(hx-.0245,(h.y-.005)*1.25))-.0165))*step(h.y,.002)*0.);
      if(length((h-vec3(0,-.0070,-.0705))/vec3(.0070,.0050,.0060))<1.) m.alb=C(206,116,108);
      float ml=min(abs(h.x)+step(h.y,-.0195)+step(-.0100,h.y),abs(h.y+.0195+.0030*cos(min(hx,.0125)*250.)-.0030)+step(.0125,hx)); if(h.z<-.055&&ml<.0009) m.alb=C(92,54,44);
      float ey=h.y-.0065+.0052*cos(clamp((hx-.0240)/.0125,-1.,1.)*1.5708); if(h.z<-.018&&abs(hx-.0240)<.0125&&abs(ey)<.0014) m.alb=C(38,22,18); }
    if(h.y>.040&&catEar(h)<.0035&&n.z<.1){ vec2 e=vec2(hx-.034,h.y-.038); e=rot(.34)*e; if(abs(e.x)*.885+e.y*.465<.0130) m.alb=mix(m.alb,C(222,150,132),.75); }
    m.rough=.9; m.f0=.02; }
  else if(id<31.5){ m.alb=C(132,128,126)*(.72+.5*fbm(p.xz*7.)); m.rough=.7; }
  else if(id<32.5){ m.kind=3.; m.f0=.17; m.alb=vec3(.07,.155,.165); m.emit=vec3(.009,.024,.027);                                                                    // sea water: more of a mirror than it should be, and murky
    n=normalize(vec3((fbm(p.xz*vec2(2.4,3.6)+3.)-.48)*.085,1.,(fbm(p.xz*vec2(2.0,5.2)+9.)-.48)*.15)); }
  else if(id<33.5){ m.alb=C(206,186,146); m.rough=.9; }
  else if(id<34.5){ m.alb=C(226,132,88); m.kind=1.; m.rough=.17; }
  else if(id<35.5){ float g=fbm(vec2(p.x*3.,p.z*26.)); m.alb=mix(C(122,70,42),C(74,40,26),g); m.rough=.16+.1*g; m.f0=.05; }
  else if(id<36.5){ m.alb=C(222,222,216); m.kind=1.; m.rough=.12; }
  else if(id<37.5){ m.alb=C(20,20,24); m.rough=.3; }
  else if(id<39.5){ bool g=p.x<1.55; vec2 q=vec2(p.x-(g?1.183:1.917),p.y-1.742); m.alb=C(246,240,224)*atl(g?vec4(1040,1000,300,66):vec4(1040,1070,300,66),vec2(q.x/.196+.5,.5-q.y/.0432)).rgb; }
  else if(id<40.5){ m.alb=C(28,36,58); m.rough=.8; if(p.y<1.632) m.alb=C(14,14,18); }
  else if(id<41.5){ vec2 q=p.xz-BASIN.xz-vec2(.012,.050); float r=length(q); m.alb=C(196,214,214)*.8; m.f0=.05; m.rough=0.; n=normalize(vec3(q.x,0.,q.y)/max(r,.01)*.10*sin(r*170.)*exp(-r*16.)+vec3(0,1,0)); }       // rings on the water in the basin
  else if(id<42.){ m.alb=C(238,188,104); m.kind=1.; m.rough=.20; }
  else if(id<42.5){ m.alb=C(22,84,150)*(.7+.5*vnoise(p.xy*40.)); m.f0=.07; m.rough=.03; }                                                                                       // a glass fishing float
  else if(id<43.5){ vec2 q=p.xz-PAIL.xz-vec2(-.012,.010); float r=length(q); m.alb=C(150,164,166)*.5; m.f0=.05; m.rough=0.; n=normalize(vec3(q.x,0.,q.y)/max(r,.008)*.16*sin(r*210.)*exp(-r*14.)+vec3(0,1,0)); }
  else if(id<44.5){ float g=vnoise(p.xy*60.+p.z*50.); m.alb=C(176,182,188)*(.78+.30*g); m.kind=1.; m.rough=.30+.16*g; }
  else if(id<45.5){ m.alb=C(172,24,26); m.rough=.22; m.f0=.05; }
  else if(id<46.5){ m.alb=C(240,244,248)*(.93+.1*vnoise(p.xy*90.)); m.rough=.30; m.f0=.035; }
  else if(id<47.5){ m.alb=C(238,243,250); m.rough=.8; m.f0=.02; n=normalize(n+.34*(vec3(vnoise(p.xz*240.),vnoise(p.xy*240.+9.),vnoise(p.yz*240.+5.))-.5)); if(hash1(ivec2(floor(p.xz*520.)))>.985){ m.f0=.5; m.rough=.12; } }
  else if(id<48.5){ vec2 q=p.xz-BASIN.xz; float c=fbm(q*16.),k=smoothstep(.02,.0,abs(fbm(q*7.+3.)-.5)); m.alb=mix(C(196,104,186),C(228,164,216),smoothstep(.35,.7,c)); m.alb=mix(m.alb,C(240,214,236),k*.6); m.rough=.10; m.f0=.05; }
  else if(id<49.5){ m.alb=C(238,122,34)*(.7+.5*vnoise(p.xz*900.)); m.rough=.95; m.f0=.02; }
  else { vec3 e=p-vec3(-.25,0,.45)-vec3(.232,.753,.105); bool shell=id<50.3&&length((e-vec3(0,.066,0)).xz)>.0165; float y=length(e.xz); m.alb=shell||id>50.3?C(222,170,128)*(.92+.14*vnoise(p.xy*300.)):y<.0085?C(250,176,40):C(250,248,238); if(id>50.3&&n.y>.2&&p.y>.753+.0105) m.alb=C(250,248,238); m.rough=.4; m.f0=.04; }
  return m; }

#if NIGHT==1
const vec4 SHARE=vec4(.26,.44,.09,0.);                   // how often each of them is asked for its light: the lamp, the window, the fire, the moon. The rest goes to the round door
#elif NIGHT==2
const vec4 SHARE=vec4(.34,.13,.12,.20);
#else
const vec4 SHARE=vec4(.48,.06,.18,0.);
#endif
void light(vec3 p,out vec3 d,out float len,out vec3 e){
  float u=rnd(); vec2 j=rnd2(); vec3 c,v; e=vec3(0);
  if(u<SHARE.x){ vec3 w=normalize(p-LAMP); float R=.127,a=6.2832*j.y,s=sqrt(j.x)*R; c=LAMP+basis(w,vec3(s*cos(a),s*sin(a),0.)); v=c-p; len=length(v); d=v/len; e=LAMP_C*(PI*R*R/(len*len))/SHARE.x; len-=sqrt(max(R*R-s*s,0.))+.006; return; } u-=SHARE.x;
  if(u<SHARE.y){ c=vec3(WIN+(j-.5)*2.*(WINH-.045),2.13); v=c-p; len=length(v); d=v/len; e=DAY*skyLight(toW(d))*max(d.z,0.)*(4.*(WINH.x-.045)*(WINH.y-.045))/(max(len*len,.03)*SHARE.y); return; } u-=SHARE.y;
  if(u<SHARE.z){ vec3 q=vec3((j.x-.5)*.21,.52+(j.y-.5)*.17,-.246),nn=vec3(0,0,-1); q.xz=q.xz*rot(.42); nn.xz=nn.xz*rot(.42); c=STOVE+q; v=c-p; len=length(v); d=v/len; e=FIRE_C*(.0357*max(-dot(d,nn),0.)/(max(len*len,.02)*SHARE.z)); len-=.004; return; } u-=SHARE.z;
#if NIGHT==2
  if(u<SHARE.w){ vec3 m=LUM; m.xz=rot(TURN)*m.xz; m=normalize(vec3(m.x-.10,.60,m.z)); d=normalize(m+.010*(vec3(j,rnd())-.5)); len=TMAX; e=LUM_C*3.6/SHARE.w; return; } u-=SHARE.w;                                                    // it stands higher than the one in the window, to reach the floor
#endif
  float left=1.-dot(SHARE,vec4(1));
  if(u<left*.78){ float a=6.2832*j.x; c=DOOR+vec3(.441*cos(a),.441*sin(a),.012); v=c-p; len=length(v); d=v/len; e=MOON_C*(.036*max(d.z,0.)/(max(len*len,.01)*left*.78)); }
  else { c=DOOR+vec3((j.x-.5)*.16,(j.y-.5)*.016,.012); v=c-p; len=length(v); d=v/len; e=MOON_C*(.0026*max(d.z,0.)/(max(len*len,.01)*left*.22)); } }

vec3 glow(vec3 ro,vec3 rd,float t){                      // the air in front of the round door is never quite clear
  float s=(DOOR.z-.10-ro.z)/rd.z; if(s<=0.||s>t) return vec3(0); vec2 q=(ro+rd*s).xy-DOOR.xy; float r=length(q),a=atan(q.y,q.x),d=max(r-.44,0.),ray=.75+.25*sin(a*7.+1.)*sin(a*3.-.6);
  return vec3(.80,.90,1.)*(.40*exp(-d*12.)*ray+.060*exp(-d*3.2))*smoothstep(.36,.445,r); }
