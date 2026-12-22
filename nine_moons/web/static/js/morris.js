/* Nine Moons: the rules, and how the Moon chooses her moves.
   Pure logic: no page, no timers, nothing random unless a random source is handed in.

   The game is Nine Men's Morris. The player's pieces are suns and move first; hers are moons.
   Points are numbered 0 to 23: square (0 outer, 1 middle, 2 inner) times 8, plus the place on the
   square counted clockwise from its top-left corner. Odd places are the middles of the sides. */

export const SUN = 1, MOON = 2;
export const ADJ = [], MILLS = [];
const MILLS_AT = [];
for (let r = 0; r < 3; r++) for (let p = 0; p < 8; p++) {
  const a = [r * 8 + (p + 1) % 8, r * 8 + (p + 7) % 8];
  if (p % 2) { if (r > 0) a.push((r - 1) * 8 + p); if (r < 2) a.push((r + 1) * 8 + p); }
  ADJ.push(a);
}
for (let r = 0; r < 3; r++) for (let s = 0; s < 8; s += 2) MILLS.push([r * 8 + s, r * 8 + s + 1, r * 8 + (s + 2) % 8]);
for (let p = 1; p < 8; p += 2) MILLS.push([p, 8 + p, 16 + p]);
for (let i = 0; i < 24; i++) MILLS_AT.push(MILLS.filter(m => m.includes(i)));

/** Moves with no capture, once every piece is down, before the game is called a draw. */
export const QUIET_LIMIT = 50;

export const other = s => 3 - s;

export function newGame(flying) {
  return { board: new Array(24).fill(0), hand: [0, 9, 9], turn: SUN, winner: 0, reason: '', quiet: 0, ply: 0, flying: flying !== false };
}
export function onBoard(st, s) { let n = 0; for (let i = 0; i < 24; i++) if (st.board[i] === s) n++; return n; }
export function total(st, s) { return onBoard(st, s) + st.hand[s]; }
/** What side s does on its turn: 'place', 'move' or 'fly'. */
export function phase(st, s) { return st.hand[s] > 0 ? 'place' : (st.flying && onBoard(st, s) === 3 ? 'fly' : 'move'); }
export function inMill(board, i) {
  const s = board[i];
  return s !== 0 && MILLS_AT[i].some(m => board[m[0]] === s && board[m[1]] === s && board[m[2]] === s);
}
/** Would side s complete a line by arriving at `to`, having left `from` (-1 when placing)? */
export function closes(board, from, to, s) {
  return MILLS_AT[to].some(m => m.every(j => j === to || (j !== from && board[j] === s)));
}
/** The complete lines through point i, for drawing. */
export function linesThrough(board, i) {
  const s = board[i];
  return s ? MILLS_AT[i].filter(m => m.every(j => board[j] === s)) : [];
}
/** The pieces of `victim` that may be taken: those outside a line, or all of them if none is. */
export function takeable(st, victim) {
  const all = [], free = [];
  for (let i = 0; i < 24; i++) if (st.board[i] === victim) { all.push(i); if (!inMill(st.board, i)) free.push(i); }
  return free.length ? free : all;
}
/** Every [from, to] side s could play, whoever's turn it is. from is -1 when placing. */
export function steps(st, s) {
  const out = [], b = st.board, ph = phase(st, s);
  if (ph === 'place') { for (let i = 0; i < 24; i++) if (!b[i]) out.push([-1, i]); return out; }
  for (let i = 0; i < 24; i++) {
    if (b[i] !== s) continue;
    if (ph === 'fly') { for (let j = 0; j < 24; j++) if (!b[j]) out.push([i, j]); }
    else for (const j of ADJ[i]) if (!b[j]) out.push([i, j]);
  }
  return out;
}
/** Every full move for the side to play: a step, plus the piece taken when the step completes a line. */
export function moves(st) {
  const s = st.turn, out = [];
  for (const [from, to] of steps(st, s)) {
    const victims = closes(st.board, from, to, s) ? takeable(st, other(s)) : [];
    if (victims.length) for (const take of victims) out.push({ from, to, take });
    else out.push({ from, to, take: -1 });
  }
  return out;
}
/** The points where side s could complete a line with its next step. */
export function closers(st, s) {
  const pts = [];
  for (const [from, to] of steps(st, s)) if (!pts.includes(to) && closes(st.board, from, to, s)) pts.push(to);
  return pts;
}
/** Play a move. Returns what unplay() needs to take it back. */
export function play(st, mv) {
  const s = st.turn, b = st.board, undo = { mv, quiet: st.quiet, winner: st.winner, reason: st.reason };
  if (mv.from < 0) st.hand[s]--; else b[mv.from] = 0;
  b[mv.to] = s;
  if (mv.take >= 0) { b[mv.take] = 0; st.quiet = 0; }
  else if (st.hand[1] + st.hand[2] === 0) st.quiet++;
  const o = other(s);
  st.turn = o; st.ply++;
  if (total(st, o) < 3) { st.winner = s; st.reason = 'pieces'; }
  else if (st.hand[o] === 0 && steps(st, o).length === 0) { st.winner = s; st.reason = 'blocked'; }
  return undo;
}
export function unplay(st, undo) {
  const mv = undo.mv, b = st.board, s = other(st.turn);
  st.turn = s; st.ply--;
  if (mv.take >= 0) b[mv.take] = other(s);
  b[mv.to] = 0;
  if (mv.from < 0) st.hand[s]++; else b[mv.from] = s;
  st.quiet = undo.quiet; st.winner = undo.winner; st.reason = undo.reason;
}
/** Is this a move the side to play may make? */
export function legal(st, mv) {
  return !st.winner && moves(st).some(m => m.from === mv.from && m.to === mv.to && m.take === mv.take);
}
/** A position as a short string, for counting repeats. */
export const keyOf = st => st.board.join('') + st.turn;

/* ───────── Her play ───────── */

/** What she cares about when she weighs a position. Each month's moon leans these a little (see sky.js).
 *  take     what one of your suns off the board is worth to her
 *  loss     what one of her own moons off the board costs her
 *  line     a complete line of three
 *  pair     two of hers on a line with the third point empty
 *  guard    how much she minds two of yours on a line with the third point empty
 *  room     her own freedom to move
 *  squeeze  how much she wants you to have none
 *  centre   a liking for the four crossroads of the middle square
 *  wobble   how far below her best move she will still play, for variety */
export const DEFAULT_STYLE = Object.freeze({ take: 100, loss: 100, line: 14, pair: 10, guard: 10, room: 1, squeeze: 1, centre: 0, wobble: 2 });

/** How good the position is for side s, as side `me` with style w sees it. */
export function evaluate(st, s, w = DEFAULT_STYLE, me = s) {
  const you = other(me), b = st.board, placing = st.hand[1] + st.hand[2] > 0;
  let score = w.take * (9 - total(st, you)) - w.loss * (9 - total(st, me));
  for (const m of MILLS) {
    let mine = 0, yours = 0;
    for (const j of m) { if (b[j] === me) mine++; else if (b[j] === you) yours++; }
    if (mine === 3) score += w.line; else if (yours === 3) score -= w.line;
    else if (mine === 2 && yours === 0) score += w.pair; else if (yours === 2 && mine === 0) score -= w.guard;
  }
  for (let i = 0; i < 24; i++) {
    if (!b[i]) continue;
    let room = 0;
    if (placing) room = ADJ[i].length; else for (const j of ADJ[i]) if (!b[j]) room += 2;
    if (b[i] === me) { score += room * w.room; if (w.centre && ADJ[i].length === 4) score += w.centre; }
    else score -= room * w.squeeze;
  }
  return s === me ? score : -score;
}
function order(st, list) {
  const danger = closers(st, other(st.turn));
  for (const mv of list) mv.k = (mv.take >= 0 ? 1000 : 0) + (danger.includes(mv.to) ? 100 : 0) + ADJ[mv.to].length;
  list.sort((a, b) => b.k - a.k);
}
function negamax(st, depth, alpha, beta, ctx) {
  if (st.winner) return -(10000 + depth);
  if (depth === 0) return evaluate(st, st.turn, ctx.style, ctx.me);
  if ((++ctx.nodes & 1023) === 0 && ctx.now() > ctx.deadline) ctx.stop = true;
  if (ctx.stop) return 0;
  const list = moves(st);
  order(st, list);
  let best = -Infinity;
  for (const mv of list) {
    const sooner = mv.take >= 0 ? 2 * depth : 0;   // a capture now is worth a little more than the same capture later
    const undo = play(st, mv);
    const v = sooner - negamax(st, depth - 1, sooner - beta, sooner - alpha, ctx);
    unplay(st, undo);
    if (ctx.stop) return 0;
    if (v > best) best = v;
    if (v > alpha) alpha = v;
    if (alpha >= beta) break;
  }
  return best;
}
/**
 * Choose a move for the side to play.
 * opts.depth   how many moves ahead to look (1 to 5)
 * opts.lapse   chance, 0 to 1, of playing any legal move without looking
 * opts.budget  milliseconds allowed; the deepest look that finished in time is used
 * opts.style   what she cares about (see DEFAULT_STYLE)
 * opts.random  a random source, for tests
 */
export function pick(st, opts = {}) {
  const rnd = opts.random || Math.random, list = moves(st);
  if (!list.length) return null;
  if (rnd() < (opts.lapse || 0)) return { move: list[Math.floor(rnd() * list.length)], lapsed: true, depth: 0 };
  const now = typeof performance !== 'undefined' ? () => performance.now() : () => Date.now();
  const style = opts.style || DEFAULT_STYLE;
  const ctx = { nodes: 0, stop: false, now, deadline: now() + (opts.budget || 400), style, me: st.turn };
  order(st, list);
  let done = list.map(mv => ({ mv, v: 0 })), reached = 0;
  const wide = Math.max(2, style.wobble) + 2;
  for (let d = 1; d <= (opts.depth || 3); d++) {
    const round = [];
    let alpha = -Infinity;
    for (const item of done) {
      const sooner = item.mv.take >= 0 ? 2 * d : 0;
      const undo = play(st, item.mv);
      // The window is a little wide, so moves nearly as good as the best keep their true value.
      const v = sooner - negamax(st, d - 1, -Infinity, sooner + wide - alpha, ctx);
      unplay(st, undo);
      if (ctx.stop) break;
      round.push({ mv: item.mv, v });
      if (v > alpha) alpha = v;
    }
    if (ctx.stop) break;
    round.sort((a, b) => b.v - a.v);
    done = round; reached = d;
    if (round[0].v > 9000) break;   // a forced win needs no deeper look
  }
  const best = done[0].v, good = done.filter(x => x.v >= best - style.wobble);
  const move = good[Math.floor(rnd() * good.length)].mv;
  return { move: { from: move.from, to: move.to, take: move.take }, lapsed: false, depth: reached, value: best };
}
