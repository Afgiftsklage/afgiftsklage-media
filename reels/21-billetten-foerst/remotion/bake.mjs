// node bake.mjs : bundles src/bake.ts, runs it in Chromium, writes ../blender/tex/*.png (the Blender build's textures)
import { build } from 'esbuild';
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'fs'; import path from 'path';
const out = path.resolve('../blender/tex'); fs.mkdirSync(out, { recursive: true });
const r = await build({ entryPoints: ['src/bake.ts'], bundle: true, write: false, format: 'iife', loader: { '.json': 'json' } });
const font = fs.readFileSync('public/fonts/archivo.woff2').toString('base64');
const html = `<html><head><style>@font-face{font-family:Archivo;src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900;font-stretch:62% 125%}</style></head><body><script>${r.outputFiles[0].text}</script></body></html>`;
const b = await chromium.launch(); const p = await b.newPage(); await p.setContent(html);
const res = await p.evaluate(() => window.bake());
for (const [k, v] of Object.entries(res.files)) fs.writeFileSync(path.join(out, k + '.png'), Buffer.from(v.split(',')[1], 'base64'));
fs.copyFileSync(path.join(out, 'phone.buy.png'), path.join(out, 'phone.idleBus.png'));   // lkit.figure() loads this name for every phone
console.log('wrote', Object.keys(res.files).length, 'images ->', out);
await b.close();
