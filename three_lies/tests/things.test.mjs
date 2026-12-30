// Where the things are on the picture, and that every picture the page can ask for is there.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { CAMERAS } from '../web/static/cameras.js';
import { THINGS, boxOf, onPicture, pointerAt } from '../web/static/things.js';

const at = new URL('../web/static/', import.meta.url), facts = JSON.parse(readFileSync(new URL('pictures.json', at), 'utf8'));

test('everything that can be touched is on the picture', () => {
  assert.equal(Object.keys(THINGS).length, 18);
  for (const k in THINGS) { const [x, y, w, h] = boxOf(k); assert.ok(x >= 0 && y >= 0 && x + w <= 100 && y + h <= 100 && w > 2 && h > 2, `${k} ${[x, y, w, h]}`); }
});

test('no two dots lie on top of each other', () => {
  const dots = Object.entries(THINGS).map(([k, t]) => { const [x, y, w, h] = boxOf(k), [dx, dy] = t.dot || [50, 50]; return [k, (x + w * dx / 100) * 12.8, (y + h * dy / 100) * 7.2]; });
  for (const [a, ax, ay] of dots) for (const [b, bx, by] of dots) if (a < b) assert.ok(Math.hypot(ax - bx, ay - by) > 34, `${a} and ${b}`);
});

test('the middle of the view is in the middle of the picture', () => {
  const { pos, shift } = CAMERAS.main, [x, y] = onPicture(pos[0], pos[1], 2); assert.ok(Math.abs(x - 50) < 1e-9); assert.ok(Math.abs(y - (50 + 50 * shift[1] * 16 / 9)) < 1e-9);
});

test('the pointer goes up the board with the tide', () => {
  for (const [name, f] of Object.entries(facts).filter(([k]) => k.endsWith('pointer'))) {
    assert.equal(f.path.length, 9, name); let last = Infinity;
    for (let t = 0; t <= 8; t++) { const [, y, w, h] = pointerAt(f, t); assert.ok(y + h / 2 < last, name); assert.ok(w > 1 && h > 1); last = y + h / 2; }
    assert.deepEqual(pointerAt(f, 12), pointerAt(f, 8));
  }
});

test('every picture of every night is there, and where one has glass in it the window knows how to look out of it', () => {
  const near = [...readFileSync(new URL('../house/nights.py', import.meta.url), 'utf8').matchAll(/"near": "(\w+)"/g)].map(m => m[1]), wanted = ['0-title'];
  assert.ok(new Set(near).size >= 10, String(near));
  for (const n of [1, 2, 3]) wanted.push(...['room', 'flood', 'pointer', 'window-pointer', 'almanac-pointer', 'chair-pointer', 'outside', 'lost', 'home', 'lamp', ...new Set(near)].map(k => `${n}-${k}`));
  for (const name of wanted) { assert.ok(existsSync(new URL(`pictures/${name}.webp`, at)), name); assert.ok(facts[name], `${name} in pictures.json`); }
  for (const [name, f] of Object.entries(facts)) if (f.box && !f.path) { const cam = name.replace(/^\d-/, '').replace(/^(room|flood)$/, 'main'); assert.ok(CAMERAS[cam], name); assert.equal(f.size.length, 2); }
  for (const f of readdirSync(new URL('pictures/', at))) assert.ok(wanted.includes(f.replace('.webp', '')), `${f} is never shown`);
});
