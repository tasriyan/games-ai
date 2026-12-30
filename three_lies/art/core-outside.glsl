// The path tracer for the pictures from outside the house: a wide view with a flat ground, a haze and smoke. The one for inside is core.glsl.
// The scene file supplies map(), the height of the plane, material(), light(), sky(), smoke() and air().
// Only one ray is traced per turn of the main loop, so map() is compiled in as few places as possible.

#define PI 3.14159265
#define ZERO min(uFrame,0)

uint rs;
uint pcg(){ uint s=rs; rs=s*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float rnd(){ return float(pcg()>>8u)/16777216.; }
vec2 rnd2(){ return vec2(rnd(),rnd()); }

//NOISE
float hash3(ivec3 q){ uint n=uint(q.x)*1597334677u^uint(q.y)*3812015801u^uint(q.z)*2798796415u; n=(n^(n>>15u))*2246822519u; n^=n>>13u; return float(n>>8u)/16777216.; }
float vnoise3(vec3 p){ vec3 i=floor(p),f=p-i; f=f*f*(3.-2.*f); ivec3 q=ivec3(i); ivec2 e=ivec2(0,1);
  return mix(mix(mix(hash3(q),hash3(q+e.yxx),f.x),mix(hash3(q+e.xyx),hash3(q+e.yyx),f.x),f.y),
             mix(mix(hash3(q+e.xxy),hash3(q+e.yxy),f.x),mix(hash3(q+e.xyy),hash3(q+e.yyy),f.x),f.y),f.z); }
float sdBox(vec3 p,vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.); }
float sdBox2(vec2 p,vec2 b){ vec2 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,q.y),0.); }
float sdCyl(vec3 p,float r,float h){ vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h); return min(max(d.x,d.y),0.)+length(max(d,0.)); }
float sdCap(vec3 p,vec3 a,vec3 b,float r){ vec3 pa=p-a,ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.); return length(pa-ba*h)-r; }
float sdCone(vec3 p,float r1,float r2,float h){            // r1 at the bottom, r2 at the top, half height h
  vec2 q=vec2(length(p.xz),p.y),k1=vec2(r2,h),k2=vec2(r2-r1,2.*h);
  vec2 ca=vec2(q.x-min(q.x,(q.y<0.)?r1:r2),abs(q.y)-h),cb=q-k1+k2*clamp(dot(k1-q,k2)/dot(k2,k2),0.,1.);
  float s=(cb.x<0.&&ca.y<0.)?-1.:1.; return s*sqrt(min(dot(ca,ca),dot(cb,cb))); }
float sdEll(vec3 p,vec3 r){ float k0=length(p/r),k1=length(p/(r*r)); return k0*(k0-1.)/k1; }
float sdTorus(vec3 p,float R,float r){ return length(vec2(length(p.xz)-R,p.y))-r; }
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }

struct Mat{ vec3 alb; vec3 emit; float f0; float rough; float metal; };
float gShadow=0.;          // 1 while a ray towards the sun is being traced: a scene can give a thing a false shadow
float gMirror=0.;          // 1 once a ray has bounced off still water: a scene can give a thing a false reflection
float gBounce=0.;

//SCENE

vec3 nrm(vec3 p,float e){ vec3 n=vec3(0);
  for(int i=ZERO;i<4;i++){ vec3 d=.5773*(2.*vec3(((i+3)>>1)&1,(i>>1)&1,i&1)-1.); n+=d*map(p+e*d).x; }
  return normalize(n); }

vec2 march(vec3 ro,vec3 rd,float tmax){
  float t=0.; vec2 h=vec2(1.,-1.);
  for(int i=ZERO;i<STEPS;i++){
    h=map(ro+rd*t);
    if(h.x<.0006+t*.00035) return vec2(t,h.y);
    t+=h.x*STEPK; if(t>tmax) break; }
  return vec2(tmax,-1.); }


vec3 basis(vec3 n,vec3 v){ float s=n.z>=0.?1.:-1.,a=-1./(s+n.z),b=n.x*n.y*a;
  return v.x*vec3(1.+s*n.x*n.x*a,s*b,-s*n.x)+v.y*vec3(b,s+n.y*n.y*a,-n.y)+v.z*n; }
vec3 cosDir(vec3 n){ vec2 u=rnd2(); float r=sqrt(u.x),a=2.*PI*u.y; return basis(n,vec3(r*cos(a),r*sin(a),sqrt(max(0.,1.-u.x)))); }
vec3 ggxHalf(vec3 n,float rough){ vec2 u=rnd2(); float a=rough*rough; float c=sqrt((1.-u.x)/(1.+(a*a-1.)*u.x)),s=sqrt(max(0.,1.-c*c)),f=2.*PI*u.y;
  return basis(n,vec3(s*cos(f),s*sin(f),c)); }
vec3 sunDir(){ vec2 u=rnd2(); float c=1.-u.x*(1.-cos(SUN_R)),s=sqrt(max(0.,1.-c*c)),f=2.*PI*u.y; return basis(SUN,vec3(s*cos(f),s*sin(f),c)); }


vec3 radiance(vec3 ro,vec3 rd){
  vec3 L=vec3(0),T=vec3(1),pend=vec3(0),nro=ro,nrd=rd;
  bool shadow=false,spec=true; int bounce=0,drops=0; float first=1.,slen=TMAX;
  for(int i=ZERO;i<RAYS;i++){
    float tmax=shadow?slen:TMAX; bool ground=false;
    float tp=(PLANE_Y-ro.y)/rd.y;
    if(!shadow&&tp>0.&&tp<tmax){ tmax=tp; ground=true; }
    gShadow=shadow?1.:0.;
    vec2 h=march(ro,rd,tmax);
    if(shadow){ if(h.y<0.) L+=pend; shadow=false; ro=nro; rd=nrd; continue; }
    if(h.y<0.&&!ground){
      if(first>.5){ vec4 a=smoke(ro,rd,TMAX); L+=a.rgb; T*=a.a; }
      vec3 s=sky(rd); if(spec) s+=sunDisc(rd); L+=T*s; break; }
    vec3 p=ro+rd*h.x,n; float id=h.y;
    if(h.y<0.){ p.y=PLANE_Y; id=0.; n=vec3(0,1,0); }
    else n=nrm(p,.0008+h.x*.0002);
    vec3 gn=n;
    Mat m=material(p,n,rd,id,h.x);
    if(first>.5){ vec4 a=air(ro,rd,h.x); L+=T*a.rgb; T*=a.a; first=0.; }
    L+=T*m.emit;
    if(bounce>=BOUNCES) break;
    bounce++;
    gBounce=float(bounce);
    float c=clamp(-dot(n,rd),0.,1.),F=m.f0+(1.-m.f0)*pow(1.-c,5.)*(1.-m.rough*.85);
    vec3 off=p+gn*(.0015+h.x*.0006);
    if(m.metal>.5||rnd()<F){
      vec3 hn=m.rough>.02?ggxHalf(n,m.rough):n; vec3 r=reflect(rd,hn);
      if(dot(r,gn)<=0.) r=reflect(r,gn);
      if(m.metal>.5) T*=m.alb;
      if(id<.5&&m.rough<.1) gMirror=1.;
      spec=m.rough<.25; ro=off; rd=r;
    } else {
      T*=m.alb; spec=false;
      nro=off; nrd=cosDir(n);
      vec3 sd,se; light(nro,sd,slen,se); float nl=dot(n,sd);
      if(nl>0.&&dot(gn,sd)>0.&&se.x+se.y>1e-5){ pend=T*se*nl/PI; ro=nro; rd=sd; shadow=true; }
      else { ro=nro; rd=nrd; }
    }
    if(bounce>2){ float q=clamp(max(T.x,max(T.y,T.z)),.08,.97); if(rnd()>q) break; T/=q; }
  }
  return L; }

void main(){
  ivec2 px=ivec2(gl_FragCoord.xy);
  rs=uint(px.x)*1973u+uint(px.y)*9277u+uint(uFrame)*26699u+uint(uSeed)*7919u; rs^=rs<<13u; pcg(); pcg();
  vec2 j=rnd2(); j=vec2(j.x<.5?sqrt(2.*j.x)-1.:1.-sqrt(2.-2.*j.x),j.y<.5?sqrt(2.*j.y)-1.:1.-sqrt(2.-2.*j.y));
  vec2 uv=(vec2(px)+.5+j*.75-.5*uRes)/uRes.x*2.+uShift;
  vec3 f=normalize(uAt-uCam),r=normalize(cross(vec3(0,1,0),f)),u=cross(f,r);
  vec3 rd=normalize(uv.x*r*uTan+uv.y*u*uTan+f),ro=uCam;
  vec3 c=radiance(ro,rd);
  if(any(isnan(c))||any(isinf(c))) c=vec3(0);
  float m=max(c.x,max(c.y,c.z)); if(m>CLAMP) c*=CLAMP/m;
  o=vec4(c,1);
}
