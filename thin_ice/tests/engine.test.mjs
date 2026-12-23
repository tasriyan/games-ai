// The rules of chess: the move counts every chess program is checked against, and the corners of the rules.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { START, fromFEN, toFEN, legal, make, perft, san, uci, inCheck, outcome, scoreMoves, search, evaluate, follow, fromUci, fromSan,
  sqOf, sqName, MATE } from '../web/static/js/engine.js';

const sans = st => { const ms = legal(st); return ms.map(m => san(st, m, ms)); };

test('the standard positions give the standard number of moves', () => {
  const cases = [
    ['the start', START, [20, 400, 8902, 197281]],
    ['kiwipete', 'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1', [48, 2039, 97862]],
    ['an endgame', '8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', [14, 191, 2812, 43238]],
    ['promotions', 'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', [6, 264, 9467]],
    ['a tricky one', 'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8', [44, 1486, 62379]],
  ];
  for (const [name, fen, want] of cases) {
    const st = fromFEN(fen);
    want.forEach((count, i) => assert.equal(perft(st, i + 1), count, `${name}, ${i + 1} deep`));
  }
});

test('a position survives being written down and read back', () => {
  for (const fen of [START, 'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1', '8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 b - - 12 40',
    'rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 2']) {
    assert.equal(toFEN(fromFEN(fen)), fen);
  }
  assert.equal(sqName(sqOf('e4')), 'e4');
  assert.equal(sqOf('a1'), 0);
  assert.equal(sqOf('h8'), 63);
});

test('castling: both sides, and every reason it is refused', () => {
  const both = fromFEN('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1');
  assert.ok(sans(both).includes('O-O') && sans(both).includes('O-O-O'));
  const short = make(both, legal(both).find(m => m.flag === 'ck'));
  assert.equal(toFEN(short).split(' ')[0], 'r3k2r/8/8/8/8/8/8/R4RK1');
  assert.equal(short.cr, 'kq', 'the right to castle is spent');
  const long = make(both, legal(both).find(m => m.flag === 'cq'));
  assert.equal(toFEN(long).split(' ')[0], 'r3k2r/8/8/8/8/8/8/2KR3R');

  const noCastle = fen => !sans(fromFEN(fen)).some(s => s.startsWith('O-O'));
  assert.ok(noCastle('r3k2r/8/8/8/4r3/8/8/R3K2R w KQ - 0 1'), 'not out of check');
  assert.ok(!sans(fromFEN('r3k3/8/8/8/5r2/8/8/R3K2R w KQ - 0 1')).includes('O-O'), 'not across an attacked square');
  assert.ok(sans(fromFEN('r3k3/8/8/8/5r2/8/8/R3K2R w KQ - 0 1')).includes('O-O-O'), 'the other side is still open');
  assert.ok(sans(fromFEN('4k3/8/8/8/1r6/8/8/R3K2R w KQ - 0 1')).includes('O-O-O'), 'the rook may cross an attacked square, the king may not');
  assert.ok(noCastle('4k3/8/8/8/8/8/8/RN2K1NR w KQ - 0 1'), 'not through a piece');
  assert.ok(noCastle('4k3/8/8/8/8/8/8/R3K2R w - - 0 1'), 'not after the king or the rooks have moved');
  const raid = fromFEN('4k3/8/8/8/8/6n1/8/R3K2R b KQ - 0 1');
  assert.equal(make(raid, legal(raid).find(m => san(raid, m) === 'Nxh1')).cr, 'Q', 'a rook that is taken cannot castle');
});

test('taking in passing works on the very next move only', () => {
  const g = fromSan('e4 a6 e5 d5');
  const st = follow(g).st;
  const ep = legal(st).find(m => m.flag === 'ep');
  assert.equal(san(st, ep), 'exd6');
  const after = make(st, ep);
  assert.equal(after.b[sqOf('d5')], '', 'the pawn that was passed is gone');
  assert.equal(after.b[sqOf('d6')], 'P');
  const later = follow(fromSan('e4 a6 e5 d5 h3 h6')).st;
  assert.ok(!legal(later).some(m => m.flag === 'ep'));
});

test('a pawn on the last row comes back as one of four pieces', () => {
  const st = fromFEN('8/P6k/8/8/8/8/8/K7 w - - 0 1');
  const ways = legal(st).filter(m => m.piece === 'P');
  assert.deepEqual(ways.map(m => m.promo).sort(), ['B', 'N', 'Q', 'R']);
  assert.deepEqual(ways.map(uci).sort(), ['a7a8b', 'a7a8n', 'a7a8q', 'a7a8r']);
  assert.equal(make(st, ways.find(m => m.promo === 'N')).b[sqOf('a8')], 'N');
  assert.ok(sans(st).includes('a8=Q'));
});

test('a king may not be left in check, and a pinned piece stays put', () => {
  const st = fromFEN('4k3/8/8/8/8/4r3/4B3/4K3 w - - 0 1');
  assert.ok(!legal(st).some(m => m.piece === 'B' && (m.to & 7) !== 4), 'the bishop is pinned to the king');
  assert.ok(inCheck(fromFEN('4k3/8/8/8/8/8/4r3/4K3 w - - 0 1')));
  assert.deepEqual(sans(fromFEN('4k3/8/8/8/8/8/4r3/4K3 w - - 0 1')).sort(), ['Kd1', 'Kf1', 'Kxe2']);
});

test('moves are written the way a chess book writes them', () => {
  assert.deepEqual(fromSan('e4 e5 Nf3 Nc6 Bb5 a6 Bxc6 dxc6 O-O').map(uci), ['e2e4', 'e7e5', 'g1f3', 'b8c6', 'f1b5', 'a7a6', 'b5c6', 'd7c6', 'e1g1']);
  const twoKnights = fromFEN('4k3/8/8/8/8/8/8/N1N1K3 w - - 0 1');
  assert.ok(sans(twoKnights).includes('Nab3') && sans(twoKnights).includes('Ncb3'), 'two knights that reach one square are told apart');
  const twoRooks = fromFEN('4k3/8/8/R7/8/8/8/R3K3 w - - 0 1');
  assert.ok(sans(twoRooks).includes('R1a3') && sans(twoRooks).includes('R5a3'));
  assert.equal(fromSan('e4 e5 Qh5 Nc6 Bc4 Nf6 Qxf7#').length, 7);
  assert.equal(fromSan('e4 e5 Ke3').length, 2, 'it stops at a move the rules do not allow');
  assert.equal(fromUci(['e2e4', 'e7e5', 'e1e3']).length, 2);
});

test('how a game ends', () => {
  assert.equal(follow(fromSan('f3 e5 g4 Qh4#')).ended, 'black wins');
  assert.equal(follow(fromSan('e4 e5 Bc4 Nc6 Qh5 Nf6 Qxf7#')).ended, 'white wins');
  assert.equal(follow(fromSan('e4 e5')).ended, '');
  assert.equal(outcome(fromFEN('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1')), 'draw: stalemate');
  assert.equal(outcome(fromFEN('4k3/8/8/8/8/8/8/4K2R w - - 100 80')), 'draw: fifty moves');
  assert.equal(outcome(fromFEN('4k3/8/8/8/8/8/8/4KN2 w - - 0 1')), 'draw: not enough pieces');
  assert.equal(outcome(fromFEN('4k3/8/8/8/8/8/8/4K3 w - - 0 1')), 'draw: not enough pieces');
  assert.equal(outcome(fromFEN('4k3/8/8/8/8/8/P7/4K3 w - - 0 1')), '', 'a pawn is enough to play on');
  assert.equal(follow(fromSan('Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1 Ng8')).ended, 'draw: repetition');
  assert.equal(follow(fromSan('Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1')).ended, '');
});

test('the search finds a mate in one, and counts a piece that is hanging', () => {
  const mate = fromFEN('r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4');
  const scored = scoreMoves(mate, 2);
  assert.equal(scored[0].san, 'Qxf7#');
  assert.ok(scored[0].score > MATE - 10);
  assert.ok(scored[0].score > scored[1].score);
  assert.ok(scored.every((s, i) => !i || scored[i - 1].score >= s.score), 'strongest first');
  assert.equal(scored.length, legal(mate).length);

  const hanging = fromFEN('4k3/8/8/3q4/8/2N5/8/4K3 w - - 0 1');
  assert.equal(scoreMoves(hanging, 2)[0].san, 'Nxd5');
  assert.equal(evaluate(fromFEN(START)), 0);
  assert.equal(search(fromFEN('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1'), 2), 0, 'stalemate is worth nothing to either side');
});
