// Resumable driver for the Blender plates of the English long video (ported from the Danish video's driver).
// Renders every render id that is not finished yet, one Blender process per id (a fresh, smaller scene each time),
// so a crash or a Windows restart only loses the shot in progress. Run it again and it picks up where it stopped.
//
//   node tools/render_all.mjs                      (from reels/long-en-public-transport)
//   env: BLENDER=path to blender(.exe)  FFPROBE=path to ffprobe(.exe)  RES=100  SAMPLES=16
//        SEQMB=id,id,...  render these straight in seqmb mode (crash-safe with motion blur)
//        REDO=id,id,...|all  once: rename these ids' existing out/<id>.mp4 to .stale.mp4 (renders made from older code)
//        REDO_TAG=name    scopes 'once' to this tag, so a later fix can redo ids an earlier run already redid
// On Windows it waits while Roblox runs (Roblox on the GPU crashed Blender before); it never closes it.
//
// Finished means: out/<id>.mp4 with exactly the shot's frame count, or out/<id>/ holding every frame as a jpg.
// anim (motion blur, one mp4) is tried twice; after two failures the id falls back to seqmb (same blur, 5 renders
// per frame, resumes per frame). A broken mp4 is renamed to .bad, never deleted.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BL = path.join(ROOT, 'blender');
const OUT = path.join(BL, 'out');
const BLENDER = process.env.BLENDER || 'blender';
const FFPROBE = process.env.FFPROBE || 'ffprobe';
const RES = process.env.RES || '100', SAMPLES = process.env.SAMPLES || '16';
// EXTRA='look=1' passes key=value flags to shots.py (look=1: the pro look, Cycles; SAMPLES then means Cycles samples)
const EXTRA = (process.env.EXTRA || '').split(/\s+/).filter(Boolean);
// FPS_EST: frames per second the STOP_AT check assumes (EEVEE about 2.5; Cycles at 128 samples about 0.08)
const FPS_EST = parseFloat(process.env.FPS_EST || (EXTRA.some(x => x.startsWith('look=') && x !== 'look=0') ? '0.08' : '2.5'));
const SEQMB = new Set((process.env.SEQMB || '').split(',').map(s => s.trim()).filter(Boolean));
const REDO = (process.env.REDO || '').split(',').map(s => s.trim()).filter(Boolean);
const LOG = path.join(BL, 'render_all.log');
const log = (...a) => { const l = new Date().toISOString() + ' ' + a.join(' '); console.log(l); fs.appendFileSync(LOG, l + '\n'); };

function blender(args) {
  const r = spawnSync(BLENDER, ['-b', '--python', path.join(BL, 'shots.py'), '--', ...args], { cwd: BL, encoding: 'utf8', maxBuffer: 1 << 28 });
  return { code: r.status, out: (r.stdout || '') + (r.stderr || '') };
}
function mp4Frames(f) {
  const r = spawnSync(FFPROBE, ['-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], { encoding: 'utf8' });
  const n = parseInt((r.stdout || '').trim(), 10); return Number.isFinite(n) ? n : -1;
}
function status(id, n) {
  const mp4 = path.join(OUT, id + '.mp4'), dir = path.join(OUT, id);
  if (fs.existsSync(dir)) {
    const have = fs.readdirSync(dir).filter(x => /^\d{5}\.jpg$/.test(x) && fs.statSync(path.join(dir, x)).size > 0).length;
    if (have === n) return 'done-seq';
    return 'partial-seq ' + have + '/' + n;
  }
  if (fs.existsSync(mp4)) { const k = mp4Frames(mp4); return k === n ? 'done' : 'bad ' + k + '/' + n; }
  return 'missing';
}

const spans = {};
for (const l of blender(['spans']).out.split(/\r?\n/)) { const m = l.match(/^SPAN (\S+) (\d+) (\d+)/); if (m) spans[m[1]] = +m[3] - +m[2]; }
const ids = Object.keys(spans);
if (ids.length !== 42) log('WARNING: expected 42 render ids, got', ids.length);
const stateFile = path.join(BL, 'render_all.json');
const state = fs.existsSync(stateFile) ? JSON.parse(fs.readFileSync(stateFile, 'utf8')) : { fails: {}, mode: {} };
const save = () => fs.writeFileSync(stateFile, JSON.stringify(state, null, 1));
state.redone = state.redone || {};
const TAG = process.env.REDO_TAG || '';          // a new tag (e.g. the commit) makes REDO apply again to ids redone by an earlier run
for (const id of (REDO.length === 1 && REDO[0] === 'all') ? ids : REDO) {
  const f = path.join(OUT, id + '.mp4'), key = TAG ? TAG + ':' + id : id, sq = path.join(OUT, id);
  if (!state.redone[key]) {
    if (fs.existsSync(f)) { fs.renameSync(f, path.join(OUT, id + (TAG ? '.stale-' + TAG : '.stale') + '.mp4')); log(id, 'old render renamed to .stale'); }
    if (fs.existsSync(sq)) { fs.renameSync(sq, sq + (TAG ? '.stale-' + TAG : '.stale')); log(id, 'old frame folder renamed'); }
    delete state.mode[id]; delete state.fails[id];
  }
  state.redone[key] = true;
}
save();
function robloxRunning() {
  if (process.platform !== 'win32') return false;
  const r = spawnSync('tasklist', ['/FO', 'CSV', '/NH'], { encoding: 'utf8' });
  return /roblox/i.test(r.stdout || '');
}
function waitForRoblox() {
  let said = false;
  while (robloxRunning()) {
    if (!said) { log('Roblox is running: waiting until it is closed (checks every 2 min)'); said = true; }
    spawnSync(process.execPath, ['-e', 'setTimeout(() => {}, 120000)']);
  }
  if (said) log('Roblox closed: going on');
}

// STOP_AT=HH:MM (local): don't start a shot that would not finish by then (est. 2.5 fps + 1 min load); a file
// blender/render_all.stop does the same at once. Either way it writes 'Paused' to render_stage.txt and exits; run again to resume.
const STAGE = path.join(BL, 'render_stage.txt'), STOPF = path.join(BL, 'render_all.stop');
if (fs.existsSync(STAGE) && /^Paused/.test(fs.readFileSync(STAGE, 'utf8'))) fs.unlinkSync(STAGE);
function stopAt() {
  const m = (process.env.STOP_AT || '').match(/^(\d{1,2}):(\d{2})$/); if (!m) return null;
  const d = new Date(); d.setHours(+m[1], +m[2], 0, 0); return d.getTime();
}
function pause(why) {
  const left = ids.filter(id => !status(id, spans[id]).startsWith('done'));
  fs.writeFileSync(STAGE, 'Paused\n' + why + '; ' + left.length + ' shots left, resumes when run again\n');
  log('PAUSED', why, '- left:', left.join(' ')); save(); process.exit(3);
}
for (const id of ids) {
  const n = spans[id];
  if (!status(id, n).startsWith('done')) {
    if (fs.existsSync(STOPF)) pause('stop file');
    const sa = stopAt(); if (sa && Date.now() + (n / FPS_EST + 60) * 1000 > sa) pause('STOP_AT ' + process.env.STOP_AT);
  }
  for (let attempt = 0; attempt < 4; attempt++) {
    let st = status(id, n);
    if (st.startsWith('done')) break;
    if (st.startsWith('bad')) { const f = path.join(OUT, id + '.mp4'); fs.renameSync(f, f + '.' + Date.now() + '.bad'); log(id, st, '-> renamed to .bad'); }
    const useSeq = SEQMB.has(id) || st.startsWith('partial-seq') || (state.fails[id] || 0) >= 2;
    const mode = useSeq ? 'seqmb' : 'anim';
    waitForRoblox();
    const t = Date.now(); log(id, 'start', mode, n, 'frames');
    const r = blender([mode, RES, SAMPLES, id, ...EXTRA]);
    st = status(id, n);
    log(id, mode, 'exit', r.code, st, Math.round((Date.now() - t) / 1000) + ' s');
    state.mode[id] = mode;
    if (!st.startsWith('done')) {
      state.fails[id] = (state.fails[id] || 0) + 1;
      fs.writeFileSync(path.join(BL, 'render_all_' + id + '.err.txt'), r.out.slice(-20000));
    }
    save();
  }
}
const left = ids.filter(id => !status(id, spans[id]).startsWith('done'));
log('SUMMARY', ids.length - left.length + '/' + ids.length, 'done;', left.length ? 'left: ' + left.join(' ') + ' (run again)' : 'all done');
log('MODES', JSON.stringify(state.mode));
process.exit(left.length ? 1 : 0);
