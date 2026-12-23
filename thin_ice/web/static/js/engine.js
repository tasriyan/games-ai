// The rules of chess as pure functions, and a small search that scores every legal move.
// Squares are 0..63 with a1 = 0, h1 = 7, a8 = 56. Pieces are FEN letters, '' is empty. White is the red coats.

export const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
const FILES = 'abcdefgh';
export const sqName = s => FILES[s & 7] + ((s >> 3) + 1);
export const sqOf = n => FILES.indexOf(n[0]) + 8 * (Number(n[1]) - 1);
export const colourOf = p => (p === '' ? '' : p <= 'Z' ? 'w' : 'b');
export const other = c => (c === 'w' ? 'b' : 'w');

export function fromFEN(fen) {
  const [rows, turn, cr, ep, half, full] = fen.trim().split(/\s+/);
  const b = new Array(64).fill('');
  rows.split('/').forEach((row, i) => {
    let f = 0;
    const r = 7 - i;
    for (const ch of row) {
      if (ch >= '1' && ch <= '8') f += Number(ch);
      else b[r * 8 + f++] = ch;
    }
  });
  return { b, turn: turn || 'w', cr: !cr || cr === '-' ? '' : cr, ep: ep && ep !== '-' ? sqOf(ep) : -1,
    half: Number(half || 0), full: Number(full || 1) };
}

export function toFEN(st) {
  const rows = [];
  for (let r = 7; r >= 0; r--) {
    let row = '', gap = 0;
    for (let f = 0; f < 8; f++) {
      const p = st.b[r * 8 + f];
      if (p === '') gap++;
      else { if (gap) row += gap; gap = 0; row += p; }
    }
    rows.push(row + (gap || ''));
  }
  return `${rows.join('/')} ${st.turn} ${st.cr || '-'} ${st.ep < 0 ? '-' : sqName(st.ep)} ${st.half} ${st.full}`;
}

const KN = [[1, 2], [2, 1], [2, -1], [1, -2], [-1, -2], [-2, -1], [-2, 1], [-1, 2]];
const KG = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
const ROOK = [[1, 0], [-1, 0], [0, 1], [0, -1]];
const BISH = [[1, 1], [1, -1], [-1, 1], [-1, -1]];

/** Every square holding a piece of colour `by` that attacks square s. */
export function attackers(b, s, by) {
  const f = s & 7, r = s >> 3, out = [];
  const w = by === 'w';
  const P = w ? 'P' : 'p', N = w ? 'N' : 'n', B = w ? 'B' : 'b', R = w ? 'R' : 'r', Q = w ? 'Q' : 'q', K = w ? 'K' : 'k';
  const pr = w ? r - 1 : r + 1;
  if (pr >= 0 && pr < 8) {
    if (f > 0 && b[pr * 8 + f - 1] === P) out.push(pr * 8 + f - 1);
    if (f < 7 && b[pr * 8 + f + 1] === P) out.push(pr * 8 + f + 1);
  }
  for (const [df, dr] of KN) {
    const nf = f + df, nr = r + dr;
    if (nf >= 0 && nf < 8 && nr >= 0 && nr < 8 && b[nr * 8 + nf] === N) out.push(nr * 8 + nf);
  }
  for (const [df, dr] of KG) {
    const nf = f + df, nr = r + dr;
    if (nf >= 0 && nf < 8 && nr >= 0 && nr < 8 && b[nr * 8 + nf] === K) out.push(nr * 8 + nf);
  }
  for (const [df, dr] of ROOK) {
    let nf = f + df, nr = r + dr;
    while (nf >= 0 && nf < 8 && nr >= 0 && nr < 8) {
      const p = b[nr * 8 + nf];
      if (p !== '') { if (p === R || p === Q) out.push(nr * 8 + nf); break; }
      nf += df; nr += dr;
    }
  }
  for (const [df, dr] of BISH) {
    let nf = f + df, nr = r + dr;
    while (nf >= 0 && nf < 8 && nr >= 0 && nr < 8) {
      const p = b[nr * 8 + nf];
      if (p !== '') { if (p === B || p === Q) out.push(nr * 8 + nf); break; }
      nf += df; nr += dr;
    }
  }
  return out;
}

export function attacked(b, s, by) {
  const f = s & 7, r = s >> 3;
  const w = by === 'w';
  const P = w ? 'P' : 'p', N = w ? 'N' : 'n', B = w ? 'B' : 'b', R = w ? 'R' : 'r', Q = w ? 'Q' : 'q', K = w ? 'K' : 'k';
  const pr = w ? r - 1 : r + 1;
  if (pr >= 0 && pr < 8) {
    if (f > 0 && b[pr * 8 + f - 1] === P) return true;
    if (f < 7 && b[pr * 8 + f + 1] === P) return true;
  }
  for (const [df, dr] of KN) {
    const nf = f + df, nr = r + dr;
    if (nf >= 0 && nf < 8 && nr >= 0 && nr < 8 && b[nr * 8 + nf] === N) return true;
  }
  for (const [df, dr] of KG) {
    const nf = f + df, nr = r + dr;
    if (nf >= 0 && nf < 8 && nr >= 0 && nr < 8 && b[nr * 8 + nf] === K) return true;
  }
  for (const [df, dr] of ROOK) {
    let nf = f + df, nr = r + dr;
    while (nf >= 0 && nf < 8 && nr >= 0 && nr < 8) {
      const p = b[nr * 8 + nf];
      if (p !== '') { if (p === R || p === Q) return true; break; }
      nf += df; nr += dr;
    }
  }
  for (const [df, dr] of BISH) {
    let nf = f + df, nr = r + dr;
    while (nf >= 0 && nf < 8 && nr >= 0 && nr < 8) {
      const p = b[nr * 8 + nf];
      if (p !== '') { if (p === B || p === Q) return true; break; }
      nf += df; nr += dr;
    }
  }
  return false;
}

export function kingSq(b, colour) {
  return b.indexOf(colour === 'w' ? 'K' : 'k');
}

export function inCheck(st, colour = st.turn) {
  return attacked(st.b, kingSq(st.b, colour), other(colour));
}

function pushPawn(out, from, to, piece, cap, last, turn) {
  if (!last) { out.push({ from, to, piece, cap, promo: '', flag: '' }); return; }
  for (const t of 'qrbn') out.push({ from, to, piece, cap, promo: turn === 'w' ? t.toUpperCase() : t, flag: '' });
}

/** Moves that obey how the pieces move, before checking that the mover's king is safe. */
export function pseudo(st) {
  const { b, turn } = st, out = [];
  const w = turn === 'w';
  const mine = w ? p => p !== '' && p <= 'Z' : p => p >= 'a';
  for (let s = 0; s < 64; s++) {
    const p = b[s];
    if (!mine(p)) continue;
    const f = s & 7, r = s >> 3, t = p.toLowerCase();
    if (t === 'p') {
      const dir = w ? 1 : -1, startR = w ? 1 : 6, lastR = w ? 7 : 0, r1 = r + dir;
      if (r1 < 0 || r1 > 7) continue;
      const one = r1 * 8 + f;
      if (b[one] === '') {
        pushPawn(out, s, one, p, '', r1 === lastR, turn);
        const two = (r + 2 * dir) * 8 + f;
        if (r === startR && b[two] === '') out.push({ from: s, to: two, piece: p, cap: '', promo: '', flag: 'dp' });
      }
      for (const df of [-1, 1]) {
        const nf = f + df;
        if (nf < 0 || nf > 7) continue;
        const to = r1 * 8 + nf, q = b[to];
        if (q !== '') { if (!mine(q)) pushPawn(out, s, to, p, q, r1 === lastR, turn); }
        else if (to === st.ep) out.push({ from: s, to, piece: p, cap: w ? 'p' : 'P', promo: '', flag: 'ep' });
      }
    } else if (t === 'n' || t === 'k') {
      for (const [df, dr] of t === 'n' ? KN : KG) {
        const nf = f + df, nr = r + dr;
        if (nf < 0 || nf > 7 || nr < 0 || nr > 7) continue;
        const to = nr * 8 + nf, q = b[to];
        if (q === '' || !mine(q)) out.push({ from: s, to, piece: p, cap: q, promo: '', flag: '' });
      }
    } else {
      const dirs = t === 'r' ? ROOK : t === 'b' ? BISH : KG;
      for (const [df, dr] of dirs) {
        let nf = f + df, nr = r + dr;
        while (nf >= 0 && nf < 8 && nr >= 0 && nr < 8) {
          const to = nr * 8 + nf, q = b[to];
          if (q === '') out.push({ from: s, to, piece: p, cap: '', promo: '', flag: '' });
          else { if (!mine(q)) out.push({ from: s, to, piece: p, cap: q, promo: '', flag: '' }); break; }
          nf += df; nr += dr;
        }
      }
    }
  }
  const foe = other(turn);
  if (w) {
    if (b[4] === 'K') {
      if (st.cr.includes('K') && b[7] === 'R' && b[5] === '' && b[6] === '' &&
        !attacked(b, 4, foe) && !attacked(b, 5, foe) && !attacked(b, 6, foe)) out.push({ from: 4, to: 6, piece: 'K', cap: '', promo: '', flag: 'ck' });
      if (st.cr.includes('Q') && b[0] === 'R' && b[1] === '' && b[2] === '' && b[3] === '' &&
        !attacked(b, 4, foe) && !attacked(b, 3, foe) && !attacked(b, 2, foe)) out.push({ from: 4, to: 2, piece: 'K', cap: '', promo: '', flag: 'cq' });
    }
  } else if (b[60] === 'k') {
    if (st.cr.includes('k') && b[63] === 'r' && b[61] === '' && b[62] === '' &&
      !attacked(b, 60, foe) && !attacked(b, 61, foe) && !attacked(b, 62, foe)) out.push({ from: 60, to: 62, piece: 'k', cap: '', promo: '', flag: 'ck' });
    if (st.cr.includes('q') && b[56] === 'r' && b[57] === '' && b[58] === '' && b[59] === '' &&
      !attacked(b, 60, foe) && !attacked(b, 59, foe) && !attacked(b, 58, foe)) out.push({ from: 60, to: 58, piece: 'k', cap: '', promo: '', flag: 'cq' });
  }
  return out;
}

export function make(st, m) {
  const b = st.b.slice();
  const { from, to, piece } = m;
  const w = st.turn === 'w';
  b[from] = '';
  b[to] = m.promo || piece;
  if (m.flag === 'ep') b[to + (w ? -8 : 8)] = '';
  else if (m.flag === 'ck') { b[to + 1] = ''; b[to - 1] = w ? 'R' : 'r'; }
  else if (m.flag === 'cq') { b[to - 2] = ''; b[to + 1] = w ? 'R' : 'r'; }
  let cr = st.cr;
  if (cr) {
    if (piece === 'K') cr = cr.replace(/[KQ]/g, '');
    else if (piece === 'k') cr = cr.replace(/[kq]/g, '');
    if (from === 0 || to === 0) cr = cr.replace('Q', '');
    if (from === 7 || to === 7) cr = cr.replace('K', '');
    if (from === 56 || to === 56) cr = cr.replace('q', '');
    if (from === 63 || to === 63) cr = cr.replace('k', '');
  }
  const pawn = piece === 'P' || piece === 'p';
  return { b, turn: other(st.turn), cr, ep: m.flag === 'dp' ? (from + to) >> 1 : -1,
    half: pawn || m.cap ? 0 : st.half + 1, full: st.full + (w ? 0 : 1) };
}

export function legal(st) {
  const out = [];
  for (const m of pseudo(st)) {
    const n = make(st, m);
    if (!attacked(n.b, kingSq(n.b, st.turn), n.turn)) out.push(m);
  }
  return out;
}

export function perft(st, depth) {
  if (depth === 0) return 1;
  const moves = legal(st);
  if (depth === 1) return moves.length;
  let n = 0;
  for (const m of moves) n += perft(make(st, m), depth - 1);
  return n;
}

export function san(st, m, moves = legal(st)) {
  let s;
  if (m.flag === 'ck') s = 'O-O';
  else if (m.flag === 'cq') s = 'O-O-O';
  else {
    const t = m.piece.toUpperCase(), dest = sqName(m.to);
    if (t === 'P') s = (m.cap ? FILES[m.from & 7] + 'x' : '') + dest + (m.promo ? '=' + m.promo.toUpperCase() : '');
    else {
      const rivals = moves.filter(o => o.piece === m.piece && o.to === m.to && o.from !== m.from);
      let dis = '';
      if (rivals.length) {
        if (!rivals.some(o => (o.from & 7) === (m.from & 7))) dis = FILES[m.from & 7];
        else if (!rivals.some(o => o.from >> 3 === m.from >> 3)) dis = String((m.from >> 3) + 1);
        else dis = sqName(m.from);
      }
      s = t + dis + (m.cap ? 'x' : '') + dest;
    }
  }
  const n = make(st, m);
  if (inCheck(n)) s += legal(n).length ? '+' : '#';
  return s;
}

export const uci = m => sqName(m.from) + sqName(m.to) + (m.promo ? m.promo.toLowerCase() : '');

// ---- judging moves -------------------------------------------------------------------------------------------

export const VAL = { p: 100, n: 320, b: 330, r: 500, q: 900, k: 0 };
// Piece-square tables, written as the board looks from White's side (a8 first, h1 last).
const PST = {
  p: [0, 0, 0, 0, 0, 0, 0, 0, 50, 50, 50, 50, 50, 50, 50, 50, 10, 10, 20, 30, 30, 20, 10, 10, 5, 5, 10, 25, 25, 10, 5, 5,
    0, 0, 0, 20, 20, 0, 0, 0, 5, -5, -10, 0, 0, -10, -5, 5, 5, 10, 10, -20, -20, 10, 10, 5, 0, 0, 0, 0, 0, 0, 0, 0],
  n: [-50, -40, -30, -30, -30, -30, -40, -50, -40, -20, 0, 0, 0, 0, -20, -40, -30, 0, 10, 15, 15, 10, 0, -30, -30, 5, 15, 20, 20, 15, 5, -30,
    -30, 0, 15, 20, 20, 15, 0, -30, -30, 5, 10, 15, 15, 10, 5, -30, -40, -20, 0, 5, 5, 0, -20, -40, -50, -40, -30, -30, -30, -30, -40, -50],
  b: [-20, -10, -10, -10, -10, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 10, 10, 5, 0, -10, -10, 5, 5, 10, 10, 5, 5, -10,
    -10, 0, 10, 10, 10, 10, 0, -10, -10, 10, 10, 10, 10, 10, 10, -10, -10, 5, 0, 0, 0, 0, 5, -10, -20, -10, -10, -10, -10, -10, -10, -20],
  r: [0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 10, 10, 10, 10, 10, 5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, 0, 0, 0, 5, 5, 0, 0, 0],
  q: [-20, -10, -10, -5, -5, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 5, 5, 5, 0, -10, -5, 0, 5, 5, 5, 5, 0, -5,
    0, 0, 5, 5, 5, 5, 0, -5, -10, 5, 5, 5, 5, 5, 0, -10, -10, 0, 5, 0, 0, 0, 0, -10, -20, -10, -10, -5, -5, -10, -10, -20],
  k: [-30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20, -10, -20, -20, -20, -20, -20, -20, -10, 20, 20, 0, 0, 0, 0, 20, 20, 20, 30, 10, 0, 0, 10, 30, 20],
};
export const MATE = 100000;

/** How the position stands for the side to move, in hundredths of a pawn. */
export function evaluate(st) {
  let s = 0;
  for (let i = 0; i < 64; i++) {
    const p = st.b[i];
    if (p === '') continue;
    const w = p <= 'Z', t = w ? p.toLowerCase() : p;
    const v = VAL[t] + PST[t][w ? (7 - (i >> 3)) * 8 + (i & 7) : i];
    s += w ? v : -v;
  }
  return st.turn === 'w' ? s : -s;
}

const order = (a, b) => (b.cap ? VAL[b.cap.toLowerCase()] * 10 - VAL[b.piece.toLowerCase()] : -1) -
  (a.cap ? VAL[a.cap.toLowerCase()] * 10 - VAL[a.piece.toLowerCase()] : -1);

function quiesce(st, alpha, beta, depth) {
  const stand = evaluate(st);
  if (depth === 0 || stand >= beta) return stand;
  if (stand > alpha) alpha = stand;
  const caps = pseudo(st).filter(m => m.cap || m.promo).sort(order);
  for (const m of caps) {
    const n = make(st, m);
    if (attacked(n.b, kingSq(n.b, st.turn), n.turn)) continue;
    const v = -quiesce(n, -beta, -alpha, depth - 1);
    if (v >= beta) return v;
    if (v > alpha) alpha = v;
  }
  return alpha;
}

export function search(st, depth, alpha = -MATE * 2, beta = MATE * 2, ply = 0) {
  if (depth <= 0) {
    if (inCheck(st) && !legal(st).length) return -MATE + ply;      // a checkmate is seen even at the last move looked at
    return quiesce(st, alpha, beta, 6);
  }
  const moves = legal(st);
  if (!moves.length) return inCheck(st) ? -MATE + ply : 0;
  if (st.half >= 100) return 0;
  moves.sort(order);
  let best = -MATE * 2;
  for (const m of moves) {
    const v = -search(make(st, m), depth - 1, -beta, -alpha, ply + 1);
    if (v > best) best = v;
    if (v > alpha) alpha = v;
    if (alpha >= beta) break;
  }
  return best;
}

/** Every legal move with its true score for the mover (searched `depth` plies in all), strongest first. */
export function scoreMoves(st, depth = 3) {
  const moves = legal(st);
  return moves.map(m => ({ m, san: san(st, m, moves), score: -search(make(st, m), depth - 1, -MATE * 2, MATE * 2, 1) }))
    .sort((a, b) => b.score - a.score);
}

export function outcome(st, seen) {
  const moves = legal(st);
  if (!moves.length) return inCheck(st) ? (st.turn === 'w' ? 'black wins' : 'white wins') : 'draw: stalemate';
  if (st.half >= 100) return 'draw: fifty moves';
  if (seen && (seen.get(toFEN(st).split(' ').slice(0, 4).join(' ')) || 0) >= 3) return 'draw: repetition';
  const left = st.b.filter(p => p !== '' && p.toLowerCase() !== 'k').map(p => p.toLowerCase());
  if (!left.length || (left.length === 1 && (left[0] === 'n' || left[0] === 'b'))) return 'draw: not enough pieces';
  return '';
}

export function ascii(st) {
  const rows = [];
  for (let r = 7; r >= 0; r--) {
    let row = `${r + 1} `;
    for (let f = 0; f < 8; f++) row += ' ' + (st.b[r * 8 + f] || '.');
    rows.push(row);
  }
  rows.push('   a b c d e f g h');
  return rows.join('\n');
}

// ---- whole games ---------------------------------------------------------------------------------------------

const spot = st => toFEN(st).split(' ').slice(0, 4).join(' ');

/** A game from its moves: the position it reached, how often each position has stood, and how it ended ('' while it goes on). */
export function follow(moves) {
  let st = fromFEN(START);
  const seen = new Map([[spot(st), 1]]);
  for (const m of moves) {
    st = make(st, m);
    seen.set(spot(st), (seen.get(spot(st)) || 0) + 1);
  }
  return { st, seen, ended: outcome(st, seen) };
}

/** Moves written as "e2e4" or "e7e8q", turned back into moves. Stops at the first one the rules do not allow. */
export function fromUci(list) {
  let st = fromFEN(START);
  const out = [];
  for (const text of list) {
    const m = legal(st).find(x => uci(x) === text);
    if (!m) break;
    out.push(m);
    st = make(st, m);
  }
  return out;
}

/** Moves written as in a chess book ("Nf3", "exd4", "O-O"), turned into moves. Stops at the first one the rules do not allow. */
export function fromSan(text) {
  let st = fromFEN(START);
  const out = [];
  for (const word of text.trim().split(/\s+/)) {
    const ms = legal(st), m = ms.find(x => san(st, x, ms) === word);
    if (!m) break;
    out.push(m);
    st = make(st, m);
  }
  return out;
}
