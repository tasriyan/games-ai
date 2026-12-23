// Thin ice: which pieces can be taken for nothing, and the sentences that say so.
// Everything here is worked out by the rules. No model has a hand in it.
// The player is always White (the red coats), so "your" means White and "their" means Black.

import { VAL, MATE, attackers, attacked, kingSq, make, legal, inCheck, sqName, colourOf, other, scoreMoves } from './engine.js';

export const NAMES = { p: 'pawn', n: 'knight', b: 'bishop', r: 'rook', q: 'queen', k: 'king' };
export const THIN = 100;      // a piece is on thin ice when taking it wins at least a pawn
const WORTH = { p: 100, n: 320, b: 330, r: 500, q: 900, k: 20000 };
const worth = p => WORTH[p.toLowerCase()];
const nameAt = (b, s) => NAMES[b[s].toLowerCase()];
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

/** The cheapest piece of `side` that may take on square s, or -1. A piece that would leave its own king in check may not. */
export function cheapest(b, s, side) {
  const from = attackers(b, s, side).sort((x, y) => worth(b[x]) - worth(b[y]));
  const king = kingSq(b, side);
  for (const a of from) {
    if (king < 0) return a;
    const nb = b.slice();
    nb[s] = nb[a];
    nb[a] = '';
    if (!attacked(nb, a === king ? s : king, other(side))) return a;
  }
  return -1;
}

/**
 * What `side` comes out ahead by if it starts taking on square s and both sides keep taking there with their
 * cheapest piece for as long as it pays. In hundredths of a pawn; 0 when it is better not to take.
 */
export function exchange(b, s, side) {
  const target = b[s];
  if (target === '') return 0;
  const from = cheapest(b, s, side);
  if (from < 0) return 0;
  const nb = b.slice();
  nb[s] = nb[from];
  nb[from] = '';
  return Math.max(0, VAL[target.toLowerCase()] - exchange(nb, s, other(side)));
}

/** Pieces of `colour` on thin ice, the costliest first: the other side can take them and come out at least a pawn ahead. */
export function thinIce(b, colour) {
  const out = [], foe = other(colour);
  for (let s = 0; s < 64; s++) {
    const p = b[s];
    if (p === '' || colourOf(p) !== colour || p === 'K' || p === 'k') continue;
    const loss = exchange(b, s, foe);
    if (loss >= THIN) out.push({ sq: s, loss, by: cheapest(b, s, foe) });
  }
  return out.sort((x, y) => y.loss - x.loss);
}

/** Where a move leaves the piece that made it: what it took, what it then stands to lose, and who would take it. */
export function landing(st, m) {
  const after = make(st, m);
  const won = m.cap ? VAL[m.cap.toLowerCase()] : 0;
  const lost = m.piece === 'K' || m.piece === 'k' ? 0 : exchange(after.b, m.to, after.turn);
  return { after, won, lost, net: won - lost, by: lost ? cheapest(after.b, m.to, after.turn) : -1 };
}

/** The worth of the pieces each side still has on the ice, kings left out. */
export function material(b) {
  const out = { w: 0, b: 0 };
  for (const p of b) if (p !== '') out[colourOf(p)] += VAL[p.toLowerCase()];
  return out;
}

// ---- in words ------------------------------------------------------------------------------------------------

export function threat(b, t, mine) {
  return `${mine ? 'Your' : 'Their'} ${nameAt(b, t.sq)} on ${sqName(t.sq)} is on thin ice: ${mine ? 'their' : 'your'} ${nameAt(b, t.by)} on ${sqName(t.by)} can take it.`;
}

/** The ways out of check that the rules allow in this position, in plain words. */
export function waysOut(st) {
  const ms = legal(st), king = kingSq(st.b, st.turn), givers = attackers(st.b, king, other(st.turn));
  const ways = [];
  if (ms.some(m => m.from === king)) ways.push('step the king off it');
  if (ms.some(m => m.from !== king && !m.cap)) ways.push('put a piece in the way');
  if (ms.some(m => m.cap && (givers.includes(m.to) || m.flag === 'ep'))) ways.push('take the piece that gives check');
  return ways;
}

/** What the pond shows right now, for the player to move. `read` is 'both', 'mine' or 'off'. */
export function now(st, read, holding) {
  if (read === 'off') return inCheck(st) ? 'Check. Your king has to get out of it.' : 'Your move.';
  const b = st.b, mine = thinIce(b, 'w'), theirs = read === 'both' ? thinIce(b, 'b') : [];
  let s = '';
  if (inCheck(st)) {
    const ways = waysOut(st);
    s = 'Check: the ice is cracking under your king. ' +
      (ways.length === 1 ? `The only way out is to ${ways[0]}. ` : `You can ${ways.slice(0, -1).join(', ')} or ${ways[ways.length - 1]}. `);
  }
  if (mine.length) s += threat(b, mine[0], true) + (mine.length > 1 ? ` So ${mine.length === 2 ? 'is one more' : `are ${mine.length - 1} more`} of yours.` : '');
  if (theirs.length) s += (mine.length ? ' ' : '') + threat(b, theirs[0], false);
  if (s) return s.trim();
  return holding ? 'Solid yellow is a safe landing. Hollow yellow on cracks is a square where you would lose the piece.' : 'Your move. Nothing of yours is on thin ice.';
}

/** What a move of the player's would do, said before it is made. */
export function step(st, m) {
  const land = landing(st, m), b2 = land.after.b, what = cap(NAMES[m.piece.toLowerCase()]);
  let s = m.flag === 'ck' || m.flag === 'cq' ? 'Castle: the king goes behind the rook.'
    : `${what} to ${sqName(m.to)}${m.cap ? `, taking the ${NAMES[m.cap.toLowerCase()]}` : ''}${m.promo ? ', and it comes back a bigger piece' : ''}.`;
  if (inCheck(land.after)) s += legal(land.after).length ? ' Check.' : ' Checkmate.';
  if (land.net <= -THIN) s += ` Thin ice: their ${nameAt(b2, land.by)} on ${sqName(land.by)} can take it${m.cap && land.won ? ', and you come out behind' : ''}.`;
  else if (land.lost) s += ' They can take back, but you come out ahead or even.';
  else s += ' Safe there.';
  const left = thinIce(b2, 'w').filter(t => t.sq !== m.to);
  if (left.length) s += ` It leaves your ${left.map(t => `${nameAt(b2, t.sq)} on ${sqName(t.sq)}`).join(' and your ')} on thin ice.`;
  return s;
}

// ---- looking back --------------------------------------------------------------------------------------------

const clamp = v => Math.max(-2000, Math.min(2000, v));

/** What a move cost its mover: the best score the rules could find, less this move's. Also the move the rules liked best. */
export function judge(st, m, depth = 2) {
  const scored = scoreMoves(st, depth);
  const played = scored.find(s => s.m.from === m.from && s.m.to === m.to && s.m.promo === m.promo);
  return { loss: clamp(scored[0].score) - clamp(played ? played.score : -MATE), best: scored[0] };
}

export function costWord(loss) {
  if (loss >= 1500) return 'the game';
  if (loss >= 800) return 'about a queen';
  if (loss >= 450) return 'about a rook';
  if (loss >= 250) return 'about a knight or a bishop';
  return loss >= 150 ? 'a pawn or two' : 'less than a pawn';
}

const isMate = st => inCheck(st) && !legal(st).length;

/**
 * One costly move, in a plain sentence: what was played and what it left on thin ice.
 * `best` is the rules' strongest move there ({m, san}), `next` the move that answered it in the game, `mine`
 * whether the player made it. Returns the sentence and the square to look at.
 */
export function autopsy(st, m, best, next, mine) {
  const Mover = mine ? 'Your' : 'Their', mover = mine ? 'your' : 'their', foe = mine ? 'their' : 'your';
  const side = st.turn, land = landing(st, m), after = land.after, b2 = after.b;
  const what = m.flag === 'ck' || m.flag === 'cq' ? `${mine ? 'You' : 'They'} castled`
    : `${Mover} ${NAMES[m.piece.toLowerCase()]} went to ${sqName(m.to)}` + (m.cap ? `, taking ${foe} ${NAMES[m.cap.toLowerCase()]}` : '') +
      (m.promo ? `, and came back a ${NAMES[m.promo.toLowerCase()]}` : '');
  let why, spot = -1;
  const mates = legal(after).filter(r => isMate(make(after, r)));
  // If the game went on with one of the checkmates, that is the one to name. Otherwise it was missed.
  const mated = mates.find(r => next && r.from === next.from && r.to === next.to) || mates[0];
  if (mated) {
    why = `That let ${foe} ${NAMES[mated.piece.toLowerCase()]} give checkmate on ${sqName(mated.to)}`
      + (next && !mates.some(r => r.from === next.from && r.to === next.to) ? ', though it was not played.' : '.');
    spot = kingSq(b2, side);
  } else if (land.net <= -THIN) {
    why = `It landed on thin ice: ${foe} ${nameAt(b2, land.by)} on ${sqName(land.by)} could take it${m.cap ? ' and come out ahead' : ''}.`;
    spot = m.to;
  } else {
    const was = new Set(thinIce(st.b, side).map(t => t.sq));
    const worst = thinIce(b2, side).filter(t => t.sq !== m.to)[0];
    if (worst && !was.has(worst.sq)) {
      why = `It left ${mover} ${nameAt(b2, worst.sq)} on ${sqName(worst.sq)} on thin ice: ${foe} ${nameAt(b2, worst.by)} on ${sqName(worst.by)} could take it.`;
      spot = worst.sq;
    } else if (worst) {
      why = `${Mover} ${nameAt(b2, worst.sq)} on ${sqName(worst.sq)} was already on thin ice, and this move left it there.`;
      spot = worst.sq;
    } else if (isMate(make(st, best.m))) {
      why = `There was a checkmate to be had with the ${NAMES[best.m.piece.toLowerCase()]}, on ${sqName(best.m.to)}.`;
    } else if (best.m.cap && landing(st, best.m).net >= THIN) {
      why = `It passed up ${foe} ${NAMES[best.m.cap.toLowerCase()]} on ${sqName(best.m.to)}, which stood on thin ice.`;
    } else {
      why = `Nothing cracked straight away: the trouble lay more than one move ahead. The rules would have played ${best.san}.`;
    }
  }
  if (spot >= 0 && !mated && next && next.cap && next.to === spot) why += ' It was taken on the next move.';
  return { text: `${what}. ${why}`, spot };
}
