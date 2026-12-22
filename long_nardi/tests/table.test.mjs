// The moves put on the washing line, the names of the rolls, and the check on a game kept in the browser.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as N from '../web/static/js/engine.js';
import { CALLS, callOf, HABITS, GAMES, LOOK_AT, offer, momentOf, movesText, roofName, yardWords, soundGame, soundFlock } from '../web/static/js/table.js';
import { rng, die } from './helpers.mjs';

const WHO = Object.keys(HABITS);
const freshRec = () => ({ youStuck: false, lazy: false, youWall: 0, firstHome: false, firstOff: false });

// Positions from the middle of real games, so offers are tried where there is something to choose.
function positions(seed, count) {
  const r = rng(seed), out = [];
  while (out.length < count) {
    let s = N.newGame();
    for (let t = 0; t < 60 && s.off[0] < 15 && s.off[1] < 15; t++) {
      s = N.shortlist(s, 0, die(r), die(r), 1).options[0].state;
      if (s.off[0] === 15) break;
      if (t % 4 === 1 && out.length < count) out.push({ s: N.clone(s), a: die(r), b: die(r) });
      const { options } = N.shortlist(s, 1, die(r), die(r), 3);
      s = options[Math.floor(r() * options.length)].state;
    }
  }
  return out;
}

test('every roll has a name, and no two rolls share one', () => {
  const names = new Set();
  for (let a = 1; a <= 6; a++) for (let b = 1; b <= a; b++) {
    assert.match(callOf(a, b), /^[A-Z][a-z]+(-[a-z]+)*$/, `${a}-${b}`);
    assert.equal(callOf(a, b), callOf(b, a));
    names.add(callOf(a, b));
  }
  assert.equal(names.size, 21);
  assert.equal(Object.keys(CALLS).length, 21);
  assert.equal(callOf(6, 5), 'Shesh-besh');
});

test('what a neighbour is offered is always legal, and always includes the strongest move', () => {
  const r = rng(11);
  for (const who of WHO) for (const game of Object.keys(GAMES)) for (const { s, a, b } of positions(7, 60)) {
    const legal = new Set(N.turns(s, 1, a, b).map(t => N.key(t.state)));
    const best = N.shortlist(s, 1, a, b, 1).options[0];
    const { options, count, fallback, strongest } = offer(s, who, a, b, game, r);
    assert.equal(count, legal.size);
    assert.ok(options.length >= 1 && options.length <= HABITS[who].width, `${options.length} handkerchiefs for ${who}`);
    assert.ok(options.length <= count);
    for (const o of options) assert.ok(legal.has(N.key(o.state)), 'a move the rules do not allow was offered');
    assert.equal(new Set(options.map(o => N.key(o.state))).size, options.length, 'the same move was offered twice');
    assert.equal(N.key(options[strongest].state), N.key(best.state));
    assert.ok(Number.isInteger(fallback) && fallback >= 0 && fallback < options.length);
  }
});

test('a neighbour never strays further from the strongest move than their slack allows', () => {
  const r = rng(3);
  for (const who of WHO) for (const [game, limit] of [['own', HABITS[who].slack], ['tight', GAMES.tight]]) {
    for (const { s, a, b } of positions(21, 60)) {
      const { options, strongest } = offer(s, who, a, b, game, r);
      for (const o of options) assert.ok(options[strongest].score - o.score <= limit + 1e-9, `${who} ${game}: ${options[strongest].score - o.score}`);
    }
  }
  assert.ok(HABITS.tamar.slack < HABITS.rashid.slack && HABITS.rashid.slack < HABITS.ashot.slack, 'Tamar is the hardest, Ashot the gentlest');
  assert.ok(GAMES.tight < HABITS.tamar.slack);
});

test('a loose game offers at least as many handkerchiefs as a tight one', () => {
  let tight = 0, loose = 0;
  for (const { s, a, b } of positions(5, 80)) {
    tight += offer(s, 'rashid', a, b, 'tight', rng(1)).options.length;
    loose += offer(s, 'rashid', a, b, 'loose', rng(1)).options.length;
  }
  assert.ok(loose > tight, `${loose} loose, ${tight} tight`);
});

test('the order of the handkerchiefs says nothing about which is strongest', () => {
  const r = rng(9), slots = [0, 0, 0, 0];
  for (const { s, a, b } of positions(13, 150)) {
    const { options, strongest } = offer(s, 'rashid', a, b, 'loose', r);
    if (options.length === 4) slots[strongest]++;
  }
  const total = slots.reduce((x, y) => x + y, 0);
  assert.ok(total >= 40, `only ${total} four-way choices`);
  for (const n of slots) assert.ok(n / total > 0.1 && n / total < 0.45, `strongest by slot: ${slots}`);
});

test('the favourite is the strongest move more often than not, and leans the neighbour\'s way', () => {
  const r = rng(17);
  let same = 0, total = 0;
  for (const { s, a, b } of positions(31, 120)) {
    const { options, fallback, strongest } = offer(s, 'tamar', a, b, 'own', r);
    if (options.length < 2) continue;
    total++; if (fallback === strongest) same++;
  }
  assert.ok(total > 20 && same / total > 0.5, `${same} of ${total}`);
});

test('with no move at all the only offer is to pass', () => {
  const s = N.newGame();
  s.p[0].fill(0); s.p[1].fill(0);
  s.p[1][1] = 15;                                            // her whole flock in the loft
  for (let i = 2; i <= 7; i++) s.p[0][N.across(i)] = 2;      // and your birds on her next six roofs
  s.p[0][N.across(8)] = 3;
  s.turns = [9, 9];
  const { options, count, fallback } = offer(s, 'tamar', 4, 2, 'own', rng(2));
  assert.equal(options.length, 1);
  assert.equal(options[0].steps.length, 0);
  assert.equal(fallback, 0);
  assert.equal(count, 1);
  assert.equal(momentOf(options[0], freshRec(), 4, 2), 'stuck');
  assert.equal(movesText(options[0]), 'no move');
});

test('what there is to remark on, in order of weight', () => {
  const { s, a, b } = positions(41, 1)[0];
  const o = N.shortlist(s, 1, a === b ? a % 6 + 1 : a, b, 1).options[0], never = () => 1;
  const plain = { ...o, tags: [] };
  assert.equal(momentOf(plain, { ...freshRec(), firstHome: true, firstOff: true }, 5, 3, never), 'quiet');
  assert.equal(momentOf(plain, { ...freshRec(), firstHome: true, firstOff: true }, 4, 4, never), 'double');
  assert.equal(momentOf(plain, { ...freshRec(), youWall: 5 }, 4, 4, never), 'youWall');
  assert.equal(momentOf(plain, { ...freshRec(), youWall: 5, lazy: true }, 4, 4, never), 'lazy');
  assert.equal(momentOf(plain, { ...freshRec(), youWall: 5, lazy: true, youStuck: true }, 4, 4, never), 'youStuck');
  assert.equal(momentOf({ ...plain, tags: ['head'] }, { ...freshRec(), firstHome: true, firstOff: true }, 5, 3, () => 0), 'head');
  assert.equal(momentOf({ ...plain, tags: ['head'] }, { ...freshRec(), firstHome: true, firstOff: true }, 5, 3, never), 'quiet');
  const home = N.clone(o.state); home.p[1][20] += 1;
  assert.equal(momentOf({ ...plain, state: home }, freshRec(), 5, 3, never), 'home');
  const off = N.clone(o.state); off.off[1] = 1;
  assert.equal(momentOf({ ...plain, state: off }, freshRec(), 5, 3, never), 'off');
});

test('the neighbour\'s roofs are named by the numbers on your road', () => {
  assert.equal(roofName(1), '13');
  assert.equal(roofName(13), '1');
  assert.equal(roofName(N.OFF), 'home');
  assert.equal(movesText({ steps: [{ from: 1, to: 4 }, { from: 4, to: 9 }] }), '13→16, 16→21');
  assert.equal(yardWords('a checker leaves the head, 12 still there; takes 2 new points; leaves the other side stuck on 6 of 36 rolls', 'you'),
    'a bird leaves the loft, 12 still there; takes 2 new roofs; leaves you stuck on 6 of 36 rolls');
});

test('a kept game is picked up only when it holds together', () => {
  const s = N.shortlist(N.newGame(), 0, 6, 5, 1).options[0].state;
  const land = new Array(25).fill(0);
  const good = () => ({ v: 1, id: 'g', who: 'tamar', turn: 'hers', roll: null, S: N.clone(s), rec: { land: land.slice() } });
  assert.equal(soundGame(good(), WHO), true);
  assert.equal(soundGame({ ...good(), turn: 'you', roll: [3, 3] }, WHO), true);
  assert.equal(soundGame(null, WHO), false);
  assert.equal(soundGame({ ...good(), v: 2 }, WHO), false);
  assert.equal(soundGame({ ...good(), who: 'somebody' }, WHO), false);
  assert.equal(soundGame({ ...good(), roll: [7, 1] }, WHO), false);
  assert.equal(soundGame({ ...good(), turn: 'nobody' }, WHO), false);
  const fresh = good(); fresh.S = N.newGame(); fresh.turn = 'you';
  assert.equal(soundGame(fresh, WHO), false, 'a game nobody has rolled in is not worth bringing back');
  const short = good(); short.S.p[0][1]--;
  assert.equal(soundGame(short, WHO), false, 'a bird is missing');
  const shared = good(); shared.S.p[0][1]--; shared.S.p[0][13]++;
  assert.equal(soundGame(shared, WHO), false, 'two flocks on one roof');
  const over = good(); over.S.p[0].fill(0); over.S.off[0] = 15;
  assert.equal(soundGame(over, WHO), false, 'a finished game');
  const odd = good(); odd.rec.land = [1, 2, 3];
  assert.equal(soundGame(odd, WHO), false);
});

test('the kept flock has to match the position bird for bird', () => {
  const s = N.shortlist(N.newGame(), 0, 6, 5, 1).options[0].state;
  const stacks = s.p[0].map(n => new Array(n).fill(-1));
  stacks[12] = [0];
  const flock = { birds: [{ id: 4, name: 'Halva', who: 'rashid' }], stacks, home: [] };
  assert.equal(soundFlock(flock, s), true);
  assert.equal(soundFlock({ ...flock, home: [0] }, s), false);
  assert.equal(soundFlock({ ...flock, stacks: stacks.map((st, i) => (i === 12 ? [3] : st)) }, s), false, 'a bird that is not in the flock');
  assert.equal(soundFlock({ ...flock, stacks: stacks.map((st, i) => (i === 1 ? st.slice(1) : st)) }, s), false);
  assert.equal(soundFlock(null, s), false);
});
