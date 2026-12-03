/* Every piece of text inside the 3D picture is drawn here, on a 2D canvas, and used as a texture.
   No image files: the slip, the cards, the phone screens, the letters and the stamp are code, so a wording change is
   one line and a re-render. Nothing imitates a company's real slip, card, app, logo or colours (house rule).
   Props are claims too: every readable word below is either in decision 25-0413 or a plain label (see README). */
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
/* text that measures itself and shrinks to fit maxW (lesson from Reel 16: FASTHOLDT was cut to ASTHOLD) */
const text = (c: Ctx, s: string, x: number, y: number, size: number, weight = 800, color = C.ink, align: CanvasTextAlign = 'left', spacing = 0, maxW = 0) => {
  (c as any).letterSpacing = `${spacing}px`;
  c.font = `${weight} ${size}px ${F}`;
  if (maxW) while (c.measureText(s).width > maxW && size > 10) { size -= 2; c.font = `${weight} ${size}px ${F}`; }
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
const chip = (c: Ctx, x: number, y: number) => {   // a contact chip on a plastic card
  const g = c.createLinearGradient(x, y, x + 120, y + 92); g.addColorStop(0, '#f3dc8e'); g.addColorStop(1, '#b8954a');
  c.fillStyle = g; rr(c, x, y, 120, 92, 14); c.fill();
  c.strokeStyle = 'rgba(90,64,20,.55)'; c.lineWidth = 3;
  c.beginPath(); c.moveTo(x + 40, y); c.lineTo(x + 40, y + 92); c.moveTo(x + 80, y); c.lineTo(x + 80, y + 92); c.moveTo(x, y + 46); c.lineTo(x + 120, y + 46); c.stroke();
};
const check = (c: Ctx, x: number, y: number, s: number, col: string, lw: number) => {
  c.strokeStyle = col; c.lineWidth = lw; c.lineCap = 'round'; c.lineJoin = 'round';
  c.beginPath(); c.moveTo(x - s * 0.5, y); c.lineTo(x - s * 0.12, y + s * 0.38); c.lineTo(x + s * 0.55, y - s * 0.4); c.stroke();
};

export type Tex = ReturnType<typeof makeTextures>;
export const makeTextures = () => {
  /* the two travel cards, credit-card shaped (856 x 540 = 85.6 x 54 mm). Plain designs, no real card's artwork.
     The blue one is the one she meant to use ("mit blå rejsekort"); the other is her youth card, not renewed for July. */
  const blueCard = make(856, 540, (c) => {
    const g = c.createLinearGradient(0, 0, 856, 540); g.addColorStop(0, '#2d6fd6'); g.addColorStop(1, '#173f8a');
    c.fillStyle = g; c.fillRect(0, 0, 856, 540);
    c.fillStyle = 'rgba(255,255,255,.08)'; c.beginPath(); c.arc(760, -40, 360, 0, Math.PI * 2); c.fill();
    text(c, 'Rejsekort', 60, 128, 92, 800, '#ffffff', 'left', -1);
    chip(c, 64, 228);
    greek(c, 60, 430, [300], 22, 0, 'rgba(255,255,255,.55)');
    greek(c, 60, 474, [190], 16, 0, 'rgba(255,255,255,.35)');
  });
  const youthCard = make(856, 540, (c) => {
    const g = c.createLinearGradient(0, 0, 856, 540); g.addColorStop(0, '#3a3f48'); g.addColorStop(1, '#22262c');
    c.fillStyle = g; c.fillRect(0, 0, 856, 540);
    c.fillStyle = '#e8a33a'; c.fillRect(0, 0, 18, 540);
    text(c, 'Ungdomskort', 66, 128, 86, 800, '#f2f2ee', 'left', -1, 720);
    chip(c, 70, 228);
    greek(c, 66, 430, [280], 22, 0, 'rgba(255,255,255,.45)');
    greek(c, 66, 474, [170], 16, 0, 'rgba(255,255,255,.28)');
  });
  /* the fine slip: generic, says DSB in plain text only, date from the decision */
  const slip = make(600, 840, (c) => {
    paper(c, 600, 840);
    text(c, 'KONTROLAFGIFT', 44, 104, 58, 900, C.ink, 'left', 2.5, 512);
    c.fillStyle = C.ink; c.fillRect(44, 128, 512, 7);
    text(c, 'Årsag', 44, 204, 32, 600, '#55606d');
    text(c, 'Ingen gyldig billet', 44, 252, 40, 800, C.lose);
    dotted(c, 44, 556, 302);
    text(c, 'DSB · 22. juli 2025', 44, 362, 32, 600, '#55606d');
    dotted(c, 44, 556, 402);
    text(c, 'BELØB', 44, 478, 34, 700, '#55606d', 'left', 4);
    text(c, '750 kr.', 40, 640, 168, 900, C.ink, 'left', -6, 520);
    greek(c, 44, 716, [420, 300], 14, 34);
  });
  /* phone screens (408 x 876). A generic ticket app: the trip is filled in, no ticket yet / ticket received.
     No price: the decision has only her own estimate. */
  const appBase = (c: Ctx) => {
    c.fillStyle = '#f4f6f8'; c.fillRect(0, 0, 408, 876);
    c.fillStyle = '#1d2733'; c.fillRect(0, 0, 408, 150);
    text(c, '9:41', 30, 44, 24, 700, '#cfd6de');
    text(c, 'Billetter', 30, 118, 44, 800, '#ffffff');
    const row = (y: number, label: string, val: string) => {
      c.fillStyle = '#ffffff'; rr(c, 24, y, 360, 104, 16); c.fill();
      text(c, label, 46, y + 38, 22, 600, '#7a8794');
      text(c, val, 46, y + 82, 36, 800, '#1d2733', 'left', 0, 316);
    };
    row(184, 'Fra', 'Aalborg St.'); row(304, 'Til', 'Hobro St.');
  };
  const appBuy = make(408, 876, (c) => {
    appBase(c);
    c.fillStyle = '#ffffff'; rr(c, 24, 424, 360, 104, 16); c.fill();
    text(c, 'Billettype', 46, 462, 22, 600, '#7a8794');
    text(c, 'Vælg ...', 46, 506, 36, 800, '#b3bcc6');
    c.fillStyle = '#c9d1d9'; rr(c, 24, 700, 360, 104, 52); c.fill();
    text(c, 'Køb billet', 204, 766, 38, 800, '#ffffff', 'center');
  });
  const appOk = make(408, 876, (c) => {
    appBase(c);
    c.fillStyle = '#e3f6ea'; rr(c, 24, 424, 360, 380, 22); c.fill();
    c.fillStyle = C.win; c.beginPath(); c.arc(204, 548, 74, 0, Math.PI * 2); c.fill();
    check(c, 204, 548, 84, '#ffffff', 16);
    text(c, 'Billet modtaget', 204, 690, 40, 800, '#14532f', 'center', 0, 330);
    text(c, 'Gyldig nu', 204, 744, 30, 700, '#2f7a4c', 'center');
  });
  /* letters on the dark desk: her complaint (placeholder bars) and DSB's two answers (dates from the decision).
     The second answer set a 10-day payment deadline (decision p.3). */
  const complaint = make(700, 900, (c) => {
    paper(c, 700, 900, '#f7f4ec');
    text(c, 'Klage over', 56, 120, 60, 900);
    text(c, 'kontrolafgift', 56, 190, 60, 900, C.ink, 'left', 0, 588);
    greek(c, 56, 250, [560, 588, 540, 572, 380], 16, 40, '#cfcabd');
    greek(c, 56, 480, [588, 520, 566, 300], 16, 40, '#cfcabd');
  });
  const reply = (date: string, deadline: boolean) => make(700, 900, (c) => {
    paper(c, 700, 900, '#ffffff');
    text(c, 'Svar fra DSB', 56, 104, 40, 700, '#55606d');
    text(c, date, 644, 104, 34, 600, '#7a8794', 'right');
    c.fillStyle = '#e4e0d6'; c.fillRect(56, 130, 588, 4);
    text(c, 'Fastholdt', 56, 260, 104, 900, C.lose, 'left', -2, 588);
    greek(c, 56, 320, [560, 588, 520, 410], 16, 40, '#d6d2c6');
    if (deadline) {
      c.fillStyle = '#fff2c9'; rr(c, 50, 520, 600, 120, 16); c.fill();
      text(c, 'Betalingsfrist', 80, 572, 34, 700, '#6b5310');
      text(c, '10 dage', 80, 624, 48, 900, '#3a2c05');
    }
    greek(c, 56, deadline ? 690 : 540, [520, 380], 16, 40, '#d6d2c6');
  });
  const reply1 = reply('6. aug. 2025', false);
  const reply2 = reply('3. sep. 2025', true);
  const reminder = (date: string) => make(700, 500, (c) => {
    paper(c, 700, 500, '#fff8ec');
    c.fillStyle = C.lose; c.fillRect(0, 0, 700, 22);
    text(c, 'RYKKER', 56, 120, 70, 900, C.lose, 'left', 6);
    text(c, date, 644, 112, 34, 600, '#7a8794', 'right');
    dotted(c, 56, 644, 170);
    text(c, 'Rykkergebyr', 56, 250, 38, 700, '#55606d');
    text(c, '100 kr.', 644, 260, 76, 900, C.ink, 'right', -2);
    greek(c, 56, 330, [560, 440], 16, 40, '#d6d2c6');
  });
  const rem1 = reminder('18. sep. 2025');
  const rem2 = reminder('2. okt. 2025');
  const stampTex = (label: string, col: string) => make(760, 250, (c) => {
    c.clearRect(0, 0, 760, 250);
    c.strokeStyle = col; c.lineWidth = 18; rr(c, 14, 14, 732, 222, 30); c.stroke();
    let size = 132; (c as any).letterSpacing = '6px';
    for (; size > 60; size -= 2) { c.font = `900 ${size}px ${F}`; if (c.measureText(label).width <= 650) break; }
    (c as any).letterSpacing = '0px';
    text(c, label, 380, 125 + size * 0.36, size, 900, col, 'center', 6);
    c.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < 46; i++) { const x = (Math.sin(i * 91.7) * 0.5 + 0.5) * 760, y = (Math.sin(i * 37.3) * 0.5 + 0.5) * 250; c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y, 30 + (i % 5) * 16, 3); }
  }, { alpha: true });
  const fastholdt = stampTex('FASTHOLDT', C.lose);
  /* ticket machine on the platform */
  const scr = (draw: (c: Ctx) => void) => make(640, 480, (c) => { c.fillStyle = '#081a20'; c.fillRect(0, 0, 640, 480); draw(c); });
  const screenIdle = scr((c) => {
    text(c, 'Køb billet', 320, 220, 84, 900, '#dff3f6', 'center');
    text(c, 'Tryk for at starte', 320, 300, 40, 600, '#8fb4bb', 'center');
  });
  const screenBusy = scr((c) => {
    text(c, 'Vælg billet', 40, 90, 50, 800, '#dff3f6');
    for (let i = 0; i < 3; i++) { c.fillStyle = '#12303a'; rr(c, 40, 130 + i * 104, 560, 84, 14); c.fill(); greek(c, 70, 162 + i * 104, [220 + i * 40], 18, 0, '#4f7882'); }
  });
  const sign = make(512, 128, (c) => { c.fillStyle = '#0d1a1f'; c.fillRect(0, 0, 512, 128); text(c, 'BILLETTER', 256, 90, 76, 900, '#fff7e6', 'center', 8); });
  /* soft light glow, used as a cheap bloom on every lamp */
  const glow = make(256, 256, (c) => {
    c.clearRect(0, 0, 256, 256);
    const g = c.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 256, 256);
  }, { alpha: true });
  /* home: a wood grain for the desk, a calm wall, the sky seen through the window */
  const wood = make(1024, 512, (c) => {
    c.fillStyle = '#cfae86'; c.fillRect(0, 0, 1024, 512);
    for (let i = 0; i < 90; i++) {
      const y = (Math.sin(i * 12.9898) * 0.5 + 0.5) * 512; const a = 0.04 + (i % 7) * 0.012;
      c.strokeStyle = i % 3 ? `rgba(92,58,30,${a})` : `rgba(255,236,205,${a})`; c.lineWidth = 2 + (i % 4) * 2;
      c.beginPath(); c.moveTo(0, y); for (let x = 0; x <= 1024; x += 64) c.lineTo(x, y + Math.sin(x * 0.006 + i) * 9); c.stroke();
    }
  });
  wood.wrapS = wood.wrapT = THREE.RepeatWrapping;
  const sky = make(512, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512); g.addColorStop(0, '#7fb6ea'); g.addColorStop(0.7, '#d7ebf7'); g.addColorStop(1, '#eef3ea');
    c.fillStyle = g; c.fillRect(0, 0, 512, 512);
    c.fillStyle = 'rgba(255,255,255,.75)';
    for (const [x, y, r] of [[120, 150, 46], [170, 135, 58], [225, 152, 42], [380, 230, 34], [415, 218, 44], [455, 232, 30]]) { c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); }
    c.fillStyle = '#9db58a'; c.beginPath(); c.moveTo(0, 430); for (let x = 0; x <= 512; x += 32) c.lineTo(x, 410 + Math.sin(x * 0.03) * 16); c.lineTo(512, 512); c.lineTo(0, 512); c.fill();
  });
  /* the landscape that runs past the train windows: fields, hedges and sky */
  const fields = make(2048, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512); g.addColorStop(0, '#8fc2ee'); g.addColorStop(0.45, '#d9ecf6'); g.addColorStop(0.46, '#a9c77e'); g.addColorStop(1, '#7da35a');
    c.fillStyle = g; c.fillRect(0, 0, 2048, 512);
    for (let i = 0; i < 40; i++) { const x = (Math.sin(i * 78.233) * 0.5 + 0.5) * 2048; const h = 30 + (i % 5) * 14; c.fillStyle = i % 2 ? '#4f7a3c' : '#5d8a46'; c.beginPath(); c.ellipse(x, 236 - h * 0.3, 40 + (i % 3) * 30, h, 0, 0, Math.PI * 2); c.fill(); }
    for (let i = 0; i < 6; i++) { c.fillStyle = i % 2 ? 'rgba(214,190,96,.55)' : 'rgba(120,160,70,.4)'; c.fillRect(i * 360, 300 + (i % 3) * 30, 300, 40); }
  });
  fields.wrapS = THREE.RepeatWrapping;
  return { blueCard, youthCard, slip, appBuy, appOk, complaint, reply1, reply2, rem1, rem2, fastholdt, screenIdle, screenBusy, sign, glow, wood, sky, fields };
};
