/* The board itself: where the ghosts are, what is open, what is curtained. No drawing in here. */

export const SIZES = {
  '9x9x10': [9, 9, 10],
  '16x16x40': [16, 16, 40],
  '30x16x99': [30, 16, 99],
};

export class Field {
  constructor(w, h, mines) {
    this.w = w; this.h = h; this.mines = mines; this.n = w * h;
    this.mine = new Uint8Array(this.n); this.num = new Uint8Array(this.n);
    this.open = new Uint8Array(this.n); this.flag = new Uint8Array(this.n);
    this.placed = false; this.state = 'play'; this.openCount = 0; this.flagCount = 0;
  }

  /* Neighbours of cell i. */
  nb(i) {
    const x = i % this.w, y = (i - x) / this.w, out = [];
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dy) continue;
      const X = x + dx, Y = y + dy;
      if (X >= 0 && X < this.w && Y >= 0 && Y < this.h) out.push(Y * this.w + X);
    }
    return out;
  }

  /* Hide the ghosts after the first click. The clicked room is always safe.
     With `area` its neighbours are safe too, so the first click always opens an area. */
  place(safe, rand, area) {
    const keep = new Set(area ? [safe, ...this.nb(safe)] : [safe]);
    const pool = [];
    for (let i = 0; i < this.n; i++) if (!keep.has(i)) pool.push(i);
    for (let k = 0; k < this.mines; k++) {
      const j = k + Math.floor(rand() * (pool.length - k));
      [pool[k], pool[j]] = [pool[j], pool[k]];
      this.mine[pool[k]] = 1;
    }
    for (let i = 0; i < this.n; i++) { let c = 0; for (const j of this.nb(i)) c += this.mine[j]; this.num[i] = c; }
    this.placed = true;
  }

  get safeLeft() { return this.n - this.mines - this.openCount; }
  covered(i) { return this.nb(i).filter(j => !this.open[j]); }

  /* Open a room. Returns the rooms that opened, each with its distance from the click (for the wave of lights),
     or the ghost that was hit. */
  reveal(i) {
    if (this.open[i] || this.flag[i]) return { opened: [] };
    if (this.mine[i]) { this.state = 'lost'; return { boom: i, opened: [] }; }
    const opened = [], q = [[i, 0]];
    this.open[i] = 1;
    while (q.length) {
      const [c, d] = q.shift();
      opened.push([c, d]);
      if (this.num[c] === 0) for (const j of this.nb(c)) if (!this.open[j] && !this.flag[j] && !this.mine[j]) { this.open[j] = 1; q.push([j, d + 1]); }
    }
    this.openCount += opened.length;
    if (this.safeLeft === 0) this.state = 'won';
    return { opened };
  }

  /* Click an open number whose curtains add up: open every other neighbour. Null when the curtains do not add up. */
  chord(i) {
    if (!this.open[i] || !this.num[i]) return null;
    const nb = this.nb(i);
    if (nb.filter(j => this.flag[j]).length !== this.num[i]) return null;
    let opened = [];
    for (const j of nb) {
      if (this.open[j] || this.flag[j]) continue;
      const r = this.reveal(j);
      if ('boom' in r) return { opened, boom: r.boom };
      opened = opened.concat(r.opened);
    }
    return { opened };
  }

  toggleFlag(i) {
    if (this.open[i]) return;
    this.flag[i] ^= 1;
    this.flagCount += this.flag[i] ? 1 : -1;
  }

  /* Fairness: an open number whose covered neighbours all have to be ghosts proves cell i.
     Returns that number's cell, or -1 when nothing on the board proved it. */
  provenBy(i) {
    for (const j of this.nb(i)) if (this.open[j] && this.num[j] > 0 && this.covered(j).length === this.num[j]) return j;
    return -1;
  }

  /* Fairness: true when no open room touches cell i, so clicking it is a leap in the dark. */
  inTheDark(i) { return !this.nb(i).some(j => this.open[j]); }
}
