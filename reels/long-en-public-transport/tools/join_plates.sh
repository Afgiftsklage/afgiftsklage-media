#!/bin/sh
# joins the Blender shot files (blender/out/<shot>.mp4, in timeline order) into remotion/public/plates/plates.mp4.
# A shot with no file yet becomes black, so a partial render still lines up with the voice.
set -e
cd "$(dirname "$0")/.."
mkdir -p remotion/public/plates /tmp/plates
python3 - <<'PY'
import json, os, subprocess
d = json.load(open('remotion/src/timeline.json')); parts = []
for s in d['shots']:
    f = 'blender/out/%s.mp4' % s['id']; n = int(round(s['end'] * 30)) - int(round(s['start'] * 30))
    p = '/tmp/plates/%s.mp4' % s['id']
    sq = 'blender/out/%s' % s['id']; f0 = int(round(s['start'] * 30))
    if os.path.isdir(sq) and len([x for x in os.listdir(sq) if x.endswith('.jpg') and not x.endswith('.part.jpg')]) >= n:   # seq / seqmb frames
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', str(f0), '-i', sq + '/%05d.jpg', '-frames:v', str(n), '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-r', '30', p], check=True)
    elif os.path.exists(f):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-frames:v', str(n), '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-r', '30', p], check=True)
    else:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=black:s=1920x1080:r=30', '-frames:v', str(n), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', p], check=True)
    parts.append("file '%s'" % p)
open('/tmp/plates/list.txt', 'w').write('\n'.join(parts) + '\n')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', '/tmp/plates/list.txt', '-c', 'copy', 'remotion/public/plates/plates.mp4'], check=True)
print('plates.mp4 from', sum(os.path.exists('blender/out/%s.mp4' % s['id']) or os.path.isdir('blender/out/%s' % s['id']) for s in d['shots']), 'of', len(d['shots']), 'shots')
PY
