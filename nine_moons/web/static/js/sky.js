/* Nine Moons: the sky. Which night it is, how full she is on it, and how that makes her play.
   Pure logic, shared by the page and the tests. The same sums are in nine_moons/moon/sky.py. */

import { DEFAULT_STYLE } from './morris.js';

export const SYNODIC = 29.530588853;                       // days from one new moon to the next
export const A_NEW_MOON = Date.UTC(2000, 0, 6, 18, 14);    // one that astronomers timed, to count from
export const FULL = .94;                                   // lit this much or more, she counts as full

/** Her phase at a moment in time (a Date, or milliseconds). f is the fraction lit, 0 to 1. */
export function moonAt(when) {
  const age = (((+when - A_NEW_MOON) / 864e5) % SYNODIC + SYNODIC) % SYNODIC;   // days since new moon
  return { age, f: (1 - Math.cos(2 * Math.PI * age / SYNODIC)) / 2, waxing: age < SYNODIC / 2 };
}

/** How well she plays for a fraction lit f: how far ahead she looks, and how often she does not look at all. */
export function skillFor(f) { return { depth: 1 + Math.round(f * 4), lapse: .4 * (1 - f) * (1 - f) }; }

export function witsFor(f) {
  return f < .06 ? 'New: she plays almost blind' :
    f < .35 ? 'Crescent: she overlooks a good deal' :
    f < .65 ? 'Half: an even match' :
    f < FULL ? 'Gibbous: sharp, with the odd lapse' : 'Full: she misses nothing';
}

/** The lit part of a moon of radius r, lit limb on the right; f is the fraction lit. */
export function phasePath(r, f) {
  const k = (Math.abs(1 - 2 * f) * r).toFixed(2);
  return `M0,${-r}A${r},${r} 0 0 1 0,${r}A${k},${r} 0 0 ${f > .5 ? 1 : 0} 0,${-r}Z`;
}

/* ───────── Nights ─────────
   A night is named by its calendar date, "2026-12-20", and her phase is read at nine in the evening,
   local time, on that date. */

const two = n => String(n).padStart(2, '0');
export const nightKey = date => `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
export function nightDate(key) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(key || '');
  if (!m) return null;
  const d = new Date(+m[1], +m[2] - 1, +m[3], 21, 0, 0, 0);
  return d.getMonth() === +m[2] - 1 && d.getDate() === +m[3] ? d : null;
}
export function tonight(now = new Date()) { return nightKey(now); }
export function shiftNight(key, days) {
  const d = nightDate(key);
  d.setDate(d.getDate() + days);
  return nightKey(d);
}

/* ───────── The twelve moons at the board ─────────
   Each month's moon leans what she cares about, a little. Her strength still comes from her phase. */

const LEANINGS = [
  /* January    Wolf        trades pieces gladly            */ { loss: 86, pair: 12 },
  /* February   Snow        smothers the board              */ { squeeze: 2.2 },
  /* March      Worm        undermines what you build       */ { guard: 14, room: 1.3 },
  /* April      Pink        sets traps                      */ { pair: 15 },
  /* May        Flower      lets you build, then prunes     */ { guard: 6, take: 110 },
  /* June       Strawberry  gambles                         */ { wobble: 7 },
  /* July       Buck        charges the centre              */ { centre: 6 },
  /* August     Sturgeon    slow, and keeps what she has    */ { line: 20, room: .6 },
  /* September  Harvest     gathers loose pieces            */ { take: 112 },
  /* October    Hunter's    closes in                       */ { squeeze: 1.7, guard: 12 },
  /* November   Beaver      builds walls                    */ { line: 22, guard: 14 },
  /* December   Cold        exact                           */ { wobble: 0 }
];
/** What the moon of a month (0 for January) cares about. */
export function styleFor(month) { return { ...DEFAULT_STYLE, ...LEANINGS[((month % 12) + 12) % 12] }; }
