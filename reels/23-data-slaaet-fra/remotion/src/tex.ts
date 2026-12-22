/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: slip, screens, terms, letter and stamp are code, so a wording change is one line and a re-render.
   Nothing here imitates a company's real slip, app, phone system, logo or colours (house rule).
   PROPS ARE CLAIMS: every word that can be read on screen is checked against decision 25-0350 (see README). */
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
/* text that must fit a width: shrinks until it does (the "ASTHOLD" lesson from Reel 16) */
const fit = (c: Ctx, s: string, x: number, y: number, size: number, maxW: number, weight = 800, color = C.ink, align: CanvasTextAlign = 'left') => {
  let z = size; for (; z > 10; z -= 1) { c.font = `${weight} ${z}px ${F}`; if (c.measureText(s).width <= maxW) break; }
  text(c, s, x, y, z, weight, color, align);
};
const rr = (c: Ctx, x: number, y: number, w: number, h: number, r: number) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
const dotted = (c: Ctx, x0: number, x1: number, y: number, color = '#9aa3ad') => { c.strokeStyle = color; c.lineWidth = 3; c.setLineDash([4, 9]); c.beginPath(); c.moveTo(x0, y); c.lineTo(x1, y); c.stroke(); c.setLineDash([]); };
const greek = (c: Ctx, x: number, y: number, widths: number[], h = 14, gap = 30, color = '#c9c4b8') => { c.fillStyle = color; widths.forEach((w, i) => { rr(c, x, y + i * gap, w, h, h / 2); c.fill(); }); };
const paper = (c: Ctx, w: number, h: number, tint = C.paper) => {
  c.fillStyle = tint; c.fillRect(0, 0, w, h);
  const g = c.createLinearGradient(0, 0, w, h); g.addColorStop(0, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(120,100,70,.10)');
  c.fillStyle = g; c.fillRect(0, 0, w, h);
};

/* ---------------------------------------------------------------- the phone screens (408 x 876, the kit phone's panel)
   A generic phone and a generic check-in app. No clock anywhere (the decision does give the time of the check, 17:52 after Østerport; a clock adds nothing here). */
const PW = 408, PH = 876;
/* the status bar: signal, the data badge (gone when data is off), the location arrow (gone when it is off), battery */
const statusBar = (c: Ctx, data: boolean, gps: boolean, fg = '#e8f0f2') => {
  c.fillStyle = fg;
  for (let i = 0; i < 4; i++) { rr(c, 30 + i * 11, 48 - i * 6, 7, 10 + i * 6, 2); c.fill(); }
  if (data) text(c, '4G', 82, 58, 24, 800, fg);
  if (gps) { c.save(); c.translate(data ? 128 : 88, 46); c.rotate(-0.78); c.beginPath(); c.moveTo(0, -12); c.lineTo(9, 10); c.lineTo(0, 5); c.lineTo(-9, 10); c.closePath(); c.fill(); c.restore(); }
  /* battery: almost empty, red */
  c.strokeStyle = fg; c.lineWidth = 3; rr(c, 322, 38, 50, 24, 6); c.stroke();
  c.fillStyle = fg; rr(c, 373, 45, 5, 10, 2); c.fill();
  c.fillStyle = C.lose; rr(c, 326, 42, 8, 16, 3); c.fill();
};
const scr = (draw: (c: Ctx) => void, bg = '#12313b') => make(PW, PH, (c) => { c.fillStyle = bg; c.fillRect(0, 0, PW, PH); draw(c); });

/* the quick-settings panel: two big tiles. on = lit, off = dark grey. */
const tile = (c: Ctx, x: number, y: number, label: string, on: boolean, icon: 'data' | 'gps') => {
  c.fillStyle = on ? '#8fd3e8' : '#2a3238'; rr(c, x, y, 166, 166, 40); c.fill();
  const fg = on ? '#0c2630' : '#9aa6ad';
  c.strokeStyle = fg; c.fillStyle = fg; c.lineWidth = 9; c.lineCap = 'round';
  if (icon === 'data') {            // two arrows, up and down
    for (const [ax, dir] of [[x + 62, -1], [x + 104, 1]] as const) {
      c.beginPath(); c.moveTo(ax, y + 50); c.lineTo(ax, y + 100); c.stroke();
      const tip = dir < 0 ? y + 44 : y + 106;
      c.beginPath(); c.moveTo(ax - 15, tip - dir * 16); c.lineTo(ax, tip); c.lineTo(ax + 15, tip - dir * 16); c.stroke();
    }
  } else {                           // a map pin
    c.beginPath(); c.arc(x + 83, y + 66, 26, Math.PI * 0.85, Math.PI * 2.15); c.lineTo(x + 83, y + 112); c.closePath(); c.stroke();
    c.beginPath(); c.arc(x + 83, y + 66, 8, 0, 7); c.fill();
  }
  if (!on) { c.strokeStyle = '#9aa6ad'; c.lineWidth = 8; c.beginPath(); c.moveTo(x + 46, y + 40); c.lineTo(x + 120, y + 120); c.stroke(); }
  text(c, label, x + 83, y + 206, 30, 700, '#e8f0f2', 'center');
  text(c, on ? 'Til' : 'Fra', x + 83, y + 244, 26, 600, on ? '#8fd3e8' : '#7d8a91', 'center');
};
const quick = (data: boolean, gps: boolean) => scr((c) => {
  statusBar(c, data, gps);
  c.fillStyle = 'rgba(255,255,255,.18)'; rr(c, 164, 96, 80, 8, 4); c.fill();
  tile(c, 30, 170, 'Mobildata', data, 'data');
  tile(c, 212, 170, 'Placering', gps, 'gps');
  /* the rest of the panel: plain blank tiles, no invented settings */
  for (let i = 0; i < 4; i++) { c.fillStyle = '#1d2429'; rr(c, 30 + (i % 2) * 182, 470 + Math.floor(i / 2) * 120, 166, 96, 30); c.fill(); }
}, '#0f1418');

/* the check-in app */
const appIdle = (data: boolean, gps: boolean) => scr((c) => {
  statusBar(c, data, gps);
  text(c, 'Check ind', PW / 2, 250, 66, 900, '#ffffff', 'center');
  text(c, 'Metro', PW / 2, 318, 38, 600, '#8fb4bb', 'center');
  c.fillStyle = '#0a1f27'; rr(c, 34, 600, 340, 112, 56); c.fill();
  text(c, 'Swipe', 232, 672, 42, 700, '#6f979f', 'center');
  c.strokeStyle = '#6f979f'; c.lineWidth = 6; c.lineCap = 'round'; c.lineJoin = 'round';
  for (const x of [300, 322]) { c.beginPath(); c.moveTo(x, 640); c.lineTo(x + 16, 656); c.lineTo(x, 672); c.stroke(); }
});
/* checked in: the station is the one in the decision (Havneholmen St.). No time: the decision does not give it. */
const appDone = (data: boolean, gps: boolean) => scr((c) => {
  statusBar(c, data, gps);
  c.fillStyle = '#1f9a5c'; c.beginPath(); c.arc(PW / 2, 300, 104, 0, 7); c.fill();
  c.strokeStyle = '#fff'; c.lineWidth = 24; c.lineCap = 'round'; c.lineJoin = 'round';
  c.beginPath(); c.moveTo(PW / 2 - 48, 304); c.lineTo(PW / 2 - 14, 340); c.lineTo(PW / 2 + 52, 264); c.stroke();
  text(c, 'Checket ind', PW / 2, 510, 60, 900, '#ffffff', 'center');
  text(c, 'Havneholmen St.', PW / 2, 576, 36, 700, '#9fe0bd', 'center');
}, '#0c2219');
/* the phone's own pop-up (Android, in English as on his screenshots). Only the two sentences the decision quotes. */
const dialogF = () => make(380, 300, (c) => {
  c.clearRect(0, 0, 380, 300);
  c.fillStyle = '#eef1f3'; rr(c, 4, 4, 372, 292, 34); c.fill();
  text(c, 'For a better', 30, 78, 40, 800, '#10181d');
  text(c, 'experience …', 30, 124, 40, 800, '#10181d');
  c.fillStyle = '#4a565d';
  const body = ['You can change this at', 'any time in the location', 'settings.'];
  body.forEach((l, i) => text(c, l, 30, 180 + i * 34, 27, 500, '#4a565d'));
}, { alpha: true });
/* a low-battery screen: the battery, nearly empty, and nothing else (no number: the decision says "ikke meget strøm") */
const lowBattF = () => scr((c) => {
  statusBar(c, true, true);
  c.strokeStyle = '#e8f0f2'; c.lineWidth = 12; rr(c, 104, 330, 200, 100, 22); c.stroke();
  c.fillStyle = '#e8f0f2'; rr(c, 306, 360, 16, 40, 5); c.fill();
  c.fillStyle = C.lose; rr(c, 120, 346, 34, 68, 10); c.fill();
}, '#070b0e');

/* ---------------------------------------------------------------- paper */
/* the slip: generic, the company as plain text, the reason as the decision words it ("manglende check ind") */
const slipF = () => make(600, 840, (c) => {
  paper(c, 600, 840);
  fit(c, 'KONTROLAFGIFT', 44, 104, 58, 500, 900, C.ink);   // fitted inside the paper (22 Dec review: the T ran off the texture edge)
  c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
  text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
  text(c, 'Manglende', 44, 252, 40, 800, C.lose);
  text(c, 'check ind', 44, 300, 40, 800, C.lose);
  dotted(c, 44, 556, 340);
  text(c, 'Metro', 44, 398, 34, 600, '#55606d');
  dotted(c, 44, 556, 436);
  text(c, 'BELØB', 44, 506, 34, 700, '#55606d', 'left', 4);
  text(c, '750 kr.', 40, 664, 140, 900, C.ink, 'left', -5);
  text(c, '22.08.2025 kl. 17:52', 44, 736, 28, 600, '#55606d');   // the check, as the decision gives it
  text(c, 'Efter Østerport St.', 44, 774, 28, 600, '#55606d');
});
/* the complaint: a title and four short lines in his words as the decision reports them (p. 1 and his mail to Metro:
   checked in, the two colleagues saw it, the app checked him out with no message). A paraphrase, so no quotation
   marks; real-looking print instead of grey bars (Mads 21 Dec 2026). */
const letterF = () => make(700, 990, (c) => {
  paper(c, 700, 990, '#f6f3ec');
  text(c, 'Klage over', 60, 120, 54, 900, C.ink);
  text(c, 'kontrolafgift', 60, 182, 54, 900, C.ink);
  c.fillStyle = C.ink; c.fillRect(60, 214, 580, 6);
  text(c, 'Metro · Havneholmen → Nordhavn · 750 kr.', 60, 272, 28, 600, '#55606d');
  ['Jeg havde checket ind.', 'Mine to kollegaer så det.', 'Appen checkede mig ud', 'uden at give besked.'].forEach((l, i) => fit(c, l, 60, 372 + i * 62, 44, 580, 700, '#1d2733'));
  text(c, 'Med venlig hilsen', 60, 700, 32, 600, '#55606d');
});
/* the app's terms. The sentence is quoted word for word from the decision (Vilkår for Rejsekort som app, as the
   decision quotes them). The marked part is what line 12 says. No section number on screen. */
const TERMS_LINES = ['Når du rejser med Rejsekort som app', 'og er checket ind, skal din telefon', 'være tændt og lokationsdata skal', 'være slået til under hele rejsen.'];
const termsF = () => make(760, 1000, (c) => {
  paper(c, 760, 1000, '#f7f6f2');
  text(c, 'Vilkår for', 60, 110, 48, 900, C.ink);
  text(c, 'Rejsekort som app', 60, 166, 48, 900, C.ink);
  c.fillStyle = C.ink; c.fillRect(60, 196, 640, 5);
  text(c, 'Check ind og check ud', 60, 262, 30, 800, '#55606d');   // a section label, not a quote (the topic of the quoted rule)
  greek(c, 60, 300, [600, 560, 330], 12, 34, '#dcd8ce');
  TERMS_LINES.forEach((l, i) => fit(c, l, 60, 470 + i * 52, 38, 640, 700, '#1d2733'));
  greek(c, 60, 700, [610, 540, 380], 12, 34, '#dcd8ce');
});
/* where the highlighter goes on the terms texture (in texture pixels): "lokationsdata skal" + "være slået til under hele rejsen." */
export const TERMS_MARK = [
  { x: 60 + 0, y: 470 + 2 * 52, w: 640, line: 2 },
  { x: 60, y: 470 + 3 * 52, w: 600, line: 3 },
];

const stampTex = (label: string, col: string) => make(900, 250, (c) => {
  c.clearRect(0, 0, 900, 250);
  c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 872, 222, 30); c.stroke();
  let size = 150; (c as any).letterSpacing = '8px';
  for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 760) break; }   // the word must fit its frame
  (c as any).letterSpacing = '0px';
  text(c, label, 450, 125 + size * 0.36, size, 900, col, 'center', 8);
  c.globalCompositeOperation = 'destination-out';   // worn ink: a few scratches
  for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 900, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
}, { alpha: true });

/* soft light glow, used as a cheap bloom */
const glowF = () => make(256, 256, (c) => {
  c.clearRect(0, 0, 256, 256);
  const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  c.fillStyle = g; c.fillRect(0, 0, 256, 256);
}, { alpha: true });
/* station wall tiles: pale grey squares with dark joints */
const tilesF = () => {
  const t = make(256, 256, (c) => {
    c.fillStyle = '#2f3b42'; c.fillRect(0, 0, 256, 256);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const v = 0.9 + ((x * 7 + y * 13) % 5) * 0.025; c.fillStyle = `rgb(${Math.round(150 * v)},${Math.round(160 * v)},${Math.round(164 * v)})`; c.fillRect(x * 64 + 2, y * 64 + 2, 60, 60); }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
};

export type Tex = ReturnType<typeof makeTextures>;
export const makeTextures = () => {
  const phone = {
    quickOn: quick(true, true), quickData: quick(false, true), quickOff: quick(false, false),
    idle: appIdle(true, true), idleOff: appIdle(false, false), done: appDone(true, true), doneOff: appDone(false, false),
    lowBatt: lowBattF(),
  };
  const staar = stampTex('TABT', C.lose);
  return { phone, dialog: dialogF(), slip: slipF(), letter: letterF(), terms: termsF(), staar, glow: glowF(), tiles: tilesF() };
};
