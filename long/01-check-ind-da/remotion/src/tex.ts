/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: slips, tickets, screens and stamps are code, so a wording change is one line and a re-render.
   Nothing here imitates a company's real slip, app, bus, logo or colours (house rule). */
import * as THREE from 'three';
import { C } from './lib';

const F = 'Archivo';
type Ctx = CanvasRenderingContext2D;
const make = (w: number, h: number, draw: (c: Ctx) => void, opts: { alpha?: boolean } = {}) => {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c = cv.getContext('2d')!;
  if (!opts.alpha) { c.fillStyle = '#000'; c.fillRect(0, 0, w, h); }
  draw(c);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true;
  return t;
};
const text = (c: Ctx, s: string, x: number, y: number, size: number, weight = 800, color = C.ink, align: CanvasTextAlign = 'left', spacing = 0) => {
  c.font = `${weight} ${size}px ${F}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic';
  (c as any).letterSpacing = `${spacing}px`;
  c.fillText(s, x, y);
  (c as any).letterSpacing = '0px';
};
const rr = (c: Ctx, x: number, y: number, w: number, h: number, r: number) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
const dotted = (c: Ctx, x0: number, x1: number, y: number, color = '#9aa3ad') => { c.strokeStyle = color; c.lineWidth = 3; c.setLineDash([4, 9]); c.beginPath(); c.moveTo(x0, y); c.lineTo(x1, y); c.stroke(); c.setLineDash([]); };
const greek = (c: Ctx, x: number, y: number, widths: number[], h = 14, gap = 30, color = '#c9c4b8') => { c.fillStyle = color; widths.forEach((w, i) => { rr(c, x, y + i * gap, w, h, h / 2); c.fill(); }); };
const paper = (c: Ctx, w: number, h: number, tint = C.paper) => {
  c.fillStyle = tint; c.fillRect(0, 0, w, h);
  const g = c.createLinearGradient(0, 0, w, h); g.addColorStop(0, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(120,100,70,.10)');
  c.fillStyle = g; c.fillRect(0, 0, w, h);
};

export type Tex = ReturnType<typeof makeTextures>;
export const makeTextures = () => {
  /* the fine slip: generic. Company as plain text; the reason is the one the decisions give ("manglende check ind inden påstigning") */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Ikke checket ind', 44, 252, 40, 800, C.lose);
    text(c, 'før påstigning', 44, 300, 40, 800, C.lose);
    dotted(c, 44, 556, 340);
    text(c, 'Movia · bus', 44, 398, 34, 600, '#55606d');
    dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
    text(c, '1.000 kr.', 40, 664, 132, 900, C.ink, 'left', -5);
    greek(c, 44, 730, [420, 300], 14, 34);
  });
  /* the bus's line sign: amber dots on black, the line number only (no destination: that would be invented) */
  const lineSign = (n: string) => make(960, 128, (c) => {            // the shape of the sign panels on the kit bus
    c.fillStyle = '#07090a'; c.fillRect(0, 0, 960, 128);
    text(c, n, 480, 106, 116, 900, '#ffb52e', 'center', 8);
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.28)';
    for (let y = 0; y < 128; y += 6) c.fillRect(0, y, 960, 1.5);        // LED rows
    c.globalCompositeOperation = 'source-over';
  });
  const signs = Object.fromEntries(['Centrum', '12', '7A', '600S', '2A'].map((n) => [n, lineSign(n)])) as Record<string, THREE.CanvasTexture>;
  /* the stop sign: a plain bus pictogram, nobody's design */
  const stop = make(256, 256, (c) => {
    c.fillStyle = '#f2efe6'; c.fillRect(0, 0, 256, 256);
    c.fillStyle = '#17323a'; rr(c, 20, 20, 216, 216, 28); c.fill();
    c.fillStyle = '#f2efe6'; rr(c, 62, 62, 132, 112, 18); c.fill();
    c.fillStyle = '#17323a'; rr(c, 76, 78, 104, 44, 8); c.fill();
    c.fillStyle = '#f2efe6'; c.beginPath(); c.arc(90, 186, 15, 0, 7); c.arc(166, 186, 15, 0, 7); c.fill();
    c.fillStyle = '#17323a'; c.beginPath(); c.arc(90, 150, 8, 0, 7); c.arc(166, 150, 8, 0, 7); c.fill();
  });
  /* phone screens: a generic check-in app. Only the clock times are facts (from the decisions). */
  const scr = (draw: (c: Ctx) => void, bg = '#12313b') => make(460, 1000, (c) => { c.fillStyle = bg; c.fillRect(0, 0, 460, 1000); draw(c); });
  /* the hand holds the phone by its edges (fingers left, thumb right), so every word on a screen stays inside a safe
     column 300 px wide in the middle (Mads 10 Dec: screen text sharp and readable, nothing covered) */
  const SAFE = 300;
  const fit = (c: Ctx, s: string, size: number, weight: number) => { c.font = `${weight} ${size}px ${F}`; while (c.measureText(s).width > SAFE && size > 28) { size -= 2; c.font = `${weight} ${size}px ${F}`; } return size; };
  const ctext = (c: Ctx, s: string, y: number, size: number, weight: number, color: string) => text(c, s, 230, y, fit(c, s, size, weight), weight, color, 'center');
  const status = (c: Ctx, clock: string) => { text(c, clock, 36, 62, 34, 700, '#dff3f6'); c.fillStyle = '#dff3f6'; rr(c, 372, 36, 52, 26, 7); c.fill(); };
  const appIdle = (clock: string, mode = 'Bus') => scr((c) => {
    status(c, clock);
    ctext(c, 'Check ind', 250, 76, 900, '#ffffff');
    ctext(c, mode, 330, 44, 600, '#8fb4bb');
    c.fillStyle = '#0a1f27'; rr(c, 40, 640, 380, 124, 62); c.fill();
    c.fillStyle = '#ffffff'; c.beginPath(); c.arc(102, 702, 46, 0, 7); c.fill();
    text(c, 'Swipe', 280, 720, 46, 700, '#6f979f', 'center');
    c.strokeStyle = '#6f979f'; c.lineWidth = 7; c.lineCap = 'round'; c.lineJoin = 'round';
    for (const x of [356, 380]) { c.beginPath(); c.moveTo(x, 684); c.lineTo(x + 18, 702); c.lineTo(x, 720); c.stroke(); }
  });
  const tick = (c: Ctx, y = 330, col = '#1f9a5c') => {
    c.fillStyle = col; c.beginPath(); c.arc(230, y, 118, 0, 7); c.fill();
    c.strokeStyle = '#fff'; c.lineWidth = 26; c.lineCap = 'round'; c.lineJoin = 'round';
    c.beginPath(); c.moveTo(176, y + 4); c.lineTo(214, y + 44); c.lineTo(288, y - 42); c.stroke();
  };
  const appDone = (clock: string, when = '') => scr((c) => {
    status(c, clock); tick(c);
    ctext(c, 'Checket ind', 560, 68, 900, '#ffffff');
    if (when) ctext(c, 'kl. ' + when, 660, 64, 800, '#ffd15c');
  }, '#0c2219');
  /* a message screen: an icon and up to three lines. Generic, no real app. */
  const msg = (clock: string, icon: 'tick' | 'dots' | 'none', lines: string[], bg = '#12313b', col = '#ffffff', y0 = 560) => scr((c) => {
    status(c, clock);
    if (icon === 'tick') tick(c);
    if (icon === 'dots') { for (let i = 0; i < 3; i++) { c.fillStyle = i === 1 ? '#ffffff' : '#5f8a93'; c.beginPath(); c.arc(150 + i * 80, 330, 26, 0, 7); c.fill(); } }
    lines.forEach((l, i) => ctext(c, l, y0 + i * 84, 66, i ? 700 : 900, i ? '#bfd6da' : col));
  }, bg);
  const lock = (clock: string) => scr((c) => { ctext(c, clock, 330, 130, 800, '#dfe7ea'); }, '#05090c');
  const dead = scr((c) => {                                   // flat battery: an empty outline with one red sliver
    c.strokeStyle = '#59636b'; c.lineWidth = 12; rr(c, 120, 420, 200, 104, 18); c.stroke();
    c.fillStyle = '#59636b'; rr(c, 326, 452, 18, 40, 6); c.fill();
    c.fillStyle = '#ea4b3c'; rr(c, 136, 436, 22, 72, 6); c.fill();
  }, '#020304');
  const phone = {
    idleBus: appIdle('08:14', 'Bus'), idleTog: appIdle('08:14', 'Tog'), idleMetro: appIdle('08:14', 'Metro'), done: appDone('08:14'),
    idle41: appIdle('09:06'), done41: appDone('09:06', '09:06:56'), idle8: appIdle('13:38'), done8: appDone('13:38', '13:38:31'),
    idle4: appIdle('13:38'), done4: appDone('13:38', '13:38:29'), idleD: appIdle('15:25'), doneD: appDone('15:25', '15:25:55'),
    idleFix: appIdle('08:14'), doneFix: appDone('08:14'), lock: lock('08:14'), dead,
    buying: msg('08:14', 'dots', ['Køber billet', 'vent ...'], '#12313b', '#ffffff', 520), ticket: msg('08:14', 'tick', ['Billet modtaget'], '#0c2219'),
    slow: msg('11:28', 'dots', ['Checker ind', 'vent ...'], '#12313b', '#ffffff', 520), zones: msg('08:14', 'tick', ['Alle zoner', 'på turen'], '#0c2219', '#ffffff', 525),
    pendler: msg('08:14', 'tick', ['Pendlerkort', 'gyldigt'], '#0c2219'), klage: msg('08:14', 'none', ['Klag til', 'selskabet først'], '#12313b'),
    paid: msg('10:57', 'tick', ['Rejsen er betalt'], '#0c2219'),                       // fyn6, 25-0405: checked out 10:57
    doneFyn: appDone('10:06', '09:53'),                                                // fyn6: checked in 09:53 in Tarup; the app's last sign of life was 10:06 at Odense Banegård, then the battery was flat
    idleNo: appIdle(''), doneNo: appDone(''),                                          // won4, 26-0012: no clock (his check-in was at 22:12, the scene is in daylight)
    zones3: msg('08:14', 'tick', ['Billet: 3 zoner'], '#0c2219'),                      // add7: the map has four zones, the ticket three
    note: msg('08:14', 'none', ['Kl. 08:14', 'Linje 12'], '#12313b', '#ffffff', 380),   // high up: her thumb covered the line number (tips4)
    note2: msg('13:58', 'none', ['Kl. 13:42', 'Linje 2A'], '#12313b', '#ffffff', 380),   // on the desk beside the slip (chapter 10): the same time and line as the slip
  };
  /* the card reader's small screen */
  const rscr = (label: string, bg: string, col = '#ffffff') => make(256, 160, (c) => { c.fillStyle = bg; c.fillRect(0, 0, 256, 160); let size = 60; c.font = `900 ${size}px ${F}`; while (c.measureText(label).width > 226 && size > 20) { size -= 2; c.font = `900 ${size}px ${F}`; } text(c, label, 128, 80 + size * 0.36, size, 900, col, 'center'); });
  const reader = { idle: rscr('Check ind', '#0f3a44'), ok: rscr('OK', '#14693f'), fejl: rscr('Fejl', '#7c1d14'), starter: rscr('Starter', '#2a3138', '#d6dde2'),
    vent: make(256, 160, (c) => { c.fillStyle = '#7c1d14'; c.fillRect(0, 0, 256, 160); c.fillStyle = '#ffffff'; text(c, 'Starter,', 128, 70, 46, 900, '#ffffff', 'center'); text(c, 'vent et øjeblik', 128, 116, 30, 800, '#ffffff', 'center'); }) };   // won4, 26-0012: the words on his photo of the display; red like "Fejl", so the wide at the end of the shot keeps its colour
  /* the travel card: plain, nobody's design */
  const kort = (title: string, sub: string, tintc = '#1d4f5c') => make(640, 400, (c) => {
    const g = c.createLinearGradient(0, 0, 640, 400); g.addColorStop(0, tintc); g.addColorStop(1, '#0f2a33'); c.fillStyle = g; c.fillRect(0, 0, 640, 400);
    c.fillStyle = 'rgba(255,255,255,.12)'; c.beginPath(); c.arc(560, 60, 190, 0, 7); c.fill();
    text(c, title, 44, 110, 62, 900, '#ffffff'); text(c, sub, 44, 170, 34, 600, '#bcd6dc');
    c.fillStyle = '#e9d9a6'; rr(c, 44, 236, 92, 68, 12); c.fill(); greek(c, 170, 250, [300, 220], 14, 34, 'rgba(255,255,255,.4)');
  });
  const cards = { basis: kort('Basiskort', 'det fysiske kort'), pendler: kort('Pendlerkort', 'personligt · periode', '#3d3a78') };
  const stampTex = (label: string, col: string) => make(900, 250, (c) => {
    c.clearRect(0, 0, 900, 250);
    c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 872, 222, 30); c.stroke();
    let size = 132; (c as any).letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 790) break; }   // the word must fit its frame
    (c as any).letterSpacing = '0px';
    text(c, label, 450, 125 + size * 0.36, size, 900, col, 'center', 6);
    c.globalCompositeOperation = 'destination-out';   // worn ink: a few scratches
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 900, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, { alpha: true });
  const staar = stampTex('FASTHOLDT', C.lose);
  const annul = stampTex('ANNULLERET', C.win);
  const slipTex = slip;
  /* soft light glow, used as a cheap bloom */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* the sky: deep blue above, pale at the horizon, a few soft clouds */
  const sky = make(64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, '#2f6fc4'); g.addColorStop(0.3, '#5c9ade'); g.addColorStop(0.46, '#a9d0ec'); g.addColorStop(0.52, '#e3eff3'); g.addColorStop(0.56, '#9aa1a6'); g.addColorStop(1, '#6a7178');
    c.fillStyle = g; c.fillRect(0, 0, 64, 512);
  });
  /* house fronts: rows of windows. Three variants, tinted per house. */
  const facade = (cols: number, rows: number, seed: number) => make(512, 1024, (c) => {
    c.fillStyle = '#e8e2d6'; c.fillRect(0, 0, 512, 1024);
    const w = 512 / cols, h = 900 / rows;
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      const lit = Math.sin((x + 1) * 12.9 + (y + 1) * 78.2 + seed) * 43758.5; const v = lit - Math.floor(lit);
      c.fillStyle = v > 0.82 ? '#9db8c6' : v > 0.4 ? '#3d5464' : '#2b3e4b';
      c.fillRect(x * w + w * 0.2, 40 + y * h + h * 0.16, w * 0.6, h * 0.62);
      c.fillStyle = 'rgba(255,255,255,.5)'; c.fillRect(x * w + w * 0.2, 40 + y * h + h * 0.78, w * 0.6, h * 0.05);
    }
    c.fillStyle = '#3a3f44'; c.fillRect(0, 940, 512, 84);              // ground floor: a dark band of shop fronts
    for (let x = 0; x < 3; x++) { c.fillStyle = '#7f9aa8'; c.fillRect(x * 171 + 22, 954, 126, 60); }
  });
  const facades = [facade(4, 5, 1), facade(5, 6, 2), facade(3, 4, 3)];
  return { slip, slipTex, signs, stop, phone, staar, annul, glow, sky, facades, reader, cards };
};
