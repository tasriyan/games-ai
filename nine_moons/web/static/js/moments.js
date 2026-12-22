/* Nine Moons: the moments worth a remark.
   Plain code watches the board and names what just happened; the model (or a built-in line) only
   finds the words. So she calls a move a mistake only when the board proves it was one.
   Pure logic: the page calls look() before a move and afterSun() or afterMoon() once it is played. */

import { SUN, MOON, QUIET_LIMIT, closers, keyOf, moves, onBoard, other, play, total, unplay } from './morris.js';

/** What has to be remembered from one move to the next. */
export function newMemo() {
  return { sunJustTook: false, herThreatsBeforeSun: 0, sunCouldStop: false, moonSlipped: false, sunHadFork: false };
}

const justDown = st => st.hand[SUN] + st.hand[MOON] === 0 && st.ply === 18;
const nowFlying = (st, side) => st.flying && st.hand[side] === 0 && onBoard(st, side) === 3;

/** Could the side to play make a move that leaves the other side no line to complete? */
function couldStop(st) {
  const them = other(st.turn);
  for (const mv of moves(st)) {
    const undo = play(st, mv);
    const safe = st.winner !== 0 || closers(st, them).length === 0;
    unplay(st, undo);
    if (safe) return true;
  }
  return false;
}

/** Take stock before the side to play moves. */
export function look(st) {
  const sun = closers(st, SUN), moon = closers(st, MOON);
  const theirs = st.turn === SUN ? moon : sun;
  return { sun, moon, couldStop: theirs.length > 0 && couldStop(st) };
}

/** The moment, if any, after the Sun has played mv. `was` is look() from before the move. */
export function afterSun(st, mv, was, memo) {
  let beat = null;
  if (mv.take >= 0) beat = nowFlying(st, MOON) ? 'moon_flying' : memo.moonSlipped ? 'sun_mill_slip' : memo.sunHadFork ? 'sun_mill_fork' : 'sun_mill';
  else if (was.sun.length) beat = 'sun_missed';
  else if (was.moon.includes(mv.to)) beat = 'sun_blocks';
  else if (closers(st, SUN).length >= 2 && closers(st, MOON).length === 0) beat = 'sun_fork';
  else if (justDown(st)) beat = 'moving_begins';
  memo.sunJustTook = mv.take >= 0;
  memo.herThreatsBeforeSun = was.moon.length;
  memo.sunCouldStop = was.couldStop;
  return beat;
}

/** The moment, if any, after the Moon has played mv. */
export function afterMoon(st, mv, was, memo) {
  let beat = null;
  if (mv.take >= 0) {
    // She only crows about a gap you could have closed.
    beat = nowFlying(st, SUN) ? 'sun_flying' :
      memo.sunJustTook ? 'moon_mill' :
      memo.herThreatsBeforeSun >= 2 ? 'moon_mill_fork' :
      memo.herThreatsBeforeSun === 0 || memo.sunCouldStop ? 'moon_mill_gift' : 'moon_mill';
  } else if (was.sun.includes(mv.to)) beat = 'moon_blocks';
  else if (closers(st, MOON).length >= 2 && closers(st, SUN).length === 0) beat = 'moon_fork';
  else if (justDown(st)) beat = 'moving_begins';
  // A slip is a line she could have stopped and did not. Two lines open at once is your doing, not hers.
  const stillOpen = closers(st, SUN).length >= 1;
  memo.moonSlipped = mv.take < 0 && stillOpen && was.couldStop;
  memo.sunHadFork = mv.take < 0 && stillOpen && was.sun.length >= 2 && !was.couldStop;
  return beat;
}

/**
 * Has the night ended? Call after every move. `seen` counts the positions met since the last capture.
 * Returns null, or { kind, beat, result }:
 *   kind    'day' (you win), 'eclipse' (you win and she was full), 'night' (she wins), 'dusk' (a draw)
 *   result  'sun', 'moon' or 'draw', as the almanac records it
 */
export function judge(st, seen, full) {
  if (st.winner === SUN) {
    return { kind: full ? 'eclipse' : 'day', result: 'sun', beat: full ? 'eclipse' : st.reason === 'blocked' ? 'sun_wins_blocked' : 'sun_wins' };
  }
  if (st.winner === MOON) return { kind: 'night', result: 'moon', beat: st.reason === 'blocked' ? 'moon_wins_blocked' : 'moon_wins' };
  if (st.hand[SUN] + st.hand[MOON] === 0) {
    if (st.quiet === 0) for (const k of Object.keys(seen)) delete seen[k];   // a capture: no earlier position can come back
    const key = keyOf(st);
    seen[key] = (seen[key] || 0) + 1;
    if (seen[key] >= 3 || st.quiet >= QUIET_LIMIT) return { kind: 'dusk', result: 'draw', beat: 'draw' };
  }
  return null;
}

/** The plain numbers that go with a moment, for whoever writes the words.
 *  ended: 0 while the game goes on, 1 when you have won, 2 when she has. The page says 3 for a draw. */
export function factsOf(st) {
  return { suns: total(st, SUN), moons: total(st, MOON), to_place: st.hand[SUN] + st.hand[MOON], moves: st.ply, ended: st.winner };
}
