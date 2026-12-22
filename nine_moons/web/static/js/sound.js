/* Nine Moons: sound. A tiny synthesiser, as in the hotel, so there are no audio files.
   Nothing plays until the player has clicked something, which is also what browsers require. */

const SUN = 1;

export const Snd = {
  on: false, ctx: null, out: null,
  /** Call from a click: makes sure the sound can start. */
  wake() {
    if (!this.on) return;
    if (!this.ctx) {
      try {
        this.ctx = new (window.AudioContext || window.webkitAudioContext)();
        this.out = this.ctx.createGain(); this.out.connect(this.ctx.destination);
      } catch (e) { this.on = false; return; }
    }
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
  },
  tone(freq, at, dur, type, vol, slideTo) {
    if (!this.on || !this.ctx || this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + at, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type || 'sine'; o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol || .06, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
    o.connect(g).connect(this.out); o.start(t); o.stop(t + dur + .02);
  },
  step(side, placed) { const f = side === SUN ? 784 : 523; this.tone(f, 0, placed ? .55 : .3, 'sine', .07); this.tone(f * 2, 0, .22, 'sine', .02); },
  line(side) { (side === SUN ? [523, 659, 784] : [784, 659, 523]).forEach((f, k) => this.tone(f, k * .12, .55, 'sine', .06)); },
  eclipse() { this.tone(330, 0, 1.1, 'sine', .08, 110); },
  says() { this.tone(660, 0, .07, 'sine', .02); this.tone(880, .06, .09, 'sine', .02); },
  end(kind) {
    const notes = { day: [392, 494, 587, 784, 988, 1175], eclipse: [392, 494, 587, 784, 988, 1175, 1568], night: [587, 494, 392, 294, 196], dusk: [440, 523, 440, 349] }[kind] || [];
    notes.forEach((f, k) => this.tone(f, k * .17, 1, 'sine', .05));
  }
};
