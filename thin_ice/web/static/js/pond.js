// Draws the pond: the swept and snowy squares, the figures, the trails they leave, and the cracks under them.
// Everything is SVG text in a 1020 x 1020 box. The board is 800 wide and starts at 110, 110. Nothing here knows the rules.

export const B0 = 110, SQ = 100, VIEW = 1020;
export const PX = s => B0 + (s & 7) * SQ, PY = s => B0 + (7 - (s >> 3)) * SQ;
export const INK = { line: '#14203C', red: '#E5432B', navy: '#2A3F73', paper: '#FBF7EE', skin: '#F7DCC6', ice: '#A5CBDB', ring: '#C8E0EA', water: '#0F3B55', gold: '#FFC83A' };
const O = `stroke="${INK.line}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"`;

export function seeded(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const DEFS = `<defs>
  <pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(28)"><circle cx="1.6" cy="1.6" r="1.25" fill="#2D6688"/></pattern>
  <clipPath id="sunk"><rect x="0" y="0" width="100" height="56"/></clipPath>
</defs>`;

// ---- the figures ---------------------------------------------------------------------------------------------
// Each is drawn in a 100 x 100 box standing on y = 92. The red coats are White in a chess book, the navy coats Black.

export function figure(p, noShadow) {
  const white = p <= 'Z', t = p.toLowerCase(), T = white ? INK.red : INK.navy, D = INK.paper, L = INK.line;
  const shadow = noShadow ? '' : '<ellipse cx="61" cy="92.5" rx="28" ry="6.2" fill="url(#dots)"/>';
  const skates = `<path d="M38.5 92.5h9.5M52 92.5h9.5" fill="none" ${O}/>`;
  const eyes = (y, dx = 3.9) => `<circle cx="${50 - dx}" cy="${y}" r="1.25" fill="${L}"/><circle cx="${50 + dx}" cy="${y}" r="1.25" fill="${L}"/>`;
  if (t === 'p') {
    return shadow + skates +
      `<path d="M35 91.5Q34 67 50 63.5Q66 67 65 91.5Z" fill="${T}" ${O}/>` +
      `<circle cx="50" cy="50.5" r="11" fill="${INK.skin}" ${O}/>` + eyes(54.6) +
      `<rect x="40" y="60.2" width="20" height="6.4" rx="3.2" fill="${D}" ${O}/>` +
      `<path d="M38.6 49A11.5 12.6 0 0 1 61.4 49Z" fill="${T}" ${O}/>` +
      `<rect x="36.4" y="45.8" width="27.2" height="5.6" rx="2.8" fill="${D}" ${O}/>` +
      `<circle cx="50" cy="33.4" r="5" fill="${D}" ${O}/>`;
  }
  if (t === 'b') {
    return shadow + skates +
      `<path d="M58 51.5L78 40L81 46.5L60 57Z" fill="${D}" ${O}/>` +
      `<path d="M36 91.5Q36 59 50 53Q64 59 64 91.5Z" fill="${T}" ${O}/>` +
      `<circle cx="50" cy="40" r="10.5" fill="${INK.skin}" ${O}/>` + eyes(43.6) +
      `<rect x="41" y="49.4" width="18" height="6.4" rx="3.2" fill="${D}" ${O}/>` +
      `<path d="M39.6 37.5Q46 21 50 5.5Q54 21 60.4 37.5Z" fill="${T}"/>` +
      `<path d="M42 30.5L54.4 21.2L55.8 25.6L43.6 34.6Z" fill="${D}"/>` +
      `<path d="M39.6 37.5Q46 21 50 5.5Q54 21 60.4 37.5Z" fill="none" ${O}/>` +
      `<rect x="37.8" y="34.6" width="24.4" height="5.6" rx="2.8" fill="${D}" ${O}/>`;
  }
  if (t === 'r') {
    return shadow +
      `<path d="M21 88.5Q21 92.5 26 92.5H76" fill="none" ${O}/>` +
      `<rect x="31" y="42" width="38" height="49.5" fill="${T}" ${O}/>` +
      [27, 44.5, 62].map(x => `<rect x="${x}" y="21" width="11" height="11" fill="${T}" ${O}/>`).join('') +
      `<rect x="27" y="30" width="46" height="13" fill="${T}" ${O}/>` +
      [27, 44.5, 62].map(x => `<rect x="${x - 1.2}" y="17.6" width="13.4" height="5.6" rx="2.8" fill="${D}" ${O}/>`).join('') +
      `<path d="M43 91.5V71a7 7 0 0 1 14 0V91.5Z" fill="${D}" ${O}/>` +
      `<rect x="44.6" y="48.6" width="10.8" height="10.8" rx="1.6" fill="${D}" ${O}/>` +
      `<path d="M50 48.6v10.8M44.6 54h10.8" fill="none" stroke="${L}" stroke-width="1.6"/>`;
  }
  if (t === 'n') {
    const pony =
      [[36, 74, 17.5], [44, 77, 14.5], [58, 77, 14.5], [66, 74, 17.5]].map(([x, y, h]) => `<rect x="${x}" y="${y}" width="6.4" height="${h}" rx="1.4" fill="${T}" ${O}/>`).join('') +
      `<path d="M31 62Q19 68 23 87Q30 79 34 70Z" fill="${D}" ${O}/>` +
      `<ellipse cx="50" cy="68" rx="22" ry="12.6" fill="${T}" ${O}/>` +
      `<path d="M67.5 37L68.5 24.5L75 34Z" fill="${T}" ${O}/>` +
      `<path d="M59 67L64 42Q66 31 75 35L86.5 44Q89.5 48 85.5 51.5L76 52.5L74 67Z" fill="${T}" ${O}/>` +
      `<path d="M61 63L65.2 40Q65 35.6 61.6 37L54.6 60Z" fill="${D}" ${O}/>` +
      `<path d="M40 57.5H60V74.5Q50 80.5 40 74.5Z" fill="${D}" ${O}/>` +
      `<path d="M40 64.5H60" fill="none" stroke="${T}" stroke-width="3"/>` +
      `<circle cx="79" cy="44" r="1.4" fill="${white ? L : D}"/>`;
    return shadow + (white ? pony : `<g transform="translate(100 0) scale(-1 1)">${pony}</g>`);
  }
  if (t === 'q') {
    return shadow + skates +
      `<path d="M27 91.5Q33 59 50 48Q67 59 73 91.5Z" fill="${T}" ${O}/>` +
      `<path d="M30 81Q50 89.5 70 81" fill="none" stroke="${D}" stroke-width="3.4" stroke-linecap="round"/>` +
      `<circle cx="50" cy="63" r="1.9" fill="${D}"/><circle cx="50" cy="71.5" r="1.9" fill="${D}"/>` +
      `<circle cx="50" cy="37" r="10.5" fill="${INK.skin}" ${O}/>` + eyes(40.4) +
      `<rect x="41" y="46.4" width="18" height="6.2" rx="3.1" fill="${D}" ${O}/>` +
      `<path d="M39.6 29.5L38 13.5L44.6 21L50 9.8L55.4 21L62 13.5L60.4 29.5Z" fill="${D}" ${O}/>` +
      [[38, 12.6], [50, 8.8], [62, 12.6]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="2.5" fill="${D}" ${O}/>`).join('');
  }
  return shadow + skates +
    `<path d="M26 91.5L31 54.5Q50 44.5 69 54.5L74 91.5Z" fill="${T}" ${O}/>` +
    `<rect x="47.4" y="52" width="5.2" height="38.5" fill="${D}"/>` +
    `<circle cx="50" cy="38" r="11" fill="${INK.skin}" ${O}/>` + eyes(37.2, 4.2) +
    `<path d="M40 40.5Q50 60 60 40.5Q50 46.5 40 40.5Z" fill="${D}" ${O}/>` +
    `<rect x="48.2" y="0.8" width="3.6" height="11" fill="${D}" ${O}/><rect x="44.4" y="3.5" width="11.2" height="3.6" fill="${D}" ${O}/>` +
    `<rect x="38" y="10.5" width="24" height="20" rx="6" fill="${T}" ${O}/>` +
    `<rect x="36.4" y="24.6" width="27.2" height="7" rx="3.5" fill="${D}" ${O}/>`;
}

/** A figure on its own, for the bank and the tables in the text. */
export function token(p, size) {
  return `<svg class="token" viewBox="8 -2 86 100" width="${size}" height="${Math.round(size * 1.16)}" aria-hidden="true">${figure(p, true)}</svg>`;
}

// ---- the pond itself -----------------------------------------------------------------------------------------

function pine(x, y, s) {
  const tier = (w, top, h) => `<path d="M${-w} ${top + h}L0 ${top}L${w} ${top + h}Z" fill="${INK.navy}" ${O}/><path d="M${-w * 0.42} ${top + h * 0.42}L0 ${top}L${w * 0.42} ${top + h * 0.42}Q0 ${top + h * 0.62} ${-w * 0.42} ${top + h * 0.42}Z" fill="${INK.paper}" ${O}/>`;
  return `<g transform="translate(${x} ${y}) scale(${s})"><ellipse cx="12" cy="1" rx="26" ry="5" fill="url(#dots)"/><rect x="-3.5" y="-14" width="7" height="15" fill="${INK.paper}" ${O}/>${tier(24, -40, 30)}${tier(19, -60, 27)}${tier(13.5, -78, 24)}</g>`;
}

function reeds(x, y, n, seed) {
  const r = seeded(seed);
  let s = '';
  for (let i = 0; i < n; i++) {
    const bx = x + i * 9 + r() * 4, lean = (r() - 0.5) * 16, h = 34 + r() * 26;
    s += `<path d="M${bx} ${y}Q${bx + lean * 0.3} ${y - h * 0.6} ${bx + lean} ${y - h}" fill="none" stroke="${INK.line}" stroke-width="2"/>` +
      `<ellipse cx="${bx + lean}" cy="${y - h - 5}" rx="3" ry="7.5" fill="${INK.navy}" ${O} transform="rotate(${lean} ${bx + lean} ${y - h - 5})"/>`;
  }
  return s;
}

export function pondBase(plain) {
  const blob = 'M160 42C320 26 520 52 700 36S930 30 972 120C1000 180 978 360 988 520S1000 830 962 912C930 985 800 990 640 982S300 996 150 980C50 970 28 880 34 760S44 420 32 280C24 150 60 52 160 42Z';
  let s = `<path d="${blob}" fill="${INK.ring}" stroke="${INK.line}" stroke-width="3.4" stroke-linejoin="round"/>`;
  s += `<path d="M178 60C330 46 520 70 700 55S905 52 950 128" fill="none" stroke="${INK.paper}" stroke-width="5" stroke-linecap="round" opacity=".85"/>`;
  for (let sq = 0; sq < 64; sq++) {
    const swept = ((sq & 7) + (sq >> 3)) % 2 === 0, x = PX(sq), y = PY(sq);
    s += `<rect x="${x}" y="${y}" width="${SQ}" height="${SQ}" fill="${swept ? INK.ice : INK.paper}"/>`;
    if (swept && !plain) s += `<path d="M${x + 16} ${y + 34}l16 -16M${x + 22} ${y + 44}l28 -28" stroke="${INK.paper}" stroke-width="2.6" stroke-linecap="round" opacity=".7"/>`;
  }
  s += `<rect x="${B0}" y="${B0}" width="800" height="800" fill="none" stroke="${INK.line}" stroke-width="3"/>`;
  if (plain) return s;
  for (let i = 0; i < 8; i++) {
    s += `<text x="${B0 + i * SQ + 50}" y="951" class="coord">${'abcdefgh'[i]}</text>`;
    s += `<text x="80" y="${B0 + (7 - i) * SQ + 59}" class="coord">${i + 1}</text>`;
  }
  s += pine(40, 96, 1.05) + pine(92, 62, 0.8) + pine(968, 74, 0.9) + pine(1000, 150, 1.1) + pine(22, 190, 0.7);
  s += reeds(940, 1010, 6, 11) + reeds(972, 560, 4, 3);
  s += `<g transform="rotate(-7 70 960)">` + [0, 1, 2, 3].map(i => `<rect x="${26 + i * 24}" y="946" width="21" height="44" rx="2" fill="${INK.paper}" ${O}/>`).join('') + `</g>`;
  return s;
}

// ---- trails --------------------------------------------------------------------------------------------------
// Every move scores the ice, in the mover's colour. A knight leaves the dots of a hop, a rook the two lines of its
// runners, a king the short steps of a shuffle, everyone else one clean line. A capture leaves a scuff.

export function trail(m, i, newest) {
  const white = m.piece <= 'Z', t = m.piece.toLowerCase(), col = white ? INK.red : INK.navy;
  const j = (((i * 37) % 13) - 6) * 1.3;
  const line = (from, to, kind) => {
    const x1 = PX(from) + 50, y1 = PY(from) + 54, x2 = PX(to) + 50, y2 = PY(to) + 54;
    const len = Math.hypot(x2 - x1, y2 - y1) || 1, nx = -(y2 - y1) / len, ny = (x2 - x1) / len;
    const a = [x1 + nx * j, y1 + ny * j], b = [x2 + nx * j, y2 + ny * j];
    const w = newest ? 1.5 : 1;
    if (kind === 'n') {
      const cx = (a[0] + b[0]) / 2 + nx * 34, cy = (a[1] + b[1]) / 2 + ny * 34;
      return `<path d="M${a[0]} ${a[1]}Q${cx} ${cy} ${b[0]} ${b[1]}" stroke-width="${3.4 * w}" stroke-dasharray="0.1 9"/>`;
    }
    if (kind === 'r') return [-4.5, 4.5].map(o => `<path d="M${a[0] + nx * o} ${a[1] + ny * o}L${b[0] + nx * o} ${b[1] + ny * o}" stroke-width="${1.7 * w}"/>`).join('');
    if (kind === 'k') return `<path d="M${a[0]} ${a[1]}L${b[0]} ${b[1]}" stroke-width="${3 * w}" stroke-dasharray="5 6"/>`;
    return `<path d="M${a[0]} ${a[1]}L${b[0]} ${b[1]}" stroke-width="${(kind === 'q' ? 3 : 2) * w}"/><circle cx="${b[0]}" cy="${b[1]}" r="${2.6 * w}" fill="${col}" stroke="none"/>`;
  };
  let s = line(m.from, m.to, t);
  if (m.flag === 'ck') s += line(m.to + 1, m.to - 1, 'r');
  if (m.flag === 'cq') s += line(m.to - 2, m.to + 1, 'r');
  if (m.cap) {
    const x = PX(m.to) + 50, y = PY(m.to) + 54;
    s += `<path d="M${x - 11} ${y - 8}l22 16M${x - 11} ${y + 8}l22 -16M${x} ${y - 13}v26" stroke-width="${2.2}"/>`;
  }
  return `<g fill="none" stroke="${col}" stroke-linecap="round" opacity="${newest ? 0.95 : 0.6}">${s}</g>`;
}

export const trails = moves => moves.map((m, i) => trail(m, i, i === moves.length - 1)).join('');

// ---- cracks --------------------------------------------------------------------------------------------------

export function cracks(sq, loss, faint) {
  const r = seeded(sq * 131 + 17), deep = loss >= 300;
  const cx = PX(sq) + 50 + (r() - 0.5) * 6, cy = PY(sq) + 80;
  const n = deep ? 9 : 7, pts = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + (r() - 0.5) * 0.5, rad = (deep ? 38 : 30) + r() * 12;
    pts.push([cx + Math.cos(a) * rad, cy + Math.sin(a) * rad * 0.6, a]);
  }
  const at = q => q[0].toFixed(1) + ' ' + q[1].toFixed(1);
  let lines = '', water = '';
  pts.forEach((q, i) => {
    lines += 'M' + cx.toFixed(1) + ' ' + cy.toFixed(1) + 'L' + at(q);
    let a = q[2] + (r() - 0.5) * 0.8, x = q[0], y = q[1];
    const len = (deep ? 24 : 14) + r() * (deep ? 30 : 18);
    for (let k = 0; k < 2; k++) {
      x += (Math.cos(a) * len) / 2;
      y += (Math.sin(a) * len * 0.6) / 2;
      lines += 'L' + x.toFixed(1) + ' ' + y.toFixed(1);
      a += (r() - 0.5) * 1.3;
    }
    if (deep && i % 3 === 0) water += '<path d="M' + cx.toFixed(1) + ' ' + cy.toFixed(1) + 'L' + at(q) + 'L' + at(pts[(i + 1) % n]) + 'Z" fill="' + INK.water + '"/>';
  });
  const plate = 'M' + pts.map(at).join('L') + 'Z';
  return '<g opacity="' + (faint ? 0.8 : 1) + '">' +
    '<path d="' + plate + '" fill="#7FB2C9" stroke="' + INK.paper + '" stroke-width="5" stroke-linejoin="round"/>' + water +
    '<path d="' + lines + '" fill="none" stroke="' + INK.paper + '" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/>' +
    '<path d="' + plate + lines + '" fill="none" stroke="' + INK.water + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>';
}

/** Open water where a checkmated king went through. */
export function hole(sq) {
  const r = seeded(sq + 5), cx = PX(sq) + 50, cy = PY(sq) + 62;
  let d = '';
  for (let i = 0; i < 14; i++) {
    const a = (i / 14) * Math.PI * 2, rad = 41 + r() * 9;
    d += `${i ? 'L' : 'M'}${(cx + Math.cos(a) * rad).toFixed(1)} ${(cy + Math.sin(a) * rad * 0.72).toFixed(1)}`;
  }
  return `<path d="${d}Z" fill="${INK.water}" stroke="${INK.paper}" stroke-width="5" stroke-linejoin="round"/>` +
    `<path d="M${cx - 24} ${cy + 6}q8 -6 16 0t16 0t16 0" fill="none" stroke="${INK.ice}" stroke-width="2.4" stroke-linecap="round"/>`;
}

// ---- the three across the pond -------------------------------------------------------------------------------

export function portrait(who) {
  const T = INK.navy, D = INK.paper, L = INK.line;
  const steam = (x, y) => `<path d="M${x} ${y}q-5 -6 0 -12t0 -12M${x + 9} ${y + 2}q-5 -6 0 -12t0 -11" fill="none" stroke="${L}" stroke-width="1.8" stroke-linecap="round"/>`;
  const eyes = (x, y, dx) => `<circle cx="${x - dx}" cy="${y}" r="1.7" fill="${L}"/><circle cx="${x + dx}" cy="${y}" r="1.7" fill="${L}"/>`;
  let s = '<ellipse cx="78" cy="131" rx="50" ry="8" fill="url(#dots)"/>';
  if (who === 'nils') {
    s += `<path d="M38 130Q36 88 64 82Q92 88 90 130Z" fill="${T}" ${O}/>` +
      `<circle cx="64" cy="62" r="19" fill="${INK.skin}" ${O}/>` + eyes(64, 68, 6.5) + `<path d="M59 76q5 4 10 0" fill="none" ${O}/>` +
      `<rect x="46" y="78" width="36" height="11" rx="5.5" fill="${D}" ${O}/><path d="M56 78v11M66 78v11M76 78v11" stroke="${INK.red}" stroke-width="4"/>` +
      `<rect x="46" y="78" width="36" height="11" rx="5.5" fill="none" ${O}/>` +
      `<path d="M44.5 60A19.6 21.5 0 0 1 83.5 60Z" fill="${T}" ${O}/><rect x="41" y="54.5" width="46" height="9.5" rx="4.7" fill="${D}" ${O}/><circle cx="64" cy="33.5" r="8.5" fill="${D}" ${O}/>` +
      `<rect x="92" y="98" width="19" height="20" rx="3" fill="${D}" ${O}/><path d="M111 103q8 0 8 6t-8 5" fill="none" ${O}/>` + steam(99, 92) +
      `<circle cx="90" cy="108" r="7.5" fill="${T}" ${O}/>`;
  } else if (who === 'greta') {
    s += `<path d="M22 130Q28 84 56 76Q84 84 90 130Z" fill="${T}" ${O}/>` +
      `<path d="M33 60Q33 30 56 30Q79 30 79 60L84 84Q56 70 28 84Z" fill="${D}" ${O}/>` +
      [[40, 48], [56, 38], [72, 48], [36, 70], [76, 70]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="2.2" fill="${INK.red}"/>`).join('') +
      `<circle cx="56" cy="60" r="15.5" fill="${INK.skin}" ${O}/>` + eyes(56, 61, 5.6) + `<path d="M51 68.5q5 3.5 10 0" fill="none" ${O}/>` +
      `<rect x="97" y="74" width="30" height="46" rx="6" fill="${D}" ${O}/><rect x="103" y="66" width="18" height="9" rx="3" fill="${T}" ${O}/>` +
      `<path d="M97 104h-9v8" fill="none" ${O}/><rect x="93" y="120" width="38" height="8" rx="2" fill="${T}" ${O}/>` + steam(108, 60) +
      `<path d="M103 90h18M103 98h18" stroke="${L}" stroke-width="1.6"/>`;
  } else {
    s += `<path d="M112 20L122 128" stroke="${L}" stroke-width="5" stroke-linecap="round"/><path d="M104 14Q112 -6 122 14L120 44Q112 50 106 44Z" fill="${D}" ${O}/>` +
      `<path d="M22 130L30 82Q58 68 86 82L94 130Z" fill="${T}" ${O}/><rect x="54.5" y="80" width="7" height="50" fill="${D}"/>` +
      `<circle cx="58" cy="58" r="16.5" fill="${INK.skin}" ${O}/>` + eyes(58, 56, 6) +
      `<path d="M43 61Q58 96 73 61Q58 70 43 61Z" fill="${D}" ${O}/>` +
      `<path d="M40 46Q42 26 60 27Q78 28 78 46Z" fill="${T}" ${O}/><path d="M38 46H80Q92 46 92 51H38Z" fill="${D}" ${O}/>` +
      `<circle cx="100" cy="92" r="8" fill="${T}" ${O}/>`;
  }
  return `<svg viewBox="0 0 140 140" width="132" height="132" aria-hidden="true">${s}</svg>`;
}
