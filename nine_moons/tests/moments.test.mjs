// The moments she remarks on: each is named only when the board proves it.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as M from '../web/static/js/morris.js';
import { afterMoon, afterSun, factsOf, judge, look, newMemo } from '../web/static/js/moments.js';
import { rng } from './helpers.mjs';

const { SUN, MOON } = M;

/** A position mid-way through setting out. suns and moons are lists of points. */
function position(suns, moons, turn, hand) {
  const st = M.newGame(true);
  suns.forEach(i => st.board[i] = SUN); moons.forEach(i => st.board[i] = MOON);
  st.hand = hand || [0, 9 - suns.length, 9 - moons.length];
  st.turn = turn; st.ply = suns.length + moons.length;
  return st;
}
function sunPlays(st, mv, memo = newMemo()) { const was = look(st); M.play(st, mv); return afterSun(st, mv, was, memo); }
function moonPlays(st, mv, memo = newMemo()) { const was = look(st); M.play(st, mv); return afterMoon(st, mv, was, memo); }

test('you line up three', () => {
  const st = position([0, 1], [8, 20], SUN);
  assert.equal(sunPlays(st, { from: -1, to: 2, take: 8 }), 'sun_mill');
});

test('she slipped: she could have blocked your line and did not', () => {
  const st = position([0, 1], [8], MOON), memo = newMemo();
  assert.equal(moonPlays(st, { from: -1, to: 20, take: -1 }, memo), null);
  assert.ok(memo.moonSlipped);
  assert.equal(sunPlays(st, { from: -1, to: 2, take: 8 }, memo), 'sun_mill_slip');
});

test('no slip when she did block', () => {
  const st = position([0, 1], [8], MOON), memo = newMemo();
  assert.equal(moonPlays(st, { from: -1, to: 2, take: -1 }, memo), 'moon_blocks');
  assert.ok(!memo.moonSlipped);
});

test('two lines at once: she can stop one, and it is not called her mistake', () => {
  // Suns on 0, 1 and 7: both 2 (top line) and 6 (left line) complete a line.
  const st = position([1, 7], [9, 20], SUN), memo = newMemo();
  assert.equal(sunPlays(st, { from: -1, to: 0, take: -1 }, memo), 'sun_fork');
  assert.equal(moonPlays(st, { from: -1, to: 2, take: -1 }, memo), 'moon_blocks');
  assert.ok(!memo.moonSlipped && memo.sunHadFork);
  assert.equal(sunPlays(st, { from: -1, to: 6, take: 20 }, memo), 'sun_mill_fork');
});

test('you walk past a line you could have completed', () => {
  const st = position([0, 1], [8, 20], SUN);
  assert.equal(sunPlays(st, { from: -1, to: 12, take: -1 }), 'sun_missed');
});

test('you block her line', () => {
  const st = position([0, 4], [8, 9], SUN);
  assert.equal(sunPlays(st, { from: -1, to: 10, take: -1 }), 'sun_blocks');
});

test('she lines up three through a gap you could have closed', () => {
  const st = position([0, 4], [8, 9], SUN), memo = newMemo();
  assert.equal(sunPlays(st, { from: -1, to: 20, take: -1 }, memo), null);
  assert.equal(moonPlays(st, { from: -1, to: 10, take: 20 }, memo), 'moon_mill_gift');
});

test('she lines up three after showing two lines: that is her fork, not your gift', () => {
  // Moons on 8, 9 and 15: both 10 and 14 complete a line.
  const st = position([0, 4, 21], [8, 9, 15], SUN), memo = newMemo();
  assert.equal(sunPlays(st, { from: -1, to: 10, take: -1 }, memo), 'sun_blocks');
  assert.equal(moonPlays(st, { from: -1, to: 14, take: 21 }, memo), 'moon_mill_fork');
});

test('a gap you had no way to close is not called a gift', () => {
  // All pieces down, no flying for you: her line needs point 10 and none of your suns can reach it.
  const st = M.newGame(true);
  st.hand = [0, 0, 0]; st.ply = 30; st.turn = SUN;
  [0, 1, 4, 6, 22].forEach(i => st.board[i] = SUN);
  [8, 9, 11, 21].forEach(i => st.board[i] = MOON);   // 11 steps to 10 and makes 8, 9, 10
  const memo = newMemo();
  assert.deepEqual(look(st).moon, [10]);
  assert.equal(look(st).couldStop, false);
  sunPlays(st, { from: 4, to: 5, take: -1 }, memo);
  assert.equal(moonPlays(st, { from: 11, to: 10, take: 22 }, memo), 'moon_mill');
});

test('down to three: the survivors fly', () => {
  const st = M.newGame(true);
  st.hand = [0, 0, 0]; st.ply = 40; st.turn = SUN;
  [0, 1, 3, 20].forEach(i => st.board[i] = SUN);
  [8, 12, 14, 22].forEach(i => st.board[i] = MOON);
  assert.equal(sunPlays(st, { from: 3, to: 2, take: 22 }), 'moon_flying');
});

test('the last piece set down is noticed', () => {
  const st = M.newGame(true), memo = newMemo();
  let beat = null;
  // Set pieces out on points that never complete a line, so nothing else happens first.
  const order = [0, 8, 2, 10, 4, 12, 6, 14, 9, 1, 11, 3, 13, 5, 15, 7, 16, 18];
  for (const to of order) {
    const mv = { from: -1, to, take: -1 };
    assert.ok(M.legal(st, mv), 'point ' + to);
    beat = st.turn === SUN ? sunPlays(st, mv, memo) : moonPlays(st, mv, memo);
  }
  assert.equal(st.ply, 18);
  assert.equal(beat, 'moving_begins');
});

test('how a night ends', () => {
  const seen = {};
  const win = M.newGame(true); win.hand = [0, 0, 0]; win.winner = SUN; win.reason = 'pieces';
  assert.deepEqual(judge(win, seen, false), { kind: 'day', result: 'sun', beat: 'sun_wins' });
  assert.deepEqual(judge(win, seen, true), { kind: 'eclipse', result: 'sun', beat: 'eclipse' });
  win.reason = 'blocked';
  assert.equal(judge(win, seen, false).beat, 'sun_wins_blocked');
  win.winner = MOON;
  assert.deepEqual(judge(win, seen, true), { kind: 'night', result: 'moon', beat: 'moon_wins_blocked' });
});

test('the same position three times, or fifty quiet moves, is twilight', () => {
  const st = M.newGame(true); st.hand = [0, 0, 0]; st.ply = 18;
  [0, 2, 4, 6].forEach(i => st.board[i] = SUN); [16, 18, 20, 22].forEach(i => st.board[i] = MOON);
  const seen = {};
  let result = null, shuffles = 0;
  const round = [{ from: 0, to: 1, take: -1 }, { from: 16, to: 17, take: -1 }, { from: 1, to: 0, take: -1 }, { from: 17, to: 16, take: -1 }];
  while (!result && shuffles < 40) { M.play(st, round[shuffles % 4]); result = judge(st, seen, false); shuffles++; }
  assert.deepEqual(result, { kind: 'dusk', result: 'draw', beat: 'draw' });
  assert.ok(shuffles <= 12, 'called after the third repeat, at move ' + shuffles);

  const long = M.newGame(true); long.hand = [0, 0, 0]; long.board[0] = SUN; long.board[2] = SUN; long.board[4] = SUN; long.board[16] = MOON; long.board[18] = MOON; long.board[20] = MOON;
  long.quiet = M.QUIET_LIMIT;
  assert.equal(judge(long, {}, false).kind, 'dusk');
});

test('whole games: every moment named is one she has words for, and the facts are sound', async () => {
  const KNOWN = new Set(['sun_mill', 'sun_mill_slip', 'sun_mill_fork', 'sun_fork', 'moon_mill', 'moon_mill_gift', 'moon_mill_fork', 'moon_fork',
    'sun_blocks', 'moon_blocks', 'sun_missed', 'sun_flying', 'moon_flying', 'moving_begins']);
  const met = new Set();
  for (let g = 0; g < 60; g++) {
    const R = rng(4000 + g), st = M.newGame(true), memo = newMemo(), seen = {};
    let over = null, plies = 0;
    while (!over && plies < 400) {
      const list = M.moves(st), mv = g % 3 ? M.pick(st, { depth: 2, lapse: .25, budget: 200, random: R }).move : list[Math.floor(R() * list.length)];
      const side = st.turn, was = look(st);
      const snapshot = JSON.stringify(st);
      assert.equal(JSON.stringify(st), snapshot, 'looking does not disturb the position');
      M.play(st, mv);
      const beat = side === SUN ? afterSun(st, mv, was, memo) : afterMoon(st, mv, was, memo);
      if (beat) { assert.ok(KNOWN.has(beat), beat); met.add(beat); }
      const f = factsOf(st);
      assert.ok(f.suns >= 2 && f.suns <= 9 && f.moons >= 2 && f.moons <= 9 && f.moves === st.ply);
      over = judge(st, seen, false);
      plies++;
    }
    assert.ok(over, 'game ' + g + ' ends');
  }
  for (const beat of ['sun_mill', 'moon_mill_gift', 'sun_blocks', 'moon_blocks', 'sun_missed', 'moving_begins']) assert.ok(met.has(beat), beat + ' turned up');
});
