# reels/19-plus-en/blender/make_plate.py: joins the rendered frames (out/<shot>/<frame>.jpg from `shots.py -- seq` or
# `-- seqmb`) into one picture track for Remotion: ../remotion/public/plate.mp4, 1080x1920, 30 fps, exactly as many
# frames as the Reel. Stops with a list if any frame is missing.
#   python make_plate.py         (FFMPEG / FFPROBE env vars if they are not on PATH; PC: C:\Users\madso\tools\ffmpeg\bin)
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
FPS = tl['fps']; NF = int(round(tl['duration'] * FPS))
OUT = os.path.join(HERE, '..', 'remotion', 'public', 'plate.mp4')
FF = os.environ.get('FFMPEG', 'ffmpeg'); FP = os.environ.get('FFPROBE', 'ffprobe')
tmp = tempfile.mkdtemp(prefix='plate_'); lst = os.path.join(tmp, 'list.txt'); missing = []
with open(lst, 'w') as L:
    for s in tl['shots']:
        f0 = int(round(s['start'] * FPS)); f1 = int(round(s['end'] * FPS))
        for f in range(f0, f1):
            p = os.path.join(HERE, 'out', s['id'], '%05d.jpg' % f)
            if not os.path.exists(p) or os.path.getsize(p) == 0: missing.append('%s/%05d' % (s['id'], f)); continue
            L.write("file '%s'\nduration %.6f\n" % (p.replace('\\', '/'), 1.0 / FPS))
if missing: sys.exit('missing %d frames, first: %s' % (len(missing), ', '.join(missing[:10])))
subprocess.run([FF, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', 'fps=%d,format=yuv420p' % FPS,
                '-frames:v', str(NF), '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames', n, 'expected', NF)
if n != NF: sys.exit('frame count mismatch')
