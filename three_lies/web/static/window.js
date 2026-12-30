// The sea, the sky and the weather outside the keeper's window, drawn while you look: the tide really comes in.
// The pictures of the room have a hole where the glass is. A canvas with this drawing lies behind them.
import { CAMERAS } from './cameras.js';

const HEAD = `#version 300 es
precision highp float;precision highp int;
uniform vec2 uRes,uCorner,uShift;uniform vec3 uCam,uAt;uniform float uTan,uTide,uTime,uScale,uEv;out vec4 o;
#define EYE vec3(0,2.85,.1)
`;

const TAIL = `
// ── the glass ──
const vec2 WIN=vec2(.025,1.64),WINH=vec2(.925,.78);
#if SKY==1
vec3 drops(vec2 p,out vec3 lens){                         // rain on the pane: how it bends the view, and how clear it leaves the misted glass. lens: where in a drop this is, -1 to 1, and whether it is in one at all
  vec2 bend=vec2(0); float clear=0.; lens=vec3(0);
  for(int k=0;k<2;k++){ float n=k==0?19.:41.; vec2 q=p*n+float(k)*vec2(3.7,9.1),i=floor(q),f=q-i-.5; ivec2 c=ivec2(i)+k*511; float h=hash1(c),few=k==0?.70:.62; if(h<few) continue; vec2 d=f-.5*(vec2(hash1(c+71),hash1(c+39))-.5); float big=(h-few)/(1.-few); d.y*=.80+.16*hash1(c+9); d.x+=.10*sin(d.y*9.+h*50.)*d.y; float r=.07+.21*big*big;
    float l=length(d)/r; if(l<1.){ lens=vec3(d/r,1.); clear=1.; } }
  { vec2 q=vec2(p.x*8.,p.y*1.3),i=vec2(floor(q.x),0.); float h=hash1(ivec2(int(i.x),77)),t=uTime*(.05+.16*h)+h*17.; q.y+=t; i.y=floor(q.y); vec2 f=q-i; float g=hash1(ivec2(i)+13); if(g>.45){ float wx=.5+.42*(g-.72)+.07*sin((p.y+g)*15.)+.03*sin(p.y*37.); vec2 d=vec2((f.x-wx)/8.,(f.y-.14)/1.3)*(66.+40.*g);
    float l=length(d*vec2(1.,d.y>0.?.62:.95)); if(l<.5){ lens=vec3(d*vec2(1.,d.y>0.?.62:.95)*2.,1.); clear=1.; } else if(f.y>.14){ float w=.24*(1.-.75*(f.y-.14)); if(abs(d.x)<w){ bend.x+=d.x/w*.07; clear=max(clear,.85); } } } }
  return vec3(bend,clear); }
vec3 inDrop(vec3 rd,vec2 q){                              // a drop shows all there is outside, very small and upside down
  float e=.03-q.y*.19-q.y*abs(q.y)*.30,rim=dot(q,q); vec3 d=toW(normalize(vec3(rd.x-q.x*.5,max(e,.004),1.))),low=mix(C(196,152,104)*.55,C(74,96,112)*.62,clamp(uTide*.55-.2,0.,1.));
  return mix(low*(1.-.35*smoothstep(0.,-.5,e)),skyW(d)*1.12,smoothstep(-.05,.04,e))*(1.-.45*smoothstep(.60,1.,rim)); }
vec3 through(vec3 ro,vec3 rd){ vec3 p=ro+rd*((2.075-ro.z)/rd.z),lens,k=drops(p.xy-WIN,lens); vec2 w=(p.xy-WIN)/WINH; if(lens.z>0.) return inDrop(rd,lens.xy);
  vec3 v=rd; v.xy-=k.xy*vec2(.9,1.1); v=normalize(v); vec3 c=beyond(p,v); float mist=(1.-k.z)*(.05+.40*smoothstep(-.35,-1.05,w.y+.16*fbm(p.xy*7.))+.16*smoothstep(.72,1.,abs(w.x))); return mix(c,vec3(.36,.38,.38),mist); }
#elif SKY==2
float plume(vec2 q,float seed){                          // one frond of ice, growing upwards from q=0 along a bent quill, ragged at its edge
  float L=.17+.22*seed; if(q.y<-.01||q.y>L||abs(q.x)>.12) return 0.; q.x-=(seed-.5)*3.2*q.y*q.y+.006*sin(q.y*40.+seed*9.); float h=q.y/L,x=abs(q.x),side=q.x<0.?3.7:9.2;
  float w=(.010+.060*pow(1.-h,.8)*smoothstep(-.02,.05,q.y))*(.45+.85*vnoise(vec2(q.y*75.,side+seed*30.))),n=.0088,k=(q.y-x*1.45+x*x*4.)/n+.5*vnoise(vec2(q.y*30.,side)),b=abs(fract(k)-.5);
  float barb=smoothstep(.50,.10,b)*(.55+.45*vnoise(vec2(floor(k)*3.1,side))),grain=.55+.9*vnoise(q*430.); return clamp(max(smoothstep(.0030,.0004,x)*.9,barb*smoothstep(w,w*.35,x))*grain,0.,1.)*smoothstep(1.,.72,h); }
vec3 through(vec3 ro,vec3 rd){ vec3 p=ro+rd*((2.075-ro.z)/rd.z); vec2 w=p.xy-WIN; vec3 c=beyond(ro,rd);
  const vec2 P=vec2(.4625,.52); vec2 cell=(w+WINH)/P,i=floor(cell),f=(cell-i)*P; ivec2 id=ivec2(i); bool broken=id==ivec2(2,0); vec2 e=min(f,P-f); float edge=min(min(e.x,(P-f).y),f.y*.55);
  float g=fbm(w*9.+i*3.1),x=0.,m=smoothstep(.075,.0,edge-.075*g);                                                                        // a crust along the bars, thickest at the bottom
  if(!broken) for(int k=0;k<9;k++){ float s=hash1(id*7+ivec2(k,k*3)),t=hash1(id*5+ivec2(k*3,k+40)); vec2 o; float a; if(k<5){ o=vec2(P.x*(float(k)+.5+.7*(s-.5))/5.,-.012); a=(s-.5)*1.7; } else if(k<8){ float l=k==6?1.:0.; o=vec2(mix(-.008,P.x+.008,l),P.y*(.10+.62*t)); a=mix(1.,-1.,l)*(1.05+.5*(s-.5)); } else { o=vec2(P.x*s,P.y+.008); a=3.14+1.2*(s-.5); }
    x=max(x,plume(rot(a)*(f-o),t)); }
  float tex=fbm(w*42.+g*3.); if(broken){ m=smoothstep(.024,.010,min(e.x,e.y)-.018*fbm(w*21.)); x=0.; }
  vec3 thin=vec3(.20,.30,.50)*.12+LUM_C*.10*tex+vec3(1.,.72,.46)*.022*tex,white=vec3(.55,.70,1.)*.20+LUM_C*.42+vec3(1.,.72,.46)*.030; c=mix(c,mix(c*.6+thin,thin*2.,tex),m*.85); c=mix(c,white,clamp(x*(.75+.25*m),0.,1.)*.92);
  ivec2 q=ivec2(floor(p.xy*360.)); return c+smoothstep(.965,1.,hash1(q))*(.5+.5*sin(uTime*1.1+hash1(q+9)*40.))*.45*(m*.4+x); }
#else
vec3 through(vec3 ro,vec3 rd){ return beyond(ro,rd); }
#endif
// ── the same developing as the pictures of the room get ──
float curve(float x){ return x*(2.51*x+.03)/(x*(2.43*x+.59)+.14); }
vec3 develop(vec3 c,vec2 at){
  c*=exp2(uEv); float l=max(dot(c,vec3(.2126,.7152,.0722)),1e-6); vec3 k=c*(curve(l)/l); float over=max(max(k.x,max(k.y,k.z))-1.,0.); if(over>0.) k=1.-(1.-min(k,1.))/(1.+2.5*over);
  c=.45*k+.55*vec3(curve(c.x),curve(c.y),curve(c.z)); c=pow(clamp(c,0.,1.),vec3(1./2.2)); float g=dot(c,vec3(.2126,.7152,.0722)); c=clamp(.46+(g+(c-g)*1.12-.46)*1.05,0.,1.); vec2 d=at-.5; return c*(1.-.16*pow(dot(d,d)*2.,1.3)); }
void main(){
  vec2 px=gl_FragCoord.xy*uScale+uCorner; vec3 f=normalize(uAt-uCam),r=normalize(cross(vec3(0,1,0),f)),u=cross(f,r),c=vec3(0);
  for(int i=0;i<2;i++){ vec2 q=px+uScale*(i==0?vec2(-.25,.12):vec2(.25,-.12)),uv=(q-.5*uRes)/uRes.x*2.+uShift; c+=.5*min(through(uCam,normalize(uv.x*r*uTan+uv.y*u*uTan+f)),vec3(4)); }
  o=vec4(develop(c,px/uRes),1); }
`;

const text = async u => { const r = await fetch(u); if (!r.ok) throw Error(`${u} ${r.status}`); return r.text(); };
const at = new URL('./outside/', import.meta.url);

export class Outside {
  // canvas: lies behind the picture, over the part of it that has glass in it. box: that part, in hundredths of the picture [x, y, w, h]
  constructor(canvas) {
    this.canvas = canvas; this.tide = this.wanted = 0; this.programs = {}; this.night = 0; this.cam = 'main'; this.box = [0, 0, 100, 100]; this.size = [1760, 990]; this.t0 = performance.now(); this.still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const gl = this.gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'low-power' }); if (!gl) return;
    this.begin();
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.program = this.sync = null; this.programs = {}; });      // the card was needed elsewhere, or has been restarted
    canvas.addEventListener('webglcontextrestored', () => { this.begin(); if (this.night) this.show(this.night).catch(() => {}); });
  }
  begin() { this.par = this.gl.getExtension('KHR_parallel_shader_compile'); this.gl.bindVertexArray(this.gl.createVertexArray()); }
  get works() { return !!this.gl && !this.gl.isContextLost(); }

  async show(night) {                                       // gets the weather of that night ready
    const gl = this.gl; if (this.night !== night) this.program = null; this.night = night; if (!gl) return false;
    this.programs[night] ??= (async () => {
      const [noise, outside] = await Promise.all([text(new URL('noise.glsl', at)), text(new URL('outside.glsl', at))]);
      const p = gl.createProgram(), add = (t, s) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); return h; };
      add(gl.VERTEX_SHADER, '#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}'); const f = add(gl.FRAGMENT_SHADER, HEAD + `#define SKY ${night}\n` + noise + outside + TAIL);
      gl.linkProgram(p); if (this.par) while (!gl.getProgramParameter(p, this.par.COMPLETION_STATUS_KHR)) await new Promise(r => setTimeout(r, 30));
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error('the window: ' + gl.getShaderInfoLog(f) + gl.getProgramInfoLog(p));
      const u = {}; for (const n of ['uRes', 'uCorner', 'uShift', 'uCam', 'uAt', 'uTan', 'uTide', 'uTime', 'uScale', 'uEv']) u[n] = gl.getUniformLocation(p, n); return { p, u }; })();
    const ready = await this.programs[night]; if (this.night === night) this.program = ready; return true;
  }

  look(cam, box, size) { this.cam = cam; this.box = box || [0, 0, 100, 100]; if (size) this.size = size; }

  frame(now = performance.now()) {
    const gl = this.gl, P = this.program; if (!P || gl.isContextLost()) return false;
    const dt = Math.min(.1, (now - (this.last || now)) / 1000); this.last = now; this.tide += (this.wanted - this.tide) * (this.still ? 1 : 1 - Math.exp(-dt * .9)); if (Math.abs(this.wanted - this.tide) < .002) this.tide = this.wanted;
    const cam = CAMERAS[this.cam], [W, H] = this.size, [x, y, w, h] = this.box.map((v, i) => v / 100 * (i % 2 ? H : W)), scale = w / this.canvas.width, U = P.u;
    gl.viewport(0, 0, this.canvas.width, this.canvas.height); gl.useProgram(P.p); gl.uniform2f(U.uRes, W, H); gl.uniform2f(U.uCorner, x, H - y - h); gl.uniform1f(U.uScale, scale); gl.uniform2f(U.uShift, ...(cam.shift || [0, 0]));
    gl.uniform3f(U.uCam, ...cam.pos); gl.uniform3f(U.uAt, ...cam.at); gl.uniform1f(U.uTan, cam.tan); gl.uniform1f(U.uTide, this.tide); gl.uniform1f(U.uTime, this.still ? 3 : (now - this.t0) / 1000 % 4000); gl.uniform1f(U.uEv, this.cam === 'main' ? .3 : .45); gl.drawArrays(gl.TRIANGLES, 0, 3);
    return true;
  }
}

const MOST = 460000;                                        // points; more than that nobody sees on a pane of glass
const LEAST = .3, SLOW = 42, QUICK = 24;                    // the coarsest, and what is a long and a short time for one drawing, in milliseconds

// How sharp it is drawn. When the usual drawing takes too long it is made coarser. If the next ones then take just as long, the card
// is busy with something else: being coarser is no help there, so it goes back to being sharp and is only drawn less often. And when
// there is time to spare it gets sharper again. It goes by the usual drawing and not by the average, because next to the keeper's
// model most of them are as quick as ever and a few take ten times as long.
export class Pace {
  constructor() { this.share = 1; this.took = 12; this.times = []; this.fresh = true; this.step = 0; this.before = { share: 1, usual: 12 }; this.wait = { '-1': 20000, 1: 4000 }; this.until = { '-1': -1e9, 1: -1e9 }; }
  get usual() { return [...this.times].sort((a, b) => a - b)[this.times.length >> 1]; }
  sharpen(share) { this.share = share; this.times = []; this.fresh = true; }
  change(step) { this.before = { share: this.share, usual: this.usual }; this.step = step; this.sharpen(step > 0 ? Math.min(1, this.share / .7) : Math.max(LEAST, this.share * .7)); }
  drawn(ms, now) {
    if (this.fresh) { this.fresh = false; return; }         // it has new canvases to make
    if (this.times.push(ms) > 9) this.times.shift(); this.took += (Math.min(1000, ms) - this.took) * Math.max(.15, 1 / this.times.length); if (this.times.length < 9) return;
    const { step, usual } = this; this.step = 0;
    if (step < 0 ? usual > this.before.usual * .8 : step > 0 && usual > SLOW) {          // that was no good: back, and not again so soon
      this.sharpen(this.before.share); this.until[step] = now + this.wait[step]; this.wait[step] = Math.min(300000, this.wait[step] * 2); return;
    }
    if (step > 0) this.wait[1] = 4000; if (usual < QUICK) this.wait[-1] = 20000;
    if (usual > SLOW && this.share > LEAST && now > this.until[-1]) this.change(-1); else if (usual < QUICK && this.share < 1 && now > this.until[1]) this.change(1);
  }
}

// The panes of the pictures: the big one of the room, and those that get into a close-up. Only one of them is looked through at a
// time, so one drawing serves them all, and the others keep what was last seen in them.
export class Panes {
  constructor() {
    this.out = new Outside(document.createElement('canvas')); this.pace = new Pace(); this.begun = -1e9; this.pane = null; this.asked = false; this.quick = 24;
    this.sizes = new ResizeObserver(() => { this.asked = true; }); document.addEventListener('visibilitychange', () => { this.away = true; });      // a page that nobody looks at is hardly called: that is no sign of a slow card
    const tick = now => { requestAnimationFrame(tick); this.tick(now); }; if (this.out.works) requestAnimationFrame(tick);
  }
  get still() { return this.out.still; }
  set still(on) { if (on !== this.out.still) { this.out.still = on; this.asked = true; } }
  set tide(step) { if (step !== this.out.wanted) { this.out.wanted = step; this.asked = true; } }
  jump(step) { this.out.tide = this.out.wanted = step; this.asked = true; }                      // an evening that starts, or is gone on with: the sea is there already

  async show(night) {
    const { out } = this; if (night === out.night) return;
    try { await out.show(night); this.asked = true; if (!this.pane && out.program) { out.canvas.width = out.canvas.height = 8; out.frame(); } } catch (e) { console.warn(e.message); }      // drawn once, tiny: the card does the last of its work only then
  }

  // pane: the empty element behind the picture, where its glass is; null when nothing outside can be seen
  look(pane, cam, box, size) {
    if (pane === this.pane) return; if (this.pane) this.sizes.unobserve(this.pane); this.pane = pane; if (!pane || !this.out.works) return;
    this.out.look(cam, box, size); this.sizes.observe(pane); this.asked = true; this.draw(performance.now());
  }

  draw(now) {
    const { out, pane } = this; if (!pane || !out.program || !pane.offsetWidth) return false;
    const w = pane.offsetWidth * devicePixelRatio, h = pane.offsetHeight * devicePixelRatio, k = Math.min(1, Math.sqrt(MOST / (w * h))) * (this.still ? 1 : this.pace.share), W = Math.max(2, Math.round(w * k)), H = Math.max(2, Math.round(h * k));
    if (out.canvas.width !== W || out.canvas.height !== H) { out.canvas.width = W; out.canvas.height = H; }
    let glass = pane.firstElementChild; if (!glass) { glass = document.createElement('canvas'); pane.append(glass); }
    if (glass.width !== W || glass.height !== H) { glass.width = W; glass.height = H; }
    if (!out.frame(now)) return false;
    (glass.pen ??= glass.getContext('2d', { alpha: false })).drawImage(out.canvas, 0, 0); this.begun = now; this.asked = false; this.away = document.hidden;
    const gl = out.gl; if (this.sync) gl.deleteSync(this.sync); this.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); return true;
  }

  tick(now) {
    const gl = this.out.gl; if (gl.isContextLost()) { this.sync = null; return; }
    if (this.sync) {                                        // the last one is still being drawn
      if (gl.clientWaitSync(this.sync, 0, 0) === gl.TIMEOUT_EXPIRED) return; gl.deleteSync(this.sync); this.sync = null;
      if (!this.still && !this.away) this.pace.drawn(now - this.begun, now);
    }
    const moving = !this.still || this.out.tide !== this.out.wanted, rate = Math.min(this.quick, 400 / this.pace.took);
    if (this.asked || moving && now - this.begun > 1000 / rate - 5) this.draw(now);
  }
}
