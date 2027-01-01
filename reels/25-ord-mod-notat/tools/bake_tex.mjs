// Bakes every prop texture of cut 1 (remotion/src/tex.ts, the checked words on props) to PNG files for the Blender
// rebuild: blender/tex/<key>.png. Same drawing code, so the words stay exactly as checked (README, "Words on props").
//   node tools/bake_tex.mjs          (from reels/25-ord-mod-notat; needs remotion/node_modules + Playwright)
import { build } from '../remotion/node_modules/esbuild/lib/main.js';
import { createRequire } from 'module';
import fs from 'fs'; import path from 'path'; import url from 'url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const HERE = path.dirname(url.fileURLToPath(import.meta.url)); const R = path.join(HERE, '..');
const shim = path.join('/tmp', 'three-shim.js');
fs.writeFileSync(shim, 'export class CanvasTexture { constructor(c) { this.image = c; } }; export const SRGBColorSpace = "srgb";');
const entry = path.join('/tmp', 'bake-entry.ts');
fs.writeFileSync(entry, `
import { makeTextures } from '${R}/remotion/src/tex';
import { stationSign } from './sign';
(window as any).bake = () => {
  const T: any = makeTextures(); const out: any = {};
  for (const k of Object.keys(T)) out[k] = T[k].image.toDataURL('image/png');
  out.sign = stationSign('Haslev').toDataURL('image/png');
  return out;
};`);
// the station board (kit.tsx stationSign, without three)
fs.writeFileSync('/tmp/sign.ts', `export const stationSign = (name: string) => {
  const w = 1160, h = 220; const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d')!;
  g.fillStyle = '#1c2f55'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffffff'; g.textAlign = 'center'; g.textBaseline = 'middle';
  let size = 130; g.font = '700 ' + size + 'px Archivo'; g.fillText(name, w / 2, h * 0.53); return c; };`);
const res = await build({ entryPoints: [entry], bundle: true, write: false, format: 'iife', alias: { three: shim },
  resolveExtensions: ['.ts', '.tsx', '.js', '.json'], loader: { '.json': 'json' } });
const js = res.outputFiles[0].text;
const font = fs.readFileSync(path.join(R, 'remotion/public/fonts/archivo.woff2')).toString('base64');
const browser = await chromium.launch(); const page = await browser.newPage();
await page.setContent(`<html><body><script>${js}</script></body></html>`);
const data = await page.evaluate(async (f) => {
  const ff = new FontFace('Archivo', 'url(data:font/woff2;base64,' + f + ')', { weight: '100 900' });
  await ff.load(); document.fonts.add(ff);
  await Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(w + ' 40px Archivo', 'KONTROLAFGIFT 850 kr. æøå')));
  return window.bake();
}, font);
await browser.close();
// key names for lkit (img_plane keys share a prefix per surface: phone.*, hand.*, reader.*)
const NAME = { reminder: 'phone.reminder', note: 'hand.note', scan: 'hand.scan', idle: 'hand.idle', letter: 'letter', card: 'card', dial: 'dial',
  wedge: 'wedge', bubble: 'bubble', sign: 'sign.haslev' };
const out = path.join(R, 'blender', 'tex'); fs.mkdirSync(out, { recursive: true });
for (const [k, v] of Object.entries(data)) {
  if (!NAME[k]) continue;
  fs.writeFileSync(path.join(out, NAME[k] + '.png'), Buffer.from(v.split(',')[1], 'base64')); console.log('wrote', NAME[k]);
}
