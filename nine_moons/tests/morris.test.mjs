// The rules of Nine Moons and the Moon's play. Run from the nine_moons folder with: npm test
import test from 'node:test';
import assert from 'node:assert/strict';
import * as M from '../web/static/js/morris.js';
import { styleFor } from '../web/static/js/sky.js';
import { rng } from './helpers.mjs';

const { SUN, MOON } = M;

test('the board: 24 points, 32 lines between them, 16 lines of three', () => {
  assert.equal(M.ADJ.length, 24);
  assert.equal(M.ADJ.reduce((n, a) => n + a.length, 0), 64);
  for (let i = 0; i < 24; i++) for (const j of M.ADJ[i]) assert.ok(M.ADJ[j].includes(i), 'adjacency is mutual');
  assert.equal(M.MILLS.length, 16);
  for (const m of M.MILLS) assert.ok(M.ADJ[m[0]].includes(m[1]) && M.ADJ[m[1]].includes(m[2]), 'a line is three points in a row');
  for (let i = 0; i < 24; i++) assert.equal(M.MILLS.filter(m => m.includes(i)).length, 2, 'every point is on two lines');
});

test('completing a line lets you take a piece, and unplay puts it back', () => {
  const st = M.newGame(true);
  st.board[0] = SUN; st.board[1] = SUN; st.board[8] = MOON; st.board[9] = MOON; st.hand = [0, 7, 7];
  assert.ok(M.closes(st.board, -1, 2, SUN));
  assert.ok(!M.closes(st.board, -1, 3, SUN));
  assert.deepEqual(M.closers(st, SUN), [2]);
  const mv = M.moves(st).filter(m => m.to === 2);
  assert.deepEqual(mv.map(m => m.take).sort((a, b) => a - b), [8, 9], 'either moon may be taken');
  assert.ok(M.legal(st, { from: -1, to: 2, take: 8 }));
  assert.ok(!M.legal(st, { from: -1, to: 2, take: -1 }), 'a completed line must take a piece');
  assert.ok(!M.legal(st, { from: -1, to: 3, take: 8 }), 'no line, no capture');
  const undo = M.play(st, mv[0]);
  assert.equal(st.board[mv[0].take], 0); assert.equal(st.turn, MOON); assert.equal(st.hand[SUN], 6);
  M.unplay(st, undo);
  assert.equal(st.board[8], MOON); assert.equal(st.board[2], 0); assert.equal(st.turn, SUN); assert.equal(st.hand[SUN], 7);
});

test('a piece in a line is safe unless every piece is in one', () => {
  const st = M.newGame(true);
  [0, 1].forEach(i => st.board[i] = SUN);
  [8, 9, 10, 20].forEach(i => st.board[i] = MOON);   // 8, 9, 10 is a line; 20 is loose
  st.hand = [0, 5, 5];
  assert.deepEqual(M.takeable(st, MOON), [20]);
  st.board[20] = 0;
  assert.deepEqual(M.takeable(st, MOON), [8, 9, 10]);
});

test('moving, and flying with three pieces left', () => {
  const st = M.newGame(true); st.hand = [0, 0, 0];
  [0, 2, 4].forEach(i => st.board[i] = SUN); [8, 10, 12, 14].forEach(i => st.board[i] = MOON);
  assert.equal(M.phase(st, SUN), 'fly'); assert.equal(M.phase(st, MOON), 'move');
  assert.equal(M.steps(st, SUN).length, 3 * 17);
  st.flying = false;
  assert.equal(M.phase(st, SUN), 'move');
  assert.deepEqual(M.steps(st, SUN).map(s => s.join('>')).sort(), ['0>1', '0>7', '2>1', '2>3', '4>3', '4>5'].sort());
});

test('leaving the other side without a move wins', () => {
  const st = M.newGame(false); st.hand = [0, 0, 0];
  st.board[0] = MOON; st.board[1] = SUN; st.board[7] = SUN; st.board[9] = SUN;
  st.board[16] = MOON; st.board[17] = SUN; st.board[23] = SUN;
  st.board[18] = MOON; st.board[19] = SUN;
  st.board[4] = SUN; st.turn = SUN;
  const undo = M.play(st, { from: 4, to: 5, take: -1 });
  assert.equal(st.winner, SUN); assert.equal(st.reason, 'blocked');
  M.unplay(st, undo); assert.equal(st.winner, 0);
});

test('400 games of random legal moves: nothing breaks and every game ends', () => {
  const snapshot = st => JSON.stringify([st.board, st.hand, st.turn, st.winner, st.reason, st.quiet, st.ply]);
  const ended = { 1: 0, 2: 0, draw: 0 };
  for (let g = 0; g < 400; g++) {
    const R = rng(1000 + g), st = M.newGame(g % 2 === 0);
    let plies = 0;
    while (!st.winner && st.quiet < M.QUIET_LIMIT && plies < 2000) {
      const list = M.moves(st);
      assert.ok(list.length > 0, 'the side to play always has a move unless the game is over');
      const mv = list[Math.floor(R() * list.length)];
      const before = snapshot(st);
      const undo = M.play(st, mv);
      const after = snapshot(st);
      M.unplay(st, undo);
      assert.equal(snapshot(st), before, 'unplay restores the position');
      M.play(st, mv);
      assert.equal(snapshot(st), after);
      for (const s of [SUN, MOON]) { assert.ok(M.total(st, s) <= 9 && M.total(st, s) >= 2); assert.ok(st.hand[s] >= 0); }
      if (mv.take >= 0) assert.equal(st.board[mv.take], 0);
      plies++;
    }
    assert.ok(st.winner || st.quiet >= M.QUIET_LIMIT, 'ends by a win or by fifty quiet moves');
    if (st.winner) {
      ended[st.winner]++;
      const loser = M.other(st.winner);
      assert.ok(M.total(st, loser) < 3 || M.steps(st, loser).length === 0);
    } else ended.draw++;
  }
  assert.ok(ended[1] > 50 && ended[2] > 50, 'both sides win some: ' + JSON.stringify(ended));
});

/** Play `games` games between two ways of choosing a move. 'random' plays any legal move. */
function match(sunOpts, moonOpts, games, seed) {
  const tally = { sun: 0, moon: 0, draw: 0 };
  for (let g = 0; g < games; g++) {
    const R = rng(seed + g), st = M.newGame(true);
    let plies = 0;
    while (!st.winner && st.quiet < M.QUIET_LIMIT && plies < 600) {
      const opts = st.turn === SUN ? sunOpts : moonOpts;
      let mv;
      if (opts === 'random') { const l = M.moves(st); mv = l[Math.floor(R() * l.length)]; }
      else mv = M.pick(st, { ...opts, random: R }).move;
      assert.ok(M.legal(st, mv), 'every move chosen is legal');
      M.play(st, mv); plies++;
    }
    tally[st.winner === SUN ? 'sun' : st.winner === MOON ? 'moon' : 'draw']++;
  }
  return tally;
}

test('she completes a line when she can', () => {
  const st = M.newGame(true);
  st.board[8] = MOON; st.board[9] = MOON; st.board[0] = SUN; st.board[4] = SUN; st.hand = [0, 7, 7]; st.turn = MOON;
  for (let d = 1; d <= 2; d++) {
    const c = M.pick(st, { depth: d, budget: 2000 });
    assert.equal(c.move.to, 10, 'takes the line at depth ' + d);
    assert.ok(c.move.take >= 0);
  }
  // Looking further she may open a second line first, but she must still come out a piece ahead.
  for (let d = 3; d <= 5; d++) assert.ok(M.pick(st, { depth: d, budget: 4000 }).value >= 100, 'wins a piece at depth ' + d);
});

test('she blocks your line when she looks two moves ahead or more', () => {
  const st = M.newGame(true);
  st.board[0] = SUN; st.board[1] = SUN; st.board[8] = MOON; st.hand = [0, 7, 8]; st.turn = MOON;
  for (let d = 2; d <= 4; d++) assert.equal(M.pick(st, { depth: d, budget: 2000 }).move.to, 2, 'blocks at depth ' + d);
});

test('looking three moves ahead beats random play', () => {
  const t = match('random', { depth: 3, budget: 300 }, 30, 1);
  assert.ok(t.moon >= 27, JSON.stringify(t));
});

test('looking further ahead wins more, whichever side does it', () => {
  const a = match({ depth: 1, budget: 300 }, { depth: 4, budget: 300 }, 16, 50);
  const b = match({ depth: 4, budget: 300 }, { depth: 1, budget: 300 }, 16, 90);
  assert.ok(a.moon + b.sun > 3 * (a.sun + b.moon), JSON.stringify({ a, b }));
});

test('a full moon beats a middling player, and a new moon loses to one', () => {
  const full = match({ depth: 3, budget: 300 }, { depth: 5, lapse: 0, budget: 420 }, 10, 300);
  const dark = match({ depth: 3, budget: 300 }, { depth: 1, lapse: .4, budget: 420 }, 10, 400);
  assert.ok(full.moon > full.sun, 'full: ' + JSON.stringify(full));
  assert.ok(dark.sun > dark.moon, 'new: ' + JSON.stringify(dark));
});

test('every month\'s moon still plays soundly with her own leanings', () => {
  for (let month = 0; month < 12; month++) {
    const t = match('random', { depth: 3, budget: 300, style: styleFor(month) }, 10, 700 + month * 17);
    assert.ok(t.moon >= 9, `month ${month}: ${JSON.stringify(t)}`);
  }
});

test('her longest look fits inside her thinking time', () => {
  const st = M.newGame(true), R = rng(7);
  let worst = 0;
  while (!st.winner && st.quiet < M.QUIET_LIMIT && st.ply < 120) {
    const t = performance.now();
    const c = M.pick(st, { depth: 5, budget: 420, random: R });
    worst = Math.max(worst, performance.now() - t);
    M.play(st, c.move);
  }
  assert.ok(worst < 800, 'worst think ' + worst.toFixed(0) + ' ms');
});
