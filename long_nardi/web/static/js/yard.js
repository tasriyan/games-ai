// The pigeon yard, drawn on a canvas. One rule for everything: a flat shape and one hard shadow,
// and how high a thing is shows as the gap between it and its shadow. Knows nothing about the rules.


// Apricot Day: the yard in July. Every colour in the yard and on the page comes from here, by role:
//   paving          the courtyard and the page
//   tinA, tinB      the two roof colours; `band` is how far the patches of tin stray from them
//   lime, limeDim   your birds, paper, button faces
//   plum, plumSoft  the neighbour's birds, all ink and outlines
//   pale            the outline and beak of the neighbour's birds
//   shade           the one shadow, always at half strength
//   chalk           legal moves and selection, nothing else
//   red             your side: hatch, home gutter, beaks, pegs, the main button
//   ring            the neck ring each neighbour's birds wear
const C = {
  paving: '#FFD98F', tinA: '#737967', tinB: '#667A7B', lime: '#FFFDF5', limeDim: '#E6DDC6',
  plum: '#22101E', plumSoft: '#543650', pale: '#E3BFD3', shade: '#4A2743', chalk: '#70F5EA', red: '#B3224F',
  ring: { tamar: '#6FC3F2', rashid: '#FF8A5C', ashot: '#DDEB7A' }, band: 0.085,
};
const numFont = px => `800 ${px}px "Sofia Sans Extra Condensed", "Arial Narrow", sans-serif`;
const bigFont = px => `${px}px "Dela Gothic One", "Arial Black", sans-serif`;

function geometry(compact) {
  return compact
    ? { compact: true, W: 440, H: 600, x0: 10, roofW: 34, alley: 12, topY: 64, roofD: 180, yardH: 96, bird: 0.82, die: 30, name: 19 }
    : { compact: false, W: 1100, H: 640, x0: 61, roofW: 79, alley: 30, topY: 28, roofD: 228, yardH: 124, bird: 1, die: 46, name: 34 };
}

const across = i => ((i + 11) % 24) + 1;

// Which roof a point on a side's road is. Row 0 is the far row, row 1 the near one.
function roofOf(pl, i) {
  const ph = pl === 0 ? i : across(i);
  return ph <= 12 ? { row: 0, col: 12 - ph } : { row: 1, col: ph - 13 };
}
// Your road number for a roof.
const pointAt = (row, col) => (row === 0 ? 12 - col : 13 + col);

function rect(G, row, col) {
  const x = G.x0 + col * G.roofW + (col >= 6 ? G.alley : 0);
  const y = row === 0 ? G.topY : G.topY + G.roofD + G.yardH;
  return { x, y, w: G.roofW, d: G.roofD, cx: x + G.roofW / 2, outer: row === 0 ? y : y + G.roofD, dir: row === 0 ? 1 : -1 };
}

// Where bird k of n stands on a roof. Files of five from the outer edge; one overlapping file when small.
function slot(G, row, col, k, n) {
  const r = rect(G, row, col), a = row === 0 ? 0 : Math.PI;
  if (G.compact) {
    const shown = Math.min(n, 6), gap = Math.min(27, (G.roofD - 72) / Math.max(shown - 1, 1));
    return { x: r.cx, y: r.outer + r.dir * (48 + Math.min(k, 5) * gap), a };
  }
  const files = Math.ceil(n / 5), f = Math.floor(k / 5);
  return { x: r.cx + (f - (files - 1) / 2) * 25, y: r.outer + r.dir * (50 + (k % 5) * 40), a };
}

function hole(G, pl, k) {
  if (G.compact) return { x: (pl === 1 ? 20 : G.W - 300) + k * 20, y: pl === 1 ? 26 : G.H - 26, s: 15 };
  const end = G.topY + 2 * G.roofD + G.yardH;
  return { x: (pl === 1 ? 14 : G.W - 46) + (k % 3) * 16, y: (pl === 1 ? G.topY + 26 : end - 114) + Math.floor(k / 3) * 22, s: 13 };
}
function holesBox(G, pl) {
  const a = hole(G, pl, 0), b = hole(G, pl, 14), m = G.compact ? 11 : 10;
  return { x: a.x - m, y: a.y - m - 1, w: b.x - a.x + 2 * m, h: b.y - a.y + 2 * m + 2 };
}

const yardMid = G => G.topY + G.roofD + G.yardH / 2;

// ── Small helpers ─────────────────────────────────────────────────────────────────────────────────

function tone(hex, by) {                                    // lighten or darken a colour by a fraction
  const n = parseInt(hex.slice(1), 16);
  const ch = v => Math.max(0, Math.min(255, Math.round(v + 255 * by)));
  return `rgb(${ch(n >> 16)},${ch((n >> 8) & 255)},${ch(n & 255)})`;
}
function alpha(hex, a) {                                    // a palette colour at part strength
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}
function hash(a, b) { let h = (a * 374761393 + b * 668265263) >>> 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }

function poly(ctx, pts) {
  ctx.beginPath();
  ctx.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]);
  ctx.closePath();
}
function oval(ctx, x, y, rx, ry, rot) { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, rot || 0, 0, Math.PI * 2); }

// ── The bird ──────────────────────────────────────────────────────────────────────────────────────

const TAIL = [-3, -6, -7, -16, 0, -17.5, 7, -16, 3, -6];
const WING_L = [-5, 6, -15, 7, -25, 2, -26, -4, -17, -8, -6, -8];
const WING_R = WING_L.map((v, i) => (i % 2 ? v : -v));

function birdParts(ctx, open, paint) {
  poly(ctx, TAIL); paint('tail');
  if (open > 0.5) { poly(ctx, WING_L); paint('wing'); poly(ctx, WING_R); paint('wing'); }
  else { oval(ctx, -5.4, -1.5, 4.5, 9.8, 0.17); paint('wing'); oval(ctx, 5.4, -1.5, 4.5, 9.8, -0.17); paint('wing'); }
  oval(ctx, 0, 0, 7, 11); paint('body');
}

const sprites = {};
function silhouette(open, sleep) {                          // the whole bird as one solid shape, for its shadow
  const k = C.shade + (open > 0.5 ? 'o' : 'f') + (sleep ? 's' : '');
  if (sprites[k]) return sprites[k];
  const cv = document.createElement('canvas');
  cv.width = cv.height = 240;
  const c = cv.getContext('2d');
  c.translate(120, 120); c.scale(4, 4); c.fillStyle = C.shade;
  birdParts(c, open, () => c.fill());
  if (!sleep) { oval(c, 0, 11, 4.8, 4.8); c.fill(); poly(c, [-1.8, 15, 1.8, 15, 0, 18.5]); c.fill(); }
  return (sprites[k] = cv);
}

function shadowOf(ctx, x, y, a, s, open, sleep, alpha) {
  ctx.save();
  ctx.translate(x, y); ctx.rotate(a); ctx.scale(s, s);
  ctx.globalAlpha = alpha == null ? 0.5 : alpha;
  ctx.drawImage(silhouette(open, sleep), -30, -30, 60, 60);
  ctx.restore();
}

function bird(ctx, x, y, a, pl, o) {
  o = o || {};
  const s = o.s || 1, mine = pl === 0;
  ctx.save();
  ctx.translate(x, y); ctx.rotate(a); ctx.scale(s, s);
  ctx.lineWidth = mine ? 1 : 1.3; ctx.lineJoin = 'round';
  ctx.strokeStyle = mine ? C.plum : C.pale;
  const fills = mine ? { tail: C.limeDim, wing: C.limeDim, body: C.lime } : { tail: C.plumSoft, wing: C.plumSoft, body: C.plum };
  birdParts(ctx, o.open || 0, part => { ctx.fillStyle = fills[part]; ctx.fill(); ctx.stroke(); });
  if (o.sleep) { oval(ctx, 0, 7.5, 4.6, 3.4); ctx.fillStyle = fills.wing; ctx.fill(); ctx.stroke(); }
  else {
    if (!mine) { oval(ctx, 0, 7.6, 5.6, 2.3); ctx.fillStyle = o.tint || C.pale; ctx.fill(); }
    oval(ctx, 0, 11, 4.8, 4.8); ctx.fillStyle = fills.body; ctx.fill(); ctx.stroke();
    poly(ctx, [-1.8, 15, 1.8, 15, 0, 18.5]); ctx.fillStyle = mine ? C.red : C.pale; ctx.fill();
  }
  if (mine && o.band) { poly(ctx, [-5.1, -11.4, 5.1, -11.4, 6, -14, -6, -14]); ctx.fillStyle = o.band; ctx.fill(); ctx.stroke(); }
  ctx.restore();
}

// ── The yard ──────────────────────────────────────────────────────────────────────────────────────

function roofs(ctx, G, sun) {
  ctx.fillStyle = C.paving; ctx.fillRect(0, 0, G.W, G.H);
  ctx.strokeStyle = alpha(C.lime, 0.3); ctx.lineWidth = 1;              // paving joints
  const step = G.compact ? 40 : 62;
  ctx.beginPath();
  for (let x = step / 2; x < G.W; x += step) { ctx.moveTo(x, 0); ctx.lineTo(x, G.H); }
  for (let y = step / 2; y < G.H; y += step) { ctx.moveTo(0, y); ctx.lineTo(G.W, y); }
  ctx.stroke();

  const h = G.compact ? 7 : 12;                                         // one path, so shadows never double up
  ctx.beginPath();
  for (let row = 0; row < 2; row++) for (let col = 0; col < 12; col++) {
    const r = rect(G, row, col);
    ctx.rect(r.x + sun.x * h, r.y + sun.y * h, r.w, r.d);
  }
  ctx.fillStyle = C.shade; ctx.globalAlpha = 0.5; ctx.fill(); ctx.globalAlpha = 1;

  for (let row = 0; row < 2; row++) for (let col = 0; col < 12; col++) {
    const r = rect(G, row, col), base = (col + row) % 2 ? C.tinB : C.tinA;
    let y = r.y, n = 0;
    while (y < r.y + r.d - 0.5) {                                       // a few uneven patches of tin, kept quieter than the birds
      let band = r.d * (0.24 + 0.3 * hash(row * 12 + col, n));
      if (r.y + r.d - y - band < r.d * 0.14) band = r.y + r.d - y;      // no sliver at the end
      ctx.fillStyle = tone(base, (hash(col * 7 + row, n + 40) - 0.5) * C.band);
      ctx.fillRect(r.x, y, r.w, band + 0.6);
      y += band; n++;
    }
    ctx.strokeStyle = alpha(C.plum, 0.11); ctx.lineWidth = 1;
    ctx.beginPath();
    for (const f of [1 / 3, 2 / 3]) { ctx.moveTo(r.x + r.w * f, r.y); ctx.lineTo(r.x + r.w * f, r.y + r.d); }
    ctx.stroke();
    ctx.strokeStyle = alpha(C.plum, 0.55); ctx.strokeRect(r.x + 0.5, r.y + 0.5, r.w - 1, r.d - 1);
    const p = pointAt(row, col), g = G.compact ? 4 : 6;                 // gutter on the yard side; home gutters are coloured
    ctx.fillStyle = p >= 19 ? C.red : (p >= 7 && p <= 12 ? C.plum : alpha(C.plum, 0.32));
    ctx.fillRect(r.x + 1, row === 0 ? r.y + r.d - g : r.y, r.w - 2, g);
    if (p >= 19 || (p >= 7 && p <= 12)) {                              // a keyline, so a home gutter reads on any tin
      ctx.fillStyle = p >= 19 ? C.lime : C.pale;
      ctx.fillRect(r.x + 1, row === 0 ? r.y + r.d - g - 1.5 : r.y + g, r.w - 2, 1.5);
    }
    ctx.fillStyle = alpha(C.plum, 0.78);
    ctx.font = numFont(G.compact ? 11 : 13); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(String(p), r.cx, row === 0 ? r.y - (G.compact ? 8 : 11) : r.y + r.d + (G.compact ? 9 : 12));
  }
}

function chimney(ctx, G, row, col, label, lit, sun) {
  const r = rect(G, row, col), s = G.compact ? 13 : 16, x = r.cx - s / 2, y = r.outer + r.dir * (G.compact ? 13 : 15) - s / 2;
  ctx.fillStyle = C.shade; ctx.globalAlpha = 0.5; ctx.fillRect(x + sun.x * 4, y + sun.y * 4, s, s); ctx.globalAlpha = 1;
  ctx.fillStyle = lit ? C.chalk : C.lime; ctx.fillRect(x, y, s, s);
  ctx.strokeStyle = C.plum; ctx.lineWidth = 1.5; ctx.strokeRect(x, y, s, s);
  if (label) {
    ctx.fillStyle = C.plum; ctx.font = numFont(G.compact ? 13 : 16); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(label, r.cx, y + s / 2 + 1);
  }
}

// The loft hatch on a head roof: open while a bird may still leave this turn.
function hatch(ctx, G, row, col, open, side) {
  const r = rect(G, row, col), w = G.compact ? 8 : 18, h = G.compact ? 9 : 11;
  const x = r.cx + side * (G.compact ? 12 : 21) - w / 2, y = r.outer + r.dir * (G.compact ? 13 : 15) - h / 2;
  ctx.fillStyle = open ? C.plum : C.red; ctx.fillRect(x, y, w, h);
  ctx.strokeStyle = C.plum; ctx.lineWidth = 1.2; ctx.strokeRect(x, y, w, h);
  if (!open) { ctx.beginPath(); ctx.moveTo(x, y + h / 2); ctx.lineTo(x + w, y + h / 2); ctx.stroke(); }
}

// A washing line across a run of roofs one side holds: pale cloths for your wall, dark for hers.
function washing(ctx, G, row, c0, c1, pl, sun, tint) {
  const a = rect(G, row, c0), b = rect(G, row, c1), y = a.outer + a.dir * (G.roofD - (G.compact ? 13 : 19));
  const ch = G.compact ? 8 : 13;
  ctx.strokeStyle = C.plum; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(a.x + 5, y); ctx.lineTo(b.x + b.w - 5, y); ctx.stroke();
  for (let c = c0; c <= c1; c++) {
    const r = rect(G, row, c), cw = r.w * (0.42 + 0.3 * hash(c + 3, row + 9)), x = r.cx - cw / 2 + (hash(c, row + 5) - 0.5) * r.w * 0.18;
    ctx.fillStyle = C.shade; ctx.globalAlpha = 0.5; ctx.fillRect(x + sun.x * 6, y + Math.max(3, sun.y * 6), cw, ch); ctx.globalAlpha = 1;
    ctx.fillStyle = pl === 0 ? C.lime : C.plumSoft; ctx.fillRect(x, y, cw, ch);
    ctx.strokeStyle = C.plum; ctx.lineWidth = 1; ctx.strokeRect(x, y, cw, ch);
    ctx.fillStyle = pl === 0 ? C.red : tint; ctx.fillRect(x + 3, y - 3, 3, 7); ctx.fillRect(x + cw - 6, y - 3, 3, 7);
  }
}

function holes(ctx, G, pl, n, sun, chalked) {
  const b = holesBox(G, pl);
  ctx.fillStyle = C.shade; ctx.globalAlpha = 0.5; ctx.fillRect(b.x + sun.x * 5, b.y + sun.y * 5, b.w, b.h); ctx.globalAlpha = 1;
  ctx.fillStyle = pl === 0 ? C.red : C.plumSoft; ctx.fillRect(b.x, b.y, b.w, b.h);
  ctx.strokeStyle = C.plum; ctx.lineWidth = 1.5; ctx.strokeRect(b.x, b.y, b.w, b.h);
  for (let k = 0; k < 15; k++) {
    const p = hole(G, pl, k);
    ctx.fillStyle = k >= n && k < n + (chalked || 0) ? C.chalk : C.plum;
    ctx.fillRect(p.x - p.s / 2, p.y - p.s / 2 - 1, p.s, p.s + 2);
    if (k < n) {
      oval(ctx, p.x, p.y, p.s * 0.34, p.s * 0.34); ctx.fillStyle = pl === 0 ? C.lime : C.pale; ctx.fill();
      oval(ctx, p.x, p.y + p.s * 0.3, 1.4, 1.4); ctx.fillStyle = pl === 0 ? C.red : C.plum; ctx.fill();
    }
  }
  ctx.fillStyle = C.plum; ctx.font = numFont(G.compact ? 20 : 30); ctx.textBaseline = 'middle';
  if (G.compact) { ctx.textAlign = pl === 1 ? 'left' : 'right'; ctx.fillText(String(n), pl === 1 ? b.x + b.w + 8 : b.x - 8, b.y + b.h / 2 + 1); }
  else { ctx.textAlign = 'center'; ctx.fillText(String(n), b.x + b.w / 2, pl === 1 ? b.y + b.h + 22 : b.y - 20); }
}

const PIPS = { 1: [4], 2: [0, 8], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8] };
function die(ctx, x, y, size, value, used, lift, spin, sun) {
  const gap = 4 + (lift || 0) * 16;
  ctx.save(); ctx.translate(x + sun.x * gap, y + sun.y * gap); ctx.rotate(spin || 0);
  ctx.fillStyle = C.shade; ctx.globalAlpha = 0.5; ctx.fillRect(-size / 2, -size / 2, size, size); ctx.restore();
  ctx.save(); ctx.translate(x, y - (lift || 0) * 6); ctx.rotate(spin || 0);
  ctx.fillStyle = used ? C.limeDim : C.lime; ctx.fillRect(-size / 2, -size / 2, size, size);
  ctx.strokeStyle = C.plum; ctx.lineWidth = 2; ctx.strokeRect(-size / 2, -size / 2, size, size);
  for (const k of PIPS[value]) {
    oval(ctx, ((k % 3) - 1) * size * 0.27, (Math.floor(k / 3) - 1) * size * 0.27, size * 0.095, size * 0.095);
    if (used) { ctx.strokeStyle = alpha(C.plum, 0.45); ctx.lineWidth = 1; ctx.stroke(); }
    else { ctx.fillStyle = C.plum; ctx.fill(); }
  }
  ctx.restore();
}

function tag(ctx, x, y, text, faint, G) {                     // a small chalk label
  const px = G.compact ? 12 : 15;
  ctx.font = numFont(px);
  const w = Math.max(px + 2, ctx.measureText(text).width + 8), h = px + 3;
  ctx.globalAlpha = faint ? 0.75 : 1;
  ctx.fillStyle = C.chalk; ctx.fillRect(x - w / 2, y - h / 2, w, h);
  ctx.strokeStyle = C.plum; ctx.lineWidth = 1; ctx.strokeRect(x - w / 2, y - h / 2, w, h);
  ctx.fillStyle = C.plum; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, x, y + 1);
  ctx.globalAlpha = 1;
}

function ring(ctx, x, y, r, dashed, faint) {
  ctx.save();
  ctx.strokeStyle = C.plum; ctx.lineWidth = 4; ctx.globalAlpha = faint ? 0.35 : 0.6;
  if (dashed) ctx.setLineDash([6, 5]);
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();
  ctx.strokeStyle = C.chalk; ctx.lineWidth = 2.5; ctx.globalAlpha = faint ? 0.7 : 1;
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();
  ctx.restore();
}

// The band of the k-th bird drawn on one of your roofs. When a tall stack is drawn short, the last bird drawn is the top one.
function bandAt(sc, i, k, shown, n) {
  const stack = sc.flock && sc.flock[i];
  return stack ? stack[k === shown - 1 ? n - 1 : k] || null : null;
}

// The whole picture. `v` is what is on the roofs now; everything else in `sc` is optional.
function draw(ctx, G, sc) {
  const v = sc.view, sun = sc.sun || { x: 0.5, y: 0.7 }, bs = G.bird;
  const lift = { x: sun.x * 3.2 * bs, y: Math.max(1.6, sun.y * 3.2) * bs };
  roofs(ctx, G, sun);

  for (const w of sc.walls || []) washing(ctx, G, w.row, w.c0, w.c1, w.pl, sun, sc.tint || C.pale);

  const movable = sc.movable || new Set();
  for (let row = 0; row < 2; row++) for (let col = 0; col < 12; col++) {
    const p = pointAt(row, col), mine = v.p[0][p], hers = v.p[1][across(p)], n = mine || hers;
    chimney(ctx, G, row, col, n >= (G.compact ? 2 : 3) ? String(n) : '', movable.has(p), sun);
  }
  if (sc.hatch) {
    const a = roofOf(0, 1), b = roofOf(1, 1);
    hatch(ctx, G, a.row, a.col, sc.hatch.mine > 0, -1);
    if (sc.hatch.two) hatch(ctx, G, a.row, a.col, sc.hatch.mine > 1, 1);   // the second hatch of a first-turn 3-3, 4-4 or 6-6
    hatch(ctx, G, b.row, b.col, sc.hatch.hers > 0, 1);
  }

  for (const t of sc.targets || []) {                         // where the chosen bird may land: its shadow is already there
    if (t.off) continue;
    const r = roofOf(t.pl || 0, t.i), n = v.p[t.pl || 0][t.i], s = slot(G, r.row, r.col, n, n + 1);
    shadowOf(ctx, s.x, s.y, s.a, bs, 0, false, t.faint ? 0.3 : 0.5);
    ring(ctx, s.x, s.y, 19 * bs, true, t.faint);
  }

  for (let pl = 0; pl < 2; pl++) for (let i = 1; i <= 24; i++) {
    const n = v.p[pl][i];
    if (!n) continue;
    const r = roofOf(pl, i), picked = sc.select && pl === 0 && sc.select.i === i;
    const shown = G.compact ? Math.min(n, 6) : n;
    for (let k = 0; k < shown; k++) {
      if (picked && k === shown - 1) continue;
      const s = slot(G, r.row, r.col, k, n);
      shadowOf(ctx, s.x + lift.x, s.y + lift.y, s.a, bs, 0, sc.asleep && pl === sc.asleep.pl);
    }
    for (let k = 0; k < shown; k++) {
      if (picked && k === shown - 1) continue;
      const s = slot(G, r.row, r.col, k, n);
      bird(ctx, s.x, s.y, s.a, pl, { s: bs, tint: sc.tint, band: pl === 0 ? bandAt(sc, i, k, shown, n) : null,
        sleep: sc.asleep && pl === sc.asleep.pl });
    }
  }

  if (sc.select) {                                            // the chosen bird: wings out, shadow far below
    const i = sc.select.i, n = v.p[0][i], r = roofOf(0, i), s = slot(G, r.row, r.col, Math.min(n, G.compact ? 6 : n) - 1, n);
    ring(ctx, s.x, s.y, 19 * bs, false);
    shadowOf(ctx, s.x + sun.x * 15, s.y + Math.max(8, sun.y * 15), s.a, bs * 1.1, 1);
    bird(ctx, s.x, s.y, s.a, 0, { s: bs * 1.15, open: 1, band: bandAt(sc, i, n - 1, n, n) });
  }

  for (const t of sc.targets || []) {
    if (t.off) { const b = holesBox(G, 0); ctx.save(); ctx.setLineDash([6, 5]); ctx.strokeStyle = C.chalk; ctx.lineWidth = 3;
      ctx.strokeRect(b.x - 5, b.y - 5, b.w + 10, b.h + 10); ctx.restore();
      if (t.label) tag(ctx, b.x + b.w / 2, G.compact ? b.y - 14 : b.y + b.h + 16, t.label, t.faint, G); continue; }
    const r = roofOf(t.pl || 0, t.i), n = v.p[t.pl || 0][t.i], s = slot(G, r.row, r.col, n, n + 1);
    if (t.label) tag(ctx, s.x + (G.compact ? 0 : 17 * bs), s.y - 17 * bs, t.label, t.faint, G);
  }

  holes(ctx, G, 1, v.off[1], sun, sc.chalked && sc.chalked.pl === 1 ? sc.chalked.n : 0);
  holes(ctx, G, 0, v.off[0], sun, sc.chalked && sc.chalked.pl === 0 ? sc.chalked.n : 0);

  const mid = yardMid(G);
  if (sc.dice) {
    const d = sc.dice, size = d.values.length > 2 ? G.die * 0.76 : G.die, gapX = size * 1.28;
    const side = d.pl === 0 ? 1 : -1, cx = G.W / 2 + side * (G.compact ? 150 : 330);
    d.values.forEach((val, k) => die(ctx, cx + (k - (d.values.length - 1) / 2) * gapX, mid, size, val, d.used && d.used[k], d.lift, (d.spin || 0) * (k % 2 ? -1 : 1), sun));
  }
  if (sc.call && !sc.word) {
    ctx.fillStyle = C.plum; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.font = bigFont(G.name); ctx.fillText(sc.call.name, G.W / 2, mid + G.name * 0.2);
    ctx.font = numFont(G.compact ? 14 : 19); ctx.globalAlpha = 0.75; ctx.fillText(sc.call.pips, G.W / 2, mid + G.name * 0.2 + (G.compact ? 17 : 26)); ctx.globalAlpha = 1;
  }
  if (sc.word) {                                              // OYN or MARS across the courtyard
    const px = G.compact ? 58 : 104;
    ctx.font = bigFont(px); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = C.shade; ctx.globalAlpha = 0.5; ctx.fillText(sc.word, G.W / 2 + sun.x * 8, mid + 6 + Math.max(5, sun.y * 8)); ctx.globalAlpha = 1;
    ctx.fillStyle = sc.wordColor || C.lime; ctx.fillText(sc.word, G.W / 2, mid + 6);
    ctx.strokeStyle = C.plum; ctx.lineWidth = 2; ctx.strokeText(sc.word, G.W / 2, mid + 6);
  }

  for (const f of sc.flights || []) shadowOf(ctx, f.x + sun.x * (f.h || 14), f.y + Math.max(6, sun.y * (f.h || 14)), f.a, bs * 1.05, 1);
  for (const f of sc.flights || []) {
    if (f.ghost) continue;
    bird(ctx, f.x, f.y, f.a, f.pl, { s: bs * 1.15, open: 1, tint: sc.tint, band: f.band });
  }
  for (const g of sc.letters || []) tag(ctx, g.x, g.y, g.text, false, G);

  if (sc.dusk) { ctx.fillStyle = C.shade; ctx.globalAlpha = sc.dusk; ctx.fillRect(0, 0, G.W, G.H); ctx.globalAlpha = 1; }
}

// ── The hatchling: one pigeon drawn from one game's record ────────────────────────────────────────
// rec: { land: 24 counts (your landings by road point), hers: 24 booleans (she held it at the end),
//        margin 0..1, mars, won, who (which neighbour) }
function hatchling(ctx, w, h, rec) {
  ctx.clearRect(0, 0, w, h);
  const cx = w / 2, cy = h * 0.52, u = Math.min(w / 220, h / 170);
  const most = Math.max(3, ...rec.land.slice(1));
  const feathers = (side, dx, dy, colour, alpha) => {
    for (let k = 0; k < 12; k++) {
      const i = side < 0 ? 12 - k : 13 + k;                     // left wing is the far row, right wing the near row
      const ang = (-0.95 + k * 0.165) * side, len = (26 + 62 * Math.sqrt(rec.land[i] / most)) * u;
      ctx.save();
      ctx.translate(cx + side * 9 * u + dx, cy - 4 * u + dy); ctx.rotate(Math.PI / 2 * side + ang);
      ctx.globalAlpha = alpha;
      if (colour) { ctx.fillStyle = colour; ctx.fillRect(-3.4 * u, 0, 6.8 * u, len); }
      else {
        ctx.fillStyle = k % 2 ? C.limeDim : C.lime; ctx.fillRect(-3.4 * u, 0, 6.8 * u, len);
        if (rec.hers[i]) { ctx.fillStyle = C.plum; ctx.fillRect(-3.4 * u, len * 0.72, 6.8 * u, len * 0.28); }
        ctx.strokeStyle = C.plum; ctx.lineWidth = 1; ctx.strokeRect(-3.4 * u, 0, 6.8 * u, len);
      }
      ctx.restore();
    }
  };
  const spread = 0.28 + 0.75 * rec.margin, tailLen = 46 * u;
  const tail = (dx, dy) => {
    ctx.beginPath(); ctx.moveTo(cx + dx, cy + 8 * u + dy);
    ctx.arc(cx + dx, cy + 8 * u + dy, tailLen, Math.PI / 2 - spread, Math.PI / 2 + spread); ctx.closePath();
  };
  const sx = 5 * u, sy = 6 * u;
  feathers(-1, sx, sy, C.shade, 0.5); feathers(1, sx, sy, C.shade, 0.5);
  ctx.globalAlpha = 0.5; ctx.fillStyle = C.shade; tail(sx, sy); ctx.fill();
  oval(ctx, cx + sx, cy + sy, 15 * u, 24 * u); ctx.fill(); ctx.globalAlpha = 1;

  tail(0, 0); ctx.fillStyle = rec.won ? C.limeDim : C.plumSoft; ctx.fill(); ctx.strokeStyle = C.plum; ctx.lineWidth = 1.2; ctx.stroke();
  feathers(-1, 0, 0, null, 1); feathers(1, 0, 0, null, 1);
  oval(ctx, cx, cy, 15 * u, 24 * u); ctx.fillStyle = C.lime; ctx.fill(); ctx.stroke();
  oval(ctx, cx, cy - 19 * u, 12 * u, 4.5 * u); ctx.fillStyle = C.ring[rec.who] || C.pale; ctx.fill(); ctx.stroke();
  if (rec.mars && rec.won) {                                  // a crest of three, only for a win by mars
    ctx.fillStyle = C.chalk;
    for (const d of [-1, 0, 1]) {
      ctx.save(); ctx.translate(cx, cy - 30 * u); ctx.rotate(d * 0.62);
      poly(ctx, [-3.2 * u, 0, 3.2 * u, 0, 2 * u, -21 * u, -2 * u, -21 * u]); ctx.fill(); ctx.stroke();
      ctx.restore();
    }
  }
  poly(ctx, [cx - 3 * u, cy - 33 * u, cx + 3 * u, cy - 33 * u, cx, cy - 41 * u]); ctx.fillStyle = C.red; ctx.fill(); ctx.stroke();
  oval(ctx, cx, cy - 27 * u, 8 * u, 8.5 * u); ctx.fillStyle = C.lime; ctx.fill(); ctx.stroke();
}

export { C, alpha, tone, geometry, roofOf, pointAt, rect, slot, hole, holesBox, yardMid, draw, hatchling, bird, shadowOf };
