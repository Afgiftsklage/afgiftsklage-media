// Usage: node scene.js out.png W H dist el az sx sy yaw
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const [out, W, H, dist, el, az, sx, sy, yaw] = process.argv.slice(2);
const ROOT = path.join(__dirname, 'bsite');
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.woff2': 'font/woff2', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json', '.ico': 'image/x-icon' };
const srv = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(ROOT, p);
  fs.readFile(f, (e, body) => {
    if (e) { res.writeHead(404); return res.end(); }
    if (p === '/front3d.js') body = Buffer.from(body.toString().replace('hero: { dist: 3.05, el: 0.5, az: 0.45, sx: 0.2, sy: 0.2, yaw: -0.5 }', `hero: { dist: ${dist}, el: ${el}, az: ${az}, sx: ${sx}, sy: ${sy}, yaw: ${yaw} }`));
    res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); res.end(body);
  });
}).listen(0, async () => {
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1 });
  await p.goto(`http://localhost:${port}/`, { waitUntil: 'load' });
  await p.waitForFunction(() => window.__ready === true, null, { timeout: 120000 });
  await p.addStyleTag({ content: 'html,body{background:#0e1a28!important} *{visibility:hidden!important} canvas.k3d{visibility:visible!important;position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;z-index:99999}' });
  await p.evaluate(() => { window.scrollTo(0, 0); window.__seek(0); });
  await p.waitForTimeout(2500);
  await p.evaluate(() => window.__seek(0));
  await p.waitForTimeout(500);
  await p.screenshot({ path: out, type: 'png' });
  await b.close(); srv.close();
});
