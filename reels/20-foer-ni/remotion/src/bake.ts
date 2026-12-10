/* bake.ts: every texture the Blender build needs (../blender/tex/*.png), drawn by the same code as cut 1 (tex.ts),
   so the card, slip, letter, stamp and phone screens in Blender match the approved cut word for word.
   Run with: node bake.mjs */
import { makeTextures } from './tex';
import { CASE } from './lib';

const F = 'Archivo';
const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const png = (cv: HTMLCanvasElement) => cv.toDataURL('image/png');
const text = (c: CanvasRenderingContext2D, s: string, x: number, y: number, size: number, weight = 800, color = '#fff', align: CanvasTextAlign = 'left') => {
  c.font = `${weight} ${size}px ${F}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic'; c.fillText(s, x, y);
};

(window as any).bake = async () => {
  for (const w of [600, 700, 800, 900]) await (document as any).fonts.load(`${w} 40px Archivo`);
  const files: Record<string, string> = {};
  const T = makeTextures();
  const img = (t: any) => png(t.image as HTMLCanvasElement);
  files['card'] = img(T.card); files['card_h'] = img(T.cardHeld); files['slip'] = img(T.slip); files['letter'] = img(T.letter);
  files['stamp'] = img(T.tabt); files['marker'] = img(T.marker); files['sign4a'] = img(T.sign);
  files['phone.000'] = img(T.phone.buy); files['phone.001'] = img(T.phone.bought);

  /* the real-time display on the stop post: the line and the clock. 08:25 = the time in the decision (08:25:18) */
  const disp = (left: string, right: string) => {
    const cv = canvas(640, 220); const c = cv.getContext('2d')!;
    c.fillStyle = '#06080a'; c.fillRect(0, 0, 640, 220);
    text(c, left, 40, 150, 120, 900, '#ffb52e');
    text(c, right, 600, 150, 120, 900, '#ffb52e', 'right');
    c.globalCompositeOperation = 'destination-out'; c.fillStyle = 'rgba(0,0,0,.3)';
    for (let y = 0; y < 220; y += 7) c.fillRect(0, y, 640, 2);
    return png(cv);
  };
  files['disp.0825'] = disp(CASE.line, CASE.time);
  files['disp.tip'] = disp(CASE.line, '1 min');

  /* the clock dial that grows out of the card's small print: ticks and the four numbers 12 3 6 9, plus 7 (red),
     on a dark face (transparent outside the rim). The red 7-9 wedge and the hands are separate 3D pieces. */
  {
    const S = 1024, R = 470; const cv = canvas(S, S); const c = cv.getContext('2d')!;
    c.translate(S / 2, S / 2);
    c.fillStyle = '#0d141b'; c.beginPath(); c.arc(0, 0, R, 0, 7); c.fill();
    c.strokeStyle = 'rgba(255,255,255,.35)'; c.lineWidth = 10; c.beginPath(); c.arc(0, 0, R - 5, 0, 7); c.stroke();
    for (let i = 0; i < 60; i++) {
      const big = i % 5 === 0; const a = (i * 6 - 90) * Math.PI / 180;
      c.strokeStyle = big ? 'rgba(255,255,255,.85)' : 'rgba(255,255,255,.45)'; c.lineWidth = big ? 12 : 5; c.lineCap = 'round';
      const r0 = R * (big ? 0.82 : 0.87), r1 = R * 0.93;
      c.beginPath(); c.moveTo(Math.cos(a) * r0, Math.sin(a) * r0); c.lineTo(Math.cos(a) * r1, Math.sin(a) * r1); c.stroke();
    }
    for (const h of [12, 3, 6, 9, 7]) {
      const a = ((h % 12) * 30 - 90) * Math.PI / 180; const r = R * 0.64;
      text(c, String(h), Math.cos(a) * r, Math.sin(a) * r + 40, 112, 900, h === 7 || h === 9 ? '#ff8a7c' : 'rgba(255,255,255,.9)', 'center');
    }
    files['dial'] = png(cv);
  }
  /* her two points, as tags beside the dial on the desk; a red strike line is a separate 3D piece */
  const tag = (s: string) => {
    const cv = canvas(760, 170); const c = cv.getContext('2d')!;
    c.fillStyle = '#f3efe4'; c.beginPath(); c.roundRect(4, 4, 752, 162, 80); c.fill();
    c.strokeStyle = '#2a3b4f'; c.lineWidth = 6; c.beginPath(); c.roundRect(4, 4, 752, 162, 80); c.stroke();
    text(c, s, 380, 112, 76, 800, '#2a3b4f', 'center');
    return png(cv);
  };
  files['tag.ny'] = tag('Ny med bus'); files['tag.stop'] = tag('Kun ét stop');
  return { files };
};
