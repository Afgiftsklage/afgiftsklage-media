// node dumptex.mjs <outdir> : every texture in tex.ts as a PNG (for the Blender build)
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition, openBrowser } from '@remotion/renderer';
import path from 'node:path'; import fs from 'node:fs';
const cloud = '/opt/pw-browsers/chromium_headless_shell';
const exe = process.env.CHROME || (fs.existsSync(cloud) ? cloud : null);
const out = path.resolve(process.argv[2] || 'out/tex'); fs.mkdirSync(out, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts') });
const browser = await openBrowser('chrome', { browserExecutable: exe });
let keys = null;
await selectComposition({ serveUrl, id: 'TexDump', inputProps: { k: '__list' }, puppeteerInstance: browser, browserExecutable: exe,
  onBrowserLog: (l) => { if (l.text.startsWith('KEYS ')) keys = JSON.parse(l.text.slice(5)); } });
if (!keys) throw new Error('no key list');
const only = process.argv[3]?.split(',');      // optional: just these keys
for (const [k] of keys) {
  if (only && !only.includes(k)) continue;
  const composition = await selectComposition({ serveUrl, id: 'TexDump', inputProps: { k }, puppeteerInstance: browser, browserExecutable: exe });
  await renderStill({ composition, serveUrl, output: path.join(out, k + '.png'), frame: 0, inputProps: { k }, puppeteerInstance: browser, imageFormat: 'png' });
}
fs.writeFileSync(path.join(out, 'index.json'), JSON.stringify(keys, null, 1));
console.log('textures', keys.length);
await browser.close({ silent: true });
