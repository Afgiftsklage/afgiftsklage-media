// Render chosen frames as PNGs with one bundle (for visual checks).
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition, openBrowser } from '@remotion/renderer';
import path from 'node:path';
const comp = process.argv[2] || 'Reel7';
const times = process.argv.slice(3).map(Number);
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts'), webpackOverride: (c) => c });
const browser = await openBrowser('chrome', { browserExecutable: '/opt/pw-browsers/chromium_headless_shell', chromiumOptions: { gl: 'swangle' } });
const composition = await selectComposition({ serveUrl, id: comp, inputProps: {}, puppeteerInstance: browser, browserExecutable: '/opt/pw-browsers/chromium_headless_shell' });
for (const t of times) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(t * composition.fps));
  const output = `out/still_${String(t.toFixed(2)).padStart(6, '0')}.png`;
  await renderStill({ composition, serveUrl, output, frame, inputProps: {}, puppeteerInstance: browser, scale: 0.5 });
  console.log('wrote', output);
}
await browser.close({ silent: true });
