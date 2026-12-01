/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: slips, tickets, screens and stamps are code, so a wording change is one line and a re-render.
   Nothing here imitates a company's real slip, ticket, logo or colours (house rule). */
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
  /* the fine slip: generic, says Metro in plain text only */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Ingen gyldig billet', 44, 252, 40, 800, C.lose);
    dotted(c, 44, 556, 302);
    text(c, 'Metro · 25. okt. 2025', 44, 362, 32, 600, '#55606d');
    dotted(c, 44, 556, 402);
    text(c, 'BELØB', 44, 478, 34, 700, '#55606d', 'left', 4);
    text(c, '750 kr.', 40, 640, 168, 900, C.ink, 'left', -6);
    greek(c, 44, 716, [420, 300], 14, 34);
  });
  /* the machine ticket: one adult, 24 kr. (both from the decision) */
  const ticket = make(720, 400, (c) => {
    paper(c, 720, 400, '#fbf8f0');
    c.fillStyle = '#17323a'; c.fillRect(0, 0, 720, 70);
    text(c, 'ENKELTBILLET', 36, 50, 34, 800, '#eaf6f8', 'left', 5);
    text(c, '25.10.2025  18:22', 684, 50, 28, 600, '#9fc3ca', 'right');
    text(c, '1 VOKSEN', 34, 232, 138, 900, C.ink, 'left', -4);
    dotted(c, 36, 684, 280);
    text(c, '24,00 kr.', 36, 352, 56, 800, C.ink);
    text(c, 'Gælder for 1 person', 684, 350, 30, 600, '#55606d', 'right');
  });
  /* machine screens */
  const scr = (draw: (c: Ctx) => void) => make(640, 480, (c) => { c.fillStyle = '#081a20'; c.fillRect(0, 0, 640, 480); draw(c); });
  const screenBuy = scr((c) => {
    text(c, 'Enkeltbillet', 40, 80, 46, 800, '#dff3f6');
    c.fillStyle = '#12303a'; rr(c, 40, 118, 560, 130, 18); c.fill();
    text(c, 'Voksen', 68, 200, 50, 700, '#dff3f6');
    c.fillStyle = C.amber; rr(c, 396, 140, 180, 86, 14); c.fill();
    text(c, '5', 486, 207, 72, 900, '#1a1206', 'center');
    text(c, 'I alt', 40, 330, 40, 600, '#8fb4bb');
    text(c, '120,00 kr.', 600, 336, 76, 900, '#ffffff', 'right', -2);
    c.fillStyle = C.amber; rr(c, 40, 372, 560, 84, 16); c.fill();
    text(c, 'BETAL', 320, 432, 50, 900, '#1a1206', 'center', 6);
  });
  const screenPaid = scr((c) => {
    c.strokeStyle = C.win; c.lineWidth = 22; c.lineCap = 'round'; c.lineJoin = 'round';
    c.beginPath(); c.moveTo(232, 170); c.lineTo(296, 236); c.lineTo(416, 104); c.stroke();
    text(c, 'Betalt', 320, 338, 84, 900, '#ffffff', 'center');
    text(c, '5 billetter · 120,00 kr.', 320, 410, 40, 700, '#8fe0b4', 'center');
  });
  const screenPrint = (on: boolean) => scr((c) => {
    const col = on ? '#ff4a3a' : '#5a211c';
    /* only the words the decision quotes ("billet printes"); no invented instruction on the screen */
    text(c, 'BILLET', 320, 226, 118, 900, col, 'center', 4);
    text(c, 'PRINTES', 320, 344, 118, 900, col, 'center', 4);
  });
  const screenIdle = scr((c) => {
    text(c, 'Køb billet', 320, 220, 84, 900, '#dff3f6', 'center');
    text(c, 'Tryk for at starte', 320, 300, 40, 600, '#8fb4bb', 'center');
  });
  const sign = make(512, 128, (c) => { c.fillStyle = '#0d1a1f'; c.fillRect(0, 0, 512, 128); text(c, 'BILLETTER', 256, 90, 76, 900, '#fff7e6', 'center', 8); });
  /* the complaint: only the one line that is in the decision is readable, the rest is placeholder bars */
  const letter = make(700, 900, (c) => {
    paper(c, 700, 900, '#f7f4ec');
    text(c, 'Klage over', 56, 120, 60, 900);
    text(c, '4 kontrolafgifter', 56, 190, 60, 900);
    greek(c, 56, 250, [560, 588, 540, 572, 380], 16, 40, '#cfcabd');
    greek(c, 56, 480, [588, 520, 566, 300], 16, 40, '#cfcabd');
    text(c, 'Bilag: kontoudtog', 56, 720, 38, 700, '#55606d');
  });
  const bank = make(900, 330, (c) => {
    paper(c, 900, 330, '#ffffff');
    text(c, 'KONTOUDTOG', 40, 62, 30, 800, '#55606d', 'left', 4);
    c.fillStyle = '#e4e0d6'; c.fillRect(40, 82, 820, 3);
    greek(c, 40, 112, [420], 16, 0, '#d6d2c6'); greek(c, 720, 112, [140], 16, 0, '#d6d2c6');
    text(c, '25.10', 40, 208, 44, 700, '#55606d');
    text(c, 'Billetautomat', 180, 208, 50, 800);
    text(c, '−120,00', 860, 210, 58, 900, C.ink, 'right', -1);
    greek(c, 40, 266, [360], 16, 0, '#d6d2c6'); greek(c, 700, 266, [160], 16, 0, '#d6d2c6');
  });
  const stampTex = (label: string, col: string) => make(760, 250, (c) => {
    c.clearRect(0, 0, 760, 250);
    c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 732, 222, 30); c.stroke();
    /* fit the word inside the frame, whatever its length (FASTHOLDT at full size was cut to ASTHOLD) */
    let size = 132; (c as any).letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 650) break; }
    (c as any).letterSpacing = '0px';
    text(c, label, 380, 125 + size * 0.36, size, 900, col, 'center', 6);
    c.globalCompositeOperation = 'destination-out';   // worn ink: a few scratches
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 760, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, { alpha: true });
  const fastholdt = stampTex('FASTHOLDT', C.lose);
  const betalt = stampTex('BETALT', '#1f9a5c');
  /* soft light glow, used as a cheap bloom on every lamp */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* wall tiles: faint grid so the walls read as a station, and the camera moves show */
  const tiles = make(512, 512, (c) => {
    c.fillStyle = '#28343b'; c.fillRect(0, 0, 512, 512);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 2; x++) { const v = 36 + ((x * 7 + y * 13) % 5) * 2; c.fillStyle = `rgb(${v},${v + 12},${v + 19})`; c.fillRect(x * 256 + 3, y * 128 + 3, 250, 122); }
  });
  tiles.wrapS = tiles.wrapT = THREE.RepeatWrapping;
  /* number pips for the count */
  const pip = (n: number) => make(160, 160, (c) => {
    c.clearRect(0, 0, 160, 160); c.fillStyle = C.signal; c.beginPath(); c.arc(80, 80, 74, 0, Math.PI * 2); c.fill();
    text(c, String(n), 80, 118, 108, 900, '#161003', 'center');
  }, { alpha: true });
  return { slip, ticket, screenBuy, screenPaid, screenPrintOn: screenPrint(true), screenPrintOff: screenPrint(false), screenIdle, sign, letter, bank, fastholdt, betalt, glow, tiles, pips: [1, 2, 3, 4, 5].map(pip) };
};
