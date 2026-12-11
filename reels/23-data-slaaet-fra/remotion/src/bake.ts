/* bake.ts: draws every texture the Blender build needs (../blender/tex/*.png) with the same code as cut 1 (tex.ts),
   so the screens, dialog, slip, letter, terms and stamp in the Blender pro-look rebuild match cut 1 word for word.
   Run with: node bake.mjs
   Phone screens are padded from 408 x 876 to 415 x 876, the aspect of the long-video kit's screen plane (0.18 x 0.38 m),
   so nothing is stretched. Blender picks the screen per frame itself (shots.py screen_at): the app has only 8 states. */
import { makeTextures } from './tex';

const toPng = (cv: HTMLCanvasElement) => cv.toDataURL('image/png');
const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

(window as any).bake = async () => {
  for (const w of [600, 700, 800, 900]) await (document as any).fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 750 kr. æøå');
  const files: Record<string, string> = {};
  const T = makeTextures();
  for (const [k, tx] of Object.entries(T.phone)) {
    const src = (tx as any).image as HTMLCanvasElement; const cv = canvas(415, 876); const c = cv.getContext('2d')!;
    c.fillStyle = '#05080b'; c.fillRect(0, 0, 415, 876); c.drawImage(src, 3.5, 0);
    files['phone.' + k] = toPng(cv);
  }
  for (const [k, f] of [['slip', 'slip'], ['letter', 'letter'], ['terms', 'terms']] as const) files[f] = toPng((T as any)[k].image);
  /* the dialog and the stamp sit on top of other things: their black canvas background becomes transparent */
  for (const [k, f] of [['dialog', 'dialog'], ['staar', 'stamp']] as const) {
    const src = (T as any)[k].image as HTMLCanvasElement; const cv = canvas(src.width, src.height); const c = cv.getContext('2d')!;
    c.drawImage(src, 0, 0); const d = c.getImageData(0, 0, cv.width, cv.height);
    for (let i = 0; i < d.data.length; i += 4) { const m = Math.max(d.data[i], d.data[i + 1], d.data[i + 2]); if (m < 24) d.data[i + 3] = Math.round(255 * m / 24); }
    c.putImageData(d, 0, 0); files[f] = toPng(cv);
  }
  /* the station name on the platform wall (generic sign, plain text, no operator look) */
  const s = canvas(1400, 220); const c = s.getContext('2d')!;
  c.fillStyle = '#1d2a31'; c.beginPath(); c.roundRect(0, 0, 1400, 220, 26); c.fill();
  c.font = '800 118px Archivo'; c.fillStyle = '#eef3f2'; c.textBaseline = 'middle'; c.fillText('Havneholmen St.', 70, 116);
  files['sign.station'] = toPng(s);
  return { files };
};
