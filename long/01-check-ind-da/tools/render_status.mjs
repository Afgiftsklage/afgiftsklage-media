// Progress file for Mads's PC-queue progress bar (Danish long video). Runs BESIDE render_all.mjs and only reads
// files; it never touches the render. Every 2 minutes it writes
// OneDrive\Afgiftsklage\Video\render-status\current.json (UTF-8), the same format as the English job.
//
//   start "status" /b node tools\render_status.mjs          (from long\01-check-ind-da, before render_all)
//   env: FFPROBE      path to ffprobe(.exe)
//        STATUS_FILE  where to write (default C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json)
//
// The shots and their frame counts come from blender\render_spans.json, which render_all.mjs writes when it starts.
// Stage: "Rendering shots" until every shot is finished; after that it reads blender\render_stage.txt, a one-line file
// the runner writes when it moves on ("Joining plates", "Overlays (Remotion)", "Sound + checks", "Frame comparison",
// "Done"). The loop stops by itself 10 minutes after the stage is "Done".
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BL = path.join(ROOT, 'blender'), OUT = path.join(BL, 'out');
const FFPROBE = process.env.FFPROBE || 'ffprobe';
const FILE = process.env.STATUS_FILE || 'C:\\Users\\madso\\OneDrive\\Afgiftsklage\\Video\\render-status\\current.json';
const AFTER_MIN = 30;      // join + Remotion overlays (7:11) + sound + the frame comparison (rough)

function iso(d) {        // local time with offset, e.g. 2026-12-06T21:10:00+01:00
  const off = -d.getTimezoneOffset(), sg = off >= 0 ? '+' : '-', p = n => String(Math.floor(Math.abs(n))).padStart(2, '0');
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + 'T' + p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds()) + sg + p(off / 60) + ':' + p(off % 60);
}
function mp4Frames(f) {
  const r = spawnSync(FFPROBE, ['-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], { encoding: 'utf8' });
  const n = parseInt((r.stdout || '').trim(), 10); return Number.isFinite(n) ? n : -1;
}
const mp4Cache = {};
function done(id, n) {   // frames finished for this shot (all of them when it is done)
  const dir = path.join(OUT, id), mp4 = path.join(OUT, id + '.mp4');
  if (fs.existsSync(dir)) return Math.min(n, fs.readdirSync(dir).filter(x => /^\d{5}\.jpg$/.test(x)).length);
  if (fs.existsSync(mp4)) {
    const st = fs.statSync(mp4), key = st.size + ':' + st.mtimeMs;
    if (mp4Cache[id] && mp4Cache[id][0] === key) return mp4Cache[id][1];
    const k = mp4Frames(mp4) === n ? n : 0; mp4Cache[id] = [key, k]; return k;
  }
  return 0;
}

const started = new Date();
let doneAt = null;
function tick() {
  const sp = path.join(BL, 'render_spans.json');
  const spans = fs.existsSync(sp) ? JSON.parse(fs.readFileSync(sp, 'utf8')) : {};
  const ids = Object.keys(spans), total = ids.reduce((a, id) => a + spans[id], 0);
  const per = ids.map(id => [id, done(id, spans[id])]);
  const framesDone = per.reduce((a, [, k]) => a + k, 0), shotsDone = per.filter(([id, k]) => k === spans[id]).length;
  let stage = ids.length ? 'Rendering shots' : 'Starting';
  if (ids.length && shotsDone === ids.length) {
    const sf = path.join(BL, 'render_stage.txt');
    stage = fs.existsSync(sf) ? fs.readFileSync(sf, 'utf8').trim() || 'Joining plates' : 'Joining plates';
  }
  const mins = (Date.now() - started.getTime()) / 60000;
  let eta = null;
  if (stage === 'Done') eta = iso(new Date());
  else if (stage === 'Rendering shots' && framesDone > 0 && mins > 2) {
    const rate = framesDone / mins; eta = iso(new Date(Date.now() + ((total - framesDone) / rate + AFTER_MIN) * 60000));
  } else if (stage !== 'Rendering shots' && stage !== 'Starting') eta = iso(new Date(Date.now() + AFTER_MIN * 0.6 * 60000));
  const busy = per.find(([id, k]) => k < spans[id]);
  const note = stage === 'Rendering shots' ? (busy ? 'Now: ' + busy[0] : '') : stage === 'Done' ? 'check-ind-da-final2.mp4 is in OneDrive' : stage;
  const st = { job: 'Danish long video, re-render', stage, frames_done: framesDone, frames_total: total, shots_done: shotsDone, shots_total: ids.length,
               started: iso(started), updated: iso(new Date()), eta, note };
  try {
    fs.mkdirSync(path.dirname(FILE), { recursive: true });
    fs.writeFileSync(FILE + '.tmp', JSON.stringify(st, null, 1), 'utf8'); fs.renameSync(FILE + '.tmp', FILE);
  } catch (e) { console.error('status write failed:', e.message); }
  if (stage === 'Done') { doneAt = doneAt || Date.now(); if (Date.now() - doneAt > 10 * 60000) process.exit(0); }
}
tick();
setInterval(tick, 120000);
