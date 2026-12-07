/* bake.ts: draws every texture the Blender build needs (blender/tex/*.png) from the same code as the cloud cut,
   so the screens, slip, letter, log and stamp in Blender match cut 1 exactly. Run with: node bake.mjs
   Phone screens: every frame of every shot that shows the phone gets its AppState (appstate.ts), quantised so a
   swipe or a fade is a handful of images, de-duplicated, and written as phone.NNN.png; screens.json maps each frame
   to its image (Blender's show() then only scales pre-made planes: no data changes while rendering). */
import { FPS, DURATION, shotAt } from './lib';
import { appAt } from './appstate';
import { drawApp, drawBadge, APP, type AppState } from './app';
import { makeTextures } from './tex';

const PHONE_SHOTS = ['hook', 'missing', 'yesterday', 'today', 'reset', 'scan', 'board', 'tip'];
const q = (x: number | undefined, n: number) => (x === undefined ? undefined : Math.round(x * n) / n);
const quant = (s: AppState): AppState => {
  const o: AppState = { ...s, knob: q(s.knob, 10), ghost: q(s.ghost, 8), sheet: q(s.sheet, 10), badge: q(s.badge, 8) };
  if (s.tap) { const k = q(s.tap.k, 8)!; o.tap = k > 0 && k < 1 ? { x: s.tap.x, y: s.tap.y, k } : null; }
  for (const k of Object.keys(o) as (keyof AppState)[]) if (o[k] === undefined || o[k] === 0 && k !== 'extra') delete o[k];
  return o;
};
const toPng = (cv: HTMLCanvasElement) => cv.toDataURL('image/png');
const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

(window as any).bake = async () => {
  await (document as any).fonts.load('800 40px Archivo'); await (document as any).fonts.load('900 40px Archivo'); await (document as any).fonts.load('600 40px Archivo');
  const files: Record<string, string> = {};
  const keyOf: Record<string, string> = {}; const frames: Record<string, string> = {};
  const n = Math.round(DURATION * FPS);
  for (let f = 0; f < n; f++) {
    const t = f / FPS; const sh = shotAt(t);
    if (!PHONE_SHOTS.includes(sh.id)) continue;
    const st = quant(appAt(t, sh.id)); const j = JSON.stringify(st);
    if (!keyOf[j]) {
      const name = 'phone.' + String(Object.keys(keyOf).length).padStart(3, '0'); keyOf[j] = name;
      const cv = canvas(APP.W, APP.H); drawApp(cv.getContext('2d')!, st); files[name] = toPng(cv);
    }
    frames[f] = keyOf[j];
  }
  // the badge alone (the 3D piece that flies off at check-out and pops on in the tip)
  const b = canvas(256, 256); drawBadge(b.getContext('2d')!, 128, 128, 116); files['badge'] = toPng(b);
  const T = makeTextures();
  for (const [k, f] of [['slip', 'slip'], ['letter', 'letter'], ['log', 'log'], ['fastholdt', 'stamp'], ['ring', 'ring']] as const) files[f] = toPng((T as any)[k].image);
  // the station name on the platform wall (generic sign, plain text, no operator look)
  const s = canvas(1400, 220); const c = s.getContext('2d')!;
  c.fillStyle = '#1d2a31'; c.beginPath(); c.roundRect(0, 0, 1400, 220, 26); c.fill();
  c.font = '800 118px Archivo'; c.fillStyle = '#eef3f2'; c.textBaseline = 'middle'; c.fillText('Enghave Brygge St.', 70, 116);
  files['sign.station'] = toPng(s);
  return { files, frames, states: Object.fromEntries(Object.entries(keyOf).map(([j, k]) => [k, JSON.parse(j)])) };
};
