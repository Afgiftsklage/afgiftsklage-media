// Site 43: record the front-page story's exact 3D state per frame, for the PC render in Blender (render_seq.py).
// node record.js "<site version>/site" <out dir> [frames=180]
// Writes states-desk.json (1600x900 CSS px) and states-phone.json (390x844), static.json, and the slip's texture
// (slip-base.png, slip-lit-<field>.png with the highlight band at full strength). Needs Playwright (Chromium).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const root = process.argv[2], out = process.argv[3], N = +(process.argv[4] || 180);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const [tag, vp] of [['desk', { width: 1600, height: 900 }], ['phone', { width: 390, height: 844 }]]) {
    if (process.env.ONLY && process.env.ONLY !== tag) continue;
    const ctx = await b.newContext({ viewport: vp, deviceScaleFactor: 1 });
    await ctx.route('http://site.local/**', (r) => {
      const u = new URL(r.request().url()).pathname; let f = path.join(root, decodeURIComponent(u));
      if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
      if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
      r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: types[path.extname(f)] || 'application/octet-stream' });
    });
    const p = await ctx.newPage();
    await p.goto('http://site.local/?record'); await p.waitForFunction(() => window.__state && window.__ready, null, { timeout: 90000 });
    await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(4000);   // phones place the slip under the measured text: measure after the fonts
    const frames = [];
    for (let i = 0; i < N; i++) frames.push(await p.evaluate((x) => window.__state(x), i / (N - 1)));
    fs.writeFileSync(path.join(out, `states-${tag}.json`), JSON.stringify({ frames }));
    if (tag === 'desk') {
      const st = await p.evaluate(() => window.__static());
      fs.writeFileSync(path.join(out, 'static.json'), JSON.stringify(st));
      const save = (name, url) => fs.writeFileSync(path.join(out, name), Buffer.from(url.split(',')[1], 'base64'));
      save('slip-base.png', await p.evaluate(() => window.__slipTex(-1)));
      for (const k of st.LIT) save(`slip-lit-${k}.png`, await p.evaluate((k) => window.__slipTex(k), k));
    }
    console.log(tag, frames.length, 'frames');
    await ctx.close();
  }
  await b.close();
})();
