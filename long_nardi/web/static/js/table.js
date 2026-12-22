// What is said and offered at the table: the names of the rolls, each neighbour's habits, the moves
// put on the washing line and what each of them gives the neighbour to remark on. No page in here.
import * as N from './engine.js';

// What the yard shouts for each roll. One common set; families say them differently.
export const CALLS = { 11: 'Hep-yek', 21: 'Du-yek', 22: 'Dubara', 31: 'Se-yek', 32: 'Se-ba-du', 33: 'Du-se', 41: 'Char-yek',
  42: 'Char-du', 43: 'Char-se', 44: 'Dort-char', 51: 'Panj-yek', 52: 'Panj-du', 53: 'Panj-se', 54: 'Panj-char',
  55: 'Du-besh', 61: 'Shesh-yek', 62: 'Shesh-du', 63: 'Shesh-se', 64: 'Shesh-char', 65: 'Shesh-besh', 66: 'Du-shesh' };
export const callOf = (a, b) => CALLS[Math.max(a, b) * 10 + Math.min(a, b)];

// A neighbour's temper lives here, in code. A small model asked to "be a wall-builder" mostly picks the
// same move as one asked to be a runner, and it picks the strongest move well under half the time. So:
//   likes   which kinds of move go on the line
//   width   how many handkerchiefs at most
//   slack   how far below the rules' best move a handkerchief may score. This is what makes a neighbour
//           hard or gentle: with no limit, a model choosing among four moves is beaten by mars in a
//           third of its games; with a small one, it plays about as well as the rules alone.
export const HABITS = {
  tamar: { width: 3, slack: 3, likes: { wall: 3, spread: 1 } },
  rashid: { width: 4, slack: 6, likes: { run: 3, head: 1.2 } },
  ashot: { width: 4, slack: 10, likes: { head: -2.5, stack: 1, spread: 0.8 } },
};
// The setting "the neighbour's game": their own slack, or one for everybody.
export const GAMES = { own: null, tight: 1.5, loose: Infinity };
export const LOOK_AT = 6;      // how many of the rules' best moves a neighbour looks through

const suits = (likes, o, rank) => -rank * 1.1 + o.tags.reduce((v, tag) => v + (likes[tag] || 0), 0);

// The moves a neighbour chooses from on one roll. The rules' strongest move is always among them; the
// rest are the ones that suit the neighbour best among those close enough to it. They come back
// shuffled, so the order says nothing about which is strongest. `fallback` is the one played when no
// model answers: the neighbour's favourite.
export function offer(s, who, a, b, game = 'own', rnd = Math.random) {
  const habit = HABITS[who], slack = GAMES[game] ?? habit.slack;
  const { options: top, count } = N.shortlist(s, 1, a, b, LOOK_AT);
  const ranked = top.filter(o => top[0].score - o.score <= slack).map((o, k) => ({ o, k, v: suits(habit.likes, o, k) }));
  const kept = [ranked[0]].concat(ranked.slice(1).sort((x, y) => y.v - x.v).slice(0, habit.width - 1));
  let favourite = kept[0], most = -Infinity;
  for (const r of kept) { const v = r.v + rnd() * 0.8; if (v > most) { most = v; favourite = r; } }
  for (let i = kept.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [kept[i], kept[j]] = [kept[j], kept[i]]; }
  return { options: kept.map(r => r.o), count, fallback: kept.indexOf(favourite), strongest: kept.findIndex(r => r.k === 0) };
}

// What one of the neighbour's moves gives them to remark on. `rec` is what has happened in the game so far.
export function momentOf(o, rec, a, b, rnd = Math.random) {
  if (!o.steps.length) return 'stuck';
  if (rec.youStuck) return 'youStuck';
  if (rec.lazy) return 'lazy';
  if (rec.youWall >= 4) return 'youWall';
  const after = o.state;
  let home = 0;
  for (let i = 19; i <= 24; i++) home += after.p[1][i];
  if (o.tags.includes('wall') && N.wall(after, 1) >= 3) return 'wall';
  if (after.off[1] && !rec.firstOff) return 'off';
  if (home && !rec.firstHome) return 'home';
  if (a === b) return 'double';
  if (o.tags.includes('head') && rnd() < 0.4) return 'head';
  return 'quiet';
}

// The neighbour's roofs are named by the numbers on your road, since those are the ones painted on the yard.
export const roofName = i => (i === N.OFF ? 'home' : String(N.across(i)));
export const movesText = o => o.steps.map(s => `${roofName(s.from)}→${roofName(s.to)}`).join(', ') || 'no move';

// The rules write their notes in board words. The yard has its own.
export const yardWords = (text, other) => text.replace('the other side', other).replace(/the head/g, 'the loft')
  .replace(/checkers/g, 'birds').replace(/checker/g, 'bird').replace(/points/g, 'roofs').replace(/point/g, 'roof');

// Whether a game kept in the browser can be picked up again: both flocks whole, nobody finished, no roof shared.
export function soundGame(g, neighbours) {
  const whole = n => Number.isInteger(n) && n >= 0;
  if (!g || g.v !== 1 || !neighbours.includes(g.who) || typeof g.id !== 'string' || !g.S || !g.rec) return false;
  const s = g.S;
  if (!Array.isArray(s.p) || s.p.length !== 2 || !Array.isArray(s.off) || !Array.isArray(s.turns)) return false;
  for (let pl = 0; pl < 2; pl++) {
    const row = s.p[pl];
    if (!Array.isArray(row) || row.length !== 25 || !row.every(whole) || row[0] !== 0 || !whole(s.off[pl]) || !whole(s.turns[pl])) return false;
    if (row.reduce((x, y) => x + y, 0) + s.off[pl] !== N.CHECKERS || s.off[pl] >= N.CHECKERS) return false;
  }
  for (let i = 1; i <= 24; i++) if (s.p[0][i] && s.p[1][N.across(i)]) return false;
  if (!Array.isArray(g.rec.land) || g.rec.land.length !== 25 || !g.rec.land.every(whole)) return false;
  if (g.roll != null && !(Array.isArray(g.roll) && g.roll.length === 2 && g.roll.every(d => Number.isInteger(d) && d >= 1 && d <= 6))) return false;
  if (g.turn !== 'you' && g.turn !== 'hers') return false;
  return s.turns[0] + s.turns[1] > 0 || !!g.roll;
}

// Whether the kept record of which bird stands where still matches the position.
export function soundFlock(f, s) {
  if (!f || !Array.isArray(f.birds) || f.birds.length > N.CHECKERS || !Array.isArray(f.stacks) || f.stacks.length !== 25 || !Array.isArray(f.home)) return false;
  const known = k => Number.isInteger(k) && k >= -1 && k < f.birds.length;
  if (!f.birds.every(b => b && typeof b.name === 'string' && typeof b.who === 'string')) return false;
  if (f.home.length !== s.off[0] || !f.home.every(known)) return false;
  return f.stacks.every((stack, i) => Array.isArray(stack) && stack.length === s.p[0][i] && stack.every(known));
}
