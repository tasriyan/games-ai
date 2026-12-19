/* Sound effects: a tiny synthesiser, so there are no audio files to ship. */

export const Snd = {
  ctx: null, on: false, out: null,

  set(on) {
    this.on = on;
    if (on) this.wake();
  },

  /* Browsers only allow sound after a click or a key press, so this is called from those. */
  wake() {
    if (!this.on) return;
    if (!this.ctx) {
      try {
        this.ctx = new (window.AudioContext || window.webkitAudioContext)();
        this.out = this.ctx.createGain();
        this.out.connect(this.ctx.destination);
      } catch (e) { this.on = false; return; }
    }
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
  },

  tone(freq, at, dur, type = 'triangle', vol = .06, slideTo) {
    if (!this.on || !this.ctx) return;
    const t = this.ctx.currentTime + at, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
    o.connect(g).connect(this.out); o.start(t); o.stop(t + dur + .02);
  },

  /* A run of notes, one per room, as the lights come on. */
  lights(n) { const scale = [392, 440, 523, 587, 659, 784, 880, 1047, 1175, 1319]; for (let k = 0; k < Math.min(n, 10); k++) this.tone(scale[k], k * .035, .16); },
  curtain() { this.tone(240, 0, .09, 'square', .03); },
  boo() { this.tone(520, 0, .7, 'sine', .08, 150); this.tone(90, 0, .5, 'sawtooth', .05, 40); },
  win() { [523, 659, 784, 1047, 1319].forEach((f, k) => this.tone(f, k * .11, .3)); },
  record() { [523, 659, 784, 1047, 784, 1047, 1319].forEach((f, k) => this.tone(f, k * .1, .26)); [1047, 1319, 1568].forEach(f => this.tone(f, .78, .9, 'triangle', .05)); },
  pop() { this.tone(170, 0, .28, 'sine', .07, 55); for (let k = 0; k < 4; k++) this.tone(1800 + Math.random() * 2200, .05 + k * .045, .05, 'square', .012); },
  says() { this.tone(660, 0, .07, 'sine', .025); this.tone(880, .06, .09, 'sine', .025); },
};
