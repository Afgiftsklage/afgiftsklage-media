// node compose.js : draws the YouTube banner and Facebook cover over the scene renders
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const font = fs.readFileSync(path.join(__dirname, 'bsite/fonts/archivo.woff2')).toString('base64');
const img = (f) => 'data:image/png;base64,' + fs.readFileSync(path.join(__dirname, f)).toString('base64');
const base = `@font-face{font-family:Archivo;src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900;font-stretch:62% 125%}
 html,body{margin:0;background:#0e1a28} .c{position:relative;overflow:hidden;color:#fff;font-family:Archivo,sans-serif}
 .brand{display:flex;align-items:center;font-weight:800;font-stretch:115%;letter-spacing:.01em}
 .brand i{background:#f6c419;color:#0e1a28;display:grid;place-items:center;font-style:normal;font-weight:900;line-height:1}
 h1{margin:0;font-weight:800;font-stretch:125%;line-height:.98;letter-spacing:-.04em}
 .tag{margin:0;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#f6c419}
 .p{margin:0;color:rgba(255,255,255,.84);line-height:1.3}`;
const jobs = [
 { out: 'youtube-banner-2560x1440.png', w: 2560, h: 1440, html: `<div class="c" style="width:2560px;height:1440px;background:linear-gradient(90deg,rgba(6,12,26,.55) 0%,rgba(6,12,26,.35) 40%,rgba(6,12,26,0) 56%),url(${img('yt-scene.png')})">
   <div style="position:absolute;left:556px;top:508px;height:423px;width:820px;display:flex;flex-direction:column;justify-content:center">
    <p class="brand" style="margin:0 0 26px;font-size:40px;gap:18px"><i style="width:60px;height:60px;border-radius:13px;font-size:38px">A</i>Afgiftsklage</p>
    <h1 style="font-size:86px;margin-bottom:28px">Fået en<br>kontrolafgift?</h1>
    <p class="tag" style="font-size:30px">Ærlig hjælp · afgiftsklage.dk</p>
   </div></div>` },
 { out: 'facebook-cover-1640x624.png', w: 1640, h: 624, html: `<div class="c" style="width:1640px;height:624px;background:linear-gradient(90deg,rgba(6,12,26,.6) 0%,rgba(6,12,26,.4) 40%,rgba(6,12,26,0) 58%),url(${img('fb-scene.png')})">
   <div style="position:absolute;left:322px;top:0;bottom:24px;width:560px;display:flex;flex-direction:column;justify-content:center">
    <p class="brand" style="margin:0 0 22px;font-size:26px;gap:13px"><i style="width:42px;height:42px;border-radius:9px;font-size:26px">A</i>Afgiftsklage</p>
    <h1 style="font-size:64px;margin-bottom:20px">Fået en<br>kontrolafgift?</h1>
    <p class="p" style="font-size:25px;margin-bottom:22px;max-width:500px">Få en ærlig vurdering og et færdigt klagebrev. Kan sagen ikke vindes, siger vi det.</p>
    <p class="tag" style="font-size:19px">afgiftsklage.dk</p>
   </div></div>` },
];
(async () => { const b = await chromium.launch();
 for (const j of jobs) { const p = await b.newPage({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: 1 });
  await p.setContent(`<style>${base}</style>${j.html}`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  const r = await p.evaluate(() => { const h = document.querySelector('h1').getBoundingClientRect(); const range = document.createRange(); range.selectNodeContents(document.querySelector('h1')); const rr = range.getBoundingClientRect(); return [rr.left, rr.right, rr.top, rr.bottom]; });
  console.log(j.out, 'h1 box', r.map(Math.round));
  await p.screenshot({ path: j.out, type: 'png' }); await p.close(); }
 await b.close(); })();
