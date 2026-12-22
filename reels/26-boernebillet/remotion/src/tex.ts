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
  /* the fine slip: generic. Company as plain text; the reason is the one the decision gives ("rejse på børnebillet efter at være fyldt 16 år") */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Børnebillet,', 44, 252, 40, 800, C.lose);
    text(c, 'fyldt 16 år', 44, 300, 40, 800, C.lose);
    dotted(c, 44, 556, 340);
    text(c, 'Movia · bus', 44, 398, 34, 600, '#55606d');
    dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
    text(c, '1.000 kr.', 40, 664, 132, 900, C.ink, 'left', -5);
    text(c, 'Udstedt 30.06.2025', 44, 736, 28, 600, '#55606d');
    text(c, 'Betales senest 14.07.2025', 44, 776, 28, 600, '#55606d');
  });
  /* the cash ticket from the driver: a small thermal-paper strip. Facts from the decision: "1 Barn" in large type at the
     top, child price 12 kr., bought 14:13, valid to 15:28. Everything else on it is generic (no zones: not in the decision). */
  const ticketTex = (kind: string, price: string, bought: string | null, until: string | null, kindColor = C.ink) => make(420, 760, (c) => {
    paper(c, 420, 760, '#f7f4ec');
    c.fillStyle = 'rgba(0,0,0,.05)'; for (let y = 0; y < 760; y += 5) c.fillRect(0, y, 420, 1);   // thermal paper
    text(c, 'KONTANTBILLET', 210, 66, 30, 700, '#5a636d', 'center', 4);
    c.fillStyle = C.ink; c.fillRect(34, 92, 352, 5);
    let size = 128; for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(kind).width <= 360) break; }
    text(c, kind, 210, 236, size, 900, kindColor, 'center', -2);
    c.fillStyle = C.ink; c.fillRect(34, 282, 352, 5);
    text(c, 'Pris', 40, 352, 30, 600, '#5a636d'); text(c, price, 380, 352, 40, 800, C.ink, 'right');
    dotted(c, 40, 380, 392);
    if (bought) { text(c, 'Købt', 40, 452, 30, 600, '#5a636d'); text(c, bought, 380, 452, 40, 800, C.ink, 'right'); }
    if (until) { text(c, 'Gyldig til', 40, 512, 30, 600, '#5a636d'); text(c, until, 380, 512, 40, 800, C.ink, 'right'); }
    dotted(c, 40, 380, 556);
    for (let i = 0; i < 38; i++) { const w = 3 + ((i * 7) % 5) * 2; c.fillStyle = C.ink; c.fillRect(48 + i * 8.6, 600, w * 0.6, 110); }   // a bar code, nobody's
  });
  const ticket = ticketTex('1 BARN', '12,00 kr.', '14:13', '15:28');
  const ticketRed = ticketTex('1 BARN', '12,00 kr.', '14:13', '15:28', C.lose);
  const ticketAdult = ticketTex('1 VOKSEN', '24,00 kr.', null, null, '#16804c');
  /* the bus's line sign: amber dots on black. No line number on purpose (left out of the Reel), only a small bus pictogram */
  const lineSign = () => make(960, 128, (c) => {
    c.fillStyle = '#07090a'; c.fillRect(0, 0, 960, 128);
    c.fillStyle = '#ffb52e';
    rr(c, 420, 24, 120, 64, 12); c.fill();
    c.fillStyle = '#07090a'; rr(c, 434, 34, 92, 26, 5); c.fill();
    c.fillStyle = '#ffb52e'; c.beginPath(); c.arc(446, 98, 11, 0, 7); c.arc(514, 98, 11, 0, 7); c.fill();
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.28)';
    for (let y = 0; y < 128; y += 6) c.fillRect(0, y, 960, 1.5);        // LED rows
    c.globalCompositeOperation = 'source-over';
  });
  const sign = lineSign();
  /* the stop sign: a plain bus pictogram, nobody's design */
  const stop = make(256, 256, (c) => {
    c.fillStyle = '#f2efe6'; c.fillRect(0, 0, 256, 256);
    c.fillStyle = '#17323a'; rr(c, 20, 20, 216, 216, 28); c.fill();
    c.fillStyle = '#f2efe6'; rr(c, 62, 62, 132, 112, 18); c.fill();
    c.fillStyle = '#17323a'; rr(c, 76, 78, 104, 44, 8); c.fill();
    c.fillStyle = '#f2efe6'; c.beginPath(); c.arc(90, 186, 15, 0, 7); c.arc(166, 186, 15, 0, 7); c.fill();
    c.fillStyle = '#17323a'; c.beginPath(); c.arc(90, 150, 8, 0, 7); c.arc(166, 150, 8, 0, 7); c.fill();
  });
  /* the small screen on the driver's ticket machine: generic */
  const till = (line1: string, line2: string) => make(300, 164, (c) => {
    c.fillStyle = '#0d2a22'; c.fillRect(0, 0, 300, 164);
    text(c, line1, 150, 66, 40, 800, '#bff5d8', 'center');
    text(c, line2, 150, 128, 46, 900, '#ffd15c', 'center');
  });
  const tillChild = till('1 BARN', '12,00 kr.'), tillAdult = till('1 VOKSEN', '24,00 kr.');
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
  const staar = stampTex('FASTHOLDT 3–2', C.lose);
  /* soft light glow, used as a cheap bloom */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* the sky: deep blue above, pale at the horizon (a summer afternoon: the case is 30 June, 14:13 to 14:42) */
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
  return { slip, ticket, ticketRed, ticketAdult, sign, stop, tillChild, tillAdult, staar, glow, sky, facades };
};
