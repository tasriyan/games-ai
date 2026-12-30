// Draws the sheet of lettering the scenes read from: clock face, almanac, rules plate, calling cards, tide board, labels.
// Everything is ink on white: the scene multiplies it by the colour of the thing it is printed on.
export const FONTS = ['400 40px "Marcellus"', '400 40px "Old Standard TT"', '700 40px "Old Standard TT"', 'italic 400 40px "Old Standard TT"', '400 40px "Pinyon Script"'];

// The page of the almanac for each night. The sand is only dry for a while, and that says when a guest can have come.
export const PAGES = {
  1: { day: 'Sunday', date: '18', lines: [['Low water', '4.20'], ['Sand dry from', '3.20'], ['until', '5.20'], ['Sun sets', '5.58'], ['New moon on', ''], ['', 'Tuesday']] },
  2: { day: 'Wednesday', date: '13', lines: [['Low water', '6.15'], ['Sand dry from', '5.20'], ['until', '7.10'], ['Sun sets', '4.15'], ['Full moon,', ''], ['rises', '3.58']] },
  3: { day: 'Friday', date: '28', lines: [['Low water', '4.45'], ['Sand dry from', '3.40'], ['until', '5.50'], ['Sun rises', '4.51'], ['New moon,', ''], ['', 'not seen']] },
};

export async function lettering(night = 1) {
  await Promise.all(FONTS.map(f => document.fonts.load(f, 'Aa19')));
  const missing = FONTS.filter(f => !document.fonts.check(f)); if (missing.length) throw Error('fonts did not load: ' + missing.join(', '));
  const c = document.createElement('canvas'); c.width = c.height = 2048; const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, 2048, 2048); g.textAlign = 'center'; g.textBaseline = 'middle';
  const INK = '#1b1a1e', RED = '#a81f1b';
  const at = (x, y, w, h, draw) => { g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); draw(w, h); g.restore(); };
  const say = (s, x, y, font, fill = INK, align = 'center') => { g.font = font; g.fillStyle = fill; g.textAlign = align; g.fillText(s, x, y); };

  at(0, 0, 512, 512, () => {                                           // the clock
    g.translate(256, 256); g.strokeStyle = INK;
    for (let i = 0; i < 60; i++) { g.save(); g.rotate(i * Math.PI / 30); g.lineWidth = i % 5 ? 3 : 8; g.beginPath(); g.moveTo(0, -222); g.lineTo(0, i % 5 ? -208 : -196); g.stroke(); g.restore(); }
    for (let i = 1; i <= 12; i++) { const a = i * Math.PI / 6; say(String(i), 158 * Math.sin(a), -158 * Math.cos(a) + 3, '700 62px "Old Standard TT"'); }
    g.lineWidth = 3; g.beginPath(); g.arc(0, 0, 232, 0, 7); g.stroke();
  });

  at(512, 0, 512, 666, w => {                                          // today's page of the almanac
    const page = PAGES[night]; say(page.day, w / 2, 74, 'italic 400 58px "Old Standard TT"'); say(page.date, w / 2, 190, '700 196px "Old Standard TT"', RED);
    g.strokeStyle = INK; g.lineWidth = 3; for (const y of [292, 300]) { g.beginPath(); g.moveTo(40, y); g.lineTo(w - 40, y); g.stroke(); }
    page.lines.forEach(([a, b], i) => { const y = 340 + i * 53, in_ = i === 2 || i === 5; say(a, in_ ? 262 : 42, y, '400 41px "Old Standard TT"', INK, in_ ? 'right' : 'left'); say(b, w - 42, y, '700 43px "Old Standard TT"', INK, 'right'); });
  });

  at(1040, 0, 816, 576, (w, h) => {                                    // the plate by the voice pipe
    g.strokeStyle = INK; g.lineWidth = 5; g.strokeRect(20, 20, w - 40, h - 40);
    say('House rules', w / 2, 84, '400 62px "Marcellus"');
    [['Ask me anything but the name.', 158], ['Three of my answers will be lies.', 222], ['Show me the thing that proves it,', 286], ['and you shall have the truth.', 338], ['A question costs a step of tide,', 402], ['a wrong proof costs two.', 454], ['My door takes one card a night.', 518]].forEach(([s, y]) => say(s, w / 2, y, '400 40px "Marcellus"'));
  });

  const NAMES = ['Mona', 'Vesper', 'Elmo', 'Dawn', 'Halley', 'Will', 'Iris', 'Bolt', 'Aurora'];
  NAMES.map((_, i) => NAMES[(i + 4) % 9]).forEach((s, i) => at(i % 3 * 352, 672 + 220 * Math.floor(i / 3), 352, 220, (w, h) => {
    g.strokeStyle = '#8d8577'; g.lineWidth = 2; g.strokeRect(12, 12, w - 24, h - 24); say(s, w / 2, h / 2 + 4, '400 104px "Pinyon Script"'); }));

  at(1936, 0, 112, 1764, (w, h) => {                                   // the tide board: eight steps from the sand to the floor
    g.fillStyle = '#f4efe2'; g.fillRect(0, 0, w, h); const s = h * 1.44 / 1.474, y0 = (h - s) / 2, b = s / 8;
    for (let i = 0; i < 8; i++) { const y = y0 + i * b, red = i % 2 === 0; g.fillStyle = red ? '#b3231d' : '#f4efe2'; g.fillRect(0, y, w, b); say(String(8 - i), w / 2, y + b / 2 + 4, '700 84px "Old Standard TT"', red ? '#f4efe2' : '#b3231d'); }
  });

  at(1040, 1000, 300, 66, (w, h) => say('GUESTS', w / 2, h / 2 + 3, '400 60px "Marcellus"'));
  at(1040, 1070, 300, 66, (w, h) => say('KEEPER', w / 2, h / 2 + 3, '400 60px "Marcellus"'));
  at(1344, 1000, 256, 136, (w, h) => { g.strokeStyle = '#a81f1b'; g.lineWidth = 6; g.strokeRect(9, 9, w - 18, h - 18); say('Honey', w / 2, h / 2 + 6, 'italic 400 80px "Old Standard TT"'); });
  return c;
}
