/* Props and sets drawn in code, next to the Blender-built kit models (kit.tsx). Every text on a prop is drawn on a
   canvas here. Nothing imitates a real company's app, ticket, slip, logo or colours (house rule). */
import React from 'react';
import { TicketMachine } from './longform';
import * as THREE from 'three';
import { useCurrentFrame } from 'remotion';
import { C, clamp, lerp, rnd } from './lib';
import { Bus, DayLight, KitEnv, Person, Phone, Platform, RAIL, RailCar, Stop, Trainset, lineSign, stationSign, stopSign } from './kit';

export type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const F = 'Archivo';
type G = CanvasRenderingContext2D;
const txt = (g: G, s: string, x: number, y: number, size: number, weight = 800, color = C.ink, align: CanvasTextAlign = 'left', spacing = 0) => {
  g.font = `${weight} ${size}px ${F}`; g.fillStyle = color; g.textAlign = align; g.textBaseline = 'alphabetic';
  (g as any).letterSpacing = `${spacing}px`; g.fillText(s, x, y); (g as any).letterSpacing = '0px';
};
const rr = (g: G, x: number, y: number, w: number, h: number, r: number) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const bars = (g: G, x: number, y: number, widths: number[], h = 14, gap = 30, color = '#c9c4b8') => { g.fillStyle = color; widths.forEach((w, i) => { rr(g, x, y + i * gap, w, h, h / 2); g.fill(); }); };
const check = (g: G, x: number, y: number, s: number, color = C.win, w = 0.16) => { g.strokeStyle = color; g.lineWidth = s * w; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(x - s * 0.42, y); g.lineTo(x - s * 0.1, y + s * 0.32); g.lineTo(x + s * 0.46, y - s * 0.34); g.stroke(); };
const cross = (g: G, x: number, y: number, s: number, color = C.lose, w = 0.16) => { g.strokeStyle = color; g.lineWidth = s * w; g.lineCap = 'round'; g.beginPath(); g.moveTo(x - s * 0.36, y - s * 0.36); g.lineTo(x + s * 0.36, y + s * 0.36); g.moveTo(x + s * 0.36, y - s * 0.36); g.lineTo(x - s * 0.36, y + s * 0.36); g.stroke(); };
/* a block of squares that reads as a scannable code; it encodes nothing */
const code = (g: G, x: number, y: number, s: number, n = 11, color = '#142030') => { const c = s / n; g.fillStyle = color; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const corner = (i < 3 || i >= n - 3) && (j < 3 || j >= n - 3) && !(i >= n - 3 && j >= n - 3); if (corner || rnd(i * 31 + j * 7 + 3) > 0.5) g.fillRect(x + i * c, y + j * c, c * 0.92, c * 0.92); } };

/* ---------------------------------------------------------------- textures, made once and kept */
const cache = new Map<string, THREE.CanvasTexture>();
export const tex = (key: string, w: number, h: number, draw: (g: G) => void, alpha = false) => {
  let t = cache.get(key);
  if (!t) {
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const g = cv.getContext('2d')!;
    if (!alpha) { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); }
    draw(g); t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; cache.set(key, t);
  }
  return t;
};
const paper = (g: G, w: number, h: number, tint = C.paper) => {
  g.fillStyle = tint; g.fillRect(0, 0, w, h);
  const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(120,100,70,.10)'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
};
export const T = {
  /* the fine slip: generic. "Kontrolafgift" is what the fine is called in Danish */
  slip: (amount: string, where: string) => tex(`slip${amount}${where}`, 600, 840, (g) => {
    paper(g, 600, 840);
    txt(g, 'FINE', 44, 112, 84, 900, C.ink, 'left', 4); txt(g, 'kontrolafgift', 556, 108, 32, 600, '#55606d', 'right');
    g.fillStyle = C.ink; g.fillRect(44, 136, 512, 7);
    txt(g, 'Reason', 44, 208, 32, 600, '#55606d'); txt(g, 'No valid ticket', 44, 256, 42, 800, C.lose);
    g.strokeStyle = '#9aa3ad'; g.lineWidth = 3; g.setLineDash([4, 9]); g.beginPath(); g.moveTo(44, 304); g.lineTo(556, 304); g.stroke(); g.setLineDash([]);
    txt(g, where, 44, 366, 36, 700, '#55606d');
    txt(g, 'AMOUNT', 44, 478, 34, 700, '#55606d', 'left', 4);
    let size = 168; g.font = `900 ${size}px ${F}`; while (g.measureText(amount).width > 520 && size > 60) { size -= 4; g.font = `900 ${size}px ${F}`; }
    txt(g, amount, 40, 640, size, 900, C.ink, 'left', -4);
    bars(g, 44, 716, [420, 300], 14, 34);
  }),
  ticket: () => tex('ticket', 720, 400, (g) => {
    paper(g, 720, 400, '#fbf8f0'); g.fillStyle = '#17323a'; g.fillRect(0, 0, 720, 70);
    txt(g, 'SINGLE TICKET', 36, 50, 34, 800, '#eaf6f8', 'left', 5);
    txt(g, '1 ADULT', 34, 232, 138, 900, C.ink, 'left', -4);
    bars(g, 36, 300, [300], 16, 0); txt(g, 'Valid for 1 person', 684, 350, 30, 600, '#55606d', 'right');
  }),
  letter: (head: string) => tex(`letter${head}`, 700, 900, (g) => {
    paper(g, 700, 900, '#f7f4ec'); txt(g, head, 56, 130, 64, 900);
    bars(g, 56, 200, [560, 588, 540, 572, 380], 16, 40, '#cfcabd'); bars(g, 56, 440, [588, 520, 566, 300], 16, 40, '#cfcabd'); bars(g, 56, 660, [500, 420], 16, 40, '#cfcabd');
  }),
  envelope: (label: string) => tex(`env${label}`, 800, 520, (g) => {
    paper(g, 800, 520, '#efe9da'); g.strokeStyle = 'rgba(120,100,70,.35)'; g.lineWidth = 4; g.beginPath(); g.moveTo(0, 0); g.lineTo(400, 250); g.lineTo(800, 0); g.stroke();
    g.fillStyle = '#fff'; rr(g, 90, 300, 400, 150, 10); g.fill(); bars(g, 116, 330, [300, 240, 180], 16, 36, '#b9b3a4');
    txt(g, label, 400, 240, 62, 900, C.lose, 'center', 2);
  }),
  card: (title: string, color: string, sub = '') => tex(`card${title}${sub}`, 800, 500, (g) => {
    g.fillStyle = color; g.fillRect(0, 0, 800, 500); const gr = g.createLinearGradient(0, 0, 800, 500); gr.addColorStop(0, 'rgba(255,255,255,.22)'); gr.addColorStop(1, 'rgba(0,0,0,.18)'); g.fillStyle = gr; g.fillRect(0, 0, 800, 500);
    txt(g, title, 50, 150, 92, 900, '#fff', 'left', 2); if (sub) txt(g, sub, 50, 220, 40, 650, 'rgba(255,255,255,.85)');
    bars(g, 50, 380, [300, 200], 20, 44, 'rgba(255,255,255,.5)');
  }),
  id: () => tex('id', 800, 500, (g) => {
    g.fillStyle = '#e9eef2'; g.fillRect(0, 0, 800, 500); g.fillStyle = '#2a4f7a'; g.fillRect(0, 0, 800, 96); txt(g, 'ID', 44, 72, 64, 900, '#fff', 'left', 6);
    g.fillStyle = '#b8c4cf'; rr(g, 50, 140, 240, 300, 16); g.fill(); g.fillStyle = '#8796a5'; g.beginPath(); g.arc(170, 250, 62, 0, Math.PI * 2); g.fill(); g.beginPath(); g.ellipse(170, 420, 104, 90, 0, Math.PI, 0); g.fill();
    bars(g, 340, 170, [360, 300, 380, 220], 22, 62, '#9aa9b8');
  }),
  receipt: () => tex('receipt', 420, 760, (g) => {
    paper(g, 420, 760, '#ffffff'); txt(g, 'RECEIPT', 210, 96, 54, 900, C.ink, 'center', 4);
    bars(g, 50, 150, [320, 250, 300, 200, 280], 16, 52, '#cfcabd'); g.fillStyle = C.ink; g.fillRect(50, 440, 320, 5); bars(g, 50, 480, [160], 22, 0, '#8d8778'); bars(g, 250, 480, [120], 22, 0, '#8d8778');
    check(g, 210, 640, 120, C.win, 0.14);
  }),
  printhome: () => tex('printhome', 700, 900, (g) => {
    paper(g, 700, 900, '#ffffff'); txt(g, 'PRINT-AT-HOME', 56, 110, 56, 900); txt(g, 'TICKET', 56, 176, 56, 900);
    code(g, 56, 240, 300); bars(g, 400, 260, [240, 200, 220, 160], 18, 56, '#cfcabd'); bars(g, 56, 620, [588, 520, 566], 16, 44, '#cfcabd');
  }),
  copy: () => tex('copy', 700, 900, (g) => {
    paper(g, 700, 900, '#e4e4e4'); g.fillStyle = '#bdbdbd'; rr(g, 110, 200, 480, 280, 14); g.fill(); txt(g, 'TICKET', 350, 372, 96, 900, '#8c8c8c', 'center');
    txt(g, 'COPY', 350, 640, 120, 900, '#a0a0a0', 'center', 10); for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(0,0,0,${rnd(i) * 0.08})`; g.fillRect(rnd(i + 5) * 700, rnd(i + 9) * 900, 3, 3); }
  }),
  plaque: () => tex('plaque', 1200, 420, (g) => {
    g.fillStyle = '#16212b'; g.fillRect(0, 0, 1200, 420); g.strokeStyle = '#6f8596'; g.lineWidth = 8; rr(g, 16, 16, 1168, 388, 22); g.stroke();
    txt(g, 'Danish Debt Collection Agency', 600, 190, 76, 850, '#eef4f8', 'center'); txt(g, 'Gældsstyrelsen', 600, 300, 64, 650, '#9fb3c2', 'center');
  }),
  stamp: (label: string, col: string) => tex(`stamp${label}${col}`, 900, 260, (g) => {
    g.clearRect(0, 0, 900, 260); g.strokeStyle = col; g.lineWidth = 18; rr(g, 14, 14, 872, 232, 30); g.stroke();
    let size = 140; (g as any).letterSpacing = '6px'; for (; size > 50; size -= 2) { g.font = `900 ${size}px ${F}`; if (g.measureText(label).width <= 790) break; } (g as any).letterSpacing = '0px';
    txt(g, label, 450, 130 + size * 0.36, size, 900, col, 'center', 6);
    g.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 46; i++) { g.fillStyle = 'rgba(0,0,0,.55)'; g.fillRect((Math.sin(i * 91.7) * 0.5 + 0.5) * 900, (Math.sin(i * 37.3) * 0.5 + 0.5) * 260, 30 + (i % 5) * 16, 3); }
  }, true),
  pip: (n: string, col = C.signal) => tex(`pip${n}${col}`, 200, 200, (g) => { g.clearRect(0, 0, 200, 200); g.fillStyle = col; g.beginPath(); g.arc(100, 100, 94, 0, Math.PI * 2); g.fill(); txt(g, n, 100, 146, 132, 900, '#161003', 'center'); }, true),
  mark: (ok: boolean) => tex(`mark${ok}`, 200, 200, (g) => { g.clearRect(0, 0, 200, 200); g.fillStyle = ok ? '#123524' : '#3a1512'; g.beginPath(); g.arc(100, 100, 96, 0, Math.PI * 2); g.fill(); (ok ? check : cross)(g, 100, 100, 130); }, true),
  glow: () => tex('glow', 256, 256, (g) => { g.clearRect(0, 0, 256, 256); const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,.45)'); gr.addColorStop(0.6, 'rgba(255,255,255,.1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256); }, true),
  label: (s: string, bg = '#0d1a1f', fg = '#fff7e6') => tex(`label${s}${bg}`, 640, 160, (g) => { g.fillStyle = bg; g.fillRect(0, 0, 640, 160); let size = 96; g.font = `900 ${size}px ${F}`; while (g.measureText(s).width > 580 && size > 30) { size -= 4; g.font = `900 ${size}px ${F}`; } txt(g, s, 320, 80 + size * 0.36, size, 900, fg, 'center', 4); }),
};

/* ---------------------------------------------------------------- flat things */
/* a sheet lying on the desk (flat = true) or standing; w,h in metres */
export const Sheet: React.FC<{ map: THREE.Texture; w: number; h: number; p: V3; rz?: number; flat?: boolean; r?: V3; o?: number; lit?: boolean; s?: number }> = ({ map, w, h, p, rz = 0, flat = true, r, o = 1, lit, s = 1 }) => (
  <mesh position={p} rotation={r ?? (flat ? [-Math.PI / 2, 0, rz] : [0, 0, rz])} scale={s} castShadow={!lit} receiveShadow={!lit} renderOrder={flat ? 1 : 0}>
    <planeGeometry args={[w, h]} />
    {lit ? <meshBasicMaterial map={map} transparent opacity={o} toneMapped={false} depthWrite={o >= 1} /> : <meshStandardMaterial map={map} roughness={0.85} transparent opacity={o} side={THREE.DoubleSide} />}
  </mesh>
);
export const Glow: React.FC<{ p: V3; s: number; color: string; o?: number }> = ({ p, s, color, o = 1 }) => (
  <sprite position={p} scale={[s, s, 1]}><spriteMaterial map={T.glow()} color={color} transparent opacity={o} depthWrite={false} blending={THREE.AdditiveBlending} toneMapped={false} /></sprite>
);
/* something held in front of the camera: x (right), y (up), d (distance) in metres from the lens. Faces the lens. */
export const Held: React.FC<{ c: CamState; x: number; y: number; d: number; yaw?: number; pitch?: number; roll?: number; children: React.ReactNode }> = ({ c, x, y, d, yaw = 0, pitch = 0, roll = 0, children }) => {
  const m = React.useMemo(() => new THREE.Matrix4(), []);
  const f = new THREE.Vector3(c.l[0] - c.p[0], c.l[1] - c.p[1], c.l[2] - c.p[2]).normalize();
  const r = new THREE.Vector3().crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize(); const u = new THREE.Vector3().crossVectors(r, f);
  const pos = new THREE.Vector3(...c.p).addScaledVector(f, d).addScaledVector(r, x).addScaledVector(u, y);
  m.makeBasis(r, u, f.clone().negate()); const q = new THREE.Quaternion().setFromRotationMatrix(m);
  return <group position={pos} quaternion={q}><group rotation={[pitch, yaw, roll]}>{children}</group></group>;
};

/* ---------------------------------------------------------------- the phone's screens, redrawn every frame */
export type PhoneKind = 'buy' | 'spinner' | 'ticket' | 'checkin' | 'error' | 'battery' | 'crack' | 'cards' | 'route' | 'group' | 'forward' | 'late';
const PW = 408, PH = 876;
const drawPhone = (g: G, kind: PhoneKind, k: number, t: number) => {
  const light = '#f4f0e6';
  g.fillStyle = light; g.fillRect(0, 0, PW, PH);
  g.fillStyle = '#142030'; g.fillRect(0, 0, PW, 64); txt(g, kind === 'route' ? 'Journey planner' : 'Tickets', 28, 44, 28, 700, '#fff');
  const ticketCard = (y: number, dim = 1) => {
    g.globalAlpha = dim; g.fillStyle = '#fff'; rr(g, 28, y, PW - 56, 420, 22); g.fill(); g.fillStyle = '#17323a'; rr(g, 28, y, PW - 56, 70, 22); g.fill(); g.fillRect(28, y + 40, PW - 56, 30);
    txt(g, 'TICKET', 52, y + 48, 30, 800, '#eaf6f8', 'left', 4); code(g, 104, y + 100, 200); txt(g, 'Valid', PW / 2, y + 380, 46, 900, '#1f9a5c', 'center'); g.globalAlpha = 1;
  };
  if (kind === 'buy') {
    txt(g, 'Single ticket', 28, 150, 40, 800); g.fillStyle = '#fff'; rr(g, 28, 190, PW - 56, 150, 18); g.fill(); txt(g, '1 adult', 52, 280, 44, 700);
    g.fillStyle = k > 0.5 ? '#d19a00' : C.signal; rr(g, 28, 640, PW - 56, 110, 55); g.fill(); txt(g, 'Buy ticket', PW / 2, 712, 46, 900, '#161003', 'center');
    if (k > 0 && k < 1) { g.strokeStyle = 'rgba(20,32,48,.5)'; g.lineWidth = 6; g.beginPath(); g.arc(PW / 2, 695, 30 + k * 60, 0, Math.PI * 2); g.stroke(); }
  } else if (kind === 'spinner') {
    txt(g, 'Buying ticket …', PW / 2, 330, 42, 800, C.ink, 'center');
    g.lineWidth = 16; g.lineCap = 'round'; g.strokeStyle = '#d9d3c4'; g.beginPath(); g.arc(PW / 2, 480, 70, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = '#142030'; g.beginPath(); g.arc(PW / 2, 480, 70, t * 5, t * 5 + 1.5); g.stroke();
    txt(g, 'Not received yet', PW / 2, 640, 32, 650, '#8a5a00', 'center');
  } else if (kind === 'ticket') {
    ticketCard(110); g.fillStyle = '#d9f2e4'; rr(g, 28, 560, PW - 56, 100, 18); g.fill(); check(g, 80, 610, 50, '#1f9a5c'); txt(g, 'Ticket received', 124, 624, 36, 800, '#14653d');
  } else if (kind === 'checkin') {
    txt(g, k >= 1 ? 'Checked in' : 'Check in', 28, 160, 52, 900);
    if (k >= 1) { g.fillStyle = '#d9f2e4'; rr(g, 28, 220, PW - 56, 300, 22); g.fill(); check(g, PW / 2, 370, 170, '#1f9a5c', 0.13); txt(g, 'Have a good trip', PW / 2, 590, 34, 700, '#55606d', 'center'); }
    else { txt(g, 'Slide before you board', 28, 590, 32, 650, '#55606d'); g.fillStyle = '#c3ccd8'; rr(g, 28, 640, PW - 56, 100, 50); g.fill(); g.fillStyle = '#35c27a'; rr(g, 28, 640, 100 + (PW - 156) * k, 100, 50); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(78 + (PW - 156) * k, 690, 40, 0, Math.PI * 2); g.fill(); }
  } else if (kind === 'late') {
    txt(g, 'Check-in', 28, 160, 52, 900); g.fillStyle = '#fff'; rr(g, 28, 220, PW - 56, 250, 22); g.fill(); txt(g, 'Registered', 52, 300, 36, 700, '#55606d'); txt(g, `+${Math.min(3, Math.floor(k * 3.999))} s`, 52, 420, 110, 900, C.lose);
    txt(g, 'after departure', 52, 560, 34, 700, '#55606d');
  } else if (kind === 'error') {
    g.fillStyle = '#e9e4d6'; g.fillRect(0, 64, PW, PH); g.fillStyle = '#c98a00'; g.beginPath(); g.moveTo(PW / 2, 280); g.lineTo(PW / 2 + 90, 440); g.lineTo(PW / 2 - 90, 440); g.closePath(); g.fill(); txt(g, '!', PW / 2, 426, 110, 900, '#fff', 'center');
    txt(g, 'The app is', PW / 2, 540, 40, 800, C.ink, 'center'); txt(g, 'not responding', PW / 2, 592, 40, 800, C.ink, 'center');
  } else if (kind === 'battery') {
    ticketCard(110, lerp(1, 0.25, clamp(k * 1.2)));
    const lvl = clamp(1 - k); const col = lvl > 0.25 ? '#35c27a' : C.lose;
    g.strokeStyle = '#142030'; g.lineWidth = 10; rr(g, 104, 600, 180, 90, 16); g.stroke(); g.fillStyle = '#142030'; rr(g, 290, 624, 18, 42, 6); g.fill(); g.fillStyle = col; rr(g, 116, 612, 156 * lvl, 66, 8); g.fill();
    txt(g, `${Math.round(lvl * 20)} %`, PW / 2, 770, 50, 900, col, 'center');
    if (k >= 1) { g.fillStyle = `rgba(2,3,4,${clamp((k - 1) * 6)})`; g.fillRect(0, 0, PW, PH); }
  } else if (kind === 'crack') {
    ticketCard(110); g.strokeStyle = 'rgba(20,24,30,.85)'; g.lineWidth = 4; g.lineCap = 'round';
    for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2 + rnd(i) * 0.4; g.beginPath(); g.moveTo(210, 300); let x = 210, y = 300; for (let s = 0; s < 5; s++) { x += Math.cos(a + (rnd(i * 7 + s) - 0.5) * 0.9) * 90 * k; y += Math.sin(a + (rnd(i * 5 + s) - 0.5) * 0.9) * 90 * k; g.lineTo(x, y); } g.stroke(); }
    g.fillStyle = `rgba(255,255,255,${0.25 * k})`; g.fillRect(0, 0, PW, PH);
  } else if (kind === 'cards') {
    txt(g, 'Your cards', 28, 150, 46, 900); g.fillStyle = '#1e7b87'; rr(g, 28, 200, PW - 56, 200, 22); g.fill(); txt(g, 'CITY CARD', 52, 280, 40, 900, '#fff', 'left', 2); txt(g, 'Active', 52, 350, 34, 700, '#bfeee0');
    g.strokeStyle = '#b3aa96'; g.lineWidth = 5; g.setLineDash([14, 12]); rr(g, 28, 440, PW - 56, 200, 22); g.stroke(); g.setLineDash([]); txt(g, '?', PW / 2, 580, 110, 900, '#b3aa96', 'center');
    txt(g, '1 of 2 cards shown', PW / 2, 740, 34, 700, '#8a5a00', 'center');
  } else if (kind === 'route') {
    txt(g, 'Your route', 28, 150, 46, 900); const ys = [260, 440, 620]; g.strokeStyle = '#142030'; g.lineWidth = 10; g.beginPath(); g.moveTo(84, ys[0]); g.lineTo(84, ys[2]); g.stroke();
    ys.forEach((y, i) => { const on = k * 3 > i; g.fillStyle = on ? C.signal : '#fff'; g.strokeStyle = '#142030'; g.lineWidth = 8; g.beginPath(); g.arc(84, y, 26, 0, Math.PI * 2); g.fill(); g.stroke(); g.fillStyle = on ? '#fff' : '#e9e4d6'; rr(g, 140, y - 44, 230, 88, 16); g.fill(); bars(g, 162, y - 10, [150], 20, 0, on ? '#142030' : '#c9c4b8'); });
    txt(g, 'Zones on this route', 28, 760, 32, 700, '#55606d');
  } else if (kind === 'group') {
    txt(g, 'Your tickets', 28, 150, 46, 900); for (let i = 0; i < 3; i++) { g.fillStyle = '#fff'; rr(g, 28, 200 + i * 150, PW - 56, 130, 18); g.fill(); txt(g, 'TICKET · 1 adult', 52, 276 + i * 150, 34, 800); check(g, 330, 266 + i * 150, 44, '#1f9a5c'); }
    txt(g, 'On this phone', PW / 2, 740, 34, 700, '#55606d', 'center');
  } else if (kind === 'forward') {
    ticketCard(110, 0.55); g.fillStyle = '#e9e4d6'; rr(g, 28, 560, PW - 56, 100, 18); g.fill(); txt(g, 'Forwarded ticket', PW / 2, 624, 34, 800, '#8a5a00', 'center'); if (k > 0) cross(g, PW / 2, 320, 260 * clamp(k), C.lose, 0.1);
  }
};
export const HeroPhone: React.FC<{ kind: PhoneKind; k?: number; t: number; p?: V3; r?: V3; s?: number; lit?: number }> = ({ kind, k = 0, t, p = [0, 0, 0], r = [0, 0, 0], s = 1, lit = 1 }) => {
  const { cv, map } = React.useMemo(() => { const cv = document.createElement('canvas'); cv.width = PW; cv.height = PH; const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; return { cv, map }; }, []);
  drawPhone(cv.getContext('2d')!, kind, k, t); map.needsUpdate = true;
  return <Phone p={p} r={r} s={s} screen={map} lit={lit} />;
};

/* ---------------------------------------------------------------- code-built objects */
export const Suitcase: React.FC<{ p: V3; turn?: number; color?: string; tilt?: number }> = ({ p, turn = 0, color = '#f6c419', tilt = 0 }) => (
  <group position={p} rotation={[0, turn, 0]}>
    <group rotation={[tilt, 0, 0]}>
      <mesh position={[0, 0.39, 0]} castShadow><boxGeometry args={[0.42, 0.62, 0.25]} /><meshStandardMaterial color={color} roughness={0.45} /></mesh>
      {[-0.12, 0, 0.12].map((x) => <mesh key={x} position={[x, 0.39, 0.127]}><boxGeometry args={[0.03, 0.6, 0.012]} /><meshStandardMaterial color="#c99a08" roughness={0.5} /></mesh>)}
      <mesh position={[0, 0.39, 0]}><boxGeometry args={[0.425, 0.03, 0.255]} /><meshStandardMaterial color="#26303a" roughness={0.6} /></mesh>
      {[-0.11, 0.11].map((x) => <mesh key={x} position={[x, 0.88, -0.08]} castShadow><boxGeometry args={[0.022, 0.38, 0.022]} /><meshStandardMaterial color="#aab3bd" metalness={0.7} roughness={0.3} /></mesh>)}
      <mesh position={[0, 1.07, -0.08]} castShadow><boxGeometry args={[0.27, 0.04, 0.05]} /><meshStandardMaterial color="#26303a" roughness={0.5} /></mesh>
      {[[-0.17, 0.1], [0.17, 0.1], [-0.17, -0.1], [0.17, -0.1]].map(([x, z], i) => <mesh key={i} position={[x, 0.04, z]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.04, 0.04, 0.035, 14]} /><meshStandardMaterial color="#1a2026" roughness={0.6} /></mesh>)}
    </group>
  </group>
);
/* the visitor: a figure with a backpack and the yellow suitcase rolling beside it */
/* where the visitor's own phone is in the world on this frame. The big phone on screen (Hold in shotsA.tsx) reads
   it and draws a beam of light from her phone to the big one: the big phone IS the one in her hand (Mads, 2 Dec 2026). */
export const HAND: { frame: number; p: V3; turn: number; mini: THREE.Object3D | null; who: { x: number; z: number; turn: number; ground: number } } = { frame: -1, p: [0, 0, 0], turn: Math.PI, mini: null, who: { x: 0, z: 0, turn: Math.PI, ground: 0 } };
const miniScreen = () => tex('mini', 204, 438, (g) => { g.fillStyle = '#f4f0e6'; g.fillRect(0, 0, 204, 438); g.fillStyle = '#142030'; g.fillRect(0, 0, 204, 32); g.fillStyle = '#ffffff'; rr(g, 22, 60, 160, 200, 12); g.fill(); code(g, 52, 84, 100, 9); g.fillStyle = C.win; rr(g, 22, 286, 160, 44, 10); g.fill(); });
export const Tourist: React.FC<{ x: number; z: number; y?: number; ground?: number; turn?: number; squash?: number; leanX?: number; case?: boolean; color?: string; phone?: boolean; off?: V3 }> = ({ x, z, y = 0, ground = 0, turn = Math.PI, squash = 0, leanX = 0, case: withCase = true, color = C.you, phone, off = [0, 0, 0] }) => {
  const frame = useCurrentFrame(); const has = phone ?? color === C.you;
  const hx = x + Math.sin(turn) * 0.33, hz = z + Math.cos(turn) * 0.33, hy = ground + y + 0.93;
  if (has) { HAND.frame = frame; HAND.p = [hx + off[0], hy + off[1], hz + off[2]]; HAND.turn = turn; HAND.who = { x: x + off[0], z: z + off[2], turn, ground: ground + y + off[1] }; }
  const mini = React.useRef<THREE.Group>(null);
  React.useLayoutEffect(() => { if (mini.current) { mini.current.visible = true; if (has) HAND.mini = mini.current; } });
  return (
    <group position={[0, ground, 0]}>
      <Person x={x} z={z} y={y} color={color} wear={['backpack', 'hair_short']} turn={turn} squash={squash} leanX={leanX} />
      {has ? <group ref={mini} position={[hx, hy - ground, hz]} rotation={[0, turn + Math.PI, 0]}><Phone r={[-0.55, 0, 0]} s={1.9} screen={miniScreen()} lit={1} /></group> : null}
      {withCase ? <Suitcase p={[x + Math.cos(turn) * -0.55, 0, z + Math.sin(turn) * 0.55 + 0.05]} turn={turn + 0.15} /> : null}
    </group>
  );
};
/* a generic ticket machine. Front = +Z. `tray` = brightness of the ticket tray light */
export const Machine: React.FC<{ p: V3; turn?: number; tray?: number; screen?: THREE.Texture }> = ({ p, turn = 0, tray = 0.3, screen }) => (
  <group position={p} rotation={[0, turn, 0]}>
    <mesh position={[0, 0.95, 0]} castShadow receiveShadow><boxGeometry args={[0.9, 1.9, 0.5]} /><meshStandardMaterial color="#1f5560" roughness={0.5} metalness={0.2} /></mesh>
    <mesh position={[0, 1.97, 0]} castShadow><boxGeometry args={[0.98, 0.14, 0.58]} /><meshStandardMaterial color="#143b44" roughness={0.5} /></mesh>
    <Sheet map={T.label('TICKETS')} w={0.78} h={0.2} p={[0, 1.72, 0.252]} flat={false} lit />
    <Sheet map={screen ?? T.label('Buy ticket', '#081a20', '#dff3f6')} w={0.6} h={0.42} p={[0, 1.32, 0.252]} flat={false} lit />
    <mesh position={[0, 0.82, 0.26]}><boxGeometry args={[0.6, 0.2, 0.06]} /><meshStandardMaterial color="#0c1c21" emissive={C.amber} emissiveIntensity={tray * 0.6} roughness={0.6} /></mesh>
    <Glow p={[0, 0.82, 0.4]} s={0.9 * (0.5 + tray)} color={C.amber} o={tray * 0.8} />
    <mesh position={[0.28, 1.02, 0.26]}><boxGeometry args={[0.16, 0.1, 0.04]} /><meshStandardMaterial color="#0c1c21" roughness={0.4} /></mesh>
  </group>
);
/* the 216 decisions as game pieces: `lit(i)` returns 0..1 and a colour for piece i */
const pawnGeo = new THREE.LatheGeometry([[0, 0], [0.22, 0], [0.24, 0.05], [0.2, 0.12], [0.13, 0.5], [0.1, 0.86], [0.12, 0.9], [0, 0.92]].map(([x, y]) => new THREE.Vector2(x, y)), 20);
const headGeo = new THREE.SphereGeometry(0.19, 20, 14);
export const fieldPos = (i: number): V3 => [((i % 24) - 11.5) * 0.62, 0, (4 - Math.floor(i / 24)) * 0.72];
export const Field: React.FC<{ lit: (i: number) => number; color: string; hop?: (i: number) => number }> = ({ lit, color, hop }) => {
  const out = []; const base = new THREE.Color('#51646f'), hi = new THREE.Color(color);
  for (let i = 0; i < 216; i++) {
    const k = lit(i); const c = base.clone().lerp(hi, k); const p = fieldPos(i);
    const m = <meshStandardMaterial color={c} emissive={hi} emissiveIntensity={k * 0.9} roughness={0.5} />;
    out.push(<group key={i} position={[p[0], hop ? hop(i) : 0, p[2]]}><mesh geometry={pawnGeo} castShadow>{m}</mesh><mesh geometry={headGeo} position={[0, 1.06, 0]} castShadow>{m}</mesh></group>);
  }
  return <>{out}</>;
};
/* zone tiles: flat hexagons that light up */
const hexGeo = new THREE.CylinderGeometry(1, 1, 0.14, 6);
export const Hex: React.FC<{ p: V3; color: string; glow?: number; r?: number; lift?: number }> = ({ p, color, glow = 0, r = 1, lift = 0 }) => (
  <mesh geometry={hexGeo} position={[p[0], p[1] + lift, p[2]]} scale={[r * 0.96, 1, r * 0.96]} rotation={[0, Math.PI / 6, 0]} castShadow receiveShadow>
    <meshStandardMaterial color={color} emissive={color} emissiveIntensity={glow} roughness={0.55} />
  </mesh>
);

/* ---------------------------------------------------------------- sets */
export const Sky: React.FC<{ bg: string; ground: string; groundY?: number; far?: number; near?: number }> = ({ bg, ground, groundY = 0, far = 140, near = 38 }) => (
  <>
    <color attach="background" args={[bg]} />
    <fog attach="fog" args={[bg, near, far]} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, groundY, 0]} receiveShadow><planeGeometry args={[400, 400]} /><meshStandardMaterial color={ground} roughness={0.92} /></mesh>
  </>
);
/* the town around every daylight shot (same idea as Reel 17's street): a sky dome, a row of house fronts, trees,
   lamps. groundY = where the street level is, back = how far behind the action the houses stand. */
const skyTex = () => tex('sky2', 64, 512, (g) => {
  const gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, '#2a66bd'); gr.addColorStop(0.3, '#4a8cd8'); gr.addColorStop(0.42, '#6fa8e2'); gr.addColorStop(0.485, '#a4cdee'); gr.addColorStop(0.52, '#dcebf3'); gr.addColorStop(0.56, '#9aa1a6'); gr.addColorStop(1, '#6a7178');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 512);
});
const facade = (cols: number, rows: number, seed: number) => tex(`facade${seed}`, 512, 1024, (g) => {
  g.fillStyle = '#e8e2d6'; g.fillRect(0, 0, 512, 1024);
  const w = 512 / cols, h = 900 / rows;
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
    const v = rnd(x * 13 + y * 79 + seed * 5);
    g.fillStyle = v > 0.82 ? '#9db8c6' : v > 0.4 ? '#3d5464' : '#2b3e4b';
    g.fillRect(x * w + w * 0.2, 40 + y * h + h * 0.16, w * 0.6, h * 0.62);
    g.fillStyle = 'rgba(255,255,255,.5)'; g.fillRect(x * w + w * 0.2, 40 + y * h + h * 0.78, w * 0.6, h * 0.05);
  }
  g.fillStyle = '#3a3f44'; g.fillRect(0, 940, 512, 84);
  for (let x = 0; x < 3; x++) { g.fillStyle = '#7f9aa8'; g.fillRect(x * 171 + 22, 954, 126, 60); }
});
const HOUSES = [['#c9795b', 11, 0], ['#d9c9a3', 8.5, 1], ['#7d93a1', 12.5, 2], ['#b5533f', 9.5, 0], ['#e0d6c2', 13, 1], ['#8a6f5a', 8, 2], ['#c58f4e', 10.5, 1], ['#9aa58c', 12, 0], ['#d4b08a', 9, 2], ['#6f8792', 11.5, 1], ['#bf6a50', 8.5, 0], ['#d9d2bf', 12.5, 2], ['#c9795b', 10, 1], ['#7d93a1', 9, 0], ['#e0d6c2', 12, 2], ['#b5533f', 11, 1]] as const;
export const Town: React.FC<{ groundY?: number; back?: number; trees?: number; front?: boolean }> = ({ groundY = 0, back = -19, trees = -8, front = true }) => {
  const sky = skyTex(); const fs = [facade(4, 5, 1), facade(5, 6, 2), facade(3, 4, 3)];
  const items: React.ReactNode[] = []; let n = 0;
  const row = (z: number, flip: number) => HOUSES.forEach(([col, h, v], i) => {
    const x = (i - HOUSES.length / 2 + 0.5) * 7.2 + flip * 3.1; const hh = h * 0.78;
    items.push(<mesh key={n++} position={[x, groundY + hh / 2, z]} castShadow receiveShadow><boxGeometry args={[7.0, hh, 6]} /><meshStandardMaterial color={col} roughness={0.8} map={fs[(v + flip) % 3]} /></mesh>);
    items.push(<mesh key={n++} position={[x, groundY + hh + 0.12, z]}><boxGeometry args={[7.2, 0.24, 6.2]} /><meshStandardMaterial color="#4b4f54" roughness={0.8} /></mesh>);
  });
  row(back, 0); if (front) row(-back + 14, 1);
  for (let i = 0; i < 12; i++) {
    const x = (i - 5.5) * 9.6 + 3; const k = 0.9 + rnd(i + 2) * 0.35;
    items.push(<mesh key={n++} position={[x, groundY + 1.3, trees]} castShadow><cylinderGeometry args={[0.11, 0.15, 2.6, 10]} /><meshStandardMaterial color="#4a3a2c" roughness={0.9} /></mesh>);
    items.push(<mesh key={n++} position={[x, groundY + 3.5 * k, trees]} scale={[1.5 * k, 1.7 * k, 1.5 * k]} castShadow><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color={i % 2 ? '#3f7a45' : '#4f8f4a'} roughness={0.9} flatShading /></mesh>);
  }
  return (
    <>
      <color attach="background" args={['#a9d0ec']} />
      <fog attach="fog" args={['#cfe2ee', 45, 160]} />
      <mesh><sphereGeometry args={[110, 24, 16]} /><meshBasicMaterial map={sky} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
      <hemisphereLight args={['#d6e8fa', '#8a8478', 0.75]} />
      {items}
    </>
  );
};
/* the open-air metro platform in daylight. trainX = where the middle car's door is (0 = at the visitor), doors 0..1 */
export const PlatformSet: React.FC<{ trainX?: number | null; doors?: number; machine?: boolean; tray?: number; print?: number; take?: number; active?: number; children?: React.ReactNode }> = ({ trainX = 0, doors = 1, machine, tray, print = 0, take = 0, active, children }) => {
  const frame = useCurrentFrame();
  const sign = React.useMemo(() => lineSign('M', 'City'), []); const board = React.useMemo(() => stationSign('Central St.'), []);
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, 0]} receiveShadow><planeGeometry args={[400, 400]} /><meshStandardMaterial color="#7d7a70" roughness={0.92} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.19, -1.5]} receiveShadow><planeGeometry args={[400, 5.2]} /><meshStandardMaterial color="#5a5650" roughness={0.95} /></mesh>
      <Town groundY={-1.2} back={-20} trees={-9.5} />
      <KitEnv mode="day" intensity={0.7} />
      <DayLight sun={[-11, 18, 12]} power={3.5} fill={0.45} area={22} />
      <Platform hide={['sign']} lamps={0.4} /><Platform x={-26} sign={board} hide={['bench']} lamps={0.4} /><Platform x={26} hide={['sign', 'bench']} lamps={0.4} />
      {trainX === null ? null : <Trainset kind="metro" cars={3} x={trainX - 3.25} z={RAIL.metro.trackZ} doors={{ r: doors }} sign={sign} />}
      {machine ? <TicketMachine p={[-3.4, 0, 3.6]} turn={0.5} print={print} take={take} active={active ?? clamp((tray ?? 0.3) - 0.3)} t={frame / 30} /> : null}
      {children}
    </>
  );
};
/* the bus stop in daylight. busX = where the bus is (0 = at the stop) */
export const BusSet: React.FC<{ busX?: number | null; doors?: number; children?: React.ReactNode }> = ({ busX = 0, doors = 0, children }) => {
  const sign = React.useMemo(() => lineSign('5', 'City'), []); const flag = React.useMemo(() => stopSign(['5', '12']), []);
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[400, 400]} /><meshStandardMaterial color="#4c5257" roughness={0.8} /></mesh>
      <mesh position={[0, 0.07, -17]} receiveShadow><boxGeometry args={[400, 0.14, 20]} /><meshStandardMaterial color="#a9a498" roughness={0.9} /></mesh>
      <mesh position={[0, 0.07, 14]} receiveShadow><boxGeometry args={[400, 0.14, 25]} /><meshStandardMaterial color="#b3aea2" roughness={0.9} /></mesh>
      {Array.from({ length: 40 }, (_, i) => <mesh key={i} position={[(i - 20) * 4, 0.006, -3.4]}><boxGeometry args={[1.7, 0.012, 0.13]} /><meshStandardMaterial color="#d9d6cc" roughness={0.8} /></mesh>)}
      <Town back={-20} trees={-8.2} />
      <KitEnv mode="day" intensity={0.7} />
      <DayLight sun={[-11, 18, 12]} power={3.5} fill={0.45} area={22} />
      {busX === null ? null : <Bus x={busX} travel={busX} doors={{ front: doors }} sign={sign} />}
      <Stop z={1.45} sign={flag} />
      {children}
    </>
  );
};
/* the dark stage: a dark floor, one cool spot from above and coloured glow. For stakes, statistics and verdicts */
export const DarkSet: React.FC<{ spot?: V3; power?: number; warm?: V3 | null; floor?: string; children?: React.ReactNode; far?: number }> = ({ spot = [0, 9, 4], power = 300, warm = [-2.5, 1.2, 1.5], floor = '#10191f', children, far = 60 }) => (
  <>
    <Sky bg="#070c10" ground={floor} far={far} near={14} />
    <KitEnv mode="night" intensity={0.5} />
    <hemisphereLight args={['#8fb8c8', '#0a0f12', 0.9]} />
    <spotLight position={spot} angle={0.75} penumbra={0.85} intensity={power} color="#cfeef5" castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} />
    {warm ? <pointLight position={warm} intensity={14} color={C.amber} distance={8} /> : null}
    <Glow p={[-9, 3.5, -12]} s={22} color={C.amber} o={0.13} /><Glow p={[10, 4, -13]} s={24} color="#2fb7c9" o={0.12} />
    {/* pools of light on the floor: warm on the left, cool on the right (the dark, glowing look of the Reels) */}
    {([[-1.6, 0.6, C.amber, 0.3, 7], [2.2, -0.8, '#2fb7c9', 0.2, 8]] as const).map(([x, z, col, o, sz], i) => (
      <mesh key={i} position={[x, 0.004, z]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[sz, sz]} /><meshBasicMaterial map={T.glow()} color={col} transparent opacity={o} depthWrite={false} blending={THREE.AdditiveBlending} toneMapped={false} /></mesh>
    ))}
    {children}
  </>
);
/* inside the metro car, in the tunnel: the camera and the actors use the car's own coordinates (floor y = 0.06) */
export const CarSet: React.FC<{ children?: React.ReactNode }> = ({ children }) => (
  <>
    <color attach="background" args={['#06090c']} />
    <KitEnv mode="night" intensity={0.6} />
    <hemisphereLight args={['#dfeef2', '#30383d', 1.5]} />
    <pointLight position={[-1, 2.0, 0]} intensity={9} color="#eaf6ff" distance={9} />
    <pointLight position={[-5, 2.0, 0]} intensity={7} color="#eaf6ff" distance={9} />
    <RailCar kind="metro" mid cabin={2.2} head={0}>{children}</RailCar>
  </>
);
export { Bus, Person, Phone, RailCar, Trainset, Platform, Stop, RAIL };
