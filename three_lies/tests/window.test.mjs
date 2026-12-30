// How sharp the sea outside the window is drawn, on a card that is slow and on one that is busy with something else.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Pace } from '../web/static/window.js';

function draw(pace, seconds, card, begin = 0) {              // card: how many milliseconds a drawing takes, at this sharpness and after so many seconds
  let now = begin, changes = 0, share = pace.share; const end = begin + seconds * 1000;
  while (now < end) { const ms = card(pace.share, (now - begin) / 1000); now += Math.max(ms, 1000 / 24); pace.drawn(ms, now); if (pace.share !== share) { changes++; share = pace.share; } }
  return { now, changes };
}

test('a card with time to spare draws it as sharp as can be', () => {
  const pace = new Pace(); assert.equal(draw(pace, 60, () => 17).changes, 0); assert.equal(pace.share, 1);
});

test('a slow card draws it coarser, and stays with what it can do', () => {
  const pace = new Pace(), card = s => 10 + 90 * s * s; draw(pace, 20, card); assert.ok(Math.abs(pace.share - .49) < .01, pace.share); assert.equal(draw(pace, 600, card, 20000).changes, 0);
});

test('when the card is busy with something else it stays sharp and is drawn less often', () => {
  const pace = new Pace(); let sharp = 0, all = 0; const { now } = draw(pace, 300, s => { all++; sharp += s === 1; return 400; }); assert.ok(sharp / all > .8, `${sharp} of ${all}`); assert.ok(pace.took > 300);
  draw(pace, 15, () => 17, now); assert.equal(pace.share, 1); assert.ok(pace.took < 24);
});

test('it gets sharp again when there is time for it', () => {
  const pace = new Pace(), { now } = draw(pace, 20, s => 17 + 400 * s * s); assert.ok(pace.share < .5, pace.share); draw(pace, 10, () => 17, now); assert.equal(pace.share, 1);
});

test('it doesn’t swing to and fro', () => {
  const pace = new Pace(), { changes } = draw(pace, 1800, s => s > .8 ? 60 : 17); assert.ok(changes < 26, changes);
});

test('next to the keeper’s model it stays sharp', () => {        // measured on a laptop, with the model getting his lines ready
  const times = [33, 17, 33, 34, 17, 17, 17, 17, 17, 33, 67, 33, 33, 17, 17, 17, 17, 17, 17, 17, 26, 19, 17, 67, 150, 50, 17, 17, 17, 33, 33, 33, 33, 16, 17, 17, 17, 117, 67, 17, 33, 33, 33, 16, 117, 284, 33, 17, 17, 17, 17, 33, 17, 39, 25, 17, 17, 17, 17, 17, 17, 117, 117, 17, 17, 17, 17, 34, 67, 200, 184, 33, 17, 17, 17, 17, 34, 19, 33, 33, 17, 33, 33, 117, 83, 17, 17, 17, 29, 17, 17, 133, 33];
  const pace = new Pace(); let i = 0; assert.equal(draw(pace, 60, () => times[i++ % times.length]).changes, 0); assert.equal(pace.share, 1);
});
