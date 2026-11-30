// Render one or more compositions to MP4 with a single bundle.
// Usage: CONC=1 node render.mjs Reel8 Reel8-uden-stemme   (CONC=1: more tabs left stale pieces of earlier frames)
import { bundle } from '@remotion/bundler';
import { renderMedia, selectComposition, openBrowser } from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';

const ids = process.argv.slice(2);
const audioOnly = !!process.env.AUDIO;   // AUDIO=1: sound only, to out/<id>.wav (seconds, no frames), for check-mix.py
// Chrome: $CHROME if set, the cloud container's headless shell if present, else Remotion downloads its own.
const cloud = '/opt/pw-browsers/chromium_headless_shell';
const exe = process.env.CHROME || (fs.existsSync(cloud) ? cloud : null);
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts'), webpackOverride: (c) => c });
const browser = await openBrowser('chrome', { browserExecutable: exe, chromiumOptions: { gl: 'swangle' } });
for (const id of ids) {
  const composition = await selectComposition({ serveUrl, id, inputProps: {}, puppeteerInstance: browser, browserExecutable: exe });
  const outputLocation = `out/${id.toLowerCase()}.${audioOnly ? 'wav' : 'mp4'}`;
  const t0 = Date.now();
  let last = -1;
  await renderMedia({
    composition, serveUrl, outputLocation, inputProps: {}, puppeteerInstance: browser,
    ...(audioOnly ? { codec: 'wav' } : { codec: 'h264', crf: 17, pixelFormat: 'yuv420p', audioCodec: 'aac', audioBitrate: '320k' }),
    concurrency: Number(process.env.CONC || 4), chromiumOptions: { gl: 'swangle' },
    onProgress: ({ progress }) => { const p = Math.floor(progress * 10); if (p !== last) { last = p; console.log(id, `${p * 10}%`, `${((Date.now() - t0) / 1000).toFixed(0)} s`); } },
  });
  console.log('wrote', outputLocation, `${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
await browser.close({ silent: true });
