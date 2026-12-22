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

/* the photo's label: says what it is, wherever it is seen (700x560 canvas) */
export const photoLabel = (c: Ctx) => {
  c.fillStyle = 'rgba(14,26,40,.82)'; rr(c, 452, 500, 228, 44, 10); c.fill();
  c.fillStyle = '#ffffff'; c.font = '700 26px Archivo'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('Tegnet af os', 566, 523);
  c.textAlign = 'left'; c.textBaseline = 'alphabetic';
};
export type Tex = ReturnType<typeof makeTextures>;
export const makeTextures = () => {
  /* the fine slip: generic. Company and line as plain text; the reason is the one in the decision ("Ingen billet fremvist"),
     and the fine was for the dog (journal 26-0186: "kontrolafgift på 500 kr. grundet manglende billet til hund") */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 50, 900, C.ink, 'left', 1.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 200, 32, 600, '#55606d');
    text(c, 'Ingen billet', 44, 248, 42, 800, C.lose);
    text(c, 'fremvist', 44, 296, 42, 800, C.lose);
    text(c, 'Gælder: hund', 44, 352, 34, 700, C.ink);
    dotted(c, 44, 556, 384);
    text(c, 'Movia · bus 400S', 44, 436, 34, 600, '#55606d');
    dotted(c, 44, 556, 470);
    text(c, 'BELØB', 44, 536, 34, 700, '#55606d', 'left', 4);
    text(c, '500 kr.', 40, 680, 140, 900, C.ink, 'left', -5);
    text(c, '13. marts 2026 · kl. 09.40', 44, 752, 30, 600, '#55606d');   // date + time of the fine, as in decision 26-0186 (09:40:10)
  });
  /* the bus's line sign: amber dots on black, the line number only (no destination: that would be invented) */
  const lineSign = (n: string) => make(960, 128, (c) => {            // the shape of the sign panels on the kit bus
    c.fillStyle = '#07090a'; c.fillRect(0, 0, 960, 128);
    text(c, n, 480, 106, 116, 900, '#ffb52e', 'center', 8);
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.28)';
    for (let y = 0; y < 128; y += 6) c.fillRect(0, y, 960, 1.5);        // LED rows
    c.globalCompositeOperation = 'source-over';
  });
  const sign = lineSign('400S');
  /* the stop sign: a plain bus pictogram, nobody's design */
  const stop = make(256, 256, (c) => {
    c.fillStyle = '#f2efe6'; c.fillRect(0, 0, 256, 256);
    c.fillStyle = '#17323a'; rr(c, 20, 20, 216, 216, 28); c.fill();
    c.fillStyle = '#f2efe6'; rr(c, 62, 62, 132, 112, 18); c.fill();
    c.fillStyle = '#17323a'; rr(c, 76, 78, 104, 44, 8); c.fill();
    c.fillStyle = '#f2efe6'; c.beginPath(); c.arc(90, 186, 15, 0, 7); c.arc(166, 186, 15, 0, 7); c.fill();
    c.fillStyle = '#17323a'; c.beginPath(); c.arc(90, 150, 8, 0, 7); c.arc(166, 150, 8, 0, 7); c.fill();
  });
  /* the complaint: a letter with one highlighted line, his own explanation (in the decision: he took the dog out
     during the check to calm it and find its ID). Our short summary of it, so no quote marks;
     no placeholder text bars (22 Dec review). */
  const letter = make(600, 840, (c) => {
    paper(c, 600, 840, '#f7f4ec');
    text(c, 'Klage', 44, 100, 56, 900, C.ink);
    text(c, 'Kontrolafgift 500 kr.', 44, 150, 30, 600, '#55606d');
    c.fillStyle = 'rgba(246,196,25,.55)'; rr(c, 34, 330, 532, 214, 12); c.fill();
    text(c, 'Hunden var kun', 50, 384, 40, 800, C.ink);
    text(c, 'ude af tasken', 50, 434, 40, 800, C.ink);
    text(c, 'under kontrollen.', 50, 484, 40, 800, C.ink);
  });
  /* the photo, as WE draw it (never the real one): the seat, you, the dog on your lap, the empty bag beside you */
  const photo = make(700, 560, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 560); g.addColorStop(0, '#b9cfdc'); g.addColorStop(0.55, '#8fa5b2'); g.addColorStop(1, '#55646d');
    c.fillStyle = g; c.fillRect(0, 0, 700, 560);
    c.fillStyle = '#d7e6ee'; rr(c, 40, 40, 620, 190, 18); c.fill();                    // window
    c.fillStyle = '#256f78'; rr(c, 120, 300, 470, 120, 22); c.fill();                  // seat
    c.fillStyle = '#1d5a62'; rr(c, 100, 190, 60, 240, 22); c.fill();                   // seat back
    c.fillStyle = C.you; c.beginPath(); c.ellipse(260, 410, 120, 34, 0, 0, 7); c.fill(); // you: a game piece, from the side
    c.beginPath(); c.moveTo(170, 410); c.quadraticCurveTo(230, 270, 225, 190); c.lineTo(295, 190); c.quadraticCurveTo(290, 270, 350, 410); c.fill();
    c.beginPath(); c.arc(260, 140, 64, 0, 7); c.fill();
    c.fillStyle = '#4f7486'; rr(c, 450, 330, 180, 110, 26); c.fill();                  // the bag, empty, on the seat
    c.fillStyle = '#24303a'; rr(c, 480, 355, 120, 60, 14); c.fill();
    c.fillStyle = '#c98a4b'; c.beginPath(); c.ellipse(345, 360, 62, 50, 0, 0, 7); c.fill();   // the dog, sitting on the lap
    c.beginPath(); c.arc(375, 288, 44, 0, 7); c.fill();
    c.fillStyle = '#6e4426'; c.beginPath(); c.ellipse(350, 296, 14, 30, 0.3, 0, 7); c.ellipse(400, 296, 14, 30, -0.3, 0, 7); c.fill();
    c.fillStyle = '#f1e2c8'; c.beginPath(); c.ellipse(392, 306, 22, 16, 0, 0, 7); c.fill();
    c.fillStyle = '#1d1714'; c.beginPath(); c.arc(408, 300, 7, 0, 7); c.fill();
    c.fillStyle = '#d2453a'; c.fillRect(342, 322, 64, 10);
    photoLabel(c);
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
  const staar = stampTex('TABT', C.lose);
  /* soft light glow, used as a cheap bloom */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* the scanner's little screen */
  const scanner = make(128, 200, (c) => {
    c.fillStyle = '#0b2a1d'; c.fillRect(0, 0, 128, 200);
    c.fillStyle = '#35e08a'; rr(c, 14, 20, 100, 70, 8); c.fill();
    c.fillStyle = '#0b2a1d'; c.beginPath(); c.arc(64, 55, 22, 0, 7); c.fill();
    c.fillStyle = '#35e08a'; c.beginPath(); c.arc(64, 55, 12, 0, 7); c.fill();
    greek(c, 14, 112, [100, 70, 90], 12, 24, '#2a8f5c');
  });
  /* the sky: deep blue above, pale at the horizon */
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
  return { slip, sign, stop, letter, photo, staar, glow, scanner, sky, facades };
};
