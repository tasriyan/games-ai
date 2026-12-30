// The Pigeon Yard: turns, clicks, the neighbour's turn, the washing line and the loft.
// The rules are in engine.js and the drawing in yard.js. The game itself lives in this page; the
// server is asked for the neighbour's choice and words, and keeps the loft and the score.
import * as N from './engine.js';
import * as Y from './yard.js';
import { Snd } from './sound.js';
import { CALLS, callOf, offer, momentOf, movesText, yardWords, soundGame, soundFlock } from './table.js';

const C = Y.C;
const $ = id => document.getElementById(id);
const KEY = document.querySelector('meta[name="yard-key"]').content;
const QUERY = new URLSearchParams(location.search);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches || QUERY.has('still');
const SAVED_GAME = 'pigeon-yard-game';
const RELOADED = 'pigeon-yard-reloaded';
const LETTERS = 'ABCDEF';
const FIRST_BIRDS = 8, MORE_BIRDS = 24;

let state = null;                 // from the server: prefs, loft, neighbours, voice
const NB = {};                    // the neighbours by key: name, table, temper
let G, cv, ctx, S, view, who = 'tamar', phase = 'wait', T = null, legal = [], undo = [], sel = 0, chains = [];
let epoch = 0, skip = false, rec, herHatch = 0, gameId = '', flock = null;
let birdsShown = FIRST_BIRDS, freshBird = 0, armed = null;
const sc = { flights: [], targets: [], letters: [] };

/* ───────── Talking to the server ───────── */

async function ask(action, body, ms = 20000) {
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), ms);
  try {
    const reply = await fetch('/api/' + action, {
      method: body ? 'POST' : 'GET', signal: stop.signal,
      headers: { 'X-Yard-Key': KEY, ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (reply.status === 403) staleKey();
    return await reply.json();
  } catch (e) {
    return { ok: false, error: 'The yard is not answering. If its console window was closed, start it again.' };
  } finally { clearTimeout(timer); }
}
/** The game was restarted while this window stayed open, so the page holds an old key. Load the page
 *  again, once, to get the new one; the game in the yard is kept in the browser and comes back. */
function staleKey() {
  try {
    if (sessionStorage.getItem(RELOADED)) return;
    sessionStorage.setItem(RELOADED, '1');
  } catch (e) { return; }
  location.reload();
}

/* ───────── Small tools ───────── */

const d6 = () => 1 + Math.floor(Math.random() * 6);
const viewOf = s => ({ p: [s.p[0].slice(), s.p[1].slice()], off: s.off.slice() });
const freshRecord = () => ({ land: new Array(25).fill(0), roll: '', idle: 0, youStuck: false, lazy: false, youWall: 0, wallSeen: 0, firstHome: false, firstOff: false });
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2));
const underWay = () => phase !== 'over' && phase !== 'wait' && (S.turns[0] + S.turns[1] > 0 || phase === 'move' || phase === 'busy');

function tween(ms, fn) {
  if (still || ms <= 0) { fn(1); paint(); return Promise.resolve(); }
  return new Promise(done => {
    const t0 = performance.now();
    const tick = now => {
      const t = Math.min(1, (now - t0) / (skip ? ms * 0.3 : ms));
      fn(t); paint();
      if (t < 1) requestAnimationFrame(tick); else done();
    };
    requestAnimationFrame(tick);
  });
}
function wait(ms) {
  if (still) return Promise.resolve();
  return new Promise(done => {
    const t0 = performance.now();
    const tick = () => (skip || performance.now() - t0 >= ms ? done() : setTimeout(tick, 40));
    tick();
  });
}

// The day passes with the game: long shadows to the left at the start, long to the right at the end.
function sun() {
  const p = Math.max(0, Math.min(1, 1 - (N.pips(S, 0) + N.pips(S, 1)) / 720));
  const len = 1.25 - 0.55 * Math.sin(Math.PI * p);
  return { x: (-0.95 + 1.9 * p) * len, y: 0.75 * len };
}

function wallsOf(v) {                                         // four or more roofs in a row get a washing line
  const out = [];
  for (let pl = 0; pl < 2; pl++) for (let row = 0; row < 2; row++) {
    let c0 = -1;
    for (let col = 0; col <= 12; col++) {
      const p = Y.pointAt(row, col), held = col < 12 && (pl === 0 ? v.p[0][p] : v.p[1][N.across(p)]) > 0;
      if (held) { if (c0 < 0) c0 = col; continue; }
      if (c0 >= 0 && col - c0 >= 4) out.push({ pl, row, c0, c1: col - 1 });
      c0 = -1;
    }
  }
  return out;
}

const bandOf = k => (flock && k >= 0 && flock.birds[k] ? C.ring[flock.birds[k].who] || null : null);

function paint() {
  if (!ctx || !S) return;
  sc.view = view; sc.sun = sun(); sc.tint = C.ring[who];
  sc.walls = wallsOf(view);
  sc.flock = flock ? flock.stacks.map(stack => stack.map(bandOf)) : null;
  sc.select = sel ? { i: sel } : null;
  sc.movable = phase === 'move' ? new Set(legal.map(s => s.from)) : new Set();
  sc.hatch = { mine: phase === 'move' ? (S.p[0][1] ? T.headLeft : 0) : (phase === 'roll' && S.p[0][1] ? 1 : 0),
    two: phase === 'move' && T.two, hers: herHatch };
  Y.draw(ctx, G, sc);
}

function tell(text) { $('status').textContent = text; }

function speak(text) {
  if (!text) return;
  const sheet = $('sheet');
  $('said').textContent = text;
  sheet.classList.remove('drop');
  if (!still) { void sheet.offsetWidth; sheet.classList.add('drop'); }
  Snd.says();
}

/* ───────── Layout: the canvas and the invisible buttons over the roofs ───────── */

function fit() {
  const box = $('board'), w = box.clientWidth;
  if (!w) return;
  G = Y.geometry(w < 620);
  const dpr = Math.min(2, self.devicePixelRatio || 1);
  cv.width = Math.round(w * dpr); cv.height = Math.round(w * G.H / G.W * dpr);
  cv.style.height = (w * G.H / G.W) + 'px';
  ctx = cv.getContext('2d');
  ctx.setTransform(cv.width / G.W, 0, 0, cv.width / G.W, 0, 0);
  for (const b of $('hits').children) {
    let x, y, bw, bh;
    if (b.dataset.off) { const h = Y.holesBox(G, 0); x = h.x - 4; y = h.y - 4; bw = h.w + 8; bh = h.h + 8; }
    else { const r = Y.rect(G, +b.dataset.row, +b.dataset.col); x = r.x; y = r.y; bw = r.w; bh = r.d; }
    b.style.left = (x / G.W * 100) + '%'; b.style.top = (y / G.H * 100) + '%';
    b.style.width = (bw / G.W * 100) + '%'; b.style.height = (bh / G.H * 100) + '%';
  }
  paint();
}

function buildHits() {
  const hits = $('hits');
  for (let p = 1; p <= 24; p++) {
    const r = Y.roofOf(0, p), b = document.createElement('button');
    b.type = 'button'; b.dataset.row = r.row; b.dataset.col = r.col; b.dataset.p = p;
    b.addEventListener('click', () => onRoof(p));
    hits.appendChild(b);
  }
  const off = document.createElement('button');
  off.type = 'button'; off.dataset.off = '1'; off.dataset.p = N.OFF;
  off.addEventListener('click', () => onRoof(N.OFF));
  hits.appendChild(off);
}

function labels() {
  if (!S) return;
  const theirs = NB[who].name + "'s";
  for (const b of $('hits').children) {
    const p = +b.dataset.p;
    if (p === N.OFF) { b.setAttribute('aria-label', `Your pigeonholes: ${S.off[0]} of 15 home` + (chains.some(c => c.to === p) ? ', a bird can come in' : '')); continue; }
    const mine = S.p[0][p], hers = S.p[1][N.across(p)];
    let text = `Roof ${p}: ` + (mine ? `${mine} of yours` : hers ? `${hers} of ${theirs}` : 'empty');
    if (chains.some(c => c.to === p)) text += ', a landing for the chosen bird';
    else if (phase === 'move' && legal.some(s => s.from === p)) text += ', can fly';
    b.setAttribute('aria-label', text);
  }
}

function buttons() {
  $('roll').disabled = phase !== 'roll';
  $('undo').disabled = !(phase === 'move' && undo.length);
  $('new').disabled = phase === 'wait';
  const hasModel = !!(state && state.voice.wanted && state.voice.model), canTalk = hasModel && phase !== 'wait';
  $('words').disabled = !canTalk; $('send').disabled = !canTalk;
  // A box that cannot be typed in says why: with no model, nobody is there to answer.
  if (state && NB[who]) $('words').placeholder = hasModel ? `Say something to ${NB[who].name}` : `${NB[who].name} answers only when a model is on (see Settings)`;
  if (!hasModel) $('talkNote').textContent = '';
}

/* ───────── Your flock: which of your old birds stands where ───────── */

// Your fifteen newest birds fly this game. The newest is the first out of the loft.
function newFlock() {
  const birds = state.loft.birds.slice(0, N.CHECKERS).map(b => ({ id: b.id, name: b.name, who: b.who }));
  const stacks = Array.from({ length: 25 }, () => []);
  for (let k = N.CHECKERS - 1; k >= 0; k--) stacks[1].push(k < birds.length ? k : -1);
  return { birds, stacks, home: [] };
}
function plainFlock(s) {
  return { birds: [], stacks: s.p[0].map(n => new Array(n).fill(-1)), home: new Array(s.off[0]).fill(-1) };
}
const topBird = p => { const stack = flock.stacks[p], k = stack[stack.length - 1]; return k >= 0 ? flock.birds[k] : null; };

/* ───────── Flying ───────── */

const spot = (pl, i, k, n) => { const r = Y.roofOf(pl, i); return Y.slot(G, r.row, r.col, k, n); };

function flight(pl, a, b, band) {
  const f = { pl, x: a.x, y: a.y, a: a.a || 0, h: 6, band };
  sc.flights.push(f);
  const far = Math.hypot(b.x - a.x, b.y - a.y), mid = Y.yardMid(G);
  const qx = (a.x + b.x) / 2, qy = mid + ((a.y + b.y) / 2 - mid) * 0.1;      // the curve bulges into the courtyard
  const ms = 360 + Math.min(1, far / (G.W * 0.8)) * 380;
  Snd.wings(ms / 1000);
  return tween(ms, t => {
    const e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2, u = 1 - e;
    f.x = u * u * a.x + 2 * u * e * qx + e * e * b.x;
    f.y = u * u * a.y + 2 * u * e * qy + e * e * b.y;
    const dx = 2 * u * (qx - a.x) + 2 * e * (b.x - qx), dy = 2 * u * (qy - a.y) + 2 * e * (b.y - qy);
    if (dx || dy) f.a = Math.atan2(-dx, dy);
    f.h = 6 + Math.sin(Math.PI * e) * 24;
  }).then(() => { const k = sc.flights.indexOf(f); if (k >= 0) sc.flights.splice(k, 1); });
}

async function moveBird(pl, step) {
  const n = view.p[pl][step.from], a = spot(pl, step.from, n - 1, n), mine = pl === 0;
  view.p[pl][step.from]--;
  const flying = mine ? (flock.stacks[step.from].pop() ?? -1) : -1;
  const b = step.to === N.OFF ? Y.hole(G, pl, view.off[pl]) : spot(pl, step.to, view.p[pl][step.to], view.p[pl][step.to] + 1);
  const run = epoch;
  await flight(pl, a, b, mine ? bandOf(flying) : null);
  if (run !== epoch) return;
  if (step.to === N.OFF) { view.off[pl]++; if (mine) flock.home.push(flying); Snd.box(); }
  else { view.p[pl][step.to]++; if (mine) flock.stacks[step.to].push(flying); Snd.tin(pl); }
  paint();
}

async function rollDice(pl, [a, b]) {
  const shown = a === b ? [a, a, a, a] : [a, b];
  sc.call = null;
  sc.dice = { pl, values: shown.map(() => d6()), used: [], lift: 1, spin: 0 };
  Snd.dice();
  let beat = -1;
  await tween(620, t => {
    const now = Math.floor(t * 7);
    if (now !== beat) { beat = now; sc.dice.values = shown.map(() => d6()); }
    sc.dice.lift = 1 - t; sc.dice.spin = (1 - t) * 4.5;
  });
  sc.dice.values = shown; sc.dice.lift = 0; sc.dice.spin = 0;
  sc.call = { name: callOf(a, b), pips: `${Math.max(a, b)} · ${Math.min(a, b)}` };
  paint();
}

/* ───────── Your turn ───────── */

async function yourRoll(kept) {
  if (phase !== 'roll') return;
  phase = 'busy'; skip = false; buttons();
  const run = epoch, [a, b] = kept || [d6(), d6()];
  keep('you', [a, b]);                                        // the dice stay as they fell, even if the window is closed now
  await rollDice(0, [a, b]);
  if (run !== epoch) return;
  if (!rec.roll) rec.roll = callOf(a, b);
  const d = N.demand(S, 0, a, b), allow = N.headAllowance(S, 0, a, b);
  T = { a, b, dice: N.diceFor(a, b), rolled: N.diceFor(a, b), headLeft: allow, two: allow === 2, need: d.need, mustUse: d.mustUse,
    played: 0, headOpen: false, headUsed: false };
  undo = [];
  if (!d.need) {
    rec.youStuck = true;
    tell(`${callOf(a, b)}: ${a} and ${b}. No bird of yours can use this roll, so the turn passes.`);
    Snd.no(); paint();
    await wait(1900);
    if (run !== epoch) return;
    return endYourTurn();
  }
  phase = 'move';
  refresh();
  T.headOpen = legal.some(s => s.from === 1);
  tell(`${callOf(a, b)}: ${a} and ${b}. Pick a bird on a roof with a lit chimney.` + (d.mustUse ? ` Only the ${d.mustUse} can be played.` : ''));
}

function refresh() {
  legal = N.legalSteps(S, 0, T.dice, T.headLeft, T.need, T.mustUse);
  sel = 0; chains = []; sc.targets = [];
  sc.dice.used = usedFlags();
  paint(); buttons(); labels();
}

function usedFlags() {
  const left = T.dice.slice();
  return T.rolled.map(v => { const k = left.indexOf(v); if (k < 0) return true; left.splice(k, 1); return false; }).reverse();
}

// Every roof the chosen bird can reach this turn, by one die or by several in a row.
function chainsFrom(p) {
  const best = new Map();
  const go = (st, at, dice, hl, need, must, path) => {
    for (const s of N.legalSteps(st, 0, dice, hl, need, must)) {
      if (s.from !== at) continue;
      const steps = path.concat([s]);
      if (!best.has(s.to) || best.get(s.to).length > steps.length) best.set(s.to, steps);
      if (s.to === N.OFF) continue;
      const k = dice.indexOf(s.die);
      go(N.step(st, 0, s.from, s.to), s.to, dice.slice(0, k).concat(dice.slice(k + 1)), hl - (s.from === 1 ? 1 : 0), need - 1, 0, steps);
    }
  };
  go(S, p, T.dice, T.headLeft, T.need, T.mustUse, []);
  return [...best].map(([to, steps]) => ({ to, steps }));
}

function select(p) {
  sel = p; chains = p ? chainsFrom(p) : [];
  sc.targets = chains.map(c => ({ i: c.to, off: c.to === N.OFF, label: c.steps.map(s => s.die).join('+'), faint: c.steps.length > 1 }));
  if (p) {
    const bird = topBird(p);
    tell(bird ? `${bird.name} is up, from roof ${p}. The shadows show where it can land: click one.`
      : `Bird on roof ${p}. Its shadow shows where it can land: click one.`);
  } else tell('Pick a bird on a roof with a lit chimney.');
  paint(); labels();
}

function onRoof(p) {
  Snd.wake();
  if (phase === 'hers') { skip = true; return; }
  if (phase !== 'move') return;
  const chain = sel && chains.find(c => c.to === p);
  if (chain) return playChain(chain);
  if (p !== N.OFF && legal.some(s => s.from === p)) return select(p === sel ? 0 : p);
  sel = 0; chains = []; sc.targets = [];
  const name = NB[who].name;
  if (p === N.OFF) tell(N.allHome(S, 0) ? 'Pick a bird first, then its place in the pigeonholes.' : 'Birds come in only when all fifteen are on your last six roofs.');
  else if (S.p[0][p]) tell(p === 1 && T.headLeft <= 0 ? 'Only one bird leaves the loft each turn. The hatch is shut.' : 'That bird has no roof to land on with this roll.');
  else if (N.taken(S, 0, p)) tell(`That roof is ${name}'s. A bird will not land among a rival flock.`);
  else tell('Pick one of your birds first: look for the lit chimneys.');
  Snd.no(); paint(); labels();
}

async function playChain(chain) {
  phase = 'busy'; sel = 0; sc.targets = []; buttons();
  const run = epoch;
  for (const s of chain.steps) {
    undo.push({ S: N.clone(S), T: JSON.parse(JSON.stringify(T)), land: rec.land.slice(),
      stacks: flock.stacks.map(stack => stack.slice()), home: flock.home.slice() });
    S = N.step(S, 0, s.from, s.to);
    T.dice.splice(T.dice.indexOf(s.die), 1);
    if (s.from === 1) { T.headLeft--; T.headUsed = true; if (T.headLeft <= 0) Snd.hatch(); }
    T.need--; T.mustUse = 0; T.played++;
    if (s.to !== N.OFF) rec.land[s.to]++;
    sc.dice.used = usedFlags();
    await moveBird(0, s);
    if (run !== epoch) return;
  }
  if (T.need <= 0) return endYourTurn();
  phase = 'move';
  refresh();
  tell(T.dice.length === 1 ? `Now the ${T.dice[0]}.` : `${T.need} more to play: ${T.dice.join(', ')}.`);
}

function takeBack() {
  if (phase !== 'move' || !undo.length) return;
  const u = undo.pop();
  S = u.S; T = u.T; rec.land = u.land; flock.stacks = u.stacks; flock.home = u.home; view = viewOf(S);
  refresh();
  tell('Taken back. Pick a bird.');
}

function endYourTurn() {
  if (T.played < T.rolled.length) rec.youStuck = rec.youStuck || T.played === 0;
  if (T.headOpen && !T.headUsed) { if (++rec.idle >= 3) { rec.lazy = true; rec.idle = 0; } } else if (T.headUsed) rec.idle = 0;
  const w = N.wall(S, 0);                                     // a new or longer wall of yours is worth a remark, once
  if (w >= 4 && w > rec.wallSeen) rec.youWall = w;
  rec.wallSeen = w >= 4 ? Math.max(rec.wallSeen, w) : 0;
  S = N.clone(S); S.turns[0]++;
  sel = 0; legal = []; chains = []; sc.targets = [];
  if (S.off[0] === N.CHECKERS) return ending();
  return herTurn();
}

/* ───────── The neighbour's turn ───────── */

const arrivals = (before, after) => { const out = []; for (let i = 1; i <= 24; i++) if (after.p[1][i] > before.p[1][i]) out.push(i); return out; };
const modelAnswers = () => state.voice.wanted && state.voice.status === 'ready';

// The handkerchiefs: the moves the neighbour chooses from, and afterwards which one was chosen and by whom.
function hang(options, picked, count, reply) {
  const list = $('hankies'), name = NB[who].name;
  list.innerHTML = '';
  let text = '';
  if (options.length) {
    const some = `${options.length} of ${count} legal ${count === 1 ? 'move' : 'moves'}`;
    const one = count === 1 ? 'one legal move' : `one move worth making, out of ${count} legal ones`;
    if (picked == null) text = options.length === 1 ? `${name} has ${one}.` : `${name} is offered ${some}.`;
    else {
      const L = LETTERS[picked], byModel = reply.by.pick === 'model', lineByModel = reply.by.say === 'model';
      const why = state.voice.wanted && reply.why && reply.why.length < 60 ? ` (${reply.why})` : '';
      if (options.length === 1) text = `${name} had ${one}.` + (lineByModel ? ` ${reply.model || 'The model'} wrote the line.` : '');
      else text = `${name} was offered ${some}. `
        + (byModel ? `${reply.model} chose ${L} in ${(reply.ms / 1000).toFixed(1)} s` : `The yard's rules chose ${L}${why}`)
        + (lineByModel ? (byModel ? ' and wrote the line.' : ". The line is the model's.") : (byModel ? "; the line is from the yard's book." : '.'));
    }
  }
  $('offered').textContent = text;
  options.forEach((o, k) => {
    const li = document.createElement('li');
    li.className = 'hanky ' + (picked == null ? 'waiting' : k === picked ? 'chosen' : 'refused');
    li.tabIndex = 0;
    const notes = yardWords(o.notes, 'you');
    li.innerHTML = '<i class="peg"></i><b></b><span class="mv"></span><span class="nt"></span>';
    li.querySelector('b').textContent = LETTERS[k];
    li.querySelector('.mv').textContent = o.moves;
    li.querySelector('.nt').textContent = notes;
    li.setAttribute('aria-label', `Option ${LETTERS[k]}${k === picked ? ', chosen' : ''}: ${o.moves}. ${notes}`);
    const show = on => {                                      // point at a handkerchief to see on the roofs where those birds went
      if (phase === 'busy' || phase === 'hers') return;
      sc.targets = on ? o.lands.map(i => ({ pl: 1, i })) : []; sc.letters = on ? letterTags([o], k) : []; paint();
    };
    li.addEventListener('mouseenter', () => show(true)); li.addEventListener('mouseleave', () => show(false));
    li.addEventListener('focus', () => show(true)); li.addEventListener('blur', () => show(false));
    list.appendChild(li);
  });
}

function letterTags(options, first) {
  const out = [];
  options.forEach((o, k) => o.lands.forEach(i => {
    const n = view.p[1][i], s = spot(1, i, n, n + 1), idx = (first || 0) + k;
    out.push({ x: s.x + (idx - 1.5) * (G.compact ? 8 : 15), y: s.y + (G.compact ? 18 : 24), text: LETTERS[idx] });
  }));
  return out;
}

// While the model chooses, one of the neighbour's birds circles the courtyard.
function circle(run) {
  if (still) return { stop() {} };
  const f = { pl: 1, x: 0, y: 0, a: 0, h: 30 }, t0 = performance.now();
  let on = true;
  sc.flights.push(f);
  const tick = now => {
    if (!on || run !== epoch) return;
    const th = Math.PI / 2 + (now - t0) / 1000 * 2.3, rx = G.W * 0.2, ry = G.yardH * 0.62;
    f.x = G.W / 2 + rx * Math.cos(th); f.y = Y.yardMid(G) - ry * Math.sin(th);
    f.a = Math.atan2(rx * Math.sin(th), -ry * Math.cos(th));
    f.h = 30 + Math.sin(th * 2) * 4;
    paint();
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  return { stop() { on = false; const k = sc.flights.indexOf(f); if (k >= 0) sc.flights.splice(k, 1); paint(); } };
}

// Ask who chooses: the model if it answers in time, the yard's own rules if not. Never an answer outside the options.
async function askChoice(options, fallback, a, b) {
  const r = await ask('choose', {
    who, game: gameId, roll: [a, b], fallback,
    options: options.map(o => ({ moves: o.moves, notes: yardWords(o.notes, 'the player'), moment: o.moment, n: o.facts.n, head: o.facts.head, call: o.facts.call })),
    facts: { pips: N.pips(S, 1), yourPips: N.pips(S, 0), loft: S.p[1][1], home: S.off[1], yourHome: S.off[0], youStuck: rec.youStuck },
  }, (state.voice.deadline + 5) * 1000);
  if (r && r.ok && Number.isInteger(r.pick) && r.pick >= 0 && r.pick < options.length && r.by) return r;
  return { pick: fallback, say: '', by: { pick: 'rules', say: 'none' }, ms: 0, model: '', why: 'the yard did not answer' };
}

async function herTurn(kept) {
  const run = epoch, nb = NB[who];
  phase = 'hers'; skip = false; herHatch = S.p[1][1] ? 1 : 0; buttons(); keep('hers');
  $('neighbour').classList.add('thinking');
  tell(`${nb.name} rolls.`);
  const [a, b] = kept || [d6(), d6()], call = callOf(a, b);
  await rollDice(1, [a, b]);
  if (run !== epoch) return;
  const before = S, { options, count, fallback } = offer(S, who, a, b, state.prefs.game);
  for (const o of options) {
    o.lands = arrivals(before, o.state);
    o.moves = movesText(o);
    o.moment = momentOf(o, rec, a, b);
    o.facts = { n: o.moment === 'youWall' ? rec.youWall : N.wall(o.state, 1), head: o.state.p[1][1], call };
  }
  const real = options[0].steps.length > 0, many = options.length > 1, asking = real && modelAnswers();
  let circling = null;
  if (real) {
    hang(options, null, count);
    if (many) {                                               // the choices go out over the roofs as lettered shadows
      const seen = new Set();
      sc.targets = [];
      for (const o of options) for (const i of o.lands) if (!seen.has(i)) { seen.add(i); sc.targets.push({ pl: 1, i }); }
      sc.letters = letterTags(options, 0);
      tell(asking ? `${nb.name} is choosing: ${state.voice.model} has the handkerchiefs. The options are lettered on the roofs.`
        : `${nb.name} is choosing. The options are lettered on the roofs. Click the yard to hurry.`);
    } else tell(asking ? `${nb.name} has one move worth making, and ${state.voice.model} is finding the words for it.` : `${nb.name} has one move worth making.`);
    paint();
    if (asking) circling = circle(run);
  } else hang([], null, 0);
  const [reply] = await Promise.all([askChoice(options, fallback, a, b), wait(many ? (asking ? 900 : 1500) : (real ? 600 : 250))]);
  if (circling) circling.stop();
  if (run !== epoch) return;
  const pick = options[reply.pick];
  sc.targets = []; sc.letters = [];
  if (real) { hang(options, reply.pick, count, reply); Snd.peg(); }
  speak(reply.say);
  for (const s of pick.steps) {
    if (s.from === 1) herHatch = Math.max(0, herHatch - 1);
    await moveBird(1, s);
    if (run !== epoch) return;
  }
  S = pick.state; view = viewOf(S); herHatch = 0;
  $('neighbour').classList.remove('thinking');
  if (pick.moment === 'off') rec.firstOff = true;
  if (pick.moment === 'home') rec.firstHome = true;
  rec.youStuck = false; rec.lazy = false; rec.youWall = 0;
  if (S.off[1] === N.CHECKERS) return ending();
  phase = 'roll'; skip = false; keep('you');
  tell(real ? 'Your roll.' : `${nb.name} cannot use ${call}. Your roll.`);
  paint(); buttons(); labels();
}

/* ───────── Endings and the loft ───────── */

function recordOf(won, mars) {
  const hers = new Array(25).fill(false);
  for (let i = 1; i <= 24; i++) hers[i] = S.p[1][N.across(i)] > 0;
  return { who, won, mars, margin: Math.min(1, N.pips(S, won ? 1 : 0) / 140), land: rec.land.slice(), hers, roll: rec.roll || '' };
}

async function ending() {
  const run = epoch, game = gameId, won = S.off[0] === N.CHECKERS, mars = S.off[won ? 1 : 0] === 0, nb = NB[who];
  phase = 'over'; skip = false; sel = 0; legal = []; sc.targets = []; sc.letters = []; sc.dice = null; sc.call = null;
  view = viewOf(S);
  $('neighbour').classList.remove('thinking');
  forget(); buttons(); labels();
  sc.word = mars ? 'MARS' : 'OYN'; sc.wordColor = won ? C.lime : C.pale;
  if (!won) sc.asleep = { pl: 0 };
  Snd.end(won ? (mars ? 'mars' : 'oyn') : (mars ? 'lossMars' : 'loss'));
  const outcome = won
    ? (mars ? `Mars! All fifteen home and not one of ${nb.name}'s in the box: two points.` : 'Oyn! All fifteen of yours are home: one point.')
    : `${nb.name} has all fifteen home` + (mars ? `, and none of yours came in: mars, two points to ${nb.name}.` : `: oyn, one point to ${nb.name}.`);
  tell(outcome + (won ? ' Your flock takes a lap.' : ' Your birds sleep where they stand.'));

  // The last word and the new bird are asked for while the flock flies its lap.
  const told = ask('say', { who, game, moment: won ? (mars ? 'mars' : 'oyn') : (mars ? 'winMars' : 'win') })
    .then(r => { if (run === epoch && r.ok) speak(r.say); });
  const hatched = ask('hatch', { game, bird: recordOf(won, mars) });
  lap(run, won, mars);

  const h = await hatched;
  if (!h.ok || !h.loft) {
    if (run === epoch) tell(`${outcome} The loft could not be written, so this game left no bird.`);
    return;
  }
  state.loft = h.loft;
  if (h.bird) freshBird = h.bird.id;
  showLoft(); showScore();
  if (!h.bird) return;
  if (run === epoch) tell(`${outcome} This game hatched ${h.bird.name}: see your loft below.`);
  await told;
  const named = await ask('name', { id: h.bird.id });           // the model may have a better name than the yard's
  if (!named.ok || !named.loft) return;
  state.loft = named.loft;
  showLoft();
  if (run === epoch && named.bird && named.bird.name !== h.bird.name)
    tell(`${outcome} This game hatched a bird, and ${state.voice.model || 'the model'} named it ${named.bird.name}: see your loft below.`);
}

// The winner's flock circles the yard: once for an oyn, twice for a mars.
async function lap(run, won, mars) {
  const laps = mars ? 2 : 1, birds = [];
  for (let k = 0; k < N.CHECKERS; k++) {
    const f = { pl: won ? 0 : 1, x: 0, y: 0, a: 0, h: 34, band: won ? bandOf(flock.home[k] ?? -1) : null };
    birds.push(f); sc.flights.push(f);
  }
  const cx = G.W / 2, cy = Y.yardMid(G), rx = G.W * 0.4, ry = G.roofD * 0.72 + G.yardH / 2;
  await tween(2600 * laps, t => {
    if (run !== epoch) return;
    const e = t * t * (3 - 2 * t);
    birds.forEach((f, k) => {
      const th = Math.PI * 0.5 + e * Math.PI * 2 * laps - k * 0.21 + Math.sin(k * 2.3) * 0.05;
      const wob = 1 + Math.sin(k * 1.7) * 0.07;
      f.x = cx + rx * wob * Math.cos(th); f.y = cy - ry * wob * Math.sin(th);
      f.a = Math.atan2(rx * Math.sin(th), -ry * Math.cos(th));
    });
    if (won && mars) sc.chalked = { pl: 1, n: Math.min(15, Math.floor(t * 18)) };
    if (!won) { sc.dusk = 0.3 * Math.min(1, t * 2); if (mars) sc.chalked = { pl: 0, n: Math.min(15, Math.floor(t * 18)) }; }
  });
  if (run !== epoch) return;
  for (const f of birds) { const k = sc.flights.indexOf(f); if (k >= 0) sc.flights.splice(k, 1); }
  paint();
}

const prettyDate = text => {
  const d = new Date(text + 'T12:00:00');
  return isNaN(d) ? '' : d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
};

function showLoft() {
  const birds = state.loft.birds, box = $('loft');
  box.innerHTML = '';
  $('loftNote').textContent = birds.length
    ? `${birds.length} ${birds.length === 1 ? 'bird' : 'birds'}, one for every game you have finished. Each is drawn from the record of its game, so no two are alike.`
    : 'Your loft is empty. Every game you finish, won or lost, leaves one bird here, drawn from the record of that game. No two games leave the same bird.';
  birds.slice(0, birdsShown).forEach((b, k) => {
    const fig = document.createElement('figure'), c = document.createElement('canvas'), name = (NB[b.who] || {}).name || 'a neighbour';
    c.width = 440; c.height = 340;
    Y.hatchling(c.getContext('2d'), 440, 340, b);
    c.setAttribute('role', 'img');
    c.setAttribute('aria-label', `${b.name}, a pigeon hatched from a game ${b.won ? 'won' : 'lost'} against ${name}`);
    const cap = document.createElement('figcaption');
    cap.innerHTML = '<b></b><span></span><span class="band"></span>';
    cap.children[0].textContent = b.name;
    cap.children[1].textContent = `${b.won ? 'Won' : 'Lost'} against ${name}, ${b.mars ? 'mars' : 'oyn'}` + (b.by === 'model' ? '. Named by the model' : '');
    cap.children[2].textContent = [b.roll, prettyDate(b.date)].filter(Boolean).join(' · ');
    if (k < N.CHECKERS) { const tag = document.createElement('span'); tag.className = 'flies'; tag.textContent = 'In your flock'; cap.appendChild(tag); }
    if (b.id === freshBird) fig.className = 'new';
    fig.appendChild(c); fig.appendChild(cap); box.appendChild(fig);
  });
  const more = $('moreLoft');
  more.hidden = birds.length <= birdsShown;
  more.textContent = `Show ${Math.min(MORE_BIRDS, birds.length - birdsShown)} older birds`;
}

function showScore() {
  const tally = state.loft.tally, mine = tally[who] || { you: 0, them: 0, games: 0 };
  $('score').textContent = mine.games ? `You ${mine.you} · ${NB[who].name} ${mine.them}` : '';
  const body = $('tally').tBodies[0];
  body.innerHTML = '';
  for (const nb of state.neighbours) {
    const t = tally[nb.key] || { you: 0, them: 0, games: 0 }, tr = document.createElement('tr');
    for (const [text, cls] of [[nb.name, ''], [t.games, 'n'], [t.you, 'n'], [t.them, 'n']]) {
      const td = document.createElement('td');
      td.textContent = text; if (cls) td.className = cls;
      tr.appendChild(td);
    }
    body.appendChild(tr);
  }
}

/* ───────── A game kept across closing the window ───────── */

function keep(turn, roll) {
  if (QUERY.has('lab')) return;
  try {
    localStorage.setItem(SAVED_GAME, JSON.stringify({ v: 1, id: gameId, who, turn, roll: roll || null, S, rec, flock }));
  } catch (e) { /* no storage: nothing is kept */ }
}
function forget() { try { localStorage.removeItem(SAVED_GAME); } catch (e) { /* nothing to remove */ } }

function clearYard() {
  T = null; legal = []; undo = []; sel = 0; chains = []; skip = false; herHatch = 0;
  sc.flights = []; sc.targets = []; sc.letters = []; sc.dice = null; sc.call = null; sc.word = null; sc.dusk = 0; sc.asleep = null; sc.chalked = null;
  $('hankies').innerHTML = ''; $('offered').textContent = ''; $('talkNote').textContent = '';
  $('neighbour').classList.remove('thinking');
}

// The neighbour's opening words. Until they arrive the sheet shows that something is coming.
function greet(moment, run) {
  $('said').textContent = '…';
  ask('say', { who, game: gameId, moment }).then(r => {
    if (run !== epoch || $('said').textContent !== '…') return;
    if (r.ok) speak(r.say); else $('said').textContent = '';
  });
}

function restore() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(SAVED_GAME) || 'null'); } catch (e) { saved = null; }
  if (QUERY.has('lab') || !soundGame(saved, Object.keys(NB))) return false;
  const run = ++epoch;
  gameId = saved.id; S = saved.S; view = viewOf(S); rec = { ...freshRecord(), ...saved.rec };
  flock = soundFlock(saved.flock, S) ? saved.flock : plainFlock(S);
  clearYard();
  showNeighbour(saved.who);
  greet('back', run);
  phase = 'roll';
  paint(); buttons(); labels();
  if (saved.turn === 'hers') { tell('Your game is back where you left it.'); herTurn(); }
  else if (saved.roll) yourRoll(saved.roll);
  else tell('Your game is back where you left it. Your roll.');
  return true;
}

function newGame() {
  const run = ++epoch;
  gameId = newId();
  S = N.newGame(); view = viewOf(S); rec = freshRecord(); flock = newFlock();
  clearYard();
  phase = 'roll';
  greet('start', run);
  tell('Your flock is in the loft on roof 1, top right. Roll to let the first bird out.');
  forget();
  paint(); buttons(); labels();
}

/* ───────── The neighbours, seen from above: a hat, shoulders, two hands and what is on the table ───────── */

function portrait(key) {
  const P = C.plum, L = C.lime;
  const hands = `<ellipse class="hand l" cx="56" cy="80" rx="8" ry="5.5" fill="${L}" stroke="${P}" stroke-width="1.5"/>`
    + `<ellipse class="hand r" cx="96" cy="80" rx="8" ry="5.5" fill="${L}" stroke="${P}" stroke-width="1.5"/>`;
  const table = `<rect x="24" y="72" width="118" height="44" fill="${C.limeDim}" stroke="${P}" stroke-width="1.5"/>`;
  let body = '';
  if (key === 'tamar') {
    body = `<ellipse cx="76" cy="54" rx="35" ry="17" fill="${P}"/>` + table
      + `<path d="M66 31 L76 20 L86 31 Z" fill="${C.ring.tamar}" stroke="${P}" stroke-width="1.5"/>`
      + `<circle cx="76" cy="48" r="20" fill="${C.ring.tamar}" stroke="${P}" stroke-width="1.5"/>`
      + [[68, 40], [82, 38], [76, 49], [64, 52], [88, 51], [72, 60], [84, 61]].map(d => `<circle cx="${d[0]}" cy="${d[1]}" r="2.3" fill="${L}"/>`).join('')
      + `<circle cx="122" cy="95" r="13" fill="${L}" stroke="${P}" stroke-width="1.5"/>`
      + [[116, 90, 121, 97], [124, 88, 122, 96], [128, 94, 121, 99], [117, 100, 125, 99]].map(d => `<path d="M${d[0]} ${d[1]} L${d[2]} ${d[3]}" stroke="${C.red}" stroke-width="2.6"/>`).join('')
      + hands;
  } else if (key === 'rashid') {
    body = `<path d="M12 22 V116" stroke="${P}" stroke-width="3"/><path d="M3 34 H21" stroke="${P}" stroke-width="3"/>`
      + `<path d="M12 16 V40 M12 94 V120" stroke="${P}" stroke-width="7"/><ellipse cx="12" cy="68" rx="4" ry="7" fill="${C.red}" stroke="${P}"/>`
      + `<ellipse cx="76" cy="54" rx="35" ry="17" fill="${C.ring.rashid}" stroke="${P}" stroke-width="1.5"/>` + table
      + `<ellipse cx="76" cy="64" rx="14" ry="6" fill="${P}"/>`
      + `<ellipse cx="76" cy="48" rx="20" ry="18" fill="${C.plumSoft}" stroke="${P}" stroke-width="1.5"/>`
      + `<circle cx="76" cy="46" r="2.4" fill="${P}"/>`
      + `<ellipse cx="128" cy="60" rx="9" ry="4.5" transform="rotate(-28 128 60)" fill="${C.red}" stroke="${P}" stroke-width="1.5"/>`
      + hands;
  } else {
    body = `<ellipse cx="76" cy="54" rx="35" ry="17" fill="${L}" stroke="${P}" stroke-width="1.5"/>` + table
      + `<circle cx="76" cy="48" r="23" fill="${C.ring.ashot}" stroke="${P}" stroke-width="1.5"/>`
      + `<circle cx="76" cy="48" r="11.5" fill="${Y.tone(C.ring.ashot, -0.07)}" stroke="${P}" stroke-width="2.5"/>`
      + `<rect x="100" y="84" width="17" height="24" fill="${L}" stroke="${P}" stroke-width="1.5"/><rect x="117" y="84" width="17" height="24" fill="${L}" stroke="${P}" stroke-width="1.5"/>`
      + [89, 94, 99].map(y => `<path d="M103 ${y} H114 M120 ${y} H131" stroke="${P}" stroke-width="1"/>`).join('')
      + `<circle cx="44" cy="100" r="11" fill="${L}" stroke="${P}" stroke-width="1.5"/>`
      + [[40, 97], [47, 96], [44, 103], [50, 102], [39, 104]].map(d => `<circle cx="${d[0]}" cy="${d[1]}" r="2.8" fill="${C.plumSoft}"/>`).join('')
      + hands;
  }
  return `<svg viewBox="0 0 150 124" role="img" aria-label="${NB[key].name}, seen from above at the table">`
    + `<g class="sh" transform="translate(4 5)">${body}</g>${body}</svg>`;
}

function showNeighbour(key) {
  who = key;
  const nb = NB[key];
  $('neighbour').innerHTML = portrait(key);
  $('who').textContent = nb.name;
  $('temper').textContent = `${nb.table}. ${nb.temper}`;
  $('wordsLabel').textContent = `Say something to ${nb.name}`;
  for (const b of document.querySelectorAll('[data-who]')) b.setAttribute('aria-pressed', String(b.dataset.who === key));
  showScore(); showSettings();
}

function setNeighbour(key) {
  showNeighbour(key);
  state.prefs.neighbour = key;
  ask('prefs', { neighbour: key });
  newGame();
}

/* ───────── Settings, talking, and leaving a game ───────── */

function showSettings() {
  const v = state.voice, p = state.prefs, name = NB[who].name, rules = `the yard's own rules pick ${name}'s move`;
  $('sound').setAttribute('aria-pressed', String(p.sound));
  $('sound').textContent = p.sound ? 'Sound: on' : 'Sound: off';
  $('model').setAttribute('aria-pressed', String(p.model));
  $('model').textContent = p.model ? 'A model plays the neighbour: on' : 'A model plays the neighbour: off';
  const pick = $('modelName');
  pick.innerHTML = '';
  for (const m of v.models.length ? v.models : ['']) {
    const o = document.createElement('option');
    o.value = m; o.textContent = m || 'none found'; o.selected = m === v.model;
    pick.appendChild(o);
  }
  pick.disabled = !p.model || !v.models.length || v.status === 'starting';
  $('game').value = p.game;
  $('modelNote').textContent = {
    rules: `The model is off: ${rules}, and the lines come from the yard's book.`,
    starting: `Waking the model. Until it answers, ${rules}.`,
    ready: `${v.model} picks ${name}'s move from the handkerchiefs and writes the lines. If it takes longer than ${v.deadline} seconds, ${rules} for that turn.`,
  }[v.status] || `${v.detail || 'The model cannot be reached.'} Until it answers, ${rules}.`;
  buttons();
}

async function setPrefs(changes) {
  Object.assign(state.prefs, changes);
  const r = await ask('prefs', changes);
  if (r.ok) { state.prefs = r.prefs; state.voice = r.voice; }
  Snd.on = state.prefs.sound;
  showSettings();
}

async function talk(e) {
  e.preventDefault();
  const box = $('words'), message = box.value.trim(), run = epoch;
  if (!message || box.disabled) return;
  $('send').disabled = true;
  $('talkNote').textContent = `${NB[who].name} is thinking of an answer.`;
  const r = await ask('chat', { who, game: gameId, message,
    facts: { home: S.off[1], yourHome: S.off[0], pips: N.pips(S, 1), yourPips: N.pips(S, 0), wall: N.wall(S, 1), yourWall: N.wall(S, 0) } });
  buttons();
  if (run !== epoch) { $('talkNote').textContent = ''; return; }
  if (r.ok) { box.value = ''; $('talkNote').textContent = `You said: ${message}`; speak(r.say); }
  else $('talkNote').textContent = r.error || 'No answer.';
}

// A game under way is not thrown away by one stray click: the button asks, and a second click means it.
function leaving(button, go) {
  if (!underWay() || armed === button) { disarm(); return go(); }
  disarm();
  armed = button;
  button.dataset.label = button.textContent;
  button.textContent = 'Leave this game?';
  button.classList.add('armed');
  button.timer = setTimeout(disarm, 4500);
}
function disarm() {
  if (!armed) return;
  clearTimeout(armed.timer);
  armed.textContent = armed.dataset.label;
  armed.classList.remove('armed');
  armed = null;
}

function wire() {
  $('roll').addEventListener('click', () => { Snd.wake(); yourRoll(); });
  $('undo').addEventListener('click', takeBack);
  $('new').addEventListener('click', e => leaving(e.currentTarget, newGame));
  $('board').addEventListener('click', () => { if (phase === 'hers') skip = true; });
  $('talk').addEventListener('submit', talk);
  const row = $('whoRow');
  for (const nb of state.neighbours) {
    const b = document.createElement('button');
    b.type = 'button'; b.dataset.who = nb.key; b.textContent = nb.name;
    b.addEventListener('click', () => { if (nb.key !== who || !underWay()) leaving(b, () => setNeighbour(nb.key)); });
    row.appendChild(b);
  }
  $('sound').addEventListener('click', async () => { await setPrefs({ sound: !state.prefs.sound }); Snd.wake(); Snd.says(); });
  $('model').addEventListener('click', () => setPrefs({ model: !state.prefs.model }));
  $('modelName').addEventListener('change', e => { if (e.target.value) setPrefs({ model_name: e.target.value }); });
  $('game').addEventListener('change', e => setPrefs({ game: e.target.value }));
  $('moreLoft').addEventListener('click', () => { birdsShown += MORE_BIRDS; showLoft(); });
  const calls = $('calls');
  for (let a = 6; a >= 1; a--) for (let b = a; b >= 1; b--) {
    const li = document.createElement('li'), pips = document.createElement('b');
    pips.textContent = `${a}·${b}`;
    li.appendChild(pips); li.appendChild(document.createTextNode(' ' + CALLS[a * 10 + b]));
    calls.appendChild(li);
  }
}

let line = null, searching = false;   // the stream, and whether the game is being looked for because the stream was cut
function listen() {
  const stream = line = new EventSource('/api/events?k=' + encodeURIComponent(KEY));
  stream.addEventListener('voice', e => { try { state.voice = JSON.parse(e.data); showSettings(); } catch (err) { /* a damaged message is skipped */ } });
  stream.addEventListener('bye', () => {
    hangUp();
    tell('The Pigeon Yard has stopped. You can close this window.');
    setTimeout(() => window.close(), 600);                    // the game's own window may close itself; a browser tab usually may not
  });
  stream.addEventListener('error', () => { if (stream === line) missing(); });
}
function hangUp() { if (line) line.close(); line = null; }

/** The stream is cut when the game is stopped, but also when the computer goes to sleep. Then the game is still there
 *  afterwards: look for it until it answers. The board is in this page, so it goes on where it was. */
async function missing() {
  hangUp();
  if (searching) return;
  searching = true;
  for (let tries = 1; ; tries++) {
    try {
      const reply = await fetch('/api/state', { headers: { 'X-Yard-Key': KEY } });
      if (reply.status === 403) return staleKey();
      state.voice = (await reply.json()).voice;
      break;
    } catch (e) { /* it does not answer yet */ }
    await new Promise(done => setTimeout(done, Math.min(5000, 700 * tries)));
  }
  searching = false;
  showSettings();
  listen();
}
// A window that is closed or reloaded says goodbye. One that goes without a word is waited for.
addEventListener('pagehide', () => {
  fetch('/api/goodbye', { method: 'POST', keepalive: true, headers: { 'X-Yard-Key': KEY } }).catch(() => {});
});
addEventListener('pageshow', e => { if (e.persisted) missing(); });

/* ───────── Start ───────── */

async function start() {
  cv = $('cv');
  buildHits();
  const s = await ask('state');
  if (!s || !s.neighbours) { tell('The Pigeon Yard could not start: the game behind this page is not answering. Start it again with: python -m long_nardi.main'); return; }
  state = s;
  try { sessionStorage.removeItem(RELOADED); } catch (e) { /* no storage */ }
  for (const nb of state.neighbours) NB[nb.key] = nb;
  Snd.on = state.prefs.sound;
  S = N.newGame(); view = viewOf(S); rec = freshRecord(); flock = newFlock();
  wire();
  fit();
  new ResizeObserver(fit).observe($('board'));
  listen();
  showNeighbour(NB[state.prefs.neighbour] ? state.prefs.neighbour : 'tamar');
  showLoft();
  if (!restore()) newGame();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(paint);
  if (QUERY.has('lab')) lab();
}

// For trying the yard out, behind ?lab in the address: put a game one move from its end. Nothing is kept in the browser.
function lab() {
  self.lab = {
    near(kind) {
      newGame();
      const lay = (pl, spots, off) => { S.p[pl].fill(0); for (const i in spots) S.p[pl][+i] = spots[i]; S.off[pl] = off; };
      if (kind === 'loss') { lay(0, { 16: 2, 19: 3, 21: 4, 23: 3 }, 3); lay(1, { 24: 1 }, 14); }
      else if (kind === 'mars') { lay(0, { 24: 1 }, 14); lay(1, { 8: 2, 11: 3, 14: 2, 17: 3, 20: 3, 22: 2 }, 0); }
      else { lay(0, { 24: 1 }, 14); lay(1, { 20: 3, 22: 4, 24: 3 }, 5); }
      S.turns = [30, 30];
      for (let i = 2; i <= 24; i++) rec.land[i] = Math.floor(Math.random() * Math.random() * 9);
      rec.roll = kind === 'mars' ? 'Du-shesh' : 'Shesh-besh';
      const old = flock; flock = plainFlock(S); flock.birds = old.birds;
      flock.stacks.forEach(stack => stack.forEach((_, k) => { stack[k] = k < flock.birds.length ? k : -1; }));
      view = viewOf(S);
      paint(); labels();
      return kind === 'loss' ? herTurn([6, 5]) : yourRoll([6, 5]);
    },
    look: () => ({ phase, who, S, gameId, status: $('status').textContent, said: $('said').textContent, offered: $('offered').textContent }),
  };
}

start();
