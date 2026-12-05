# storyrun.py: resumable frame renderer for the front-page scroll story (Blender 5.3, Cycles).
#
# story.py builds the scene and poses it; this file renders it, frame by frame, so the job can be stopped
# at any time (a Reel's turn on the PC comes first) and started again with the same command.
#
# story.py must:
#   import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import storyrun
#   def build(): ...  -> dict of the objects pose() needs; must create cameras named 'cam_d' and 'cam_m'
#   def pose(S, u, size): ...  u = 0..1 through the whole story, size = 'd' or 'm'; places everything incl. that camera
#   storyrun.main(build, pose)
#
# Command (Windows, from the scroll-story folder):
#   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P story.py -- <mode> <size> [gpu] [key=value ...] [u ...]
#   mode  stills   test stills at the u values given (default: the middle of each beat), file st-<size>-<u>.png
#         preview  every frame at half size and low samples, for the motion check
#         final    every frame at full size, PNG master + WebP q92 copy
#   size  d = desktop 1600 x 1000, 168 frames;  m = phone 900 x 1300, 120 frames
#   gpu   render on the RTX card (OptiX, else CUDA); without it, the CPU
#   key=value overrides: samples=N, res=N (percent), work=<folder>
#
# Output: <work>/<mode>-<size>/0001.png ... (work defaults to the env var SITE_RENDER_WORK, else ./work).
# Resume: a frame whose file exists is skipped. Each frame is written to a .tmp file and renamed when complete,
# so a frame cut off by a stop is simply rendered again. To pause cleanly, create an empty file named STOP in
# <work>; the run stops after the current frame (delete STOP before starting again). progress.json in each
# output folder has frames done, seconds per frame and an estimate of the time left.
# If the env var RENDER_STATUS_FILE is set, the same progress goes there too (the PC queue's current.json), every ~2 min.
import bpy, os, sys, time, json, math, datetime

SIZES = {'d': (1600, 1000, 168), 'm': (900, 1300, 120)}
BEATS = 7
MODES = {'stills': dict(res=100, samples=64), 'preview': dict(res=50, samples=24), 'final': dict(res=100, samples=128)}


def _args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if len(argv) < 2 or argv[0] not in MODES or argv[1] not in SIZES:
        raise SystemExit('usage: blender -b -P story.py -- stills|preview|final d|m [gpu] [samples=N] [res=N] [work=DIR] [u ...]')
    mode, size = argv[0], argv[1]
    opt = dict(MODES[mode]); opt['gpu'] = False; opt['work'] = os.environ.get('SITE_RENDER_WORK') or os.path.join(os.getcwd(), 'work')
    us = []
    for a in argv[2:]:
        if a == 'gpu': opt['gpu'] = True
        elif '=' in a:
            k, v = a.split('=', 1); opt[k] = v if k == 'work' else int(v)
        else: us.append(float(a))
    return mode, size, opt, us


def _device(sc, want_gpu):
    sc.render.engine = 'CYCLES'
    if not want_gpu: sc.cycles.device = 'CPU'; return 'CPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = kind; prefs.get_devices()
            gpus = [dv for dv in prefs.devices if dv.type == kind]
        except Exception:
            gpus = []
        if gpus:
            for dv in prefs.devices: dv.use = dv.type == kind
            sc.cycles.device = 'GPU'
            return kind + ': ' + ', '.join(dv.name for dv in gpus)
    print('WARNING: gpu asked for but none found, rendering on the CPU')
    sc.cycles.device = 'CPU'; return 'CPU'


def _save(sc, path, fmt, quality=90):
    st = sc.render.image_settings
    st.file_format = fmt; st.color_mode = 'RGB'
    if fmt == 'PNG': st.color_depth = '8'; st.compression = 15
    else: st.quality = quality
    tmp = path + '.tmp'
    bpy.data.images['Render Result'].save_render(tmp, scene=sc)
    os.replace(tmp, path)


STATUS_FILE = os.environ.get('RENDER_STATUS_FILE')   # Mads's PC queue progress bar reads this (set in the brief)
_status_t = [0.0]


def _iso(ts=None):
    d = datetime.datetime.fromtimestamp(ts if ts is not None else time.time()).astimezone()
    return d.isoformat(timespec='seconds')


def status(job, stage, done, total, started, eta_s=None, note='', force=False):
    """Writes the queue's current.json (UTF-8) at most every ~2 minutes, or now with force=True. Never fails the render."""
    if not STATUS_FILE or (not force and time.time() - _status_t[0] < 120): return
    _status_t[0] = time.time()
    data = dict(job=job, stage=stage, frames_done=done, frames_total=total, started=_iso(started), updated=_iso(),
                eta=_iso(time.time() + eta_s) if eta_s is not None else None, note=note)
    try:
        os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
        tmp = STATUS_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATUS_FILE)
    except Exception as e:
        print('status file not written:', e)


def main(build, pose):
    mode, size, opt, us = _args()
    S = build()
    sc = bpy.context.scene                     # after build(): build() may reset the file
    cam = bpy.data.objects.get('cam_' + size)
    if cam is None: raise SystemExit('story.py must create a camera named cam_' + size)
    sc.camera = cam
    W, H, N = SIZES[size]
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = opt['res']
    dev = _device(sc, opt['gpu'])
    sc.cycles.samples = opt['samples']; sc.cycles.use_denoising = True
    sc.render.film_transparent = False
    sc.render.use_motion_blur = False          # every frame is a still the reader may stop on
    try: sc.render.use_persistent_data = True  # keeps the scene on the GPU between frames
    except Exception: pass
    out = os.path.join(opt['work'], ('%s-%s' % (mode, size)) if mode != 'stills' else 'stills')
    os.makedirs(out, exist_ok=True)
    stop = os.path.join(opt['work'], 'STOP')
    print('storyrun: mode=%s size=%s %dx%d at %d%%, %d samples, device %s, out %s' % (mode, size, W, H, opt['res'], opt['samples'], dev, out))

    JOB = 'Website scroll story'; SIZE_NAME = {'d': 'desktop', 'm': 'phone'}[size]
    started = time.time()
    if mode == 'stills':
        us = us or [(b + 0.5) / BEATS for b in range(BEATS)]
        for k, u in enumerate(us):
            status(JOB, 'Building scene', k, len(us), started, note='test stills, %s' % SIZE_NAME, force=(k == 0))
            path = os.path.join(out, 'st-%s-%.3f.png' % (size, u))
            pose(S, u, size); bpy.context.view_layer.update()
            t0 = time.time(); bpy.ops.render.render()
            _save(sc, path, 'PNG'); print('still', path, round(time.time() - t0, 1), 's')
        status(JOB, 'Building scene', len(us), len(us), started, note='test stills done, %s' % SIZE_NAME, force=True)
        return

    prog_path = os.path.join(out, 'progress.json')
    times = []
    STAGE = 'Preview 12 fps' if mode == 'preview' else 'Final frames'
    n_done = lambda: len([f for f in os.listdir(out) if f.endswith('.png')])
    status(JOB, STAGE, n_done(), N, started, note='%s, starting' % SIZE_NAME, force=True)
    for i in range(N):
        if os.path.exists(stop):
            print('STOP file found: stopping before frame %d. Delete %s and run the same command to go on.' % (i + 1, stop)); break
        png = os.path.join(out, '%04d.png' % (i + 1))
        webp = os.path.join(out, '%04d.webp' % (i + 1))
        if os.path.exists(png) and (mode != 'final' or os.path.exists(webp)): continue
        u = i / (N - 1)
        pose(S, u, size); bpy.context.view_layer.update()
        t0 = time.time(); bpy.ops.render.render()
        if mode == 'final': _save(sc, webp, 'WEBP', 92)
        _save(sc, png, 'PNG')
        times.append(time.time() - t0)
        done = len([f for f in os.listdir(out) if f.endswith('.png')])
        spf = sum(times[-10:]) / len(times[-10:])
        json.dump(dict(mode=mode, size=size, frames=N, done=done, sec_per_frame=round(spf, 1), eta_min=round((N - done) * spf / 60, 1),
                       samples=opt['samples'], res=opt['res'], device=dev, updated=time.strftime('%Y-%m-%d %H:%M:%S')),
                  open(prog_path, 'w'), indent=1)
        print('frame %d/%d  %.1f s  (%d done)' % (i + 1, N, times[-1], done))
        status(JOB, STAGE, done, N, started, eta_s=(N - done) * spf, note='%s, %.0f s per frame' % (SIZE_NAME, spf))
    done = n_done()
    print('storyrun: %d of %d frames in %s' % (done, N, out) + ('  ALL DONE' if done == N else ''))
    if done < N:
        status(JOB, STAGE, done, N, started, note='%s, paused' % SIZE_NAME, force=True)
    elif mode == 'preview':
        status(JOB, 'Waiting for review' if size == 'm' else STAGE, done, N, started,
               note='desktop preview done, phone next' if size == 'd' else 'previews done, waiting for the go on finals', force=True)
    else:
        other = os.path.join(opt['work'], 'final-' + ('m' if size == 'd' else 'd'))
        both = os.path.isdir(other) and len([f for f in os.listdir(other) if f.endswith('.png')]) == SIZES['m' if size == 'd' else 'd'][2]
        status(JOB, 'Done' if both else STAGE, done, N, started,
               note='all final frames done' if both else '%s finals done, %s next' % (SIZE_NAME, 'phone' if size == 'd' else 'desktop'), force=True)
