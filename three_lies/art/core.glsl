// A small path tracer for rooms described as distance fields.
// A scene file supplies map(), material(), beyond() for what lies outside the glass, and light() for its lamps.
// Only one ray is traced per turn of the main loop, so map() is compiled in as few places as possible.

#define PI 3.14159265
#define ZERO min(uFrame,0)

uint rs;
uint pcg(){ uint s=rs; rs=s*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float rnd(){ return float(pcg()>>8u)/16777216.; }
vec2 rnd2(){ return vec2(rnd(),rnd()); }

//NOISE

vec2 U(vec2 a,vec2 b){ return a.x<b.x?a:b; }
float sdBox(vec3 p,vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.); }
float sdBox2(vec2 p,vec2 b){ vec2 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,q.y),0.); }
float sdCyl(vec3 p,float r,float h){ vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h); return min(max(d.x,d.y),0.)+length(max(d,0.)); }
float sdDisc(vec3 p,float r,float h){ vec2 d=abs(vec2(length(p.xy),p.z))-vec2(r,h); return min(max(d.x,d.y),0.)+length(max(d,0.)); }   // a cylinder that faces the room
float sdCap(vec3 p,vec3 a,vec3 b,float r){ vec3 pa=p-a,ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.); return length(pa-ba*h)-r; }
float sdCone(vec3 p,float r1,float r2,float h){            // r1 at the bottom, r2 at the top, half height h
  vec2 q=vec2(length(p.xz),p.y),k1=vec2(r2,h),k2=vec2(r2-r1,2.*h);
  vec2 ca=vec2(q.x-min(q.x,(q.y<0.)?r1:r2),abs(q.y)-h),cb=q-k1+k2*clamp(dot(k1-q,k2)/dot(k2,k2),0.,1.);
  float s=(cb.x<0.&&ca.y<0.)?-1.:1.; return s*sqrt(min(dot(ca,ca),dot(cb,cb))); }
float sdEll(vec3 p,vec3 r){ float k0=length(p/r),k1=length(p/(r*r)); return k0*(k0-1.)/k1; }
float sdTorus(vec3 p,float R,float r){ return length(vec2(length(p.xz)-R,p.y))-r; }
float sdRing(vec3 p,float R,float r){ return length(vec2(length(p.xy)-R,p.z))-r; }     // a torus that faces the room
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }

struct Mat{ vec3 alb; vec3 emit; float f0; float rough; float kind; };      // kind: 0 plain, 1 metal, 2 thin glass, 3 water
float gShadow=0.;          // 1 while a ray towards a lamp is being traced: glass and water let it through
float gSpec=1.;            // 1 while a ray comes straight from the eye or off something shiny: only then do lamps show themselves
float gDry=0.;             // 1 once a ray has gone under the water
float gPane=0.;            // 1 once a ray has been thrown back by a pane of glass
float gOut=1.;             // 1 while a ray from the eye has gone through nothing but glass: what it sees outside is left to the live window

vec4 atl(vec4 r,vec2 uv){ return textureLod(uAtlas,(r.xy+clamp(uv,.002,.998)*r.zw)/2048.,0.); }     // a piece of the sheet of lettering, in its own pixels

vec3 basis(vec3 n,vec3 v){ float s=n.z>=0.?1.:-1.,a=-1./(s+n.z),b=n.x*n.y*a;
  return v.x*vec3(1.+s*n.x*n.x*a,s*b,-s*n.x)+v.y*vec3(b,s+n.y*n.y*a,-n.y)+v.z*n; }

vec3 cosDir(vec3 n){ vec2 u=rnd2(); float r=sqrt(u.x),a=2.*PI*u.y; return basis(n,vec3(r*cos(a),r*sin(a),sqrt(max(0.,1.-u.x)))); }

//SCENE

vec3 nrm(vec3 p,float e){ vec3 n=vec3(0);
  for(int i=ZERO;i<4;i++){ vec3 d=.5773*(2.*vec3(((i+3)>>1)&1,(i>>1)&1,i&1)-1.); n+=d*map(p+e*d).x; }
  return normalize(n); }

vec2 march(vec3 ro,vec3 rd,float tmax){
  float t=0.; vec2 h=vec2(1.,-1.);
  for(int i=ZERO;i<STEPS;i++){
    vec3 p=ro+rd*t; if(OPEN(p)) return vec2(tmax,-1.);
    h=map(p);
    if(h.x<(gSpec>.5&&gShadow<.5?.0004+t*.00025:.0010+t*.0006)) return vec2(t,h.y);
    t+=h.x*STEPK; if(t>tmax) break; }
  return vec2(tmax,-1.); }

vec3 ggxHalf(vec3 n,float rough){ vec2 u=rnd2(); float a=rough*rough; float c=sqrt((1.-u.x)/(1.+(a*a-1.)*u.x)),s=sqrt(max(0.,1.-c*c)),f=2.*PI*u.y;
  return basis(n,vec3(s*cos(f),s*sin(f),c)); }

vec3 radiance(vec3 ro,vec3 rd){
  vec3 L=vec3(0),T=vec3(1),pend=vec3(0),nro=ro,nrd=rd;
  bool shadow=false; int bounce=0; float slen=TMAX,first=1.;
  for(int i=ZERO;i<RAYS;i++){
    gShadow=shadow?1.:0.;
    vec2 h=march(ro,rd,shadow?slen:TMAX);
    if(shadow){ if(h.y<0.) L+=pend; shadow=false; ro=nro; rd=nrd; continue; }
#ifdef GLOWALL
    if(uMode==0&&gSpec>.5) L+=T*glow(ro,rd,h.y<0.?TMAX:h.x);
#endif
    if(h.y<0.){
      if(uMode==3) return T;
      if(uMode==5) return vec3(0);
      if(uMode==0&&uHole>.5&&gOut>.5) break;                             // left out here: the page draws it, and mode 4 tells the developer how bright it is
      if(uMode==4&&gOut<.5) break;
      if(uMode==1) return vec3(1);
      if(uMode==2) return vec3(0);
      if(gSpec>.5) L+=T*beyond(ro,rd);
#ifdef SKYHITS
      else L+=T*skyLight(toW(rd));                                       // else light() has already counted the daylight that comes in at the window
#endif
      break; }
    vec3 p=ro+rd*h.x,n=nrm(p,.0006+h.x*.0002),gn=n;
    Mat m=material(p,n,rd,h.y,h.x);
    if(m.kind>1.5){                                                  // through a pane, or down into the water
      float c=clamp(abs(dot(n,rd)),.02,1.),F=m.f0+(1.-m.f0)*pow(1.-c,5.); if(m.kind<2.5) F=2.*F/(1.+F);
      if(uMode==3||uMode==4) T*=1.-F;
      if(uMode==0&&rnd()<F){ gOut=0.; rd=reflect(rd,n); ro=p+gn*.002; gSpec=1.; if(m.kind<2.5) gPane=1.; if(++bounce>BOUNCES) break; continue; }
      if(m.kind<2.5){ T*=m.alb; ro=p+rd*(PANE/c); }
      else { if(uMode==0) L+=T*m.emit; T*=m.alb; gDry=1.; rd=refract(rd,n,1./1.33); ro=p+rd*.002; }
      continue; }
    if(uMode==3||uMode==4) return vec3(0);
    if(uMode==5) return vec3(abs(h.y-42.)<.6?1:0);                       // the pointer of the tide board, which the page moves by itself
    gOut=0.;
    if(uMode==1) return m.kind>.5||m.emit.x+m.emit.y+m.emit.z>.02?vec3(1):m.alb;
    if(uMode==2) return n;
#ifndef GLOWALL
    if(first>.5){ L+=T*glow(ro,rd,h.x); first=0.; }
#endif
    L+=T*m.emit;
    if(++bounce>BOUNCES) break;
    float c=clamp(-dot(n,rd),0.,1.),F=m.f0+(1.-m.f0)*pow(1.-c,5.)*(1.-m.rough*.85);
    vec3 off=p+gn*(.0012+h.x*.0004);
    if(m.kind>.5||rnd()<F){
      vec3 hn=m.rough>.02?ggxHalf(n,m.rough):n,r=reflect(rd,hn);
      if(dot(r,gn)<=0.) r=reflect(r,gn);
      if(m.kind>.5) T*=m.alb;
      gSpec=1.; ro=off; rd=r;
    } else {
      T*=m.alb; gSpec=0.;
      nro=off; nrd=cosDir(n);
      vec3 sd,se; light(nro,sd,slen,se); float nl=dot(n,sd);
      if(nl>0.&&dot(gn,sd)>0.&&se.x+se.y>1e-5){ pend=T*se*nl/PI; ro=nro; rd=sd; shadow=true; }
      else { ro=nro; rd=nrd; }
    }
    if(bounce>2){ float q=clamp(max(T.x,max(T.y,T.z)),.08,.97); if(rnd()>q&&!shadow) break; if(!shadow) T/=q; }
  }
  return L; }

void main(){
  ivec2 px=ivec2(gl_FragCoord.xy);
  rs=uint(px.x)*1973u+uint(px.y)*9277u+uint(uFrame)*26699u+uint(uSeed)*7919u+uint(uMode)*977u; rs^=rs<<13u; pcg(); pcg();
  vec2 j=rnd2(); j=vec2(j.x<.5?sqrt(2.*j.x)-1.:1.-sqrt(2.-2.*j.x),j.y<.5?sqrt(2.*j.y)-1.:1.-sqrt(2.-2.*j.y));
  vec2 uv=(vec2(px)+.5+j*.72-.5*uRes)/uRes.x*2.+uShift;
  vec3 f=normalize(uAt-uCam),r=normalize(cross(vec3(0,1,0),f)),u=cross(f,r);
  vec3 rd=normalize(uv.x*r*uTan+uv.y*u*uTan+f),ro=uCam;
  if(uLens>0.){ vec3 fp=ro+rd*(uFocus/dot(rd,f)); vec2 a=rnd2(); a=sqrt(a.x)*uLens*vec2(cos(6.2832*a.y),sin(6.2832*a.y)); ro+=r*a.x+u*a.y; rd=normalize(fp-ro); }
  vec3 c=radiance(ro,rd);
  if(any(isnan(c))||any(isinf(c))) c=vec3(0);
  if(uMode==0){ float m=max(c.x,max(c.y,c.z)); if(m>CLAMP) c*=CLAMP/m; }
  o=vec4(c,1);
}
