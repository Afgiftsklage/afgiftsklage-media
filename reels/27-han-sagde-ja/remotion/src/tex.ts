/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: the slip, the ticket, the departure board, the letter and the stamp are code, so a wording change
   is one line and a re-render. Nothing here imitates a company's real slip, app, board, logo or colours (house rule).
   Every word on a prop is a claim: each one is checked against decision 25-0497/25-0500 (see README). */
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
/* text that measures itself and shrinks to fit maxW (a lesson from Reel 16's clipped stamp) */
const text = (c: Ctx, s: string, x: number, y: number, size: number, weight = 800, color = C.ink, align: CanvasTextAlign = 'left', spacing = 0, maxW = 9999) => {
  (c as any).letterSpacing = `${spacing}px`;
  for (; size > 10; size -= 1) { c.font = `${weight} ${size}px ${F}`; if (c.measureText(s).width <= maxW) break; }
  c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic';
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
  /* the fine slip. Company as plain text. The reason paraphrases the decision's own heading:
     "Kontrolafgift ... grundet rejse på DSB Orangebillet i Metroen". */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5, 512);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'DSB Orange-billet', 44, 252, 40, 800, C.lose, 'left', 0, 512);
    text(c, 'i Metroen', 44, 300, 40, 800, C.lose, 'left', 0, 512);
    dotted(c, 44, 556, 340);
    text(c, 'Metro', 44, 398, 34, 600, '#55606d');
    dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
    text(c, '750 kr.', 40, 664, 150, 900, C.ink, 'left', -5, 520);
    greek(c, 44, 730, [420, 300], 14, 34);
  });
  /* the ticket on the phone: a generic ticket screen, NOT DSB's app design. Facts from the decision: a group
     ticket for 4, DSB Orange, Københavns Lufthavn to Odense, the train at 15:27 on 8 Nov 2025. The bottom line
     paraphrases the board: an Orange ticket can only be used with DSB (the ticket itself says so, per Metro). */
  const ticket = (hot: boolean) => make(408, 876, (c) => {
    c.fillStyle = '#f3f1ec'; c.fillRect(0, 0, 408, 876);
    c.fillStyle = '#1c2530'; c.fillRect(0, 0, 408, 74);
    text(c, '15:10', 28, 50, 28, 700, '#e8edf2');
    c.fillStyle = '#e8edf2'; rr(c, 336, 30, 46, 22, 6); c.fill();
    text(c, 'Billet', 204, 136, 34, 700, '#6a7480', 'center');
    c.fillStyle = C.orange; rr(c, 44, 166, 320, 98, 20); c.fill();
    text(c, 'DSB Orange', 204, 232, 52, 900, '#fff', 'center', 0, 290);
    text(c, '4 personer', 204, 330, 48, 800, C.ink, 'center');
    text(c, 'Københavns Lufthavn', 204, 398, 34, 700, C.ink, 'center', 0, 360);
    text(c, '→ Odense', 204, 444, 34, 700, C.ink, 'center');
    text(c, 'Lør. 8. nov. · kl. 15:27', 204, 498, 30, 600, '#55606d', 'center', 0, 360);
    /* a code block made of plain squares: no real ticket code */
    const x0 = 124, y0 = 532, n = 9, s = 160 / n;
    c.fillStyle = '#1c2530';
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const v = Math.sin(i * 12.9 + j * 78.2) * 43758.5; if (v - Math.floor(v) > 0.45 || (i < 3 && j < 3) || (i > 5 && j < 3) || (i < 3 && j > 5)) c.fillRect(x0 + i * s, y0 + j * s, s - 1, s - 1); }
    c.fillStyle = hot ? '#fde3df' : '#e6e2d8'; rr(c, 30, 734, 348, 110, 18); c.fill();
    if (hot) { c.strokeStyle = C.lose; c.lineWidth = 6; rr(c, 30, 734, 348, 110, 18); c.stroke(); }
    text(c, 'Gælder kun i tog', 204, 802, 38, 800, hot ? C.lose : '#55606d', 'center', 0, 320);
  });
  /* the departure board in the arrival hall. Facts: the 15:27 train to Odense, no DSB trains to or from the airport
     that afternoon, rail-replacement buses to København H. Before "aflyst" the status is blank. */
  const board = (cancelled: boolean) => make(1024, 560, (c) => {
    c.fillStyle = '#0a1016'; c.fillRect(0, 0, 1024, 560);
    text(c, 'AFGANGE · TOG', 48, 76, 40, 800, '#8fa3b3', 'left', 6);
    c.fillStyle = '#26323c'; c.fillRect(48, 100, 928, 3);
    text(c, '15:27', 48, 196, 76, 800, '#f2d36b', 'left', 2);
    text(c, 'Odense', 290, 196, 76, 800, '#f2efe6', 'left', 0, 380);
    if (cancelled) { c.fillStyle = C.lose; rr(c, 690, 132, 286, 84, 12); c.fill(); text(c, 'AFLYST', 833, 196, 60, 900, '#fff', 'center', 4, 260); }
    else { text(c, '—', 833, 196, 70, 800, '#56626c', 'center'); }
    c.fillStyle = '#26323c'; c.fillRect(48, 250, 928, 3);
    text(c, cancelled ? 'Togbusser til København H' : ' ', 48, 330, 50, 700, '#f2d36b', 'left', 0, 928);
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.22)';
    for (let y = 0; y < 560; y += 5) c.fillRect(0, y, 1024, 1.2);       // LED rows
    c.globalCompositeOperation = 'source-over';
  });
  /* the complaint letter: no quote from the real letter, only its subject */
  const letter = make(600, 820, (c) => {
    paper(c, 600, 820, '#f7f4ec');
    text(c, 'Klage', 50, 110, 64, 900, C.ink);
    text(c, '2 kontrolafgifter · 750 kr. hver', 50, 166, 32, 700, '#55606d', 'left', 0, 500);
    c.fillStyle = C.ink; c.fillRect(50, 192, 500, 5);
    greek(c, 50, 240, [480, 450, 500, 300], 14, 34);
    greek(c, 50, 400, [470, 490, 420, 480, 250], 14, 34);
    greek(c, 50, 600, [440, 380], 14, 34);
    text(c, 'Bilag: billet', 50, 770, 28, 700, '#55606d');
  });
  const stampTex = (label: string, col: string) => make(900, 250, (c) => {
    c.clearRect(0, 0, 900, 250);
    c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 872, 222, 30); c.stroke();
    let size = 132; (c as any).letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 790) break; }
    (c as any).letterSpacing = '0px';
    text(c, label, 450, 125 + size * 0.36, size, 900, col, 'center', 6);
    c.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 900, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, { alpha: true });
  const staar = stampTex('FASTHOLDT', C.lose);
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* a grey November sky over the track */
  const sky = make(64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, '#7f93a6'); g.addColorStop(0.4, '#b4c3cf'); g.addColorStop(0.52, '#dfe5e8'); g.addColorStop(0.56, '#8d9499'); g.addColorStop(1, '#5d646a');
    c.fillStyle = g; c.fillRect(0, 0, 64, 512);
  });
  /* the scanner's little screen */
  const scan = (s: 'idle' | 'bad') => make(300, 164, (c) => {
    c.fillStyle = s === 'bad' ? '#3a0b07' : '#0b1d24'; c.fillRect(0, 0, 300, 164);
    text(c, s === 'bad' ? 'UGYLDIG' : 'SCAN', 150, 104, 60, 900, s === 'bad' ? '#ff6f5e' : '#7fd3e0', 'center', 4, 270);
  });
  return { slip, ticket: ticket(false), ticketHot: ticket(true), boardA: board(false), boardB: board(true), letter, staar, glow, sky, scanIdle: scan('idle'), scanBad: scan('bad') };
};
