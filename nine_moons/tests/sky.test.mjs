// The sky: her phase on a night, and how it sets her skill. The same nights are checked in test_sky.py.
import test from 'node:test';
import assert from 'node:assert/strict';
import { FULL, moonAt, nightDate, nightKey, phasePath, shiftNight, skillFor, styleFor, witsFor } from '../web/static/js/sky.js';
import { DEFAULT_STYLE } from '../web/static/js/morris.js';

// Known moons, in universal time. Each is the published instant of a new or full moon.
export const KNOWN = [
  ['new', Date.UTC(2024, 3, 8, 18, 21)],     // the solar eclipse of April 2024
  ['full', Date.UTC(2024, 8, 18, 2, 34)],    // the Harvest Moon of 2024
  ['new', Date.UTC(2025, 0, 29, 12, 36)],
  ['full', Date.UTC(2025, 11, 4, 23, 14)],
  ['full', Date.UTC(2026, 11, 24, 1, 28)]
];

test('her phase agrees with known new and full moons to within a day', () => {
  for (const [kind, when] of KNOWN) {
    const { f } = moonAt(when);
    if (kind === 'new') assert.ok(f < .03, `${new Date(when).toISOString()} should be new, is ${f.toFixed(3)} lit`);
    else assert.ok(f > .97, `${new Date(when).toISOString()} should be full, is ${f.toFixed(3)} lit`);
  }
});

test('she waxes for half the month and wanes for the other half', () => {
  const start = Date.UTC(2025, 0, 29, 12, 36);
  assert.ok(moonAt(start + 5 * 864e5).waxing);
  assert.ok(!moonAt(start + 20 * 864e5).waxing);
  const week = moonAt(start + 7.4 * 864e5).f;
  assert.ok(week > .45 && week < .55, 'about half lit a week after new: ' + week);
});

test('the fuller she is, the further she looks and the less she slips', () => {
  assert.deepEqual(skillFor(0), { depth: 1, lapse: .4 });
  assert.deepEqual(skillFor(1), { depth: 5, lapse: 0 });
  let last = skillFor(0);
  for (let f = .05; f <= 1.0001; f += .05) {
    const s = skillFor(f);
    assert.ok(s.depth >= last.depth && s.lapse <= last.lapse);
    last = s;
  }
  assert.match(witsFor(.01), /^New/);
  assert.match(witsFor(.5), /^Half/);
  assert.match(witsFor(FULL), /^Full/);
});

test('she counts as full on four or five nights of a month', () => {
  let full = 0;
  for (let h = 0; h < 29.53 * 24; h++) if (moonAt(Date.UTC(2026, 0, 1) + h * 36e5).f >= FULL) full++;
  assert.ok(full / 24 > 4 && full / 24 < 5.5, (full / 24).toFixed(1) + ' days');
});

test('nights are named by their date and read at nine in the evening', () => {
  const d = nightDate('2026-12-20');
  assert.equal(d.getHours(), 21);
  assert.equal(nightKey(d), '2026-12-20');
  assert.equal(shiftNight('2026-12-31', 1), '2027-01-01');
  assert.equal(shiftNight('2026-03-01', -1), '2026-02-28');
  assert.equal(nightDate('2026-02-30'), null);
  assert.equal(nightDate('nonsense'), null);
});

test('the drawn phase is a closed shape for every fraction', () => {
  for (const f of [0, .25, .5, .75, 1]) assert.match(phasePath(10, f), /^M0,-10A10,10 0 0 1 0,10A[\d.]+,10 0 0 [01] 0,-10Z$/);
});

test('each month has a moon with her own leanings, built on the usual ones', () => {
  for (let m = 0; m < 12; m++) {
    const s = styleFor(m);
    assert.deepEqual(Object.keys(s).sort(), Object.keys(DEFAULT_STYLE).sort());
    for (const v of Object.values(s)) assert.ok(typeof v === 'number' && v >= 0);
  }
  assert.deepEqual(styleFor(12), styleFor(0));
});
