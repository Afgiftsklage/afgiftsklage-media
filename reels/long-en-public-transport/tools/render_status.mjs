// Progress file for Mads's PC-queue progress bar. Runs BESIDE render_all.mjs and only reads files; it never touches
// the render. Every 2 minutes it writes OneDrive\Afgiftsklage\Video\render-status\current.json (UTF-8).
//
//   start "status" /b node tools\render_status.mjs          (from reels\long-en-public-transport, before render_all)
//   env: IDS=id,id,...   the shots of this run (default: all shots of the timeline)
//        STATUS_FILE     where to write (default C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json)
//
// Stage: "Rendering shots" until every listed shot is finished; after that it reads blender\render_stage.txt, a
// one-line file the runner writes when it moves on ("Joining plates", "Overlays (Remotion)", "Sound + checks", "Done").
// The loop stops by itself 10 minutes after the stage is "Done".
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BL = path.join(ROOT, 'blender'), OUT = path.join(BL, 'out');
const FFPROBE = process.env.FFPROBE || 'ffprobe';

const FILE = process.env.STATUS_FILE || 'C:\\Users\\madso\\OneDrive\\Afgiftsklage\\Video\\render-status\\current.json';
const AFTER_MIN = 25;      // join + Remotion overlays + sound and checks, measured on cut 4.1 (rough)

const tl = JSON.parse(fs.readFileSync(path.join(ROOT, 'remotion', 'src', 'timeline.json'), 'utf8'));
const IDS = (process.env.IDS || tl.shots.map(x => x.id).join(',')).split(',').map(s => s.trim()).filter(Boolean);   // default: all shots
const span = {};
const pyRound = x => { const f = Math.floor(x), d = x - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; };   // Python round(): halves go to even, like timeline.py and Blender
for (const s of tl.shots) span[s.id] = pyRound(s.end * 30) - pyRound(s.start * 30);
const total = IDS.reduce((a, id) => a + (span[id] || 0), 0);

function iso(d) {        // local time with offset, e.g. 2026-12-05T21:10:00+01:00
  const off = -d.getTimezoneOffset(), sg = off >= 0 ? '+' : '-', p = n => String(Math.floor(Math.abs(n))).padStart(2, '0');
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + 'T' + p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds()) + sg + p(off / 60) + ':' + p(off % 60);
}
function mp4Frames(f) {
  const r = spawnSync(FFPROBE, ['-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], { encoding: 'utf8' });
  const n = parseInt((r.stdout || '').trim(), 10); return Number.isFinite(n) ? n : -1;
}
function done(id) {      // frames finished for this shot (all of them when it is done)
  const n = span[id], dir = path.join(OUT, id), mp4 = path.join(OUT, id + '.mp4');
  if (fs.existsSync(dir)) return Math.min(n, fs.readdirSync(dir).filter(x => /^\d{5}\.jpg$/.test(x)).length);
  if (fs.existsSync(mp4) && mp4Frames(mp4) === n) return n;
  return 0;
}

const started = new Date();
let doneAt = null;
function tick() {
  const per = IDS.map(id => [id, done(id)]);
  const framesDone = per.reduce((a, [, k]) => a + k, 0), shotsDone = per.filter(([id, k]) => k === span[id]).length;
  let stage = 'Rendering shots', pausedNote = null;
  const sf0 = path.join(BL, 'render_stage.txt');
  const sl = fs.existsSync(sf0) ? fs.readFileSync(sf0, 'utf8').split(/\r?\n/) : [];
  if (/^Paused/.test(sl[0] || '')) { stage = 'Paused'; pausedNote = sl[1] || 'Paused, resumes later'; }
  else if (shotsDone === IDS.length) {
    const sf = path.join(BL, 'render_stage.txt');
    stage = fs.existsSync(sf) ? fs.readFileSync(sf, 'utf8').trim() || 'Joining plates' : 'Joining plates';
  }
  const mins = (Date.now() - started.getTime()) / 60000;
  let eta = null;
  if (stage === 'Done') eta = iso(new Date());
  else if (stage === 'Rendering shots' && framesDone > 0 && mins > 2) {
    const rate = framesDone / mins; eta = iso(new Date(Date.now() + ((total - framesDone) / rate + AFTER_MIN) * 60000));
  } else if (stage !== 'Rendering shots' && stage !== 'Paused') eta = iso(new Date(Date.now() + AFTER_MIN * 0.6 * 60000));
  const busy = per.find(([id, k]) => k < span[id]);
  const note = stage === 'Paused' ? pausedNote : stage === 'Rendering shots' ? (busy ? 'Now: ' + busy[0] : '') : stage === 'Done' ? 'public-transport-en-final-v2.mp4 is in OneDrive' : stage;
  const st = { job: process.env.JOB || 'English long video final v2', stage, frames_done: framesDone, frames_total: total, shots_done: shotsDone, shots_total: IDS.length,
               started: iso(started), updated: iso(new Date()), eta, note };
  try {
    fs.mkdirSync(path.dirname(FILE), { recursive: true });
    fs.writeFileSync(FILE + '.tmp', JSON.stringify(st, null, 1), 'utf8'); fs.renameSync(FILE + '.tmp', FILE);
  } catch (e) { console.error('status write failed:', e.message); }
  if (stage === 'Paused') process.exit(0);          // the last write says Paused; run again with the render to resume
  if (stage === 'Done') { doneAt = doneAt || Date.now(); if (Date.now() - doneAt > 10 * 60000) process.exit(0); }
}
tick();
setInterval(tick, 120000);
