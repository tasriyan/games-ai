/* The Pigeon Yard: sound. A small synthesiser, so there are no audio files: wings are filtered noise,
   tin is two short partials, dice are clicks. Nothing plays until the player has turned sound on and
   clicked something, which is also what browsers require. */

export const Snd = {
  on: false, ctx: null, out: null, hiss: null,

  /** Call from a click: makes sure the sound can start. */
  wake() {
    if (!this.on) return;
    if (!this.ctx) {
      try {
        this.ctx = new (window.AudioContext || window.webkitAudioContext)();
        this.out = this.ctx.createGain(); this.out.gain.value = 0.9; this.out.connect(this.ctx.destination);
        const n = this.ctx.sampleRate, buf = this.ctx.createBuffer(1, n, n), data = buf.getChannelData(0);
        for (let i = 0; i < n; i++) data[i] = Math.random() * 2 - 1;
        this.hiss = buf;
      } catch (e) { this.on = false; return; }
    }
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
  },
  ready() { return this.on && this.ctx && this.ctx.state === 'running'; },

  tone(freq, at, dur, type, vol, slideTo) {
    if (!this.ready()) return;
    const t = this.ctx.currentTime + at, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type || 'sine'; o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol || 0.06, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(this.out); o.start(t); o.stop(t + dur + 0.02);
  },
  /** A burst of noise through a band-pass filter. */
  puff(at, dur, freq, q, vol) {
    if (!this.ready()) return;
    const t = this.ctx.currentTime + at, src = this.ctx.createBufferSource(), f = this.ctx.createBiquadFilter(), g = this.ctx.createGain();
    src.buffer = this.hiss; src.loop = true;
    f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = q;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + Math.min(0.012, dur / 3)); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(this.out);
    src.start(t, Math.random() * 0.8); src.stop(t + dur + 0.02);
  },

  /** A bird takes off: a few wingbeats, quicker and lighter for a short hop. */
  wings(seconds) {
    const beats = Math.max(3, Math.min(7, Math.round((seconds || 0.5) * 9)));
    for (let k = 0; k < beats; k++) this.puff(k * 0.085, 0.07, 900 + (k % 2) * 380, 1.1, 0.085 - k * 0.008);
  },
  /** Claws on a tin roof. Your roofs ring a little higher than the neighbour's. */
  tin(pl) {
    const f = pl === 0 ? 640 : 500;
    this.puff(0, 0.035, 3100, 2.2, 0.11);
    this.tone(f, 0, 0.2, 'triangle', 0.05); this.tone(f * 1.51, 0, 0.13, 'triangle', 0.028); this.tone(f * 2.76, 0, 0.07, 'sine', 0.014);
  },
  /** Into a pigeonhole: wood, not tin. */
  box() { this.tone(210, 0, 0.14, 'sine', 0.09, 150); this.puff(0, 0.03, 900, 1.4, 0.05); },
  /** Dice rattling across the paving, then lying still. */
  dice() {
    for (let k = 0; k < 7; k++) this.puff(k * 0.08 + Math.random() * 0.03, 0.028, 1700 + Math.random() * 1500, 3, 0.09);
    this.puff(0.62, 0.05, 1200, 2, 0.12); this.tone(180, 0.62, 0.08, 'sine', 0.05, 120);
  },
  /** The hatch of a loft shuts. */
  hatch() { this.tone(150, 0, 0.1, 'square', 0.03, 90); this.puff(0, 0.04, 500, 1, 0.06); },
  /** A handkerchief is pegged out. */
  peg() { this.puff(0, 0.02, 2400, 4, 0.08); this.tone(880, 0.01, 0.05, 'sine', 0.02); },
  /** The neighbour speaks. */
  says() { this.tone(520, 0, 0.07, 'sine', 0.022); this.tone(700, 0.07, 0.1, 'sine', 0.022); },
  /** A move the rules refuse. */
  no() { this.tone(170, 0, 0.11, 'triangle', 0.045, 140); },
  end(kind) {
    const notes = { oyn: [392, 494, 587, 784], mars: [392, 494, 587, 784, 988, 1175], loss: [587, 494, 392, 294], lossMars: [587, 466, 370, 294, 220] }[kind] || [];
    notes.forEach((f, k) => { this.tone(f, k * 0.16, 0.9, 'triangle', 0.045); this.tone(f * 2, k * 0.16, 0.3, 'sine', 0.012); });
    if (kind === 'oyn' || kind === 'mars') for (let k = 0; k < 14; k++) this.puff(0.2 + k * 0.09, 0.07, 900 + (k % 2) * 380, 1.1, 0.04);
  },
};
