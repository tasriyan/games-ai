// The far bank: who plays the navy coats, and which moves each of them is offered.
// The rules score every legal move. An opponent is then offered a few of them on the slate: usually the
// strongest, plus the ones that suit their temper, as long as those are not much worse than the strongest.
// How much worse, how many, and how far ahead the rules look is the opponent's level.

import { scoreMoves, legal, make, inCheck, kingSq, sqName } from './engine.js';
import { NAMES, THIN, landing, exchange, costWord } from './ice.js';

export const LEVELS = [-2, -1, 0, 1, 2];
export const LEVEL_NAMES = { '-2': 'gentlest', '-1': 'gentler', 0: 'their own game', 1: 'sharper', 2: 'sharpest' };
const MATED = 2000;
const clampScore = v => Math.max(-MATED, Math.min(MATED, v));

// depth: how many moves ahead the rules look when they score.  slack: how much worse than the strongest a move may
// be and still go on the slate, in hundredths of a pawn.  size: how many moves go on the slate.
// keep: how often the strongest move is on the slate at all.
// wary: they will not play a move that lets you give checkmate on the spot, if there is any other. Looking one move
// ahead does not show that, and without it one trick (queen and bishop at the weak pawn by the king) wins every game.
// gives: how far behind they have to be, two turns running, before they give the game up (0: never).
// hints: what the model is told about a move besides what it does: nothing, that it can be taken, or its full cost.
// The levels were set by playing each one against the stand-in players in tests/tune.mjs. Looking two moves ahead
// is already too much for a beginner, so Nils and Greta look one move ahead and differ in what they are shown.
export const BANK = {
  nils: {
    name: 'Nils', short: 'Nine years old. Takes whatever he can reach and forgets what he left behind.',
    hints: 'none', gives: 1100,
    levels: [
      { depth: 1, slack: 800, size: 4, keep: 0.3 },
      { depth: 1, slack: 650, size: 4, keep: 0.4 },
      { depth: 1, slack: 550, size: 4, keep: 0.5 },
      { depth: 1, slack: 480, size: 4, keep: 0.6, wary: true },
      { depth: 1, slack: 400, size: 4, keep: 0.7, wary: true },
    ],
    taste: f => (f.cap ? 4 : 0) + (f.check ? 3 : 0) + (f.piece === 'q' ? 1.5 : 0) + (f.forward ? 0.5 : 0),
  },
  greta: {
    name: 'Greta', short: 'Minds the tea urn. Brings everyone out, keeps them guarded, puts her king away early.',
    hints: 'danger', gives: 1400,
    levels: [
      { depth: 1, slack: 600, size: 4, keep: 0.4, wary: true },
      { depth: 1, slack: 500, size: 4, keep: 0.5, wary: true },
      { depth: 1, slack: 420, size: 3, keep: 0.6, wary: true },
      { depth: 1, slack: 330, size: 3, keep: 0.7, wary: true },
      { depth: 1, slack: 200, size: 3, keep: 0.9, wary: true },
    ],
    taste: f => (f.castle ? 4 : 0) + (f.develops ? 3 : 0) + (f.escapes ? 2 : 0) + (f.centre ? 1 : 0) - (f.hangs ? 3 : 0),
  },
  ferryman: {
    name: 'The Ferryman', short: 'Out of work until the thaw. Goes straight across the water at your king.',
    hints: 'full', gives: 0,
    levels: [
      { depth: 2, slack: 150, size: 3, keep: 0.75 },
      { depth: 2, slack: 90, size: 3, keep: 1 },
      { depth: 3, slack: 60, size: 3, keep: 1 },
      { depth: 3, slack: 35, size: 3, keep: 1 },
      { depth: 3, slack: 20, size: 2, keep: 1 },
    ],
    taste: f => (f.check ? 3 : 0) + (f.nearKing ? 2 : 0) + (f.cap ? 1.5 : 0) + (f.forward ? 1 : 0),
  },
};

export const levelOf = (who, level) => BANK[who].levels[Math.max(-2, Math.min(2, level | 0)) + 2];

/** What a move does, as the opponent's temper would notice it. */
export function features(st, m) {
  const land = landing(st, m);
  const after = land.after, t = m.piece.toLowerCase(), white = st.turn === 'w';
  const king = kingSq(after.b, after.turn);
  const near = Math.max(Math.abs((king & 7) - (m.to & 7)), Math.abs((king >> 3) - (m.to >> 3))) <= 2;
  const check = inCheck(after);
  return {
    piece: t, cap: m.cap, promo: m.promo, check, mate: check && !legal(after).length,
    castle: m.flag === 'ck' || m.flag === 'cq',
    develops: (t === 'n' || t === 'b') && m.from >> 3 === (white ? 0 : 7),
    centre: t === 'p' && (m.to & 7) >= 2 && (m.to & 7) <= 5,
    forward: white ? m.to >> 3 > m.from >> 3 : m.to >> 3 < m.from >> 3,
    escapes: exchange(st.b, m.from, after.turn) >= THIN && land.net > -THIN,
    hangs: land.net <= -THIN, nearKing: near,
  };
}

/** A move in plain words. `whose` is "your" on the slate the player reads, and "the player's" when a model is told. */
export function note(m, f, whose = 'your') {
  const name = NAMES[f.piece], to = sqName(m.to);
  let s;
  if (f.castle) s = 'tucks the king away behind a rook';
  else if (m.promo) s = `a pawn reaches ${whose} bank and comes back a ${NAMES[m.promo.toLowerCase()]}`;
  else if (m.cap) s = `${name} takes ${whose} ${NAMES[m.cap.toLowerCase()]} on ${to}`;
  else if (f.escapes) s = `steps the ${name} off thin ice, to ${to}`;
  else if (f.develops) s = `brings a ${name} out to ${to}`;
  else if (f.piece === 'p') s = `pushes a pawn to ${to}`;
  else s = `${name} to ${to}`;
  if (f.mate) s += ', and that is checkmate';
  else if (f.check) s += ', with check';
  return s;
}

/** What the model is told about a move: what it does, and as much of its cost as this opponent is let in on. */
function tell(item, f, hints) {
  let s = note(item.m, f, "the player's");
  if (hints === 'full') {
    if (item.strongest) s += ' (the soundest move here)';
    else if (item.loss >= 150) s += ` (gives up ${costWord(item.loss)})`;
    else if (f.hangs) s += ' (it can be taken there)';
  } else if (hints === 'danger' && f.hangs) s += ' (it can be taken there)';
  return s;
}

/** What kind of remark a move is worth. */
const momentOf = f => (f.mate ? 'mate' : f.check ? 'check' : f.cap ? 'took' : f.promo ? 'promo' : f.castle ? 'castle' : 'quiet');

/** Whether a move lets the other side give checkmate with their very next move. */
export function letsMate(st, m) {
  const after = make(st, m);
  return legal(after).some(reply => { const then = make(after, reply); return inCheck(then) && !legal(then).length; });
}

/**
 * The slate for this opponent in this position.
 * Returns { menu, top }: menu is [{m, san, loss, strongest, note, tell, moment, piece, taste}] in shuffled order,
 * and top is how the position stands for them after the strongest move (hundredths of a pawn; negative is behind).
 */
export function offer(st, who, level, rand = Math.random) {
  const o = BANK[who], L = levelOf(who, level);
  let scored = scoreMoves(st, L.depth).map(s => ({ m: s.m, san: s.san, score: clampScore(s.score) }));
  if (!scored.length) return { menu: [], top: 0 };
  if (L.wary && L.depth < 2) {
    scored = scored.map(s => (letsMate(st, s.m) ? { ...s, score: -MATED } : s)).sort((x, y) => y.score - x.score);
  }
  const top = scored[0].score;
  const all = scored.map((s, i) => {
    const f = features(st, s.m);
    const item = { m: s.m, san: s.san, loss: top - s.score, strongest: i === 0, note: note(s.m, f), moment: momentOf(f),
      piece: s.m.cap ? NAMES[s.m.cap.toLowerCase()] : '', taste: o.taste(f) + rand() * 0.6 };
    item.tell = tell(item, f, o.hints);
    return item;
  });
  const rest = all.slice(1).filter(s => s.loss <= L.slack).sort((a, b) => b.taste - a.taste);
  const menu = rand() < L.keep || !rest.length ? [all[0], ...rest.slice(0, L.size - 1)] : rest.slice(0, L.size);
  for (let i = menu.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [menu[i], menu[j]] = [menu[j], menu[i]];
  }
  return { menu, top };
}

/** The pond's own choice from a slate, used when no model answers: mostly the move that suits the opponent, sometimes another. */
export function standIn(menu, rand = Math.random) {
  if (rand() < 0.6) return menu.indexOf(menu.reduce((a, b) => (b.taste > a.taste ? b : a)));
  return Math.floor(rand() * menu.length);
}

/** Whether this opponent gives the game up: hopelessly behind on this turn and on their turn before it, and not about to be mated. */
export function givesUp(who, top, before) {
  const limit = BANK[who].gives;
  const hopeless = v => typeof v === 'number' && v <= -limit && v > -1900;
  return limit > 0 && hopeless(top) && hopeless(before);
}
