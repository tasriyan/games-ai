/* Nine Moons: the page.
   Draws the board and the Moon, takes the player's moves, asks morris.js for hers, and tells the
   server which moments are worth a remark. Her words come back over the event stream. */

import * as M from './morris.js';
import { FULL, moonAt, nightDate, nightKey, phasePath, skillFor, styleFor, tonight, witsFor } from './sky.js';
import { afterMoon, afterSun, factsOf, judge, look, newMemo } from './moments.js';
import { Snd } from './sound.js';

const { SUN, MOON } = M;
const NS = 'http://www.w3.org/2000/svg';
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const STAR = 'M0,-8L1.7,-1.7 8,0 1.7,1.7 0,8 -1.7,1.7 -8,0 -1.7,-1.7Z';
const KEY = document.querySelector('meta[name="moon-key"]').content;
const SAVED_GAME = 'nine-moons:game';
const RELOADED = 'nine-moons:reloaded';

function rng(seed) {
  return function () {
    seed = seed + 0x6D2B79F5 | 0;
    let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

// What the server keeps, and what the player has chosen on this page.
const state = {
  night: tonight(),                                   // the night being played, "2026-12-20"
  prefs: { sound: false, flying: true, model: true },
  almanac: { nights: {}, totals: { sun: 0, moon: 0, draw: 0, red: 0 } },
  moons: [],                                          // the twelve moons, January first: { name, temper }
  voice: { wanted: false, status: 'builtin', detail: '', provider: '', model: '' },
  shown: null,                                        // the month the almanac is showing: { year, month }
  asking: null                                        // a night waiting for "leave this game?" to be answered
};

/* ───────── Talking to the server ───────── */

async function ask(method, action, body) {
  try {
    const reply = await fetch('/api/' + action, {
      method,
      headers: { 'X-Moon-Key': KEY, ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined
    });
    if (reply.status === 403) staleKey();
    return await reply.json();
  } catch (e) {
    return { ok: false, error: 'The game is not answering. If its console window was closed, start it again.' };
  }
}
const post = (action, body) => ask('POST', action, body || {});
/** The game was restarted while this window stayed open, so the page holds an old key. Load the page
 *  again, once, to get the new one; the game on the board is kept in the browser and comes back. */
function staleKey() {
  try {
    if (sessionStorage.getItem(RELOADED)) return;
    sessionStorage.setItem(RELOADED, '1');
  } catch (e) { return; }
  location.reload();
}

/* ───────── The board ───────── */

const C = 290, HALF = [165, 110, 55];
const OFF = [[-1, -1], [0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0]];
const XY = [];
for (let r = 0; r < 3; r++) for (let p = 0; p < 8; p++) XY.push([C + OFF[p][0] * HALF[r], C + OFF[p][1] * HALF[r]]);
const SQUARE = ['Outer square', 'Middle square', 'Inner square'];
const PLACE = ['top left', 'top', 'top right', 'right', 'bottom right', 'bottom', 'bottom left', 'left'];
const STACK_X = { [SUN]: 88, [MOON]: 492 };
const HER_PHASES = [.12, .22, .34, .46, .58, .7, .82, .92, 1];   // each of her nine moons shows a different phase

const SUN_SHAPE = (function () {
  const pts = [];
  for (let i = 0; i < 24; i++) {
    const a = i * Math.PI / 12 - Math.PI / 2, R = i % 2 ? 12.5 : 19.5;
    pts.push((Math.cos(a) * R).toFixed(1) + ',' + (Math.sin(a) * R).toFixed(1));
  }
  return `<circle class="flare" r="27" fill="#0a0f2e" filter="url(#glow)"/><polygon class="rays" points="${pts.join(' ')}"/><circle class="disc" r="10.5"/><circle class="ring" r="6.6"/>`;
})();
const moonShape = f => `<circle class="flare" r="27" fill="#e0683a" filter="url(#glow)"/><circle class="disc" r="15"/><path class="lit" d="${phasePath(12.5, f)}"/>`;

function drawFixedParts() {
  let pts = '', marks = '', hits = '';
  XY.forEach(([x, y], i) => {
    pts += `<circle cx="${x}" cy="${y}" r="4.4" fill="#14297a" stroke="#e2b55a" stroke-width="1.6"/>`;
    marks += `<circle class="mark" data-i="${i}" cx="${x}" cy="${y}" r="24"/>`;
    hits += `<circle class="hit" data-i="${i}" cx="${x}" cy="${y}" r="24" role="button" tabindex="0"/>`;
  });
  $('points').innerHTML = pts; $('marks').innerHTML = marks; $('hits').innerHTML = hits;
  $('rose').innerHTML = `<path d="${STAR}" transform="scale(1.8)" fill="#e2b55a"/><path d="${STAR}" transform="rotate(45) scale(1.1)" fill="#e2b55a"/><circle r="3" fill="#d2452f"/>`;

  // The sun that rises behind the board at daybreak.
  const rays = [];
  for (let i = 0; i < 48; i++) {
    const a = i * Math.PI / 24, R = i % 2 ? 228 : 300;
    rays.push((290 + Math.cos(a) * R).toFixed(0) + ',' + (620 + Math.sin(a) * R).toFixed(0));
  }
  $('dawn').innerHTML = `<polygon points="${rays.join(' ')}" fill="url(#leaf)" opacity=".6"/><circle cx="290" cy="620" r="214" fill="#fbe39a"/>`;

  function scatter(seed, n, w, h, keepOut) {
    const R = rng(seed);
    let out = '';
    for (let i = 0; i < n; i++) {
      const x = 30 + R() * (w - 60), y = 30 + R() * (h - 60), big = R() < .16, size = R(), op = (.45 + R() * .5).toFixed(2);
      if (keepOut(x, y)) continue;
      out += big
        ? `<path d="${STAR}" transform="translate(${x.toFixed(0)},${y.toFixed(0)}) scale(${(.35 + size * .6).toFixed(2)})" opacity="${op}"/>`
        : `<circle cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${(.6 + size * 1.1).toFixed(1)}" opacity="${op}"/>`;
    }
    return out;
  }
  const onBoard = (x, y) => (x > 108 && x < 472 && y > 108 && y < 472) || (x > 180 && x < 400 && y < 108) || ((x < 112 || x > 468) && y > 190 && y < 410);
  const onMoon = (x, y) => Math.hypot(x - 190, y - 146) < 104 || (y > 30 && y < 52) || (y > 256 && y < 440) || (y > 444 && y < 560);
  $('stars').innerHTML = scatter(11, 110, 580, 580, onBoard);
  $('stars2').innerHTML = scatter(23, 260, 580, 580, (x, y) => (x > 108 && x < 472 && y > 108 && y < 472) || (x > 140 && x < 440 && y > 52 && y < 108));
  $('mstars').innerHTML = scatter(17, 60, 380, 580, onMoon);
  $('mstars2').innerHTML = scatter(31, 150, 380, 580, onMoon);
}

// The game on the page: the rules' state, plus which drawn piece stands where.
const G = { id: '', st: null, at: [], stack: null, sel: -1, pending: null, mode: 'sun', gen: 0, seen: {}, memo: newMemo(), result: null, idle: 0, heard: 0 };

function put(piece, x, y, scale) { piece.el.style.transform = `translate(${x}px,${y}px) scale(${scale})`; }
function makePiece(side, k) {
  const el = document.createElementNS(NS, 'g');
  el.setAttribute('class', 'piece ' + (side === SUN ? 'sun' : 'moon'));
  el.innerHTML = side === SUN ? SUN_SHAPE : moonShape(HER_PHASES[k % 9]);
  $('pieces').appendChild(el);
  return { el, side };
}
/** Draw a position from scratch: pieces on their points, the rest stacked in hand at the sides. */
function layout(st) {
  $('pieces').innerHTML = ''; $('beams').innerHTML = '';
  G.at = new Array(24).fill(null); G.stack = { [SUN]: [], [MOON]: [] };
  const made = { [SUN]: 0, [MOON]: 0 };
  for (let i = 0; i < 24; i++) if (st.board[i]) { const p = makePiece(st.board[i], made[st.board[i]]++); G.at[i] = p; put(p, XY[i][0], XY[i][1], 1); }
  for (const side of [SUN, MOON]) for (let k = 0; k < st.hand[side]; k++) {
    const p = makePiece(side, made[side]++); G.stack[side].push(p); put(p, STACK_X[side], 210 + k * 20, .5);
  }
}
function showStep(side, from, to) {
  const piece = from < 0 ? G.stack[side].pop() : G.at[from];
  if (from >= 0) G.at[from] = null;
  G.at[to] = piece;
  $('pieces').appendChild(piece.el);          // on top while it travels
  put(piece, XY[to][0], XY[to][1], 1);
  Snd.step(side, from < 0);
}
function showBeams(lines, side) {
  for (const m of lines) {
    const [x1, y1] = XY[m[0]], [x2, y2] = XY[m[2]];
    const g = document.createElementNS(NS, 'g');
    const col = side === SUN ? '#fff0b8' : '#dfe8ff';
    g.setAttribute('class', 'beam');
    g.innerHTML = `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="22" opacity=".6" filter="url(#glow)"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="3.5"/>`;
    $('beams').appendChild(g);
    setTimeout(() => g.classList.add('fade'), 1700);
    setTimeout(() => g.remove(), 2500);
  }
  Snd.line(side);
}
function eclipse(piece) {
  piece.el.classList.add('eclipsed');
  Snd.eclipse();
  setTimeout(() => piece.el.remove(), 1400);
}
/** Do something a little later, unless a new game has begun in the meantime. */
const later = (ms, fn) => { const gen = G.gen; setTimeout(() => { if (gen === G.gen) fn(); }, ms); };

/* ───────── Her voice ───────── */

function wrap(text, max) {
  const words = text.split(' ');
  let lines = [], cur = '';
  for (const w of words) { if (cur && (cur + ' ' + w).length > max) { lines.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; }
  if (cur) lines.push(cur);
  if (lines.length === 2) {        // even out a long line over a short one
    let best = lines, gap = Math.abs(lines[0].length - lines[1].length);
    for (let k = 1; k < words.length; k++) {
      const a = words.slice(0, k).join(' '), b = words.slice(k).join(' ');
      if (a.length <= max && b.length <= max && Math.abs(a.length - b.length) < gap) { best = [a, b]; gap = Math.abs(a.length - b.length); }
    }
    lines = best;
  }
  return lines;
}
/** Write on the scroll under her portrait. The scroll grows with the text. */
function drawScroll(text, breath) {
  let lines = wrap(text, 34), step = 23, cls = 'm-say';
  if (lines.length > 4) { lines = wrap(text, 42); step = 19; cls = 'm-say fine'; }
  if (breath) cls += ' breath';
  const h = 16 + step * lines.length, y = 326, first = step === 23 ? 27 : 24;
  $('scroll').innerHTML =
    `<path d="M51,${y + 14}H7l14,${h / 2} -14,${h / 2}H51z" fill="#cdbd93"/><path d="M329,${y + 14}h44l-14,${h / 2} 14,${h / 2}h-44z" fill="#cdbd93"/>` +
    `<path d="M35,${y + h}l16,13v-13z" fill="#8f7f58"/><path d="M345,${y + h}l-16,13v-13z" fill="#8f7f58"/>` +
    `<rect x="35" y="${y}" width="310" height="${h}" fill="#f1e5c5"/>` +
    lines.map((l, k) => `<text class="${cls}" x="190" y="${y + first + step * k}" text-anchor="middle">${esc(l)}</text>`).join('');
}
/** Tell the server about a moment. It decides whether she speaks; her words arrive through hear(). */
async function moment(beat) {
  const game = G.id, heard = G.heard;
  const answer = await post('moment', { beat, facts: factsOf(G.st), night: state.night, game });
  // While a model is writing, the scroll shows that she is drawing breath.
  if (answer.ok && answer.waiting && game === G.id && heard === G.heard) drawScroll('…', true);
}
/** What she said last in this game, for a page that was not listening. If that was nothing, she says something now. */
function sayAgain() {
  const last = state.voice.last_say;
  if (last && last.game === G.id && last.night === state.night) drawScroll(last.text);
  else { drawScroll('…', true); moment('pause'); }
}
/** Her words have arrived. */
function hear(said) {
  if (said.kind !== 'chat' && (said.game !== G.id || said.night !== state.night)) return;   // about a game that is gone
  G.heard++;
  drawScroll(said.text);
  $('said').textContent = 'The Moon says: ' + said.text;
  Snd.says();
}

function showVoice() {
  const v = state.voice, name = v.model || 'the model';
  const label = !v.wanted ? 'built-in' : v.status === 'ready' ? name : v.status === 'starting' ? name + ', waking' : 'built-in for now';
  $('words').textContent = 'Her words: ' + label;
  $('words').setAttribute('aria-pressed', v.wanted && v.status === 'ready');
  $('words').title = v.wanted ? 'Her remarks are written by the AI model set up in AI Minesweeper. Press for her built-in lines.' : 'Her remarks are her built-in lines. Press to have the AI model write them.';
  const canAnswer = v.wanted && v.status === 'ready';
  $('answer-text').disabled = !canAnswer; $('answer-send').disabled = !canAnswer;
  $('answer-text').placeholder = canAnswer ? 'Say something to the Moon' : 'She answers only when a model writes her words';
  if (v.wanted && ['none', 'error', 'unreachable'].includes(v.status) && v.detail) aside(v.detail);
  else if ($('aside').dataset.about === 'voice') aside('');
}
function aside(text, about) {
  $('aside').textContent = text;
  $('aside').dataset.about = about || 'voice';
}

/* ───────── Playing ───────── */

const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
const herFraction = () => moonAt(nightDate(state.night)).f;
const herMonth = () => nightDate(state.night).getMonth();
const underWay = () => G.st && G.st.ply > 0 && G.mode !== 'over';

function newGame() {
  G.gen++;
  clearTimeout(G.idle);
  G.id = newId();
  G.st = M.newGame(state.prefs.flying);
  G.sel = -1; G.pending = null; G.mode = 'sun'; G.seen = {}; G.memo = newMemo(); G.result = null;
  state.asking = null;
  forget();
  layout(G.st);
  showNight();
  drawScroll('…', true);
  moment('hello');
  refresh();
}

/** Keep the game in the browser, so closing the window does not lose it. */
function remember() {
  if (!underWay()) return forget();
  try { localStorage.setItem(SAVED_GAME, JSON.stringify({ v: 1, id: G.id, night: state.night, st: G.st, seen: G.seen, memo: G.memo })); } catch (e) { /* no storage: nothing is kept */ }
}
function forget() { try { localStorage.removeItem(SAVED_GAME); } catch (e) { /* nothing to remove */ } }
function restore() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(SAVED_GAME) || 'null'); } catch (e) { saved = null; }
  const g = saved && saved.v === 1 && nightDate(saved.night) ? saved.st : null;
  const usable = g && Array.isArray(g.board) && g.board.length === 24 && g.board.every(v => v === 0 || v === 1 || v === 2) &&
    Array.isArray(g.hand) && g.hand.length === 3 && g.hand.every(v => Number.isInteger(v) && v >= 0 && v <= 9) &&
    (g.turn === SUN || g.turn === MOON) && !g.winner && Number.isInteger(g.ply) && g.ply > 0 && Number.isInteger(g.quiet);
  if (!usable) return false;
  const st = { board: g.board.slice(), hand: g.hand.slice(), turn: g.turn, winner: 0, reason: '', quiet: g.quiet, ply: g.ply, flying: g.flying !== false };
  if ([SUN, MOON].some(s => M.total(st, s) < 3 || M.total(st, s) > 9) || !M.moves(st).length) return false;

  G.gen++;
  G.id = typeof saved.id === 'string' && saved.id ? saved.id.slice(0, 64) : newId();
  G.st = st;
  G.seen = saved.seen && typeof saved.seen === 'object' ? saved.seen : {};
  G.memo = { ...newMemo(), ...(saved.memo && typeof saved.memo === 'object' ? saved.memo : {}) };
  G.sel = -1; G.pending = null; G.result = null; G.mode = st.turn === SUN ? 'sun' : 'moon';
  state.night = saved.night;
  layout(st);
  showNight();
  sayAgain();
  if (G.mode === 'moon') later(700, moonTurn); else armIdle();
  refresh();
  return true;
}

async function finish(result) {
  G.result = result; G.mode = 'over'; G.sel = -1; G.pending = null;
  clearTimeout(G.idle);
  forget();
  Snd.end(result.kind);
  refresh();
  const game = G.id;
  const answer = await post('result', { night: state.night, result: result.result, game });
  if (answer.ok && answer.almanac) { state.almanac = answer.almanac; showAlmanac(); }
  else if (!answer.ok) aside('This game could not be written into the almanac. ' + (answer.error || ''), 'almanac');
  if (game === G.id) moment(result.beat);
}

function clickPoint(i) {
  if (!G.st) return;
  const st = G.st;
  Snd.wake();
  if (G.mode === 'take') {
    if (M.takeable(st, MOON).includes(i)) commitSun({ from: G.pending.from, to: G.pending.to, take: i }, true);
    return;
  }
  if (G.mode !== 'sun') return;
  if (M.phase(st, SUN) === 'place') { if (!st.board[i]) trySunStep(-1, i); return; }
  const mine = M.steps(st, SUN);
  if (st.board[i] === SUN) { G.sel = mine.some(([f]) => f === i) && G.sel !== i ? i : -1; refresh(); return; }
  if (G.sel >= 0 && mine.some(([f, t]) => f === G.sel && t === i)) { trySunStep(G.sel, i); return; }
  G.sel = -1; refresh();
}
function trySunStep(from, to) {
  const st = G.st;
  clearTimeout(G.idle);
  G.sel = -1;
  if (M.closes(st.board, from, to, SUN) && M.takeable(st, MOON).length) {
    // The sun arrives and the line lights up; the move is only played once a moon is chosen.
    showStep(SUN, from, to);
    const after = st.board.slice(); if (from >= 0) after[from] = 0; after[to] = SUN;
    showBeams(M.linesThrough(after, to), SUN);
    G.pending = { from, to }; G.mode = 'take';
    refresh();
  } else commitSun({ from, to, take: -1 }, false);
}
function commitSun(mv, shown) {
  const st = G.st;
  if (!M.legal(st, mv)) { G.pending = null; G.mode = 'sun'; layout(st); refresh(); return; }
  const was = look(st);
  if (!shown) showStep(SUN, mv.from, mv.to);
  M.play(st, mv);
  if (mv.take >= 0) { const victim = G.at[mv.take]; G.at[mv.take] = null; eclipse(victim); }
  G.pending = null; G.mode = 'moon';
  const beat = afterSun(st, mv, was, G.memo);

  const result = judge(st, G.seen, herFraction() >= FULL);
  remember();
  refresh();
  if (result) { later(mv.take >= 0 ? 900 : 450, () => finish(result)); return; }
  if (beat) later(250, () => moment(beat));
  later(mv.take >= 0 ? 1100 : 600, moonTurn);
}
function moonTurn() {
  const st = G.st;
  if (G.mode !== 'moon' || st.turn !== MOON || st.winner) return;
  const skill = skillFor(herFraction());
  const choice = M.pick(st, { depth: skill.depth, lapse: skill.lapse, budget: 420, style: styleFor(herMonth()) });
  if (!choice) return;
  const mv = choice.move;
  const was = look(st);
  showStep(MOON, mv.from, mv.to);
  M.play(st, mv);
  if (mv.take >= 0) {
    const victim = G.at[mv.take]; G.at[mv.take] = null;
    showBeams(M.linesThrough(st.board, mv.to), MOON);
    later(550, () => eclipse(victim));
  }
  const beat = afterMoon(st, mv, was, G.memo);

  const result = judge(st, G.seen, herFraction() >= FULL);
  remember();
  if (result) { later(mv.take >= 0 ? 1300 : 500, () => finish(result)); return; }
  if (beat) later(mv.take >= 0 ? 600 : 300, () => moment(beat));
  later(mv.take >= 0 ? 1150 : 480, () => { G.mode = 'sun'; refresh(); armIdle(); });
}
/** If the player sits on a move for three quarters of a minute, she says so. Once. */
function armIdle() {
  clearTimeout(G.idle);
  const gen = G.gen;
  G.idle = setTimeout(() => { if (gen === G.gen && G.mode === 'sun' && !document.hidden) moment('pause'); }, 45000);
}

/* ───────── What the page shows for the state of the game ───────── */

const END_TITLE = { day: 'Daybreak', night: 'The long night', eclipse: 'Total eclipse', dusk: 'Twilight' };
const N = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine'];
function refresh() {
  const st = G.st, ph = M.phase(st, SUN), over = G.mode === 'over';
  const end = over && G.result ? G.result.kind : null;
  const takeable = G.mode === 'take' ? M.takeable(st, MOON) : [];
  const mine = G.mode === 'sun' && ph !== 'place' ? M.steps(st, SUN) : [];
  const dests = G.sel >= 0 ? mine.filter(([f]) => f === G.sel).map(([, t]) => t) : [];

  if (end) $('folio').dataset.end = end; else delete $('folio').dataset.end;
  const turn = $('turn');
  turn.setAttribute('class', end ? 'm-turn end' : 'm-turn');
  turn.setAttribute('y', end ? 92 : 87);
  turn.textContent = end ? END_TITLE[end] : G.mode === 'take' ? 'CHOOSE A MOON' : G.mode === 'moon' ? 'HER MOVE' : 'YOUR MOVE, SUN';

  document.querySelectorAll('#marks .mark').forEach(el => {
    const i = +el.dataset.i;
    el.setAttribute('class', 'mark' + (takeable.includes(i) ? ' take' : i === G.sel ? ' sel' : dests.includes(i) ? ' can' : ''));
  });
  document.querySelectorAll('#hits .hit').forEach(el => {
    const i = +el.dataset.i, on = st.board[i];
    const shownSide = G.at[i] ? G.at[i].side : 0;
    const live = G.mode === 'take' ? takeable.includes(i) :
      G.mode === 'sun' && (ph === 'place' ? !on : (on === SUN && mine.some(([f]) => f === i)) || dests.includes(i));
    el.setAttribute('class', 'hit' + (live ? ' live' : ''));
    el.setAttribute('aria-label', `${SQUARE[i >> 3]}, ${PLACE[i & 7]}: ${shownSide === SUN ? 'your sun' : shownSide === MOON ? 'her moon' : 'empty'}` +
      (takeable.includes(i) ? ', can be eclipsed' : i === G.sel ? ', selected' : dests.includes(i) ? ', a place to move to' : ''));
  });

  const suns = M.total(st, SUN), moons = M.total(st, MOON);
  $('tally').innerHTML =
    `<g transform="translate(104,546) scale(.55)" class="piece sun">${SUN_SHAPE}</g><text class="m-info" x="122" y="551">${suns} ${suns === 1 ? 'sun' : 'suns'}</text>` +
    `<g transform="translate(222,546) scale(.6)" class="piece moon">${moonShape(.8)}</g><text class="m-info" x="239" y="551">${moons} ${moons === 1 ? 'moon' : 'moons'}</text>`;

  let msg;
  if (over) msg = ({
    day: st.reason === 'blocked' ? 'Daybreak. She has no move left, and the night is yours.' : 'Daybreak. She is down to two moons, and the night is yours.',
    eclipse: 'Total eclipse. You beat her at the full, and the almanac writes this night in red.',
    night: st.reason === 'blocked' ? 'The long night. You have no move left.' : 'The long night. You are down to two suns.',
    dusk: 'Twilight. Neither of you could force it, so the night is shared.'
  })[G.result.kind] + ' Press New game to play again.';
  else if (G.mode === 'take') msg = 'Three in a line. Choose one of her moons to eclipse.';
  else if (G.mode === 'moon') msg = 'She is thinking.';
  else if (ph === 'place') msg = `Your move. Set a sun on any empty point. ${N[st.hand[SUN]]} left in hand.`;
  else if (ph === 'fly') msg = G.sel >= 0 ? 'Now choose any empty point: with three suns left, they fly.' : 'Your move. You are down to three suns, so pick one and it may fly to any empty point.';
  else msg = G.sel >= 0 ? 'Now choose the point to slide it to.' : 'Your move. Pick one of your suns, then the point next to it.';
  $('status').textContent = msg;
  showToggles();
}

function showToggles() {
  const p = state.prefs;
  $('sound').setAttribute('aria-pressed', p.sound); $('sound').textContent = 'Sound: ' + (p.sound ? 'on' : 'off');
  const waits = G.st && underWay() && G.st.flying !== p.flying;
  $('flying').setAttribute('aria-pressed', p.flying);
  $('flying').textContent = 'Flying: ' + (p.flying ? 'on' : 'off') + (waits ? ' from the next game' : '');
  if (!$('new-game').dataset.sure) $('new-game').textContent = 'New game';
}

/* ───────── The night: her portrait, her name, the almanac ───────── */

const DAY_MONTH = { day: 'numeric', month: 'long' };
function phaseIcon(f, waxing, r) {
  return `<circle r="${r}" fill="#13235c"/><path d="${phasePath(r, f)}" fill="#eef0f6"${waxing ? '' : ' transform="scale(-1,1)"'}/>`;
}
function showNight() {
  const d = nightDate(state.night), { age, f, waxing } = moonAt(d);
  const pct = Math.round(f * 100), days = Math.round(age), m = state.moons[d.getMonth()] || { name: '', temper: '' };
  $('m-date').textContent = 'THE NIGHT OF ' + d.toLocaleDateString('en-GB', DAY_MONTH).toUpperCase();
  $('m-name').textContent = 'The ' + m.name + ' Moon';
  $('m-temper').textContent = m.temper;
  $('m-phase').textContent = `${days} ${days === 1 ? 'day' : 'days'} old · ${pct}% lit · ${waxing ? 'waxing' : 'waning'}`;
  $('m-meter').setAttribute('x2', (70 + 240 * f).toFixed(1));
  $('m-wits').textContent = witsFor(f);
  const lit = phasePath(74, f);
  $('face').innerHTML = '<circle r="74" fill="#13235c"/>' +
    `<g${waxing ? '' : ' transform="scale(-1,1)"'}><clipPath id="face-clip"><path d="${lit}"/></clipPath><path d="${lit}" fill="#eef0f6"/>` +
    '<g clip-path="url(#face-clip)" fill="#cdd3e2"><circle cx="-24" cy="-30" r="13"/><circle cx="22" cy="-12" r="9"/><circle cx="-6" cy="24" r="17"/>' +
    '<circle cx="34" cy="30" r="8"/><circle cx="-42" cy="10" r="7"/><circle cx="30" cy="-44" r="6"/></g></g>';
  state.shown = { year: d.getFullYear(), month: d.getMonth() };
  showAlmanac();
}
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
function showAlmanac() {
  const { year, month } = state.shown, today = tonight(), m = state.moons[month] || { name: '', temper: '' };
  const first = new Date(year, month, 1), count = new Date(year, month + 1, 0).getDate();
  $('al-title').textContent = first.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' });
  $('al-who').textContent = `the ${m.name} Moon: ${m.temper}`;
  let cells = '', won = 0, lost = 0, drawn = 0;
  for (let day = 1; day <= count; day++) {
    const d = new Date(year, month, day, 21), key = nightKey(d), { f, waxing } = moonAt(d);
    const e = state.almanac.nights[key];
    const red = e && e.full && e.sun > 0;
    let dots = '', told = '';
    if (e) {
      won += e.sun; lost += e.moon; drawn += e.draw;
      if (e.sun) { dots += `<i class="${red ? 'dot-red' : 'dot-sun'}"></i>`; told += `, you won ${plural(e.sun, 'game', 'games')}${red ? ' at the full' : ''}`; }
      if (e.moon) { dots += '<i class="dot-moon"></i>'; told += `, she won ${plural(e.moon, 'game', 'games')}`; }
      if (e.draw) { dots += '<i class="dot-draw"></i>'; told += `, ${plural(e.draw, 'game', 'games')} drawn`; }
    }
    const label = d.toLocaleDateString('en-GB', DAY_MONTH) + `, ${Math.round(f * 100)}% lit${f >= FULL ? ', full' : ''}` + told + (key === today ? ', tonight' : '');
    cells += `<button type="button" data-night="${key}" class="${key === today ? 'today ' : ''}${red ? 'red' : ''}" aria-pressed="${key === state.night}" aria-label="${esc(label)}">` +
      `<span class="d">${day}</span><svg viewBox="-12 -12 24 24" aria-hidden="true">${phaseIcon(f, waxing, 10)}</svg><span class="res">${dots}</span></button>`;
  }
  $('al-nights').innerHTML = cells;
  const t = state.almanac.totals, all = t.sun + t.moon + t.draw;
  $('al-record').textContent = all === 0
    ? 'No games finished yet. Each one you finish leaves a mark on its night.'
    : `This month: you ${won}, she ${lost}${drawn ? `, twilight ${drawn}` : ''}. All told: you ${t.sun}, she ${t.moon}${t.draw ? `, twilight ${t.draw}` : ''}` +
      (t.red ? `, with ${plural(t.red, 'red-letter night', 'red-letter nights')}.` : '.');
  $('al-confirm').hidden = !state.asking;
  if (state.asking) $('al-ask').textContent = `Leave the game on the board and play the night of ${nightDate(state.asking).toLocaleDateString('en-GB', DAY_MONTH)}?`;
  document.querySelectorAll('#twelve tr').forEach((row, k) => row.classList.toggle('now', k === nightDate(state.night).getMonth()));
}
/** Play another night. A game under way is not thrown away without asking. */
function chooseNight(key) {
  if (!nightDate(key)) return;
  if (key === state.night) {      // the night already on the board
    state.asking = null; showAlmanac();
    document.querySelector('.top').scrollIntoView({ block: 'start' });
    return;
  }
  if (underWay()) { state.asking = key; showAlmanac(); $('al-yes').focus(); return; }
  playNight(key);
}
function playNight(key) {
  state.asking = null;
  state.night = key;
  newGame();
  document.querySelector('.top').scrollIntoView({ block: 'start' });
}
function turnMonth(by) {
  const d = new Date(state.shown.year, state.shown.month + by, 1);
  state.shown = { year: d.getFullYear(), month: d.getMonth() };
  showAlmanac();
}
function drawTwelve() {
  const months = [...Array(12)].map((_, k) => new Date(2026, k, 1).toLocaleDateString('en-GB', { month: 'long' }));
  $('twelve').innerHTML = state.moons.map((m, k) =>
    `<tr><td class="when">${months[k]}</td><th scope="row">${esc(m.name)} Moon</th><td>${esc(m.temper)}</td></tr>`).join('');
}

/* ───────── Buttons ───────── */

function wire() {
  $('hits').addEventListener('click', e => { const el = e.target.closest('.hit'); if (el) clickPoint(+el.dataset.i); });
  $('hits').addEventListener('keydown', e => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const el = e.target.closest('.hit');
    if (el) { e.preventDefault(); clickPoint(+el.dataset.i); }
  });

  // A game under way is only abandoned on a second press.
  let unsure = 0;
  $('new-game').addEventListener('click', () => {
    Snd.wake();
    const b = $('new-game');
    clearTimeout(unsure);
    if (underWay() && !b.dataset.sure) {
      b.dataset.sure = '1'; b.textContent = 'Abandon this game?'; b.classList.add('warn');
      unsure = setTimeout(() => { delete b.dataset.sure; b.classList.remove('warn'); b.textContent = 'New game'; }, 4000);
      return;
    }
    delete b.dataset.sure; b.classList.remove('warn');
    newGame();
  });

  $('sound').addEventListener('click', async () => {
    state.prefs.sound = !state.prefs.sound; Snd.on = state.prefs.sound;
    Snd.wake(); Snd.says(); showToggles();
    post('prefs', { sound: state.prefs.sound });
  });
  $('flying').addEventListener('click', () => {
    state.prefs.flying = !state.prefs.flying;
    if (!underWay()) { G.st.flying = state.prefs.flying; G.sel = -1; }
    refresh();
    post('prefs', { flying: state.prefs.flying });
  });
  $('words').addEventListener('click', async () => {
    $('words').disabled = true;
    const answer = await post('prefs', { model: !state.voice.wanted });
    $('words').disabled = false;
    if (answer.ok) { state.prefs = { ...state.prefs, model: answer.prefs.model }; state.voice = answer.voice; showVoice(); }
    else aside(answer.error || 'That could not be changed.');
  });

  $('answer').addEventListener('submit', async e => {
    e.preventDefault();
    const box = $('answer-text'), message = box.value.trim();
    if (!message) return;
    Snd.wake();
    const heard = G.heard;
    const facts = factsOf(G.st);
    if (G.result && G.result.result === 'draw') facts.ended = 3;
    const answer = await post('chat', { message, night: state.night, facts });
    if (!answer.ok) { aside(answer.error || 'She did not hear that.', 'chat'); return; }
    box.value = '';
    $('aside').innerHTML = ''; $('aside').dataset.about = 'chat';
    $('aside').append('You said: ', Object.assign(document.createElement('b'), { textContent: message }));
    if (heard === G.heard) drawScroll('…', true);
  });

  $('al-nights').addEventListener('click', e => { const b = e.target.closest('button[data-night]'); if (b) chooseNight(b.dataset.night); });
  $('al-prev').addEventListener('click', () => turnMonth(-1));
  $('al-next').addEventListener('click', () => turnMonth(1));
  $('al-tonight').addEventListener('click', () => {
    const d = nightDate(tonight());
    state.shown = { year: d.getFullYear(), month: d.getMonth() };
    showAlmanac();
    chooseNight(tonight());
  });
  $('al-yes').addEventListener('click', () => { if (state.asking) playNight(state.asking); });
  $('al-no').addEventListener('click', () => { state.asking = null; showAlmanac(); });
}

let line = null, searching = false;   // the stream, and whether the game is being looked for because the stream was cut

/** Open the stream her words arrive on. Resolves once it is open, so her first line is not missed. */
function listen() {
  const stream = line = new EventSource('/api/events?k=' + encodeURIComponent(KEY));
  const open = new Promise(resolve => { stream.addEventListener('open', resolve, { once: true }); setTimeout(resolve, 1500); });
  const on = (name, fn) => stream.addEventListener(name, e => { try { fn(JSON.parse(e.data)); } catch (err) { /* a damaged message is skipped */ } });
  on('say', hear);
  on('voice', v => { state.voice = v; showVoice(); });
  on('notice', n => aside(n.text || '', 'chat'));
  on('bye', () => {
    hangUp();
    $('status').textContent = 'Nine Moons has stopped. You can close this window.';
    setTimeout(() => window.close(), 600);   // the game's own window may close itself; a browser tab usually may not
  });
  stream.addEventListener('error', () => { if (stream === line) missing(); });
  return open;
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
      const reply = await fetch('/api/state', { headers: { 'X-Moon-Key': KEY } });
      if (reply.status === 403) return staleKey();
      state.voice = (await reply.json()).voice;
      break;
    } catch (e) { /* it does not answer yet */ }
    await new Promise(done => setTimeout(done, Math.min(5000, 700 * tries)));
  }
  searching = false;
  await listen();
  showVoice();
  if (G.st) sayAgain();
}
// A window that is closed or reloaded says goodbye. One that goes without a word is waited for.
addEventListener('pagehide', () => {
  fetch('/api/goodbye', { method: 'POST', keepalive: true, headers: { 'X-Moon-Key': KEY } }).catch(() => {});
});
addEventListener('pageshow', e => { if (e.persisted) missing(); });

/* ───────── Start ───────── */

async function start() {
  drawFixedParts();
  const s = await ask('GET', 'state');
  if (!s || !s.moons) { $('status').textContent = 'Nine Moons could not start: the game behind this page is not answering. Start it again with: python -m nine_moons.main'; return; }
  state.prefs = s.prefs; state.almanac = s.almanac; state.moons = s.moons; state.voice = s.voice;
  try { sessionStorage.removeItem(RELOADED); } catch (e) { /* no storage */ }
  Snd.on = state.prefs.sound;
  drawTwelve();
  wire();
  await listen();
  showVoice();
  if (!restore()) newGame();
}
start();
