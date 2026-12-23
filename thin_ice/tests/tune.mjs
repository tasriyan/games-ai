// Plays the three opponents against a stand-in beginner, to see how hard each level really is.
// Not a test: run it by hand when a slate is changed.
//
//   node tests/tune.mjs                      every opponent at every level, 60 games each
//   node tests/tune.mjs --who nils --games 200
//   node tests/tune.mjs --strongest 0.6      the opponent takes the rules' strongest move this often when it is on the slate
//
// The stand-in plays the red coats the way a beginner who reads the ice might: it takes a piece that stands on
// thin ice most of the time, steps its own piece off thin ice more often than not, usually avoids landing on a
// hollow mark, and otherwise moves almost at random. It does not plan, and it only finds a checkmate when one
// is a single move away. The careful stand-in (--skill careful) reads the ice nearly every time, and mostly
// also looks at what a move leaves behind. Real people are not like either, so take the numbers as a guide.

import { START, fromFEN, toFEN, legal, make, inCheck, outcome, uci } from '../web/static/js/engine.js';
import { THIN, landing, thinIce } from '../web/static/js/ice.js';
import { BANK, LEVELS, LEVEL_NAMES, offer, standIn, givesUp } from '../web/static/js/bank.js';
import { rng } from './helpers.mjs';

export const SKILLS = {
  beginner: { mate: 0.5, take: 0.75, save: 0.6, look: 0.8, leave: 0 },
  careful: { mate: 0.8, take: 0.95, save: 0.9, look: 0.97, leave: 0.8 },
};
export const SKILL = SKILLS.beginner;
const MAX_PLIES = 300;

const pickOne = (list, rand) => list[Math.floor(rand() * list.length)];

/** The stand-in beginner's move. */
export function beginner(st, rand, skill = SKILL) {
  const moves = legal(st);
  const mates = moves.filter(m => { const n = make(st, m); return inCheck(n) && !legal(n).length; });
  if (mates.length && rand() < skill.mate) return pickOne(mates, rand);
  const lands = moves.map(m => ({ m, land: landing(st, m) }));
  const wins = lands.filter(x => x.m.cap && x.land.net >= THIN).sort((a, b) => b.land.net - a.land.net);
  if (wins.length && rand() < skill.take) return wins[0].m;
  const mine = thinIce(st.b, st.turn);
  if (mine.length && rand() < skill.save) {
    const saves = lands.filter(x => x.m.from === mine[0].sq && x.land.net > -THIN);
    if (saves.length) return pickOne(saves, rand).m;
  }
  const safe = lands.filter(x => x.land.net > -THIN);
  let pool = safe.length && rand() < skill.look ? safe : lands;
  if (rand() < skill.leave) {
    const tidy = pool.filter(x => !thinIce(x.land.after.b, st.turn).some(t => t.sq !== x.m.to));
    if (tidy.length) pool = tidy;
  }
  // A beginner's leanings: the middle pawns and the pieces come out, the king stays put unless he castles.
  const weight = ({ m }) => {
    const t = m.piece.toLowerCase(), file = m.to & 7, home = st.turn === 'w' ? 0 : 7;
    if (m.flag === 'ck' || m.flag === 'cq') return 4;
    if (t === 'k') return 0.3;
    if (t === 'p') return file === 3 || file === 4 ? 3 : file === 0 || file === 7 ? 0.7 : 1.2;
    if ((t === 'n' || t === 'b') && m.from >> 3 === home) return 3;
    return 1;
  };
  let total = 0;
  for (const x of pool) total += weight(x);
  let roll = rand() * total;
  for (const x of pool) { roll -= weight(x); if (roll <= 0) return x.m; }
  return pool[pool.length - 1].m;
}

/** How the opponent picks from the slate in a trial: the strongest move this often when it is there, otherwise as the pond's own rules would. */
export function picker(strongest) {
  return (menu, rand) => {
    const best = menu.findIndex(o => o.strongest);
    if (strongest != null && best >= 0 && rand() < strongest) return best;
    return standIn(menu, rand);
  };
}

/** One game. Returns { result: 'won' | 'lost' | 'draw' | 'unfinished' (as the beginner saw it), how, plies, positions }. */
export function playGame(who, level, rand, pick = picker(null), skill = SKILL) {
  let st = fromFEN(START);
  const seen = new Map(), tops = {}, positions = [];
  const spot = s => toFEN(s).split(' ').slice(0, 4).join(' ');
  seen.set(spot(st), 1);
  for (let ply = 0; ply < MAX_PLIES; ply++) {
    const ended = outcome(st, seen);
    if (ended) return { result: ended === 'white wins' ? 'won' : ended === 'black wins' ? 'lost' : 'draw', how: ended, plies: ply, positions };
    let m;
    if (st.turn === 'w') m = beginner(st, rand, skill);
    else {
      const { menu, top } = offer(st, who, level, rand);
      tops[ply] = top;
      if (givesUp(who, top, tops[ply - 2])) return { result: 'won', how: 'gave up', plies: ply, positions };
      positions.push(toFEN(st));
      m = menu[pick(menu, rand)].m;
    }
    st = make(st, m);
    seen.set(spot(st), (seen.get(spot(st)) || 0) + 1);
  }
  return { result: 'unfinished', how: 'too long', plies: MAX_PLIES, positions };
}

function main() {
  const args = process.argv.slice(2);
  const arg = (name, fallback) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : fallback; };
  const games = Number(arg('games', 60)), seed = Number(arg('seed', 7)), strongest = arg('strongest', null);
  const whos = arg('who', null) ? [arg('who')] : Object.keys(BANK);
  const levels = arg('level', null) != null ? [Number(arg('level'))] : LEVELS;
  const pick = picker(strongest == null ? null : Number(strongest));
  const skill = SKILLS[arg('skill', 'beginner')] || SKILL;
  console.log(`${games} games each, stand-in ${arg('skill', 'beginner')} ${JSON.stringify(skill)}, strongest ${strongest ?? "as the pond's own rules"}`);
  console.log('opponent      level            beginner won  (gave up)  lost  drawn  unfinished  moves');
  for (const who of whos) for (const level of levels) {
    const rand = rng(seed * 1000 + level * 17 + who.length);
    const tally = { won: 0, lost: 0, draw: 0, unfinished: 0 };
    let gaveUp = 0, plies = 0;
    const started = Date.now();
    for (let i = 0; i < games; i++) {
      const g = playGame(who, level, rand, pick, skill);
      tally[g.result]++;
      if (g.how === 'gave up') gaveUp++;
      plies += g.plies;
    }
    const pct = n => String(Math.round(100 * n / games)).padStart(3) + '%';
    console.log(`${BANK[who].name.padEnd(13)} ${LEVEL_NAMES[level].padEnd(16)} ${pct(tally.won)}          ${pct(gaveUp)}       ${pct(tally.lost)}  ${pct(tally.draw)}  ${pct(tally.unfinished)}        ${Math.round(plies / games / 2)}   (${((Date.now() - started) / 1000).toFixed(0)} s)`);
  }
}

if (process.argv[1] && import.meta.url.endsWith(process.argv[1].replace(/\\/g, '/').split('/').pop())) main();
