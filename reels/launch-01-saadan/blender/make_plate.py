# make_plate.py: joins the rendered frames (out/<beat>/<frame>.jpg from `shots.py -- seq` or `-- seqmb`) into one
# picture track, out/plate.mp4, 1080x1920, 30 fps, exactly as many frames as the video. Stops with a list if any
# frame is missing. Beats and frame ranges come from `blender -b --python shots.py -- spans` (run it first, it is fast):
#   blender -b --python shots.py -- spans > spans.txt
#   python make_plate.py spans.txt       (FFMPEG / FFPROBE env vars if they are not on PATH; PC: C:\Users\madso\tools\ffmpeg\bin)
# One numbered sequence of hard links read at -framerate 30 (one file = one frame); never a concat list + fps filter
# (PC run 9 Dec 2026: that doubled and dropped frames, 70 FREEZE).
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
spans = [l.split()[1:] for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'spans.txt')) if l.startswith('SPAN ')]
spans = sorted(((r, int(a), int(b)) for r, a, b in spans), key=lambda x: x[1])
NF = spans[-1][2]
OUT = os.path.join(HERE, 'out', 'plate.mp4')
FF = os.environ.get('FFMPEG', 'ffmpeg'); FP = os.environ.get('FFPROBE', 'ffprobe')
tmp = tempfile.mkdtemp(prefix='plate_'); missing = []; k = 0
for rid, f0, f1 in spans:
    for f in range(f0, f1):
        p = os.path.join(HERE, 'out', rid, '%05d.jpg' % f)
        if not os.path.exists(p) or os.path.getsize(p) == 0: missing.append('%s/%05d' % (rid, f)); continue
        q = os.path.join(tmp, '%05d.jpg' % k); k += 1
        try: os.link(p, q)
        except OSError: shutil.copyfile(p, q)
if missing: sys.exit('missing %d frames, first: %s' % (len(missing), ', '.join(missing[:10])))
subprocess.run([FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(tmp, '%05d.jpg'),
                '-frames:v', str(NF), '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-r', str(FPS), OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames', n, 'expected', NF)
if n != NF: sys.exit('frame count mismatch')
