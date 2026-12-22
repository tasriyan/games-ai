// The rules of long nardi. Run with: node --test "tests/*.test.mjs" from the long_nardi folder.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as N from '../web/static/js/engine.js';

function rng(seed) {                       // small repeatable generator, so a failing game can be replayed
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const die = r => 1 + Math.floor(r() * 6);
const empty = () => { const s = N.newGame(); s.p[0].fill(0); s.p[1].fill(0); return s; };
const put = (s, pl, spots) => { for (const [i, n] of Object.entries(spots)) s.p[pl][+i] = n; return s; };

test('the two heads are twelve points apart on one loop', () => {
  assert.equal(N.across(1), 13);
  assert.equal(N.across(13), 1);
  assert.equal(N.across(12), 24);
  for (let i = 1; i <= 24; i++) assert.equal(N.across(N.across(i)), i);
});

test('an ordinary first roll moves one checker off the head', () => {
  const t = N.turns(N.newGame(), 0, 6, 5);
  assert.equal(t.length, 1);
  assert.equal(t[0].state.p[0][1], 14);
  assert.equal(t[0].state.p[0][12], 1);
  assert.equal(t[0].state.turns[0], 1);
});

test('first-turn 6-6, 4-4 and 3-3 let two checkers leave the head', () => {
  const six = N.turns(N.newGame(), 0, 6, 6);
  assert.equal(six.length, 1);
  assert.equal(six[0].state.p[0][7], 2);
  assert.equal(six[0].steps.length, 2);            // her head closes point 13, so only two sixes can be played

  const four = N.turns(N.newGame(), 0, 4, 4);
  assert.equal(four.length, 1);
  assert.equal(four[0].state.p[0][9], 2);

  const three = N.turns(N.newGame(), 0, 3, 3).map(t => N.key(t.state)).sort();
  assert.equal(three.length, 2);                   // 10 and 4, or two on 7
});

test('first-turn 5-5 is not an exception: one checker runs twenty', () => {
  const t = N.turns(N.newGame(), 0, 5, 5);
  assert.equal(t.length, 1);
  assert.equal(t[0].state.p[0][21], 1);
  assert.equal(t[0].state.p[0][1], 14);
});

test('after the first turn only one checker leaves the head, even on 6-6', () => {
  const s = N.newGame();
  s.turns[0] = 1;
  for (const t of N.turns(s, 0, 6, 6)) assert.ok(t.state.p[0][1] >= 14);
});

test('a point with one of her checkers is closed', () => {
  const s = put(put(empty(), 0, { 3: 15 }), 1, { [N.across(7)]: 1, 1: 14 });
  assert.equal(N.landing(s, 0, 3, 4, 1), 0);
  assert.equal(N.landing(s, 0, 3, 5, 1), 8);
});

test('both dice must be played when they can be, and the larger when only one can', () => {
  // One checker on 9. A 3 is open and a 5 is open, but either way the other die lands on closed 17: play the 5.
  const s = put(put(empty(), 0, { 9: 1, 24: 14 }), 1, { [N.across(17)]: 2, 1: 13 });
  // 24 is in home but the checker on 9 is not, so nothing bears off.
  assert.equal(N.landing(s, 0, 9, 3, 1), 12);
  assert.equal(N.landing(s, 0, 9, 5, 1), 14);
  const t = N.turns(s, 0, 5, 3);
  assert.equal(t.length, 1);
  assert.deepEqual(t[0].steps, [{ from: 9, to: 14, die: 5 }]);
  const d = N.demand(s, 0, 5, 3);
  assert.deepEqual(d, { need: 1, mustUse: 5 });
});

test('bearing off: exact point, or the rearmost checker with a bigger die', () => {
  const s = put(put(empty(), 0, { 22: 2, 24: 1 }), 1, { 20: 15 });
  s.off[0] = 12;
  assert.equal(N.landing(s, 0, 22, 3, 1), N.OFF);      // exact
  assert.equal(N.landing(s, 0, 22, 6, 1), N.OFF);      // bigger die, nothing behind it
  assert.equal(N.landing(s, 0, 24, 6, 1), 0);          // not while 22 is still occupied
  assert.equal(N.landing(s, 0, 24, 1, 1), N.OFF);
  const outside = put(put(empty(), 0, { 18: 1, 22: 14 }), 1, { 20: 15 });
  assert.equal(N.landing(outside, 0, 22, 3, 1), 0);    // one checker is still outside home
});

test('a wall of six is refused only while every one of her checkers is behind it', () => {
  // Her road 2..7 is my 14..19. Five points held; a checker on my 13... is her head, so use 15..19 + land on 14.
  const mine = { 15: 2, 16: 2, 17: 2, 18: 2, 19: 2, 8: 5 };
  const shut = put(put(empty(), 0, mine), 1, { 1: 15 });
  assert.ok(N.sealed(put(N.clone(shut), 0, { 14: 1 }), 0));
  assert.ok(!N.turns(shut, 0, 6, 1).some(t => t.state.p[0][14] > 0), 'no turn may complete the wall');

  const open = put(put(empty(), 0, mine), 1, { 1: 14, 9: 1 });   // one of hers is already past it
  assert.ok(!N.sealed(put(N.clone(open), 0, { 14: 1 }), 0));
  assert.ok(N.turns(open, 0, 6, 1).some(t => t.state.p[0][14] > 0));
});

test('the steps offered to a hand reach exactly the same positions as whole turns', () => {
  const r = rng(7);
  for (let g = 0; g < 40; g++) {
    let s = N.newGame(), pl = 0;
    for (let ply = 0; ply < 400 && s.off[0] < 15 && s.off[1] < 15; ply++) {
      const a = die(r), b = die(r);
      const whole = N.turns(s, pl, a, b);
      const want = new Set(whole.map(t => N.key(t.state)));
      const got = new Set();
      const { need, mustUse } = N.demand(s, pl, a, b);
      const walk = (st, left, hl, more, first) => {
        if (more === 0) { got.add(N.key(st)); return; }
        const opts = N.legalSteps(st, pl, left, hl, more, first ? mustUse : 0);
        assert.ok(opts.length > 0, 'a hand is never left without a step it still owes');
        for (const o of opts) {
          const k = left.indexOf(o.die);
          walk(N.step(st, pl, o.from, o.to), left.slice(0, k).concat(left.slice(k + 1)), hl - (o.from === 1 ? 1 : 0), more - 1, false);
        }
      };
      walk(s, N.diceFor(a, b), N.headAllowance(s, pl, a, b), need, true);
      assert.deepEqual([...got].sort(), [...want].sort());
      s = whole[Math.floor(r() * whole.length)].state;
      pl = 1 - pl;
    }
  }
});

function playOut(r, pick0, pick1, limit = 600) {
  let s = N.newGame(), pl = 0, plies = 0;
  while (s.off[0] < 15 && s.off[1] < 15) {
    assert.ok(plies++ < limit, 'game did not finish');
    const a = die(r), b = die(r);
    const options = N.turns(s, pl, a, b);
    assert.ok(options.length >= 1);
    s = (pl === 0 ? pick0 : pick1)(options, s, pl, r).state;
    for (const side of [0, 1]) {
      let n = s.off[side];
      for (let i = 1; i <= 24; i++) { n += s.p[side][i]; assert.ok(!(s.p[side][i] && s.p[1 - side][N.across(i)]), 'two sides on one point'); }
      assert.equal(n, 15);
    }
    assert.ok(!N.sealed(s, pl));
    pl = 1 - pl;
  }
  return { winner: s.off[0] === 15 ? 0 : 1, plies, mars: s.off[0] === 0 || s.off[1] === 0 };
}
const anyMove = (options, s, pl, r) => options[Math.floor(r() * options.length)];
const bestMove = (options, s, pl) => options.reduce((best, t) => {
  t.score = N.evaluate(t.state, pl);
  return !best || t.score > best.score ? t : best;
}, null);

test('two hundred random games all finish with the pieces accounted for', () => {
  const r = rng(11);
  let plies = 0;
  for (let g = 0; g < 200; g++) plies += playOut(r, anyMove, anyMove).plies;
  assert.ok(plies / 200 > 60);
});

test('the scored move beats a random one nearly every time', () => {
  const r = rng(23);
  let won = 0;
  const games = 60;
  for (let g = 0; g < games; g++) {
    const first = g % 2 === 0;
    const res = first ? playOut(r, bestMove, anyMove) : playOut(r, anyMove, bestMove);
    if ((res.winner === 0) === first) won++;
  }
  assert.ok(won / games >= 0.9, `won ${won} of ${games}`);
});

test('the shortlist is best first and every option carries notes', () => {
  const s = N.newGame();
  s.turns = [3, 3];
  put(s, 0, { 1: 11, 4: 1, 7: 2, 9: 1 });
  put(s, 1, { 1: 12, 5: 2, 8: 1 });
  const { options, count } = N.shortlist(s, 0, 6, 2, 4);
  assert.ok(count >= options.length && options.length >= 2);
  for (let i = 1; i < options.length; i++) assert.ok(options[i - 1].score >= options[i].score);
  for (const o of options) { assert.ok(o.notes.length > 0); assert.match(o.text, /^\d+\/(\d+|off)/); }
});
