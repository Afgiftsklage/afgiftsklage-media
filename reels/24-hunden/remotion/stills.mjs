// node stills.mjs <Composition> <sec> [sec ...]   (SCALE=0.5 by default) : chosen frames as PNG, one bundle
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition, openBrowser } from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
const cloud = '/opt/pw-browsers/chromium_headless_shell';
const exe = process.env.CHROME || (fs.existsSync(cloud) ? cloud : null);
const comp = process.argv[2];
const times = process.argv.slice(3).map(Number);
const scale = Number(process.env.SCALE || 0.5);
const props = process.env.PROPS ? JSON.parse(process.env.PROPS) : process.env.CAM ? { cam: process.env.CAM.split(',').map(Number), clean: true } : {};
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts'), webpackOverride: (c) => c });
const browser = await openBrowser('chrome', { browserExecutable: exe, chromiumOptions: { gl: 'swangle' } });
const composition = await selectComposition({ serveUrl, id: comp, inputProps: props, puppeteerInstance: browser, browserExecutable: exe });
fs.mkdirSync('out/stills', { recursive: true });
for (const t of times) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(t * composition.fps));
  const output = `out/stills/${comp}_${t.toFixed(2).padStart(6, '0')}.${process.env.JPG ? 'jpg' : 'png'}`;
  const t0 = Date.now();
  await renderStill({ composition, serveUrl, output, frame, inputProps: props, puppeteerInstance: browser, scale, ...(process.env.JPG ? { imageFormat: 'jpeg', jpegQuality: 85 } : {}) });
  console.log('wrote', output, `${Date.now() - t0} ms`);
}
await browser.close({ silent: true });
