// Progress file for Mads's PC-queue progress bar (Danish long video). Runs BESIDE render_all.mjs and only reads
// files; it never touches the render. Every 2 minutes it writes
// OneDrive\Afgiftsklage\Video\render-status\current.json (UTF-8), the same format as the English job.
//
//   start "status" /b node tools\render_status.mjs          (from long\01-check-ind-da, before render_all)
//   env: FFPROBE      path to ffprobe(.exe)
//        STATUS_FILE  where to write (default C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json)
//        SPF          measured seconds per frame (default 25.1, pro look at 256 samples on the 3060 Ti); used until
//                     30 minutes of NEW frames exist. Frames already on disk at start (a resume) never count as speed.
//        JOB, DONE_NOTE  the job title and the note shown when it is done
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
const SPF = parseFloat(process.env.SPF || '25.1'), WORST = 1.3, WARM_MIN = 30;
const JOB = process.env.JOB || 'Danish long video, pro look', DONE_NOTE = process.env.DONE_NOTE || 'check-ind-da-pro.mp4 is in OneDrive';
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
function nice(d) { const p = n => String(n).padStart(2, '0'); return DAYS[d.getDay()] + ' ' + d.getDate() + ' ' + MON[d.getMonth()] + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); }
function span(h) { return h >= 24 ? Math.floor(h / 24) + ' d ' + Math.round(h % 24) + ' h' : Math.round(h) + ' h'; }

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
let doneAt = null, base = null;   // base: frames already on disk at the first tick (a resume)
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
  if (base === null && ids.length) base = framesDone;
  const mins = (Date.now() - started.getTime()) / 60000, fresh = framesDone - (base || 0);
  let eta = null, etaWorst = null, left = '';
  if (stage === 'Done') eta = etaWorst = iso(new Date());
  else if (stage === 'Rendering shots') {
    // speed from frames rendered since this script started only; the measured SPF until 30 min of new frames exist
    const spf = fresh > 0 && fresh * SPF / 60 >= WARM_MIN && mins > 0 ? mins * 60 / fresh : SPF;
    const restMin = (total - framesDone) * spf / 60 + AFTER_MIN;
    const e = new Date(Date.now() + restMin * 60000), w = new Date(Date.now() + restMin * WORST * 60000);
    eta = iso(e); etaWorst = iso(w);
    left = ' · ' + spf.toFixed(1) + ' s/frame · about ' + span(restMin / 60) + ' of rendering left: ' + nice(e) + ' (worst ' + nice(w) + ')';
  } else if (stage !== 'Starting') { eta = iso(new Date(Date.now() + AFTER_MIN * 0.6 * 60000)); etaWorst = iso(new Date(Date.now() + AFTER_MIN * WORST * 60000)); }
  const busy = per.find(([id, k]) => k < spans[id]);
  const note = stage === 'Rendering shots' ? (busy ? 'Now: ' + busy[0] : '') + left : stage === 'Done' ? DONE_NOTE : stage;
  const st = { job: JOB, stage, frames_done: framesDone, frames_total: total, shots_done: shotsDone, shots_total: ids.length,
               started: iso(started), updated: iso(new Date()), eta, eta_worst: etaWorst, note };
  try {
    fs.mkdirSync(path.dirname(FILE), { recursive: true });
    fs.writeFileSync(FILE + '.tmp', JSON.stringify(st, null, 1), 'utf8'); fs.renameSync(FILE + '.tmp', FILE);
  } catch (e) { console.error('status write failed:', e.message); }
  if (stage === 'Done') { doneAt = doneAt || Date.now(); if (Date.now() - doneAt > 10 * 60000) process.exit(0); }
}
tick();
setInterval(tick, 120000);
