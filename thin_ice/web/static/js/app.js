// Thin Ice: your move, their move, the slate, the album and everything you click.
// The rules are in engine.js, thin ice in ice.js, the slate in bank.js and the drawing in pond.js.
// The game itself lives in this page; the server is asked for the opponent's choice and words, and keeps the album.
import * as E from './engine.js';
import * as Ice from './ice.js';
import { BANK, LEVEL_NAMES, levelOf, offer, standIn, givesUp } from './bank.js';
import * as P from './pond.js';

const $ = id => document.getElementById(id);
const KEY = document.querySelector('meta[name="pond-key"]').content;
const QUERY = new URLSearchParams(location.search);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches || QUERY.has('still');
const LAB = QUERY.has('lab');
const SAVED_GAME = 'thin-ice-game';
const RELOADED = 'thin-ice-reloaded';
const LETTERS = 'ABCD';
const SLATE_MS = 1200;        // the slate stays up at least this long before their move is made, so it can be read
const MIN_PLIES = 6;          // anything shorter is not kept in the album
const FIRST_PRINTS = 6, MORE_PRINTS = 12;
const WORST = 3, WORTH_SHOWING = 150;

let server = null;            // from the server: prefs, album, opponents, voice
const WHO = {};               // the opponents by key: name, bank, temper
const g = {
  id: '', who: 'nils', level: 0, moves: [], st: E.fromFEN(E.START), legal: [], ended: '', over: null,
  sel: -1, hover: null, promo: null, cursor: 12,
  busy: false, slate: null, slateNote: '', line: '', tops: {}, pending: null,
  review: null, look: -1, levelNote: '',
};
let epoch = 0, armed = null, printsShown = FIRST_PRINTS, freshGame = 0;

/* ───────── Talking to the server ───────── */

async function ask(action, body, ms = 20000) {
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), ms);
  try {
    const reply = await fetch('/api/' + action, {
      method: body ? 'POST' : 'GET', signal: stop.signal,
      headers: { 'X-Pond-Key': KEY, ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (reply.status === 403) staleKey();
    return await reply.json();
  } catch (e) {
    return { ok: false, error: 'The pond is not answering. If its console window was closed, start it again.' };
  } finally { clearTimeout(timer); }
}
/** The game was restarted while this window stayed open, so the page holds an old key. Load the page
 *  again, once, to get the new one; the game on the pond is kept in the browser and comes back. */
function staleKey() {
  try {
    if (sessionStorage.getItem(RELOADED)) return;
    sessionStorage.setItem(RELOADED, '1');
  } catch (e) { return; }
  location.reload();
}

/* ───────── Small tools ───────── */

const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const pause = ms => (still || ms <= 0 ? Promise.resolve() : new Promise(done => setTimeout(done, ms)));
const breathe = () => new Promise(done => setTimeout(done));      // lets the page draw in the middle of long sums
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2));
const plain = m => !m.promo || m.promo === 'Q';                   // of the four ways to promote, the one drawn on the pond
const underWay = () => g.moves.length > 0 && !result();
const moveNo = ply => Math.floor(ply / 2) + 1;

function settle() {
  const f = E.follow(g.moves);
  g.st = f.st;
  g.legal = E.legal(f.st);
  g.ended = f.ended;
  g.sel = -1;
  g.hover = null;
  g.promo = null;
}

/** How the game ended, as the album keeps it, or null while it goes on. */
function result() {
  if (g.over) return g.over;
  if (!g.ended) return null;
  if (g.ended === 'white wins') return { result: 'won', how: 'mate' };
  if (g.ended === 'black wins') return { result: 'lost', how: 'mate' };
  return { result: 'draw', how: { 'draw: stalemate': 'stalemate', 'draw: fifty moves': 'fifty', 'draw: repetition': 'repetition' }[g.ended] || 'pieces' };
}

/** What the pond shows: the game as it stands, or as it stood at one move when looking back. */
function shown() {
  if (g.look < 0) return { moves: g.moves, st: g.st, live: true };
  const moves = g.moves.slice(0, g.look + 1);
  return { moves, st: E.follow(moves).st, live: false };
}

/* ───────── What the ice says ───────── */

function endText(r) {
  const name = WHO[g.who].name;
  let s;
  if (r.how === 'mate') {
    s = r.result === 'won' ? 'Checkmate. The ice gives way under their king. He is fished out and given tea, and the game is yours.'
      : `Checkmate. The ice gives way under your king. ${name} has the game, and your king gets the blanket.`;
  } else if (r.how === 'gaveup') s = `${name} has given the game up, too far behind to go on. The game is yours.`;
  else if (r.how === 'quit') s = `You gave this one up. ${name} has the game.`;
  else {
    s = `A draw: ${{ stalemate: 'the side to move has no move and is not in check', repetition: 'the same position came up three times',
      fifty: 'fifty moves each went by with nothing taken and no pawn moved', pieces: 'too few pieces are left to give checkmate' }[r.how]}. Nobody goes through the ice today.`;
  }
  return g.levelNote ? `${s} ${g.levelNote}` : s;
}

function readout() {
  const name = WHO[g.who].name, r = result();
  if (g.look >= 0) {
    const item = g.review.items.find(i => i.ply === g.look);
    return item ? item.text : '';
  }
  if (r) return endText(r);
  if (g.promo) return 'Your pawn has reached the far bank. Choose who comes back.';
  if (g.busy) return g.slate ? `${name} is looking at the slate.` : `The rules are working out what ${name} may do.`;
  if (g.hover && server.prefs.read !== 'off') return Ice.step(g.st, g.hover);
  return Ice.now(g.st, server.prefs.read, g.sel >= 0);
}

/* ───────── Drawing ───────── */

function render(moved) {
  const view = shown(), st = view.st, over = result(), live = view.live && !over;
  const read = view.live ? server.prefs.read : 'both', show = read !== 'off', both = read === 'both';
  const after = live && g.hover ? E.make(st, g.hover) : null, b = after ? after.b : st.b;
  const looking = view.live ? null : g.review.items.find(i => i.ply === g.look);
  $('trails').innerHTML = P.trails(view.moves);

  let ice = '';
  if (show && !(view.live && over)) {
    for (const t of Ice.thinIce(b, 'w')) ice += P.cracks(t.sq, t.loss);
    if (both) for (const t of Ice.thinIce(b, 'b')) ice += P.cracks(t.sq, t.loss);
    if (live && g.sel >= 0 && !g.hover) {
      for (const m of g.legal) if (m.from === g.sel && plain(m) && Ice.landing(st, m).net <= -Ice.THIN) ice += P.cracks(m.to, 300, true);
    }
    const toMove = after || st;
    if (E.inCheck(toMove)) ice += P.cracks(E.kingSq(toMove.b, toMove.turn), 500);
  }
  const mated = view.live && over && over.how === 'mate' ? E.kingSq(st.b, over.result === 'won' ? 'b' : 'w') : -1;
  if (mated >= 0) ice += P.hole(mated);
  $('ice').innerHTML = ice;

  let under = '', top = '';
  const ring = (sq, colour, rx = 36, ry = 9.5) => `<ellipse cx="${P.PX(sq) + 50}" cy="${P.PY(sq) + 91}" rx="${rx}" ry="${ry}" fill="none" stroke="${P.INK.line}" stroke-width="9"/>` +
    `<ellipse cx="${P.PX(sq) + 50}" cy="${P.PY(sq) + 91}" rx="${rx}" ry="${ry}" fill="none" stroke="${colour}" stroke-width="5"/>`;
  if (looking && looking.spot >= 0) under += ring(looking.spot, P.INK.paper, 44, 13);
  if (live && g.sel >= 0) {
    under += ring(g.sel, P.INK.gold);
    for (const m of g.legal) {
      if (m.from !== g.sel || !plain(m)) continue;
      const x = P.PX(m.to) + 50, y = P.PY(m.to), thin = show && Ice.landing(st, m).net <= -Ice.THIN;
      if (m.cap && m.flag !== 'ep') {
        under += `<ellipse cx="${x}" cy="${y + 90}" rx="41" ry="11.5" fill="none" stroke="${P.INK.line}" stroke-width="10"/>` +
          `<ellipse cx="${x}" cy="${y + 90}" rx="41" ry="11.5" fill="none" stroke="${P.INK.gold}" stroke-width="6" ${thin ? 'stroke-dasharray="9 7"' : ''}/>`;
      } else {
        top += thin ? `<circle cx="${x}" cy="${y + 56}" r="11" fill="none" stroke="${P.INK.line}" stroke-width="9"/><circle cx="${x}" cy="${y + 56}" r="11" fill="none" stroke="${P.INK.gold}" stroke-width="5"/>`
          : `<circle cx="${x}" cy="${y + 56}" r="12.5" fill="${P.INK.gold}" stroke="${P.INK.line}" stroke-width="2.4"/>`;
      }
    }
  }
  if (g.slate && g.busy && view.live) {
    const at = {};
    g.slate.menu.forEach((o, i) => {
      const n = (at[o.m.to] = (at[o.m.to] || 0) + 1) - 1;
      const x = P.PX(o.m.to) + 79 - n * 30, y = P.PY(o.m.to) + 22;
      top += `<circle cx="${x}" cy="${y}" r="15.5" fill="${P.INK.navy}" stroke="${P.INK.line}" stroke-width="2.4"/><text x="${x}" y="${y + 6.5}" class="badge">${LETTERS[i]}</text>`;
    });
  }
  $('under').innerHTML = under;
  $('over').innerHTML = top;

  let figs = '';
  for (let r = 7; r >= 0; r--) for (let f = 0; f < 8; f++) {
    const sq = r * 8 + f, p = b[sq];
    if (!p) continue;
    figs += sq === mated ? `<g transform="translate(${P.PX(sq)} ${P.PY(sq) + 30})" clip-path="url(#sunk)">${P.figure(p, true)}</g>`
      : `<g data-at="${sq}" transform="translate(${P.PX(sq)} ${P.PY(sq)})" ${after && g.hover.to === sq ? 'opacity=".55"' : ''}><g transform="translate(50 92) scale(1.13) translate(-50 -92)">${P.figure(p)}</g></g>`;
  }
  $('figures').innerHTML = figs;
  if (moved && !still) {
    const fig = $('figures').querySelector(`[data-at="${moved.to}"]`);
    if (fig && fig.animate) {
      fig.animate([{ transform: `translate(${P.PX(moved.from)}px, ${P.PY(moved.from)}px)` }, { transform: `translate(${P.PX(moved.to)}px, ${P.PY(moved.to)}px)` }],
        { duration: 380, easing: 'cubic-bezier(.3,.7,.3,1)' });
    }
  }
  for (const rect of $('hits').children) {
    const sq = Number(rect.dataset.sq), p = st.b[sq];
    const can = live && g.sel >= 0 && g.legal.some(m => m.from === g.sel && m.to === sq);
    rect.setAttribute('aria-label', `${E.sqName(sq)}, ${p ? `${p <= 'Z' ? 'your' : 'their'} ${Ice.NAMES[p.toLowerCase()]}` : 'empty'}${can ? ', you can move here' : ''}`);
    rect.setAttribute('tabindex', sq === g.cursor ? '0' : '-1');
  }

  $('readout').textContent = readout();
  $('portrait').innerHTML = P.portrait(g.who);
  $('whoName').textContent = WHO[g.who].name;
  $('line').textContent = g.line;
  const slate = $('slate');
  if (!g.slate) slate.innerHTML = '<li class="empty">The moves the rules offer go up here.</li>';
  else {
    slate.innerHTML = g.slate.menu.map((item, i) => {
      const chosen = g.slate.chosen === i, passed = g.slate.chosen >= 0 && !chosen;
      return `<li class="${chosen ? 'chosen' : passed ? 'passed' : ''}"><b>${LETTERS[i]}</b><span class="san">${esc(item.san)}</span>` +
        `<span class="note">${esc(item.note)}${item.strongest ? ' <em>the rules\' strongest</em>' : ''}</span></li>`;
    }).join('');
  }
  $('slateNote').textContent = g.slateNote;

  const off = { w: [], b: [] };
  for (const m of view.moves) if (m.cap) off[m.cap <= 'Z' ? 'w' : 'b'].push(m.cap);
  const rank = p => 'qrbnp'.indexOf(p.toLowerCase());
  for (const side of ['w', 'b']) {
    $(side === 'w' ? 'benchMine' : 'benchTheirs').innerHTML = off[side].sort((a, c) => rank(a) - rank(c)).map(p => P.token(p, 40)).join('') || '<span class="none">nobody yet</span>';
  }

  $('promo').hidden = !g.promo;
  $('back').disabled = !g.moves.length || !!over;
  $('quit').disabled = !!over || g.moves.length < 2;
  for (const btn of document.querySelectorAll('[data-who]')) btn.setAttribute('aria-pressed', String(btn.dataset.who === g.who));
  for (const btn of document.querySelectorAll('[data-read]')) btn.setAttribute('aria-pressed', String(btn.dataset.read === server.prefs.read));
  $('words').disabled = $('send').disabled = !!over;
  showCracked();
}

function showCracked() {
  const box = $('cracked'), v = g.review;
  box.hidden = !v;
  if (!v) return;
  $('crackNote').textContent = !v.done ? 'Looking back over the game.'
    : v.items.length ? `The ${v.items.length === 1 ? 'move' : `${['', '', 'two', 'three'][v.items.length]} moves`} that cost the most, by the rules' count. Press one to see the pond as it stood.`
      : 'Nothing cracked badly in this game: no move cost more than a pawn or so.';
  $('crackList').innerHTML = v.items.map(item => `<li><button type="button" data-ply="${item.ply}" aria-pressed="${item.ply === g.look}">` +
    `<b>${esc(item.head)}</b>${esc(item.text)}</button></li>`).join('');
  $('lookEnd').hidden = g.look < 0;
}

/* ───────── Playing ───────── */

function push(m) {
  g.moves.push(m);
  settle();
}

function choiceNote(reply) {
  const name = WHO[g.who].name;
  if (!reply.ok) return `The pond is not answering, so its own rules chose for ${name}.`;
  const by = reply.by || {}, model = reply.model || server.voice.model || 'The model';
  const pick = by.pick === 'model' ? `${model} chose in ${(reply.ms / 1000).toFixed(1)} s` : `The pond's own rules chose (${reply.why})`;
  if (by.say === 'model') return by.pick === 'model' ? `${pick} and wrote the line.` : `${pick}. ${model} wrote the line.`;
  return `${pick}. The line is from the bank's own book.`;
}

/** Their turn. context is what your move did to them: 'lost' (you took the piece named), 'checked', or ''. */
async function theirTurn(context, piece) {
  const run = epoch, who = g.who;
  g.busy = true;
  g.slate = null;
  g.slateNote = '';
  render();
  await breathe();
  if (g.pending) await g.pending;                          // a greeting still on its way: let it land first
  if (run !== epoch) return;
  const { menu, top } = offer(g.st, who, g.level);
  g.tops[g.moves.length] = top;
  if (givesUp(who, top, g.tops[g.moves.length - 2])) return finish({ result: 'won', how: 'gaveup' });
  const fallback = standIn(menu);
  g.slate = { menu, chosen: -1 };
  render();
  const started = performance.now(), left = Ice.material(g.st.b);
  const reply = await ask('choose', {
    who, game: g.id, fallback,
    options: menu.map(o => ({ san: o.san, note: o.tell, moment: o.moment, piece: o.piece, strongest: o.strongest })),
    facts: { move: g.st.full, lead: left.b - left.w, context, piece },
  }, (server.voice.deadline + 4) * 1000);
  await pause(SLATE_MS - (performance.now() - started));
  if (run !== epoch) return;
  const i = reply.ok && Number.isInteger(reply.pick) && menu[reply.pick] ? reply.pick : fallback;
  g.slate.chosen = i;
  g.slateNote = choiceNote(reply);
  g.busy = false;
  if (reply.ok) g.line = reply.say;
  push(menu[i].m);
  render(menu[i].m);
  if (result()) finish();
  else keep();
}

function mine(m) {
  disarm();
  push(m);
  render(m);
  if (result()) { finish(); return; }
  keep();
  theirTurn(m.cap ? 'lost' : E.inCheck(g.st) ? 'checked' : '', m.cap ? Ice.NAMES[m.cap.toLowerCase()] : '');
}

function click(sq) {
  g.cursor = sq;
  if (g.busy || g.look >= 0 || result() || g.st.turn !== 'w') return;
  if (g.sel >= 0) {
    const ways = g.legal.filter(m => m.from === g.sel && m.to === sq);
    if (ways.length > 1) {
      g.promo = { from: g.sel, to: sq };
      g.hover = null;
      render();
      $('promo').scrollIntoView({ block: 'nearest' });
      $('promoChoices').querySelector('button').focus();
      return;
    }
    if (ways.length) { mine(ways[0]); return; }
  }
  g.sel = g.sel !== sq && g.st.b[sq] && g.st.b[sq] <= 'Z' && g.legal.some(m => m.from === sq) ? sq : -1;
  g.hover = null;
  g.promo = null;
  render();
}

function hover(sq) {
  const m = g.sel >= 0 && !g.busy && !g.promo && g.look < 0 && !result() && sq >= 0 ? g.legal.find(x => x.from === g.sel && x.to === sq && plain(x)) : null;
  if ((m || null) === g.hover) return;
  g.hover = m || null;
  render();
}

function takeBack() {
  if (!g.moves.length || result()) return;
  epoch++;
  disarm();
  const drop = g.st.turn === 'w' && !g.busy ? 2 : 1;
  g.moves = g.moves.slice(0, Math.max(0, g.moves.length - drop));
  for (const ply of Object.keys(g.tops)) if (Number(ply) >= g.moves.length) delete g.tops[ply];
  g.busy = false;
  g.slate = null;
  g.slateNote = '';
  g.line = '';
  settle();
  keep();
  render();
}

/* ───────── The end of a game ───────── */

const RESULT_WORDS = {
  'won mate': n => `you won by checkmate in ${n} moves`, 'won gaveup': n => `they gave up after ${n} moves`,
  'lost mate': n => `lost to checkmate in ${n} moves`, 'lost quit': n => `you gave up after ${n} moves`,
  'draw stalemate': n => `drawn by stalemate after ${n} moves`, 'draw repetition': n => `drawn by repetition after ${n} moves`,
  'draw fifty': n => `drawn after ${n} moves, fifty of them quiet`, 'draw pieces': n => `drawn after ${n} moves, too few pieces left`,
};

async function finish(over) {
  if (over) g.over = over;
  const r = result(), run = ++epoch, who = g.who, name = WHO[who].name;
  g.busy = false;
  g.sel = -1;
  g.hover = null;
  g.promo = null;
  disarm();
  forget();
  render();
  // Their last word. A game they ended by checkmate already came with one.
  const moment = r.result === 'draw' ? 'draw' : r.how === 'gaveup' ? 'gaveup' : r.how === 'quit' ? 'youquit' : r.result === 'won' ? 'beaten' : '';
  const word = moment ? ask('say', { who, game: g.id, moment }) : null;
  const kept = g.moves.length >= MIN_PLIES && !LAB ? ask('keep', { game: g.id, record: { who, result: r.result, how: r.how, level: g.level, moves: g.moves.map(E.uci) } }) : null;
  review(run);
  if (word) {
    const said = await word;
    if (run === epoch && said.ok) { g.line = said.say; render(); }
  }
  if (!kept) return;
  const k = await kept;
  if (!k.ok || !k.game) return;
  server.album = k.album;
  freshGame = k.game.id;
  if (k.moved && run === epoch) {
    g.levelNote = k.moved < 0 ? `That is two losses running, so ${name} will play a notch gentler from the next game.`
      : `That is two wins running, so ${name} will play a notch sharper from the next game.`;
    render();
  }
  showAlbum();
  showScore();
  showSettings();
  const named = await ask('name', { id: k.game.id }, 15000);
  if (named.ok) { server.album = named.album; showAlbum(); }
}

/** Looks back over the finished game and picks out the moves that cost their mover the most. */
async function review(run) {
  g.review = { done: false, items: [] };
  render();
  const costly = [];
  let st = E.fromFEN(E.START);
  for (let ply = 0; ply < g.moves.length; ply++) {
    const m = g.moves[ply], judged = Ice.judge(st, m);
    if (judged.loss >= WORTH_SHOWING) costly.push({ ply, st, m, loss: judged.loss, best: judged.best });
    st = E.make(st, m);
    if (ply % 3 === 2) { await breathe(); if (run !== epoch) return; }
  }
  const worst = costly.sort((x, y) => y.loss - x.loss).slice(0, WORST).sort((x, y) => x.ply - y.ply);
  g.review = {
    done: true,
    items: worst.map(w => {
      const yours = w.ply % 2 === 0, told = Ice.autopsy(w.st, w.m, w.best, g.moves[w.ply + 1], yours);
      return { ply: w.ply, spot: told.spot, text: told.text, head: `Move ${moveNo(w.ply)}, ${yours ? 'yours' : 'theirs'}: it cost ${Ice.costWord(w.loss)}` };
    }),
  };
  render();
}

/* ───────── A game kept between visits ───────── */

function keep() {
  if (LAB) return;
  if (!g.moves.length) { forget(); return; }
  try { localStorage.setItem(SAVED_GAME, JSON.stringify({ v: 1, id: g.id, who: g.who, level: g.level, moves: g.moves.map(E.uci) })); } catch (e) { /* no room, or no storage: the game is simply not kept */ }
}
function forget() { try { localStorage.removeItem(SAVED_GAME); } catch (e) { /* nothing to remove */ } }

function greet(moment) {
  const run = epoch, id = g.id;
  g.pending = ask('say', { who: g.who, game: id, moment }).then(r => {
    if (run === epoch && r.ok && g.id === id && !g.line) { g.line = r.say; render(); }
    g.pending = null;
  });
}

function clearPond() {
  epoch++;
  disarm();
  g.over = null;
  g.tops = {};
  g.slate = null;
  g.slateNote = '';
  g.line = '';
  g.busy = false;
  g.review = null;
  g.look = -1;
  g.levelNote = '';
}

function restore() {
  if (LAB) return false;
  let saved;
  try { saved = JSON.parse(localStorage.getItem(SAVED_GAME) || 'null'); } catch (e) { saved = null; }
  if (!saved || saved.v !== 1 || !WHO[saved.who] || !Array.isArray(saved.moves) || !saved.moves.length) return false;
  clearPond();
  g.who = saved.who;
  g.id = String(saved.id || newId()).slice(0, 64);
  g.level = Math.max(-2, Math.min(2, saved.level | 0));
  g.moves = E.fromUci(saved.moves.filter(m => typeof m === 'string'));
  settle();
  if (!g.moves.length || result()) { forget(); return false; }
  showWho();
  render();
  greet('back');
  if (g.st.turn === 'b') theirTurn('', '');
  return true;
}

function newGame() {
  clearPond();
  g.id = newId();
  g.level = server.album.tally[g.who].level;
  g.moves = [];
  settle();
  forget();
  showWho();
  render();
  greet('hello');
}

/* ───────── Around the pond ───────── */

function showWho() {
  const own = { nils: 'his own game', greta: 'her own game', ferryman: 'his own game' }[g.who];
  $('temper').textContent = `${WHO[g.who].bank}. ${WHO[g.who].temper} Playing ${g.level ? `a ${LEVEL_NAMES[g.level]} game than ${own}` : own} now.`;
  showScore();
}

function showScore() {
  const t = server.album.tally[g.who];
  $('score').textContent = t.games ? `You ${t.you} · ${WHO[g.who].name} ${t.them}${t.draws ? ` · drawn ${t.draws}` : ''}` : '';
}

async function setWho(key) {
  g.who = key;
  newGame();
  await setPrefs({ who: key });
}

const prettyDate = text => {
  const d = new Date(text + 'T12:00:00');
  return isNaN(d) ? text : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
};

function print(game) {
  const moves = E.fromUci(game.moves), words = RESULT_WORDS[`${game.result} ${game.how}`];
  const name = WHO[game.who] ? WHO[game.who].name : game.who;
  return `<figure class="${game.id === freshGame ? 'fresh' : ''}"><svg viewBox="100 100 820 820" role="img" aria-label="The trails of the game ${esc(game.name)}: red lines are yours, navy theirs">` +
    `${P.pondBase(true)}${P.trails(moves).replace(/opacity="0\.6"/g, 'opacity="0.8"')}</svg>` +
    `<figcaption><b>${esc(game.name)}</b><span>${esc(prettyDate(game.date))} · ${esc(name)} · ${words ? words(moveNo(game.moves.length - 1)) : ''}</span></figcaption></figure>`;
}

function showAlbum() {
  const games = server.album.games;
  $('albumNote').textContent = games.length
    ? `When a game ends, the figures leave and the ice stays. ${games.length === 1 ? 'One game is' : `${games.length} games are`} kept here, the newest first: red lines are yours, navy theirs.`
    : 'When a game ends, the figures leave and the ice stays. Every game scores a different drawing into the pond, and it is kept here with its date, who you played and how it went. Finish a game and the first one appears.';
  $('prints').innerHTML = games.slice(0, printsShown).map(print).join('');
  $('morePrints').hidden = games.length <= printsShown;
  $('tally').querySelector('tbody').innerHTML = server.opponents.map(o => {
    const t = server.album.tally[o.key];
    return `<tr><th scope="row">${esc(o.name)}</th><td class="num">${t.games}</td><td class="num">${t.you}</td><td class="num">${t.them}</td><td class="num">${t.draws}</td><td>${LEVEL_NAMES[t.level]}</td></tr>`;
  }).join('');
}

function legend() {
  const rows = [
    ['P', 'A little one in a bobble hat', 'pawn', 'One step forward, two from where it starts. Takes one step diagonally.', 'a short line'],
    ['N', 'A pony in a blanket', 'knight', 'A hop in an L: two squares one way and one to the side. Jumps over anyone.', 'the dots of a hop'],
    ['B', 'A skater with a slanted stripe on the hat', 'bishop', 'Diagonals, as far as the way is clear.', 'one slanted line'],
    ['R', 'A fishing hut on runners', 'rook', 'Straight lines, as far as the way is clear.', 'the two lines of its runners'],
    ['Q', 'The one in the crown', 'queen', 'Straight lines and diagonals both.', 'one heavy line'],
    ['K', 'The big one with the beard and the cross on his hat', 'king', 'One step in any direction. He cannot skate.', 'the dashes of a shuffle'],
  ];
  $('legend').innerHTML = rows.map(([p, what, name, how, mark]) =>
    `<tr><td class="pair">${P.token(p, 40)}${P.token(p.toLowerCase(), 40)}</td><td>${what}</td><th scope="row">${name}</th><td>${how}</td><td>${mark}</td></tr>`).join('');
}

/* ───────── Settings ───────── */

function slateWords(who, level) {
  const L = levelOf(who, level);
  const worse = L.slack <= 40 ? 'hardly worse than the strongest' : L.slack <= 110 ? 'up to a pawn worse than the strongest' : L.slack <= 260 ? 'a pawn or two worse than the strongest'
    : L.slack <= 450 ? 'worse than the strongest by as much as a knight or a bishop' : L.slack <= 650 ? 'worse than the strongest by as much as a rook' : 'worse than the strongest by more than a rook';
  const there = L.keep >= 1 ? 'The strongest move is always on it.' : `The strongest move is on it about ${Math.round(L.keep * 10)} times in 10.`;
  const ahead = L.depth > 1 ? `The rules look ${L.depth} moves ahead.` : L.wary ? 'The rules look one move ahead, and never offer a move that lets you mate on the spot.'
    : 'The rules look one move ahead, so a checkmate you threaten can go unseen.';
  return `Up to ${L.size} moves, ${worse}. ${there} ${ahead}`;
}

function showSettings() {
  const v = server.voice, p = server.prefs, name = WHO[g.who].name, rules = `the pond's own rules pick ${name}'s move`;
  $('model').setAttribute('aria-pressed', String(p.model));
  $('model').textContent = p.model ? 'A model plays the navy coats: on' : 'A model plays the navy coats: off';
  const pick = $('modelName');
  pick.innerHTML = '';
  for (const m of v.models.length ? v.models : ['']) {
    const o = document.createElement('option');
    o.value = m;
    o.textContent = m || 'none found';
    o.selected = m === v.model;
    pick.appendChild(o);
  }
  pick.disabled = !p.model || !v.models.length || v.status === 'starting';
  $('modelNote').textContent = {
    rules: `The model is off: ${rules}, and the lines come from the bank's own book.`,
    starting: `Waking the model. Until it answers, ${rules}.`,
    ready: `${v.model} picks ${name}'s move from the slate and writes the lines. If it takes longer than ${v.deadline} seconds, ${rules} for that turn.`,
  }[v.status] || `${v.detail || 'The model cannot be reached.'} Until it answers, ${rules}.`;
  const c = (v.choices || {})[v.model];
  $('choiceNote').textContent = c && c.asked ? `${v.model} has been asked ${c.asked} ${c.asked === 1 ? 'time' : 'times'} on this computer. It named a move on the slate ${c.chose} ${c.chose === 1 ? 'time' : 'times'}` +
    (c.chose ? `, ${Math.round(100 * c.strongest / c.chose)}% of them the rules' strongest, taking ${(c.ms / c.chose / 1000).toFixed(1)} seconds on average` : '') +
    `. It was too slow ${c.late} ${c.late === 1 ? 'time' : 'times'}.` : '';
  $('levels').querySelector('tbody').innerHTML = server.opponents.map(o => {
    const level = server.album.tally[o.key].level;
    return `<tr><th scope="row">${esc(o.name)}</th><td>${cap(LEVEL_NAMES[level])}</td><td>${esc(slateWords(o.key, level))}</td>` +
      `<td><div class="row"><button type="button" data-level="${o.key}" data-step="-1" ${level <= -2 ? 'disabled' : ''}>Gentler</button>` +
      `<button type="button" data-level="${o.key}" data-step="1" ${level >= 2 ? 'disabled' : ''}>Sharper</button></div></td></tr>`;
  }).join('');
  $('pin').setAttribute('aria-pressed', String(p.pin));
  $('pin').textContent = p.pin ? 'Keep the levels where they are: on' : 'Keep the levels where they are: off';
}

async function setPrefs(changes) {
  Object.assign(server.prefs, changes);
  const r = await ask('prefs', changes);
  if (r.ok) { server.prefs = r.prefs; server.voice = r.voice; }
  showSettings();
  render();
}

async function setLevel(who, step) {
  const r = await ask('level', { who, level: server.album.tally[who].level + step });
  if (!r.ok) return;
  server.album = r.album;
  showSettings();
  showAlbum();
}

async function talk(e) {
  e.preventDefault();
  const box = $('words'), message = box.value.trim(), run = epoch, name = WHO[g.who].name;
  if (!message || box.disabled) return;
  $('send').disabled = true;
  $('talkNote').textContent = `${name} is thinking of an answer.`;
  const left = Ice.material(g.st.b);
  const taken = 32 - g.st.b.filter(Boolean).length;
  const r = await ask('chat', { who: g.who, game: g.id, message, facts: { move: g.st.full, lead: left.b - left.w, taken } });
  $('send').disabled = !!result();
  if (run !== epoch) { $('talkNote').textContent = ''; return; }
  if (r.ok) { box.value = ''; $('talkNote').textContent = `You said: ${message}`; g.line = r.say; render(); }
  else $('talkNote').textContent = r.error || 'No answer.';
}

// A game under way is not thrown away by one stray click: the button asks, and a second click means it.
function leaving(button, question, go) {
  if (!underWay() || armed === button) { disarm(); return go(); }
  disarm();
  armed = button;
  button.dataset.label = button.textContent;
  button.textContent = question;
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

/* ───────── Wiring ───────── */

function wire() {
  const hits = $('hits');
  let rects = '';
  for (let sq = 0; sq < 64; sq++) rects += `<rect data-sq="${sq}" x="${P.PX(sq)}" y="${P.PY(sq)}" width="100" height="100" fill="transparent" role="button" tabindex="-1"></rect>`;
  hits.innerHTML = rects;
  hits.addEventListener('click', e => { if (e.target.dataset.sq) click(Number(e.target.dataset.sq)); });
  hits.addEventListener('pointerover', e => { if (e.target.dataset.sq) hover(Number(e.target.dataset.sq)); });
  hits.addEventListener('pointerleave', () => hover(-1));
  hits.addEventListener('focusin', e => {
    if (!e.target.dataset.sq) return;
    const moved = g.cursor !== Number(e.target.dataset.sq);
    g.cursor = Number(e.target.dataset.sq);
    if (moved) render();
    hover(g.cursor);
  });
  hits.addEventListener('keydown', e => {
    const step = { ArrowUp: 8, ArrowDown: -8, ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (step) {
      const to = g.cursor + step;
      if (to < 0 || to > 63 || (Math.abs(step) === 1 && (to >> 3) !== (g.cursor >> 3))) return;
      e.preventDefault();
      g.cursor = to;
      render();
      hits.children[to].focus();
      hover(to);
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      click(g.cursor);
      hits.children[g.cursor].focus();
    } else if (e.key === 'Escape') { g.sel = -1; g.hover = null; g.promo = null; render(); }
  });

  $('promoChoices').innerHTML = ['Q', 'R', 'B', 'N'].map(p => `<button type="button" data-promo="${p}" aria-label="${cap(Ice.NAMES[p.toLowerCase()])}">${P.token(p, 38)}</button>`).join('');
  $('promoChoices').addEventListener('click', e => {
    const btn = e.target.closest('[data-promo]');
    if (!btn || !g.promo) return;
    const m = g.legal.find(x => x.from === g.promo.from && x.to === g.promo.to && x.promo === btn.dataset.promo);
    if (m) mine(m);
  });
  $('promoNo').addEventListener('click', () => { g.promo = null; g.sel = -1; render(); });

  $('fresh').addEventListener('click', e => leaving(e.currentTarget, 'Leave this game?', newGame));
  $('back').addEventListener('click', takeBack);
  $('quit').addEventListener('click', e => leaving(e.currentTarget, 'Give this game up?', () => { if (underWay()) finish({ result: 'lost', how: 'quit' }); }));
  const row = $('whoRow');
  for (const o of server.opponents) {
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.who = o.key;
    b.textContent = o.name;
    b.addEventListener('click', () => { if (o.key !== g.who || !underWay()) leaving(b, 'Leave this game?', () => setWho(o.key)); });
    row.appendChild(b);
  }
  for (const btn of document.querySelectorAll('[data-read]')) btn.addEventListener('click', () => setPrefs({ read: btn.dataset.read }));
  $('talk').addEventListener('submit', talk);
  $('crackList').addEventListener('click', e => {
    const btn = e.target.closest('[data-ply]');
    if (!btn) return;
    const ply = Number(btn.dataset.ply);
    g.look = g.look === ply ? -1 : ply;
    render();
    $('pond').scrollIntoView({ block: 'nearest', behavior: still ? 'auto' : 'smooth' });
  });
  $('lookEnd').addEventListener('click', () => { g.look = -1; render(); });
  $('morePrints').addEventListener('click', () => { printsShown += MORE_PRINTS; showAlbum(); });
  $('model').addEventListener('click', () => setPrefs({ model: !server.prefs.model }));
  $('modelName').addEventListener('change', e => { if (e.target.value) setPrefs({ model_name: e.target.value }); });
  $('pin').addEventListener('click', () => setPrefs({ pin: !server.prefs.pin }));
  $('levels').addEventListener('click', e => {
    const btn = e.target.closest('[data-level]');
    if (btn) setLevel(btn.dataset.level, Number(btn.dataset.step));
  });
}

let line = null, searching = false;   // the stream, and whether the game is being looked for because the stream was cut
function listen() {
  const stream = line = new EventSource('/api/events?k=' + encodeURIComponent(KEY));
  stream.addEventListener('voice', e => { try { server.voice = JSON.parse(e.data); showSettings(); } catch (err) { /* a damaged message is skipped */ } });
  stream.addEventListener('bye', () => {
    hangUp();
    $('readout').textContent = 'Thin Ice has stopped. You can close this window.';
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
      const reply = await fetch('/api/state', { headers: { 'X-Pond-Key': KEY } });
      if (reply.status === 403) return staleKey();
      server.voice = (await reply.json()).voice;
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
  fetch('/api/goodbye', { method: 'POST', keepalive: true, headers: { 'X-Pond-Key': KEY } }).catch(() => {});
});
addEventListener('pageshow', e => { if (e.persisted) missing(); });

/* ───────── Start ───────── */

async function start() {
  const s = await ask('state');
  if (!s || !s.opponents) {
    $('readout').textContent = 'Thin Ice could not start: the game behind this page is not answering. Start it again with: python -m thin_ice.main';
    return;
  }
  server = s;
  try { sessionStorage.removeItem(RELOADED); } catch (e) { /* no storage */ }
  for (const o of server.opponents) WHO[o.key] = o;
  g.who = WHO[server.prefs.who] ? server.prefs.who : 'nils';
  document.body.insertAdjacentHTML('afterbegin', '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' + P.DEFS + '</svg>');
  $('base').innerHTML = P.pondBase(false);
  wire();
  legend();
  listen();
  showAlbum();
  showSettings();
  if (!restore()) newGame();
  if (LAB) lab();
}

// For trying the pond out, behind ?lab in the address. Nothing is kept: no saved game, and nothing goes into the album.
function lab() {
  self.lab = {
    /** Put a game on the pond from moves written as in a chess book, and let them answer if it is their turn. */
    load(sans, who, level) {
      clearPond();
      if (WHO[who]) g.who = who;
      g.id = newId();
      g.level = Math.max(-2, Math.min(2, level | 0));
      g.moves = E.fromSan(sans || '');
      settle();
      showWho();
      render();
      if (result()) return finish();
      return g.st.turn === 'b' ? theirTurn('', '') : undefined;
    },
    move(text) { const m = g.legal.find(x => E.uci(x) === text); if (m) mine(m); return !!m; },
    look: () => ({ who: g.who, level: g.level, moves: g.moves.map(E.uci), busy: g.busy, result: result(), line: g.line, slateNote: g.slateNote,
      slate: g.slate && g.slate.menu.map(o => o.san), chosen: g.slate ? g.slate.chosen : -1, readout: $('readout').textContent, review: g.review }),
  };
}

start();
