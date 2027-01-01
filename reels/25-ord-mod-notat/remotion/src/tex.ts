/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: the reminder, the note, the scanner, the letter and the clock are code, so a wording change is one
   line and a re-render. Nothing here imitates a company's real letter, device, logo or colours (house rule).
   Every readable word on a prop is checked against decision 25-0462 (see README.md, "Words on props"). */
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
const greek = (c: Ctx, x: number, y: number, widths: number[], h = 14, gap = 30, color = '#c9c4b8') => { c.fillStyle = color; widths.forEach((w, i) => { rr(c, x, y + i * gap, w, h, h / 2); c.fill(); }); };
const paper = (c: Ctx, w: number, h: number, tint = C.paper) => {
  c.fillStyle = tint; c.fillRect(0, 0, w, h);
  const g = c.createLinearGradient(0, 0, w, h); g.addColorStop(0, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(120,100,70,.10)');
  c.fillStyle = g; c.fillRect(0, 0, w, h);
};

export type Tex = ReturnType<typeof makeTextures>;
export const makeTextures = () => {
  /* the reminder in her digital post (sent 3 Oct 2025): 750 kr. + 100 kr. rykkergebyr. Generic mail app, no logo.
     Drawn for the kit phone's screen (68 x 146 mm, so about 408 x 876). */
  const reminder = make(816, 1752, (c) => {
    c.fillStyle = '#f3f1ec'; c.fillRect(0, 0, 816, 1752);
    c.fillStyle = '#1d2733'; c.fillRect(0, 0, 816, 250);
    text(c, 'Digital post', 60, 170, 64, 800, '#ffffff');
    text(c, '3. okt. 2025', 60, 340, 40, 600, '#6a7480');
    text(c, 'Fra: DSB', 60, 410, 48, 800, C.ink);
    text(c, 'Rykker', 60, 540, 104, 900, C.ink);
    text(c, 'Kontrolafgift', 60, 640, 64, 800, C.ink);
    c.fillStyle = '#d9d5cb'; c.fillRect(60, 700, 696, 4);
    text(c, 'Kontrolafgift', 60, 820, 52, 700, '#3d4855');
    text(c, '750,00 kr.', 756, 820, 56, 800, C.ink, 'right');
    text(c, 'Rykkergebyr', 60, 930, 52, 700, '#3d4855');
    text(c, '100,00 kr.', 756, 930, 56, 800, C.ink, 'right');
    c.fillStyle = C.ink; c.fillRect(60, 990, 696, 6);
    text(c, 'I alt', 60, 1120, 64, 800, C.ink);
    text(c, '850,00 kr.', 756, 1124, 96, 900, C.lose, 'right', -2);
    greek(c, 60, 1250, [640, 600, 680, 420], 22, 52, '#d6d2c7');
  });
  /* the conductor's note on her handheld: only the header and the real time (27-08-2025 16:44:13). The words of
     the note are not shown: they are her account of the passenger, and the Reel tells them in its own plain line. */
  const note = make(600, 860, (c) => {
    c.fillStyle = '#0d1a20'; c.fillRect(0, 0, 600, 860);
    c.fillStyle = '#183039'; c.fillRect(0, 0, 600, 120);
    text(c, 'NOTAT', 40, 84, 60, 900, '#e8f4f6', 'left', 6);
    text(c, '27-08-2025', 40, 210, 52, 800, '#ffffff');
    text(c, 'kl. 16:44', 40, 300, 92, 900, C.signal, 'left', -1);
    greek(c, 40, 380, [520, 470, 500, 380, 510, 450, 300], 22, 52, '#3b5560');
    greek(c, 40, 760, [420], 22, 0, '#3b5560');
  });
  /* the same handheld at the check (back-office data: no check-in before the check at 16:37) */
  const scan = make(600, 860, (c) => {
    c.fillStyle = '#1a0b0b'; c.fillRect(0, 0, 600, 860);
    c.strokeStyle = C.lose; c.lineWidth = 26; c.lineCap = 'round';
    c.beginPath(); c.moveTo(210, 170); c.lineTo(390, 350); c.moveTo(390, 170); c.lineTo(210, 350); c.stroke();
    text(c, 'IKKE', 300, 520, 110, 900, '#ffffff', 'center', 4);
    text(c, 'CHECKET IND', 300, 630, 72, 900, '#ffffff', 'center', 2);
    text(c, 'kl. 16:37', 300, 760, 56, 800, '#ff9a8e', 'center');
  });
  /* the same handheld before any check (whistle and boarding): an empty waiting screen, no words and no result.
     It said IKKE CHECKET IND from the first shot, minutes before anyone had checked her (found 1 Jan 2027). */
  const idle = make(600, 860, (c) => {
    c.fillStyle = '#0d1a20'; c.fillRect(0, 0, 600, 860);
    c.fillStyle = '#183039'; c.fillRect(0, 0, 600, 120);
    c.strokeStyle = '#4d7380'; c.lineWidth = 18; c.lineCap = 'round'; rr(c, 130, 330, 340, 220, 28); c.stroke();
    greek(c, 180, 470, [150], 20, 0, '#4d7380');
    greek(c, 200, 680, [200], 22, 0, '#3b5560');
  });
  /* her complaint to Ankenævnet: one readable heading, the rest placeholder bars */
  const letter = make(700, 900, (c) => {
    paper(c, 700, 900, '#f7f4ec');
    text(c, 'Klage over', 56, 120, 64, 900);
    text(c, 'kontrolafgift', 56, 196, 64, 900);
    text(c, 'DSB · Haslev – Næstved · 27.08.2025', 56, 262, 30, 700, '#55606d');
    greek(c, 56, 316, [560, 588, 540, 572, 380], 16, 40, '#cfcabd');
    greek(c, 56, 546, [588, 520, 566, 300], 16, 40, '#cfcabd');
    greek(c, 56, 746, [588, 410], 16, 40, '#cfcabd');
  });
  /* a plain card: no logo, no name, no Rejsekort look (Mads 17 Dec 2026) */
  const card = make(428, 270, (c) => {
    const g = c.createLinearGradient(0, 0, 428, 270); g.addColorStop(0, '#e4e0d7'); g.addColorStop(1, '#c9c4b9');
    c.fillStyle = g; rr(c, 0, 0, 428, 270, 26); c.fill();
    greek(c, 44, 196, [210, 140], 14, 28, 'rgba(40,48,64,.25)');
    c.fillStyle = 'rgba(255,255,255,.12)'; c.beginPath(); c.arc(360, 60, 120, 0, Math.PI * 2); c.fill();
  });
  /* the clock face for "skrevet minutter efter" */
  const dial = make(1024, 1024, (c) => {
    c.clearRect(0, 0, 1024, 1024);
    c.fillStyle = '#f4f0e6'; c.beginPath(); c.arc(512, 512, 500, 0, Math.PI * 2); c.fill();
    c.strokeStyle = '#141c24'; c.lineWidth = 22; c.beginPath(); c.arc(512, 512, 486, 0, Math.PI * 2); c.stroke();
    for (let i = 0; i < 60; i++) {
      const a = (i / 60) * Math.PI * 2; const big = i % 5 === 0; const r0 = big ? 400 : 432, r1 = 462;
      c.strokeStyle = big ? '#141c24' : '#7d858c'; c.lineWidth = big ? 14 : 5;
      c.beginPath(); c.moveTo(512 + Math.sin(a) * r0, 512 - Math.cos(a) * r0); c.lineTo(512 + Math.sin(a) * r1, 512 - Math.cos(a) * r1); c.stroke();
    }
    [12, 3, 6, 9].forEach((n, i) => { const a = (i / 4) * Math.PI * 2; text(c, String(n), 512 + Math.sin(a) * 320, 512 - Math.cos(a) * 320 + 40, 116, 900, '#141c24', 'center'); });
  }, { alpha: true });
  /* the minutes between the check (16:37) and the note (16:44): a wedge drawn on the dial */
  const wedge = make(1024, 1024, (c) => {
    c.clearRect(0, 0, 1024, 1024);
    c.fillStyle = 'rgba(246,196,25,.55)'; c.beginPath(); c.moveTo(512, 512);
    c.arc(512, 512, 455, -Math.PI / 2 + (37 / 60) * Math.PI * 2, -Math.PI / 2 + (44 / 60) * Math.PI * 2); c.closePath(); c.fill();
  }, { alpha: true });
  /* soft light glow, used as a cheap bloom on every lamp */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  const skyDay = make(64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, '#3a77c4'); g.addColorStop(0.3, '#6aa3de'); g.addColorStop(0.46, '#b4d6ee'); g.addColorStop(0.52, '#eaeee6'); g.addColorStop(0.56, '#8e9a7a'); g.addColorStop(1, '#5f6a50');
    c.fillStyle = g; c.fillRect(0, 0, 64, 512);
  });
  /* the speech token on the scale: a white bubble with three dots */
  const bubble = make(512, 400, (c) => {
    c.clearRect(0, 0, 512, 400);
    c.fillStyle = '#ffffff'; rr(c, 16, 16, 480, 290, 90); c.fill();
    c.beginPath(); c.moveTo(130, 290); c.lineTo(100, 390); c.lineTo(210, 300); c.fill();
    c.fillStyle = C.you; [176, 256, 336].forEach((x) => { c.beginPath(); c.arc(x, 161, 30, 0, Math.PI * 2); c.fill(); });
  }, { alpha: true });
  return { reminder, note, scan, idle, letter, card, dial, wedge, glow, skyDay, bubble };
};
