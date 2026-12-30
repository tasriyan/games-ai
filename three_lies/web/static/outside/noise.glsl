// Small helpers that the renderer and the live window share.
float hash1(ivec2 q){ uint n=uint(q.x)*1597334677u^uint(q.y)*3812015801u; n=(n^(n>>15u))*2246822519u; n^=n>>13u; return float(n>>8u)/16777216.; }
float hash1(float x){ return hash1(ivec2(int(floor(x)),7)); }
float vnoise(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); ivec2 q=ivec2(i);
  return mix(mix(hash1(q),hash1(q+ivec2(1,0)),f.x),mix(hash1(q+ivec2(0,1)),hash1(q+ivec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vnoise(p); p=mat2(1.6,1.2,-1.2,1.6)*p+17.3; a*=.5; } return s; }
vec3 C(int r,int g,int b){ return pow(vec3(r,g,b)/255.,vec3(2.2)); }      // a colour as a painter would name it, turned into light
mat2 rot(float a){ float c=cos(a),s=sin(a); return mat2(c,-s,s,c); }
