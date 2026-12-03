# long/01-check-ind-da/blender/make_plate.py: joins the rendered shots (out/<render id>.mp4) into one picture track for
# Remotion: remotion/public/plate.mp4, 1920x1080, 30 fps, exactly as many frames as the video. Triptych shots are put side
# by side (636 + 6 + 636 + 6 + 636), two-column shots likewise (957 + 6 + 957), with the dark gap of the old layout.
#   python make_plate.py            (needs ffmpeg; run after `shots.py -- seq 100 16 all` or `-- anim 100 16 all`)
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
FPS = tl['fps']; NF = int(round(tl['duration'] * FPS))
OUT = os.path.join(HERE, '..', 'remotion', 'public', 'plate.mp4')
GAP = '0x06090c'
FF = os.environ.get('FFMPEG', 'ffmpeg')    # needs a full ffmpeg (Remotion's bundled one lacks tpad/pad/hstack); PC: C:\Users\madso\tools\ffmpeg\bin
FP = os.environ.get('FFPROBE', 'ffprobe')
tmp = tempfile.mkdtemp(prefix='plate_')
parts = []
for s in tl['shots']:
    sid, lay = s['id'], s['layout']
    f0 = int(round(s['start'] * FPS)); f1 = int(round(s['end'] * FPS)) if s is not tl['shots'][-1] else NF
    n = f1 - f0
    dst = os.path.join(tmp, '%03d_%s.mp4' % (len(parts), sid))
    if lay == 'main':
        src = [os.path.join(HERE, 'out', sid + '.mp4')]
        filt = '[0:v]trim=end_frame=%d,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=%d[v]' % (n, n)
    else:
        names = ('bus', 'train', 'metro') if lay == 'tri' else ('L', 'R')
        src = [os.path.join(HERE, 'out', '%s.%s.mp4' % (sid, m)) for m in names]
        k = len(src)
        legs = ''.join('[%d:v]trim=end_frame=%d,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=%d,format=yuv444p,pad=iw+%d:ih:0:0:color=%s[p%d];' % (i, n, n, 6 if i < k - 1 else 0, GAP, i) for i in range(k))
        filt = legs + ''.join('[p%d]' % i for i in range(k)) + 'hstack=inputs=%d,scale=1920:1080:flags=lanczos[v]' % k
    inp = []
    for p in src:
        seq = p[:-4]                       # `shots.py -- seq` writes out/<render id>/<frame>.jpg instead of an mp4
        if os.path.isdir(seq): inp += ['-framerate', str(FPS), '-start_number', str(f0), '-i', seq + '/%05d.jpg']
        elif os.path.exists(p): inp += ['-i', p]
        else: sys.exit('missing ' + p)
    cmd = [FF, '-v', 'error', '-y'] + inp + ['-filter_complex', filt, '-map', '[v]', '-frames:v', str(n),
           '-r', str(FPS), '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-pix_fmt', 'yuv420p', dst]
    subprocess.run(cmd, check=True); parts.append(dst); print(sid, f0, n)
lst = os.path.join(tmp, 'list.txt'); open(lst, 'w').write(''.join("file '%s'\n" % p for p in parts))
subprocess.run([FF, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames', n, 'expected', NF)
if n != NF: sys.exit('frame count mismatch')
