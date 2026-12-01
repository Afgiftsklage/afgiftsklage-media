// node frames.mjs <Composition> <props.json> <outDir>   : PNG frames with alpha (f0000.png ...), for recut.py to lay over a finished Reel
import { bundle } from '@remotion/bundler';
import { renderFrames, selectComposition, openBrowser } from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
const cloud = '/opt/pw-browsers/chromium_headless_shell';
const exe = process.env.CHROME || (fs.existsSync(cloud) ? cloud : null);
const [comp, propsFile, outDir] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(propsFile, 'utf8'));
const serveUrl = process.env.BUNDLE && fs.existsSync(process.env.BUNDLE) ? process.env.BUNDLE : await bundle({ entryPoint: path.resolve('src/index.ts'), outDir: process.env.BUNDLE || undefined, webpackOverride: (c) => c });
const browser = await openBrowser('chrome', { browserExecutable: exe, chromiumOptions: { gl: 'swangle' } });
const composition = await selectComposition({ serveUrl, id: comp, inputProps, puppeteerInstance: browser, browserExecutable: exe });
fs.rmSync(outDir, { recursive: true, force: true }); fs.mkdirSync(outDir, { recursive: true });
await renderFrames({
  composition, serveUrl, inputProps, outputDir: outDir, imageFormat: 'png', puppeteerInstance: browser, concurrency: Number(process.env.CONC || 4),
  imageSequencePattern: 'f[frame].[ext]', onStart: () => {}, onFrameUpdate: () => {},
});
// renderFrames pads to the composition length; recut.py wants f0000.png, f0001.png ...
const files = fs.readdirSync(outDir).filter((f) => f.endsWith('.png')).sort();
files.forEach((f, i) => { const to = `f${String(i).padStart(4, '0')}.png`; if (f !== to) fs.renameSync(path.join(outDir, f), path.join(outDir, to)); });
console.log('wrote', files.length, 'frames to', outDir);
await browser.close({ silent: true });
