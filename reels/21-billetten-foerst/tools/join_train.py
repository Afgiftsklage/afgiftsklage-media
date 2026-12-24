# tools/join_train.py: the plate for the cut with the new train (brief section 13): the PC's re-rendered frames where there
# are any, the v1 plate everywhere else (v3 frame f = v1 plate frame f + 129 from line 3 on).
#   python3 tools/join_train.py <folder with the new JPGs, searched with its subfolders> <plate-v1.mp4> [out.mp4]
# Two folders split by a comma: the later one wins (train-v1,train-v2-knit: brief 13c, her sleeve in the close-ups).
# Frames in a folder named v1-clock are numbered on the v1 plate's timeline (app, kontrol: 450-541 = 321-412 here).
# Frame 661 (one-frame-661/) had the camera of the shot before: it is now a copy of 662 (= plate-v1 frame 791; both are the same still blur).
# NEW=0-191 python3 ... tests the join with other ranges. Stops with a list if a frame is missing.
# Then (tested 23 Dec 2026 on the old frames: 1,075 frames, worst frame 41 dB PSNR against the booked v3, -16.0 LUFS):
#   once, from the repo root: bash pipeline3d/assets/install.sh reels/21-billetten-foerst/remotion ; npm ci in remotion/
#   in remotion/: FRAMES=0-268 CONC=1 node render.mjs Reel21Plate /tmp/ov_a.mp4 ; also 269-537, 538-806, 807-1074
#   (two at a time on 16 GB: four at once ran out of memory and one died), then join them with ffmpeg -f concat -c copy
#   in the Reel folder: mkdir -p out ; ffmpeg -y -i sound/mix.flac out/mix.wav ; bash tools/finish.sh <joined.mp4> out/reel-21-pro-v4.mp4
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); new, plate = sys.argv[1:3]
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, '..', 'remotion', 'public', 'plate.mp4')
tl = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json'))); FPS = tl['fps']; NF = int(round(tl['duration'] * FPS)); SHIFT = 129
R = [tuple(int(x) for x in r.split('-')) for r in os.environ.get('NEW', '0-191,246-412,661-661,799-1074').split(',')]
have = {}; src = {}
for i, d, sub, fs in ((i, *w) for i, n_ in enumerate(new.split(',')) for w in os.walk(n_)):
    sub[:] = [s for s in sub if s not in ('_sub', 'tests') and not s.startswith(('smoke', 'waist-fix', 'framecheck'))]
    for f in fs:
        if f.endswith('.jpg') and f[:-4].isdigit() and len(f) == 9:
            n = int(f[:-4]) - (SHIFT if 'v1-clock' in d.replace('\\', '/').split('/') else 0); p = os.path.join(d, f)
            if n in have and src[n] == i: sys.exit('frame %d is there twice: %s and %s' % (n, have[n], p))
            have[n] = p; src[n] = i
want = [f for a, b in R for f in range(a, b + 1)]; missing = [f for f in want if f not in have or os.path.getsize(have[f]) == 0]
if missing: sys.exit('missing %d of %d frames, first: %s' % (len(missing), len(want), missing[:10]))
extra = sorted(set(have) - set(want))
if extra: print('not used (outside the ranges):', len(extra), extra[:5])
tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'join_%d' % os.getpid()); os.makedirs(tmp)
for f in want: os.symlink(os.path.abspath(have[f]), os.path.join(tmp, '%05d.jpg' % f))
segs = []; k = 0
for a, b in R:
    if a > k: segs.append(('old', k, a - 1))
    segs.append(('new', a, b)); k = b + 1
if k < NF: segs.append(('old', k, NF - 1))
print(segs); cmd = ['ffmpeg', '-v', 'error', '-y']; fl = []
for i, (kind, a, b) in enumerate(segs):
    if kind == 'new': cmd += ['-framerate', str(FPS), '-start_number', str(a), '-i', os.path.join(tmp, '%05d.jpg')]
    else: cmd += ['-i', plate]; a, b = a + SHIFT, b + SHIFT
    s0 = 0 if kind == 'new' else a
    fl.append('[%d:v]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,format=yuvj420p,setsar=1[s%d]' % (i, s0, s0 + b - a + 1, i))
fl.append(''.join('[s%d]' % i for i in range(len(segs))) + 'concat=n=%d:v=1:a=0[v]' % len(segs))
cmd += ['-filter_complex', ';'.join(fl), '-map', '[v]', '-pix_fmt', 'yuvj420p', '-color_range', 'pc', '-colorspace', 'bt470bg', '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-r', str(FPS), OUT]
subprocess.run(cmd, check=True)
n = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip().strip(','))
print('plate frames', n, 'expected', NF)
if n != NF: sys.exit('frame count mismatch')
