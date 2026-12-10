// reels/launch-01-saadan/tools/make_tex.mjs: draws the non-site textures for the showcase (Playwright, HTML -> PNG).
//   node tools/make_tex.mjs            -> blender/tex/slip.png, form.0-3.png, tapring.png, phone.000.png
// The phone screens themselves are real site 47 screenshots (tools/cap.mjs), copied in as phone.NNN.png.
// The complaint form is deliberately GENERIC: no company name, logo, colours or web address (brand rule).
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const OUT = path.join(path.dirname(new URL(import.meta.url).pathname), '..', 'blender', 'tex');
const FONT = `font-family: 'Inter','Helvetica Neue',Arial,sans-serif;`;
const slip = `<html><body style="margin:0;width:800px;height:1440px;background:transparent">
<div style="position:absolute;inset:0;background:#f2c230;${FONT}color:#2a2412;
 -webkit-mask: radial-gradient(circle 13px at 50% 0, transparent 12px, #000 13px) 0 0/40px 100% repeat-x;">
 <div style="position:absolute;inset:0;background:linear-gradient(160deg,rgba(255,255,255,.18),rgba(0,0,0,.06))"></div>
 <div style="padding:120px 70px 0 70px">
  <div style="font-weight:900;font-size:78px;letter-spacing:3px">KONTROLAFGIFT</div>
  <div style="height:6px;background:#2a2412;margin:26px 0 50px"></div>
  ${[['Udstedt', '08.12.2026 kl. 08.14'], ['Sted', 'Nørreport St.'], ['Bemærkning', 'Ingen gyldig billet'], ['Afgiftsnummer', '123 456 789']]
    .map(([k, v]) => `<div style="font-family:'Courier New',monospace;font-size:40px;opacity:.75">${k}</div><div style="font-family:'Courier New',monospace;font-size:52px;margin:6px 0 34px">${v}</div>`).join('')}
  <div style="font-family:'Courier New',monospace;font-size:40px;opacity:.75">Beløb</div>
  <div style="font-weight:900;font-size:124px;line-height:1.05;white-space:nowrap;margin:4px 0 30px">750,00 kr.</div>
  <div style="font-family:'Courier New',monospace;font-size:40px;opacity:.75">Betales senest 22.12.2026</div>
  <div style="margin-top:70px;height:120px;width:520px;background:repeating-linear-gradient(90deg,#2a2412 0 6px,transparent 6px 10px,#2a2412 10px 13px,transparent 13px 21px,#2a2412 21px 30px,transparent 30px 34px)"></div>
 </div></div></body></html>`;
// 750 kr. because the case on the phone is a DSB case (the site captures use company = dsb; Mads 10 Dec: the laptop form hints at DSB with a plain red bar). No company name,
// logo, colours or layout on the slip; "Sted" is a made-up example spot, like the site's own hero slip.
const letter = fs.readFileSync(path.join(OUT, '..', '..', 'tools', 'letter.txt'), 'utf8').trim().replace(/\s+\n/g, '\n');
const para = letter.replace(/\s+/g, ' ').split(/ (?=Jeg |Der var |Med venlig )|(?<=Kære \S+) /).slice(0, 5).map((p) => `<p style="margin:0 0 16px">${p.trim()}</p>`).join('');
const form = (st) => `<html><body style="margin:0;width:1600px;height:1000px;background:#eef0f2;${FONT}color:#1d2328">
<div style="height:64px;background:#d9dde1;display:flex;align-items:center;padding-left:28px;gap:12px">
 ${['#ff5f57', '#febc2e', '#28c840'].map((c) => `<span style="width:18px;height:18px;border-radius:50%;background:${c}"></span>`).join('')}
 <div style="margin-left:40px;width:720px;height:36px;border-radius:18px;background:#f4f5f6"></div></div>
<div style="height:92px;background:#c8102e;display:flex;align-items:center;padding:0 60px;gap:34px">
 <div style="width:150px;height:30px;border-radius:6px;background:rgba(255,255,255,.92)"></div><div style="flex:1"></div>
 ${[90, 120, 80].map((w) => `<div style="width:${w}px;height:12px;border-radius:6px;background:rgba(255,255,255,.55)"></div>`).join('')}</div>
<div style="width:1080px;margin:34px auto 0;background:#fff;border-radius:18px;padding:44px 60px;box-shadow:0 2px 10px rgba(0,0,0,.06)">
 <div style="font-weight:800;font-size:46px;margin-bottom:28px">Klage over kontrolafgift</div>
 ${st === 3 ? `<div style="text-align:center;padding:110px 0 140px"><div style="width:120px;height:120px;border-radius:50%;background:#1f9d55;color:#fff;font-size:80px;line-height:120px;margin:0 auto 30px">✓</div>
   <div style="font-weight:800;font-size:44px">Tak. Din klage er sendt.</div></div>` : `
 <div style="display:flex;gap:30px">${[['Navn', 'Anna Andersen'], ['Afgiftsnummer', '123 456 789']].map(([k, v]) => `<div style="flex:1"><div style="font-size:24px;color:#5b6670;margin-bottom:8px">${k}</div>
  <div style="height:62px;border:2px solid #c9cfd4;border-radius:10px;font-size:28px;line-height:62px;padding-left:18px">${v}</div></div>`).join('')}</div>
 <div style="font-size:24px;color:#5b6670;margin:26px 0 8px">Din klage</div>
 <div style="height:330px;border:2px solid ${st === 0 ? '#3b82f6' : '#c9cfd4'};border-radius:10px;padding:18px 22px;font-size:23px;line-height:1.45;overflow:hidden;position:relative">
  ${st === 0 ? '<span style="display:inline-block;width:3px;height:30px;background:#1d2328;vertical-align:middle"></span>' : para}
  ${st >= 1 ? '<div style="position:absolute;left:0;right:0;bottom:0;height:90px;background:linear-gradient(transparent,#fff)"></div>' : ''}</div>
 <div style="margin-top:28px;display:flex;justify-content:flex-end;position:relative">
  <div style="background:${st === 2 ? '#1d3f73' : '#2a5db0'};color:#fff;font-weight:700;font-size:32px;padding:20px 64px;border-radius:12px;transform:scale(${st === 2 ? 0.96 : 1})">Send</div>
  ${st >= 1 ? `<svg style="position:absolute;right:${st === 2 ? 70 : 150}px;top:${st === 2 ? 40 : 70}px" width="44" height="60" viewBox="0 0 22 30"><path d="M1 1 L1 23 L7 18 L11 28 L15 26 L11 17 L19 17 Z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>` : ''}
 </div>`}
</div></body></html>`;
const ring = `<html><body style="margin:0;width:256px;height:256px;background:transparent"><div style="position:absolute;left:28px;top:28px;width:200px;height:200px;border-radius:50%;
 background:radial-gradient(circle,rgba(255,255,255,.55) 0 30%,rgba(255,255,255,.25) 45%,rgba(255,255,255,0) 70%)"></div></body></html>`;
const black = `<html><body style="margin:0;width:828px;height:1748px;background:#050607"></body></html>`;
const b = await chromium.launch(); const p = await b.newPage();
async function shoot(html, w, h, file, omit = false) { await p.setViewportSize({ width: w, height: h }); await p.setContent(html); await p.waitForTimeout(80);
  await p.screenshot({ path: path.join(OUT, file), omitBackground: omit }); console.log(file); }
await shoot(slip, 800, 1440, 'slip.png', true);
for (const st of [0, 1, 2, 3]) await shoot(form(st), 1600, 1000, `form.${st}.png`);
await shoot(ring, 256, 256, 'tapring.png', true);
await shoot(black, 828, 1748, 'phone.000.png');
await b.close();
