# reels/gammelt-rejsekort/blender/make_plate.py: joins the rendered frames (out/<render id>/<frame>.jpg from
# `shots.py -- seq` or `-- seqmb`) into one picture track for Remotion: ../remotion/public/plate.mp4, 1080x1920,
# 30 fps, exactly as many frames as the Reel (segments.json, written by shots.py). Stops with a list if any frame is
# missing. The render ids are the camera shots (drawer, field, cal, bus, bin, phone, map, end), not the narration shots.
#   python make_plate.py         (FFMPEG / FFPROBE env vars if they are not on PATH; PC: C:\Users\madso\tools\ffmpeg\bin)
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sg = json.load(open(os.path.join(HERE, 'segments.json')))
FPS = sg['fps']; NF = sg['frames']
OUT = os.path.join(HERE, '..', 'remotion', 'public', 'plate.mp4')
FF = os.environ.get('FFMPEG', 'ffmpeg'); FP = os.environ.get('FFPROBE', 'ffprobe')
tmp = tempfile.mkdtemp(prefix='plate_'); missing = []; k = 0
# one numbered sequence (hard links, copies where links fail): the concat demuxer + fps filter doubled and dropped
# frames (PC run 9 Dec 2026: 70 FREEZE); an image sequence read at -framerate 30 maps one file to one frame
for rid, f0, f1 in sg['segments']:
    for f in range(f0, f1):
        p = os.path.join(HERE, 'out', rid, '%05d.jpg' % f)
        if not os.path.exists(p) or os.path.getsize(p) == 0: missing.append('%s/%05d' % (rid, f)); continue
        q = os.path.join(tmp, '%05d.jpg' % k); k += 1
        try: os.link(p, q)
        except OSError: shutil.copyfile(p, q)
if missing: sys.exit('missing %d frames, first: %s' % (len(missing), ', '.join(missing[:10])))
if k != NF: sys.exit('segments cover %d frames, the Reel has %d' % (k, NF))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
subprocess.run([FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(tmp, '%05d.jpg'),
                '-frames:v', str(NF), '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-r', str(FPS), OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames', n, 'expected', NF)
if n != NF: sys.exit('frame count mismatch')
shutil.rmtree(tmp, ignore_errors=True)
