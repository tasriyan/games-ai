// The slate: which moves each opponent is offered, what is said about them, and when an opponent gives up.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fromFEN, fromSan, follow, legal, uci, scoreMoves, START } from '../web/static/js/engine.js';
import { BANK, LEVELS, LEVEL_NAMES, levelOf, features, note, offer, letsMate, standIn, givesUp } from '../web/static/js/bank.js';
import { playGame, beginner } from './tune.mjs';
import { rng } from './helpers.mjs';

const OPENING = follow(fromSan('e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7 Bc4 Ne5 Bb3')).st;
const move = (st, text) => legal(st).find(m => uci(m) === text);

test('every opponent has five levels, and a sharper level never strays further', () => {
  assert.deepEqual(Object.keys(BANK), ['nils', 'greta', 'ferryman']);
  assert.deepEqual(LEVELS.map(l => LEVEL_NAMES[l]), ['gentlest', 'gentler', 'their own game', 'sharper', 'sharpest']);
  for (const [who, o] of Object.entries(BANK)) {
    assert.equal(o.levels.length, 5, who);
    for (let i = 0; i < 5; i++) {
      const L = o.levels[i];
      assert.ok(L.depth >= 1 && L.depth <= 3 && L.size >= 2 && L.size <= 4 && L.slack > 0 && L.keep > 0 && L.keep <= 1, `${who} ${i}`);
      if (i) {
        const before = o.levels[i - 1];
        assert.ok(L.slack <= before.slack && L.keep >= before.keep && L.depth >= before.depth, `${who}: level ${i} is no gentler than ${i - 1}`);
        assert.ok(!before.wary || L.wary, `${who}: level ${i} is as wary as ${i - 1}`);
      }
    }
    assert.equal(levelOf(who, 0), o.levels[2]);
    assert.equal(levelOf(who, -9), o.levels[0]);
    assert.equal(levelOf(who, 9), o.levels[4]);
  }
});

test('a slate holds legal moves, no more than its size, none worse than the level allows', () => {
  const rand = rng(11);
  for (const who of Object.keys(BANK)) for (const level of LEVELS) {
    const L = levelOf(who, level);
    for (const st of [OPENING, follow(fromSan('e4')).st, fromFEN('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R b KQkq - 0 1')]) {
      const { menu, top } = offer(st, who, level, rand);
      const allowed = new Set(legal(st).map(uci));
      assert.ok(menu.length >= 1 && menu.length <= L.size, `${who} ${level}: ${menu.length} moves`);
      assert.equal(new Set(menu.map(o => uci(o.m))).size, menu.length, 'no move twice');
      assert.equal(typeof top, 'number');
      for (const o of menu) {
        assert.ok(allowed.has(uci(o.m)), `${o.san} is legal`);
        assert.ok(o.strongest || o.loss <= L.slack, `${who} ${level}: ${o.san} gives away ${o.loss}`);
        assert.ok(o.note && o.tell && !/undefined|NaN/.test(o.note + o.tell));
        assert.ok(['mate', 'check', 'took', 'promo', 'castle', 'quiet'].includes(o.moment));
      }
      assert.ok(menu.filter(o => o.strongest).length <= 1);
      if (L.keep === 1) assert.equal(menu.filter(o => o.strongest).length, 1, `${who} ${level} always has the strongest move`);
    }
  }
});

test('the strongest move on the slate is the rules\' strongest, and it costs nothing', () => {
  const { menu } = offer(OPENING, 'ferryman', 0, rng(3));
  const best = menu.find(o => o.strongest);
  assert.equal(best.loss, 0);
  assert.equal(best.san, scoreMoves(OPENING, levelOf('ferryman', 0).depth)[0].san);
});

test('the gentlest Nils is sometimes not shown the strongest move at all', () => {
  const rand = rng(5);
  let without = 0;
  for (let i = 0; i < 60; i++) if (!offer(OPENING, 'nils', -2, rand).menu.some(o => o.strongest)) without++;
  assert.ok(without > 20 && without < 55, `left off ${without} times in 60`);
});

test('the only legal move is always offered', () => {
  const st = fromFEN('k6R/6R1/8/2b5/8/8/8/7K b - - 0 1');   // check along the back row: the bishop has to step in the way
  assert.equal(legal(st).length, 1);
  for (const who of Object.keys(BANK)) for (const level of LEVELS) {
    assert.deepEqual(offer(st, who, level, rng(1)).menu.map(o => o.san), ['Bf8'], `${who} ${level}`);
  }
});

test('Greta never walks into a checkmate that is one move away, and the gentle Nils does', () => {
  const st = follow(fromSan('e4 h6 Bc4 Nf6 Nc3 Nh5 Qxh5')).st;     // the queen and the bishop both look at f7
  const rand = rng(31);
  assert.ok(letsMate(st, move(st, 'g7g5')) && letsMate(st, move(st, 'b8c6')));
  assert.ok(!letsMate(st, move(st, 'e7e6')) && !letsMate(st, move(st, 'd7d5')));
  let walked = 0;
  for (let i = 0; i < 40; i++) {
    for (const level of LEVELS) for (const o of offer(st, 'greta', level, rand).menu) assert.ok(!letsMate(st, o.m), `Greta ${level}: ${o.san}`);
    for (const level of [1, 2]) for (const o of offer(st, 'nils', level, rand).menu) assert.ok(!letsMate(st, o.m), `Nils ${level}: ${o.san}`);
    if (offer(st, 'nils', -2, rand).menu.some(o => letsMate(st, o.m))) walked++;
  }
  assert.ok(walked > 20, `the gentlest Nils was shown such a move on ${walked} turns of 40`);
  // When every move lets it happen there is nothing to be wary about: the slate is still filled.
  const lost = fromFEN('7k/8/5K2/6Q1/8/8/8/8 b - - 0 1');
  assert.ok(legal(lost).every(m => letsMate(lost, m)));
  assert.ok(offer(lost, 'greta', 0, rand).menu.length >= 1);
});

test('the slate comes in a different order from one turn to the next', () => {
  const rand = rng(21), firsts = new Set();
  for (let i = 0; i < 30; i++) firsts.add(offer(OPENING, 'greta', 0, rand).menu.findIndex(o => o.strongest));
  assert.ok(firsts.size >= 2, 'the strongest move is not always under the same letter');
});

test('a move is described in plain words, to the player and to the model', () => {
  const st = follow(fromSan('e4 e5 Nf3 Nc6 d4 exd4 Nxd4')).st;
  const takes = move(st, 'c6d4'), out = move(st, 'f8c5'), push = move(st, 'd7d6');
  assert.equal(note(takes, features(st, takes)), 'knight takes your knight on d4');
  assert.equal(note(takes, features(st, takes), "the player's"), "knight takes the player's knight on d4");
  assert.equal(note(out, features(st, out)), 'brings a bishop out to c5');
  assert.equal(note(push, features(st, push)), 'pushes a pawn to d6');
  const castle = follow(fromSan('e4 e5 Nf3 Nf6 Bc4 Be7 d3')).st;
  assert.equal(note(move(castle, 'e8g8'), features(castle, move(castle, 'e8g8'))), 'tucks the king away behind a rook');
  const mate = follow(fromSan('f3 e5 g4')).st;
  assert.equal(note(move(mate, 'd8h4'), features(mate, move(mate, 'd8h4'))), 'queen to h4, and that is checkmate');
  const check = follow(fromSan('e4 e5 f4')).st;
  assert.equal(note(move(check, 'd8h4'), features(check, move(check, 'd8h4'))), 'queen to h4, with check');
  const promo = fromFEN('4k3/8/8/8/8/8/p3K3/8 b - - 0 1');
  assert.equal(note(move(promo, 'a2a1q'), features(promo, move(promo, 'a2a1q'))), 'a pawn reaches your bank and comes back a queen');
  const hang = follow(fromSan('e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5')).st;      // f7 is attacked twice and guarded once
  assert.ok(features(hang, move(hang, 'f6e4')).cap);
  const flee = fromFEN('4k3/8/8/3n4/4P3/8/8/4K3 b - - 0 1');
  assert.equal(note(move(flee, 'd5f6'), features(flee, move(flee, 'd5f6'))), 'steps the knight off thin ice, to f6');
});

test('only the Ferryman is told what a move costs, and Greta only that it can be taken', () => {
  const st = follow(fromSan('e4 e5 Nf3 Nc6 Bc4')).st;
  const rand = rng(9);
  const tells = who => { const seen = []; for (let i = 0; i < 40; i++) for (const o of offer(st, who, who === 'nils' ? -2 : 0, rand).menu) seen.push(o); return seen; };
  assert.ok(tells('nils').every(o => !/\(/.test(o.tell)), 'Nils is told nothing but the move');
  assert.ok(tells('nils').some(o => o.loss >= 150), 'although some of what he is shown is costly');
  assert.ok(tells('greta').every(o => !/soundest|gives up/.test(o.tell)));
  const ferry = tells('ferryman');
  assert.ok(ferry.filter(o => o.strongest).every(o => o.tell.endsWith('(the soundest move here)')));
  assert.ok(ferry.every(o => o.note.indexOf('(') < 0), 'the slate the player reads has no costs on it');
  assert.ok(ferry.every(o => !o.tell.includes('your ')), 'the model is not told "your": it would read that as its own');
});

test('the pond\'s own choice is always a move on the slate', () => {
  const rand = rng(8), { menu } = offer(OPENING, 'nils', 0, rand);
  const counts = new Array(menu.length).fill(0);
  for (let i = 0; i < 400; i++) counts[standIn(menu, rand)]++;
  assert.equal(counts.reduce((a, b) => a + b), 400);
  const tastiest = menu.indexOf(menu.reduce((a, b) => (b.taste > a.taste ? b : a)));
  assert.equal(counts.indexOf(Math.max(...counts)), tastiest, 'mostly the move that suits them');
  assert.ok(counts.every(c => c > 0), 'sometimes another');
});

test('giving up: hopelessly behind two turns running, and never the Ferryman', () => {
  assert.equal(givesUp('nils', -1200, -1150), true);
  assert.equal(givesUp('nils', -1200, -400), false, 'one bad turn is not enough');
  assert.equal(givesUp('nils', -1200, undefined), false);
  assert.equal(givesUp('nils', -2000, -2000), false, 'about to be mated: let it happen');
  assert.equal(givesUp('greta', -1200, -1200), false, 'Greta holds on longer');
  assert.equal(givesUp('greta', -1500, -1450), true);
  assert.equal(givesUp('ferryman', -1900, -1900), false);
});

test('whole games against the stand-in beginner end, and by the rules', () => {
  const rand = rng(77);
  for (const who of Object.keys(BANK)) {
    const g = playGame(who, -2, rand);
    assert.ok(['won', 'lost', 'draw', 'unfinished'].includes(g.result), g.result);
    assert.ok(g.plies > 4 && g.plies <= 300);
  }
  const st = fromFEN(START);
  for (let i = 0; i < 20; i++) {
    const chosen = uci(beginner(st, rand));
    assert.ok(legal(st).some(m => uci(m) === chosen), chosen);
  }
});
