// bake.mjs: draws every text texture the Blender build needs (slip, letter, card, reader screens, line sign, stamp and
// the four head tags of "the counter") on a browser canvas in the brand font, and writes them to ../blender/tex/*.png.
// Same drawings as cut 1 (src/tex.ts), so the words and the look stay; Blender never draws text itself (no PIL there).
//   node bake.mjs            (cloud: headless Chromium from Playwright)
import fs from 'node:fs'; import path from 'node:path';
import { createRequire } from 'node:module'; import { execSync } from 'node:child_process';
const { chromium } = createRequire(execSync('npm root -g').toString().trim() + '/')('playwright');
const out = path.resolve('../blender/tex'); fs.mkdirSync(out, { recursive: true });
const font = fs.readFileSync('public/fonts/archivo.woff2').toString('base64');
const html = `<!doctype html><html><head><style>@font-face{font-family:Archivo;src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900;font-stretch:62% 125%}</style></head><body></body></html>`;
const draw = async () => {
  for (const w of [600, 700, 800, 900]) await document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 500 kr. æøå');
  const F = 'Archivo';
  const C = { win: '#35c27a', lose: '#ea4b3c', ink: '#142030', paper: '#f4f0e6', signal: '#f6c419' };
  const res = {};
  const make = (name, w, h, fn, alpha = false) => {
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d');
    if (!alpha) { c.fillStyle = '#000'; c.fillRect(0, 0, w, h); }
    fn(c); res[name] = cv.toDataURL('image/png');
  };
  const text = (c, s, x, y, size, weight = 800, color = C.ink, align = 'left', spacing = 0) => {
    c.font = `${weight} ${size}px ${F}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic';
    c.letterSpacing = `${spacing}px`; c.fillText(s, x, y); c.letterSpacing = '0px';
  };
  const rr = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
  const dotted = (c, x0, x1, y, color = '#9aa3ad') => { c.strokeStyle = color; c.lineWidth = 3; c.setLineDash([4, 9]); c.beginPath(); c.moveTo(x0, y); c.lineTo(x1, y); c.stroke(); c.setLineDash([]); };
  const greek = (c, x, y, widths, h = 14, gap = 30, color = '#c9c4b8') => { c.fillStyle = color; widths.forEach((w, i) => { rr(c, x, y + i * gap, w, h, h / 2); c.fill(); }); };
  const paper = (c, w, h, tint = C.paper) => {
    c.fillStyle = tint; c.fillRect(0, 0, w, h);
    const g = c.createLinearGradient(0, 0, w, h); g.addColorStop(0, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(120,100,70,.10)');
    c.fillStyle = g; c.fillRect(0, 0, w, h);
  };
  // the fine slip (generic): company, rate and amount from 25-0152; the reason Movia gave ("ingen billet fremvist")
  make('slip', 600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 50, 900, C.ink, 'left', 1); c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d'); text(c, 'Ingen billet', 44, 252, 40, 800, C.lose); text(c, 'fremvist', 44, 300, 40, 800, C.lose);
    dotted(c, 44, 556, 340); text(c, 'Movia · bus · børnetakst', 44, 398, 34, 600, '#55606d'); dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4); text(c, '500 kr.', 40, 664, 150, 900, C.ink, 'left', -5);
    // real print instead of grey bars (Mads 21 Dec 2026); only facts read in decision 25-0152: the date, the line, the adult pays
    text(c, '11.03.2025 · bus linje 14', 44, 742, 30, 700, C.ink); text(c, 'Pålagt den voksne', 44, 784, 26, 600, '#55606d');
  });
  make('letter', 600, 840, (c) => {
    paper(c, 600, 840, '#f7f5ef'); text(c, 'Klage', 50, 120, 70, 900, C.ink); text(c, 'over kontrolafgift', 50, 176, 36, 700, '#55606d');
    // her complaint in her own points, as decision 25-0152 gives them (no name, no address): real lines, not grey bars (Mads 21 Dec 2026)
    const L = (lines, y0) => lines.forEach((s_, i) => text(c, s_, 50, y0 + i * 36, 24, 500, '#2a3140'));
    L(['Den 11. marts 2025 rejste jeg med bus 14', 'med min datter og to af hendes venner.', 'De er alle tre under 12 år. Jeg checkede', 'mig selv ind på mit kort.'], 262);
    L(['Jeg vidste ikke, at kun to børn må rejse', 'gratis med en voksen. Jeg havde gerne', 'checket et barn ekstra ind, hvis chauf-', 'føren eller kontrolløren havde sagt det.', 'Jeg beder jer annullere kontrolafgiften.'], 440);
    text(c, 'Med venlig hilsen', 50, 660, 24, 500, '#8a93a0');
  });
  make('card', 428, 270, (c) => {   // a plain travel card: no name, no system's design
    const g = c.createLinearGradient(0, 0, 428, 270); g.addColorStop(0, '#2c6fd6'); g.addColorStop(1, '#1b3f8f');
    c.fillStyle = g; rr(c, 0, 0, 428, 270, 26); c.fill();
    c.fillStyle = 'rgba(255,255,255,.16)'; c.beginPath(); c.arc(360, 40, 150, 0, 7); c.fill();
    c.fillStyle = '#e8c45a'; rr(c, 40, 92, 70, 54, 10); c.fill(); c.fillStyle = 'rgba(255,255,255,.6)'; rr(c, 40, 200, 180, 16, 8); c.fill();
  });
  // the reader's screen (generic): "1 voksen" is what her check-in shows; "+ 1 barn" after "check ind ekstra".
  // 4:3 (400 x 300) = the display of the shared bus reader (pipeline3d/props pole_reader, 86 x 64 mm); big type so it
  // reads on a phone when the camera pushes in
  const readerScr = (name, lines, ok) => make(name, 400, 300, (c) => {
    c.scale(2, 2);
    c.fillStyle = ok === null ? '#0d1a20' : '#0e2a1b'; c.fillRect(0, 0, 200, 150);
    if (ok === null) { text(c, 'Check', 100, 70, 38, 800, '#cfe6ea', 'center'); text(c, 'ind', 100, 112, 38, 800, '#cfe6ea', 'center'); return; }
    text(c, '✓', 100, lines.length === 1 ? 62 : 44, lines.length === 1 ? 50 : 38, 900, '#46d48a', 'center');
    lines.forEach(([a, col], i) => {
      let size = lines.length === 1 ? 40 : 34; c.font = `800 ${size}px ${F}`;
      while (c.measureText(a).width > 184 && size > 18) { size -= 2; c.font = `800 ${size}px ${F}`; }
      text(c, a, 100, lines.length === 1 ? 118 : 88 + i * 42, size, 800, col, 'center');
    });
  });
  // 17 Dec 2026 (Basiskort, Mads yes): you add an extra traveller yourself at the checkpoint by pressing its
  // two-person button BEFORE you check yourself in (rejsekort.dk "Rejser med Basiskort"). The idle screen shows that
  // button bottom right (where her finger presses: shots.py RD_BTN); reader.add is the screen after the press.
  const twoPeople = (c, x, y, s, col) => {      // a plain two-person pictogram, nobody's design
    c.fillStyle = col;
    for (const [dx, k] of [[-0.32, 0.8], [0.22, 1.0]]) {
      c.beginPath(); c.arc(x + dx * s, y - 0.28 * s * k, 0.17 * s * k, 0, 7); c.fill();
      c.beginPath(); c.ellipse(x + dx * s, y + 0.22 * s * k, 0.3 * s * k, 0.24 * s * k, 0, Math.PI, 0); c.fill();
    }
  };
  readerScr('reader.idle', [], null);
  make('reader.idle', 400, 300, (c) => {
    c.scale(2, 2); c.fillStyle = '#0d1a20'; c.fillRect(0, 0, 200, 150);
    text(c, 'Check', 78, 64, 34, 800, '#cfe6ea', 'center'); text(c, 'ind', 78, 102, 34, 800, '#cfe6ea', 'center');
    c.strokeStyle = '#cfe6ea'; c.lineWidth = 3; rr(c, 146, 92, 46, 46, 10); c.stroke();
    twoPeople(c, 169, 117, 30, '#cfe6ea');
  });
  readerScr('reader.one', [['1 voksen', '#ffffff']], true); readerScr('reader.plus', [['1 voksen', '#ffffff'], ['+ 1 barn', '#ffd15c']], true);
  make('reader.add', 400, 300, (c) => {
    c.scale(2, 2); c.fillStyle = '#0d1a20'; c.fillRect(0, 0, 200, 150);
    twoPeople(c, 100, 52, 50, '#ffd15c');
    text(c, '+ 1 barn', 100, 128, 34, 800, '#ffd15c', 'center');
  });
  // the bus line sign: amber LED, the line number only (no destination: that would be invented)
  make('sign14', 960, 128, (c) => {
    c.fillStyle = '#07090a'; c.fillRect(0, 0, 960, 128); text(c, '14', 480, 106, 116, 900, '#ffb52e', 'center', 8);
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.28)'; for (let y = 0; y < 128; y += 6) c.fillRect(0, y, 960, 1.5);
    c.globalCompositeOperation = 'source-over';
  });
  // the stamp (transparent): FASTHOLDT, worn ink
  make('stamp', 900, 250, (c) => {
    c.strokeStyle = C.lose; c.lineWidth = 18; rr(c, 14, 14, 872, 222, 30); c.stroke();
    let size = 132; c.letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText('FASTHOLDT').width <= 790) break; }
    c.letterSpacing = '0px'; text(c, 'FASTHOLDT', 450, 125 + size * 0.36, size, 900, C.lose, 'center', 6);
    c.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 900, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, true);
  // the counter: one tag over each head (the Reel's one picture). Pills with a tick or a cross drawn as lines.
  const tag = (name, label, bg, fg, mark) => make(name, 760, 168, (c) => {
    c.font = `800 92px ${F}`; const tw = c.measureText(label).width; const mw = mark ? 92 : 0;
    const w = Math.min(744, tw + mw + 96), x0 = (760 - w) / 2;
    c.fillStyle = bg; rr(c, x0, 12, w, 144, 72); c.fill();
    let x = x0 + 48;
    if (mark) {
      c.strokeStyle = fg; c.lineWidth = 15; c.lineCap = 'round'; c.lineJoin = 'round'; c.beginPath();
      if (mark === 'ok') { c.moveTo(x + 4, 86); c.lineTo(x + 28, 112); c.lineTo(x + 70, 56); }
      else { c.moveTo(x + 10, 58); c.lineTo(x + 62, 110); c.moveTo(x + 62, 58); c.lineTo(x + 10, 110); }
      c.stroke(); x += mw;
    }
    text(c, label, x, 116, 92, 800, fg, 'left');
  }, true);
  tag('tag_voksen', '1 voksen', C.signal, C.ink, 'ok');
  tag('tag_gratis', 'gratis', '#f4f6f8', C.ink, null);
  tag('tag_gratis_ok', 'gratis', C.win, '#ffffff', 'ok');
  tag('tag_nobillet', 'ingen billet', C.lose, '#ffffff', 'no');
  tag('tag_barn_ok', '1 barn', C.win, '#ffffff', 'ok');
  return res;
};
const browser = await chromium.launch(); const page = await browser.newPage();
await page.setContent(html); const res = await page.evaluate(draw);
for (const [k, v] of Object.entries(res)) fs.writeFileSync(path.join(out, k + '.png'), Buffer.from(v.split(',')[1], 'base64'));
console.log('baked', Object.keys(res).length, 'textures ->', out); await browser.close();
