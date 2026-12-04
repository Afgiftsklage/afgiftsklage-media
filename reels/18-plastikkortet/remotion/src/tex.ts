/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: the slip, the phone screens, the calendar, the envelope, the letter and the stamps are code.
   Nothing here imitates a company's real slip, app, card, logo or colours (house rule). Every word on a prop is
   checked against decision 26-0002 (see README.md, "Props are claims too"). */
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
const text = (c: Ctx, s: string, x: number, y: number, size: number, weight = 800, color = C.ink, align: CanvasTextAlign = 'left', spacing = 0, maxW = 0) => {
  (c as any).letterSpacing = `${spacing}px`;
  c.font = `${weight} ${size}px ${F}`;
  if (maxW) while (size > 10 && c.measureText(s).width > maxW) { size -= 2; c.font = `${weight} ${size}px ${F}`; }   // text measures itself and shrinks to fit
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
const tick = (c: Ctx, x: number, y: number, s: number, col = '#fff', lw = 0) => {
  c.strokeStyle = col; c.lineWidth = lw || s * 0.22; c.lineCap = 'round'; c.lineJoin = 'round';
  c.beginPath(); c.moveTo(x - s * 0.45, y + s * 0.02); c.lineTo(x - s * 0.12, y + s * 0.34); c.lineTo(x + s * 0.5, y - s * 0.36); c.stroke();
};

/* the youth card itself, as a generic drawing (a card shape with a stripe and a figure silhouette), not the real design */
const cardArt = (c: Ctx, x: number, y: number, w: number, h: number, tint: string, dim = false) => {
  c.save();
  rr(c, x, y, w, h, h * 0.09); c.fillStyle = tint; c.fill();
  c.clip();
  const g = c.createLinearGradient(x, y, x + w, y + h); g.addColorStop(0, 'rgba(255,255,255,.22)'); g.addColorStop(1, 'rgba(0,0,0,.18)');
  c.fillStyle = g; c.fillRect(x, y, w, h);
  c.fillStyle = 'rgba(255,255,255,.18)'; c.beginPath(); c.arc(x + w * 0.95, y + h * 0.05, h * 0.9, 0, 7); c.fill();
  c.fillStyle = 'rgba(255,255,255,.9)'; c.beginPath(); c.arc(x + w * 0.2, y + h * 0.4, h * 0.13, 0, 7); c.fill();
  rr(c, x + w * 0.1, y + h * 0.56, w * 0.2, h * 0.28, h * 0.1); c.fill();
  text(c, 'UNGDOMSKORT', x + w * 0.38, y + h * 0.42, h * 0.15, 900, '#fff', 'left', 2, w * 0.58);
  greek(c, x + w * 0.38, y + h * 0.56, [w * 0.4, w * 0.28], h * 0.07, h * 0.13, 'rgba(255,255,255,.7)');
  if (dim) { c.fillStyle = 'rgba(10,14,18,.55)'; c.fillRect(x, y, w, h); }
  c.restore();
};

export type Tex = ReturnType<typeof makeTextures>;
export const makeTextures = () => {
  /* the fine slip: generic. Company as plain text; the reason as the inspector noted it ("manglende gyldig billet") */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5, 512);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Manglende', 44, 252, 40, 800, C.lose);
    text(c, 'gyldig billet', 44, 300, 40, 800, C.lose);
    dotted(c, 44, 556, 340);
    text(c, 'Lokaltog · tog', 44, 398, 34, 600, '#55606d');
    dotted(c, 44, 556, 436);
    text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
    text(c, '1.000 kr.', 40, 664, 132, 900, C.ink, 'left', -5, 520);
    greek(c, 44, 730, [420, 300], 14, 34);
  });

  /* ---------------------------------------------------------------- phone screens (a generic youth-card app)
     460 x 1000. Only the dates and the words "udløbet", "bestilt", "plastikkort", "14 dage", "20.12." are facts. */
  const scr = (draw: (c: Ctx) => void, bg = '#14202c') => make(460, 1000, (c) => { c.fillStyle = bg; c.fillRect(0, 0, 460, 1000); draw(c); });
  const status = (c: Ctx, clock: string) => { if (clock) text(c, clock, 36, 62, 34, 700, '#e6eef3'); c.fillStyle = '#e6eef3'; rr(c, 372, 36, 52, 26, 7); c.fill(); };
  const head = (c: Ctx, s: string) => { text(c, s, 40, 150, 46, 900, '#ffffff'); };
  const badge = (c: Ctx, x: number, y: number, label: string, col: string, ok?: boolean) => {
    c.font = `900 34px ${F}`; (c as any).letterSpacing = '3px'; const w = c.measureText(label).width + (ok ? 74 : 44); (c as any).letterSpacing = '0px';
    rr(c, x, y, w, 62, 31); c.fillStyle = col; c.fill();
    if (ok) tick(c, x + 34, y + 31, 30, '#fff', 7);
    text(c, label, x + (ok ? 60 : 22), y + 44, 34, 900, '#fff', 'left', 3);
  };
  const BLUE = '#2f6fb3';
  /* the hook: the new card is ordered */
  const ordered = scr((c) => {
    status(c, '07:40'); head(c, 'Ungdomskort');
    cardArt(c, 40, 210, 380, 238, BLUE);
    text(c, 'Nyt kort', 40, 560, 40, 700, '#9fb3c4');
    badge(c, 40, 590, 'BESTILT', '#1f9a5c', true);
  });
  /* in the train: the old card in the app, then red EXPIRED, then the new card's row */
  const appCard = (state: 0 | 1 | 2) => scr((c) => {
    status(c, '');   // no clock: when she boarded is not in the decision
    head(c, 'Ungdomskort');
    cardArt(c, 40, 210, 380, 238, BLUE, state > 0);
    if (state > 0) {
      c.save(); c.translate(230, 329); c.rotate(-0.12);
      rr(c, -150, -42, 300, 84, 14); c.fillStyle = 'rgba(40,6,4,.85)'; c.fill(); c.strokeStyle = '#ff5a48'; c.lineWidth = 7; c.stroke();
      text(c, 'UDLØBET', 0, 18, 50, 900, '#ff6f5e', 'center', 4); c.restore();
    }
    if (state > 1) {
      c.fillStyle = '#1d2c3a'; rr(c, 40, 520, 380, 190, 26); c.fill();
      text(c, 'Nyt kort', 72, 590, 40, 800, '#ffffff');
      badge(c, 72, 618, 'BESTILT', '#1f9a5c', true);
    }
  });
  const phone = { ordered, card0: appCard(0), card1: appCard(1), card2: appCard(2) };
  /* at the check: no valid card to show (an empty card outline) */
  const noCard = scr((c) => {
    status(c, '07:40'); head(c, 'Ungdomskort');
    c.strokeStyle = '#ff5a48'; c.lineWidth = 6; c.setLineDash([22, 16]); rr(c, 40, 210, 380, 238, 22); c.stroke(); c.setLineDash([]);
    text(c, 'Intet gyldigt', 230, 318, 46, 900, '#ff6f5e', 'center');
    text(c, 'kort', 230, 372, 46, 900, '#ff6f5e', 'center');
  }, '#1a1012');
  /* the order as it went through: plastic card, 14 days, valid from 20.12. (the decision's facts, nothing about who chose it) */
  const order = (hi: boolean) => scr((c) => {
    status(c, ''); head(c, 'Din bestilling');
    text(c, 'Ungdomskort', 40, 236, 38, 700, '#9fb3c4');
    c.fillStyle = '#1d2c3a'; rr(c, 40, 270, 380, 140, 24); c.fill();
    text(c, 'Levering', 72, 326, 32, 700, '#9fb3c4');
    text(c, 'Plastikkort', 72, 382, 50, 900, hi ? '#ffb02e' : '#ffffff');
    if (hi) { c.strokeStyle = '#ffb02e'; c.lineWidth = 7; rr(c, 40, 270, 380, 140, 24); c.stroke(); }
    c.fillStyle = '#1d2c3a'; rr(c, 40, 430, 380, 120, 24); c.fill();
    text(c, 'Leveringstid', 72, 482, 32, 700, '#9fb3c4'); text(c, '14 dage', 72, 532, 42, 900, '#ffffff');
    c.fillStyle = '#1d2c3a'; rr(c, 40, 570, 380, 120, 24); c.fill();
    text(c, 'Gyldig fra', 72, 622, 32, 700, '#9fb3c4'); text(c, '20.12.', 72, 672, 42, 900, '#ffffff');
  });
  /* another day: the card has arrived and is valid (a habit, not part of the case: no date on it) */
  const valid = scr((c) => {
    status(c, ''); head(c, 'Ungdomskort');
    cardArt(c, 40, 210, 380, 238, BLUE);
    badge(c, 40, 500, 'GYLDIGT', '#1f9a5c', true);
  });

  /* ---------------------------------------------------------------- the calendar: December 2025 (1 Dec was a Monday) */
  const day = (n: number) => make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    text(c, String(n), 30, 112, 92, 900, '#ffffff', 'left', -3);
  }, { alpha: true });
  const days = Array.from({ length: 31 }, (_, i) => day(i + 1));
  const weekdays = make(1792, 160, (c) => {
    c.clearRect(0, 0, 1792, 160);
    ['MAN', 'TIR', 'ONS', 'TOR', 'FRE', 'LØR', 'SØN'].forEach((d, i) => text(c, d, i * 256 + 128, 112, 72, 800, 'rgba(255,255,255,.7)', 'center', 6));
  }, { alpha: true });
  const month = make(1792, 220, (c) => { c.clearRect(0, 0, 1792, 220); text(c, 'DECEMBER 2025', 0, 170, 170, 900, '#ffffff', 'left', 4); }, { alpha: true });

  /* the plastic card in its envelope: a window shows the card */
  const envelope = make(560, 360, (c) => {
    paper(c, 560, 360, '#efe9dc');
    c.strokeStyle = 'rgba(120,100,70,.35)'; c.lineWidth = 4;
    c.beginPath(); c.moveTo(0, 0); c.lineTo(280, 190); c.lineTo(560, 0); c.stroke();
    c.save(); rr(c, 250, 200, 270, 130, 14); c.clip(); cardArt(c, 250, 200, 270, 170, BLUE); c.restore();
    c.strokeStyle = 'rgba(60,50,40,.35)'; c.lineWidth = 3; rr(c, 250, 200, 270, 130, 14); c.stroke();
    greek(c, 40, 230, [150, 110, 130], 14, 30, '#9b9384');
  });

  /* the complaint: a generic letter to the board */
  const letter = make(620, 880, (c) => {
    paper(c, 620, 880, '#f6f3ec');
    text(c, 'Til', 56, 110, 30, 600, '#55606d');
    text(c, 'Klagenævnet for', 56, 160, 44, 900, C.ink, 'left', 0, 508);
    text(c, 'Bus, Tog og Metro', 56, 212, 44, 900, C.ink, 'left', 0, 508);
    c.fillStyle = C.ink; c.fillRect(56, 248, 508, 5);
    text(c, 'Klage over kontrolafgift', 56, 318, 36, 800, C.lose, 'left', 0, 508);
    text(c, 'Lokaltog · 1.000 kr.', 56, 368, 32, 700, '#55606d');
    greek(c, 56, 420, [508, 470, 500, 430, 490, 300], 14, 36);
    greek(c, 56, 660, [480, 508, 380], 14, 36);
  });

  const stampTex = (label: string, col: string) => make(900, 250, (c) => {
    c.clearRect(0, 0, 900, 250);
    c.fillStyle = 'rgba(12,14,18,0.86)'; rr(c, 14, 14, 872, 222, 30); c.fill();   // a dark ground under the ink, so the words read over the slip and the tiles
    c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 872, 222, 30); c.stroke();
    let size = 132; (c as any).letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 790) break; }   // the word must fit its frame
    (c as any).letterSpacing = '0px';
    text(c, label, 450, 125 + size * 0.36, size, 900, col, 'center', 6);
    c.globalCompositeOperation = 'destination-out';   // worn ink: a few scratches
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 900, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, { alpha: true });
  const staar = stampTex('AFGIFTEN STÅR', C.lose);

  /* soft light glow, used as a cheap bloom */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* skies: a December morning before sunrise (07:40, sunrise about 08:30), and plain daylight for the last shots */
  const skyNight = make(64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, '#05080f'); g.addColorStop(0.32, '#0c1626'); g.addColorStop(0.47, '#1d2c44'); g.addColorStop(0.52, '#3a3f52'); g.addColorStop(0.56, '#101418'); g.addColorStop(1, '#07090b');
    c.fillStyle = g; c.fillRect(0, 0, 64, 512);
  });
  const skyDay = make(64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, '#2f6fc4'); g.addColorStop(0.3, '#5c9ade'); g.addColorStop(0.46, '#a9d0ec'); g.addColorStop(0.52, '#e3eff3'); g.addColorStop(0.56, '#8e9a8a'); g.addColorStop(1, '#5f6a58');
    c.fillStyle = g; c.fillRect(0, 0, 64, 512);
  });
  return { slip, phone, noCard, order: order(false), orderHi: order(true), valid, days, weekdays, month, envelope, letter, staar, glow, skyNight, skyDay };
};
