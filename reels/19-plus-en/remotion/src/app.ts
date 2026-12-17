/* The phone screen: a generic check-in app, drawn fresh on a canvas every frame from a small state object.
   Same look as the app in Reel 17 (dark teal, green swipe), so the Reels share one made-up app.
   Facts from decision 25-0323 that the screen shows: an icon for extra travellers on the front page, a red badge
   with the number chosen ("+1"), a green button you swipe to check in, and the choice is reset at check-out.
   Everything else (layout, colours, wording) is ours and imitates no real app. */
import * as THREE from 'three';
import { C } from './lib';

export type AppState = {
  mode: 'home' | 'in' | 'out';   // front page / checked in / just checked out
  clock: string;                 // status-bar time
  extra: number;                 // extra travellers chosen (0 or 1); drives the "+1" badge and the rows
  badge?: number;                // 0..1 scale of the badge (pop in / pop off); default = extra ? 1 : 0
  ghost?: number;                // 0..1: a dashed red ring where the badge should be (the "missing +1")
  knob?: number;                 // 0..1 position of the swipe knob
  sheet?: number;                // 0..1 the "Ekstra rejsende" sheet sliding up
  sheetCount?: number;           // the number shown in the sheet
  tap?: { x: number; y: number; k: number } | null;   // a touch ripple (canvas px), k 0..1
  inWhen?: string;               // "kl. 10.22" on the checked-in screen
  dim?: number;                  // 0..1 darken (flash-back look is done in the 3D grade, not here)
};

const W = 460, H = 1000, F = 'Archivo';
export const APP = { W, H, icon: { x: 230, y: 590, r: 76 }, badge: { x: 292, y: 528, r: 40 }, knobY: 860 };
type Ctx = CanvasRenderingContext2D;
const text = (c: Ctx, s: string, x: number, y: number, size: number, weight = 800, color = '#fff', align: CanvasTextAlign = 'left', spacing = 0) => {
  c.font = `${weight} ${size}px ${F}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic';
  (c as any).letterSpacing = `${spacing}px`; c.fillText(s, x, y); (c as any).letterSpacing = '0px';
};
const rr = (c: Ctx, x: number, y: number, w: number, h: number, r: number) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
/* a little person pictogram */
const person = (c: Ctx, x: number, y: number, s: number, col: string) => {
  c.fillStyle = col; c.beginPath(); c.arc(x, y - s * 0.55, s * 0.32, 0, 7); c.fill();
  c.beginPath(); c.ellipse(x, y + s * 0.32, s * 0.55, s * 0.42, 0, Math.PI, 0); c.fill();
};
export const BG = '#12313b', BG_IN = '#0c2219';

export const drawApp = (c: Ctx, s: AppState) => {
  const { icon, badge } = APP;
  const inn = s.mode === 'in';
  c.fillStyle = inn ? BG_IN : BG; c.fillRect(0, 0, W, H);
  /* status bar */
  text(c, s.clock, 36, 62, 34, 700, '#dff3f6'); c.fillStyle = '#dff3f6'; rr(c, 372, 36, 52, 26, 7); c.fill();

  if (inn) {
    /* checked in: big green tick, who is on the check-in */
    c.fillStyle = '#1f9a5c'; c.beginPath(); c.arc(230, 250, 104, 0, 7); c.fill();
    c.strokeStyle = '#fff'; c.lineWidth = 24; c.lineCap = 'round'; c.lineJoin = 'round';
    c.beginPath(); c.moveTo(182, 254); c.lineTo(216, 290); c.lineTo(282, 214); c.stroke();
    text(c, 'Checket ind', 230, 448, 64, 900, '#ffffff', 'center');
    if (s.inWhen) text(c, s.inWhen, 230, 506, 40, 700, '#8fe0b4', 'center');
    /* the rows: who is covered */
    c.fillStyle = '#123a2a'; rr(c, 40, 556, 380, 96, 22); c.fill();
    person(c, 96, 610, 40, '#dff3f6'); text(c, '1 voksen', 140, 618, 40, 800, '#ffffff');
    if (s.extra > 0) {
      c.fillStyle = '#123a2a'; rr(c, 40, 666, 380, 96, 22); c.fill();
      person(c, 96, 720, 40, '#dff3f6'); text(c, '+1 voksen', 140, 728, 40, 800, '#ffffff');
    }
  } else {
    text(c, s.mode === 'out' ? 'Checket ud' : 'Check ind', 50, 210, s.mode === 'out' ? 62 : 70, 900, '#ffffff');
    text(c, 'Metro', 50, 268, 40, 600, '#8fb4bb');
    /* the traveller row, and under it the round button for extra travellers */
    c.fillStyle = '#0a1f27'; rr(c, 40, 318, 380, 110, 26); c.fill();
    person(c, 102, 378, 44, '#dff3f6');
    text(c, '1 voksen', 150, 388, 42, 800, '#ffffff');
    c.fillStyle = '#1d4a57'; c.beginPath(); c.arc(icon.x, icon.y, icon.r, 0, 7); c.fill();
    person(c, icon.x - 10, icon.y + 10, 52, '#dff3f6');
    c.strokeStyle = '#dff3f6'; c.lineWidth = 8; c.lineCap = 'round';
    c.beginPath(); c.moveTo(icon.x + 24, icon.y - 22); c.lineTo(icon.x + 50, icon.y - 22); c.moveTo(icon.x + 37, icon.y - 35); c.lineTo(icon.x + 37, icon.y - 9); c.stroke();
    text(c, 'Medrejsende', 230, 712, 32, 700, '#8fb4bb', 'center');
    /* the missing badge: a dashed red ring */
    const g = s.ghost ?? 0;
    if (g > 0) {
      c.save(); c.globalAlpha = g; c.strokeStyle = C.lose; c.lineWidth = 7; c.setLineDash([12, 10]);
      c.beginPath(); c.arc(badge.x, badge.y, badge.r + 4, 0, 7); c.stroke(); c.restore();
    }
    /* the swipe track and knob */
    const k = s.knob ?? 0;
    c.fillStyle = '#0a1f27'; rr(c, 40, APP.knobY - 62, 380, 124, 62); c.fill();
    c.save(); c.globalAlpha = 1 - k; text(c, s.mode === 'out' ? 'Swipe' : 'Swipe', 262, APP.knobY + 16, 46, 700, '#6f979f', 'center'); c.restore();
    const kx = 102 + k * 256;
    c.fillStyle = 'rgba(53,194,122,.28)'; rr(c, 40, APP.knobY - 62, kx - 40 + 62, 124, 62); c.fill();
    c.fillStyle = '#35c27a'; c.beginPath(); c.arc(kx, APP.knobY, 52, 0, 7); c.fill();
    c.strokeStyle = '#0c2219'; c.lineWidth = 8; c.lineCap = 'round'; c.lineJoin = 'round';
    c.beginPath(); c.moveTo(kx - 8, APP.knobY - 16); c.lineTo(kx + 10, APP.knobY); c.lineTo(kx - 8, APP.knobY + 16); c.stroke();
  }
  /* the red "+1" badge, drawn on the icon (it can also be drawn as its own 3D decal when it must fly off) */
  const b = s.badge ?? (s.extra > 0 ? 1 : 0);
  if (!inn && b > 0.001) drawBadge(c, badge.x, badge.y, badge.r * b);

  /* the sheet for extra travellers */
  const sh = s.sheet ?? 0;
  if (sh > 0) {
    c.fillStyle = `rgba(0,0,0,${0.45 * sh})`; c.fillRect(0, 0, W, H);
    const y0 = H - 560 * sh;
    c.fillStyle = '#eef3f2'; rr(c, 0, y0, W, 600, 34); c.fill();
    c.fillStyle = '#b9c6c8'; rr(c, 200, y0 + 18, 60, 8, 4); c.fill();
    text(c, 'Ekstra rejsende', 40, y0 + 96, 44, 900, C.ink);
    const rows: [string, number][] = [['Voksne', s.sheetCount ?? 0], ['Børn', 0], ['Hunde', 0]];
    rows.forEach(([name, n], i) => {
      const y = y0 + 180 + i * 104;
      text(c, name, 40, y + 14, 38, 700, C.ink);
      c.strokeStyle = '#7d8c90'; c.lineWidth = 4; c.beginPath(); c.arc(290, y, 30, 0, 7); c.stroke();
      c.fillStyle = '#7d8c90'; c.fillRect(276, y - 2, 28, 5);
      text(c, String(n), 352, y + 15, 44, 900, n > 0 ? C.lose : C.ink, 'center');
      c.fillStyle = '#1f9a5c'; c.beginPath(); c.arc(414, y, 30, 0, 7); c.fill();
      c.fillStyle = '#fff'; c.fillRect(400, y - 2, 28, 5); c.fillRect(412, y - 14, 5, 28);
    });
  }
  /* touch ripple */
  if (s.tap && s.tap.k > 0 && s.tap.k < 1) {
    const k = s.tap.k;
    c.save(); c.globalAlpha = (1 - k) * 0.7; c.fillStyle = '#ffffff';
    c.beginPath(); c.arc(s.tap.x, s.tap.y, 20 + k * 60, 0, 7); c.fill(); c.restore();
  }
  if (s.dim) { c.fillStyle = `rgba(0,0,0,${s.dim})`; c.fillRect(0, 0, W, H); }
};

export const drawBadge = (c: Ctx, x: number, y: number, r: number) => {
  c.fillStyle = C.lose; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill();
  c.strokeStyle = '#12313b'; c.lineWidth = r * 0.16; c.stroke();
  text(c, '+1', x, y + r * 0.36, r * 1.0, 900, '#ffffff', 'center', -1);
};

/* one live texture per phone on screen: redraw it with a new state each frame */
export const makeLiveScreen = () => {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const ctx = cv.getContext('2d')!;
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  let last = '';
  return {
    tex,
    draw: (s: AppState) => { const key = JSON.stringify(s); if (key === last) return tex; last = key; drawApp(ctx, s); tex.needsUpdate = true; return tex; },
  };
};

/* the badge alone, for the 3D decal that pops off the phone */
export const makeBadgeTex = () => {
  const cv = document.createElement('canvas'); cv.width = 128; cv.height = 128;
  const c = cv.getContext('2d')!; drawBadge(c, 64, 64, 58);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
};
