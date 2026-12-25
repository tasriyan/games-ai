// Thin ice: what can be taken for nothing, and the sentences that say so.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fromFEN, fromSan, follow, legal, uci, sqOf, sqName, scoreMoves } from '../web/static/js/engine.js';
import { THIN, cheapest, exchange, thinIce, landing, material, threat, waysOut, now, step, judge, costWord, autopsy } from '../web/static/js/ice.js';

const at = fen => fromFEN(fen);
const move = (st, text) => legal(st).find(m => uci(m) === text);
const names = (b, colour) => thinIce(b, colour).map(t => sqName(t.sq));

test('a piece nobody guards is on thin ice, and a guarded one is not', () => {
  const loose = at('4k3/8/8/3n4/8/2N5/8/4K3 w - - 0 1').b;
  assert.equal(exchange(loose, sqOf('d5'), 'w'), 320);
  assert.deepEqual(thinIce(loose, 'b'), [{ sq: sqOf('d5'), loss: 320, by: sqOf('c3') }]);
  assert.deepEqual(names(loose, 'w'), ['c3'], 'and it can take back');

  const guarded = at('4k3/8/4p3/3n4/8/2N5/8/4K3 w - - 0 1').b;
  assert.equal(exchange(guarded, sqOf('d5'), 'w'), 0, 'knight for knight is an even swap');
  assert.deepEqual(names(guarded, 'b'), []);
});

test('a cheap attacker cracks the ice under a guarded piece', () => {
  const b = at('4k3/8/4p3/3n4/4P3/8/8/4K3 w - - 0 1').b;
  assert.equal(exchange(b, sqOf('d5'), 'w'), 220, 'a pawn takes a knight and is taken back');
  assert.deepEqual(names(b, 'b'), ['d5']);
  assert.equal(cheapest(b, sqOf('d5'), 'w'), sqOf('e4'));
});

test('the swap is counted to its end, with the pieces lined up behind', () => {
  // Two rooks on the file against one defender: the pawn falls.
  const doubled = at('3rk3/8/8/3p4/8/8/3R4/3RK3 w - - 0 1').b;
  assert.equal(exchange(doubled, sqOf('d5'), 'w'), 100);
  // One rook against one defender: taking the pawn loses the rook for it.
  const single = at('3rk3/8/8/3p4/8/8/3R4/4K3 w - - 0 1').b;
  assert.equal(exchange(single, sqOf('d5'), 'w'), 0);
  // A queen takes a guarded pawn only at a loss, so the pawn is safe.
  assert.equal(exchange(at('4k3/8/4p3/3p4/8/8/8/3QK3 w - - 0 1').b, sqOf('d5'), 'w'), 0);
});

test('a piece that is pinned to its king, and a king, cannot take what is guarded', () => {
  const pinned = at('4k3/8/8/3n4/b7/8/2N5/3K4 w - - 0 1').b;        // the bishop on a4 pins the knight on c2 to the king on d1
  assert.equal(cheapest(pinned, sqOf('d4'), 'w'), -1);
  const check = at('4k3/8/8/3n4/8/2N5/8/q3K3 w - - 0 1').b;         // the queen on a1 gives check, so the knight has no time to take
  assert.equal(exchange(check, sqOf('d5'), 'w'), 0);
  const hung = at('4k3/8/8/8/b2p4/8/2N5/3K4 w - - 0 1').b;
  assert.equal(exchange(hung, sqOf('d4'), 'w'), 0, 'the pinned knight may not take the pawn');
  const kingOnly = at('4k3/8/8/8/8/4p3/3p4/4K3 w - - 0 1').b;
  assert.equal(exchange(kingOnly, sqOf('d2'), 'w'), 0, 'a king may not take a guarded pawn');
  assert.equal(exchange(at('4k3/8/8/8/8/8/3p4/4K3 w - - 0 1').b, sqOf('d2'), 'w'), 100, 'but an unguarded one he may');
});

test('kings never stand on thin ice, and the costliest piece comes first', () => {
  const b = at('4k3/8/8/1q1n4/P3P3/8/8/4K3 w - - 0 1').b;
  assert.deepEqual(names(b, 'b'), ['b5', 'd5']);
  assert.ok(!names(at('4k3/8/8/8/8/8/4r3/4K3 w - - 0 1').b, 'w').includes('e1'));
  assert.deepEqual(material(at('4k3/8/8/1q1n4/P3P3/8/8/4K3 w - - 0 1').b), { w: 200, b: 1220 });
});

test('the opening on the page: one bishop on thin ice, and where it may step', () => {
  const st = follow(fromSan('e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7 Bc4 Ne5')).st;
  assert.deepEqual(thinIce(st.b, 'w'), [{ sq: sqOf('c4'), loss: 330, by: sqOf('e5') }]);
  assert.deepEqual(thinIce(st.b, 'b'), []);
  assert.equal(now(st, 'both', false), 'Your bishop on c4 is on thin ice: their knight on e5 can take it.');
  assert.equal(now(st, 'off', false), 'Your move.');

  const safe = landing(st, move(st, 'c4b3'));
  assert.equal(safe.net, 0);
  assert.equal(step(st, move(st, 'c4b3')), 'Bishop to b3. Safe there.');
  const grab = landing(st, move(st, 'c4f7'));
  assert.equal(grab.won, 100);
  assert.ok(grab.net <= -THIN);
  assert.equal(step(st, move(st, 'c4f7')), 'Bishop to f7, taking the pawn. Check. Thin ice: their knight on e5 can take it, and you come out behind.');
  assert.match(step(st, move(st, 'd1d2')), /^Queen to d2\. Safe there\. It leaves your bishop on c4 on thin ice\.$/);
});

test('nothing on thin ice has its own sentences', () => {
  const st = fromFEN('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1');
  assert.equal(now(st, 'both', false), 'Your move. Nothing of yours is on thin ice.');
  assert.match(now(st, 'both', true), /^Solid yellow is a safe landing/);
  assert.equal(threat(at('4k3/8/8/3n4/8/2N5/8/4K3 w - - 0 1').b, { sq: sqOf('d5'), by: sqOf('c3') }, false),
    'Their knight on d5 is on thin ice: your knight on c3 can take it.');
});

test('check is said with the ways out of it that this position has', () => {
  const st = at('4k3/8/8/8/8/3n4/8/4K3 w - - 0 1');                 // a knight's check cannot be blocked, and nothing can take it
  assert.deepEqual(waysOut(st), ['step the king off it']);
  assert.match(now(st, 'both', false), /^Check: the ice is cracking under your king\. The only way out is to step the king off it\./);
  const three = at('4k3/8/8/8/1b6/P7/8/R2QK3 w Q - 0 1');
  assert.deepEqual(waysOut(three), ['step the king off it', 'put a piece in the way', 'take the piece that gives check']);
  assert.match(now(three, 'mine', false), /You can step the king off it, put a piece in the way or take the piece that gives check\./);
  assert.equal(now(three, 'off', false), 'Check. Your king has to get out of it.');
});

test('a move is judged by what it gave away', () => {
  const st = follow(fromSan('e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7 Bc4 Ne5')).st;
  const bad = judge(st, move(st, 'c4f7'));
  assert.ok(bad.loss >= 200, `giving a bishop for a pawn costs about two pawns, got ${bad.loss}`);
  assert.equal(judge(st, scoreMoves(st, 2)[0].m).loss, 0);
  assert.deepEqual([0, 160, 300, 500, 900, 2000].map(costWord),
    ['less than a pawn', 'a pawn or two', 'about a knight or a bishop', 'about a rook', 'about a queen', 'the game']);
});

test('looking back says what a costly move left on thin ice', () => {
  const st = follow(fromSan('e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7 Bc4 Ne5')).st;
  const landed = autopsy(st, move(st, 'c4f7'), judge(st, move(st, 'c4f7')).best, null, true);
  assert.equal(landed.text, 'Your bishop went to f7, taking their pawn. It landed on thin ice: their knight on e5 could take it and come out ahead.');
  assert.equal(landed.spot, sqOf('f7'));

  const stayed = autopsy(st, move(st, 'a2a3'), judge(st, move(st, 'a2a3')).best, { cap: 'B', to: sqOf('c4') }, true);
  assert.equal(stayed.text, 'Your pawn went to a3. Your bishop on c4 was already on thin ice, and this move left it there. It was taken on the next move.');
  assert.equal(stayed.spot, sqOf('c4'));

  // Their side of it, and a piece left behind: the knight steps away and the queen behind it is open to the rook.
  const theirs = at('3qk3/8/8/3n4/8/8/8/3RK3 b - - 0 1');
  const left = autopsy(theirs, move(theirs, 'd5b4'), judge(theirs, move(theirs, 'd5b4')).best, null, false);
  assert.equal(left.text, 'Their knight went to b4. It left their queen on d8 on thin ice: your rook on d1 could take it.');

  // The move that lets the other side mate.
  const fool = follow(fromSan('f3 e5')).st;
  const mated = autopsy(fool, move(fool, 'g2g4'), judge(fool, move(fool, 'g2g4')).best, null, true);
  assert.equal(mated.text, 'Your pawn went to g4. That let their queen give checkmate on h4.');
  assert.equal(judge(fool, move(fool, 'g2g4')).loss >= 1500, true);

  // Two pieces could have mated: the one that did is the one named. And a mate that was let go is called that.
  const two = follow(fromSan('e4 h6 Bc4 Nf6 Nc3 Nh5 Qxh5')).st;
  const slip = move(two, 'g7g5'), after = follow(fromSan('e4 h6 Bc4 Nf6 Nc3 Nh5 Qxh5 g5')).st;
  assert.equal(autopsy(two, slip, judge(two, slip).best, move(after, 'h5f7'), false).text, 'Their pawn went to g5. That let your queen give checkmate on f7.');
  assert.equal(autopsy(two, slip, judge(two, slip).best, move(after, 'c4f7'), false).text, 'Their pawn went to g5. That let your bishop give checkmate on f7.');
  assert.match(autopsy(two, slip, judge(two, slip).best, move(after, 'a2a3'), false).text, /^Their pawn went to g5\. That let your (queen|bishop) give checkmate on f7, though it was not played\.$/);

  // A mate that was there and was not played.
  const missed = follow(fromSan('e4 e5 Bc4 Nc6 Qh5 Bc5')).st;
  const quiet = autopsy(missed, move(missed, 'h2h3'), judge(missed, move(missed, 'h2h3')).best, null, true);
  assert.equal(quiet.text, 'Your pawn went to h3. There was a checkmate to be had with the queen, on f7.');
  // A piece that was already in trouble and was left there comes before anything that was missed.
  const both = follow(fromSan('e4 e5 Bc4 Nc6 Qh5 Nf6')).st;
  assert.equal(autopsy(both, move(both, 'h2h3'), judge(both, move(both, 'h2h3')).best, null, true).text,
    'Your pawn went to h3. Your queen on h5 was already on thin ice, and this move left it there.');
});
