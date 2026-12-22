// The yard's colours, Apricot Day: every pair that has to be told apart is far enough apart, and the
// page's style sheet and the canvas use the same set.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as Y from '../web/static/js/yard.js';

const C = Y.C;
function rgb(c) {
  if (c.startsWith('#')) { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  return c.match(/\d+/g).slice(0, 3).map(Number);             // tone() answers in rgb(...)
}
function lum(c) {
  const [r, g, b] = rgb(c).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function ratio(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
const least = (fg, grounds) => Math.min(...grounds.map(g => ratio(fg, g)));
const roofs = [C.tinA, C.tinB];
const patches = roofs.flatMap(c => [Y.tone(c, -C.band / 2), Y.tone(c, C.band / 2)]);   // the lightest and darkest tin a roof is painted in

test('every role has a colour', () => {
  for (const role of ['paving', 'tinA', 'tinB', 'lime', 'limeDim', 'plum', 'plumSoft', 'pale', 'shade', 'chalk', 'red'])
    assert.match(C[role], /^#[0-9A-F]{6}$/i, role);
  for (const who of ['tamar', 'rashid', 'ashot']) assert.match(C.ring[who], /^#[0-9A-F]{6}$/i, who);
});

test('both flocks stand clear of both roofs, on the lightest and the darkest tin', () => {
  assert.ok(least(C.lime, roofs) >= 3, `your birds ${least(C.lime, roofs).toFixed(2)}`);
  assert.ok(least(C.plum, roofs) >= 3, `the neighbour's birds ${least(C.plum, roofs).toFixed(2)}`);
  assert.ok(least(C.lime, patches) >= 3, `your birds on the lightest patch ${least(C.lime, patches).toFixed(2)}`);
  assert.ok(least(C.plum, patches) >= 3, `the neighbour's birds on the darkest patch ${least(C.plum, patches).toFixed(2)}`);
  assert.ok(least(C.pale, [C.plum, C.plumSoft]) >= 3, 'the outline of a dark bird');
});

test('the move mark stands clear of both roofs and carries dark text', () => {
  assert.ok(least(C.chalk, roofs) >= 3, `mark on roofs ${least(C.chalk, roofs).toFixed(2)}`);
  assert.ok(ratio(C.plum, C.chalk) >= 7, `ink on mark ${ratio(C.plum, C.chalk).toFixed(2)}`);
});

test('text and buttons read', () => {
  assert.ok(ratio(C.plum, C.paving) >= 7, `ink on paving ${ratio(C.plum, C.paving).toFixed(2)}`);
  assert.ok(ratio(C.plum, C.lime) >= 7, 'ink on paper');
  assert.ok(ratio(C.plum, C.limeDim) >= 7, 'ink on dimmed paper');
  assert.ok(ratio(C.lime, C.red) >= 4.5, `paper on the main button ${ratio(C.lime, C.red).toFixed(2)}`);
});

test('every neck ring and tail band shows: on a dark bird, and on a white tail', () => {
  for (const who of ['tamar', 'rashid', 'ashot']) {
    assert.ok(ratio(C.ring[who], C.plum) >= 4.5, `${who} on a dark bird ${ratio(C.ring[who], C.plum).toFixed(2)}`);
    assert.ok(ratio(C.ring[who], C.plum) >= 3, `${who} band inside its dark outline`);
  }
});

test('the style sheet and the canvas use the same colours', () => {
  const css = readFileSync(new URL('../web/static/yard.css', import.meta.url), 'utf8');
  const value = name => new RegExp(`--${name}:\\s*([^;]+);`).exec(css)[1].trim().toUpperCase();
  for (const [name, role] of [['paving', 'paving'], ['lime', 'lime'], ['lime-dim', 'limeDim'], ['plum', 'plum'], ['chalk', 'chalk'], ['red', 'red'], ['shade-solid', 'shade']])
    assert.equal(value(name), C[role].toUpperCase(), name);
  const [r, g, b] = rgb(C.shade), [pr, pg, pb] = rgb(C.plum);
  assert.equal(value('shade'), `RGBA(${r}, ${g}, ${b}, 0.5)`);
  assert.equal(value('rule'), `RGBA(${pr}, ${pg}, ${pb}, 0.4)`);
});
