# pipeline3d/longform/preview.py: the whole video as a small, honest preview, in one command, on a machine with no GPU.
#
#   python3 pipeline3d/longform/preview.py reels/20-foer-ni
#   R20_ALIVE=0 python3 pipeline3d/longform/preview.py reels/20-foer-ni --step 2
#
# Why: a full-length preview is the place to decide story, pace and camera, before the PC spends a night on the final
# frames. 70 of the PC's hours in December went to direction notes given after a finished render. The preview is
# Cycles at a quarter of the size with 8 samples, because that picture shows the same faults as the final one (black
# eyes, a flat cabin, a hand through a seat). EEVEE is slower here and hides them.
#
# What it does:
#   1. asks the scene for its render ids and frame spans            (<video>/blender/shots.py -- spans)
#   2. renders every frame with the runner's seq mode, split over --jobs workers, into <video>/blender/preview/<id>/
#      (never into out/, where the final frames live). A stopped run resumes: finished frames are skipped.
#   3. joins the frames to preview/plate.mp4
#   4. if the video has a Remotion overlay (remotion/render.mjs and a composition whose id ends in "Plate"), renders
#      the overlay (captions, cards, end card) over that plate. The plate file the overlay reads is put back afterwards.
#   5. adds sound/mix.flac when it exists, and writes preview/preview.mp4 and preview/sheet.jpg (one frame per shot)
#
# Flags: --pct 25 --samples 8 (picture), --step 1 (2 = every second frame, held twice: half the time, 15 pictures a
# second), --jobs N (default: one per 6.5 GB of free memory, at most cores - 1), --ids a b c (only these render ids), --no-overlay, --no-sound, --py <python with bpy>
# (default ~/bpyenv/bin/python, or "blender" for `blender -b --python`). Everything after a bare -- goes to shots.py
# as it stands (look=1 is always added).
#
# Time: the picture itself is about 4 s a frame on four cloud cores; posing the people costs more than that when their
# fingers are alive (13-20 s a frame). A video that has a "steady fingers" switch for dry runs (R20_ALIVE=0,
# R21_STEADY=1 ...) should get it in the environment of this command; the workers inherit it. A 1,150 frame Reel is
# then roughly 1.5 to 2 h with two workers, half of that with --step 2 (an estimate from 45 frames of Reel 20 at
# about 12 s each, not yet a measured full run).
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time

def sh(cmd, **kw): return subprocess.run(cmd, **kw)

def main():
    argv = sys.argv[1:]; extra = []
    if '--' in argv: i = argv.index('--'); argv, extra = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--pct', type=int, default=25)
    ap.add_argument('--samples', type=int, default=8); ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--jobs', type=int, default=0); ap.add_argument('--ids', nargs='*'); ap.add_argument('--comp')
    ap.add_argument('--no-overlay', action='store_true'); ap.add_argument('--no-sound', action='store_true')
    ap.add_argument('--py', default=os.path.expanduser('~/bpyenv/bin/python'))
    a = ap.parse_args(argv)
    V = os.path.abspath(a.video); B = os.path.join(V, 'blender'); shots = os.path.join(B, 'shots.py')
    if not os.path.isfile(shots): sys.exit('no blender/shots.py under ' + V)
    FF = os.environ.get('FFMPEG', 'ffmpeg'); P = os.path.join(B, 'preview'); os.makedirs(P, exist_ok=True)
    run_py = [a.py, '-b', '--python', shots, '--'] if os.path.basename(a.py).lower().startswith('blender') else [a.py, shots, '--']
    t0 = time.time()

    # 1. spans
    r = sh(run_py + ['spans'], capture_output=True, text=True, cwd=B)
    spans = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in re.finditer(r'^SPAN (\S+) (\d+) (\d+)$', r.stdout, re.M)]
    if not spans: sys.exit('shots.py -- spans printed no SPAN lines:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    if a.ids: spans = [s for s in spans if s[0] in a.ids]
    fps = 30
    tl = os.path.join(V, 'remotion', 'src', 'timeline.json')
    if os.path.isfile(tl): fps = json.load(open(tl)).get('fps', 30)
    want = {rid: list(range(f0, f1, a.step)) for rid, f0, f1 in spans}
    todo = {rid: [f for f in fs if not os.path.isfile(os.path.join(P, rid, '%05d.jpg' % f))] for rid, fs in want.items()}
    n_todo = sum(len(v) for v in todo.values()); print('PREVIEW', len(spans), 'render ids,', sum(len(v) for v in want.values()), 'frames,', n_todo, 'to render')

    # 2. render, the heaviest ids first, spread over the workers. A worker the system stops for memory (exit -9: one
    #    Reel 20 scene takes 5.5 GB) is not a fault of the scene: the frames left are rendered again with one worker fewer.
    def left_of(rid): return [f for f in want[rid] if not os.path.isfile(os.path.join(P, rid, '%05d.jpg' % f))]
    njobs = a.jobs
    if njobs <= 0:
        try: gb = [int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable')][0] / 1e6
        except Exception: gb = 8.0
        njobs = max(1, min((os.cpu_count() or 2) - 1, int(gb / 6.5)))
    while n_todo:
        todo = {rid: left_of(rid) for rid in want}; todo = {r_: v for r_, v in todo.items() if v}
        if not todo: break
        jobs = [[] for _ in range(njobs)]; load = [0] * njobs
        for rid in sorted(todo, key=lambda r_: -len(todo[r_])):
            k = load.index(min(load)); jobs[k].append(rid); load[k] += len(todo[rid])
        procs = []
        for k, ids in enumerate(jobs):
            if not ids: continue
            env = dict(os.environ, LKIT_OUTDIR='preview', LKIT_TAG='_preview%d' % k, SEQ_STEP=str(a.step))
            log = open(os.path.join(P, 'worker%d.log' % k), 'a')
            procs.append((k, ids, subprocess.Popen(run_py + ['seq', str(a.pct), str(a.samples)] + ids + ['look=1'] + extra, cwd=B, env=env, stdout=log, stderr=subprocess.STDOUT)))
            print('  worker', k, ' '.join(ids), '(%d frames)' % load[k], flush=True)
        last = time.time(); n_run = sum(load); t1 = time.time()
        while any(p.poll() is None for _, _, p in procs):
            time.sleep(5)
            if time.time() - last > 120:
                left = sum(len(left_of(rid)) for rid in want); done = n_run - left; el = time.time() - t1; last = time.time()
                print('  %d of %d frames, %.0f min so far, about %.0f min left' % (done, n_run, el / 60, el / max(done, 1) * left / 60), flush=True)
        bad = [(k, p.returncode) for k, _, p in procs if p.returncode]
        if any(rc != -9 for _, rc in bad) or (bad and njobs == 1):
            sys.exit('PREVIEW FAILED: worker %s stopped with an error, see %s' % (', '.join('%d (exit %d)' % b for b in bad), os.path.join(P, 'worker<n>.log')))
        if bad: njobs -= 1; print('  a worker ran out of memory: going on with %d' % njobs, flush=True)
    missing = ['%s/%05d' % (rid, f) for rid, fs in want.items() for f in fs if not os.path.isfile(os.path.join(P, rid, '%05d.jpg' % f))]
    if missing: sys.exit('PREVIEW FAILED: %d frames missing, first %s' % (len(missing), ', '.join(missing[:8])))

    # 3. one numbered sequence (a held frame is linked step times), then the plate
    tmp = tempfile.mkdtemp(prefix='prev_'); k = 0; firsts = []
    for rid, f0, f1 in spans:
        firsts.append(os.path.join(P, rid, '%05d.jpg' % want[rid][len(want[rid]) // 2]))
        for f in range(f0, f1):
            src = os.path.join(P, rid, '%05d.jpg' % (f0 + (f - f0) // a.step * a.step)); dst = os.path.join(tmp, '%05d.jpg' % k); k += 1
            try: os.link(src, dst)
            except OSError: shutil.copyfile(src, dst)
    plate = os.path.join(P, 'plate.mp4')
    sh([FF, '-v', 'error', '-y', '-framerate', str(fps), '-start_number', '0', '-i', os.path.join(tmp, '%05d.jpg'), '-pix_fmt', 'yuv420p',
        '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-r', str(fps), plate], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    n = len(firsts); cols = min(n, 7)
    sh([FF, '-v', 'error', '-y'] + sum((['-i', f] for f in firsts), []) + ['-filter_complex', '%sxstack=inputs=%d:layout=%s' % (
        ''.join('[%d:v]' % i for i in range(n)), n, '|'.join('%s_%s' % ('+'.join(['w0'] * (i % cols)) or '0', '+'.join(['h0'] * (i // cols)) or '0') for i in range(n))),
        '-frames:v', '1', os.path.join(P, 'sheet.jpg')] if n > 1 else [FF, '-v', 'error', '-y', '-i', firsts[0], os.path.join(P, 'sheet.jpg')])
    picture = plate

    # 4. the overlay, when the video has one and all its frames are there
    R = os.path.join(V, 'remotion'); root = os.path.join(R, 'src', 'Root.tsx'); comp = a.comp
    if not comp and os.path.isfile(root):
        m = re.findall(r'id=["\']([A-Za-z0-9_-]*Plate)["\']', open(root).read()); comp = m[0] if m else None
    if not a.no_overlay and not a.ids and comp and os.path.isfile(os.path.join(R, 'render.mjs')):
        pub = os.path.join(R, 'public', 'plate.mp4'); keep = pub + '.before-preview'
        if os.path.isfile(pub): os.replace(pub, keep)
        try:
            os.makedirs(os.path.dirname(pub), exist_ok=True); shutil.copyfile(plate, pub)
            if not os.path.isdir(os.path.join(R, 'node_modules')): sh(['npm', 'install', '--no-audit', '--no-fund'], cwd=R, check=True)
            inst = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'install.sh')     # the asset kit helper a Reel's overlay imports
            if not os.path.isfile(os.path.join(R, 'src', 'kit.tsx')) and os.path.isfile(inst): sh(['bash', inst, R])
            ov = os.path.join(P, 'overlay.mp4')
            if sh(['node', 'render.mjs', comp, ov], cwd=R).returncode == 0 and os.path.isfile(ov): picture = ov
            else: print('  overlay failed, the preview is the bare picture')
        finally:
            if os.path.isfile(pub): os.remove(pub)
            if os.path.isfile(keep): os.replace(keep, pub)
    elif not a.no_overlay: print('  no overlay step (no remotion/render.mjs with a ...Plate composition, or only some ids rendered)')

    # 5. sound, and a file small enough to watch on a phone (720 wide; the overlay alone comes out at over 100 MB)
    out = os.path.join(P, 'preview.mp4'); mix = os.path.join(V, 'sound', 'mix.flac')
    enc = ['-vf', 'scale=720:-2:flags=lanczos', '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast', '-pix_fmt', 'yuv420p']
    if not a.no_sound and not a.ids and os.path.isfile(mix):
        sh([FF, '-v', 'error', '-y', '-i', picture, '-i', mix, '-map', '0:v', '-map', '1:a'] + enc + ['-c:a', 'aac', '-b:a', '160k', '-shortest', out], check=True)
    else:
        sh([FF, '-v', 'error', '-y', '-i', picture] + enc + ['-an', out], check=True)
        if not a.no_sound: print('  no sound added (no sound/mix.flac, or only some ids rendered)')
    print('PREVIEW DONE %s (%d frames, %.0f min) sheet %s' % (out, k, (time.time() - t0) / 60, os.path.join(P, 'sheet.jpg')))

if __name__ == '__main__': main()
