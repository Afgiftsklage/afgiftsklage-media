# reels/25-ord-mod-notat/blender/make_plate.py: joins the rendered frames (out/<render id>/<frame>.jpg from
# `shots.py -- seqmb`) into one picture track for Remotion: ../remotion/public/plate.mp4, 1080x1920, 30 fps, exactly as
# many frames as the Reel (segments.json, written by shots.py). The split shot is two half-height plates of the same
# frames (split.her on top, split.note below), stacked here. Stops with a list if any frame is missing.
#   python make_plate.py [frames folder, default out] [plate file]
#   (FFMPEG / FFPROBE env vars if they are not on PATH; PC: C:\Users\madso\tools\ffmpeg\bin)
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else 'out')
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(HERE, '..', 'remotion', 'public', 'plate.mp4')
sg = json.load(open(os.path.join(HERE, 'segments.json')))
FPS = sg['fps']; NF = sg['frames']; HALVES = {'split': ('split.her', 'split.note')}
FF = os.environ.get('FFMPEG', 'ffmpeg'); FP = os.environ.get('FFPROBE', 'ffprobe')
tmp = tempfile.mkdtemp(prefix='plate_'); missing = []; k = 0
def have(p): return os.path.exists(p) and os.path.getsize(p) > 0
def put(p, q):
    try: os.link(p, q)
    except OSError: shutil.copyfile(p, q)
for rid, f0, f1 in sg['segments']:
    ids = HALVES.get(rid, (rid,))
    miss = ['%s/%05d' % (i, f) for i in ids for f in range(f0, f1) if not have(os.path.join(SRC, i, '%05d.jpg' % f))]
    if miss: missing += miss; continue
    if len(ids) == 2:            # one ffmpeg call stacks the whole segment (JPEG quality 1: no visible loss)
        subprocess.run([FF, '-v', 'error', '-y'] + sum((['-framerate', str(FPS), '-start_number', str(f0), '-i', os.path.join(SRC, i, '%05d.jpg')] for i in ids), []) +
                       ['-filter_complex', '[0:v][1:v]vstack', '-frames:v', str(f1 - f0), '-q:v', '1', '-start_number', str(k), os.path.join(tmp, '%05d.jpg')], check=True)
        k += f1 - f0
        continue
    for f in range(f0, f1): put(os.path.join(SRC, rid, '%05d.jpg' % f), os.path.join(tmp, '%05d.jpg' % k)); k += 1
if missing: sys.exit('missing %d frames, first: %s' % (len(missing), ', '.join(missing[:10])))
if k != NF or len(os.listdir(tmp)) != NF: sys.exit('segments cover %d frames (%d files), the Reel has %d' % (k, len(os.listdir(tmp)), NF))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
# one numbered sequence at -framerate 30 maps one file to one frame (the concat demuxer doubled and dropped frames, 9 Dec 2026)
subprocess.run([FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(tmp, '%05d.jpg'),
                '-frames:v', str(NF), '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-r', str(FPS), OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames', n, 'expected', NF)
if n != NF: sys.exit('frame count mismatch')
shutil.rmtree(tmp, ignore_errors=True)
