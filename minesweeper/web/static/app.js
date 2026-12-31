/* The hotel screen. The board is played here in the browser; Python is asked for everything else:
   what the companion says, the settings, and whether a win is a new best time. */
import { Field, SIZES } from './field.js';
import { Snd } from './sound.js';

const KEY = window.HOTEL_KEY;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const STACKED = matchMedia('(max-width: 900px)');
const icon = id => `<svg aria-hidden="true"><use href="#${id}"/></svg>`;
const clock = t => String(Math.floor(t / 60)).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0');
const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

/* ── Talking to Python ── */
async function api(path, body) {
  const headers = { 'X-Hotel-Key': KEY };
  const options = body === undefined ? { headers }
    : { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
  const response = await fetch('/api/' + path, options);
  return response.json();
}

/* What Python told us: companion, preferences, best times. */
const S = { ai: { enabled: false, status: 'off', persona: '' }, prefs: {}, bests: {}, providers: [], personas: [], player: {} };

/* The game in progress. */
const hotel = $('#hotel'), hGrid = $('#h-grid');
const G = {
  f: null, cells: [], id: 0, size: '16x16x40',
  startAt: 0, endAt: 0, fixed: null,           // the one clock: started by the first click, read by the sign and by the score
  running: false, over: false, lastInput: 0, saidEnd: false, saidPause: false, losses: 0,
  wob: { i: -1, n: 0, t: 0 }, mood: 'night', sky: 'night', timers: [], tab: 0,
};
const PREVIEW_T = { 9: 21, 16: 58, 30: 187 };
const IDLE_MS = 20000;
const SECONDS_PER_LAST_ROOM = 1;   // the last rooms take about a second each, so being 2 seconds ahead with 10 to go is not a chase

/* The clock counts the time that the computer is awake. The browser's own runs on while it sleeps, so this one stands still
   from the moment the stream to the game is cut, which is what a sleep does first, until the game has been found again. */
let cutAt = 0, asleep = 0;
const awake = () => (cutAt || performance.now()) - asleep;
const seconds = () => G.fixed != null ? G.fixed : G.startAt ? Math.floor(((G.endAt || awake()) - G.startAt) / 1000) : 0;
const gameLine = () => `${G.f.w} by ${G.f.h} hotel with ${G.f.mines} ghosts, ` +
  `${G.f.placed ? G.f.safeLeft : G.f.n - G.f.mines} safe rooms still dark, ${seconds()} seconds on the clock`;

/* ── Drawing ── */
function label(i) {
  const f = G.f, x = i % f.w + 1, y = Math.floor(i / f.w) + 1;
  const what = f.open[i] ? (f.num[i] ? `open, ${f.num[i]}` : 'open, empty') : f.flag[i] ? 'curtained' : 'dark';
  return `Row ${y}, window ${x}: ${what}`;
}
function paint(i, d) {
  const f = G.f, b = G.cells[i];
  let cls = 'w';
  b.textContent = '';
  if (f.open[i]) {
    cls += ` open n${f.num[i]}` + (f.num[i] ? ' num' : '');
    if (f.num[i]) b.textContent = f.num[i];
    if (d != null) { b.style.setProperty('--d', d); cls += ' anim'; }
  } else if (f.flag[i]) cls += ' flag';
  b.className = cls;
  b.setAttribute('aria-label', label(i));
}
function hud() {
  $('#h-left').textContent = G.f.mines - G.f.flagCount;
  $('#h-time').textContent = clock(seconds());
}
function plaque(t) {
  const best = t != null ? t : S.bests[G.size];
  $('#h-best').textContent = best != null ? clock(best) : '--:--';
}
/* After a win that is no record: how far off the best it was. Hidden again when the next game starts. */
function gap(secs) {
  const el = $('#h-gap');
  el.hidden = secs == null;
  if (secs != null) {
    el.textContent = secs === 0 ? 'level' : '+' + (secs < 60 ? secs + ' s' : clock(secs));
    el.title = secs === 0 ? 'Exactly your best time. A record has to beat it.' : `This win was ${plural(secs, 'second')} slower than your best`;
  }
}

/* Size the windows so the whole hotel fits the scene, both across and down. */
function fit() {
  if (!G.f) return;
  const cols = G.f.w, rows = G.f.h;
  const availW = hotel.clientWidth - 68;
  let availH = Infinity;
  if (!STACKED.matches) {
    const chrome = $('.building').offsetHeight - hGrid.offsetHeight;   // roofline, cornice, lobby
    availH = hotel.clientHeight - (18 + 100 + 20 + chrome + 30 + 6);   // padding, billboard, its margin, street, air
  }
  const size = gap => Math.min(Math.floor((availW - gap * (cols - 1)) / cols), Math.floor((availH - gap * (rows - 1)) / rows));
  let gap = 4, cell = size(gap);
  if (cell < 24) { gap = 3; cell = size(gap); }
  if (cell < 18) { gap = 2; cell = size(gap); }
  cell = Math.max(11, Math.min(46, cell));
  hGrid.style.setProperty('--cols', cols);
  hGrid.style.setProperty('--cell', cell + 'px');
  hGrid.style.setProperty('--gap', gap + 'px');
}

function load(field) {
  clearRecord();
  G.f = field; G.startAt = 0; G.endAt = 0; G.fixed = null;
  G.running = false; G.over = false; G.saidEnd = false; G.saidPause = false; G.tab = 0;
  hGrid.innerHTML = '';
  G.cells = [];
  for (let i = 0; i < field.n; i++) {
    const b = document.createElement('button');
    b.type = 'button'; b.dataset.i = i; b.tabIndex = i === 0 ? 0 : -1;
    hGrid.append(b); G.cells.push(b); paint(i);
  }
  hGrid.classList.remove('over');
  $('#h-new').classList.remove('again');
  setMood(G.sky);
  fit(); hud(); plaque(); gap(null);
}

function setMood(m) { G.mood = m; hotel.dataset.mood = m; }
function setSky(sky) {
  G.sky = sky;
  const chip = $(`input[name="sky"][value="${sky}"]`);
  if (chip) chip.checked = true;
  if (G.mood !== 'gala') setMood(sky);   // a record night keeps its own sky until the next game
}

/* ── The billboard and the chat log ── */
function billboard(who, text, quiet) {
  $('#h-who').textContent = who;
  const line = $('#h-line'), n = text.length;
  line.textContent = text;
  line.className = 'line' + (n > 230 ? ' xlong' : n > 150 ? ' long' : n > 95 ? ' mid' : '');
  $('#h-board').classList.toggle('quiet', !!quiet);
  void line.offsetWidth; line.classList.add('pop');
}
function log(who, text, cls) {
  const li = document.createElement('li');
  if (cls) li.className = cls;
  if (who) { const b = document.createElement('b'); b.textContent = who; li.append(b); }
  li.append(document.createTextNode(text));
  const ol = $('#h-log'); ol.append(li);
  while (ol.children.length > 60) ol.firstChild.remove();
  ol.scrollTop = ol.scrollHeight;
}

/* With the companion off the hotel's own sign reports the plain facts. */
const QUIET = {
  fresh: () => `Vacancy. ${plural(G.f.mines, 'ghost')} in residence.`,
  boom: () => 'A ghost was home. Press New game to try again.',
  win: v => `Every room lit in ${plural(v.t, 'second')}, ${plural(v.t - v.b, 'second')} off your best of ${v.b}.`,
  win_level: v => `Every room lit in ${plural(v.t, 'second')}: level with your best. A record has to beat it.`,
  win_best: v => `New best time: ${plural(v.t, 'second')}. The old best was ${plural(v.b, 'second')}.`,
  win_first: v => `${plural(v.t, 'second')}. That is now the time to beat.`,
};
function quiet(beat, v = {}) {
  if (S.ai.enabled) return;
  const line = QUIET[beat] || (beat.startsWith('boom') || beat === 'streak' ? QUIET.boom : null);
  if (line) billboard('The hotel', line(v), true);
}
/* Something worth a remark happened. Python decides whether the companion speaks, and who writes the line. */
function moment(beat, facts = {}) {
  quiet(beat, facts);
  if (!S.ai.enabled) return;
  api('moment', { beat, facts, game: G.id, line: gameLine() }).catch(() => {});
}

/* ── Playing ── */
function touch() { G.lastInput = awake(); G.saidPause = false; }

function openAt(i) {
  const f = G.f;
  if (G.over || f.state !== 'play') return;
  if (f.open[i]) {
    if (!S.prefs.chord) return;
    const r = f.chord(i);
    if (!r) return;
    touch();
    return after(r.opened, r.boom, { proof: -1, dark: false, first: false, chord: true });
  }
  if (f.flag[i]) return;
  const first = !f.placed;
  if (first) { f.place(i, Math.random, !!S.prefs.first_area); G.startAt = awake(); G.running = true; }
  touch();
  const dark = !first && f.inTheDark(i);
  const proof = f.mine[i] ? f.provenBy(i) : -1;
  const r = f.reveal(i);
  after(r.opened, r.boom, { proof, dark, first });
}

function flagAt(i) {
  const f = G.f;
  if (G.over || f.state !== 'play' || f.open[i]) return;
  touch();
  f.toggleFlag(i); paint(i); hud(); Snd.curtain();
  const now = performance.now(), w = G.wob;
  if (w.i === i && now - w.t < 7000) w.n++; else { w.i = i; w.n = 1; }
  w.t = now;
  if (w.n >= 3) { w.n = 0; moment('flag_wobble'); }
}

function after(opened, boom, ctx) {
  for (const [i, d] of opened) paint(i, d);
  hud();
  if (boom != null) return lose(boom, ctx);
  const f = G.f, n = opened.length;
  if (n) Snd.lights(n);
  if (f.state === 'won') return win();
  if (ctx.first) { if (n >= 12) moment('first_big', { n }); else if (n <= 3) moment('first_small', { n }); }
  else if (n >= 10) moment('cascade', { n });
  else if (ctx.dark) moment('dark_ok');
  else if (f.safeLeft <= 10 && !G.saidEnd) {
    G.saidEnd = true;
    const best = S.bests[G.size], t = seconds();
    const inReach = best != null && t + f.safeLeft * SECONDS_PER_LAST_ROOM < best;
    if (inReach) moment('endgame_best', { left: f.safeLeft, t, b: best });
    else moment('endgame', { left: f.safeLeft });
  }
}

function endGame() {
  G.endAt = awake(); G.running = false; G.over = true;
  hGrid.classList.add('over');
  $('#h-new').classList.add('again');
  hud();
}

function lose(hit, { proof, dark, chord }) {
  const f = G.f, hx = hit % f.w, hy = Math.floor(hit / f.w);
  endGame();
  G.losses++;
  for (let i = 0; i < f.n; i++) {
    const b = G.cells[i];
    if (f.mine[i] && !f.flag[i]) {
      const d = Math.max(Math.abs(i % f.w - hx), Math.abs(Math.floor(i / f.w) - hy));
      b.style.setProperty('--d', d);
      b.className = 'w ghost' + (i === hit ? ' hit' : '');
      b.innerHTML = icon('i-ghost');
      b.setAttribute('aria-label', 'Ghost');
    } else if (f.flag[i] && !f.mine[i]) b.classList.add('wrong');
  }
  hotel.classList.remove('shake'); void hotel.offsetWidth; hotel.classList.add('shake');
  Snd.boo();
  // Fairness: "avoidable" only when an open number proved it, "blind" only when nothing touched it.
  if (G.losses >= 3) { G.losses = 0; moment('streak'); }
  else if (chord) moment('boom_chord');
  else if (proof >= 0) moment('boom_proven', { v: f.num[proof] });
  else if (dark) moment('boom_dark');
  else moment('boom');
}

/* A win. Python compares the time with the best for this size and saves a new best. No model is involved. */
async function win() {
  const game = G.id, t = (endGame(), seconds());
  G.losses = 0;
  let result = null;
  try { result = await api('won', { size: G.size, seconds: t, game }); } catch (e) { /* decided below */ }
  if (game !== G.id) return;                       // a new game was started meanwhile
  if (result && result.ok) S.bests = result.bests;
  else {
    const old = S.bests[G.size];                   // Python could not be asked: same rule, nothing saved
    result = { record: old == null || t < old, first: old == null, previous: old ?? null };
  }
  if (result.record) {
    recordNight(t);
    quiet(result.first ? 'win_first' : 'win_best', { t, b: result.previous });
  } else {
    setMood('sunrise');
    Snd.win();
    gap(t - result.previous);
    quiet(t === result.previous ? 'win_level' : 'win', { t, b: result.previous });
  }
}

/* ── Record night ── */
const later = (fn, ms) => { G.timers.push(setTimeout(fn, ms)); };
function clearRecord() {
  G.timers.forEach(clearTimeout); G.timers = [];
  Fx.stop();
  hGrid.classList.remove('show');
  $$('.fly', hotel).forEach(e => e.remove());
  $('#h-clock').classList.remove('gold');
  $('#h-time-label').textContent = 'NIGHT';
  $('#h-plaque').classList.remove('shine');
}

/* 3 × 5 window digits, read row by row. */
const GLYPH = { 0: '111101101101111', 1: '010110010010111', 2: '111001111100111', 3: '111001111001111', 4: '101101111001001', 5: '111100111001111', 6: '111100111101111', 7: '111001001001001', 8: '111101111101111', 9: '111101111001111', ':': '01010' };
function columns(text) {
  const cols = [];
  for (const ch of text) {
    const g = GLYPH[ch], w = g.length / 5;
    if (cols.length) cols.push([0, 0, 0, 0, 0]);
    for (let c = 0; c < w; c++) cols.push([0, 1, 2, 3, 4].map(r => +g[r * w + c]));
  }
  return cols;
}
function drawSign(cols, scale, ox, wipe) {
  const f = G.f, top = Math.floor((f.h - 5 * scale) / 2);
  for (let i = 0; i < f.n; i++) {
    const x = i % f.w, y = Math.floor(i / f.w), gx = Math.floor((x - ox) / scale), gy = Math.floor((y - top) / scale);
    const on = gx >= 0 && gx < cols.length && gy >= 0 && gy < 5 && cols[gx][gy] === 1, b = G.cells[i];
    b.classList.toggle('lit', on);
    if (wipe && on) { b.style.setProperty('--d', x); b.classList.add('wipe'); }
  }
}
/* Spell the time in lit windows: as large as fits, or scrolling past when the hotel is too narrow. Returns how long it shows. */
function showTime(t) {
  const f = G.f, room = f.w - 2, plain = String(t);
  let cols = columns(t < 60 ? plain : `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`);
  if (cols.length > room && columns(plain).length <= room) cols = columns(plain);
  if (cols.length <= room) {
    const scale = Math.max(1, Math.min(Math.floor(room / cols.length), Math.floor((f.h - 2) / 5)));
    drawSign(cols, scale, Math.floor((f.w - cols.length * scale) / 2), true);
    return 4600;
  }
  if (REDUCED) return 1200;
  let ox = f.w;
  const tick = () => { drawSign(cols, 1, ox, false); if (--ox >= -cols.length) later(tick, 95); };
  tick();
  return (f.w + cols.length + 1) * 95 + 300;
}
function ghostsLeave() {
  if (REDUCED) return;
  const f = G.f, hr = hotel.getBoundingClientRect();
  for (let i = 0; i < f.n; i++) {
    if (!f.mine[i]) continue;
    const r = G.cells[i].getBoundingClientRect(), size = Math.max(r.width, 22), s = document.createElement('span');
    s.className = 'fly';
    s.innerHTML = icon('i-ghost');
    s.style.cssText = `left:${(r.left - hr.left - (size - r.width) / 2).toFixed(1)}px;top:${(r.top - hr.top - (size - r.height) / 2).toFixed(1)}px;width:${size}px;height:${size}px;--dx:${Math.round((Math.random() - .5) * 120)}px;--rise:${Math.round(r.top - hr.top + 70)}px;--rot:${Math.round((Math.random() - .5) * 40)}deg;animation-delay:${Math.round(Math.random() * 1800)}ms`;
    s.addEventListener('animationend', () => s.remove());
    hotel.append(s);
  }
}
const Fx = {
  cv: $('#h-fx'), ctx: null, raf: 0, parts: [], end: 0, next: 0, last: 0, W: 0, H: 0,
  start(ms) {
    if (REDUCED) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    this.W = hotel.clientWidth; this.H = hotel.clientHeight;
    this.cv.width = Math.round(this.W * dpr); this.cv.height = Math.round(this.H * dpr);
    this.ctx = this.cv.getContext('2d');
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.parts = []; this.last = performance.now(); this.end = this.last + ms; this.next = 0;
    cancelAnimationFrame(this.raf);
    const step = now => {
      const c = this.ctx, dt = Math.min(50, now - this.last) / 16.7;
      this.last = now;
      c.globalCompositeOperation = 'destination-out'; c.globalAlpha = 1; c.fillStyle = 'rgba(0,0,0,.22)'; c.fillRect(0, 0, this.W, this.H);
      c.globalCompositeOperation = 'lighter';
      if (now < this.end && now >= this.next) { this.burst(); this.next = now + 260 + Math.random() * 380; }
      this.parts = this.parts.filter(p => p.life > 0);
      for (const p of this.parts) {
        p.x += p.vx * dt; p.y += p.vy * dt; p.vy += .045 * dt; p.vx *= .985; p.vy *= .985; p.life -= dt / p.span;
        c.globalAlpha = Math.max(0, p.life); c.fillStyle = p.col;
        c.beginPath(); c.arc(p.x, p.y, p.r, 0, 6.283); c.fill();
      }
      if (now < this.end || this.parts.length) this.raf = requestAnimationFrame(step); else this.stop();
    };
    this.raf = requestAnimationFrame(step);
  },
  burst() {
    const x = this.W * (.08 + Math.random() * .84), y = this.H * (.07 + Math.random() * .4);
    const col = ['#ffd76a', '#ff7cc6', '#7ff0ff', '#ffffff', '#9dffb0'][Math.floor(Math.random() * 5)];
    const n = 30 + Math.floor(Math.random() * 14);
    for (let k = 0; k < n; k++) {
      const a = Math.random() * 6.283, v = 1.2 + Math.random() * 3.2;
      this.parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: 1.2 + Math.random() * 1.3, col, life: 1, span: 48 + Math.random() * 30 });
    }
    Snd.pop();
  },
  stop() {
    cancelAnimationFrame(this.raf); this.raf = 0; this.parts = [];
    if (this.ctx) { this.ctx.globalCompositeOperation = 'source-over'; this.ctx.clearRect(0, 0, this.W, this.H); }
  },
};
function recordNight(t) {
  setMood('gala');
  $('#h-clock').classList.add('gold');
  $('#h-time-label').textContent = 'RECORD';
  plaque(t);
  $('#h-plaque').classList.add('shine');
  Snd.record();
  G.cells.forEach(b => b.classList.remove('lit', 'wipe', 'anim'));
  hGrid.classList.add('show');
  later(() => {
    const hold = showTime(t);
    Fx.start(hold + 1800);
    ghostsLeave();
    later(() => {
      const f = G.f;
      hGrid.classList.remove('show');
      for (let i = 0; i < f.n; i++) {
        const b = G.cells[i], d = f.h - 1 - Math.floor(i / f.w);
        if (!f.mine[i]) { paint(i, d); continue; }
        b.textContent = '';
        b.style.setProperty('--d', d);
        b.className = 'w vacant anim';
        b.setAttribute('aria-label', 'Empty room, the ghost has left');
      }
      $('#h-left').textContent = 0;
    }, hold);
  }, 650);
}

function newGame() {
  G.id++;
  const [w, h, m] = SIZES[G.size];
  load(new Field(w, h, m));
  quiet('fresh');
  api('new-game', { size: G.size, game: G.id }).catch(() => {});
}

/* A finished board of the chosen size with a time that beats the best. Nothing is saved. */
function previewRecord() {
  G.id++;
  const [w, h, m] = SIZES[G.size], f = new Field(w, h, m);
  f.place(Math.floor(Math.random() * f.n), Math.random, false);
  for (let i = 0; i < f.n; i++) if (!f.mine[i]) f.open[i] = 1;
  f.openCount = f.n - m; f.state = 'won';
  load(f);
  const old = S.bests[G.size], t = old != null ? Math.max(1, old - 6) : PREVIEW_T[w];
  G.fixed = t; G.over = true;
  hGrid.classList.add('over');
  $('#h-new').classList.add('again');
  hud();
  recordNight(t);
  const beat = old != null ? 'win_best' : 'win_first', facts = old != null ? { t, b: old } : { t };
  quiet(beat, facts);
  if (S.ai.enabled) api('moment', { beat, facts, game: G.id, line: '' }).catch(() => {});
}

/* ── Input on the board ── */
const cellOf = e => { const b = e.target.closest('button[data-i]'); return b ? +b.dataset.i : -1; };
hGrid.addEventListener('click', e => {
  const i = cellOf(e); if (i < 0) return;
  Snd.wake();
  ($('#t-flagmode').checked && !G.f.open[i]) ? flagAt(i) : openAt(i);
});
hGrid.addEventListener('contextmenu', e => { e.preventDefault(); Snd.wake(); const i = cellOf(e); if (i >= 0) flagAt(i); });
hGrid.addEventListener('keydown', e => {
  const i = cellOf(e); if (i < 0) return;
  const f = G.f, step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (step) {
    e.preventDefault();
    const x = Math.max(0, Math.min(f.w - 1, i % f.w + step[0])), y = Math.max(0, Math.min(f.h - 1, Math.floor(i / f.w) + step[1]));
    G.cells[y * f.w + x].focus();
  } else if (e.key === 'f' || e.key === 'F') { e.preventDefault(); Snd.wake(); flagAt(i); }
});
hGrid.addEventListener('focusin', e => {       // one window is in the Tab order at a time; arrows move between them
  const i = cellOf(e); if (i < 0 || i === G.tab) return;
  if (G.cells[G.tab]) G.cells[G.tab].tabIndex = -1;
  G.cells[i].tabIndex = 0; G.tab = i;
});
document.addEventListener('keydown', e => {
  if (e.key === 'F2' && !$('#settings').open) { e.preventDefault(); newGame(); }
});

/* The clock on the sign, and noticing a long pause. */
setInterval(() => {
  if (!G.running || G.over) return;
  hud();
  if (!G.saidPause && awake() - G.lastInput > IDLE_MS) { G.saidPause = true; moment('pause', { secs: IDLE_MS / 1000 }); }
}, 250);

/* ── The desk ── */
function showCompanion() {
  const a = S.ai, on = a.enabled;
  $('#c-on').checked = on;
  $('#c-name').textContent = a.persona || 'Companion';
  const status = $('#c-status');
  let text, warn = false;
  if (!on) text = 'Off. The hotel is quiet.';
  else if (a.status === 'ready') text = `Awake · ${a.provider} ${a.model}`;
  else if (a.status === 'starting' || a.status === 'off') text = 'Waking up…';
  else if (a.status === 'unreachable') { text = `${a.detail || 'The model is not answering.'} Built-in lines for now.`; warn = true; }
  else { text = a.detail || 'Not set up yet. Open Settings.'; warn = true; }
  status.textContent = text;
  status.classList.toggle('warn', warn);
  const input = $('#say-text');
  input.disabled = !on;
  input.placeholder = on ? 'Say something…' : 'The companion is off';
  $('#say button').disabled = !on;
}

/* Take in what Python knows and set every control to match. */
function adopt(st) {
  S.ai = st.ai; S.prefs = st.prefs; S.bests = st.bests; S.providers = st.providers; S.personas = st.personas; S.player = st.player;
  G.size = st.prefs.size;
  $(`input[name="size"][value="${G.size}"]`).checked = true;
  $('#t-flagmode').checked = !!st.prefs.flag_mode;
  showPrefs();
  setSky(st.sky || st.prefs.sky || 'night');
  showCompanion();
  if (G.f) plaque();
}
function showPrefs() {
  $('#t-sound').checked = !!S.prefs.sound;
  Snd.set(!!S.prefs.sound);
  hGrid.classList.toggle('chord', !!S.prefs.chord);
  $('#how-chord').hidden = !S.prefs.chord;
}
async function savePrefs(changes) {
  Object.assign(S.prefs, changes);
  showPrefs();
  try { const r = await api('prefs', changes); if (r.ok) S.prefs = r.prefs; } catch (e) { /* kept for this session */ }
}

$('#h-new').addEventListener('click', () => { Snd.wake(); newGame(); });
$$('input[name="size"]').forEach(r => r.addEventListener('change', () => { G.size = r.value; newGame(); }));
$$('input[name="sky"]').forEach(r => r.addEventListener('change', () => { setSky(r.value); api('sky', { sky: r.value }).catch(() => {}); }));
$('#t-sound').addEventListener('change', e => { savePrefs({ sound: e.target.checked }); if (e.target.checked) { Snd.wake(); Snd.lights(4); } });
$('#t-flagmode').addEventListener('change', e => savePrefs({ flag_mode: e.target.checked }));

$('#c-on').addEventListener('change', async e => {
  const enabled = e.target.checked;
  S.ai.enabled = enabled;
  if (enabled) S.ai.status = 'starting';
  showCompanion();
  if (!enabled) billboard('The hotel', 'The companion has turned in for the night.', true);
  try { const r = await api('ai', { enabled }); if (r.ok) { S.ai = r.ai; showCompanion(); } } catch (err) { /* the stream will say */ }
  if (enabled && !S.ai.provider) openSettings();
});

$('#say').addEventListener('submit', async e => {
  e.preventDefault();
  const input = $('#say-text'), message = input.value.trim();
  if (!message || !S.ai.enabled) return;
  input.value = '';
  log('You', message, 'you');
  try {
    const r = await api('chat', { message, line: gameLine() });
    if (!r.ok) log('', r.error, 'note');
  } catch (err) { log('', 'That did not reach the game.', 'note'); }
});

/* ── Settings ── */
const dialog = $('#settings');
const option = (value, text = value) => { const o = document.createElement('option'); o.value = value; o.textContent = text; return o; };
function fillModels(keep) {
  const provider = S.providers.find(p => p.name === $('#s-provider').value);
  const models = provider ? provider.models : [];
  $('#s-model').replaceChildren(...models.map(m => option(m)));
  if (keep && models.includes(keep)) $('#s-model').value = keep;
  const needsKey = !!provider && provider.needs_key;
  $('#s-key-field').hidden = !needsKey;
  $('#s-key-hint').textContent = S.ai.has_key && provider && provider.name === S.ai.provider
    ? 'A key is saved. Leave this empty to keep it.'
    : 'Stored in save/game.json on this computer.';
}
const syncCustom = () => { $('#s-custom-field').hidden = $('#s-persona').value !== 'Custom...'; };
function openSettings() {
  $('#s-name').value = S.player.name || '';
  $('#s-about').value = S.player.description || '';
  $('#s-ai').checked = S.ai.enabled;
  $('#s-provider').replaceChildren(...S.providers.map(p => option(p.name)));
  if (S.providers.some(p => p.name === S.ai.provider)) $('#s-provider').value = S.ai.provider;
  fillModels(S.ai.model);
  $('#s-key').value = '';
  $('#s-persona').replaceChildren(...S.personas.map(p => option(p, p === 'Custom...' ? 'Your own…' : p)));
  $('#s-persona').value = S.ai.persona_choice || S.personas[0];
  $('#s-custom').value = S.ai.custom_persona || '';
  syncCustom();
  $('#s-chord').checked = !!S.prefs.chord;
  $('#s-area').checked = !!S.prefs.first_area;
  $('#s-sound').checked = !!S.prefs.sound;
  const names = { '9x9x10': 'Inn 9 × 9', '16x16x40': 'Hotel 16 × 16', '30x16x99': 'Grand 30 × 16' };
  $('#s-bests').replaceChildren(...Object.keys(names).map(k => {
    const li = document.createElement('li'), b = document.createElement('b');
    b.textContent = S.bests[k] != null ? clock(S.bests[k]) : '--:--';
    li.append(b, document.createTextNode(names[k]));
    return li;
  }));
  $('#s-error').textContent = '';
  $('#s-test-result').textContent = ''; $('#s-test-result').className = 'result';
  dialog.showModal();
}
$('#open-settings').addEventListener('click', openSettings);
$('#s-cancel').addEventListener('click', () => dialog.close());
$('#s-provider').addEventListener('change', () => fillModels());
$('#s-persona').addEventListener('change', syncCustom);
$('#s-preview').addEventListener('click', () => { dialog.close(); previewRecord(); });
$('#s-test').addEventListener('click', async () => {
  const out = $('#s-test-result'), button = $('#s-test');
  out.className = 'result'; out.textContent = 'Asking the model…';
  button.disabled = true;
  try {
    const r = await api('test-connection', { provider: $('#s-provider').value, model: $('#s-model').value, api_key: $('#s-key').value });
    out.className = 'result ' + (r.ok ? 'ok' : 'bad');
    out.textContent = r.ok ? 'Connected. The model answered.' : r.error;
  } catch (err) { out.className = 'result bad'; out.textContent = 'The game did not answer.'; }
  button.disabled = false;
});
$('#settings-form').addEventListener('submit', async e => {
  e.preventDefault();
  const error = $('#s-error'), save = $('#s-save');
  error.textContent = '';
  save.disabled = true;
  try {
    const r = await api('settings', {
      player_name: $('#s-name').value, player_description: $('#s-about').value,
      ai_enabled: $('#s-ai').checked,
      provider: $('#s-provider').value, model: $('#s-model').value, api_key: $('#s-key').value,
      persona: $('#s-persona').value, custom_persona: $('#s-custom').value,
    });
    if (!r.ok) { error.textContent = r.error; return; }
    const wasOn = S.ai.enabled;
    await savePrefs({ chord: $('#s-chord').checked, first_area: $('#s-area').checked, sound: $('#s-sound').checked });
    const sky = G.sky;
    adopt({ ...r.state, prefs: S.prefs, sky });
    if (wasOn && !S.ai.enabled) billboard('The hotel', 'The companion has turned in for the night.', true);
    $('#s-key').value = '';
    dialog.close();
  } catch (err) {
    error.textContent = 'The game did not answer.';
  } finally { save.disabled = false; }
});

/* ── What Python sends: the companion's words, the sky, the companion's state ── */
let line = null, searching = false;   // the stream, and whether the game is being looked for because the stream was cut
function stopped() { $('#stopped').hidden = false; }
function listen() {
  const stream = line = new EventSource('/api/events?k=' + encodeURIComponent(KEY));
  const opened = new Promise(resolve => { stream.onopen = resolve; setTimeout(resolve, 1500); });
  const on = (name, fn) => stream.addEventListener(name, e => fn(JSON.parse(e.data)));
  stream.onerror = () => { if (stream === line) missing(); };

  on('say', d => {
    if (!S.ai.enabled) return;
    billboard(d.who, d.text);
    const greeting = d.beat === 'hello' || d.beat === 'fresh';   // the billboard is enough for those
    if (!greeting) log(d.who, d.text);
    if (d.kind === 'remark' && !greeting && !G.over) Snd.says();
  });
  on('sky', d => setSky(d.sky));
  on('ai', d => { Object.assign(S.ai, d); showCompanion(); });
  on('notice', d => log('', d.text, 'note'));
  on('bye', () => { hangUp(); stopped(); window.close(); });
  return opened;
}
function hangUp() { line?.close(); line = null; }

/* The stream is cut when the game is stopped, but also when the computer goes to sleep. Then the game is still there
   afterwards: look for it until it answers. The board is in this page, so it goes on where it was. */
async function missing() {
  hangUp();
  if (searching) return;
  searching = true;
  cutAt = performance.now();
  for (let tries = 1; ; tries++) {
    try {
      const response = await fetch('/api/state', { headers: { 'X-Hotel-Key': KEY } });
      if (response.status === 403) return stopped();   // it has been started anew, with a window of its own
      S.ai = (await response.json()).ai;
      break;
    } catch (e) { if (tries === 5) stopped(); }        // seven seconds have gone by, so it does not look like a hiccup
    await new Promise(resolve => setTimeout(resolve, Math.min(5000, 700 * tries)));
  }
  searching = false;
  asleep += performance.now() - cutAt; cutAt = 0;
  $('#stopped').hidden = true;
  showCompanion();
  listen();
}
/* A window that is closed or reloaded says goodbye. One that goes without a word is waited for. */
addEventListener('pagehide', () => {
  fetch('/api/goodbye', { method: 'POST', keepalive: true, headers: { 'X-Hotel-Key': KEY } }).catch(() => {});
});
addEventListener('pageshow', e => { if (e.persisted) missing(); });

/* Sky dressing: fixed stars and a far skyline, seeded so the scene is the same every night. */
(() => {
  let s = 7;
  const r = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const pts = [];
  for (let k = 0; k < 190; k++) pts.push(`${Math.round(r() * 2400)}px ${Math.round(r() * 700)}px 0 ${r() < .2 ? 1 : 0}px #fff${r() < .5 ? '' : 'a'}`);
  $('#h-stars').style.boxShadow = pts.join(',');
  let x = -2, html = '';
  while (x < 100) { const w = 3 + r() * 6, h = 22 + r() * 70; html += `<i style="left:${x.toFixed(1)}%;width:${w.toFixed(1)}%;height:${h.toFixed(0)}%"></i>`; x += w + r() * 1.2; }
  $('#h-skyline').innerHTML = html;
})();

new ResizeObserver(fit).observe(hotel);

(async function start() {
  let st;
  try { st = await api('state'); } catch (e) { return stopped(); }
  adopt(st);
  await listen();   // wait for the stream, or the companion's first line would be sent before anyone is listening
  newGame();
})();

/* For checking the game by hand from the browser console. */
window.hotelGame = { G, S, Snd, Field, openAt, flagAt, newGame, previewRecord, win, seconds };
