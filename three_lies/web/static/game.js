// The page of Three Lies. It draws what the server says the visitor knows, and sends back what the visitor does. Who is upstairs
// and which answers are lies it never hears before the card is in the door. Kept here is only what matters to the eye: the thing
// being looked at, the answer that is doubted, the card in the hand.
import { THINGS, boxOf, pointerAt } from './things.js';
import { Panes } from './window.js';
import { Ears } from './sound.js';

const $ = id => document.getElementById(id), KEY = document.querySelector('meta[name=house-key]').content;
const nice = t => String(t ?? '').replace(/(?<=[A-Za-z])'(?=[a-z]|-the)/g, '’'), safe = t => nice(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const big = t => t[0].toUpperCase() + t.slice(1), pic = name => `/static/pictures/${name}.webp`, count = n => ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'][n] ?? n;
const panes = new Panes(), ears = new Ears(), slow = matchMedia('(prefers-reduced-motion: reduce)');

let V = null, keeper = {}, prefs = {}, facts = {};                                     // from the server: the visit, the model's state, the preferences; and what is known about the pictures
let near = '', thing = '', from = '', doubt = '', meant = '', card = '', own = null;    // the close-up, the thing touched last, the answer called a lie, a question that may have been meant; own: what the page itself says about the thing
let notes = { struck: {}, seen: [] }, menu = false, sure = '', busy = false, waiting = false, closed = '', keys = false, called = '';           // called: what was called up the pipe last

// ── talking to the server ──────────────────────────────────────────────────────────────────────────────────────
async function post(action, data = {}) {
  const r = await fetch('/api/' + action, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-House-Key': KEY }, body: JSON.stringify(data) });
  if (r.status === 403) throw Error('another game'); return r.json();
}
async function act(action, data) {                         // one thing after the other: while he is speaking nothing else is asked
  if (busy) return {}; working(true); if (action !== 'tell' && $('text').value.trim() === called) $('text').value = ''; const t = setTimeout(() => { waiting = true; panes.quick = 10; draw(); }, 180);
  try {
    await remember.now(); const r = await post(action, data), before = V; if (r.visit) V = r.visit; if (!r.visit && r.error) V = { ...V, see: r.error };
    if (/^(arrive|enter|again|leave)$/.test(action) || before.at !== V.at) settle(/^(arrive|enter|again|leave)$/.test(action)); return r;
  } catch (e) { failed(e); return {}; } finally { clearTimeout(t); waiting = false; working(false); panes.quick = 24; }
}
function working(on) { busy = on; $('night').setAttribute('aria-busy', on); }
let later = 0;
function remember() { clearTimeout(later); later = setTimeout(remember.now, 400); }      // what is crossed out goes into the book too, but nobody waits for it
remember.now = async () => { if (!later) return; clearTimeout(later); later = 0; if (V?.at === 'room') await post('note', { notes }).catch(() => {}); };
function settle(fresh) { near = thing = doubt = meant = card = sure = ''; own = null; if (fresh) { $('text').value = called = ''; notes = structuredClone(V.night?.notes || { struck: {}, seen: [] }); panes.jump(V.night?.tide || 0); } }
function gone() { closed ||= 'The game has been closed. Start it again whenever you like: the house keeps everything as it was.'; draw(); }
function failed(e) { e.message === 'another game' ? gone() : missing(); }

let line = null, looking = false;                          // the stream on which the house tells the page something
function listen() {
  const s = line = new EventSource('/api/events?k=' + encodeURIComponent(KEY));
  s.addEventListener('keeper', e => { keeper = JSON.parse(e.data); if (menu) draw(); }); s.addEventListener('bye', () => { hangUp(); gone(); }); s.addEventListener('error', () => { if (s === line) missing(); });
}
function hangUp() { line?.close(); line = null; }
// The line is cut when the game is stopped, but also when the computer goes to sleep. Then the game is still there afterwards, and the evening goes on.
async function missing() {
  hangUp(); if (looking) return; looking = true;
  for (let tries = 1; ; tries++) {
    try {
      const r = await fetch('/api/state', { headers: { 'X-House-Key': KEY } }); if (r.status === 403) break;      // it has been started anew, with a window of its own
      const before = V.at; ({ visit: V, keeper, prefs } = await r.json()); if (before !== V.at) settle(false); looking = false; closed = ''; apply(); draw(); return listen();
    } catch { if (tries === 3) gone(); }
    await new Promise(r => setTimeout(r, Math.min(5000, 700 * tries)));
  }
  gone();
}

// ── what the visitor does ──────────────────────────────────────────────────────────────────────────────────────
const does = {
  arrive: d => act('arrive', { night: +d.night }), enter: () => act('enter'), again: () => act('again'), leave: () => act('leave'), out: () => act('out'), who: () => act('who'),
  look(d) {
    const p = V.night.places[from = thing = d.thing]; near = p.near ? thing : ''; meant = ''; own = p.see[Math.min(V.night.tide ? 1 : 0, p.see.length - 1)]; if (!notes.seen.includes(thing)) notes.seen.push(thing);
    if (busy || doubt) remember(); else return act('look', { thing });                    // he doesn't grumble while he is thinking, or waiting to be shown something
  },
  away() { near = ''; },
  ask(d) { near = thing = doubt = meant = ''; own = null; V.say = ''; return act('ask', { sign: d.sign }); },
  heard(d) { V.say = V.night.words[d.sign] || ''; V.see = ''; own = null; },
  async lie(d) {
    if (doubt === d.sign) return never(); doubt = d.sign; meant = ''; if (!near) { thing = ''; own = null; }
    if (!(await act('doubt', { sign: d.sign })).ok) doubt = '';
  },
  async prove() {
    const sign = doubt, r = await act('show', { sign, thing }); if (!r.visit) return; doubt = ''; own = null; if (!V.night?.right[sign]) near = thing = '';
  },
  strike(d) { const x = notes.struck[d.sign] ||= []; x.includes(d.value) ? x.splice(x.indexOf(d.value), 1) : x.push(d.value); remember(); },
  card(d) { card = d.card; }, putback, insert: () => act('card', { card }),
  menu() { menu = true; }, close,
  sure(d) { if (sure !== d.what) { sure = d.what; return; } sure = ''; menu = false; return d.what === 'quit' ? quit() : does[d.what](d); },
  retry: async () => { keeper = (await post('prefs', { model: true })).keeper; },
};
function never() { doubt = V.say = ''; if (!near) { V.see = thing = ''; own = null; } }
function putback() { const c = card; card = ''; draw(); $('c-' + c)?.focus({ preventScroll: true }); }
function close() { menu = false; sure = ''; draw(); ($('menu').offsetParent ? $('menu') : document.querySelector('.foot [data-do=menu]'))?.focus({ preventScroll: true }); }
async function quit() { await remember.now(); hangUp(); await post('quit').catch(() => {}); window.close(); closed = 'You can close this window. The house keeps everything as it was.'; }
async function tell(text) {
  own = near ? own : null; meant = ''; V.say = ''; const r = await act('tell', { text }); if (r.asked) { near = thing = doubt = ''; own = null; } meant = r.unsure || ''; if (r.doubt) doubt = r.doubt; if (r.unsure) own = null; if (!r.ok) own = r.error || null;
}
async function prefer(change) {
  prefs = { ...prefs, ...change }; apply(); try { const r = await post('prefs', change); prefs = r.prefs; keeper = r.keeper; } catch (e) { failed(e); } apply(); draw();
}
function apply() { panes.still = !prefs.moving || slow.matches; if (woken) ears.turn(prefs.sound); }
let woken = false;                                         // a browser lets nothing be heard before somebody has touched the page
for (const e of ['pointerdown', 'keydown']) addEventListener(e, () => { if (!woken) { woken = true; apply(); hear(); } }, { capture: true });
const hear = () => ears.hear({ at: V.at, night: V.night?.number || V.outside?.number || 1, tide: V.night ? V.night.tide / V.night.steps : 0, near, say: V.say });

// ── the lamp ───────────────────────────────────────────────────────────────────────────────────────────────────
// It is put together again from nine slivers, one from everybody who is let out. Each has its own light.
const LIGHT = { vesper: '#dfe8ff', mona: '#f3eccb', elmo: '#8fb4ff', halley: '#bfe9ff', will: '#b7f0a0', bolt: '#ffe45c', iris: ['#e8543f', '#f0b82a', '#5fb865', '#3f8fd9', '#8a5fc9'], aurora: ['#4fd48f', '#59c8c0', '#9a6fe0'], dawn: ['#ffd06a', '#f58f73', '#b06ab8'] };
function ring(newest) {
  const got = V.nights.filter(n => n.guest), a = (r, t) => { const w = (t - 90) * Math.PI / 180; return `${(50 + r * Math.cos(w)).toFixed(2)} ${(50 + r * Math.sin(w)).toFixed(2)}`; };
  const part = i => `M${a(46, i * 40 + 3)}A46 46 0 0 1 ${a(46, i * 40 + 37)}L${a(24, i * 40 + 33)}A24 24 0 0 0 ${a(24, i * 40 + 7)}Z`;
  const paint = got.map((n, i) => [].concat(LIGHT[n.guest])).map((c, i) => `<linearGradient id="light${i}" gradientUnits="userSpaceOnUse" x1="${a(35, i * 40 + 3).split(' ')[0]}" y1="${a(35, i * 40 + 3).split(' ')[1]}" x2="${a(35, i * 40 + 37).split(' ')[0]}" y2="${a(35, i * 40 + 37).split(' ')[1]}">${c.map((x, k) => `<stop offset="${c.length > 1 ? k / (c.length - 1) : 0}" stop-color="${x}"/>`).join('')}</linearGradient>`).join('');
  return `<svg class="ring" viewBox="0 0 100 100" role="img" aria-label="The lamp: ${count(got.length)} of nine slivers of light"><defs>${paint}</defs>${Array.from({ length: 9 }, (_, i) => `<path d="${part(i)}" ${got[i] ? `fill="url(#light${i})"${got[i].number === newest ? ' class="new"' : ''}` : 'fill="none" stroke="#5f8d92" stroke-width="1.5"'}/>`).join('')}</svg>`;
}

// ── the pages before and after ─────────────────────────────────────────────────────────────────────────────────
const button = (what, text, kind = 'quiet', more = '') => `<button class="${kind}" data-do="${what}" ${more}>${text}</button>`, paras = list => list.map(t => `<p>${safe(t)}</p>`).join(''), says = list => list.map(t => `<q>${safe(t)}</q>`).join('');
const nextNight = () => V.nights.find(n => n.number === V.night.number + 1), first = () => button('leave', 'First page');
function lies(e) { return `<div class="more"><h3>His three lies</h3><ul>${e.lies.map(l => `<li><b>“${safe(l.said)}.”</b> ${safe(l.short)} <i>${safe(l.how)}</i></li>`).join('')}</ul><p>${safe(e.blamed)}${e.missing ? ' ' + safe(e.missing) : ''}</p></div>`; }
function night(n) {
  const before = V.nights.find(m => m.number === n.number - 1), tried = n.tries === 1 ? 'once' : n.tries === 2 ? 'twice' : `${count(n.tries)} times`;
  const how = !n.open ? `Comes after “${before.name}”` : n.going_on ? 'Go on where you left off' : n.won ? `You let ${n.name_of} out${n.tries > 1 ? `, at the ${['', '', 'second', 'third', 'fourth', 'fifth'][n.tries] || n.tries + 'th'} try` : ''}` : n.lost ? `He still has his guest. You tried ${tried}` : n.when;
  return `<li>${button('arrive', `<i style="${n.open ? `background-image:url(${pic(n.number + (n.won ? '-home' : '-outside'))})` : ''}"></i><b>${safe(n.name)}</b><span>${safe(how)}</span>`, 'visit', `data-night="${n.number}" id="night-${n.number}" ${n.open ? '' : 'disabled'}`)}</li>`;
}
const foot = () => `<div class="foot">${button('sound', prefs.sound ? 'Turn the sound off' : 'Turn the sound on')}${button('menu', 'Menu')}${button('sure', sure === 'quit' ? 'Really close it?' : 'Close the game', 'quiet', 'data-what="quit" id="quit"')}</div>`;
const pages = {
  title: () => ['0-title', 'A small white house on tall stilts, alone on wet sand after sunset. The room at the top is lit by a pale light, and footprints lead up to the stairs.',
    `<div class="front"><div class="head"><h1>Three Lies</h1>${ring()}</div><div class="body"><p>When the sea goes out you can walk to the house on stilts. The keeper always has somebody upstairs, and never says who. Whatever else you ask him, he is glad to lie about it.</p></div>
     <p class="small">${V.nights.every(n => n.won) ? 'Everybody he has asked so far is out again.' : 'Three nights so far.'} Six more guests have yet to be asked.</p>${foot()}</div><ul class="nights">${V.nights.map(night).join('')}</ul>`],
  outside: () => [V.outside.number + '-outside', V.outside.alt, `<${V.outside.number === 1 ? 'h1' : 'h2'}>${safe(V.outside.name)}</${V.outside.number === 1 ? 'h1' : 'h2'}><div class="body">${paras(V.outside.text)}</div><div class="acts">${button('enter', waiting ? 'You knock…' : 'Go in', 'big')}${button('sound', prefs.sound ? 'Turn the sound off' : 'Turn the sound on')}${button('leave', 'Not tonight')}</div>`],
  lost() { const e = V.night.end, n = nextNight(); return [V.night.number + '-lost', e.alt, `<h2>At least there’s a boat</h2><div class="body"><p>${safe(e.wrong)}</p><q>“${safe(V.say)}”</q><p>${safe(e.text)}</p><p class="count">${safe(e.count)}</p></div>
     <div class="acts">${button('again', 'Try the night again', 'big')}${n ? button('arrive', `Go on to “${safe(n.name)}”`, 'quiet', `data-night="${n.number}"`) : ''}${button('who', 'Show me who it was')}${first()}</div>`]; },
  shown() { const e = V.night.end, n = nextNight(); return [V.night.number + '-lamp', e.alt, `<h2>${safe(e.title)}</h2><div class="body">${paras(e.text)}</div>${lies(e)}<div class="acts">${button('again', 'Try the night again', 'big')}${n ? button('arrive', `Go on to “${safe(n.name)}”`, 'quiet', `data-night="${n.number}"`) : ''}${first()}</div>`]; },
  open() { const e = V.night.end; return [V.night.number + '-lamp', e.alt, `<h2>${safe(e.title)}</h2><div class="body">${paras(e.text)}${says(e.says)}</div><div class="acts">${button('out', safe(e.go), 'big')}</div>`]; },
  home() { const e = V.night.end, n = nextNight(); return [V.night.number + '-home', e.alt, `<div class="head"><h2>${safe(e.title)}</h2>${ring(V.night.number)}</div><div class="body"><p>${safe(e.text)}</p><p>${safe(e.says)}</p><p class="count">${safe(e.count)}</p>${n ? '' : '<p>That is as far as it goes for now. Six more guests have yet to be asked.</p>'}</div>${lies(e)}
     <div class="acts">${n ? button('arrive', `On to “${safe(n.name)}”`, 'big', `data-night="${n.number}"`) + first() : button('leave', 'Back to the first page', 'big')}${button('again', 'Play it again')}</div>`]; },
};

// ── the room ───────────────────────────────────────────────────────────────────────────────────────────────────
const dot = v => /^(blue|yellow|red)$/.test(v) ? `<span class="dot ${v}"></span>` : '', word = (s, v) => V.signs[s].values[v], out = (g, s) => (notes.struck[s] || []).includes(g[s]), down = g => Object.keys(V.signs).some(s => out(g, s));
let room = 0, shown = '', closeup = '';                      // what is on the picture now: the night, the story page, the close-up
function furnish(n) {                                      // the pictures and the things of a night, once
  if (room === n.number) return; room = n.number; $('night').dataset.night = room; $('room').src = pic(room + '-room'); $('room').alt = n.room; $('deep').src = pic(room + '-flood'); $('deep').alt = '';
  $('spots').innerHTML = Object.entries(n.places).map(([k, p]) => { const [x, y, w, h] = boxOf(k), d = THINGS[k].dot; return `<button class="spot" id="s-${k}" data-do="look" data-thing="${k}" aria-label="${safe(p.name)}" title="${safe(p.name)}" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%${d ? `;--x:${d[0]}%;--y:${d[1]}%` : ''}"></button>`; }).join('');
  place($('roomsky'), facts[room + '-room']?.box); panes.show(room); fetchAhead(Object.values(n.places).map(p => p.near && `${room}-${p.near}`).concat(room + '-lamp', room + '-lost', room + '-home'));
}
const place = (e, box) => { e.hidden = !box; if (box) e.style.cssText = `left:${box[0]}%;top:${box[1]}%;width:${box[2]}%;height:${box[3]}%`; };
const ahead = new Map();                                   // pictures that will be wanted soon, fetched one after the other
let queue = Promise.resolve(); function fetchAhead(names) { for (const n of new Set(names)) if (n && !ahead.has(n)) { const i = new Image(); ahead.set(n, i); queue = queue.then(() => new Promise(r => { i.onload = i.onerror = r; i.src = pic(n); })); } }
function point(img, name, tide) { const f = facts[name]; img.hidden = !f?.path; if (img.hidden) return; if (!img.src.endsWith(name + '.webp')) img.src = pic(name); const [x, y, w, h] = pointerAt(f, tide); img.style.cssText = `--x:${x}%;--y:${y}%;--w:${w}%;--h:${h}%`; }

function drawStage(n, inside, flood) {
  const tell = !inside, P = inside && !flood && n.places[near] ? n.places[near] : null;
  // the pages of the story, each laid over the one before
  const [name, alt] = tell ? pages[V.at]() : [''], page = tell ? V.at + name : ''; if (page !== shown) {
    const old = [...$('fulls').children]; shown = page;
    if (page) { const l = document.createElement('div'); l.className = 'layer on' + (V.at === 'open' && $('world').classList.contains('on') ? ' door' : ''); l.dataset.k = V.at; l.innerHTML = `<div class="frame" data-k="${name.slice(2)}"><img alt="${safe(alt)}" src="${pic(name)}"></div>`; if (V.at === 'shown' || V.at === 'open') l.dataset.k = 'lamp'; $('fulls').append(l); setTimeout(() => old.forEach(o => o.remove()), 1700); }
    else old.forEach(o => { o.classList.add('go'); setTimeout(() => o.remove(), 750); });
  }
  $('night').classList.toggle('through', V.at === 'open'); $('world').classList.toggle('on', inside); $('world').inert = !inside || flood || !!P; $('near').classList.toggle('on', !!P); $('near').inert = !P; $('back').hidden = !P;
  if (!n) { panes.look(null); if (V.outside) { panes.show(V.outside.number); fetchAhead([V.outside.number + '-room']); } return; } furnish(n);      // while the story is read the room gets ready
  if (P && closeup !== room + near) {
    const name = `${room}-${P.near}`, f = facts[name] || {}; closeup = room + near; $('nearframe').dataset.k = near; $('nearframe').innerHTML = `<i class="sky"></i><img alt="${safe(P.alt || P.name + ', from close by')}" src="${pic(name)}"><img class="pointer" alt="">`; place($('nearframe').firstElementChild, f.box);
  }
  if (P) point($('nearframe').lastElementChild, `${room}-${P.near}-pointer`, n.tide); point($('pointer'), room + '-pointer', n.tide);
  $('deep').classList.toggle('up', n.flooded); $('world').classList.toggle('marks', prefs.marks && !flood); $('world').classList.toggle('doubting', !!doubt); for (const e of $('spots').children) e.classList.toggle('seen', notes.seen.includes(e.dataset.thing));
  // the sea behind whichever picture has glass in it
  panes.tide = n.tide; const f = P ? facts[`${room}-${P.near}`] : facts[room + '-room'], pane = P ? $('nearframe').firstElementChild : $('roomsky'); panes.look(inside && f?.box ? pane : null, P ? P.near : 'main', f?.box, f?.size);
}

function drawTalk(n) {
  const T = n.steps, flood = n.flooded; $('steps').innerHTML = Array.from({ length: T }, (_, i) => `<b class="${i < n.tide ? 'wet' : ''}"></b>`).join(''); $('tide').setAttribute('aria-label', `The tide is on step ${n.tide} of ${T}`);
  $('see').textContent = nice(own ?? V.see); $('say').classList.toggle('waiting', waiting); $('say').textContent = waiting ? '' : V.say && `“${nice(V.say)}”`; $('prove').hidden = !(doubt && thing); $('prove').disabled = busy;
  $('prove').innerHTML = doubt && `This proves it ${doubt === 'hour' || doubt === 'seat' ? 'wasn’t' : 'isn’t'} ${safe(word(doubt, n.said[doubt]))}<small>${n.wrong} steps if not</small>`;
  $('asks').innerHTML = Object.entries(V.signs).map(([s, sign]) => { const v = n.said[s], right = n.right[s], x = notes.struck[s] || [];
    return `<div class="ask${doubt === s ? ' on' : ''}${meant === s ? ' meant' : ''}"><button class="q" id="q-${s}" data-do="ask" data-sign="${s}" ${v || flood || waiting ? 'disabled' : ''}>${safe(sign.ask)}<small>${v || flood ? '' : n.tide + 1 >= T ? 'the last step' : '1 step'}</small></button>
      <div class="a">${!v ? '' : `<button class="heard" id="h-${s}" data-do="heard" data-sign="${s}" title="What he said about it">${right ? `<s>${v}</s> ${right}` : v}</button>${right ? '<em>true</em>' : flood ? '' : `<button class="lie" id="l-${s}" data-do="lie" data-sign="${s}">${doubt === s ? 'Never mind' : 'That’s a lie'}</button>`}`}</div>
      <div class="vals" role="group" aria-label="Cross out what can’t be true">${Object.keys(sign.values).map(v => `<button class="v" id="v-${v}" data-do="strike" data-sign="${s}" data-value="${v}" aria-pressed="${x.includes(v)}">${dot(v)}${v}</button>`).join('')}</div></div>`; }).join('');
  $('text').disabled = $('send').disabled = flood; $('text').placeholder = flood ? 'He has stopped answering' : 'Or say something up the pipe';
  const free = new Set(V.nights.filter(m => m.won && m.number !== n.number).map(m => m.guest));
  $('cards').innerHTML = V.guests.map(g => `<button class="c${down(g) ? ' down' : ''}${free.has(g.id) ? ' free' : ''}" id="c-${g.id}" data-do="card" data-card="${g.id}"><b>${safe(g.name)}</b>${Object.keys(V.signs).map(s => `<span>${dot(g[s])}<u class="${out(g, s) ? 'x' : ''}">${g[s]}</u></span>`).join('')}<i>${safe(g.note)}</i></button>`).join('') +
    `<p class="tip">${V.guests.every(down) ? 'Nobody like that ever comes here. Something is crossed out wrongly.' : 'Cross out what can’t be true. Tap a card to try it in the door.'}</p>`; fit();
}

// How large the lettering can be: a style sheet can't know how often a line will wrap, so this measures. First what is said and seen, or the page of the story; then the cards.
function squeeze(e, over) { delete e.dataset.tight; for (let t = 1; t < 5 && e.offsetParent && over(e); t++) e.dataset.tight = t; }
const spills = e => { const b = e.getBoundingClientRect(), k = [...e.children].filter(c => c.offsetHeight).map(c => c.getBoundingClientRect()); return k.some(c => c.top < b.top - 1 || c.bottom > b.bottom + 1); };
let fitted = '';
function fit() {
  squeeze($('say').parentElement, spills); squeeze($('tell'), e => e.scrollHeight - e.clientHeight > 1);
  const d = $('deck'), w = d.clientWidth, key = d.hidden ? '' : w + 'x' + d.clientHeight; if (key === fitted) return; fitted = key; delete d.dataset.rows; delete d.dataset.size;
  if (!key || getComputedStyle(d).containerType !== 'size') return;                          // in tall and narrow windows the cards are as high as they like
  for (const [rows, size] of w > 760 ? [[1, 3], [1, 2], [1, 'small'], [1, 1], [1, 0]] : [...w < 680 ? [] : [[2, 5], [2, 4]], [2, 3], [2, 2], [1, 'small'], [2, 1], [2, 0], [1, 0]]) {
    d.dataset.rows = rows; d.dataset.size = size; if ($('cards').offsetHeight + 6 <= d.clientHeight && [...$('cards').children].every(c => c.scrollWidth <= c.clientWidth)) break; }
}
const refit = () => { fitted = ''; fit(); };

// ── what lies on top: a card held up to the light, or the menu ─────────────────────────────────────────────────
function drawOver() {
  const g = V.guests.find(g => g.id === card), before = V.nights.find(n => n.won && n.guest === card && n.number !== V.night?.number), toggle = (name, text, small) => `<label><span>${text}${small ? `<small>${small}</small>` : ''}</span><input type="checkbox" role="switch" id="p-${name}" data-pref="${name}" ${prefs[name] ? 'checked' : ''}></label>`;
  $('over').hidden = !g && !menu && !closed; $('night').inert = !$('over').hidden;
  if (closed) $('over').innerHTML = `<div class="sheet" role="alertdialog" aria-label="Closed"><h3>Good night</h3><p>${safe(closed)}</p></div>`;
  else if (g) $('over').innerHTML = `<div class="sheet" role="dialog" aria-label="${safe(g.name)}’s card"><h2>${safe(g.name)}</h2><p class="pencil">${safe(g.note)}</p><dl>${Object.keys(V.signs).map(s => `<dt>${{ hour: 'Comes', coat: 'Coat', tea: 'In the tea', seat: 'Sits' }[s]}</dt><dd>${dot(g[s])}${safe(word(s, g[s]))}</dd>`).join('')}</dl>
    <p class="cost">${before ? `You let ${safe(g.name)} out on another night, “${safe(before.name)}”. ` : ''}The door takes one card. If it is the wrong one, the night is over.</p><div class="row">${button('insert', 'Put it in the door', 'big', 'id="insert"')}${button('putback', 'Put it back')}</div></div>`;
  else if (menu) {
    const s = keeper.status, m = safe(keeper.model), how = !prefs.model ? 'He says lines that were written for him.' : s === 'ready' ? `He is speaking through ${m}.` : s === 'starting' ? `${m || 'The model'} is waking up. Until then he says lines that were written for him.` : s === 'none' ? 'Ollama is running, but it has no model yet. He says lines that were written for him.' : 'Ollama doesn’t answer. He says lines that were written for him.';
    $('over').innerHTML = `<div class="sheet" role="dialog" aria-label="Menu"><h3>Menu</h3><div class="set">${toggle('sound', 'Sound', 'The sea, the stove, the clock and the weather')}${toggle('marks', 'Dots on everything you can touch')}${toggle('moving', 'The sea outside moves', 'Turn it off if the computer has enough to do')}</div>
      <div class="set who">${toggle('model', 'A model on this computer speaks for him', 'It also picks whom he blames. Nothing leaves the computer.')}${prefs.model && keeper.models?.length ? `<select id="which" aria-label="Which model">${keeper.models.map(n => `<option ${n === keeper.model ? 'selected' : ''}>${safe(n)}</option>`).join('')}</select>` : ''}<p role="status">${how}${prefs.model && /unreachable|none|error/.test(s) ? ` ${button('retry', 'Try again', 'link')}` : ''}</p></div>
      <div class="leave">${V.at === 'room' ? button('sure', sure === 'again' ? 'Really start over?' : 'Start this night over', `quiet${sure === 'again' ? ' sure' : ''}`, 'data-what="again" id="over-again"') + button('leave', 'Leave, and go on another time') : ''}${button('sure', sure === 'quit' ? 'Really close it?' : 'Close the game', `quiet${sure === 'quit' ? ' sure' : ''}`, 'data-what="quit" id="over-quit"')}${button('close', V.at === 'room' ? 'Back to the room' : 'Back', 'quiet', 'id="closemenu"')}</div></div>`; }
}

let told = '';
function draw() {
  if (!V) return; const focus = document.activeElement?.id, n = V.night, inside = V.at === 'room', tell = !inside, flood = inside && n.flooded;
  drawStage(n, inside, flood); $('night').classList.toggle('telling', tell); $('talk').hidden = $('deck').hidden = tell; $('tell').hidden = !tell;
  if (tell) { const html = pages[V.at]()[2]; if ($('tell').dataset.html !== html) { $('tell').innerHTML = html; $('tell').dataset.html = html; } if (told !== V.at) { $('tell').scrollTop = 0; $('tell').dataset.at = V.at; } fit(); } else drawTalk(n);
  const turned = told && told !== V.at; told = V.at; drawOver(); if (!closed) hear();
  $('sound').setAttribute('aria-pressed', prefs.sound); $('sound').setAttribute('aria-label', prefs.sound ? 'Turn the sound off' : 'Turn the sound on');
  // whoever plays by keyboard stays where they were, or goes on to what has taken its place
  const f = $(focus), next = card || menu ? !$('over').contains(f) && (card ? $('insert') : $('closemenu')) : f && !f.disabled && f.offsetParent && !f.closest('[inert]') ? f : near && focus?.startsWith('s-') ? $('back') : focus?.startsWith('q-') ? $('l-' + focus.slice(2)) : focus === 'prove' ? near ? $('back') : $('s-' + from) : turned && keys ? tell ? $('tell').querySelector('.big') : document.querySelector('.q:enabled') || $('text') : null;
  if (next && next !== document.activeElement) next.focus({ preventScroll: true });
}

// ── hands ──────────────────────────────────────────────────────────────────────────────────────────────────────
document.addEventListener('click', async e => {
  if (e.detail > 1 && !e.target.closest('input,select,label')) return;                      // a double click counts once: its second half would land on whatever has just appeared there
  const b = e.target.closest('button'), d = b?.dataset; if (sure && d?.do !== 'sure') { sure = ''; if (!b) draw(); }
  if (e.target.id === 'over') return card ? putback() : menu ? close() : 0; if (!b) { if (e.target.closest('#near')) { back(); } return; }
  if (b.id === 'back') return back(); if (b.id === 'send') return; if (b.id === 'sound' || d.do === 'sound') return prefer({ sound: !prefs.sound }); if (b.id === 'menu') { menu = true; return draw(); }
  if (!d.do || b.disabled) return; if (d.do === 'leave') menu = false; const going = does[d.do](d); draw(); if (going?.then) { await going; draw(); }
});
function back() { near = ''; draw(); $('s-' + from)?.focus({ preventScroll: true }); }
$('typed').addEventListener('submit', async e => { e.preventDefault(); const t = $('text').value.trim(); if (!t || busy) return; called = t; const going = tell(t); draw(); await going; draw(); if (!$('text').disabled) $('text').select(); });
document.addEventListener('change', e => { if (e.target.dataset.pref) prefer({ [e.target.dataset.pref]: e.target.checked }); else if (e.target.id === 'which') prefer({ model_name: e.target.value }); });
addEventListener('keydown', e => { keys = true; if (e.key !== 'Escape' || !V) return; if (card) putback(); else if (menu) close(); else if (near) back(); else if (doubt) { never(); draw(); } });
addEventListener('pointerdown', () => { keys = false; }, { capture: true }); addEventListener('resize', fit); slow.addEventListener('change', apply); document.fonts.ready.then(refit); document.fonts.addEventListener('loadingdone', refit);
const lastly = (action, data) => fetch('/api/' + action, { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json', 'X-House-Key': KEY }, body: JSON.stringify(data) }).catch(() => {});
addEventListener('pagehide', () => { if (later && V?.at === 'room') lastly('note', { notes }); lastly('goodbye', {}); });      // a window that goes without a word is waited for
addEventListener('pageshow', e => { if (e.persisted) location.reload(); });

try {
  const [state, pictures] = await Promise.all([fetch('/api/state', { headers: { 'X-House-Key': KEY } }).then(r => r.json()), fetch('/static/pictures.json').then(r => r.json())]);
  ({ visit: V, keeper, prefs } = state); facts = pictures; settle(true); if (V.at === 'room') { V.say = ''; V.see = 'You are back in his room, and everything is as you left it.' + (V.night.flooded ? ' The water is over the floor. There is time for one card.' : ''); }
  apply(); draw(); listen(); fetchAhead(V.nights.filter(n => n.open).map(n => n.number + '-outside'));
} catch (e) { console.error(e); V ||= { at: 'title', nights: [], guests: [], signs: {}, night: null }; closed = 'The game doesn’t answer. Start it again, then reload this page.'; $('over').hidden = false; $('over').innerHTML = `<div class="sheet"><h3>Nobody at home</h3><p>${closed}</p></div>`; }
