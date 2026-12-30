// What there is to hear: the sea, the stove, the clock and the weather of the night. Made here out of noise and a few tones, no
// recordings, and silent until somebody asks for it. The sea comes nearer with the tide.
export function sound(ctx, out) {
  const t0 = ctx.currentTime, R = ctx.sampleRate, rnd = Math.random, buffer = d => { const b = ctx.createBuffer(1, d.length, R); b.copyToChannel(d, 0); return b; };
  const white = buffer(Float32Array.from({ length: R * 3 }, () => rnd() * 2 - 1));
  const long = R * 9, fade = R, walk = new Float32Array(long + fade); for (let i = 1; i < walk.length; i++) walk[i] = (walk[i - 1] + .07 * (rnd() * 2 - 1)) / 1.02;
  const brown = buffer(walk.slice(0, long).map((v, i) => i < fade ? v * Math.sqrt(i / fade) + walk[long + i] * Math.sqrt(1 - i / fade) : v));      // its end runs into its beginning
  const gain = (v, to) => { const g = ctx.createGain(); g.gain.value = v; g.connect(to); return g; };
  const filter = (type, f, q, to) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; b.connect(to); return b; };
  const loop = (b, to) => { const n = ctx.createBufferSource(); n.buffer = b; n.loop = true; n.connect(to); n.start(t0, rnd() * b.duration); };
  const slow = (hz, depth, param, late = 0) => { const o = ctx.createOscillator(); o.frequency.value = hz; const g = ctx.createGain(); g.gain.value = depth; o.connect(g); g.connect(param); o.start(t0 + late); };
  const shape = (g, at, v, up, down) => { g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(v, at + up); g.gain.exponentialRampToValueAtTime(.0001, at + up + down); };
  const burst = (at, to, f, q, v, up, down) => { const g = gain(0, to), n = ctx.createBufferSource(); n.buffer = white; n.loop = true; n.connect(filter('bandpass', f, q, g)); shape(g, at, v, up, down); n.start(at, rnd() * 2); n.stop(at + up + down + .02); };
  const tone = (at, to, f, f2, glide, v, up, down) => { const g = gain(0, to), o = ctx.createOscillator(); o.frequency.setValueAtTime(f, at); o.frequency.exponentialRampToValueAtTime(f2, at + glide); o.connect(g); shape(g, at, v, up, down); o.start(at); o.stop(at + up + down + .02); };
  // what goes on all the time: the sea with its foam, the stove, the clock, the water under the floor
  const sea = gain(0, out), swell = gain(.55, sea), deep = filter('lowpass', 280, .4, swell); loop(brown, deep); slow(.105, .28, swell.gain); slow(.067, .17, swell.gain);
  const foam = gain(0, out), wash = gain(.36, foam); loop(white, filter('bandpass', 900, .5, wash)); slow(.105, .22, wash.gain, 1.1); slow(.067, .13, wash.gain, 1.1);
  const fire = gain(0, out), clock = gain(0, out), drips = gain(0, out), legs = gain(0, out); loop(brown, filter('bandpass', 110, .7, gain(.5, fire)));
  // the weather: rain on the roof and the glass, wind at a broken pane, and on a still night the cat
  const rain = gain(0, out), patter = gain(.8, rain); loop(white, filter('highpass', 2600, .3, patter)); loop(brown, filter('bandpass', 420, .6, gain(.9, rain))); slow(.13, .16, patter.gain); slow(.31, .08, patter.gain);
  const wind = gain(0, out), pane = filter('bandpass', 520, 6, gain(.9, wind)), roof = filter('bandpass', 210, 1.4, gain(.7, wind)); loop(white, pane); loop(white, roof); slow(.083, 150, pane.frequency); slow(.19, 60, pane.frequency); slow(.057, 70, roof.frequency); const gust = wind.gain; let force = 0;
  const purr = gain(0, out), chest = gain(.5, purr); loop(brown, filter('bandpass', 95, 1.2, chest)); slow(24, .45, chest.gain); slow(.42, .22, chest.gain);
  const next = { tick: t0 + .5, pop: t0 + .3, drip: t0 + 1.4, slap: t0 + 1, gust: t0 + 2 }; let n = 0;
  const run = until => {
    for (; next.tick < until; next.tick += 1) burst(next.tick, clock, ++n % 2 ? 2300 : 1750, 9, 1, .001, .035);
    for (; next.pop < until; next.pop += rnd() < .3 ? .03 + rnd() * .08 : -Math.log(1 - rnd()) * .5) burst(next.pop, fire, 1400 + rnd() * 2600, 1.2, .15 + rnd() ** 3, .001, .006 + rnd() * .02);
    for (; next.drip < until; next.drip += 1.7 + rnd() * 1.4) tone(next.drip, drips, 880 + rnd() * 160, 1500 + rnd() * 250, .05, 1, .002, .13);
    for (; next.slap < until; next.slap += 1.6 + rnd() * 2.4) burst(next.slap, legs, 240 + rnd() * 260, .9, .5 + rnd() * .5, .05, .28 + rnd() * .25);
    for (; next.gust < until; next.gust += 3 + rnd() * 5) if (force) gust.setTargetAtTime(force * (.35 + rnd()), next.gust, .9 + rnd());
  };
  // how loud each of them is: in the room or not, which night it is, how far the tide is in (0 to 1), what you are looking at from close by
  const set = ({ room, night = 1, tide, near }, s = .8) => { const at = ctx.currentTime, to = (g, v) => g.gain.setTargetAtTime(v, at, s), dry = room && tide < 1;
    to(sea, (room ? .22 : .5) + .75 * tide); to(foam, (room ? .05 : .14) + .28 * tide * tide); deep.frequency.setTargetAtTime(330 + 420 * tide, at, s); to(legs, Math.max(0, tide - .4) * 1.1);
    to(fire, dry ? near === 'stove' ? .3 : .13 : 0); to(clock, room ? near === 'clock' ? .5 : .11 : 0); to(drips, dry && night === 1 ? /coats|basin|chair/.test(near) ? .08 : .022 : 0);
    to(rain, night === 1 ? room ? near === 'window' ? .05 : .026 : .06 : 0); force = night === 2 ? room ? /window|seat|sill|jug/.test(near) ? .5 : .24 : .5 : 0; to(wind, force * .6); to(purr, room && night === 3 ? near === 'cat' ? .9 : .05 : room && near === 'cat' ? .7 : 0); };
  // what happens once
  const once = { speak: at => { burst(at, out, 330, 5, 1.1, .05, .45); burst(at, out, 640, 6, .5, .04, .3); }, wave: (at, tide) => burst(at, out, 520, .4, .05 + .12 * tide, .9, 1.9),
    drop: at => { burst(at, out, 640, 3, .7, .001, .05); burst(at + .12, out, 540, 3, .45, .001, .05); },
    open: at => { tone(at, out, 82, 38, .3, .4, .004, .5); burst(at, out, 300, 1, .3, .002, .14); [220, 329.6, 440, 554.4, 659.3].forEach((f, i) => tone(at + .5 + i * .22, out, f, f, .1, .045, 1.6, 6)); } };
  return { run, set, once };
}

// Turns it on and off, and tells it after every change what has just happened.
export class Ears {
  constructor() { this.on = false; this.was = null; }
  turn(on) {
    if (on === this.on || !on && !this.ctx) return; this.on = on;
    if (!this.ctx) { const ctx = this.ctx = new AudioContext(), all = this.all = ctx.createGain(), even = ctx.createDynamicsCompressor(); all.gain.value = 0; all.connect(even); even.connect(ctx.destination); Object.assign(this, sound(ctx, all));
      setInterval(() => { if (this.on && ctx.state === 'running') this.run(ctx.currentTime + 1.6); }, 400);
      addEventListener('visibilitychange', () => { if (this.on) document.hidden ? ctx.suspend() : ctx.resume(); }); }
    const { ctx, all } = this; if (on) ctx.resume(); all.gain.setTargetAtTime(on ? .9 : 0, ctx.currentTime, on ? .4 : .08); if (!on) setTimeout(() => this.on || ctx.suspend(), 500);
  }
  hear(now) {                                              // now: { at, night, tide (0 to 1), near, say }
    const was = this.was || now; this.was = now; if (!this.on) return; const t = this.ctx.currentTime + .03, room = now.at === 'room';
    this.set({ room, night: now.night, tide: room ? now.tide : now.at === 'lost' ? 1 : now.at === 'home' ? .5 : 0, near: now.near });
    if (now.at !== was.at) { if (now.at === 'open') this.once.open(t); if (now.at === 'lost') this.once.drop(t); }
    if (room && now.say && now.say !== was.say) this.once.speak(t); if (room && now.tide > was.tide) this.once.wave(t, now.tide);
  }
}
