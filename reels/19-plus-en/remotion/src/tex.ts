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
  /* the fine slip: generic, says Metro in plain text only. Date and amount from decision 25-0323 */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Ikke checket ind', 44, 252, 40, 800, C.lose);
    dotted(c, 44, 556, 302);
    text(c, 'Metro · 28. juni 2025', 44, 362, 32, 600, '#55606d');
    dotted(c, 44, 556, 402);
    text(c, 'BELØB', 44, 478, 34, 700, '#55606d', 'left', 4);
    text(c, '750 kr.', 40, 640, 168, 900, C.ink, 'left', -6);
    greek(c, 44, 716, [420, 300], 14, 34);
  });
  /* the complaint: only a heading is readable, the rest is placeholder bars */
  const letter = make(700, 900, (c) => {
    paper(c, 700, 900, '#f7f4ec');
    text(c, 'Klage over', 56, 120, 60, 900);
    text(c, 'kontrolafgift', 56, 190, 60, 900);
    greek(c, 56, 250, [560, 588, 540, 572, 380], 16, 40, '#cfcabd');
    greek(c, 56, 480, [588, 520, 566, 300], 16, 40, '#cfcabd');
    text(c, 'Bilag: skærmbillede 27.06', 56, 720, 34, 700, '#55606d');
  });
  /* Metro's print-out from the app's back office. The decision: yellow marks = trips with more than one traveller
     (the morning and the late afternoon of 27 June); a purple frame = the check-in active at the check, one traveller.
     Exact times of the 27 June trips are not in the decision, so the rows say "formiddag" / "eftermiddag". */
  const LOG_ROWS: [string, string, string][] = [['27.06', 'formiddag', '2 rejsende'], ['27.06', 'eftermiddag', '2 rejsende'], ['28.06', 'ved kontrollen', '1 rejsende']];
  const log = make(900, 560, (c) => {
    paper(c, 900, 560, '#ffffff');
    text(c, 'REJSER I APPEN', 40, 66, 32, 800, '#55606d', 'left', 4);
    text(c, 'Udskrift fra Metro', 860, 66, 28, 600, '#8a939c', 'right');
    c.fillStyle = '#e4e0d6'; c.fillRect(40, 88, 820, 3);
    LOG_ROWS.forEach(([d, when, who], i) => {
      const y = 190 + i * 128;
      text(c, d, 40, y, 46, 700, '#55606d');
      text(c, when, 200, y, 46, 800, C.ink);
      text(c, who, 860, y, 50, 900, i < 2 ? C.ink : C.lose, 'right', -1);
      if (i < 2) { c.fillStyle = '#e4e0d6'; c.fillRect(40, y + 40, 820, 2); }
    });
  });
  const stampTex = (label: string, col: string) => make(760, 250, (c) => {
    c.clearRect(0, 0, 760, 250);
    c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 732, 222, 30); c.stroke();
    /* fit the word inside the frame, whatever its length (FASTHOLDT at full size was cut to ASTHOLD in Reel 16) */
    let size = 132; (c as any).letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 650) break; }
    (c as any).letterSpacing = '0px';
    text(c, label, 380, 125 + size * 0.36, size, 900, col, 'center', 6);
    c.globalCompositeOperation = 'destination-out';   // worn ink: a few scratches
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 760, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, { alpha: true });
  const fastholdt = stampTex('FASTHOLDT', C.lose);
  /* soft light glow, used as a cheap bloom on every lamp */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* a hand-drawn marker ring (the board's point: the missing badge) */
  const ring = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256); c.strokeStyle = '#fff'; c.lineWidth = 14; c.lineCap = 'round';
    c.beginPath(); for (let i = 0; i <= 64; i++) { const a = -0.6 + (i / 64) * Math.PI * 2.15; const r = 100 + Math.sin(i * 0.7) * 4 + i * 0.12; const x = 128 + Math.cos(a) * r, y = 128 + Math.sin(a) * r * 0.94; if (i) c.lineTo(x, y); else c.moveTo(x, y); } c.stroke();
  }, { alpha: true });
  /* light station wall: big pale tiles, a lit band */
  const tiles = make(512, 512, (c) => {
    c.fillStyle = '#9aa3a6'; c.fillRect(0, 0, 512, 512);
    for (let y = 0; y < 2; y++) for (let x = 0; x < 2; x++) { const v = 196 + ((x * 7 + y * 13) % 5) * 4; c.fillStyle = `rgb(${v},${v + 3},${v + 4})`; c.fillRect(x * 256 + 3, y * 256 + 3, 250, 250); }
  });
  tiles.wrapS = tiles.wrapT = THREE.RepeatWrapping;
  /* the round vote tokens for 3 against 2 */
  const token = (col: string, label: string) => make(200, 200, (c) => {
    c.clearRect(0, 0, 200, 200); c.fillStyle = col; c.beginPath(); c.arc(100, 100, 94, 0, 7); c.fill();
    c.strokeStyle = 'rgba(255,255,255,.5)'; c.lineWidth = 6; c.beginPath(); c.arc(100, 100, 78, 0, 7); c.stroke();
    text(c, label, 100, 120, 54, 900, '#fff', 'center');
  }, { alpha: true });
  return { slip, letter, log, fastholdt, glow, ring, tiles, tokenUp: token(C.lose, 'STÅ'), tokenDrop: token('#7d8a93', 'DROP') };
};
