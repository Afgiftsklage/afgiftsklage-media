# make-plates.py <reel folder>: turns the rendered shots (out/s01.mp4 ...) into one JPEG per frame for Remotion
# (remotion/public/plates/f0000.jpg ...). Start frames come from track.json, so run `-- track` first.
import json, os, subprocess, sys
reel = os.path.abspath(sys.argv[1])
tr = json.load(open(os.path.join(reel, 'track.json')))
fps = tr['fps']; plates = os.path.join(reel, 'remotion', 'public', 'plates'); os.makedirs(plates, exist_ok=True)
for sid, a, b in tr['shots']:
    src = os.path.join(reel, 'out', sid + '.mp4')
    if not os.path.exists(src): sys.exit('missing ' + src)
    first = int(round(a * fps)); n = int(round(b * fps)) - first
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-frames:v', str(n), '-start_number', str(first), '-q:v', '2',
                    os.path.join(plates, 'f%04d.jpg')], check=True)
    print(sid, first, n)
total = len([f for f in os.listdir(plates) if f.endswith('.jpg')])
print('plates', total, 'expected', tr['frames'])
if total != tr['frames']: sys.exit('frame count mismatch')
