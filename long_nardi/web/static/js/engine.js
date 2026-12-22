// Long nardi: the rules, the scoring of moves and the notes written about them. Pure functions, no page.
//
// Each side counts its own road from 1 (its head) to 24; 25 means borne off. The two heads sit twelve
// points apart on the same loop, so point i on one side's road is point across(i) on the other's.

const HEAD = 1, OFF = 25, CHECKERS = 15;

function newGame() {
  const side = () => { const a = new Array(25).fill(0); a[HEAD] = CHECKERS; return a; };
  return { p: [side(), side()], off: [0, 0], turns: [0, 0] };
}

const clone = s => ({ p: [s.p[0].slice(), s.p[1].slice()], off: s.off.slice(), turns: s.turns.slice() });
const across = i => ((i + 11) % 24) + 1;
const taken = (s, pl, i) => s.p[1 - pl][across(i)] > 0;
const key = s => s.p[0].join('') + '|' + s.p[1].join('') + '|' + s.off.join(',');

function allHome(s, pl) {
  for (let i = 1; i <= 18; i++) if (s.p[pl][i]) return false;
  return true;
}

function pips(s, pl) {
  let n = 0;
  for (let i = 1; i <= 24; i++) n += s.p[pl][i] * (25 - i);
  return n;
}

// A wall of six points in a row with every one of the other side's checkers still behind it. Not allowed.
function sealed(s, pl) {
  const other = 1 - pl;
  if (s.off[other] > 0) return false;
  let run = 0;
  for (let j = 1; j <= 25; j++) {                      // j counts along the other side's road
    if (j <= 24 && s.p[pl][across(j)] > 0) { run++; continue; }
    if (run >= 6) {
      let ahead = false;
      for (let k = j; k <= 24; k++) if (s.p[other][k] > 0) { ahead = true; break; }
      if (!ahead) return true;
    }
    run = 0;
  }
  return false;
}

// Where a checker on `from` ends up with this die: a point, OFF, or 0 when it cannot go.
function landing(s, pl, from, die, headLeft) {
  if (!s.p[pl][from]) return 0;
  if (from === HEAD && headLeft <= 0) return 0;
  const to = from + die;
  if (to <= 24) return taken(s, pl, to) ? 0 : to;
  if (!allHome(s, pl)) return 0;
  if (to === OFF) return OFF;
  for (let i = 19; i < from; i++) if (s.p[pl][i]) return 0;   // a bigger die only bears off the rearmost
  return OFF;
}

function step(s, pl, from, to) {
  const n = clone(s);
  n.p[pl][from]--;
  if (to === OFF) n.off[pl]++; else n.p[pl][to]++;
  return n;
}

// How many checkers may leave the head this turn.
function headAllowance(s, pl, d1, d2) {
  return (d1 === d2 && s.turns[pl] === 0 && (d1 === 3 || d1 === 4 || d1 === 6)) ? 2 : 1;
}

// Every way to play these dice from here, each as far as it can go. Returns the longest ones only,
// since a side must play as many dice as it can. Doubles are walked in road order, which reaches
// every outcome once; two different dice are walked in both orders.
function plays(s, pl, dice, headLeft) {
  const found = [];
  const same = dice.length > 1 && dice.every(d => d === dice[0]);
  const orders = (same || dice.length < 2) ? [dice] : [dice, dice.slice().reverse()];
  const walk = (st, order, k, hl, steps, floor) => {
    if (!sealed(st, pl)) found.push({ steps, state: st });
    if (k >= order.length) return;
    const die = order[k];
    for (let from = floor; from <= 24; from++) {
      const to = landing(st, pl, from, die, hl);
      if (!to) continue;
      walk(step(st, pl, from, to), order, k + 1, hl - (from === HEAD ? 1 : 0),
        steps.concat([{ from, to, die }]), same ? from : 1);
    }
  };
  for (const order of orders) walk(s, order, 0, headLeft, [], 1);
  let max = 0;
  for (const f of found) if (f.steps.length > max) max = f.steps.length;
  let list = found.filter(f => f.steps.length === max);
  if (!same && dice.length === 2 && max === 1) {            // only one die can be played: it must be the larger
    const hi = Math.max(dice[0], dice[1]);
    if (list.some(f => f.steps[0].die === hi)) list = list.filter(f => f.steps[0].die === hi);
  }
  return { max, list };
}

const diceFor = (d1, d2) => (d1 === d2 ? [d1, d1, d1, d1] : [d1, d2]);

// Whole turns for a roll: one entry per different position reached. A turn with no legal step is a pass.
function turns(s, pl, d1, d2) {
  const { list } = plays(s, pl, diceFor(d1, d2), headAllowance(s, pl, d1, d2));
  const seen = new Set(), out = [];
  for (const f of list) {
    const k = key(f.state);
    if (seen.has(k)) continue;
    seen.add(k);
    const st = clone(f.state);
    st.turns[pl]++;
    out.push({ steps: f.steps, state: st });
  }
  return out;
}

// For the player's hand: which single steps may be made now, part-way through a turn.
// `need` is how many more steps the turn must still contain.
function legalSteps(s, pl, diceLeft, headLeft, need, mustUse) {
  const out = [];
  if (need <= 0) return out;
  const tried = new Set();
  for (let n = 0; n < diceLeft.length; n++) {
    const die = diceLeft[n];
    if (tried.has(die)) continue;
    tried.add(die);
    if (mustUse && die !== mustUse) continue;
    const rest = diceLeft.slice(0, n).concat(diceLeft.slice(n + 1));
    for (let from = 1; from <= 24; from++) {
      const to = landing(s, pl, from, die, headLeft);
      if (!to) continue;
      const next = step(s, pl, from, to);
      const after = plays(next, pl, rest, headLeft - (from === HEAD ? 1 : 0));
      if (after.max === need - 1 && after.list.length) out.push({ from, to, die });
    }
  }
  return out;
}

// What a turn must contain: how many steps, and whether a lone step has to use the larger die.
function demand(s, pl, d1, d2) {
  const dice = diceFor(d1, d2);
  const { max, list } = plays(s, pl, dice, headAllowance(s, pl, d1, d2));
  const mustUse = (d1 !== d2 && max === 1 && list.length && list.every(f => f.steps[0].die === list[0].steps[0].die))
    ? list[0].steps[0].die : 0;
  return { need: max, mustUse };
}

// ── Reading a position ────────────────────────────────────────────────────────────────────────────

// The longest run of pl's points that still has one of the other side's checkers behind it.
function wall(s, pl) {
  const other = 1 - pl;
  let best = 0, run = 0, start = 0;
  for (let j = 1; j <= 25; j++) {
    if (j <= 24 && s.p[pl][across(j)] > 0) { if (!run) start = j; run++; continue; }
    if (run > best) {
      let behind = false;
      for (let k = 1; k < start; k++) if (s.p[other][k] > 0) { behind = true; break; }
      if (behind) best = run;
    }
    run = 0;
  }
  return best;
}

// How free the other side is: open single steps, and how many of the six die faces it can use at all.
function freedom(s, pl) {
  const other = 1 - pl;
  let open = 0, faces = 0;
  for (let d = 1; d <= 6; d++) {
    let any = false;
    for (let j = 1; j <= 24; j++) {
      if (!s.p[other][j]) continue;
      if (landing(s, other, j, d, 1)) { open++; any = true; }
    }
    if (any) faces++;
  }
  return { open, faces };
}

// Of the 36 rolls, how many leave this side unable to play every die.
function stuckRolls(s, pl) {
  let stuck = 0;
  for (let a = 1; a <= 6; a++) for (let b = a; b <= 6; b++) {
    const dice = diceFor(a, b);
    if (plays(s, pl, dice, headAllowance(s, pl, a, b)).max < dice.length) stuck += (a === b ? 1 : 2);
  }
  return stuck;
}

function pointsHeld(s, pl) {
  let n = 0;
  for (let i = 2; i <= 24; i++) if (s.p[pl][i]) n++;
  return n;
}

function evaluate(s, pl) {
  const other = 1 - pl;
  if (s.off[pl] === CHECKERS) return 1e6;
  let score = -pips(s, pl);
  const racing = allHome(s, pl) || allHome(s, other);
  for (let i = 2; i <= 24; i++) {
    const n = s.p[pl][i];
    if (!n) continue;
    let behind = 0;
    const j = across(i);
    for (let k = 1; k < j; k++) behind += s.p[other][k];
    score += 4 + (behind ? 3 + Math.min(behind, 8) * 0.5 : 0);
    if (n > 2 && i < 19) score -= (n - 2) * 1.5;            // tall stacks outside home are idle wood
    if (i >= 19 && behind && !racing) score -= n * 0.8;     // home too early is out of the fight
  }
  score += [0, 0, 3, 8, 16, 26, 40][Math.min(wall(s, pl), 6)];
  const f = freedom(s, pl);
  score += (6 - f.faces) * 12 - f.open * 1.2;
  score -= s.p[pl][HEAD] * 2.2;
  score += s.off[pl] * 6;
  return score;
}

// ── Notes: what a move does, in words a person or a small model can weigh ──────────────────────────

function notes(before, after, pl) {
  const facts = [], tags = [];
  const add = (rank, text, tag) => { facts.push([rank, text]); if (tag) tags.push(tag); };
  const w0 = wall(before, pl), w1 = wall(after, pl);
  if (w1 >= 3 && w1 > w0) add(1, 'builds a wall of ' + w1, 'wall');
  else if (w1 >= 3 && w1 === w0) add(6, 'keeps the wall of ' + w1);
  else if (w0 >= 3 && w1 < w0) add(1, 'breaks the wall of ' + w0);
  const s0 = stuckRolls(before, 1 - pl), s1 = stuckRolls(after, 1 - pl);
  if (s1 >= 6 || s1 - s0 >= 4) add(2, 'leaves the other side stuck on ' + s1 + ' of 36 rolls', s1 > s0 ? 'wall' : '');
  let home0 = 0, home1 = 0;
  for (let i = 19; i <= 24; i++) { home0 += before.p[pl][i]; home1 += after.p[pl][i]; }
  const borne = after.off[pl] - before.off[pl];
  if (borne) add(3, 'bears off ' + borne, 'run');
  else if (home1 > home0) add(3, 'brings ' + (home1 - home0) + ' home', 'run');
  const left = before.p[pl][HEAD] - after.p[pl][HEAD];
  if (left > 0) add(4, (left === 2 ? 'two checkers leave' : 'a checker leaves') + ' the head, ' + after.p[pl][HEAD] + ' still there', 'head');
  let gained = 0, lost = 0, tallest = 0;
  for (let i = 2; i <= 24; i++) {
    if (after.p[pl][i] && !before.p[pl][i]) gained++;
    if (!after.p[pl][i] && before.p[pl][i]) lost++;
    if (i < 19 && after.p[pl][i] > before.p[pl][i] && after.p[pl][i] > tallest) tallest = after.p[pl][i];
  }
  if (gained) add(5, 'takes ' + (gained === 1 ? 'a new point' : gained + ' new points'), 'spread');
  if (lost) add(7, 'gives up ' + (lost === 1 ? 'a point' : lost + ' points'));
  if (tallest >= 4) add(8, 'stacks ' + tallest + ' on one point', 'stack');
  if (!facts.length) add(9, 'a quiet move forward');
  facts.sort((x, y) => x[0] - y[0]);                          // the three things that matter most, no more
  return { text: facts.slice(0, 3).map(f => f[1]).join('; '), tags: tags.filter(Boolean) };
}

const stepText = st => st.from + '/' + (st.to === OFF ? 'off' : st.to);
const turnText = t => (t.steps.length ? t.steps.map(stepText).join(' ') : 'no move');

// The best few turns for a roll, best first, each with its notes. This is the list a model chooses from.
function shortlist(s, pl, d1, d2, size) {
  const all = turns(s, pl, d1, d2);
  for (const t of all) t.score = evaluate(t.state, pl);
  all.sort((a, b) => b.score - a.score);
  const top = all.slice(0, size || 4);
  for (const t of top) { const n = notes(s, t.state, pl); t.notes = n.text; t.tags = n.tags; t.text = turnText(t); }
  return { options: top, count: all.length };
}

export { HEAD, OFF, CHECKERS, newGame, clone, across, taken, key, allHome, pips, sealed, landing, step,
  headAllowance, plays, diceFor, turns, legalSteps, demand, wall, freedom, stuckRolls, pointsHeld, evaluate,
  notes, stepText, turnText, shortlist };
