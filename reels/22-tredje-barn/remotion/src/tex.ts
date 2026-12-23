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
  /* the fine slip: generic, nobody's design. Company, rate and amount from 25-0152; the reason is the one Movia gave the
     fine in that case ("ingen billet fremvist"). */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Ingen billet', 44, 252, 40, 800, C.lose);
    text(c, 'fremvist', 44, 300, 40, 800, C.lose);
    dotted(c, 44, 556, 340);
    text(c, 'Movia · bus · børnetakst', 44, 398, 34, 600, '#55606d');
    dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
    text(c, '500 kr.', 40, 664, 150, 900, C.ink, 'left', -5);
    greek(c, 44, 730, [420, 300], 14, 34);
  });
  /* your complaint: a plain letter, only the heading is words */
  const letter = make(600, 840, (c) => {
    paper(c, 600, 840, '#f7f5ef');
    text(c, 'Klage', 50, 120, 70, 900, C.ink);
    text(c, 'over kontrolafgift', 50, 176, 36, 700, '#55606d');
    greek(c, 50, 240, [480, 450, 500, 300], 13, 34);
    greek(c, 50, 410, [470, 500, 420, 480, 210], 13, 34);
    greek(c, 50, 640, [200], 13, 34, '#8a93a0');
  });
  /* a travel card: plain, no name and no system's design */
  const card = make(428, 270, (c) => {
    const g = c.createLinearGradient(0, 0, 428, 270); g.addColorStop(0, '#2c6fd6'); g.addColorStop(1, '#1b3f8f');
    c.fillStyle = g; rr(c, 0, 0, 428, 270, 26); c.fill();
    c.fillStyle = 'rgba(255,255,255,.16)'; c.beginPath(); c.arc(360, 40, 150, 0, 7); c.fill();
    c.fillStyle = '#e8c45a'; rr(c, 40, 92, 70, 54, 10); c.fill();
    c.fillStyle = 'rgba(255,255,255,.6)'; rr(c, 40, 200, 180, 16, 8); c.fill();
  });
  /* the reader's little screen: generic. "1 voksen" is what her Rejsekort history shows (one adult checked in). */
  const readerScr = (lines: [string, string][], ok: boolean | null) => make(300, 164, (c) => {
    c.fillStyle = ok === null ? '#0d1a20' : ok ? '#0e2a1b' : '#2a0f0c'; c.fillRect(0, 0, 300, 164);
    if (ok === null) { text(c, 'Check ind', 150, 100, 46, 800, '#cfe6ea', 'center'); return; }
    text(c, ok ? '✓' : '✗', 22, lines.length === 1 ? 102 : 104, 54, 900, ok ? '#46d48a' : '#ff6a5a', 'left');
    lines.forEach(([a, col], i) => {
      let size = lines.length === 1 ? 50 : 42; c.font = `800 ${size}px ${F}`;
      while (c.measureText(a).width > 196 && size > 20) { size -= 2; c.font = `800 ${size}px ${F}`; }   // the words must fit the screen
      text(c, a, 84, lines.length === 1 ? 100 : 68 + i * 54, size, 800, col, 'left');
    });
  });
  const reader = { idle: readerScr([], null), one: readerScr([['1 voksen', '#ffffff']], true), plus: readerScr([['1 voksen', '#ffffff'], ['+ 1 barn', '#ffd15c']], true) };
  /* the bus's line sign: amber dots on black, the line number only (no destination: that would be invented) */
  const lineSign = (n: string) => make(960, 128, (c) => {            // the shape of the sign panels on the kit bus
    c.fillStyle = '#07090a'; c.fillRect(0, 0, 960, 128);
    text(c, n, 480, 106, 116, 900, '#ffb52e', 'center', 8);
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.28)';
    for (let y = 0; y < 128; y += 6) c.fillRect(0, y, 960, 1.5);        // LED rows
    c.globalCompositeOperation = 'source-over';
  });
  const signs = Object.fromEntries(['14'].map((n) => [n, lineSign(n)])) as Record<string, THREE.CanvasTexture>;
  /* the stop sign: a plain bus pictogram, nobody's design */
  const stop = make(256, 256, (c) => {
    c.fillStyle = '#f2efe6'; c.fillRect(0, 0, 256, 256);
    c.fillStyle = '#17323a'; rr(c, 20, 20, 216, 216, 28); c.fill();
    c.fillStyle = '#f2efe6'; rr(c, 62, 62, 132, 112, 18); c.fill();
    c.fillStyle = '#17323a'; rr(c, 76, 78, 104, 44, 8); c.fill();
    c.fillStyle = '#f2efe6'; c.beginPath(); c.arc(90, 186, 15, 0, 7); c.arc(166, 186, 15, 0, 7); c.fill();
    c.fillStyle = '#17323a'; c.beginPath(); c.arc(90, 150, 8, 0, 7); c.arc(166, 150, 8, 0, 7); c.fill();
  });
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
  return { slip, letter, card, reader, signs, stop, staar, glow, sky, facades };
};
