/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: slips, tickets, screens and stamps are code, so a wording change is one line and a re-render.
   Nothing here imitates a company's real slip, app, bus, logo or colours (house rule). */
import * as THREE from 'three';
import { C, CASE } from './lib';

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
/* the same, but shrunk until it fits maxW (Mads 18 Dec 2026: the slip's KONTROLAFGIFT ran off the right edge) */
const textFit = (c: Ctx, s: string, x: number, y: number, size: number, maxW: number, weight = 800, color = C.ink, spacing = 0) => {
  let sz = size;
  for (; sz > 10; sz -= 1) {
    c.font = `${weight} ${sz}px ${F}`; (c as any).letterSpacing = `${spacing}px`;
    const w = c.measureText(s).width; (c as any).letterSpacing = '0px';
    if (w <= maxW) break;
  }
  text(c, s, x, y, sz, weight, color, 'left', spacing);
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
export const CARD = { w: 0.0856, h: 0.054 };   /* the size of a bank card, in metres */
export const makeTextures = () => {
  /* the fine slip: generic. Company as plain text; the reason in the decision's own words ("rejse i spærretiden") */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    textFit(c, 'KONTROLAFGIFT', 44, 104, 58, 512, 900, C.ink, 2.5);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Rejse i', 44, 252, 40, 800, C.lose);
    text(c, 'spærretiden', 44, 300, 40, 800, C.lose);
    dotted(c, 44, 556, 340);
    text(c, `${CASE.company} · bus ${CASE.line}`, 44, 398, 34, 600, '#55606d');
    dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
    textFit(c, CASE.fine, 40, 664, 132, 516, 900, C.ink, -5);
    greek(c, 44, 730, [420, 300], 14, 34);
  });
  /* THE CARD (Mads 10 Dec 2026: "more like an actual card", simplified so it is easy to read). Modelled on the photo of
     her real card in the decision: a paper period-card insert in a dark plastic holder, white paper with a fine wavy
     security print, a coloured strip along the top edge, a large black P (pensioner), the period in two boxes with a
     calendar mark, thin rules, and the small print "Ikke gyldig hverdage kl. 7-9" at the bottom. Generic: no company
     name, logo, card number or zone codes. Her fingers hold the card's left edge (Mads 10 Dec: "just make it a card"),
     so nothing that must be read starts left of x 120. The small print sits in the band y 404..476 (of 520), its line
     centred near x 390: the camera pushes down to it and a marker sweeps over it (PRINT in shots.py). */
  const drawCard = (x0: number, rs: number, dy = 0) => make(832, 520, (c) => {
    const X = (v: number) => v - 120 + x0; const Y = (v: number) => v + dy;
    c.fillStyle = '#e9e6dc'; c.fillRect(0, 0, 832, 520);
    c.strokeStyle = 'rgba(70,95,120,.10)'; c.lineWidth = 1.6;          /* the wavy security print */
    for (let k = -6; k < 64; k++) {
      c.beginPath();
      for (let x = 0; x <= 832; x += 8) { const y = k * 9 + 7 * Math.sin(x / 38 + k * 0.45) + 4 * Math.sin(x / 97); x ? c.lineTo(x, y) : c.moveTo(x, y); }
      c.stroke();
    }
    c.fillStyle = '#d2441c'; c.fillRect(0, 0, 832, 40);                 /* the strip along the top edge */
    c.fillStyle = 'rgba(255,255,255,.55)'; for (let x = 14; x < 832; x += 22) c.fillRect(x, 18, 10, 4);
    text(c, 'Pensionistkort', X(120), Y(104), 50, 850, C.ink, 'left', 0.5);
    text(c, 'Periodekort · alle zoner', X(120), Y(146), 28, 700, '#3c4651');
    c.fillStyle = C.ink; c.fillRect(X(120), Y(166), 495, 2.5);
    c.strokeStyle = C.ink; c.lineWidth = 2.5; c.strokeRect(X(120), Y(184), 26, 24);   /* calendar mark */
    c.fillStyle = C.ink; c.fillRect(X(120), Y(184), 26, 7); for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) c.fillRect(X(125) + i * 7, Y(195) + j * 6, 4, 3);
    text(c, 'Gyldig i perioden', X(158), Y(206), 26, 700, '#3c4651');
    c.lineWidth = 4; c.strokeRect(X(120), Y(226), 240, 70); c.strokeRect(X(374), Y(226), 240, 70);
    text(c, CASE.period[0], X(240), Y(274), 36, 800, C.ink, 'center');
    text(c, CASE.period[1], X(494), Y(274), 36, 800, C.ink, 'center');
    text(c, 'P', 722, Y(300), 250, 900, '#111418', 'center');                /* the large black P */
    greek(c, X(120), Y(330), [460, 320], 11, 26, 'rgba(60,70,80,.20)');
    c.fillStyle = C.ink; c.fillRect(X(120), Y(392) - dy / 3, 672, 2.5);
    text(c, CASE.rule, X(120), Y(454) - dy / 3, rs, 800, C.ink);
  });
  const card = drawCard(120, 40);
  /* the card in a real person's hand (people kit 'show' grip, 10 Dec 2026): her thumb lies flat up the print at about
     two thirds across, so every line that must be read sits in the left 62 % (from x 40, small print 36 px: its line
     runs x 40..521, centred near x 280, baseline y 474); her fingertips curl over the top edge, so the block sits 30 px
     lower; the P stays at the right, beside the thumb (PX, MKW in shots.py) */
  const cardHeld = drawCard(40, 36, 30);
  /* her complaint: a letter. The two highlighted lines are HER points (shown with the chip "Klagerens forklaring") */
  const letter = make(600, 800, (c) => {
    paper(c, 600, 800, '#f6f3ec');
    text(c, 'Klage over', 50, 104, 46, 900, C.ink);
    text(c, 'kontrolafgift', 50, 156, 46, 900, C.ink);
    c.fillStyle = C.ink; c.fillRect(50, 182, 500, 5);
    greek(c, 50, 226, [460, 500, 380], 13, 32);
    text(c, 'Jeg er ny med bus.', 50, 384, 36, 800, '#2a3b4f');
    text(c, 'Jeg kørte kun ét stop.', 50, 450, 36, 800, '#2a3b4f');
    greek(c, 50, 500, [480, 420, 500, 260], 13, 32);
  });
  /* the bus's line sign: amber dots on black, the line number only (no destination: that would be invented) */
  const lineSign = (n: string) => make(960, 128, (c) => {
    c.fillStyle = '#07090a'; c.fillRect(0, 0, 960, 128);
    text(c, n, 480, 106, 116, 900, '#ffb52e', 'center', 8);
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.28)';
    for (let y = 0; y < 128; y += 6) c.fillRect(0, y, 960, 1.5);
    c.globalCompositeOperation = 'source-over';
  });
  const sign = lineSign(CASE.line);
  /* the stop sign: a plain bus pictogram, nobody's design */
  const stop = make(256, 256, (c) => {
    c.fillStyle = '#f2efe6'; c.fillRect(0, 0, 256, 256);
    c.fillStyle = '#17323a'; rr(c, 20, 20, 216, 216, 28); c.fill();
    c.fillStyle = '#f2efe6'; rr(c, 62, 62, 132, 112, 18); c.fill();
    c.fillStyle = '#17323a'; rr(c, 76, 78, 104, 44, 8); c.fill();
    c.fillStyle = '#f2efe6'; c.beginPath(); c.arc(90, 186, 15, 0, 7); c.arc(166, 186, 15, 0, 7); c.fill();
    c.fillStyle = '#17323a'; c.beginPath(); c.arc(90, 150, 8, 0, 7); c.arc(166, 150, 8, 0, 7); c.fill();
  });
  /* the phone in the last shot: a generic ticket app. Not a case: the advice */
  const scr = (draw: (c: Ctx) => void, bg = '#12313b') => make(460, 1000, (c) => { c.fillStyle = bg; c.fillRect(0, 0, 460, 1000); draw(c); });
  const status = (c: Ctx, clock: string) => { text(c, clock, 36, 62, 34, 700, '#dff3f6'); c.fillStyle = '#dff3f6'; rr(c, 372, 36, 52, 26, 7); c.fill(); };
  const buy = scr((c) => {
    status(c, '08:14');
    text(c, 'Billet', 230, 250, 80, 900, '#ffffff', 'center');
    text(c, 'Bus · voksen', 230, 330, 42, 600, '#8fb4bb', 'center');
    c.fillStyle = '#f6c419'; rr(c, 60, 640, 340, 124, 62); c.fill();
    text(c, 'Køb', 230, 722, 56, 900, '#11161b', 'center');
  });
  const bought = scr((c) => {
    status(c, '08:14');
    c.fillStyle = '#1f9a5c'; c.beginPath(); c.arc(230, 330, 118, 0, 7); c.fill();
    c.strokeStyle = '#fff'; c.lineWidth = 26; c.lineCap = 'round'; c.lineJoin = 'round';
    c.beginPath(); c.moveTo(176, 334); c.lineTo(214, 374); c.lineTo(288, 288); c.stroke();
    text(c, 'Billet', 230, 560, 72, 900, '#ffffff', 'center');
    text(c, 'Bus · voksen', 230, 640, 44, 700, '#bfe6cf', 'center');
  }, '#0c2219');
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
  const tabt = stampTex('TABT', C.lose);
  /* the marker over the small print: a soft yellow band, drawn left to right */
  const marker = make(512, 64, (c) => {
    c.clearRect(0, 0, 512, 64); c.fillStyle = 'rgba(255,214,40,.62)';
    c.beginPath(); c.moveTo(6, 12); c.lineTo(506, 6); c.lineTo(500, 58); c.lineTo(10, 54); c.closePath(); c.fill();
  }, { alpha: true });
  /* soft light glow, used as a cheap bloom */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* the sky at 08:25 in September: clear blue above, a warm pale band low in the east */
  const sky = make(64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, '#3a74c0'); g.addColorStop(0.3, '#6ea3d8'); g.addColorStop(0.45, '#bcd6e6'); g.addColorStop(0.52, '#f3e2c4'); g.addColorStop(0.56, '#9aa1a6'); g.addColorStop(1, '#6a7178');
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
    c.fillStyle = '#3a3f44'; c.fillRect(0, 940, 512, 84);
    for (let x = 0; x < 3; x++) { c.fillStyle = '#7f9aa8'; c.fillRect(x * 171 + 22, 954, 126, 60); }
  });
  const facades = [facade(4, 5, 1), facade(5, 6, 2), facade(3, 4, 3)];
  return { slip, card, cardHeld, letter, sign, stop, phone: { buy, bought }, tabt, marker, glow, sky, facades };
};
