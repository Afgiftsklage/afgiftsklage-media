// node render.mjs [Composition] [out.mp4]   (CONC=3 by default) : the whole picture, no sound (sound is added by tools/finish.sh)
// Works in the cloud container (headless Chromium, software GL) and on a PC or Mac (set CHROME to a browser there, or leave it unset).
import { bundle } from '@remotion/bundler';
import { renderMedia, selectComposition, openBrowser } from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
const cloud = '/opt/pw-browsers/chromium_headless_shell';
const exe = process.env.CHROME || (fs.existsSync(cloud) ? cloud : null);
const comp = process.argv[2] || 'Reel22';
const out = process.argv[3] || `out/${comp}.mp4`;
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts'), webpackOverride: (c) => c });
const browser = await openBrowser('chrome', { browserExecutable: exe, chromiumOptions: { gl: process.env.GL || 'swangle' } });
const composition = await selectComposition({ serveUrl, id: comp, inputProps: {}, puppeteerInstance: browser, browserExecutable: exe });
const range = process.env.FRAMES ? process.env.FRAMES.split('-').map(Number) : null;   // FRAMES=0-89 renders a piece
fs.mkdirSync(path.dirname(out), { recursive: true });
const t0 = Date.now(); let last = 0;
await renderMedia({
  composition, serveUrl, codec: 'h264', outputLocation: out, inputProps: {}, puppeteerInstance: browser,
  crf: 17, pixelFormat: 'yuv420p', imageFormat: 'jpeg', jpegQuality: 95, muted: true,
  concurrency: Number(process.env.CONC || 3), frameRange: range, chromiumOptions: { gl: process.env.GL || 'swangle' },
  timeoutInMilliseconds: 180000,   // software GL + GLB loading can pass the 30 s default on the first frames
  onProgress: ({ renderedFrames, encodedFrames }) => {
    if (renderedFrames - last >= 60) { last = renderedFrames; console.log(`${renderedFrames} rendered, ${encodedFrames} encoded, ${((Date.now() - t0) / 1000).toFixed(0)} s`); }
  },
});
console.log('wrote', out, `${((Date.now() - t0) / 1000).toFixed(0)} s`);
await browser.close({ silent: true });
