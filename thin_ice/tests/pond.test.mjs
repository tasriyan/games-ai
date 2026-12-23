// The drawing: every figure, trail and crack comes out as well-formed SVG in the pond's own colours.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fromSan } from '../web/static/js/engine.js';
import { INK, DEFS, PX, PY, figure, token, pondBase, trails, cracks, hole, portrait } from '../web/static/js/pond.js';

/** Tags that open and close in order, and nothing that looks like a slipped value. */
function wellFormed(svg, what) {
  assert.ok(!/undefined|NaN|null|\[object/.test(svg), `${what}: a value slipped`);
  const stack = [];
  for (const tag of svg.matchAll(/<(\/?)([a-zA-Z]+)([^<>]*?)(\/?)>/g)) {
    if (tag[4]) continue;
    if (tag[1]) assert.equal(stack.pop(), tag[2], `${what}: </${tag[2]}> closes the wrong thing`);
    else stack.push(tag[2]);
  }
  assert.deepEqual(stack, [], `${what}: something is left open`);
}

const colours = svg => new Set([...svg.matchAll(/#[0-9A-Fa-f]{6}\b/g)].map(m => m[0].toUpperCase()));
const PALETTE = new Set([...Object.values(INK).map(c => c.toUpperCase()), '#7FB2C9', '#2D6688']);   // plus cracked ice and the halftone dot

test('the board sits where the squares say it does', () => {
  assert.deepEqual([PX(0), PY(0)], [110, 810], 'a1 is bottom left');
  assert.deepEqual([PX(63), PY(63)], [810, 110], 'h8 is top right');
});

test('all twelve figures draw, in their side\'s colour', () => {
  for (const p of 'PNBRQKpnbrqk') {
    const svg = figure(p);
    wellFormed(svg, p);
    assert.ok(svg.length > 300, p);
    assert.ok(svg.includes(p <= 'Z' ? INK.red : INK.navy), `${p} wears its coat`);
    assert.ok(!svg.includes(p <= 'Z' ? INK.navy : INK.red), `${p} wears no one else's`);
    assert.ok(svg.includes('url(#dots)'), 'it throws a shadow');
    assert.ok(!figure(p, true).includes('url(#dots)'), 'and none when it is off the ice');
    wellFormed(token(p, 40), 'token ' + p);
  }
  assert.notEqual(figure('N'), figure('n').replace(new RegExp(INK.navy, 'g'), INK.red), 'the two ponies face each other');
});

test('the pond, the three portraits and the shared patterns are well formed', () => {
  wellFormed(pondBase(false), 'the pond');
  wellFormed(pondBase(true), 'a print');
  assert.equal((pondBase(true).match(/<rect /g) || []).length, 65, '64 squares and a frame');
  assert.ok(pondBase(false).includes('class="coord"') && !pondBase(true).includes('class="coord"'));
  wellFormed(DEFS, 'defs');
  assert.ok(DEFS.includes('id="dots"') && DEFS.includes('id="sunk"'));
  for (const who of ['nils', 'greta', 'ferryman']) {
    wellFormed(portrait(who), who);
    assert.ok(!portrait(who).includes('<defs'), 'the patterns are defined once for the page, not in every portrait');
  }
  assert.notEqual(portrait('nils'), portrait('greta'));
  assert.notEqual(portrait('greta'), portrait('ferryman'));
});

test('every kind of move leaves its own trail', () => {
  const game = fromSan('e4 e5 Nf3 Nc6 Bc4 Bc5 O-O Nf6 d3 O-O Bg5 h6 Bxf6 Qxf6 Nc3 Rd8 Kh1 Kh7 Qd2 Rb8');
  assert.equal(game.length, 20);
  const svg = trails(game);
  wellFormed(svg, 'trails');
  assert.equal((svg.match(/<g /g) || []).length, 20, 'one group a move');
  assert.ok(svg.includes('stroke-dasharray="0.1 9"'), 'a knight leaves dots');
  assert.ok(svg.includes('stroke-dasharray="5 6"'), 'a king leaves dashes');
  assert.ok(svg.includes(INK.red) && svg.includes(INK.navy));
  assert.equal((svg.match(/opacity="0.95"/g) || []).length, 1, 'only the newest trail is at full strength');
  assert.equal(trails([]), '');
  const castle = trails(fromSan('e4 e5 Nf3 Nc6 Bc4 Bc5 O-O').slice(6));
  assert.equal((castle.match(/<path /g) || []).length, 3, 'the king\'s dashes and the two runners of the hut');
});

test('cracks and open water stay near their square and use the pond\'s colours', () => {
  for (const sq of [0, 7, 27, 36, 56, 63]) for (const loss of [100, 330, 900]) {
    const svg = cracks(sq, loss);
    wellFormed(svg, `cracks ${sq} ${loss}`);
    assert.equal(cracks(sq, loss), svg, 'the same square always cracks the same way');
    for (const [x, y] of [...svg.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map(m => [Number(m[1]), Number(m[2])])) {
      assert.ok(Math.abs(x - (PX(sq) + 50)) < 110 && Math.abs(y - (PY(sq) + 80)) < 80, `crack at ${x},${y} is far from square ${sq}`);
    }
    assert.equal(svg.includes(`fill="${INK.water}"`), loss >= 300, 'dark water only under a piece worth a piece');
  }
  assert.notEqual(cracks(27, 330), cracks(28, 330));
  wellFormed(hole(4), 'hole');
  for (const svg of [pondBase(false), cracks(27, 900), hole(4), trails(fromSan('e4 e5 Nf3')), ...'PNBRQKpnbrqk'.split('').map(p => figure(p)), portrait('nils'), portrait('greta'), portrait('ferryman'), DEFS]) {
    for (const c of colours(svg)) assert.ok(PALETTE.has(c), `${c} is not one of the pond's colours`);
  }
});
